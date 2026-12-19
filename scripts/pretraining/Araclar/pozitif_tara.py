"""Read-only scan of v5 positives. Use local OpenCV and never import training code."""
import os,sys,time,json,csv,hashlib,io,re
from pathlib import Path
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
os.environ['OPENBLAS_NUM_THREADS']='2'
here=Path(__file__).resolve().parent
import numpy as np
import cv2 as cv
cv.setNumThreads(1)
cv.setRNGSeed(473)
base=here.parent
v5=base/'Veri_v5'
inventory=v5/'03_Kayitlar'/'envanter.csv'
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=';'))
allrows=load(inventory)
rows=[r for r in allrows if int(r['speed_bump'])+int(r['pothole'])]
n=len(rows)
assert n==2619 and len(allrows)==3183 and len(set(r['image_sha256'] for r in allrows))==3183
assert len({r['source_name'] for r in rows})==1562
def parse(s):
 m=re.match(r'(.*?)(\d+)([^\d]*)$',s)
 return (m[1]+m[3],int(m[2]))
names=[r['source_name'] for r in rows]
idx={r['id']:i for i,r in enumerate(rows)}
rootnames=sorted(set(names))
ri=np.array([rootnames.index(s) for s in names])
fam=defaultdict(list)
for i,s in enumerate(names):fam[s].append(i)
def unit(f):
 f=f.astype(np.float32).reshape(-1)
 return f/(np.linalg.norm(f)+1e-6)
def rep(im):
 # Color and normalized high- and low-frequency patterns. Include a horizontal reflection.
 y=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
 v=cv.resize(y,(16,16),interpolation=cv.INTER_AREA).astype('f')
 a=cv.resize(im,(8,8),interpolation=cv.INTER_AREA).astype('f')
 c=(a-a.mean(axis=-1,keepdims=True))
 contrast=cv.createCLAHE(clipLimit=1.6,tileGridSize=(6,6)).apply(y)
 detail=cv.resize(contrast,(18,18),interpolation=cv.INTER_AREA).astype('f')
 local=detail-cv.GaussianBlur(detail,(5,5),1.2)
 dx=cv.Sobel(contrast,cv.CV_32F,1,0,ksize=3)
 dy=cv.Sobel(contrast,cv.CV_32F,0,1,ksize=3)
 grad=cv.resize(np.dstack((abs(dx),abs(dy))),(10,10),interpolation=cv.INTER_AREA)
 fc=[]
 for step in (1,-1):
  fc.append(np.hstack((unit(v[:,::step]-v.mean())*.55,unit(c[:,::step])*.30,unit(local[:,::step])*.52,unit(grad[:,::step]-grad.mean())*.57)))
 return np.stack(fc)/np.linalg.norm(fc[0]),contrast
def sift(y):
 kp,d=cv.SIFT_create(nfeatures=244,contrastThreshold=.024,edgeThreshold=13).detectAndCompute(y,None)
 if d is None:return (np.empty((0,2),'f'), np.empty((0,128),'f'))
 pts=np.asarray([k.pt for k in kp],dtype='f')
 # Multiple orientations of one point do not provide independent matches.
 _,keep=np.unique(np.rint(pts/2).astype('int32'),axis=0,return_index=True)
 keep=sorted(keep,key=lambda j:-kp[j].response)[:170]
 d=d[keep]
 return (pts[keep],np.sqrt(d/(d.sum(axis=1,keepdims=True)+1e-6)))
def readimage(r):
 b=(v5/r['image_path']).read_bytes()
 txt=(v5/r['label_path']).read_bytes()
 assert sha(b)==r['image_sha256'] and sha(txt)==r['label_sha256']
 assert Counter(x.split()[0] for x in txt.splitlines() if x.strip())==Counter({b'0':int(r['pothole']),b'1':int(r['speed_bump'])})
 im=cv.imdecode(np.frombuffer(b,dtype=np.uint8),cv.IMREAD_COLOR)
 assert im.shape==(640,640,3)
 im=cv.resize(im,(352,352),interpolation=cv.INTER_AREA)
 feat,y=rep(im)
 return feat,sift(y),sift(cv.flip(y,1))
def add(i,j):
 if ri[i]!=ri[j]:
  cand.add((int(min(i,j)),int(max(i,j))))
def avg_score(p):
 i,j=p
 return max(sim[i,j],flip[i,j])
