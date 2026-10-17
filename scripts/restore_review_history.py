"""Dry-run by default; restore reviewed JSON into a matching local dataset, never overwrite."""
import argparse
import hashlib
import json
from pathlib import Path
from common import ROOT, write_json
from import_farzad_m21a import local_path


def prepare(index, manifest):
    base=local_path(index).parent
    history=json.loads(Path(index).read_text(encoding='utf-8'))
    records=json.loads(local_path(manifest).read_text(encoding='utf-8'))['records']
    known={r['dataset_source']+':'+r['source_image_id']:r for r in records}; jobs=[]
    for entry in history['entries']:
        source=local_path(base/entry['portable_file'])
        if not source.is_relative_to(base):raise ValueError('History traversal rejected')
        content=source.read_bytes()
        if hashlib.sha256(content).hexdigest()!=entry['portable_sha256']:raise ValueError('History checksum mismatch')
        data=json.loads(content)
        if not entry['portable_file'].startswith('revisions/'):continue
        identity=data['dataset_source']+':'+data['source_image_id'];record=known.get(identity)
        if not record or data['original_annotation']!=record['original_annotation']:raise ValueError('Missing/mismatched original annotation')
        for field in ('image','source_annotation'):
            if not local_path(ROOT/record[field]).is_file():raise ValueError('Matching source files must be supplied manually')
            data[field]=record[field]
        key=hashlib.sha256(identity.encode()).hexdigest()
        destination=local_path(ROOT/'annotations/desktop-review'/key/f"v{data['annotation_version']:08d}.json")
        if destination.exists():raise FileExistsError('Existing revision preserved; resolve conflict manually')
        jobs.append((destination,data))
    return jobs


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',required=True);p.add_argument('--manifest',required=True);p.add_argument('--apply',action='store_true');a=p.parse_args()
    jobs=prepare(local_path(ROOT/a.index),local_path(ROOT/a.manifest))
    if a.apply:
        for target,data in jobs:write_json(target,data)
    print(json.dumps({'mode':'apply' if a.apply else 'dry_run','revision_count':len(jobs),'overwrite_allowed':False}))

if __name__=='__main__':main()
