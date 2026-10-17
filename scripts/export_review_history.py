"""Export small portable review JSON copies; original datasets/revisions stay untouched."""
import argparse
import hashlib
import json
from pathlib import Path, PureWindowsPath
import re
from common import ROOT, write_json

def write_portable(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x',encoding='utf-8',newline='\n') as f:json.dump(data,f,ensure_ascii=False,indent=2,allow_nan=False)


def portable(value):
    if isinstance(value, dict):return {k:portable(v) for k,v in value.items()}
    if isinstance(value, list):return [portable(v) for v in value]
    if not isinstance(value, str):return value
    normalized=value.replace('\\','/'); prefix=ROOT.as_posix()
    if normalized.casefold().startswith(prefix.casefold()+'/'):return normalized[len(prefix)+1:]
    if normalized.casefold()==prefix.casefold():return '${PROJECT_ROOT}'
    value=value.replace(str(ROOT),'${PROJECT_ROOT}').replace(prefix,'${PROJECT_ROOT}')
    if re.search(r'(?i)[a-z]:[/\\]+Users[/\\]+',value):raise ValueError('Unresolved personal path in review; manual review required')
    return value


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True);a=p.parse_args()
    out=(ROOT/a.output).resolve()
    if not out.is_relative_to(ROOT/'review-history') or out.exists():raise ValueError('Use a new review-history subdirectory')
    sources=sorted((ROOT/'annotations/desktop-review').glob('*/v*.json'))
    raw=ROOT/'datasets/staging/farzad-m21a-20261016/reviews/farzad-review-1792232336207.json'
    if raw.is_file():sources.append(raw)
    prepared=[]
    for source in sources:
        data=portable(json.loads(source.read_text(encoding='utf-8-sig')))
        if source.is_relative_to(ROOT/'annotations'):
            relative=Path('revisions')/source.parent.name/source.name
            identity=data['dataset_source']+':'+data['source_image_id']
            if hashlib.sha256(identity.encode()).hexdigest()!=source.parent.name:raise ValueError('Revision identity mismatch')
        else:relative=Path('farzad-review.json')
        prepared.append((source,relative,data))
    out.mkdir(parents=True,exist_ok=False);entries=[]
    for source,relative,data in prepared:
        write_portable(out/relative,data)
        entries.append({'source':source.relative_to(ROOT).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
                        'portable_file':relative.as_posix(),'portable_sha256':hashlib.sha256((out/relative).read_bytes()).hexdigest()})
    write_portable(out/'index.json',{'schema_version':1,'includes_images':False,'revisions_are_drafts_not_approval':True,
        'restore_requires_matching_dataset':True,'entries':entries})
    print(json.dumps({'output':out.relative_to(ROOT).as_posix(),'files':len(entries),'originals_modified':False}))

if __name__=='__main__':main()
