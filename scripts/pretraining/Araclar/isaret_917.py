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
import zipfile,itertools
v6=root/'Veri_v6'
reg=v6/'03_Kayitlar'
v2=root/'Veri_v2'/'03_Kayitlar'
V=unique([(x['id'],x)for x in load(reg/'envanter.csv')])
def marked(i):return V[i]['kaynak_duzeltme_isareti']=='1'
def pending(i):return V[i]['son_karar']=='pending'
target=[i for i in V if pending(i) and marked(i)]
others=[i for i in V if pending(i) and not marked(i)]
reviewed=[i for i in V if marked(i) and not pending(i)]
assert len(target)==917 and len(others)==2199 and len(reviewed)==25
with zipfile.ZipFile(v2/'orijinal_metadata.zip')as ar:
 meta={i:[json.loads(ar.read(x['pack']+'/'+x['source_id']+'.json'))for x in src[i]]for i in V}
app = root / 'Annotator_Data'
def rev(t):
 p=app/'annotations/desktop-review'/t['source_id']/('v%08d.json'%int(t['revision']))
 return json.loads(p.read_bytes(),object_pairs_hook=unique)
from concurrent.futures import ThreadPoolExecutor
idsAB=[i for i in V if set(V[i]['kaynak'].split('+'))<=set('AB')]
mapping={'A':'e70ceafba3fb271be90cdbfb','B':'02be767182cd94fa4e7b8cb5'}
manifests={p:unique([(r['identity'],r)for r in json.loads((app/'datasets/imports/registered'/k/'desktop-manifest.json').read_bytes())['records']]) for p,k in mapping.items()}
def readRev(t):
 r=rev(t)
 u=manifests[t['pack']][r['identity']]
 return r,u
with ThreadPoolExecutor(6)as pool:
 ts=[t for i in idsAB for t in src[i]]
 yr={t['source_id']:result for t,result in zip(ts,pool.map(readRev,ts))}
def data(i):return yr[src[i][0]['source_id']]
def rr(i):return data(i)[0]
def orig(i):return data(i)[1]
def inst(i):return rr(i)['instances']
def total(i):return len(inst(i))
def diff(i):return total(i)-len(orig(i)['instances'])
def insttype(i):return tuple(sorted({('box' if v.get('from_detection_box')else 'poly') for v in inst(i)}))

sys.path.insert(0,str(root/'Araclar'))
from birlestir import read_labels,writecsv,put
from html import escape
import random
out=root/'D1_917_Inceleme'
index={r['id']:r for r in load(root/'D1_Kalite_Tarama/D1_Kalite_Karari_dizin.csv')}
ge=json.loads((root/'D1_Kalite_Tarama/geometri.json').read_bytes())
assert ge['inv']==sha((logs/'envanter.csv').read_bytes()) and ge['split']==sha((draft/'bolum_taslagi.csv').read_bytes())
geo=ge['data']
pairs=json.loads((root/'D1_Kalite_Tarama/varyantlar.json').read_bytes())['matched']
assert sha((reg/'envanter.csv').read_bytes())==json.loads((reg/'kontrol.json').read_bytes())['checksums']['03_Kayitlar/envanter.csv']
assert {i for i in V if marked(i)}==set(target+reviewed)
for i in idsAB:
 for t,m in zip(src[i],meta[i]):
  r,u=yr[t['source_id']]
  w=r['working_export']
  assert r['identity']==u['identity']==m['source_identity']
  assert r['dataset_source']==m['dataset_source']=='desktop-import/'+mapping[t['pack']]
  assert r['image_sha256']==u['image_sha256']==w['image_sha256']==m['image_sha256']==V[i]['image_sha256']
  assert r['original_annotation']==u['original_annotation']
  assert w['sha256']==m['label_sha256']==V[i]['v5_label_sha256'] and w['state']==m['state']=='complete'
  assert r['annotation_version']==m['revision']==w['revision']
  assert not u['correction_required'] and not r['import_label_errors'] and not u['import_label_errors']
  assert m['correction_required']==r['correction_required']
  assert not m['quarantined'] and not r['quarantined'] and not m['training_approval']
  assert w['reason']=='' and len(r['instances'])==w['instance_count']
  assert m['review_status']==r['review_status']=='pending_review'
 assert marked(i)==any(m['correction_required']for m in meta[i])
controls=[i for i in idsAB if not marked(i)]
assert all(not(rr(i).get('redraw_history')or rr(i).get('deleted_polygons')) for i in controls)
assert len(controls)==1000
def box(p):
 return min(p[1::2])*640,min(p[2::2])*640,max(p[1::2])*640,max(p[2::2])*640
