"""Offline Farzad audit: safe extraction, pending-review staging, static gallery.

Never trains, downloads, publishes reviewed data, or rewrites source annotations.
"""
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import html
import json
import math
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import re
import stat
import zipfile

from common import ROOT, polygon_valid, write_json


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def safe_member(info):
    name = info.filename
    if '\x00' in info.orig_filename or info.orig_filename != name:
        raise ValueError('NUL-truncated/ambiguous ZIP name')
    win = PureWindowsPath(name)
    parts = PurePosixPath(name).parts
    if (not name or '\\' in name or '\x00' in name or name.startswith('/')
            or win.drive or win.root or not parts):
        raise ValueError('Absolute/ambiguous ZIP path: ' + repr(name))
    for part in name.rstrip('/').split('/'):
        if (part in ('', '.', '..') or ':' in part or part.endswith((' ', '.'))
                or any(ord(c) < 32 for c in part)
                or any(c in part for c in '<>"|?*') or PureWindowsPath(part).is_reserved()):
            raise ValueError('Unsafe ZIP component: ' + repr(name))
    mode = info.external_attr >> 16
    if stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR):
        raise ValueError('Links/special ZIP files forbidden: ' + name)
    if info.external_attr & 0x400:  # Windows reparse point attribute
        raise ValueError('Reparse ZIP entry forbidden: ' + name)
    if info.flag_bits & 1:
        raise ValueError('Encrypted ZIP unsupported')
    if info.file_size > 256 * 1024 * 1024:
        raise ValueError('Oversize ZIP member')
    if info.file_size > 1024 * 1024 and info.file_size / max(1, info.compress_size) > 1000:
        raise ValueError('Suspicious ZIP compression ratio')
    return PurePosixPath(*parts)


def preflight(infos):
    if len(infos) > 20000 or sum(i.file_size for i in infos) > 2 * 1024**3:
        raise ValueError('Archive safety budget exceeded')
    seen = {}
    for info in infos:
        name = safe_member(info).as_posix().casefold()
        if name in seen:
            raise ValueError('Duplicate/case-colliding ZIP target: ' + name)
        seen[name] = info.is_dir()
    for name in seen:
        for parent in PurePosixPath(name).parents:
            if parent.as_posix() in seen and not seen[parent.as_posix()]:
                raise ValueError('ZIP file/directory target collision')


def local_path(path):
    path = Path(path).absolute()
    if not path.resolve().is_relative_to(ROOT):
        raise ValueError('Path outside independent project')
    for p in (path, *path.parents):
        if p.exists() and p.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('Reparse path forbidden: ' + str(p))
        if p == ROOT:
            break
    return path


def extract(archive, target):
    target = local_path(target)
    if target.exists():
        raise FileExistsError(target)
    with zipfile.ZipFile(archive) as z:
        infos = z.infolist()
        preflight(infos)
        bad = z.testzip()
        if bad:
            raise ValueError('ZIP CRC failure: ' + bad)
        target.mkdir(parents=True)
        inventory = []
        for info in infos:
            dest = local_path(target / safe_member(info))
            if not dest.resolve().is_relative_to(target.resolve()):
                raise ValueError('Extraction escape')
            if info.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            h = hashlib.sha256()
            with z.open(info) as src, dest.open('xb') as dst:
                for block in iter(lambda: src.read(1024 * 1024), b''):
                    h.update(block)
                    dst.write(block)
            inventory.append({'member': info.filename, 'bytes': info.file_size,
                              'sha256': h.hexdigest()})
    return inventory


def parse_polygon(row):
    """Canonicalize only redundant closing/consecutive vertices; never fix shape."""
    fields = row.split()
    if len(fields) < 7 or len(fields) % 2 != 1:
        raise ValueError('Not a YOLO polygon row (requires >=3 xy pairs)')
    if fields[0] != '0':
        raise ValueError('Source class must be integer 0:Pothole')
    coords = list(map(float, fields[1:]))
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in coords):
        raise ValueError('Nonfinite/out-of-range coordinate')
    points = list(zip(coords[::2], coords[1::2]))
    clean = []
    for point in points:
        if not clean or point != clean[-1]:
            clean.append(point)
    if len(clean) > 1 and clean[0] == clean[-1]:
        clean.pop()
    if not polygon_valid(clean):
        raise ValueError('Degenerate/self-intersecting polygon')
    # Serialize with round-trip precision; validate the representation actually written.
    line = '0 ' + ' '.join(repr(v) for point in clean for v in point)
    return clean, line, len(points) - len(clean)


def area(points):
    return abs(sum(p[0] * points[(i+1) % len(points)][1]
                   - points[(i+1) % len(points)][0] * p[1]
                   for i, p in enumerate(points))) / 2


