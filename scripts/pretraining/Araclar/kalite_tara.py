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
from concurrent.futures import ThreadPoolExecutor
import zipfile,itertools
from birlestir import read_labels
import cv2 as cv
import numpy as np
cv.setNumThreads(1)
cv.setRNGSeed(473)
temp=root/'D1_Kalite_Tarama'
def save(filename,payload):
 with (temp/filename).open('x',encoding='utf-8')as f:json.dump(payload,f,ensure_ascii=False,separators=(',',':'))
def run(i):
 r=by[i]
 raw=(v5/r['image_path']).read_bytes()
 txt=(v5/r['label_path']).read_bytes()
 assert sha(raw)==r['image_sha256']==split[i]['image_sha256'] and sha(txt)==r['label_sha256']==split[i]['label_sha256']
 assert split[i]['training_approval']==r['training_approval']=='False'
 assert set(r['packs'].split('+'))<=set('ABDE')
 assert all(t['image_sha256']==r['image_sha256'] for t in src[i])
 im=cv.imdecode(np.frombuffer(raw,dtype=np.uint8),cv.IMREAD_GRAYSCALE)
 assert im.shape==(640,640)
 polys,nrect,bad,norm=read_labels(txt)
 assert nrect==int(r['rectangles']) and Counter(p[0]for p in polys)==Counter({0:int(r['pothole']),1:int(r['speed_bump'])})
 sh=[];masks=[]
 for p in polys:
  xy=np.array(p[1:],'f').reshape(-1,2)*640
  x,y=xy.min(axis=0).tolist()
  w,h=np.ptp(xy,axis=0).tolist()
  area=cv.contourArea(xy)
  mask=np.zeros((320,320),'uint8')
  cv.fillPoly(mask,[np.int32(np.rint(xy/2))],1)
  masks.append(mask)
  sh.append(dict(a=round(area,2),x=round(x,2),y=round(y,2),w=round(w,2),h=round(h,2),v=len(xy)))
 overlaps=[]
 for k,j in itertools.combinations(range(len(polys)),2):
  inter=cv.countNonZero(cv.bitwise_and(masks[k],masks[j]))
  if not inter:continue
  ioa=inter/min(cv.countNonZero(masks[k]),cv.countNonZero(masks[j]))
  if ioa>=.15:overlaps.append([k+1,j+1,round(ioa,3)])
 lap=float(cv.Laplacian(cv.resize(im,(320,320),interpolation=cv.INTER_AREA),cv.CV_32F).var())
 return dict(polys=polys,sh=sh,bad=bad,duplicate=len(norm)!=len(set(norm)),overlaps=overlaps,sharp=round(lap,1),light=round(float(im.mean()),2),spread=round(float(im.std()),2))
def main():
 temp.mkdir(exist_ok=False)
 c=json.loads((draft/'kontrol.json').read_text('utf-8'))
 assert c['envanter_sha256']==sha((logs/'envanter.csv').read_bytes())
 assert all(sha((draft/f).read_bytes())==d for f,d in c['sha256'].items())
 assert len(set(r['image_sha256'] for r in rows))==3183
 assert all(any(t['correction']=='True' for t in src[i])==flag(i,'correction')for i in by)
 with zipfile.ZipFile(root/'Veri_v2'/'03_Kayitlar'/'orijinal_metadata.zip') as ar:
  for i in by:
   for t in src[i]:
    z=json.loads(ar.read(t['pack']+'/'+t['source_id']+'.json'))
    assert z['desktop_negative_confirmed']==(cat(i)=='N') and z['review_status']=='pending_review' and not z['training_approval']
    assert z['label_sha256']==by[i]['label_sha256'] and z['image_sha256']==by[i]['image_sha256']
 print('metadata checked',flush=True)
 with ThreadPoolExecutor(5) as pool:
  q={}
  for i,x in zip(by,pool.map(run,by)):
   q[i]=x
   if len(q)%800==0:print(len(q),'images',flush=True)
 save('geometri.json',dict(inv=c['envanter_sha256'],split=c['sha256']['bolum_taslagi.csv'],data=q))
 print('ok',len(q),'polygons',sum(len(x['polys']) for x in q.values()),'invalid',sum(len(x['bad']) for x in q.values()),'duplicates',sum(x['duplicate']for x in q.values()),flush=True)
if __name__=='__main__':main()
