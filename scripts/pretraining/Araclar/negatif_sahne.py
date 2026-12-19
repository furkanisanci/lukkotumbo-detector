"""Read the D1 v5 inventory, rank potential leakage checks, embed original JPEGs only."""
import base64, csv, hashlib, io, json, re, sys
from pathlib import Path
from collections import defaultdict, Counter
from PIL import Image
import numpy as np

def sha(buf):
    return hashlib.sha256(buf).hexdigest()

def load_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=';'))

root=Path('Veri_v5')
inventory=root/'03_Kayitlar'/'envanter.csv'
frames={}
features={}
series=defaultdict(list)
negatives=0
for r in load_csv(inventory):
    if 'negative' not in r['flags'].split('|'):continue
    negatives+=1
    m=re.fullmatch(r'(01_4885|02_0036)_filename([0-9]+)_jpg',r['source_name'].lower())
    if not m:continue
    s,num=m.groups()
    k=r['id']
    jpg=(root/r['image_path']).read_bytes()
    txt=(root/r['label_path']).read_bytes()
    assert not txt.strip() and sha(txt)==r['label_sha256'] and r['speed_bump']==r['pothole']=='0'
    assert k not in frames and sha(jpg)==r['image_sha256'] and sha(jpg).startswith(k)
    with Image.open(io.BytesIO(jpg)) as im:
        im.load()
        assert im.format=='JPEG' and im.size==(640,640) and im.getexif().get(274,1)==1
        # Analysis only: compare low-frequency colour and local contrast away from the dashcam clock.
        a=np.array(im.convert('RGB').resize((32,32),Image.Resampling.BOX),dtype=np.float32)[3:29]
        y=a.mean(axis=-1)
        features[k]=(a,(y-y.mean())/max(8,float(y.std())))
    frames[k]=dict(num=int(num),series=s,name=r['source_name'],sha=r['image_sha256'],proposal=r['proposal'],
                   jpg=base64.b64encode(jpg).decode('ascii'))
    series[s].append(k)
assert negatives==564 and len(frames)==501
groups=[]; of={}
for s in sorted(series):
    seq=series[s];seq.sort(key=lambda i:frames[i]['num'])
    assert len(seq)==len(set(frames[i]['num'] for i in seq))
    prev=None
    for i in seq:
        n=frames[i]['num']
        if prev is None or n-prev>20:groups.append([])
        groups[-1].append(i);of[i]=len(groups)-1;prev=n

def gap(a,b):
    rgb,x=features[a];rgb2,y=features[b]
    return float(np.mean(np.abs(rgb-rgb2))/64 + np.mean(np.abs(x-y)))
def task(kind,ids):
    name=kind+'-'+sha('|'.join(ids).encode())[:14]
    return dict(id=name,kind=kind,ids=ids,edges=[],peaks=[])
main=[];other=[];singles=[]
for g in groups:
    if len(g)==1:
        f=frames[g[0]]
        seq=series[f['series']]
        nb=min((i for i in seq if i!=g[0]),key=lambda i:abs(frames[i]['num']-f['num']))
        singles.append(task('neighbor',sorted([g[0],nb],key=lambda i:frames[i]['num'])))
        continue
    edges=[j for j in range(1,len(g)) if frames[g[j]]['proposal']!=frames[g[j-1]]['proposal']]
    case=task('priority' if edges else 'other',g)
    case['edges']=edges
    if len(g)>4:
        # Keep the biggest within-run change, with one additional non-adjacent candidate on long runs.
        scores=sorted(range(1,len(g)),key=lambda j:-gap(g[j-1],g[j]))
        for j in scores:
            if all(abs(j-u)>1 for u in case['peaks']):case['peaks'].append(j)
            if len(case['peaks']) >= (2 if len(g)>=20 else 1):break
    (main if edges else other).append(case)
assert len(main)==22 and sum(len(g['ids']) for g in main)==194
assert len(other)==37 and len(singles)==7
# Similarity across different runs is only a reason to compare, never a scene label.
pairs=defaultdict(list)
for row in load_csv(Path('Veri_v2/03_Kayitlar/benzer_adaylar.csv')):
    a=row['image_a'];b=row['image_b']
    if a not in frames or b not in frames or of[a]==of[b]:continue
    if of[a]>of[b]:a,b=b,a
    pairs[of[a],of[b]].append((int(row['dhash_distance']),a,b))
checks=[]
for ls in pairs.values():
    d,a,b=min(ls)
    if d>2 and frames[a]['series']==frames[b]['series']:continue
    case=task('pair',[a,b])
    case['dHashDistance']=d
    checks.append(case)
checks.sort(key=lambda c:(c['dHashDistance'],c['id']))
cases=main+checks+other+singles
assert len({c['id'] for c in cases})==len(cases)
assert set(frames)=={i for c in cases for i in c['ids']}
manifest=dict(version='D1-negative-scenes-v1',inventory=sha(inventory.read_bytes()),cases=cases,frames=frames)
manifest['key']=sha((manifest['inventory']+json.dumps(cases,sort_keys=True)).encode())
template=Path('Araclar/negatif_sahne.sablon').read_text('utf-8')
assert template.count('%%DATA%%')==1
page=template.replace('%%DATA%%',json.dumps(manifest,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c'))
dest=Path(sys.argv[1])
with dest.open('x',encoding='utf-8',newline='\n') as f:f.write(page)
print(len(frames),Counter(c['kind'] for c in cases),sum(len(c['edges']) for c in main),dest.stat().st_size)
print('priority scenes',[(frames[g['ids'][0]]['num'],len(g['ids']),g['edges'],g['peaks']) for g in main])