def hashes(frame):
    import cv2
    import numpy as np
    variants = []
    for image in (frame, cv2.flip(frame, 1)):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        small = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
        dh = sum(int(x) << i for i, x in enumerate((small[:, 1:] > small[:, :-1]).flat))
        dct = cv2.dct(cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32))[:8, :8].flatten()[1:]
        ph = sum(int(x) << i for i, x in enumerate(dct > np.median(dct)))
        variants.append((dh, ph))
    return variants


def encoded_image(path, frame):
    import cv2
    ok, data = cv2.imencode(path.suffix, frame)
    if not ok:
        raise ValueError('Image encoding failed')
    with path.open('xb') as f:
        f.write(data.tobytes())


def similarity_groups(records, pairs):
    """Conservative connected groups; candidates are not asserted duplicates."""
    parent = list(range(len(records)))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    def union(a, b):
        parent[find(b)] = find(a)
    owners = {}
    for i, r in enumerate(records):
        for key in [('parent', r['group_id']), ('pixels', r.get('pixel_sha256', str(i)))]:
            if key in owners:
                union(i, owners[key])
            owners[key] = i
    for pair in pairs:
        union(*pair['indices'])
    groups = defaultdict(list)
    for i in range(len(records)):
        groups[find(i)].append(i)
    return list(groups.values())


