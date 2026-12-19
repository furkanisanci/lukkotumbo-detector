"""D1 final six. From the private D1 root: python -B Araclar/veri_v7.py SIX_JSON PREVIOUS_JSON [check|build|verify]."""
if not __debug__:raise RuntimeError('Enable assertion checks')
from pathlib import Path
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv,hashlib,json,sys,io,base64,os
from PIL import Image
from html import escape
sys.path.insert(0,str(Path.cwd()/'Araclar'))
from birlestir import read_labels,put,writecsv
def unique(pairs):
 d=dict(pairs)
 assert len(d)==len(pairs)
 return d
def parse(data):return json.loads(data,object_pairs_hook=unique)
def read(p):return parse(p.read_bytes())
def sha(data):return hashlib.sha256(data).hexdigest()
def checksum(p):return sha(p.read_bytes())
def canonical(j):return json.dumps(j,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
def rows(p):
 with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f,delimiter=';'))
def byid(items):return unique([(r['id'],r)for r in items])
def txt(polys):return (''.join(str(p[0])+' '+' '.join(str(x)for x in p[1:])+'\n'for p in polys)).encode('ascii')
def validate(data):
 ps,rect,bad,norm=read_labels(data)
 assert not bad and len(norm)==len(set(norm))
 boxes=[(p[0],min(p[1::2]),min(p[2::2]),max(p[1::2]),max(p[2::2]))for p in ps]
 assert len(set(boxes))==len(boxes)
 return ps,rect
root=Path.cwd()
v6=root/'Veri_v6';previous=v6/'03_Kayitlar'
v7=root/'Veri_v7';reg=v7/'03_Kayitlar'
qa=root/'D1_Son6_Kontrol'
infile,earlier=map(Path,sys.argv[1:3])
mode=sys.argv[3] if len(sys.argv)>3 else 'check'
assert mode in ('check','build','verify')
decision,prior=read(infile),read(earlier)
origin=read(previous/'kontrol.json')
assert all((v6/f).resolve().is_relative_to(v6) and checksum(v6/f)==digest for f,digest in origin['checksums'].items())
V=byid(rows(previous/'envanter.csv'))
ctrl=read(qa/'kontrol.json')
html=(root/'D1_Son_6_Karari.html').read_bytes()
assert sha(html)==ctrl['html'] and checksum(qa/'oneriler.json')==ctrl['proposals']
def section(tag):return parse(html.split(b'id="'+tag.encode()+b'" type="application/json">',1)[1].split(b'</script>',1)[0])
payload=section('data')
assert payload==read(qa/'oneriler.json')
assert payload['version']==decision['version']==ctrl['version']=='D1-final-six-v1'
assert payload['key']==decision['key']==ctrl['key']==sha(canonical({k:v for k,v in payload.items()if k!='key'}))
assert payload['inventory']==decision['inventory']==ctrl['inventory']==prior['inventory']==checksum(previous/'envanter.csv')
assert decision['viewer']==payload['viewer']==prior['viewer']==checksum(root/'D1_917_Inceleme'/'veri.js')
assert payload['decisionsSha']==decision['decisionsSha']==ctrl['decisionsSha']==checksum(earlier)
assert prior['version']=='D1-917-v1' and len(V)==3181
cases=byid(payload['cases']);choices=byid(decision['decisions']);old=byid(prior['decisions'])
assert set(cases)==set(choices)==set(old) and len(cases)==decision['completed']==prior['completed']==6
assert {r['no']for r in cases.values()}=={26,29,66,'D710','D790','D840'}
photos=section('photos')
for c in payload['cases']+payload['references']:
 assert sha(base64.b64decode(photos[str(c['no'])].split(',',1)[1],validate=True))==V[c['id']]['image_sha256']==c['imageSha256']
selected={};updates={};changes=[]
for i,c in cases.items():
 a=choices[i];v=V[i];o=old[i]
 for k in ['no','pack','split','within917','imageSha256','labelSha256']:assert a[k]==c[k]==o[k]
 assert a['source']==c['name']==v['source_name']==o['source'] and c['split']==v['bolum']=='test' and c['pack']==v['kaynak']
 assert c['imageSha256']==v['image_sha256']==checksum(v6/v['image_path'])
 assert c['labelSha256']==v['label_sha256']==checksum(v6/v['label_path'])
 assert c['previous']==a['previous']==o['answer'] and c['note']==o['note']
 assert a['answer']=='proposal' and a['note']=='' and v['son_karar']=='pending'
 assert v['kaynak_duzeltme_isareti']==str(int(a['within917']))
 assert validate((v6/v['label_path']).read_bytes())[0]==c['original']
 p,=[p for p in c['options']if p['digest']==a['option']]
 data=txt(p['polys'])
 assert sha(data)==p['digest']!=v['label_sha256'] and data.endswith(b'\n')
 ps,rect=validate(data)
 assert ps==p['polys'] and not rect and all(r[0]==1 for r in ps)
 assert len(ps)==len(p['parents'])==len(p['paint'])
 assert {x for x in p['parents']if x}==set(range(1,len(c['original'])+1))
 assert all(t==('added' if not n else 'same' if c['original'][n-1]==r else 'adjusted')for t,n,r in zip(p['paint'],p['parents'],ps))
 selected[i]=p;updates[i]=data
 m=dict(no=a['no'],id=i,kaynak=c['pack'],ad=c['name'],bolum=c['split'],grup=v['grup'],ilk_917=a['within917'],
  onceki_karar=c['previous'],son_karar=a['answer'],secenek=p['kind'],v6_kasis=len(c['original']),v7_kasis=len(ps),
  eklenen=p['parents'].count(0),bolunmeden_gelen=len(ps)-len(c['original'])-p['parents'].count(0),
  v6_label_sha256=c['labelSha256'],label_sha256=sha(data),image_sha256=c['imageSha256'],not_metni=a['note'])
 changes.append(m)
 print(a['no'],p['kind'],m['v6_kasis'],'->',m['v7_kasis'],'new',m['eklenen'],'split',m['bolunmeden_gelen'],flush=True)
