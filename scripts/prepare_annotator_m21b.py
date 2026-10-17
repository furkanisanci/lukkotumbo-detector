"""Offline B/C audit and read-only-source desktop manifest adapter; no publishing."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import zipfile

from common import ROOT, write_json
from import_farzad_m21a import safe_member, preflight, local_path, digest, hashes


def read_classes():
    values = json.loads((ROOT/'configs/annotation_classes.json').read_text())
    if [(v['id'], v['name']) for v in values] != [(0, 'pothole'), (1, 'speed_bump')]:
        raise ValueError('Unexpected canonical class configuration')
    return values


def checked_entries(z):
    # Some Roboflow exports contain three byte-identical data.yaml entries.
    # Permit this one precisely bounded metadata case, never conflicting content.
    if len(z.infolist())>20000 or sum(i.file_size for i in z.infolist())>2*1024**3:
        raise ValueError('Archive safety budget exceeded')
    unique, repeated = {}, []
    for info in z.infolist():
        name = safe_member(info).as_posix()
        key = name.casefold()
        if key in unique:
            old = unique[key]
            if name != 'data.yaml' or old.filename != name or z.read(old) != z.read(info):
                raise ValueError('Conflicting/unsafe duplicate archive target')
            repeated.append({'name': name, 'sha256': hashlib.sha256(z.read(info)).hexdigest()})
        else:
            unique[key] = info
    preflight(list(unique.values()))
    return list(unique.values()), repeated


def safe_extract_export(archive, target):
    target = local_path(target)
    if target.exists():
        raise FileExistsError(target)
    with zipfile.ZipFile(archive) as z:
        entries, repeats = checked_entries(z)
        if z.testzip() is not None:
            raise ValueError('ZIP CRC failure')
        target.mkdir(parents=True)
        inventory = []
        for info in entries:
            p = local_path(target / safe_member(info))
            if not p.resolve().is_relative_to(target.resolve()):
                raise ValueError('Archive escape')
            if info.is_dir():
                p.mkdir(parents=True, exist_ok=True)
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            h = hashlib.sha256()
            with z.open(info) as src, p.open('xb') as dst:
                for block in iter(lambda: src.read(1024*1024), b''):
                    dst.write(block); h.update(block)
            inventory.append({'member': info.filename, 'bytes': info.file_size, 'sha256': h.hexdigest()})
    return inventory, repeats


def detect_exports(raw):
    import yaml
    found = {}
    for archive in sorted(Path(raw).glob('*.zip')):
        with zipfile.ZipFile(archive) as z:
            entries, _ = checked_entries(z)
            configs = [i for i in entries if i.filename.endswith('data.yaml')]
            if len(configs) != 1:
                continue
            config = yaml.safe_load(z.read(configs[0]))
            project = config.get('roboflow', {}).get('project')
            if project in ('sb_cw_usbv1', 'speed-bumps-detection-61eef'):
                if project in found:
                    raise ValueError('Multiple exports of one dataset; select version explicitly')
                found[project] = (archive, config)
    if len(found) != 2:
        raise ValueError('Both speed-bump datasets must be present')
    return found


def parse_detection(row, names):
    tokens = row.split()
    if len(tokens) != 5 or not re.fullmatch(r'\d+', tokens[0]):
        raise ValueError('Not a legacy YOLO detection row')
    cid = int(tokens[0])
    if cid not in range(len(names)):
        raise ValueError('Invalid source class ID')
    cx, cy, w, h = map(float, tokens[1:])
    if any(not math.isfinite(v) for v in (cx, cy, w, h)) or min(w, h) <= 0:
        raise ValueError('Invalid bbox size/coordinates')
    box = [cx-w/2, cy-h/2, cx+w/2, cy+h/2]
    if any(v < -1e-9 or v > 1+1e-9 for v in box):
        raise ValueError('BBox outside normalized image')
    return cid, [max(0., min(1., v)) for v in box]


def map_source(name):
    if name in ('Speed Bump', 'Unmarked Bump', 'speed-bump', 'unmarked-speed-bump'):
        return 1
    if name == 'Crosswalk':
        return None
    raise ValueError('Unknown dataset class; no guessed mapping')


def find_layout(source):
    layouts = []
    for original, split in [('train', 'train'), ('valid', 'val'), ('val', 'val'), ('test', 'test')]:
        choices = [(source/original/'images', source/original/'labels'),
                   (source/'images'/original, source/'labels'/original)]
        available = [(a,b) for a,b in choices if a.is_dir()]
        if len(available) > 1:
            raise ValueError('Ambiguous YOLO directory layout')
        if available:
            layouts.append((original, split, *available[0]))
    if not layouts or len({v[1] for v in layouts}) != len(layouts):
        raise ValueError('Missing/ambiguous dataset splits')
    return layouts


def base_record(dataset, source_id, image, annotation, original_split, split):
    return {'dataset_source': dataset, 'source_image_id': source_id,
            'image': image.relative_to(ROOT).as_posix(),
            'source_annotation': annotation.relative_to(ROOT).as_posix(),
            'original_annotation': annotation.read_text(encoding='utf-8-sig') if annotation.is_file() else '',
            'original_split': original_split, 'split': split,
            'similarity_group': dataset + ':' + source_id.split('.rf.')[0],
            'quarantined': False, 'quarantine_reasons': [], 'correction_required': False,
            'human_review_status': 'pending_review', 'review_status': 'pending_review',
            'user_review': None, 'reviewer': '', 'annotation_version': 0,
            'instances': [], 'excluded_objects': [], 'negative': False}


class BKTree:
    def __init__(self): self.root = None
    def add(self, value, index):
        if self.root is None: self.root = [value, [index], {}]; return
        node = self.root
        while True:
            d = (value ^ node[0]).bit_count()
            if not d: node[1].append(index); return
            if d not in node[2]: node[2][d] = [value, [index], {}]; return
            node = node[2][d]
    def query(self, value, distance):
        found=[]; todo=[self.root] if self.root else []
        while todo:
            node=todo.pop(); d=(value^node[0]).bit_count()
            if d <= distance: found.extend(node[1])
            todo.extend(child for edge,child in node[2].items() if d-distance <= edge <= d+distance)
        return found


def import_review(records, review):
    if not review or not Path(review).is_file():
        return {'imported': False, 'reason': 'review JSON missing', 'decisions': 0}
    data = json.loads(Path(review).read_text(encoding='utf-8-sig'))
    if not data.get('reviewer') or not data.get('exported_at') or len(data.get('decisions', [])) != 20:
        raise ValueError('Unsigned/incomplete human review JSON')
    byid={r['source_id']:r for r in data['decisions']}
    if len(byid) != 20: raise ValueError('Duplicate review identities')
    known={r.get('original_source_id'):r for r in records if r['dataset_source'].startswith('farzad')}
    for source_id, decision in byid.items():
        if source_id not in known or decision['review_status'] not in ('reviewed','rejected','needs_correction','pending_review'):
            raise ValueError('Unknown review identity/status')
        r=known[source_id];r['user_review']=decision
        r['human_review_status']=decision['review_status'];r['reviewer']=data['reviewer'];r['human_reviewed_at']=data['exported_at']
        if not r['quarantined'] and not r['correction_required']:r['review_status']=decision['review_status']
    return {'imported': True, 'decisions':20,'statuses':dict(Counter(d['review_status'] for d in data['decisions']))}


def farzad_records(manifest=None):
    source=ROOT/'datasets/staging/farzad-m21a-20261016'
    path=local_path(ROOT/manifest) if manifest else source/'pending-review-manifest-v2.json'
    if not path.is_file() and manifest is None:path=source/'pending-review-manifest.json'
    data=json.loads(path.read_text(encoding='utf-8'))
    result=[]
    for old in data:
        r=base_record('farzad/pothole_segmentation_yolov8/v1',old['source_image_id'],Path(old['image']),Path(old['source_annotation']),old['original_split'],old['split'])
        r.update(original_source_id=old['source_id'],width=old['width'],height=old['height'],source_format='segmentation',
                 similarity_group=old.get('similarity_group_id',old['group_id']),pixel_sha256=old['pixel_sha256'])
        for i,obj in enumerate(old['instances']):
            r['instances'].append({'instance_id':f"{old['source_image_id']}:{i}",'class_id':0,
                'polygon_points':[{'x':x,'y':y} for x,y in obj['polygon']],
                'box_prompt':obj['box'],'original_annotation':r['original_annotation'],
                'review_status':'pending_review','is_proposal':False})
        group=old['group_id']
        if group.startswith('pic-149-'):
            r.update(quarantined=True,review_status='rejected')
            r['quarantine_reasons'].append('explicit_user_rejection_family_pic149; review_file_not_yet_imported')
        if group.startswith('pic-288-'):
            r.update(correction_required=True,review_status='needs_correction')
            r['quarantine_reasons'].append('semantic_boundary_correction_required_pic288')
        if group.startswith(('pic-142-','pic-88-')):
            r.update(quarantined=True,review_status='quarantined')
            r['quarantine_reasons'].append('cross_split_related_family_hold')
        result.append(r)
    return result


def main():
    import cv2
    read_classes()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run-id',required=True)
    parser.add_argument('--review',default='datasets/staging/farzad-m21a-20261016/reviews/farzad-review-1792232336207.json')
    parser.add_argument('--farzad-manifest',help='Explicit local Farzad import manifest; never copied from a historical checkout')
    args=parser.parse_args()
    if not re.fullmatch(r'[a-zA-Z0-9_-]+',args.run_id):raise ValueError('Unsafe run ID')
    out=local_path(ROOT/'datasets/staging'/args.run_id)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True)
    all_records=farzad_records(args.farzad_manifest); summaries=[]; similarities=[]
    trees=[BKTree(),BKTree()]; pixel_owners=defaultdict(list); parent_owners=defaultdict(list)
    phashes=[]
    exports=detect_exports(ROOT/'datasets/raw')
    for project,(archive,config) in exports.items():
        prov=config['roboflow']; names=config['names']
        if isinstance(names,dict):names=[names[i] for i in range(len(names))]
        if len(names)!=config['nc']:raise ValueError('Inconsistent class count')
        mapping={i:map_source(n) for i,n in enumerate(names)}
        target=ROOT/'datasets/raw'/(args.run_id+'-'+project+'-extracted')
        before=digest(archive)
        inventory,duplicate_metadata=safe_extract_export(archive,target)
        source=next(target.rglob('data.yaml')).parent
        stats=Counter(); classes=Counter(); errors=[]; records=[]; labels_seen=set()
        for original,split,imgdir,labdir in find_layout(source):
            for image in sorted(imgdir.iterdir()):
                if image.suffix.lower() not in ('.jpg','.jpeg','.png','.bmp','.webp'):raise ValueError('Unexpected image file')
                label=labdir/(image.stem+'.txt');stats['images/'+split]+=1
                r=base_record(f"{prov['workspace']}/{project}/v{prov['version']}",image.stem,image,label,original,split)
                r.update(source_format='detection',license=prov.get('license'),source_url=prov.get('url'))
                frame=cv2.imread(str(image))
                if frame is None:
                    errors.append({'image':r['image'],'reason':'corrupt_image'});stats['corrupt_images']+=1
                    r['quarantined']=True;r['quarantine_reasons'].append('corrupt_image')
                    records.append(r);continue
                h,w=frame.shape[:2];r.update(width=w,height=h)
                r['pixel_sha256']=hashlib.sha256(frame.tobytes()+str(frame.shape).encode()).hexdigest()
                r['image_sha256']=digest(image)
                if not label.is_file():
                    stats['missing_labels']+=1;r['quarantined']=True;r['quarantine_reasons'].append('missing_label')
                else:
                    labels_seen.add(label)
                    for line_no,row in enumerate(r['original_annotation'].splitlines(),1):
                        if not row.strip():continue
                        stats['annotation_rows']+=1
                        try:
                            cid,box=parse_detection(row,names);classes[names[cid]]+=1
                            if mapping[cid] is None:
                                r['excluded_objects'].append({'source_class':names[cid],'original_row':row});continue
                            x1,y1,x2,y2=box
                            r['instances'].append({'instance_id':image.stem+':'+str(line_no),'class_id':mapping[cid],
                                'polygon_points':[],'box_prompt':[x1*w,y1*h,x2*w,y2*h],
                                'original_annotation':row,'original_class':names[cid],
                                'review_status':'pending_review','is_proposal':True})
                        except ValueError as e:
                            stats['invalid_rows']+=1;r['quarantined']=True;r['quarantine_reasons'].append('invalid_detection_row')
                            errors.append({'image':r['image'],'line':line_no,'reason':str(e)})
                    if not r['original_annotation'].strip():stats['empty_labels']+=1
                if not r['instances']:
                    r['quarantined']=True;r['quarantine_reasons'].append('no_target_annotation_not_confirmed_negative')
                variants=hashes(frame);index=len(phashes);phashes.append((r,variants))
                matches=set()
                for dh,ph in variants:
                    matches.update(trees[0].query(dh,4));matches.update(trees[1].query(ph,6))
                for previous in sorted(matches):
                    other,oldvariants=phashes[previous]
                    dh=min((a[0]^b[0]).bit_count() for a in variants for b in oldvariants)
                    ph=min((a[1]^b[1]).bit_count() for a in variants for b in oldvariants)
                    cross_source=other['dataset_source']!=r['dataset_source'];cross_split=other['split']!=r['split']
                    if cross_split or cross_source:
                        for rec in (r,other):
                            rec['quarantined']=True
                            if 'similarity_cross_split_or_source_requires_review' not in rec['quarantine_reasons']:
                                rec['quarantine_reasons'].append('similarity_cross_split_or_source_requires_review')
                    similarities.append({'a':other['image'],'b':r['image'],'cross_source':cross_source,
                        'cross_split':cross_split,'dhash':dh,'phash':ph})
                for dh,ph in variants:trees[0].add(dh,index);trees[1].add(ph,index)
                pixel_owners[r['pixel_sha256']].append(r);parent_owners[r['similarity_group']].append(r)
                records.append(r)
                if len(records)%500==0:print(project,len(records),'images',flush=True)
        orphan=[str(p.relative_to(source)) for p in source.glob('**/labels/*.txt') if p not in labels_seen]
        # glob above handles split/labels; include labels/split layout too.
        for p in (source/'labels').rglob('*.txt') if (source/'labels').exists() else []:
            if p not in labels_seen:orphan.append(p.relative_to(source).as_posix())
        assert before==digest(archive)
        assert all(digest(target/e['member'])==e['sha256'] for e in inventory)
        write_json(out/(project+'-source-inventory.json'),inventory)
        summaries.append({'archive':archive.name,'archive_bytes':archive.stat().st_size,'sha256':before,
            'project':project,'version':prov['version'],'license':prov.get('license'),'source_url':prov.get('url'),
            'crc':'passed','duplicate_identical_yaml_entries_collapsed':len(duplicate_metadata),
            'source_classes':names,'mapping':mapping,'counts':dict(stats),'class_instances':dict(classes),
            'orphan_labels':orphan,'errors':errors,'images':len(records)})
        all_records.extend(records)
    exact=[];families=[]
    for collection,label in [(pixel_owners,'exact_decoded_duplicate'),(parent_owners,'augmentation_family')]:
        for group in collection.values():
            if len(group)<2:continue
            cross=len({r['split'] for r in group})>1 or len({r['dataset_source'] for r in group})>1
            if cross:
                for r in group:
                    r['quarantined']=True
                    if label+'_cross_split' not in r['quarantine_reasons']:r['quarantine_reasons'].append(label+'_cross_split')
            entry={'images':[r['image'] for r in group],'cross_split_or_source':cross}
            (exact if label.startswith('exact') else families).append(entry)
    # Expand holds across all inferred siblings even when only one variant matched.
    for group in parent_owners.values():
        if any(r['quarantined'] for r in group):
            for r in group:
                r['quarantined']=True
                if 'family_hold' not in r['quarantine_reasons']:r['quarantine_reasons'].append('family_hold')
    review=import_review(all_records,ROOT/args.review)
    for r in all_records:
        if r['quarantined'] and r['review_status']!='rejected':r['review_status']='quarantined'
    write_json(out/'desktop-manifest.json',{'schema_version':1,'classes_file':'configs/annotation_classes.json','records':all_records})
    write_json(out/'speed-bump-audit.json',{'datasets':summaries,'near_pairs':similarities,
        'exact_groups':exact,'parent_groups':families,'heuristic':'dHash<=4 OR pHash<=6, normal+horizontal flip; no guarantee against crop/video leakage',
        'review_import':review,'quarantined':sum(r['quarantined'] for r in all_records),
        'approved_for_training':0,'training_started':False})
    print(json.dumps({'datasets':[{k:v for k,v in d.items() if k not in ('errors','orphan_labels')} for d in summaries],
        'records':len(all_records),'near_pairs':len(similarities),'exact_groups':len(exact),
        'review_import':review,'output':out.relative_to(ROOT).as_posix()},ensure_ascii=False,indent=2))


if __name__=='__main__':main()
