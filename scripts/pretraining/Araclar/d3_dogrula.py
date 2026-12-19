"""Read-only, version-bound Group 16 D3 verifier. No training or network."""
import hashlib
import json
from collections import Counter
from pathlib import Path

FULL = '44e4f441bcb232c254bb8268454e5e909027c62ddee66edffa1f5db2d59c75e1'
SUBSET = 'fd46635e0dbf5d0106e40d943d4dec638108de0352b9be1828181917b57ed6bf'
REVIEW = '1a47a12e430befcf54c9dbda5fb0e6d7d0f1ff7e565bdce2808669ac54a760db'
PAIR = frozenset(('90403c2aa3104f32e98d782519be03ad89934e6f70fae18eac21972f6ef07421',
                  '54e48dae37e104d730300d0f6b0767cd620f2377c07e529c717ac1a37beb6ddd'))
STATS = {'train':(2227,475,295,1591,1533), 'val':(478,101,206,408,164), 'test':(476,160,63,463,339)}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path, ref):
    raw = path.read_bytes()
    require(digest(raw) == ref, 'SHA-256 mismatch: '+path.name)
    return raw


def distinct(a, b, distance, review):
    return (distance == 4 == review.get('distance')
            and frozenset([a,b]) == PAIR == frozenset(review.get('image_sha256', []))
            and review.get('decision')=='different_scenes'
            and review.get('confirmed_on')=='2026-12-19' and review.get('reviewer')=='CMSE 473 Group 16')


def verify(root, *, full=False):
    import cv2
    import numpy as np
    root = Path(root).resolve()
    ref = FULL if full else SUBSET
    records = json.loads(read(root/'manifest.json',ref))
    proof = json.loads(read(root/'team_review.json', REVIEW))
    read(root/'data.yaml',('b02c07db4f876d609a84e77a2e7afb872849abf7bc695f1e02b4c59662d2c6f5' if full else
                           '5b6216e9ab5477e4c9b943f50c384533793f6d56a0f9c4f3a9f684242bfd013b'))
    splits = ('train','val','test') if full else ('train','val')
    expected = {r[k] for r in records for k in ('image','label')}
    actual = {p.relative_to(root).as_posix() for folder in ('images','labels') for p in (root/folder).rglob('*') if p.is_file()}
    require(expected == actual and len(expected)==2*len(records),'Inventory mismatch')
    images, group_ids, near, counts = set(), {}, [], {s:Counter() for s in splits}
    for r in records:
        i,s,g = r['id'],r['split'],r['group_id']
        require(s in splits and g and group_ids.setdefault(g,s)==s, 'Group leakage: '+i)
        require(r['image']==f'images/{s}/{i}.jpg' and r['label']==f'labels/{s}/{i}.txt',i)
        require(r['status']=='approved' and r['reviewer']==proof['reviewer'] and r['reviewed_at']==proof['attestation_date'], i)
        require(r['origins'] and all(t['pack'] in ('A','B','D','E') and t['source_id'] for t in r['origins']),i)
        im = read(root/r['image'], r['image_sha256'])
        lb = read(root/r['label'], r['label_sha256'])
        frame = cv2.imdecode(np.frombuffer(im, np.uint8), cv2.IMREAD_COLOR)
        require(frame is not None and frame.shape == (640,640,3), i)
        pixels = digest(frame.tobytes())
        require(pixels not in images, 'Duplicate frame: '+i)
        images.add(pixels)
        gray = cv2.resize(cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY),(9,8))
        dh = sum(int(v)<<j for j,v in enumerate((gray[:,1:]>gray[:,:-1]).flatten()))
        near.append((r['image_sha256'],s,dh))
        annotations = []
        boxes = set()
        for obj in r['instances']:
            cid = obj['class_id']
            require(cid in (0,1) and obj['review_outcome'] in ('accepted','corrected_and_accepted'),i)
            row = str(cid)+' '+' '.join(f'{v:.8f}' for p in obj['polygon'] for v in p)+'\n'
            coords = np.array(row.split()[1:],dtype=np.float32).reshape(-1,2)
            require(len(coords)>=3 and np.all((0<=coords)&(coords<=1)) and cv2.contourArea(coords)>0,i)
            box = (cid, *coords.min(axis=0), *coords.max(axis=0))
            require(box not in boxes,'Duplicate box in '+i)
            boxes.add(box)
            counts[s][cid] += 1
            annotations.append(row)
        require(''.join(annotations).encode('ascii')==lb and (not lb)==r['negative'], i)
        if r['negative']:
            require(r['negative_basis']=='desktop_negative_confirmed',i)
            counts[s]['neg'] += 1
        counts[s]['n'] += 1
    matches = 0
    for j,(a,s,dh) in enumerate(near):
        for b,t,other in near[:j]:
            if s!=t and (dist:=(dh^other).bit_count())<=4:
                require(distinct(a,b,dist,proof['scene_review']), 'Unresolved cross-split match: '+a+' '+b)
                matches+=1
    require(matches==1,'Expected reviewed pair missing')
    stats = {}
    for s,c in counts.items():
        fields = (c['n'],sum(t==s for t in group_ids.values()),c['neg'],c[0],c[1])
        require(fields==STATS[s],s)
        stats[s] = dict(zip(('images','groups','negatives','pothole_masks','speed_bump_masks'),fields))
    return dict(valid=True, version=proof['version'], scope='full' if full else 'train_val',
                manifest_sha256=ref, review_sha256=REVIEW, images=len(images), groups=len(group_ids),
                cross_split_groups=0, identical_pixels=0, reviewed_dhash_pairs=matches, unresolved_dhash_pairs=0,
                opencv=cv2.__version__, splits=stats)


if __name__ == '__main__':
    print(json.dumps(verify(Path(__file__).resolve().parents[1]/'D3_Transfer/LukkoTumbo_D3/datasets/Veri_v7'),indent=2))