def geom(a,b):
 p,d=a;q,e=b
 if min(len(p),len(q))<5:return (0,0,0,0)
 knn=cv.BFMatcher(cv.NORM_L2).knnMatch(d,e,k=2)
 v=[(u.distance,u.queryIdx,u.trainIdx) for u,w in knn if u.distance<.79*w.distance and u.distance<.68]
 if len(v)<4:return 0,0,len(v),0
 used=set()
 v=[(i,j)for _,i,j in sorted(v) if j not in used and not used.add(j)]
 if len(v)<4:return 0,0,len(v),0
 x=p[[i for i,j in v]];y=q[[j for i,j in v]]
 m,mask=cv.estimateAffinePartial2D(x,y,method=cv.RANSAC,ransacReprojThreshold=6,maxIters=250,confidence=.99)
 if m is None or m[0,0]<=0 or abs(m[1,0])>m[0,0] or not .34<np.linalg.norm(m[:,0])<3:return 0,0,len(v),0
 ok=mask.ravel()==1
 count=int(ok.sum())
 extent=min(float(np.linalg.norm(np.ptp(x[ok],axis=0))),float(np.linalg.norm(np.ptp(y[ok],axis=0))))
 cov=min(len(set(map(tuple,np.int32(x[ok]//71)))),len(set(map(tuple,np.int32(y[ok]//71)))))
 return count,round(extent),len(v),cov
def assess(pair):
 i,j=pair
 h0=geom(features[i][1],features[j][1]);h1=geom(features[i][1],features[j][2])
 rev=int((h1[0],h1[3],h1[1])>(h0[0],h0[3],h0[1]) or (h1[0]==h0[0]==0 and flip[i,j]>sim[i,j]))
 c,span,raw,cov=(h0,h1)[rev]
 return (i,j,c,span,raw,cov,rev,round(float(sim[i,j]),5),round(float(flip[i,j]),5))
if __name__=='__main__':
 t=time.time()
 def log(*a):print(round(time.time()-t,1),*a,flush=True)
 out=base/'D1_Pozitif_Tarama'
 out.mkdir(exist_ok=False)
 with ThreadPoolExecutor(5) as pool:
  features=[]
  for f in pool.map(readimage,rows):
   features.append(f)
   if len(features)%500==0:log('SIFT',len(features))
 x=np.stack([f[0] for f in features])
 sim=x[:,0]@x[:,0].T
 flip=x[:,0]@x[:,1].T
 cand=set()
 # Across all classes and sources. Keep only neighbors from different source stems.
 for mat in (sim,flip):
  for i,scores in enumerate(mat):
   ids=np.argpartition(scores,-16)[-16:]
   roots=set()
   for j in sorted(ids,key=lambda j:-scores[j]):
    if names[i]==names[j] or names[j] in roots:continue
    roots.add(names[j]);add(i,j)
    if len(roots)>=5:break
 log('visual',len(cand))
 # Add close file numbers even when appearance changes.
 seq={parse(s):s for s in rootnames}
 for (kind,num),s in seq.items():
  for k in range(1,7):
   if (kind,num+k) not in seq:continue
   for i in fam[s]:
    for j in fam[seq[kind,num+k]]:add(i,j)
 for r in load(base/'Veri_v2'/'03_Kayitlar'/'benzer_adaylar.csv'):
  if r['image_a'] in idx and r['image_b'] in idx:add(idx[r['image_a']],idx[r['image_b']])
 log('sequence',len(cand))
 # Search nearest keypoints across images, including flipped/cropped views.
 db=np.concatenate([f[1][1][:86] for f in features])
 owners=np.repeat(np.arange(n),[len(f[1][1][:86])for f in features])
 search=cv.flann_Index(db,dict(algorithm=1,trees=3))
 for mode in (1,2):
  for start in range(0,n,128):
   items=features[start:start+128];ds=[f[mode][1][:50] for f in items]
   queries=np.concatenate(ds)
   ind,dist=search.knnSearch(queries,6,params=dict(checks=28))
   hits=owners[ind]
   a=0
   for offset,d in enumerate(ds):
    src=start+offset
    hit=hits[a:a+len(d)];scores=dist[a:a+len(d)]
    mask=(ri[hit]!=ri[src]) & (scores<.38)
    votes=Counter(hit[mask].tolist())
    for j,m in votes.most_common(7):
     if m>=2:add(src,j)
    a+=len(d)
  log('FLANN',mode,len(cand))
 with (out/'eslesmeler.csv').open('x',encoding='utf-8',newline='') as fp:
  w=csv.writer(fp);w.writerow('i j inliers span tentative cells mirror direct flipped'.split())
  with ThreadPoolExecutor(5) as pool:
   for k,v in enumerate(pool.map(assess,sorted(cand))):
    w.writerow(v)
    if k and k%15000==0:log('geometry',k)
 with (out/'tarama.json').open('x',encoding='utf-8') as fp:
  json.dump(dict(inventory=sha(inventory.read_bytes()),positive=n,families=len(fam),compared=n*(n-1)//2,geometry=len(cand),ids=[r['id'] for r in rows]),fp)
 log('done',len(cand))
