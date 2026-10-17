import argparse
import hashlib
from collections import Counter
from pathlib import Path
from common import read_json, write_json, polygon_valid

def validate(root):
    import cv2
    root=Path(root).resolve()
    errors=[]; counts=Counter(); hashes={}; groups={}; seen=set(); near=[]
    manifest=root/'manifest.json'
    if not manifest.exists():
        return {'valid':False,'errors':['manifest.json missing'],'images':0}
    records=read_json(manifest)
    for r in records:
        name=r.get('image',''); split=r.get('split')
        image=(root/name).resolve(); label=(root/r.get('label','')).resolve()
        if not image.is_relative_to(root) or not label.is_relative_to(root):
            errors.append(f'{name}: path outside dataset'); continue
        if name in seen: errors.append(f'{name}: duplicate manifest entry')
        seen.add(name)
        if split not in ('train','val','test'): errors.append(f'{name}: invalid split')
        if Path(name).parts[:2] != ('images',split) or Path(r.get('label','')).parts[:2] != ('labels',split):
            errors.append(f'{name}: manifest split differs from directory')
        if r.get('status')!='approved' or not r.get('reviewer') or not r.get('reviewed_at'):
            errors.append(f'{name}: review missing')
        group=(r.get('source'),r.get('group_id'))
        if not all(group): errors.append(f'{name}: provenance missing')
        if group in groups and groups[group]!=split: errors.append(f'{name}: drive/group leakage')
        groups[group]=split
        frame=cv2.imread(str(image))
        if frame is None: errors.append(f'{name}: corrupt/missing image'); continue
        digest=hashlib.sha256(frame.tobytes()+str(frame.shape).encode()).hexdigest()
        if digest in hashes: errors.append(f'{name}: duplicate decoded image with {hashes[digest]}')
        hashes[digest]=name
        gray=cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(9,8))
        dh=(gray[:,1:]>gray[:,:-1]).flatten()
        near.append((name,split,sum(int(v)<<i for i,v in enumerate(dh))))
        if not label.is_file(): errors.append(f'{name}: missing label'); continue
        rows=label.read_text(encoding='utf-8').splitlines()
        if not rows and r.get('negative') is not True: errors.append(f'{name}: unreviewed negative')
        if rows and r.get('negative'): errors.append(f'{name}: negative with objects')
        for row in rows:
            try:
                fields=row.split(); cid=int(fields[0]); coords=list(map(float,fields[1:]))
                if cid not in (0,1) or len(coords)%2 or not polygon_valid(list(zip(coords[::2],coords[1::2]))):
                    raise ValueError()
                counts[f'{split}/{cid}']+=1
            except (ValueError,IndexError): errors.append(f'{name}: invalid polygon row')
        from common import label_line
        try:
            expected=[label_line(i) for i in r['instances']]
            if [line.split() for line in expected] != [line.split() for line in rows]:
                errors.append(f'{name}: labels differ from reviewed manifest')
        except (KeyError,ValueError,TypeError): errors.append(f'{name}: invalid reviewed instances')
    disk_images={p.relative_to(root).as_posix() for p in (root/'images').rglob('*') if p.is_file()}
    if disk_images!=seen: errors.append('Image inventory differs from manifest')
    listed_labels={r.get('label') for r in records}
    disk_labels={p.relative_to(root).as_posix() for p in (root/'labels').rglob('*.txt')}
    if listed_labels!=disk_labels: errors.append('Orphan/missing label inventory')
    suspected=[]
    for i,(name,split,dh) in enumerate(near):
        for other,other_split,other_dh in near[:i]:
            if split!=other_split and (dh^other_dh).bit_count()<=4:
                suspected.append([name,other])
    if suspected: errors.append('Cross-split perceptual similarity requires human resolution')
    for split in ('train','val','test'):
        if not any(r.get('split')==split for r in records): errors.append(f'Empty split: {split}')
    for split in ('train','val'):
        for cid in (0,1):
            if not counts[f'{split}/{cid}']: errors.append(f'Class missing: {split}/{cid}')
    return {'valid':not errors,'errors':errors,'images':len(records),'instances':dict(counts),
            'suspected_leakage':suspected,'note':'dHash is a heuristic; source drive groups remain mandatory'}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',required=True); p.add_argument('--output',required=True)
    a=p.parse_args(); report=validate(a.root); write_json(a.output,report)
    print(report); raise SystemExit(0 if report['valid'] else 1)

if __name__=='__main__': main()