print('Digest',checksum(infile))
if mode=='check':sys.exit(0)

assert checksum(infile)=='e01682450f11638ddc3fdb963dd82fec8c99f43a425c8dae679f11cabc5e9755'
assert all(x['kind']=='suggested'for x in selected.values())
assert sum(m['eklenen']for m in changes)==5 and sum(m['bolunmeden_gelen']for m in changes)==6
parts=['train','val','test']
def paths(r):
 i=r['id'];s=r['bolum']
 assert s in parts and i==r['image_sha256'][:20]
 assert r['image_path']==f'images/{s}/{i}.jpg' and r['label_path']==f'labels/{s}/{i}.txt'
 assert r['training_approval']=='False' and set(r['kaynak'].split('+'))<=set('ABDE')
 for k in ['image_path','label_path']:assert (v6/r[k]).resolve().is_relative_to(v6)
 return r['image_path'],r['label_path']
def files(folder):
 for sub,key in [('images','image_path'),('labels','label_path')]:
  assert {p.relative_to(folder).as_posix() for p in (folder/sub).rglob('*')if p.is_file()}=={r[key]for r in V.values()}
files(v6)
def preflight(i):
 r=V[i];jpg,label=paths(r)
 raw=(v6/jpg).read_bytes();oldlab=(v6/label).read_bytes()
 assert sha(raw)==r['image_sha256'] and sha(oldlab)==r['label_sha256']
 with Image.open(io.BytesIO(raw)) as im:
  assert im.size==(640,640) and im.format=='JPEG' and sha(im.convert('RGB').tobytes())==r['pixel_sha256']
 lab=updates.get(i,oldlab)
 ps,rect=validate(lab)
 cp=sum(p[0]==0 for p in ps);cb=sum(p[0]==1 for p in ps)
 assert int(bool(cp))==int(int(r['pothole'])>0) and int(bool(cb))==int(int(r['speed_bump'])>0)
 assert int(r['negative'])==int(not ps) and (i in updates or cb==int(r['speed_bump']))
 m={**r,'v6_label_sha256':r['label_sha256'],'label_sha256':sha(lab),'pothole':str(cp),'speed_bump':str(cb),'rectangles':str(rect),
    'v6_son_karar':r['son_karar'],'v7_degisti':str(int(i in updates)),'son6_no':'','son6_secim':'','ilk_917_karari':''}
 if i in updates:
  m.update(son_karar=choices[i]['answer'],degisti='1',son6_no=str(cases[i]['no']),son6_secim=selected[i]['kind'],ilk_917_karari=cases[i]['previous'])
 assert (m['degisti']=='1')==(m['label_sha256']!=r['v5_label_sha256'])
 return m
with ThreadPoolExecutor(6)as pool:
 final=byid(list(pool.map(preflight,V)))
assert set(V)==set(final) and len(set(r['image_sha256']for r in final.values()))==len(set(r['pixel_sha256']for r in final.values()))==3181
groups=defaultdict(set)
for r in final.values():groups[r['grup']].add(r['bolum'])
assert len(groups)==736 and all(len(a)==1 for a in groups.values())
assert all(i not in final for i in origin['hold']+origin['excluded'])
assert sum(int(r['onceki_49'])for r in final.values())==49
pos=rows(root/'D1_Pozitif_Kararlar'/'eslesme_kontrolu.csv')
pos=[(r['id_a'],r['id_b'])for r in pos if r['id_a']in final and r['id_b']in final]
neg=read(root/'D1_Sahne_Kararlari'/'kararlar.json')['decisions']
assert len(pos)==1443 and all(final[a]['bolum']==final[b]['bolum'] for a,b in pos)
assert len(neg)==22 and all(len({final[i]['bolum']for i in x['frames']})==1 for x in neg)
def stats(s):
 rr=[m for m in final.values()if s=='all'or m['bolum']==s]
 def total(k):return sum(int(m[k])for m in rr)
 cp=sum(int(m['pothole'])>0 for m in rr);cb=sum(int(m['speed_bump'])>0 for m in rr)
 mixed=sum(int(m['pothole'])>0 and int(m['speed_bump'])>0 for m in rr)
 assert cp+cb-mixed+total('negative')==len(rr)
 return dict(bolum=s,goruntu=len(rr),oran=round(100*len(rr)/len(final),2),grup=len({m['grup']for m in rr}),
     sadece_cukur=cp-mixed,sadece_kasis=cb-mixed,ikisi=mixed,negatif=total('negative'),
     cukur_var=cp,kasis_var=cb,cukur_maskesi=total('pothole'),kasis_maskesi=total('speed_bump'),
     dikdortgen_goruntu=sum(int(m['rectangles'])>0 for m in rr),dikdortgen=total('rectangles'),
     degisen=total('degisti'),v7_degisen=total('v7_degisti'),
     kaynak_test=sum('test'in m['source_splits'].split('|')for m in rr),
     incelenmeyen=sum(m['son_karar']=='pending'for m in rr),
     incelenmeyen_duzeltme_isareti=sum(int(m['kaynak_duzeltme_isareti'])for m in rr if m['son_karar']=='pending'))
