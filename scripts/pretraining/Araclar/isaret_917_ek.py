from pathlib import Path
import json,csv,hashlib,sys
from birlestir import put,read_labels,sha
root=Path.cwd();v=root/'Veri_v6';out=root/'D1_917_Inceleme'
check=json.loads((out/'kontrol.json').read_bytes())
assert sha((out/'veri.js').read_bytes())==check['viewer']
assert sha((v/'03_Kayitlar/envanter.csv').read_bytes())==check['v6']
with (v/'03_Kayitlar/envanter.csv').open(encoding='utf-8-sig')as f:
 V={r['id']:r for r in csv.DictReader(f,delimiter=';')}
data=json.loads((out/'veri.js').read_text('utf-8').split('=',1)[1].strip()[:-1])
assert len(data)==917
group=[r for r in V.values()if r['grup']==data[65]['group']]
assert len(group)==6 and all(r['bolum']=='test'for r in group)
extra=[]
for num in [710,790,840,700,720]:
 r,=[r for r in group if r['source_name']==f'speedbreakerrefinedone-{num}-_jpg']
 assert (r['son_karar']=='proposal')==(num in [700,720])
 assert r['id']not in {x['id']for x in data}
 new=read_labels((v/r['label_path']).read_bytes())[0]
 extra.append(dict(id=r['id'],name=r['source_name'],path='../Veri_v6/'+r['image_path'],new=new,n=len(new),pack=r['kaynak'],split='test',group=r['grup'],no='D'+str(num)if num not in [700,720]else 'K'+r['kalite_no'],tags=[],event='related'))
hashes={x['id']:[V[x['id']]['image_sha256'],V[x['id']]['label_sha256']]for x in data+extra}
for k,hs in hashes.items():
 assert [sha((v/V[k][s]).read_bytes())for s in ('image_path','label_path')]==hs
info=dict(key=check['v6'],viewer=check['viewer'],extra=extra,hashes=hashes)
put(out/'ek.js','window.detail='+json.dumps(info,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')+';\n')
print('917 +',len(extra),check['v6'])
