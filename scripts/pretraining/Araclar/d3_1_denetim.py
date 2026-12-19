"""Read the fixed, private D1 snapshot. Write evidence only, never training approval."""
from pathlib import Path
import collections
import csv
import json
import sys
import zipfile

import io
from PIL import Image
from birlestir import checksum, put, read_labels, sha, writecsv

import cv2
import numpy as np

BASE = Path(__file__).resolve().parents[1]
V7 = BASE / 'Veri_v7'
V2 = BASE / 'Veri_v2/03_Kayitlar'
V6 = BASE / 'Veri_v6/03_Kayitlar'
V = V7 / '03_Kayitlar'
INVENTORY = '1bb2bbe26c5bd45de0994ce0a98a79bfe3765bd55f2aa2a152d1618ed52c6db6'
OUT = BASE / 'D3_1_Kontrol'
SPLITS = ['train', 'val', 'test']


def require(condition, context):
    if not condition:
        raise ValueError(context)


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def table(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def unique(data, key):
    index = {x[key]: x for x in data}
    require(len(index) == len(data), key)
    return index


def decisions(r, quality, changes, final):
    i = r['id']
    item = final.get(i) or changes.get(i) or quality.get(i)
    if not item:
        require(r['son_karar'] == 'pending' and r['label_sha256'] == r['v5_label_sha256'], i)
        return 'source_negative' if r['negative'] == '1' else 'positive_unmatched'
    require(item['imageSha256'] == r['image_sha256'], i)
    require(item['answer'] == r['son_karar'] and item['answer'] in {'keep','proposal','original'}, i)
    require(item['labelSha256'] == r['v6_label_sha256' if i in final else 'v5_label_sha256'], i)
    accepted = item['option'] if item['answer'] == 'proposal' else item['labelSha256']
    require(accepted == r['label_sha256'] and r['negative'] == '0', i)
    return 'mask_decision'


def source_check(index):
    matches = collections.defaultdict(list)
    with zipfile.ZipFile(V2 / 'orijinal_metadata.zip') as archive:
        for t in table(V2 / 'kaynaklar.csv'):
            i, pack = t['id'], t['pack']
            r = index.get(i)
            if not r or pack not in r['v5_packs'].split('+') or t['label_sha256'] != r['v5_label_sha256']:
                continue
            require(pack in {'A','B','D','E'}, pack)
            name = pack + '/' + t['source_id'] + '.json'
            m = json.loads(archive.read(name))
            require(m['state'] == 'complete' and m['image_sha256'] == t['image_sha256'] == r['image_sha256'], name)
            require(m['label_sha256'] == t['label_sha256'], name)
            require(m['desktop_negative_confirmed'] == (r['negative'] == '1'), name)
            require(m['training_approval'] is False and m['review_status'] == 'pending_review', name)
            matches[i].append({'pack':pack, 'source_id':t['source_id'], 'source_image': t['source'],
                               'original_split':t['split'], 'revision':m['revision']})
    require(set(index) == set(matches), 'source coverage')
    return matches


def audit():
    require(checksum(V / 'envanter.csv') == INVENTORY, 'inventory SHA')
    for key, value in load(V / 'kontrol.json')['checksums'].items():
        require(checksum(V7 / key) == value, key)
    index = unique(table(V / 'envanter.csv'), 'id')
    require(len(index) == 3181, 'inventory count')
    for d, key in [('images','image_path'), ('labels','label_path')]:
        disk = {p.relative_to(V7).as_posix() for p in (V7 / d).rglob('*') if p.is_file()}
        require(disk == {r[key] for r in index.values()}, d)
    quality = unique(load(V6 / 'kalite_kararlari.json')['decisions'], 'imageId')
    changes = unique(load(V6 / 'duzeltme_kararlari.json')['decisions'], 'id')
    final = unique(load(V / 'son_6_kararlari.json')['decisions'], 'id')
    matches = source_check(index)
    groups, decoded, d_hashes = {}, set(), {}
    evidence, drafts = [], []
    counts = {s:collections.Counter() for s in SPLITS}
    for i, r in index.items():
        s, group = r['bolum'], r['grup']
        require(s in counts and group and groups.setdefault(group,s) == s, i)
        require(r['training_approval'] == 'False' and set(r['v5_packs'].split('+')) <= {'A','B','D','E'}, i)
        require(r['image_path'] == f'images/{s}/{i}.jpg' and r['label_path'] == f'labels/{s}/{i}.txt', i)
        im = (V7 / r['image_path']).read_bytes()
        lb = (V7 / r['label_path']).read_bytes()
        require(sha(im) == r['image_sha256'] and sha(lb) == r['label_sha256'], i)
        with Image.open(io.BytesIO(im)) as img:
            size = img.size
            require(size == (640,640) and img.format == 'JPEG', i)
            pixel_id = sha(img.convert('RGB').tobytes())
        require(pixel_id == r['pixel_sha256'] and pixel_id not in decoded, i)
        decoded.add(pixel_id)
        frame = cv2.imdecode(np.frombuffer(im, np.uint8), cv2.IMREAD_COLOR)
        require(frame is not None, i)
        gray = cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(9,8))
        d_hashes[i] = sum(int(v) << j for j,v in enumerate((gray[:,1:] > gray[:,:-1]).flatten()))
        rows, rect, invalid, _ = read_labels(lb)
        cls = collections.Counter(line[0] for line in rows)
        require(not invalid and (cls[0],cls[1],rect) == tuple(int(r[k]) for k in ('pothole','speed_bump','rectangles')), i)
        require(bool(rows) != (r['negative'] == '1'), i)
        formatted = [str(line[0]) + ' ' + ' '.join(f'{v:.8f}' for v in line[1:]) for line in rows]
        canonical = ''.join(line + '\n' for line in formatted).encode()
        check, _, bad, _ = read_labels(canonical)
        require(not bad and len(check) == len(rows), i)
        fmt_changed = [x.split() for x in lb.decode('utf-8-sig').splitlines()] != [x.split() for x in formatted]
        decision = decisions(r, quality, changes, final)
        counts[s].update(images=1, pothole=cls[0], speed_bump=cls[1], rectangles=rect,
                         negative=int(not rows), format_change=int(fmt_changed),
                         unmatched_masks=len(rows) if decision == 'positive_unmatched' else 0)
        counts[s][decision] += 1
        proof = dict(id=i, split=s, group_id=group, image=r['image_path'], label=r['label_path'],
                     image_sha256=sha(im), label_sha256=sha(lb), source_packs='+'.join(sorted(t['pack'] for t in matches[i])),
                     pothole=cls[0], speed_bump=cls[1], negative=int(not rows), evidence=decision,
                     decision=r['son_karar'], status='pending_review', training_approval=False)
        evidence.append(proof)
        drafts.append({**proof, 'negative':not rows, 'reviewer':None, 'reviewed_at':None,
                       'source':'LukkoTumbo-D1-v7', 'origins':matches[i], 'v5_label_sha256':r['v5_label_sha256'],
                       'canonical_8dp_sha256':sha(canonical), 'size':size,
                       'instances':[dict(class_id=l[0], polygon=list(zip(l[1::2], l[2::2]))) for l in rows]})
    for s in counts:
        counts[s]['groups'] = sum(g == s for g in groups.values())
    require(len(groups) == 736, 'group count')
    require([counts[s]['images'] for s in SPLITS] == [2227,478,476], 'split counts')
    pairs = []
    items = list(d_hashes.items())
    for j,(a,x) in enumerate(items):
        for b,y in items[:j]:
            if index[a]['bolum'] != index[b]['bolum'] and (x ^ y).bit_count() <= 4:
                pairs.append(dict(distance=(x ^ y).bit_count(), images=[
                    {key:index[t][key] for key in ['id','bolum','image_sha256','image_path']} for t in (a,b)],
                    decision='pending_human_resolution', reviewer=None, reviewed_at=None))
    stats = dict(version='Veri_v7', inventory_sha256=INVENTORY, training_approval=False,
                 scope='Independent D3.1 evidence check only', counts=counts, source_matches=sum(map(len,matches.values())),
                 opencv=cv2.__version__, duplicate_pixels=len(index)-len(decoded), groups=len(groups),
                 cross_split_groups=0, cross_split_dhash=pairs)
    print(json.dumps(stats, indent=2))
    OUT.mkdir(exist_ok=False)
    put(OUT / 'kontrol.json', json.dumps(stats,indent=2))
    put(OUT / 'inceleme_taslagi.json', json.dumps(drafts,ensure_ascii=False))
    writecsv(OUT / 'kanitlar.csv',evidence,list(evidence[0]))
    tv = [r for r in evidence if r['split'] in ('train','val')]
    writecsv(OUT / 'aday_train_val.csv',tv,list(tv[0]))


if __name__ == '__main__':
    audit()
