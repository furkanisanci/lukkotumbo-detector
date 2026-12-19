"""D1 private candidate. From D1_LukkoTumbo use python -B Araclar/veri_v6.py FILE {check,build,verify}."""
if not __debug__:raise RuntimeError("Run without -O")
from pathlib import Path
from collections import Counter,defaultdict
import csv,hashlib,sys,io,os,json,math,re
root=Path.cwd()
v5=root/'Veri_v5'
logs=v5/'03_Kayitlar'
draft=root/'D1_Pozitif_Kararlar'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):
 with p.open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f,delimiter=';'))
def unique(pairs):
 data=dict(pairs)
 assert len(pairs)==len(data)
 return data
rows=load(logs/'envanter.csv')
by=unique([(r['id'],r) for r in rows])
split=unique([(r['id'],r) for r in load(draft/'bolum_taslagi.csv')])
marks={r['id']:r['check']for r in load(logs/'ek_kontroller.csv')}
src=defaultdict(list)
trace=load(root/'Veri_v2'/'03_Kayitlar'/'kaynaklar.csv')
for t in trace:
 i=t['id']
 if i in by and t['label_sha256']==by[i]['label_sha256'] and t['pack'] in by[i]['packs'].split('+'):src[i].append(t)
def cat(i):
 r=by[i]
 return ('P' if int(r['pothole']) else '') + ('B' if int(r['speed_bump']) else '') or 'N'
def flag(i,s):return s in by[i]['flags'].split('|')
def part(i):return split[i]['taslak']
def name(i):return by[i]['source_name']
assert set(by)==set(split)==set(src) and len(by)==3183 and set(marks)<=set(by)
qual=root/'D1_Kalite_Kararlari'
review=qual/'kararlar.json'
raw=review.read_bytes()
d=json.loads(raw,object_pairs_hook=unique)
ctr=json.loads((root/'D1_Kalite_Tarama/D1_Kalite_Karari_kontrol.json').read_bytes())
viewer=(root/'D1_Kalite_Karari.html').read_bytes()
assert sha(viewer)==ctr['html']
h=json.loads(viewer.split(b'id="data">',1)[1].split(b'</script>',1)[0],object_pairs_hook=unique)
assert h['version']==d['version']==ctr['version']=='D1-mask-quality-v1'
assert h['inventory']==d['inventory']==ctr['inventory']==sha((logs/'envanter.csv').read_bytes())
assert h['plan']==d['plan']==ctr['plan']==sha((draft/'bolum_taslagi.csv').read_bytes())
def ser(obj):return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
assert h['key']==d['key']==ctr['key']==sha(ser({k:v for k,v in h.items() if k!='key'}))
F=h['items'];Q=h['queues']
assert set(F)==set(by) and Q==ctr['queues']
answers=unique([(a['imageId'],a)for a in d['decisions']])
for i,a in answers.items():
 f=F[i];r=by[i]
 assert f['name']==a['sourceName']==r['source_name']
 assert f['sha']==a['imageSha256']==r['image_sha256']==split[i]['image_sha256']==sha((v5/r['image_path']).read_bytes())
 assert f['label']==a['labelSha256']==r['label_sha256']==split[i]['label_sha256']==sha((v5/r['label_path']).read_bytes())
 assert a['answer'] in ['keep','fix','exclude','unsure',''] and a['reason'] in ['none','boundary','wrong_class','missing','extra','overlap','negative','unclear','blur','variant','other']
 assert isinstance(a['note'],str) and len(a['note'])<=800 and len(set(a['objects']))==len(a['objects'])
 assert all(type(n)==int and 0<n<=len(f['polys']) for n in a['objects'])
 assert f['polys']==[[int(line.split()[0]),*map(float,line.split()[1:])]for line in (v5/r['label_path']).read_bytes().splitlines()if line.strip()]
assert sum(bool(answers.get(i,{}).get('answer'))for i in Q['first'])==d['completedPriority']
assert sum(bool(a['answer']) for a in answers.values())==d['completedTotal']
def ans(i):return answers.get(i,{}).get('answer') or 'pending'
parts=['train','val','test']