def make_gallery(records, out):
    import cv2
    import numpy as np
    out.mkdir()
    assets = out / 'assets'
    assets.mkdir()
    # Distinct inferred original groups and distinct decoded images; include both splits.
    chosen, used_groups, used_pixels = [], set(), set()
    by_split = {s: sorted([r for r in records if r['split'] == s and r.get('readable')],
                         key=lambda r: (not bool(r['issues']), hashlib.sha256(r['source_id'].encode()).hexdigest()))
                for s in ('train', 'val')}
    for i in range(max(map(len, by_split.values()))):
        for split in ('train', 'val'):
            if i >= len(by_split[split]):
                continue
            r = by_split[split][i]
            gallery_group = r.get('similarity_group_id', r['group_id'])
            if gallery_group in used_groups or r['pixel_sha256'] in used_pixels:
                continue
            chosen.append(r)
            used_groups.add(gallery_group)
            used_pixels.add(r['pixel_sha256'])
            if len(chosen) == 20:
                break
        if len(chosen) == 20:
            break
    cards, gallery_records = [], []
    for i, r in enumerate(chosen):
        image = cv2.imread(r['image'])
        h, w = image.shape[:2]
        overlay = image.copy()
        mask = np.zeros((h, w), dtype=np.uint8)
        for instance in r['instances']:
            pts = np.rint(np.array(instance['polygon']) * [w-1, h-1]).astype(np.int32)
            cv2.fillPoly(overlay, [pts], (0, 180, 255))
            cv2.fillPoly(mask, [pts], 255)
        overlay = cv2.addWeighted(image, .60, overlay, .40, 0)
        for instance in r['instances']:
            pts = np.rint(np.array(instance['polygon']) * [w-1, h-1]).astype(np.int32)
            cv2.polylines(overlay, [pts], True, (0, 255, 255), 1)
            x1, y1, x2, y2 = map(int, instance['box'])
            cv2.rectangle(overlay, (x1, y1), (x2, y2), (50, 255, 50), 1)
        for suffix, frame in [('original.jpg', image), ('overlay.jpg', overlay), ('mask.png', mask)]:
            encoded_image(assets / f'{i:02d}-{suffix}', frame)
        # Source polygons that failed validation are not silently drawn as valid.
        caption = html.escape(r['source_id'])
        issues = html.escape('; '.join(r['issues']) or 'Geometrik sorun saptanmadı; semantik inceleme gerekli.')
        cards.append(f'''<article data-id="{i}"><h2>{i+1}. {caption}</h2>
<p>Farzad v1 · {r['original_split']} · Pothole → 0:pothole · pending_review</p>
<p class="issue">{issues}</p><div class="images">
<figure><a href="assets/{i:02d}-original.jpg"><img src="assets/{i:02d}-original.jpg" alt="Orijinal" loading="lazy"></a><figcaption>Orijinal (galeri JPEG kopyası)</figcaption></figure>
<figure><a href="assets/{i:02d}-overlay.jpg"><img src="assets/{i:02d}-overlay.jpg" alt="Maske ve kutu" loading="lazy"></a><figcaption>Geçerli poligonlar + türetilmiş kutular</figcaption></figure>
<figure><img src="assets/{i:02d}-mask.png" alt="Birleşik ikili maske" loading="lazy"><figcaption>Birleşik maske; instance'lar JSON'da ayrı</figcaption></figure></div>
<label>Karar <select><option value="pending_review">İncelenmedi</option><option value="reviewed">Görsel olarak kabul</option><option value="rejected">Reddet</option><option value="needs_correction">Düzeltme gerekiyor</option></select></label>
<label>Not / düzeltme tarifi <textarea placeholder="Örn. gölgeyi çıkar, sağ kenarı düzelt"></textarea></label></article>''')
        gallery_records.append({'index': i, 'source_id': r['source_id'], 'record': r['record_path'],
                                'similarity_group_id': r.get('similarity_group_id'),
                                'issues': r['issues'], 'review_status': 'pending_review'})
    data = json.dumps(gallery_records, ensure_ascii=False).replace('<', '\\u003c')
    document = '''<!doctype html><html lang="tr"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Farzad v1 — İnsan anotasyon incelemesi</title><style>
body{font:16px system-ui;background:#101923;color:#eaf0f6;margin:24px auto;max-width:1450px;padding:0 20px}article{background:#1a2938;padding:20px;margin:22px 0;border-radius:12px}h2{font-size:17px;overflow-wrap:anywhere}.images{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}figure{margin:0}img{width:100%;height:auto}label{display:block;margin:14px 0}textarea{display:block;width:95%;min-height:60px}select,input,button,textarea{font:inherit;padding:8px}figcaption,.issue{color:#b9d6eb}button{cursor:pointer}header{background:#101923;position:sticky;top:0;padding:12px 0;z-index:1}@media(max-width:850px){.images{grid-template-columns:1fr}}
</style><header><h1>Farzad v1 · 20 farklı kaynak grubundan inceleme</h1>
<p>Hiçbir örnek otomatik onaylanmadı. Tüm görüntüde eksik çukur, yanlış sınır, gölge ve asfalt yaması kontrolü yapın. Şüpheli satırlar maskeye dahil edilmemiş olabilir; sorun notlarını ve kayıt JSON'unu inceleyin.</p>
<label>İnceleyen <input id="reviewer" placeholder="Ad / rumuz"></label><button id="export">Kararları JSON indir</button> <span id="message" role="status"></span>
<p>Kararlar tarayıcıda saklanır; dosya yazımı/yayınlama yapılmaz. JSON'u proje içindeki reviews/ klasörüne kaydedin. Kabul, eğitime otomatik yayın anlamına gelmez.</p></header>''' + '\n'.join(cards) + '''<script>
const samples=DATA; const key='farzad-m21a-RUN';
let saved={};try{saved=JSON.parse(localStorage.getItem(key)||'{}')}catch(e){}
const reviewer=document.querySelector('#reviewer');reviewer.value=saved.reviewer||'';
const rows=[...document.querySelectorAll('article')];
function save(){const decisions=rows.map((el,i)=>({...samples[i],review_status:el.querySelector('select').value,note:el.querySelector('textarea').value}));const state={reviewer:reviewer.value,decisions};try{localStorage.setItem(key,JSON.stringify(state))}catch(e){document.querySelector('#message').textContent='Tarayıcı kayıt izni yok; JSON indirerek saklayın.'}return state;}
rows.forEach((el,i)=>{const old=(saved.decisions||[]).find(x=>x.source_id===samples[i].source_id);if(old){el.querySelector('select').value=old.review_status;el.querySelector('textarea').value=old.note||''}el.addEventListener('change',save);el.addEventListener('input',save)});reviewer.addEventListener('input',save);
document.querySelector('#export').onclick=()=>{if(!reviewer.value.trim()){document.querySelector('#message').textContent='Lütfen inceleyen adını girin.';return}const state=save();state.exported_at=new Date().toISOString();state.schema='farzad-human-review-v1';state.automatic_publication=false;const url=URL.createObjectURL(new Blob([JSON.stringify(state,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='farzad-review-'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);document.querySelector('#message').textContent='Kararlar indirildi. Yayınlama yapılmadı.'};
</script></html>'''
    document = document.replace('const samples=DATA;', 'const samples=' + data + ';').replace('farzad-m21a-RUN', 'farzad-m21a-' + out.parent.name + '-' + out.name)
    with (out / 'index.html').open('x', encoding='utf-8') as f:
        f.write(document)
    write_json(out / 'samples.json', gallery_records)
    return chosen