def iou(a,b):
 left,top=max(a[0],b[0]),max(a[1],b[1])
 right,bottom=min(a[2],b[2]),min(a[3],b[3])
 inter=max(0,right-left)*max(0,bottom-top)
 return inter/((a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter)
info={}
def inspect(i):
 r=rr(i);u=orig(i);v=V[i]
 assert len(src[i])==1 and v['v5_label_sha256']==v['label_sha256'] and r['correction_required']
 assert not r.get('sam_failure') and not r['user_review'] and not r['desktop_human_reviewed']
 assert r['source_format']==u['source_format']=='detection'
 assert bool(r.get('redraw_history'))!=bool(r.get('deleted_polygons'))
 if r.get('deleted_polygons'):assert r['deleted_extras_confirmed'] is True
 assert all(not (x['requires_correction'] or x['is_proposal']) and x['class_id']==1 for x in inst(i))
 assert all(not x['polygon_points']and x['class_id']==1 for x in u['instances'])
 b=(v6/v['image_path']).read_bytes();txt=(v6/v['label_path']).read_bytes()
 assert sha(b)==v['image_sha256'] and sha(txt)==v['label_sha256']
 pp,rect,bad,norm=read_labels(txt)
 assert len(pp)==len(set(norm))==total(i) and not bad and not rect and pp==geo[i]['polys']
 raw=[[p['class_id'],*[val for xy in p['polygon_points']for val in (xy['x'],xy['y'])]] for p in inst(i)]
 assert len(raw)==len(pp) and all(len(x)==len(y) and max(abs(b-a)for a,b in zip(x,y))<1e-6 for x,y in zip(raw,pp)),i
 old=[p['box_prompt']for p in u['instances']]
 new=[box(p)for p in pp]
 score=round(min([max(iou(a,b)for b in new)for a in old]+[max(iou(a,b)for a in old)for b in new]),4)
 tags=[x for x in index[i]['gerekceler'].split('|') if x not in ('correction','chosen')]
 if diff(i)<0:tags.append('less')
 if diff(i)>0:tags.append('more')
 if score<.15:tags.append('shift')
 if total(i)>=4:tags.append('many')
 neighbors=sorted([e for e in pairs if i in e['ids'] and e['corr']>=.90 and e['minimum']<.35],key=lambda e:e['minimum'])
 alt=next((j for z in neighbors for j in z['ids']if j!=i and j in V),None)
 return dict(id=i,name=name(i),pack=v['kaynak'],split=part(i),group=v['grup'],n=total(i),old=old,new=pp,oldn=len(old),diff=diff(i),
             event='redraw'if 'redraw_history' in r else 'deleted',rev=r['annotation_version'],baseline=int(bool(r['correction_baseline'])),
             score=score,tags=tags,alt=alt,prev=int(index[i]['sira']),path='../Veri_v6/'+v['image_path'])
with ThreadPoolExecutor(6)as pool:
 for m in pool.map(inspect,target):info[m['id']]=m
rank=sorted(target,key=lambda i:(-int('compare'in info[i]['tags']),-int(diff(i)<0),info[i]['score'],i))
priority=[i for i in rank if info[i]['tags']]
other=[i for i in rank if not info[i]['tags']]
random.Random(473).shuffle(other)
all_ids=priority+other
for j,i in enumerate(all_ids,1):info[i]['no']=j
print('ranks',len(priority),len(other),Counter(t for m in info.values()for t in m['tags']))
print('sec',Counter((info[i]['event'],part(i)) for i in target))
print('overlap distribution',Counter(int(info[i]['score']*10)for i in target))
print('first',[(info[i]['no'],name(i),info[i]['score'],info[i]['tags'])for i in sorted(target,key=lambda i:info[i]['score'])[:12]])
print('variants',sum(info[i]['alt']!=None for i in target))
print('multiple',[(info[i]['no'],name(i))for i in target if total(i)>3 or rr(i)['correction_baseline']])
print('groups touched',len({V[i]['grup']for i in priority}))
print('flags',Counter((V[i]['kaynak'],info[i]['event'])for i in target))
print('records',len(yr),'controls',len(controls),'all active',len(idsAB))

if __name__=='__main__':
 out.mkdir(exist_ok=False)
 fields=['no','id','name','pack','split','group','event','rev','oldn','n','diff','score','tags','prev','alt','baseline','instance_alerts','import_errors','quarantine','approved','image_sha256','label_sha256']
 records=[{**info[i],'tags':'|'.join(info[i]['tags']),'instance_alerts':0,'import_errors':0,'quarantine':0,'approved':False,'image_sha256':V[i]['image_sha256'],'label_sha256':V[i]['label_sha256']} for i in all_ids]
 writecsv(out/'inceleme.csv',records,fields)
 for m in info.values():
  j=m['alt']
  if j:
   vp=V[j]
   m['ref']=dict(id=j,name=name(j),path='../Veri_v6/'+vp['image_path'],new=read_labels((v6/vp['label_path']).read_bytes())[0])
 put(out/'veri.js','window.records='+json.dumps([info[i]for i in all_ids],ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')+';\n')
 put(out/'kontrol.json',json.dumps(dict(v6=sha((reg/'envanter.csv').read_bytes()),dataset=sha((out/'inceleme.csv').read_bytes()),viewer=sha((out/'veri.js').read_bytes()),source_ab=len(yr),records=len(target),train=694,val=31,test=192,polygons=sum(map(total,target)),redraw=840,deletions=77,priorities=len(priority),controls=len(controls),estimated_iou_threshold=0.15,reviewed_ab=len(reviewed),seed=473),indent=2))
