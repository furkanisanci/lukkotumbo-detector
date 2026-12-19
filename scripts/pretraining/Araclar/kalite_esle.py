"""Check label agreement only for visually aligned views with sufficient shared content."""
from kalite_tara import *
from functools import lru_cache
import time
q=json.loads((temp/'geometri.json').read_text('utf-8'))['data']
S=256
@lru_cache(maxsize=2800)
def features(i):
 im=cv.imdecode(np.frombuffer((v5/by[i]['image_path']).read_bytes(),dtype=np.uint8),cv.IMREAD_REDUCED_GRAYSCALE_2)
 im=cv.resize(im,(S,S),interpolation=cv.INTER_AREA)
 ct=cv.createCLAHE(clipLimit=1.6,tileGridSize=(6,6)).apply(im)
 def points(img):
  kp,d=cv.SIFT_create(nfeatures=170,contrastThreshold=.021,edgeThreshold=14).detectAndCompute(img,None)
  if d is None:return (np.empty((0,2),'f'), np.empty((0,128),'f'))
  pts=np.array([k.pt for k in kp],dtype='f')
  _,ids=np.unique(np.rint(pts/2).astype('int32'),axis=0,return_index=True)
  d=d[ids]
  return pts[ids],np.sqrt(d/(d.sum(axis=1,keepdims=True)+1e-6))
 return im,points(ct),points(cv.flip(ct,1))
def trans(fr,to):
 p,d=fr;q,e=to
 if min(len(p),len(q))<8:return None
 match=cv.BFMatcher(cv.NORM_L2).knnMatch(d,e,k=2)
 v=sorted((a.distance,a.queryIdx,a.trainIdx) for a,b in match if a.distance<.75*b.distance and a.distance<.63)
 if len(v)<8:return None
 used=set()
 v=[(i,j)for _,i,j in v if j not in used and not used.add(j)]
 if len(v)<8:return None
 x=p[[i for i,j in v]];y=q[[j for i,j in v]]
 m,mask=cv.estimateAffine2D(x,y,method=cv.RANSAC,ransacReprojThreshold=3.0,maxIters=350,confidence=.995)
 if m is None or m[0,0]<.52 or m[1,1]<.52 or abs(m[1,0])>.7 or abs(m[0,1])>.7:return None
 ok=mask.ravel()==1
 if ok.sum()<8 or ok.mean()<.58 or min(np.ptp(x[ok],axis=0))<34:return None
 if not .40<np.linalg.det(m[:,:2])<2.4:return None
 return int(ok.sum()),m
def masks(i,flip=False):
 m=np.zeros((S,S,2),'uint8')
 for cls,*coords in q[i]['polys']:
  pts=np.rint(np.array(coords).reshape(-1,2)*(S-1)).astype('int32')
  a=np.zeros((S,S),'uint8');cv.fillPoly(a,[pts],1)
  m[:,:,cls]|=a
 return cv.flip(m,1) if flip else m
def cmp(pair):
 i,j=pair
 a,p,_=features(i);b,d,e=features(j)
 opts=[]
 for flip,t in [(False,d),(True,e)]:
  w=trans(p,t)
  if w:opts.append((w[0],flip,w[1]))
 if not opts:return
 count,flip,m=max(opts,key=lambda x:x[0])
 if flip:b=cv.flip(b,1)
 wr=cv.warpAffine(a,m,(S,S))
 valid=cv.warpAffine(np.ones((S,S),'uint8'),m,(S,S))
 v=cv.erode(valid,np.ones((7,7),'uint8')).astype(bool)
 if min(v.mean(),v.mean()/np.linalg.det(m[:,:2]))<.68:return
 x=wr[v].astype('f');y=b[v].astype('f')
 x-=x.mean();y-=y.mean()
 corr=float((x*y).mean()/max(1,x.std()*y.std()))
 if corr<.83:return
 ma=cv.warpAffine(masks(i),m,(S,S),flags=cv.INTER_NEAREST)[v];mb=masks(j,flip)[v]
 ious=[]
 for c in [0,1]:
  union=int((ma[:,c]|mb[:,c]).sum())
  if union<65:ious.append(None);continue
  ious.append(round(float((ma[:,c]&mb[:,c]).sum())/union,4))
 if not any(z!=None for z in ious):return
 return dict(ids=[i,j],corr=round(corr,4),flip=flip,common=count,ious=ious,minimum=min(z for z in ious if z!=None))
if __name__=='__main__':
 pairs=set()
 fam=defaultdict(list)
 for i in by:
  if cat(i)!='N':fam[name(i)].append(i)
 for group in fam.values():pairs.update(itertools.combinations(sorted(group),2))
 for e in load(draft/'eslesme_kontrolu.csv'):pairs.add(tuple(sorted((e['id_a'],e['id_b']))))
 with ThreadPoolExecutor(5)as pool:
  result=[]
  for n,item in enumerate(pool.map(cmp,sorted(pairs))):
   if item:result.append(item)
   if n and n%800==0:print(n,len(result),flush=True)
 save('varyantlar.json',dict(checked=len(pairs),matched=result))
 print('total',len(pairs),'verified',len(result),'bins',Counter(int(z['minimum']*10)for z in result))