payload=json.loads((qual/'oneriler.json').read_bytes(),object_pairs_hook=unique)
submitted=Path(sys.argv[1]).read_bytes()
follow=json.loads(submitted,object_pairs_hook=unique)
control=json.loads((qual/'kontrol.json').read_bytes(),object_pairs_hook=unique)
assert __debug__
assert all(sha((qual/k).read_bytes())==v for k,v in control['sha256'].items())
assert follow['version']==payload['version']=='D1-quality-followup-v1'
assert follow['key']==payload['key']==sha(ser({k:v for k,v in payload.items() if k!='key'}))
assert follow['decisionsSha']==payload['decisionsSha']==sha(raw)==control['karar_sha256']
assert payload['viewerKey']==h['key']
for k in ['inventory','plan']:assert follow[k]==payload[k]==h[k]
cases=unique([(x['id'],x) for x in payload['cases']])
final=unique([(x['id'],x) for x in follow['decisions']])
assert set(cases)==set(final)=={i for i in by if ans(i)in ('fix','unsure')}
assert len(final)==follow['completed']==10
sys.path.insert(0,str(root/'Araclar'))
from birlestir import read_labels
def encode(polys):
 return ('\n'.join(str(p[0])+' '+' '.join(f'{v:.8f}'for v in p[1:])for p in polys)+'\n').encode('ascii')
changes={};titles={}
for i,c in cases.items():
 a=final[i];r=by[i]
 assert c['source']==name(i) and c['split']==part(i)
 assert a['previous']==c['previous']==ans(i) and a['no']==c['no']==Q['first'].index(i)+1
 assert a['imageSha256']==c['imageSha256']==r['image_sha256'] and a['labelSha256']==c['labelSha256']==r['label_sha256']
 assert a['answer'] in ('original','hold','proposal','exclude') and isinstance(a['note'],str)
 if a['answer']=='proposal':
  o,=[x for x in c['options'] if x['digest']==a['option']]
  data=encode(o['polys'])
  assert sha(data)==a['option']!=r['label_sha256']
  polys,_,bad,cycles=read_labels(data)
  assert polys and not bad and len(set(cycles))==len(polys)
  changes[i]=data;titles[i]=o['title']
 else:assert a['option'] is None
def outcome(i):return final[i]['answer'] if i in final else ans(i)
active=[i for i in by if outcome(i) not in ('exclude','hold')]
assert len(active)==3181 and len(changes)==8
assert set(Q['first'])==set(answers) and len(answers)==67

from concurrent.futures import ThreadPoolExecutor
from birlestir import put,writecsv
from PIL import Image
out=root/'Veri_v6'
reg=out/'03_Kayitlar'
assert sha(submitted)=='33a7b340da7d9688d96ef75d0d3ca66dcddc87bc6539cf3c2d205b14907f1fcb'
assert len(sys.argv)==3 and sys.argv[2] in ('check','build','verify')
mode=sys.argv[2]
prior=unique([(r['id'],r)for r in load(qual/'aday_taslagi.csv')])
assert set(prior)=={i for i in by if ans(i)!='exclude'}
for i,r in prior.items():
 assert (r['bolum'],r['grup'],r['cevap'],r['kaynak_goruntu'],r['kaynak_etiket'])==(part(i),split[i]['grup'],ans(i),by[i]['image_sha256'],by[i]['label_sha256'])
pairs=load(draft/'eslesme_kontrolu.csv')
negative=json.loads((root/'D1_Sahne_Kararlari/kararlar.json').read_bytes(),object_pairs_hook=unique)['decisions']
assert len(pairs)==1446 and len(negative)==22
assert all(part(x['id_a'])==part(x['id_b']) and split[x['id_a']]['grup']==split[x['id_b']]['grup']for x in pairs)
assert all(len(set(map(part,x['frames'])))==1 for x in negative)
included=set(active)
assert sum(int(split[i]['onceki_49'])for i in active)==49
assert sum(bool(by[i]['answer'])for i in active)==73
assert all({x['pack']for x in src[i]}<=set('ABDE') and set(by[i]['packs'].split('+'))<=set('ABDE') for i in by)
assert all(split[i]['image_sha256']==by[i]['image_sha256'] and split[i]['label_sha256']==by[i]['label_sha256'] for i in by)
assert all(by[i]['training_approval']==split[i]['training_approval']=='False'for i in by)
assert len({by[i]['image_sha256']for i in by})==len(by)
def source(i,kind):
 p=(v5/by[i][kind+'_path']).resolve()
 assert p.is_relative_to(v5) and p.stem==i
 b=p.read_bytes()
 assert sha(b)==by[i][kind+'_sha256'],i
 return b
