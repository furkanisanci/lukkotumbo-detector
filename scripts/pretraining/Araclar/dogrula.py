"""Independent byte checks from local copies through the D1 inventory and review screen."""
import csv, json, zipfile, hashlib, sys, itertools
from pathlib import Path
from collections import defaultdict, Counter

base=Path(sys.argv[1])
logs=base/'03_Kayitlar'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(n):
    with (logs/(n+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=';'))
stats=json.loads((logs/'sayim.json').read_text('utf-8'))
inputs=load('arsivler')
src=load('kaynaklar')
index=load('envanter')
withdrawn=load('geri_cekilenler')
cards=json.loads((logs/'inceleme_verisi.js').read_text('utf-8').removeprefix('const D1=').rstrip(';\n'))
assert len(cards)==len(index)==stats['all']['total']==len(set(i['image_sha256'] for i in index))
assert len(src)==stats['received']
provenance=defaultdict(list)
outfiles=set()
with zipfile.ZipFile(logs/'orijinal_metadata.zip') as mz:
    assert len(mz.namelist())==len(src)+len(withdrawn)
    for a in inputs:
        p=base.parent/'Girdi_Kopyalari'/a['name']
        code=a['pack']
        assert sha(p.read_bytes())==a['sha256']
        with zipfile.ZipFile(p) as z:
            assert len([n for n in z.namelist() if n.endswith('.jpg')])==len([n for n in z.namelist() if n.endswith('.txt')])==int(a['pairs'])
            for n in z.namelist():
                if n.endswith('.json'):assert z.read(n)==mz.read(code+'/'+Path(n).name)
            for x in src:
                if x['pack']!=code:continue
                for field in ('image','label'):
                    b=(base/x[field+'_path']).read_bytes()
                    assert sha(b)==x[field+'_sha256']==sha(z.read(x['entry_'+field]))
                    outfiles.add(x[field+'_path'])
                provenance[x['id']].append(x)
        print('Matched source',a['name'],a['pairs'],flush=True)
files={p.relative_to(base).as_posix() for folder in ('01_Birlesik','02_Inceleme') for p in (base/folder).rglob('*') if p.suffix in ('.jpg','.txt')}
assert files==outfiles
group_splits=defaultdict(set)
for c,item in zip(cards,index):
    assert item['id']==c['i'] and c['x']==item['image_path']
    records=provenance[c['i']]
    assert len(records)==len(c['v']) and sorted(v['l'] for v in c['v'])==sorted(r['label_path'] for r in records)
    for v in c['v']:
        lines=(base/v['l']).read_text('utf-8-sig').splitlines()
        assert v['r']==[list(map(float,row.split())) for row in lines if row.strip()]
    group_splits[c['g']].add(c['d'])
    if len(set(r['label_sha256'] for r in records))>1:assert c['a']==1
    if 'test' in c['o']:assert c['d']=='test'
    if 'val' in c['o']:assert c['d']!='train'
assert all(len(s)==1 for s in group_splits.values())
print('PASS: all original JPG, TXT and JSON bytes match. No unexpected media, incomplete pairs, unresolved label choices or split-group overlaps in the draft.',flush=True)