def main():
    import cv2
    import yaml
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--zip', required=True)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--report', default='reports/M2_FARZAD_AUDIT.md')
    args = parser.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+', args.run_id):
        raise ValueError('Unsafe run ID')
    archive = local_path(args.zip)
    if not archive.is_relative_to(ROOT / 'datasets/raw'):
        raise ValueError('ZIP must be in datasets/raw')
    out = local_path(ROOT / 'datasets/staging' / args.run_id)
    extracted = local_path(ROOT / 'datasets/raw' / (args.run_id + '-extracted'))
    report_path = local_path(args.report)
    if any(p.exists() for p in (out, extracted, report_path)):
        raise FileExistsError('Output names must be new')
    archive_hash = digest(archive)
    manifest = extract(archive, extracted)
    yamls = list(extracted.rglob('data.yaml'))
    if len(yamls) != 1:
        raise ValueError('Expected exactly one data.yaml')
    source = yamls[0].parent
    config = yaml.safe_load(yamls[0].read_text(encoding='utf-8-sig'))
    if config.get('names') not in (['Pothole'], {0: 'Pothole'}) or config.get('nc') != 1:
        raise ValueError('Unexpected source classes')
    provenance = config.get('roboflow', {})
    if (provenance.get('workspace') != 'farzad'
            or provenance.get('project') != 'pothole_segmentation_yolov8'
            or provenance.get('version') != 1):
        raise ValueError('Not the expected Farzad v1 dataset')
    out.mkdir(parents=True)
    (out / 'records').mkdir()
    (out / 'reviews').mkdir()
    write_json(out / 'archive-inventory.json', manifest)
    records, label_paths = [], set()
    stats, class_rows, reasons = Counter(), Counter(), Counter()
    image_ext = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
    for split_dir, split in [('train', 'train'), ('valid', 'val'), ('test', 'test')]:
        for image in sorted((source / split_dir / 'images').glob('*')):
            if not image.is_file() or image.suffix.lower() not in image_ext:
                raise ValueError('Unexpected image entry: ' + str(image))
            idx = len(records)
            name = image.stem
            label = source / split_dir / 'labels' / (name + '.txt')
            parent = name.split('.rf.')[0] if '.rf.' in name else None
            stats[f'images/{split}'] += 1
            r = {'source': 'farzad/pothole_segmentation_yolov8', 'source_dataset': 'Farzad Pothole Segmentation',
                 'source_version': 1, 'source_id': image.relative_to(source).as_posix(),
                 'source_image_id': name, 'original_class': 'Pothole', 'mapped_class': 'pothole',
                 'subtype': 'unknown', 'original_split': split_dir, 'split': split,
                 'augmentation_parent_id': parent, 'augmentation_parent_basis': 'Roboflow filename prefix; inferred, not externally verified',
                 'drive_group_id': None, 'group_id': parent or name, 'annotation_format': 'YOLO polygon',
                 'review_status': 'pending_review', 'status': 'proposed', 'reviewer': None, 'reviewed_at': None,
                 'license': provenance.get('license'), 'source_url': provenance.get('url'),
                 'image': str(image), 'source_annotation': str(label), 'instances': [], 'issues': [],
                 'sha256': digest(image), 'invalid_rows': [], 'normalization': [],
                 'record_path': f'records/{idx:04d}.json', 'negative': False}
            frame = cv2.imread(str(image))
            r['readable'] = frame is not None
            if frame is None:
                r['issues'].append('corrupt_image')
                stats['corrupt_images'] += 1
            else:
                h, w = frame.shape[:2]
                r['width'], r['height'] = w, h
                r['pixel_sha256'] = hashlib.sha256(frame.tobytes() + str(frame.shape).encode()).hexdigest()
                r['perceptual_hashes'] = hashes(frame)
            lines = []
            if not label.is_file():
                stats['missing_labels'] += 1
                r['issues'].append('missing_label')
            else:
                label_paths.add(label)
                r['label_sha256'] = digest(label)
                for line_no, row in enumerate(label.read_text(encoding='utf-8-sig').splitlines(), 1):
                    if not row.strip():
                        continue
                    stats['annotation_rows'] += 1
                    class_rows[row.split()[0]] += 1
                    try:
                        points, line, removed = parse_polygon(row)
                        lines.append(line)
                        stats['valid_polygons'] += 1
                        if removed:
                            r['normalization'].append({'line': line_no, 'redundant_vertices_removed': removed})
                            stats['normalized_rows'] += 1
                        x, y = zip(*points)
                        obj = {'class_id': 0, 'polygon': points, 'source_line': line_no,
                               'normalized_area': area(points)}
                        if r['readable']:
                            obj['box'] = [min(x)*w, min(y)*h, max(x)*w, max(y)*h]
                        r['instances'].append(obj)
                        if obj['normalized_area'] < .0001:
                            r['issues'].append(f'tiny_polygon_line_{line_no}')
                        if obj['normalized_area'] > .65:
                            r['issues'].append(f'large_polygon_line_{line_no}')
                    except (ValueError, IndexError) as e:
                        stats['invalid_polygons'] += 1
                        reasons[str(e)] += 1
                        r['invalid_rows'].append({'line': line_no, 'reason': str(e), 'original_row': row})
                if not lines and not r['invalid_rows']:
                    stats['empty_labels'] += 1
                    r['issues'].append('empty_label_not_an_approved_negative')
            if r['invalid_rows']:
                r['issues'].append('invalid_source_polygon_rows')
            # Whole-image quarantine prevents silently dropping an invalid instance.
            r['conversion_status'] = 'quarantined' if (r['invalid_rows'] or not r['readable'] or not label.is_file() or not lines) else 'staged_pending_review'
            if r['conversion_status'] == 'staged_pending_review':
                dest = out / 'candidate' / 'labels' / split / (name + '.txt')
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open('x', encoding='utf-8') as f:
                    f.write('\n'.join(lines) + '\n')
                # New normal file, no links and no changed source pixels.
                image_dest = out / 'candidate' / 'images' / split / image.name
                image_dest.parent.mkdir(parents=True, exist_ok=True)
                with image.open('rb') as src, image_dest.open('xb') as dst:
                    for block in iter(lambda: src.read(1024*1024), b''):
                        dst.write(block)
                r['candidate_image'] = image_dest.relative_to(out).as_posix()
                r['candidate_label'] = dest.relative_to(out).as_posix()
            records.append(r)
            if len(records) % 100 == 0:
                print(f'Audited {len(records)} images', flush=True)
    disk_labels = set(source.glob('*/labels/*.txt'))
    orphan_labels = sorted(str(p.relative_to(source)) for p in disk_labels - label_paths)
    groups, byte_groups, pixel_groups = defaultdict(list), defaultdict(list), defaultdict(list)
    for i, r in enumerate(records):
        groups[r['group_id']].append(i)
        byte_groups[r['sha256']].append(i)
        if r['readable']:
            pixel_groups[r['pixel_sha256']].append(i)
    def repeats(table):
        return [indices for indices in table.values() if len(indices) > 1]
    group_leaks = [ids for ids in groups.values() if len({records[i]['split'] for i in ids}) > 1]
    byte_repeats, pixel_repeats = repeats(byte_groups), repeats(pixel_groups)
    exact_leaks = [ids for ids in pixel_repeats if len({records[i]['split'] for i in ids}) > 1]
    near = []
    for i, r in enumerate(records):
        if not r['readable']:
            continue
        for j in range(i):
            other = records[j]
            if not other['readable'] or r['pixel_sha256'] == other['pixel_sha256']:
                continue
            dh = min((a[0] ^ b[0]).bit_count() for a in r['perceptual_hashes'] for b in other['perceptual_hashes'])
            ph = min((a[1] ^ b[1]).bit_count() for a in r['perceptual_hashes'] for b in other['perceptual_hashes'])
            if dh <= 4 or ph <= 6:
                pair = {'indices': [j, i], 'dhash_distance': dh, 'phash_distance': ph,
                        'cross_split': r['split'] != other['split'],
                        'same_parent': r['group_id'] == other['group_id']}
                near.append(pair)
                if pair['cross_split'] or not pair['same_parent']:
                    for item in (r, other):
                        if 'perceptual_similarity_requires_review' not in item['issues']:
                            item['issues'].append('perceptual_similarity_requires_review')
    for ids in group_leaks + exact_leaks:
        for i in ids:
            if 'cross_split_group_or_exact_leakage' not in records[i]['issues']:
                records[i]['issues'].append('cross_split_group_or_exact_leakage')
    for ids in pixel_repeats:
        for i in ids:
            records[i]['issues'].append('exact_decoded_duplicate')
    conservative_groups = similarity_groups(records, near)
    for n, ids in enumerate(conservative_groups):
        cross_split = len({records[i]['split'] for i in ids}) > 1
        for i in ids:
            records[i]['similarity_group_id'] = f'conservative-{n:04d}'
            if cross_split:
                records[i]['issues'].append('cross_split_similarity_family_requires_review')
    for r in records:
        write_json(out / r['record_path'], r)
    write_json(out / 'pending-review-manifest.json', records)
    write_json(out / 'quarantine.json', [r for r in records if r['conversion_status'] == 'quarantined' or r['issues']])
    leakage = {'indices_refer_to': 'pending-review-manifest.json', 'inferred_parent_groups': dict(groups),
               'cross_split_parent_groups': group_leaks, 'byte_duplicate_groups': byte_repeats,
               'pixel_duplicate_groups': pixel_repeats, 'cross_split_pixel_groups': exact_leaks,
               'perceptual_candidates': near, 'thresholds': {'dhash_max': 4, 'phash_max': 6},
               'horizontal_flip_tested': True,
               'limitations': 'Heuristic only; crops/rotations/recompression can escape detection. Drive groups unknown.'}
    write_json(out / 'duplicate-and-leakage-analysis.json', leakage)
    selected = make_gallery(records, out / 'gallery')
    if len(selected) != 20:
        raise ValueError('Cannot provide 20 different original groups')
    candidate_config = {'path': str(out / 'candidate'), 'train': 'images/train', 'val': 'images/val',
                        'nc': 1, 'names': {0: 'pothole'},
                        'warning': 'UNREVIEWED AUDIT STAGING ONLY; not the final two-class dataset; no training authorized'}
    with (out / 'candidate/data.audit-only.yaml').open('x', encoding='utf-8') as f:
        yaml.safe_dump(candidate_config, f, allow_unicode=True, sort_keys=False)
    # Verify all extracted source bytes, archive bytes and candidate copies after processing.
    assert digest(archive) == archive_hash
    assert all(digest(extracted / e['member']) == e['sha256'] for e in manifest)
    for r in records:
        if 'candidate_image' in r:
            assert digest(out / r['candidate_image']) == r['sha256']
            for row in (out / r['candidate_label']).read_text().splitlines():
                parse_polygon(row)
    summary = {'created_at': datetime.now().astimezone().isoformat(), 'archive': str(archive),
               'archive_bytes': archive.stat().st_size, 'archive_sha256': archive_hash,
               'archive_members': len(manifest), 'uncompressed_bytes': sum(e['bytes'] for e in manifest),
               'zip_crc': 'passed', 'source_data_yaml': config, 'counts': dict(stats),
               'source_class_rows': dict(class_rows), 'invalid_reasons': dict(reasons),
               'images': len(records), 'inferred_original_groups': len(groups),
               'group_sizes': dict(Counter(map(len, groups.values()))),
               'byte_duplicate_groups': len(byte_repeats), 'pixel_duplicate_groups': len(pixel_repeats),
               'cross_split_parent_groups': len(group_leaks), 'cross_split_pixel_groups': len(exact_leaks),
               'near_pairs': len(near), 'cross_split_near_pairs': sum(p['cross_split'] for p in near),
               'cross_parent_near_pairs': sum(not p['same_parent'] for p in near),
               'orphan_labels': orphan_labels,
               'conversion_counts': dict(Counter(r['conversion_status'] for r in records)),
               'flagged_images': sum(bool(r['issues']) for r in records),
               'gallery_samples': len(selected), 'pending_review': len(records),
               'human_approved': 0, 'training_started': False, 'final_two_class_ready': False,
               'output': str(out), 'extracted': str(extracted), 'source_integrity': 'all extracted hashes and ZIP unchanged'}
    write_json(out / 'audit-summary.json', summary)
    report = build_report(summary, records, out, source)
    with report_path.open('x', encoding='utf-8') as f:
        f.write(report)
    guide = '''# Farzad anotasyon incelemesi

gallery/index.html dosyasını tarayıcıda açın. Görüntülere tıklayarak büyütün. Orijinal görüntünün tamamında eksik çukur, poligon sınırı, gölge/asfalt yaması karışıklığı ve kesilmiş nesneleri kontrol edin. Geçersiz satırlar maskede çizilmez; kayıt JSON'undaki invalid_rows alanına bakın. Kutular poligonlardan türetilmiştir, bağımsız kaynak detection anotasyonu değildir.

Her kart için kabul / ret / düzeltme gerekiyor seçin; gerekiyorsa düzeltilecek sınırı not edin. İnceleyen adını girip Kararları JSON indir düğmesini kullanın. İndirilen dosyayı bu çalışmanın reviews/ klasörüne yeni bir adla kaydedin. Tarayıcıdaki yerel kayıt yedek sayılmaz. İndirme klasöründen taşımayı kullanıcı yapmalıdır.

Bu kararlar kaynak etiketleri değiştirmez ve veri yayınlamaz. 20 örneğin incelenmesi tüm 780 görüntünün onayı anlamına gelmez. İncelenmeyen kayıtlar pending_review kalır. Mevcut M1 publish_reviewed.py status=approved, reviewer ve reviewed_at ister; bu galeri JSON'u doğrudan yayın girdisi değildir. Sonraki adımda kararlar doğrulanıp gerekli poligon düzeltmeleri ayrı sürümde incelenmelidir. Geçersiz satırlı örnekler düzeltilmeden yayınlanamaz. Nihai iki sınıflı veri ve sürüş grupları tamamlanmadan eğitim yok.
'''
    with (out / 'ANNOTATION_REVIEW_GUIDE.md').open('x', encoding='utf-8') as f:
        f.write(guide)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def build_report(s, records, out, source):
    c = s['counts']
    rows = '\n'.join(f"| {split} | {c.get('images/'+split, 0)} | "
                     f"{sum(len(r['instances']) for r in records if r['split']==split)} |"
                     for split in ('train', 'val', 'test'))
    return f'''# M2 FARZAD AUDIT

Tarih: {s['created_at']}. M2-1A tamamlandı; insan incelemesi bekleniyor. Nihai iki sınıflı veri hazır DEĞİL.

## Arşiv ve güvenli çıkarma

Tespit edilen dosya: `{Path(s['archive']).name}`. Diğer iki ZIP bu görevde açılmadı/işlenmedi.
Boyut: {s['archive_bytes']:,} bayt ({s['archive_bytes']/1024**2:.2f} MiB).
SHA256: `{s['archive_sha256']}`.
CRC: başarılı. {s['archive_members']} dosya; açılmış boyut {s['uncompressed_bytes']:,} bayt.
Kök: `Pothole_Segmentation_YOLOv8/`; train/images, train/labels, valid/images, valid/labels, data.yaml, iki README ve sample_video.mp4. Video korunarak çıkarıldı; görüntü/anotasyon sayılarına dahil edilmedi veya eğitim girdisi yapılmadı.

Çıkarma öncesinde tüm üye adları kontrol edildi: mutlak/UNC/drive yolları, traversal, ters eğik çizgi, ADS, Windows aygıt adları, son boşluk/nokta, link/reparse girdileri, şifreleme ve case-insensitive çakışmalar reddedilir. Boyut/oran sınırları uygulandı. `extractall` kullanılmadı. Bütün dosyalar yeni kök altında exclusive-create ile oluşturuldu. Kaynak ZIP ve çıkarılmış tüm dosyaların son hashleri eşleşti; candidate görüntüler de kaynakla byte-identical. Veri indirilmedi, ortam değiştirilmedi.

## Kaynak, sınıf ve split

Arşiv data.yaml ve README: Farzad `pothole_segmentation_yolov8` v1; CC BY 4.0; kaynak URL {s['source_data_yaml']['roboflow']['url']}.
Orijinal `names: ['Pothole']`, nc=1; gözlenen satır sınıfları: {json.dumps(s['source_class_rows'])}.
Eşleştirme: kaynak `0:Pothole` → hedef `0:pothole`. Ek sınıf üretilmedi. speed_bump bu arşivde yok.

| Korunan kaynak split | Görüntü | Geçerli poligon |
|---|---:|---:|
{rows}

Toplam gerçek görüntü: **{s['images']}**. Bunlar bağımsız özgün örnekler değildir.
Dosya adındaki `.rf.` öncesinden çıkarılan **{s['inferred_original_groups']}** kaynak grubu; grup büyüklükleri: {json.dumps(s['group_sizes'])}. Kimlikler dosya adından çıkarılmıştır, bağımsız sürüş kimliği kanıtı değildir. drive_group_id bilinmiyor.

Orijinal YAML train/val yolları `../train/images`, `../valid/images`: bu arşivde YAML'ın bir üstüne çözümlenirse yanlış yere gider. Kaynak YAML değiştirilmedi veya runtime'a yüklenmedi; bulunan gerçek dizinler açıkça kullanıldı. Test split'i yok; yapay test üretilmedi.

## Etiket ve görüntü kalitesi

- Etiket satırı: **{c.get('annotation_rows',0)}**.
- Geometrik olarak geçerli poligon: **{c.get('valid_polygons',0)}**.
- Hatalı poligon/satır: **{c.get('invalid_polygons',0)}**; nedenler: {json.dumps(s['invalid_reasons'],ensure_ascii=False)}.
- Eksik etiket: **{c.get('missing_labels',0)}**; boş etiket: **{c.get('empty_labels',0)}**; yetim etiket: **{len(s['orphan_labels'])}**.
- Decode edilemeyen görüntü: **{c.get('corrupt_images',0)}**.
- Tekrarlanan kapanış/ardışık köşesi güvenle çıkarılan satır: **{c.get('normalized_rows',0)}**. Bu değişiklik yalnızca yeni kopyada, şekli değiştirmeden yapıldı. Kaynak satırlar korundu.

YOLO polygon kontrolü: tam sınıf ID'si, en az üç xy çifti, çift koordinat sayısı, sonlu [0,1] koordinatlar, en az üç farklı köşe, pozitif alan ve öz-kesişim kontrolü. Beş alanlı detection satırı poligon kabul edilmez. Normalize edilmiş çıktı yazıldıktan sonra tekrar doğrulandı. Geometrik geçerlilik semantik doğruluk veya insan onayı değildir; eksik nesne etiketleri otomatik saptanmış sayılmaz.

Tam kayıtlar ve bozuk satırların orijinal metinleri `pending-review-manifest.json` ve `records/*.json` içinde. Hatalı bir instance varsa görüntünün tamamı candidate dışına alındı; geçersiz satırı düşürüp eksik etiketli eğitim örneği oluşturulmadı. Tüm sorunlu/şüpheli kayıtlar `quarantine.json` içinde listelendi. Dönüşüm: {json.dumps(s['conversion_counts'],ensure_ascii=False)}. İşaretlenen görüntü: {s['flagged_images']}.

## Tekrarlar ve veri sızıntısı

- Aynı dosya SHA256 grubu: {s['byte_duplicate_groups']}.
- Aynı decode edilmiş piksel grubu: {s['pixel_duplicate_groups']}.
- Train/val ortak inferred parent grubu: {s['cross_split_parent_groups']}.
- Train/val ortak tam piksel grubu: {s['cross_split_pixel_groups']}.
- dHash≤4 veya pHash≤6 aday çifti: {s['near_pairs']}; farklı parent: {s['cross_parent_near_pairs']}; train/val arası: **{s['cross_split_near_pairs']}**.

Perceptual hash normal/yatay çevrilmiş görüntü üzerinden hesaplandı. Bunlar kesin kopya kararı değildir; adaylar insan incelemesine ayrıldı. Crop/rotasyon/ağır dönüşümler taramadan kaçabilir. Kaynak grup ayrımı ve bilinen tam kopya kontrolü gelecekteki split için zorunlu. Aynı parent'ın varyantları farklı split'lere konmayacak. Aynı yol/sürüş karesi ilişkileri henüz bilinmediğinden sızıntı yok garantisi verilemez. Tam çift listesi `duplicate-and-leakage-analysis.json` içinde. Mevcut kaynak split'i kayıt amaçlı korundu; temiz nihai train/val/test olarak onaylanmadı.

## Ayrı dönüşüm ve inceleme

Çıkarılmış orijinaller: `{source.relative_to(ROOT).as_posix()}`.
İnceleme/dönüşüm kökü: `{out.relative_to(ROOT).as_posix()}`.
Geçerli kaynak görüntülerin yeni kopyaları ve normalize polygon etiketleri `candidate/images` ve `candidate/labels` altında. `data.audit-only.yaml` yalnızca tek sınıflı denetim alanını tanımlar; configs/data.yaml ve nihai datasets/processed değiştirilmedi. Eğitim manifesti oluşturulmadı.

Galeri: [{out.name}/gallery/index.html](../{out.relative_to(ROOT).as_posix()}/gallery/index.html).
**20 farklı kaynak grubundan ve farklı decode görüntüden 20 örnek**: train/val ve sorunlu örnekleri kapsar; popülasyon için rastgele başarı tahmini değildir. Orijinal görüntü, mevcut geçerli poligonların overlay'i, türetilmiş bounding box ve birleşik maske gösterilir. Instance poligonları JSON'da ayrıdır. Hatalı satırlar geçerli maske gibi gösterilmez.

İnceleme kılavuzu: `{out.relative_to(ROOT).as_posix()}/ANNOTATION_REVIEW_GUIDE.md`.
Galeri kabul/ret/düzeltme notlarını tarayıcıda saklar, kullanıcı adıyla JSON dışa aktarır; dosya veya dataset otomatik yayımlamaz. JSON'u aynı çalışmanın reviews/ klasörüne yeni adla kaydedin.

Pending review: **{s['pending_review']}**. İnsan onaylı: **0**. MobileSAM çalıştırılmadı; mevcut poligonlar kullanıldı. Gerçek model eğitimi başlatılmadı. Nihai iki sınıflı dataset hazır değil.

## Sonraki adım

Galerideki 20 örneği kontrol edin; reddedilecek/düzeltilecek maskeleri not edip review JSON'unu kaydedin. Geçersiz satırlar ve sızıntı adayları ayrıca çözülmeden temiz pilot yayınlanamaz. Bu örneklerin kabulü kalan görüntüleri otomatik onaylamaz. Sonra insan onaylı küçük pothole pilotu, speed_bump kaynakları ve güvenli grup bazlı split ile birleştirme değerlendirilebilir.

Çalıştırılan komut: `.venv/Scripts/python.exe -B scripts/import_farzad_m21a.py --zip datasets/raw/{Path(s['archive']).name} --run-id {out.name}`.
Korunan diğer projelere erişim veya yazma, Git mutasyonu, indirme, CUDA/PyTorch değişikliği yapılmadı.
'''


if __name__ == '__main__':
    main()
