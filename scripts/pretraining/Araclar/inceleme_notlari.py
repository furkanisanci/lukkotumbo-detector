"""Add local audit flags and an optional scene-group shortlist. Never write into source data."""
from pathlib import Path
import collections,csv,json,sys,hashlib
from birlestir import put,writecsv

root=Path(sys.argv[1])
logs=root/'03_Kayitlar'
def table(f):
    with (logs/f).open('r',encoding='utf-8-sig',newline='') as h:
        return list(csv.DictReader(h,delimiter=';'))
src=table('kaynaklar.csv')
records=table('envanter.csv')
lookup={r['id']:r for r in records}
groups=collections.defaultdict(list)
marks={}
for row in records:
    i=row['id']
    groups[row['group']].append(row)
    stem=row['source_name'].split('-_')[0]
    if stem in ['pic-142','pic-88','pic-288','pic-149']:
        marks[i]='history'
    if stem=='pic-272' and 'mixed' in row['flags']:
        marks[i]='classCheck'
for s in src:
    if s['review']=='approved_for_training' and s['approved']=='False':
        marks.setdefault(s['id'],'statusCheck')
field=['id','area','packs','group','source_name','image_path','flags','check']
writecsv(logs/'ek_kontroller.csv',[dict(lookup[k],check=v) for k,v in marks.items()],field)
put(logs/'ek_kontroller.js','const D1_EXTRA='+json.dumps(marks)+';\n')
# Contingency only. Preserve the full draft. Do not select by looking at model outputs.
cand=[g for g,v in groups.items() if all(r['area']=='merged' and r['proposal']=='train' and
        r['packs']=='E' and 'mixed' not in r['flags'] and 'pothole' in r['flags'] and
        'family' not in r['flags'] and r['id'] not in marks for r in v)]
cand.sort(key=lambda g:hashlib.sha256(('D1-audit-18-dec-'+g).encode()).hexdigest())
extra=[r for g in cand[:25] for r in groups[g]]
writecsv(logs/'istege_bagli_test_adaylari.csv',extra,['id','group','group_size','source_name','proposal','image_path'])
print(len(cand),'groups eligible;',len(extra),'images in 25 suggested groups;',collections.Counter(marks.values()))
