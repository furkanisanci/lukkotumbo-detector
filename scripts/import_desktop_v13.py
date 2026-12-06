"""Offline desktop import adapter. Reads controlled project-local copies only."""
import argparse
import hashlib
import json
import shutil
import stat
import uuid
import zipfile
from pathlib import Path, PurePosixPath
from collections import Counter
from PIL import Image
import yaml
from common import ROOT, write_json, polygon_valid
from import_farzad_m21a import local_path

EXTENSIONS={'.jpg','.jpeg','.png'}

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def safe(path):
    path=local_path(path)
    if not path.is_relative_to(ROOT/'datasets/imports'):raise ValueError('Import reads restricted to controlled datasets/imports copies')
    return path

def unpack(archive):
    marker=archive.parent/'extraction-ready.json'
    if marker.exists():return safe(ROOT/json.loads(marker.read_text())['source'])
    target=safe(archive.parent/('extracted-'+uuid.uuid4().hex))
    with zipfile.ZipFile(archive) as z:
        entries=z.infolist();seen=set()
        if len(entries)>200000 or sum(i.file_size for i in entries)>8*1024**3:raise ValueError('ZIP exceeds import safety budget (200000 entries / 8 GiB)')
        for i in entries:
            if i.orig_filename!=i.filename:raise ValueError('Truncated ZIP name rejected')
            name=i.filename.replace('\\','/');parts=PurePosixPath(name).parts
            if not parts or name.startswith('/') or any(p in ('.','..') or ':' in p or p.endswith((' ','.')) for p in parts):raise ValueError('Unsafe ZIP path')
            if stat.S_ISLNK(i.external_attr>>16):raise ValueError('ZIP symlink rejected')
            # Windows device names, case-insensitive aliases and invalid characters.
            import re
            if any(re.match(r'^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(\.|$)',p,re.I) or any(c in p for c in '<>"|?*\x00') for p in parts):raise ValueError('Unsafe ZIP component')
            key=name.rstrip('/').casefold()
            if key in seen:raise ValueError('Duplicate/case-colliding ZIP entry')
            seen.add(key)
            if i.file_size>1024**3 or i.file_size/max(i.compress_size,1)>1000:raise ValueError('ZIP member exceeds safety budget')
        target.mkdir(exist_ok=False)
        for i in entries:
            dest=safe(target/i.filename.replace('\\','/'))
            if i.is_dir():dest.mkdir(parents=True,exist_ok=True);continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open(i) as src,dest.open('xb') as dst:shutil.copyfileobj(src,dst,1024*1024)
    write_json(marker,{'source':target.relative_to(ROOT).as_posix()})
    return target

def labels_for(image,base):
    rel=image.relative_to(base);parts=list(rel.parts)
    if 'images' in parts:
        parts[parts.index('images')]='labels';return base/Path(*parts).with_suffix('.txt')
    return image.with_suffix('.txt')

def inspect(source):
    source=safe(source)
    if source.is_file():
        if source.suffix.lower()=='.zip':source=unpack(source)
        elif source.suffix.lower()=='.json':
            data=json.loads(source.read_text(encoding='utf-8-sig'))
            if data.get('schema_version')!=1 or not isinstance(data.get('records'),list):raise ValueError('Only LukkoTumbo schema-v1 JSON manifests supported; COCO unsupported')
            for r in data['records']:
                for field in ('image','source_annotation'):
                    p=source.parent/r[field]
                    if not p.resolve().is_relative_to(source.parent.resolve()):raise ValueError('External manifest references escape selected folder')
                    r[field]=safe(p).relative_to(ROOT).as_posix()
                    if not (ROOT/r[field]).is_file():raise ValueError('Missing referenced manifest file: '+field)
            return {'kind':'desktop_manifest','manifest':data,'classes':{},'images':len(data['records']),'entries':[],'errors':[],'splits':dict(Counter(r.get('original_split','unassigned') for r in data['records']))}
        else:raise ValueError('Select image folder, YOLO ZIP or desktop JSON manifest')
    classes={}
    for config in sorted(source.rglob('data.y*ml')):
        data=yaml.safe_load(config.read_text(encoding='utf-8-sig')) or {};names=data.get('names',{})
        if isinstance(names,list):classes.update({str(i):str(v) for i,v in enumerate(names)})
        elif isinstance(names,dict):classes.update({str(k):str(v) for k,v in names.items()})
    entries=[];errors=[];formats=Counter();splits=Counter()
    for image in sorted(source.rglob('*')):
        if image.suffix.lower() not in EXTENSIONS or not image.is_file():continue
        safe(image);rel=image.relative_to(source).as_posix()
        try:
            with Image.open(image) as im:
                w,h=im.size
                if w*h>64_000_000:raise ValueError('Image exceeds 64 megapixel safety limit')
                im.load()
        except Exception as e:errors.append({'image':rel,'reason':'corrupt_image: '+str(e)});continue
        label=labels_for(image,source);rows=[];row_errors=[]
        try:text=label.read_text(encoding='utf-8-sig') if label.is_file() else ''
        except UnicodeError:text='';row_errors.append('Source label is not valid UTF-8; original bytes retained')
        for line in text.splitlines():
            if not line.strip():continue
            try:
                t=line.split();cid=int(t[0]);values=list(map(float,t[1:]));classes.setdefault(str(cid),'class_'+str(cid))
                if cid<0:raise ValueError('Negative source class')
                if len(values)==4:
                    x,y,bw,bh=values;box=[x-bw/2,y-bh/2,x+bw/2,y+bh/2]
                    import math
                    if not all(math.isfinite(v) and 0<=v<=1 for v in box) or bw<=0 or bh<=0:raise ValueError('Invalid detection bbox')
                    rows.append({'source_class_id':str(cid),'box':[box[0]*w,box[1]*h,box[2]*w,box[3]*h],'polygon':[]});formats['detection']+=1
                else:
                    points=list(map(list,zip(values[::2],values[1::2])))
                    if len(points)>1 and points[0]==points[-1]:points.pop()
                    if len(values)%2 or not polygon_valid(points):raise ValueError('Invalid segmentation geometry')
                    rows.append({'source_class_id':str(cid),'box':[],'polygon':points});formats['segmentation']+=1
            except (ValueError,IndexError) as e:row_errors.append(str(e))
        split=next((p for p in image.relative_to(source).parts if p in ('train','val','valid','test')),'unassigned');splits[split]+=1
        entries.append(dict(relative_image=rel,image=image.relative_to(ROOT).as_posix(),image_sha256=digest(image),width=w,height=h,label=label.relative_to(ROOT).as_posix() if label.is_file() else None,original_annotation=text,rows=rows,errors=row_errors,split=split))
    if not entries:raise ValueError('No readable JPG/JPEG/PNG images found; COCO/VOC unsupported')
    used={e['label'] for e in entries if e['label']}
    orphans=[p.relative_to(ROOT).as_posix() for p in source.rglob('*.txt') if p.relative_to(ROOT).as_posix() not in used]
    return dict(kind='yolo' if formats else 'unlabeled_images',source=source.relative_to(ROOT).as_posix(),classes=classes,images=len(entries),discovered_images=len(entries)+len(errors),entries=entries,errors=errors,unpaired_text_files=orphans,splits=dict(splits),formats=dict(formats),missing_or_empty_labels=sum(not e['original_annotation'].strip() for e in entries),malformed_labels=sum(bool(e['errors']) for e in entries))

