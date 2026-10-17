"""Publish explicitly reviewed records into a NEW dataset directory."""
import argparse
import hashlib
import shutil
from pathlib import Path
from common import read_json, write_json, label_line

def publish(records, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError('Destination must be new')
    prepared = []
    for file in records:
        r = read_json(file)
        if r.get('status') != 'approved' or not r.get('reviewer') or not r.get('reviewed_at'):
            raise ValueError('Explicit signed human review required')
        if r['split'] not in ('train','val','test') or not r.get('group_id') or not r.get('source'):
            raise ValueError('Provenance and split required')
        if bool(r.get('negative')) != (len(r['instances']) == 0):
            raise ValueError('Empty labels require explicit reviewed negative status')
        lines = [label_line(i) for i in r['instances']]
        image = Path(r['image'])
        if not image.is_file():
            raise FileNotFoundError(image)
        prepared.append((r,image,lines))
    if not prepared:
        raise ValueError('No approved records')
    output.mkdir(parents=True)
    manifest = []
    for index,(r,image,lines) in enumerate(prepared):
        key = hashlib.sha256((r['source']+':'+r['source_id']).encode()).hexdigest()[:16] + f'_{index}'
        target = output/'images'/r['split']/(key+image.suffix.lower())
        label = output/'labels'/r['split']/(key+'.txt')
        target.parent.mkdir(parents=True,exist_ok=True)
        label.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(image,target)
        label.write_text('\n'.join(lines),encoding='utf-8')
        manifest.append({**r,'image':target.relative_to(output).as_posix(),
                         'label':label.relative_to(output).as_posix(),
                         'source_image':str(image),'review_record':str(records[index])})
    write_json(output/'manifest.json',manifest)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--records',nargs='+',required=True)
    p.add_argument('--output',required=True)
    a=p.parse_args()
    publish(a.records,a.output)

if __name__ == '__main__': main()