def validate(i):
 r=by[i]
 assert re.fullmatch('[0-9a-f]{20}',i) and i==r['image_sha256'][:20] and part(i) in parts
 b=source(i,'image')
 lab=source(i,'label')
 assert b.endswith(b'\xff\xd9')
 with Image.open(io.BytesIO(b))as im:
  assert im.size==(640,640)==(int(r['width']),int(r['height'])) and im.format=='JPEG' and im.getexif().get(274,1)==1
  pixel=sha(im.convert('RGB').tobytes())
 old,rect,bad,cycles=read_labels(lab)
 assert old==F[i]['polys'] and not bad and len(set(cycles))==len(old),i
 assert (sum(p[0]==0 for p in old),sum(p[0]==1 for p in old),rect)==tuple(int(r[k])for k in ('pothole','speed_bump','rectangles')),i
 if not old:assert all(s['negative']=='True'for s in src[i])
 if i not in included:return i,None
 new=changes.get(i,lab)
 polys,rect,bad,cycles=read_labels(new) if i in changes else (old,rect,bad,cycles)
 assert not bad and len(set(cycles))==len(polys) and bool(old)==bool(polys)
 boxes=[(p[0],min(p[1::2]),min(p[2::2]),max(p[1::2]),max(p[2::2])) for p in polys]
 assert len(boxes)==len(set(boxes)),i
 return i,dict(id=i,bolum=part(i),grup=split[i]['grup'],source_name=name(i),
   kaynak='+'.join(sorted({x['pack']for x in src[i]})),v5_packs=r['packs'],source_splits=r['source_splits'],
   image_path=f'images/{part(i)}/{i}.jpg',label_path=f'labels/{part(i)}/{i}.txt',
   image_sha256=r['image_sha256'],pixel_sha256=pixel,label_sha256=sha(new),v5_label_sha256=r['label_sha256'],
   pothole=sum(p[0]==0 for p in polys),speed_bump=sum(p[0]==1 for p in polys),rectangles=rect,negative=int(not polys),
   kalite_no=Q['first'].index(i)+1 if i in answers else '',ilk_karar=ans(i),son_karar=outcome(i),
   degisti=int(i in changes),v5_flags=r['flags'],kaynak_duzeltme_isareti=prior[i]['kaynak_duzeltme_isareti'],
   onceki_49=split[i]['onceki_49'],onceki_cakisma=r['answer'],training_approval=False)
with ThreadPoolExecutor(max_workers=5)as pool:
 inventory={i:m for i,m in pool.map(validate,by)if m}
assert set(inventory)==included
def multis(key):
 groups=defaultdict(set)
 for m in inventory.values():groups[m[key]].add(m['bolum'])
 return len(groups),sum(len(g)>1 for g in groups.values())
for key in ['grup','image_sha256','pixel_sha256','source_name']:
 print(key,multis(key),flush=True)
 assert multis(key)[1]==0
assert multis('grup')[0]==736
def stats(partition):
 mm=[m for m in inventory.values()if partition=='all' or m['bolum']==partition]
 def total(k):return sum(int(m[k])for m in mm)
 cp=sum(bool(m['pothole'])for m in mm)
 cb=sum(bool(m['speed_bump']) for m in mm)
 both=sum(bool(m['pothole']and m['speed_bump'])for m in mm)
 assert cp+cb-both+total('negative')==len(mm) and cp and cb
 return dict(bolum=partition,goruntu=len(mm),oran=round(len(mm)*100/len(inventory),2),grup=len({m['grup']for m in mm}),
  sadece_cukur=cp-both,sadece_kasis=cb-both,ikisi=both,negatif=total('negative'),cukur_var=cp,kasis_var=cb,
  cukur_maskesi=total('pothole'),kasis_maskesi=total('speed_bump'),dikdortgen_goruntu=sum(bool(m['rectangles'])for m in mm),
  dikdortgen=total('rectangles'),degisen=total('degisti'),kaynak_test=sum('test'in m['source_splits'].split('|')for m in mm),
  incelenmeyen=sum(m['son_karar']=='pending'for m in mm),incelenmeyen_duzeltme_isareti=sum(int(m['kaynak_duzeltme_isareti'])for m in mm if m['son_karar']=='pending'))
table=[stats(p) for p in parts+['all']]
for x in table:print(x,flush=True)
assert [x['goruntu']for x in table]==[2227,478,476,3181]
print('Pairs both active:',sum(x['id_a'] in included and x['id_b'] in included for x in pairs),flush=True)
if mode=='check':sys.exit(0)