def register(preview,mapping):
    if not isinstance(mapping,dict) or any(isinstance(v,bool) or not isinstance(v,int) or v not in (0,1) for v in mapping.values()):raise ValueError('Only explicit integer targets 0 and 1 supported')
    for cid in preview['classes']:
        if cid not in mapping or isinstance(mapping[cid],bool) or mapping[cid] not in (0,1):raise ValueError('Explicit target mapping required for source class '+cid)
    identity=hashlib.sha256(json.dumps({'entries':[(e['relative_image'],e['image_sha256'],e['original_annotation']) for e in preview['entries']],'mapping':mapping,'manifest':preview.get('manifest')},sort_keys=True).encode()).hexdigest()[:24]
    folder=safe(ROOT/'datasets/imports/registered'/identity);manifest=folder/'desktop-manifest.json'
    if manifest.exists():return manifest,True
    # A failed attempt may have reserved placeholders; never delete or overwrite them.
    folder.mkdir(parents=True,exist_ok=True);records=[]
    if preview['kind']=='desktop_manifest':records=preview['manifest']['records']
    for e in preview['entries']:
        label=e['label']
        if not label:
            placeholder=folder/'source-labels'/(hashlib.sha256(e['relative_image'].encode()).hexdigest()+'.txt');placeholder.parent.mkdir(exist_ok=True)
            if placeholder.exists():
                if placeholder.read_bytes()!=b'':raise ValueError('Existing placeholder changed; registration stopped')
            else:
                with placeholder.open('x',encoding='utf-8'):pass
            label=placeholder.relative_to(ROOT).as_posix()
        instances=[]
        for i,obj in enumerate(e['rows']):
            instances.append(dict(instance_id=hashlib.sha256((e['relative_image']+':'+str(i)).encode()).hexdigest()[:24],class_id=mapping[obj['source_class_id']],original_class=preview['classes'][obj['source_class_id']],polygon_points=[dict(x=x,y=y) for x,y in obj['polygon']],box_prompt=obj['box'],review_status='pending_review',is_proposal=False,requires_correction=False,source_class_id=obj['source_class_id']))
        records.append(dict(dataset_source='desktop-import/'+identity,source_image_id=e['relative_image'],image=e['image'],source_annotation=label,original_annotation=e['original_annotation'],source_format='segmentation' if instances and all(i['polygon_points'] for i in instances) and not e['errors'] else 'detection',width=e['width'],height=e['height'],image_sha256=e['image_sha256'],instances=instances,negative=False,original_split=e['split'],split=e['split'],similarity_group=identity+':'+e['relative_image'],quarantined=False,quarantine_reasons=[],correction_required=bool(e['errors']),review_status='pending_review',human_review_status='pending_review',import_label_errors=e['errors'],workspace_dataset_id=identity))
    audit=folder/('import-audit-'+uuid.uuid4().hex+'.json')
    write_json(audit,{k:v for k,v in preview.items() if k not in ('entries','manifest')})
    write_json(manifest,dict(schema_version=1,classes_file='configs/annotation_classes.json',records=records,import_dataset_id=identity,training_approval=False))
    return manifest,False

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['inspect','register']);p.add_argument('--source');p.add_argument('--preview');p.add_argument('--mapping',default='{}');p.add_argument('--output',required=True);a=p.parse_args()
    from annotator_sam_job import job_path
    output=job_path(a.output)
    if a.action=='inspect':write_json(output,inspect(ROOT/a.source))
    else:
        manifest,reopened=register(json.loads(job_path(a.preview).read_text(encoding='utf-8-sig')),json.loads(a.mapping))
        write_json(output,dict(manifest=manifest.relative_to(ROOT).as_posix(),already_registered=reopened))