table=[stats(s)for s in parts+['all']]
for t,pre in zip(table,origin['summary']):
 for k,x in pre.items():
  if k not in ('kasis_maskesi','degisen','incelenmeyen','incelenmeyen_duzeltme_isareti'):assert x==t[k]
 print(t['bolum'],t['goruntu'],t['cukur_maskesi'],t['kasis_maskesi'],t['v7_degisen'],flush=True)
assert [t['kasis_maskesi']for t in table]==[1533,164,339,2036]
assert [t['v7_degisen']for t in table]==[0,0,6,6]
assert table[-1]['cukur_maskesi']==2462 and table[-1]['incelenmeyen']==3110 and table[-1]['incelenmeyen_duzeltme_isareti']==914
config=('# D1 | Yerel veri adayı. Eğitim onayı verilmedi.\npath: '+json.dumps(v7.as_posix(),ensure_ascii=False)
 +'\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: pothole\n  1: speed_bump\n').encode('utf8')
csv_files={'envanter.csv':list(final.values()),'degisiklikler.csv':changes,'bolum_ozeti.csv':table}
evidence={'son_6_kararlari.json':infile,'917_kararlari.json':earlier,'oneriler.json':qa/'oneriler.json','son6_kontrol.json':qa/'kontrol.json','v6_kontrol.json':previous/'kontrol.json'}
def copy(i):
 r=final[i];im,la=paths(r)
 put(v7/im,(v6/im).read_bytes())
 put(v7/la,updates[i] if i in updates else (v6/la).read_bytes())
if mode=='build':
 v7.mkdir(exist_ok=False);reg.mkdir()
 for s in parts:
  for sub in ['images','labels']:(v7/sub/s).mkdir(parents=True)
 with ThreadPoolExecutor(6)as pool:list(pool.map(copy,V))
 for fn,t in csv_files.items():writecsv(reg/fn,t,list(t[0]))
 for fn,p in evidence.items():put(reg/fn,p.read_bytes())
 put(v7/'data.yaml',config)
 print('Copy finished. Verifying all output and source files.',flush=True)
files(v7)
def verify(i):
 r=final[i]
 for k in ['image','label']:
  name=r[k+'_path'];sr=v6/name;dest=v7/name
  assert not dest.is_symlink() and dest.stat().st_nlink==1 and not dest.samefile(sr)
  assert dest.resolve().is_relative_to(v7)
  assert checksum(sr)==V[i][k+'_sha256']
  assert checksum(dest)==r[k+'_sha256']
 return i,r['label_sha256']!=V[i]['label_sha256']
with ThreadPoolExecutor(6)as pool:delta=dict(pool.map(verify,final))
assert {i for i in delta if delta[i]}==set(choices)
for fn,t in csv_files.items():assert rows(reg/fn)==[{k:str(v)for k,v in r.items()}for r in t]
for fn,p in evidence.items():assert checksum(reg/fn)==checksum(p)
assert (v7/'data.yaml').read_bytes()==config
report=dict(version='D1-v7',status='private_candidate',training_approval=False,training_started=False,
 parent_inventory=payload['inventory'],decision_key=payload['key'],decisions_sha256=checksum(infile),summary=table,
 groups=len(groups),cross_split_groups=0,active_positive_pairs=len(pos),negative_groups=len(neg),
 same_pixel_duplicates=0,images_unchanged=len(V),v6_labels_unchanged=len(V)-sum(delta.values()),
 v6_labels_changed=sum(delta.values()),v6_added_polygons=5,v6_extra_fragments=6,
 choices=dict(Counter(r['son_karar']for r in final.values())),excluded=origin['excluded'],hold=origin['hold'],
 checksums={p.relative_to(v7).as_posix():checksum(p) for p in [v7/'data.yaml',*[reg/fn for fn in [*csv_files,*evidence]]]})
if mode=='build':put(reg/'kontrol.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
assert read(reg/'kontrol.json')==report
print('OK',mode,len(V),sum(delta.values()),report['choices'],checksum(reg/'envanter.csv'),flush=True)