def change(i):
 r=by[i];m=inventory.get(i,{});a=answers[i]
 return dict(no=Q['first'].index(i)+1,id=i,ad=name(i),onceki_bolum=part(i),bolum=m.get('bolum',''),
    ilk_karar=ans(i),karar=outcome(i),secenek=titles.get(i,''),not_metni=final.get(i,{}).get('note',''),
    onceki_cukur=r['pothole'],onceki_kasis=r['speed_bump'],son_cukur=m.get('pothole',''),son_kasis=m.get('speed_bump',''),
    v5_goruntu=r['image_path'],v5_etiket=r['label_path'],image_sha256=r['image_sha256'],v5_label_sha256=r['label_sha256'],
    label_sha256=m.get('label_sha256',''),training_approval=False)
details=[change(i)for i in Q['first']if i in final or i not in included]
assert len(details)==11
config=('# D1 | Yerel veri adayı. Eğitim onayı verilmedi.\npath: '+json.dumps(out.as_posix(),ensure_ascii=False)
       +'\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n  0: pothole\n  1: speed_bump\n').encode('utf-8')
tables={'envanter.csv':list(inventory.values()),'bolum_ozeti.csv':table,'degisiklikler.csv':details}
def write_pair(i):
 m=inventory[i]
 b=source(i,'image')
 lb=changes[i] if i in changes else source(i,'label')
 put(out/m['image_path'],b)
 put(out/m['label_path'],lb)
if mode=='build':
 out.mkdir(exist_ok=False)
 reg.mkdir()
 for p in parts:
  for sub in ['images','labels']:(out/sub/p).mkdir(parents=True)
 with ThreadPoolExecutor(max_workers=5)as pool:list(pool.map(write_pair,active))
 for fn,rr in tables.items():writecsv(reg/fn,rr,list(rr[0]))
 put(reg/'duzeltme_kararlari.json',submitted)
 put(reg/'kalite_kararlari.json',raw)
 put(reg/'oneriler.json',(qual/'oneriler.json').read_bytes())
 put(out/'data.yaml',config)
 print('Copy finished',flush=True)
def verify_pair(i):
 m=inventory[i]
 for k in ['image','label']:
  p=out/m[k+'_path']
  assert not p.is_symlink() and p.stat().st_nlink==1 and sha(p.read_bytes())==m[k+'_sha256'],p
  assert not p.samefile(v5/by[i][k+'_path'])
  assert sha(source(i,k))==by[i][k+'_sha256']
for k,sub in [('image','images'),('label','labels')]:
 files={p.relative_to(out).as_posix() for p in (out/sub).rglob('*')if p.is_file()}
 assert files=={m[k+'_path']for m in inventory.values()} and len(files)==len(inventory)
with ThreadPoolExecutor(max_workers=5)as pool:list(pool.map(verify_pair,active))
for fn,rr in tables.items():
 data=load(reg/fn)
 assert [{k:str(v)for k,v in r.items()}for r in rr]==data,fn
assert (out/'data.yaml').read_bytes()==config
assert (reg/'duzeltme_kararlari.json').read_bytes()==submitted
assert (reg/'kalite_kararlari.json').read_bytes()==raw
assert (reg/'oneriler.json').read_bytes()==(qual/'oneriler.json').read_bytes()
report={
 'version':'D1-v6','status':'private_candidate','training_approval':False,'training_started':False,
 'inventory_v5':h['inventory'],'grouped_split':h['plan'],'decision_key':payload['key'],
 'choices':dict(Counter(map(outcome,by))),'summary':table,
 'excluded':[i for i in by if outcome(i)=='exclude'],'hold':[i for i in by if outcome(i)=='hold'],
 'positives':len(pairs),'active_positive_pairs':sum(x['id_a']in included and x['id_b']in included for x in pairs),
 'negative_groups':len(negative),'groups':multis('grup')[0],'same_pixel_duplicates':len(active)-multis('pixel_sha256')[0],
 'cross_split_groups':multis('grup')[1],'old_labels_unchanged':len(active)-len(changes),
 'checksums':{p.relative_to(out).as_posix():sha(p.read_bytes())for p in [out/'data.yaml',*[reg/n for n in tables],reg/'duzeltme_kararlari.json',reg/'kalite_kararlari.json',reg/'oneriler.json']}}
if mode=='build':
 put(reg/'kontrol.json',json.dumps(report,ensure_ascii=False,indent=2)+'\n')
assert json.loads((reg/'kontrol.json').read_bytes(),object_pairs_hook=unique)==report
print('OK',mode,len(inventory),'pairs',sha((reg/'envanter.csv').read_bytes()),flush=True)
