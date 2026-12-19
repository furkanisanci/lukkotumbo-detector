"""Create a private offline review page. No split assignments or training."""
from pozitif_aday import *
import base64,math
from collections import defaultdict,Counter

# Compare family representatives only. All 49 images from the previous check remain eligible.
oldcheck=base/'D1_Sahne_Kararlari'
oldpairs=load(oldcheck/'benzerlik_adaylari.csv')
oldids={r[k] for r in oldpairs for k in ('id_a','id_b')}
assert len(oldids)==49 and oldids <= {r['id'] for r in allrows}
assert len(oldids & set(idx))==21
alt={r['id']:r['senaryo_bolum']for r in load(oldcheck/'tum_veri_senaryosu.csv')}
assert set(alt)=={r['id'] for r in allrows}
assert len({r['id'] for r in allrows})==3183
def alternative(i):return alt[rows[i]['id']]
def eligible(x):
 return ((x['c']>=6 and x['span']>=45 and x['cov']>=2) or x['s']>=.87
         or (x['gap']<=5 and x['s']>=.75)
         or (x['gap']<=3 and x['c']>=4 and x['s']>=.6 and x['span']>=65))
candidates=[x for x in ps if eligible(x)]
for x in candidates:
 x['scenario']=alternative(x['i'])!=alternative(x['j'])
 x['risk']=x['diff'] or x['scenario']

def roots(x):return pairkey(x['i'],x['j'])
def components(edges):
 par={}
 def find(a):
  while par.setdefault(a,a)!=a:
   par[a]=par[par[a]];a=par[a]
  return a
 keep=set()
 for x in edges:
  a,b=map(find,roots(x))
  if a!=b:keep.add(x['code']);par[max(a,b)]=min(a,b)
 return {a:find(a) for a in par},keep

comp,tree=components(candidates)
# First pass: one strong pair per cluster, with the known example and both classes.
example=best[('image00086_jpg','image00087_jpg')]
assert example in candidates and example['diff']
first=[example];used={comp[roots(example)[0]]}
for x in sorted(candidates,key=lambda x:(not x['p'],-x['score'])):
 if len(first)==32:break
 if not x['diff'] or x['c']<6:continue
 k=comp[roots(x)[0]]
 if k not in used:first.append(x);used.add(k)
assert len(first)==32
def ordered(xs):return sorted(xs,key=lambda x:(not x['p'],not x['diff'],-x['score']))
for x in candidates:
 if x in first:x['queue']='first'
 elif x['code'] not in tree:x['queue']='more'
 elif x['risk']:x['queue']='cross'
 else:x['queue']='inside'
queues=['first','cross','inside','more']
seq=first+sum([ordered([x for x in candidates if x['queue']==q]) for q in queues[1:]],[])
assert len(seq)==len(candidates)==len(set(x['code'] for x in seq))
families=sorted(set(comp.values()))
frames={}
cases=[]
for no,x in enumerate(seq,1):
 i,j=x['i'],x['j']
 if names[i]>names[j]:i,j=j,i
 ids=[rows[k]['id'] for k in (i,j)]
 for k in (i,j):
  r=rows[k];uid=r['id']
  if uid in frames:continue
  label=(v5/r['label_path']).read_bytes()
  assert sha(label)==r['label_sha256']
  polygons=[]
  for line in label.splitlines():
   if not line.strip():continue
   bits=line.split();cls=int(bits[0]);pts=list(map(float,bits[1:]))
   assert cls in (0,1) and len(pts)>=6 and not len(pts)%2 and all(math.isfinite(v) and 0<=v<=1 for v in pts)
   polygons.append([cls,pts])
  frames[uid]=dict(name=names[k],proposal=split(k),scenario=alternative(k),sha=r['image_sha256'],
     labelSha=r['label_sha256'],count=[int(r['pothole']),int(r['speed_bump'])],polys=polygons)
 cases.append(dict(id='positive-'+x['code'],no=no,kind=x['queue'],ids=ids,p=x['p'],b=x['b'],v5=x['diff'],scenario=x['scenario'],
     cluster=families.index(comp[names[i]])+1,mirror=bool(x['rev']),common=x['c'],
     near=x['gap']<=5,shape=round(x['s'],3),spread=x['span']))
ver='D1-positive-scenes-v1'
stats=dict(total=n,families=len(fam),tested=meta['geometry'],compared=meta['compared'],clusters=len(families))
key=sha((ver+meta['inventory']+json.dumps(cases,sort_keys=True)).encode())
data=dict(version=ver,inventory=meta['inventory'],key=key,stats=stats,cases=cases,frames=frames)
print('Selected',len(cases),'photos',len(frames),'source names',len(comp),'clusters',len(families))
print(Counter((x['kind'],x['p'])for x in cases),Counter((x['v5'],x['scenario']) for x in cases))
print('top',Counter(len([x for x in cases if x['cluster']==g]) for g in set(c['cluster'] for c in cases)).most_common(15))
print('first example',cases[0])
print('largest cluster',max(Counter(x['cluster'] for x in cases).values()))
if len(sys.argv)>1:
 page=(here/'pozitif_sahne.sablon').read_text('utf-8')
 assert page.count('%%LOGIC%%')==1
 page=page.replace('%%LOGIC%%',(here/'pozitif_sahne.js').read_text('utf-8'))
 style=(here/'negatif_sahne.sablon').read_text('utf-8').split('<style>')[1].split('</style>')[0]
 assert all(page.count(token)==1 for token in ['%%DATA%%','%%STYLE%%','%%PICTURES%%'])
 page=page.replace('%%DATA%%',json.dumps(data,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')).replace('%%STYLE%%',style)
 part1,part2=page.split('%%PICTURES%%')
 path=base/sys.argv[1]
 assert path.parent.resolve()==base and path.suffix=='.html'
 for uid in frames:
  b=(v5/rows[idx[uid]]['image_path']).read_bytes()
  assert sha(b)==frames[uid]['sha']
 with path.open('xb') as fp:
  fp.write(part1.encode('utf-8'))
  for uid in frames:
   b=(v5/rows[idx[uid]]['image_path']).read_bytes()
   fp.write(('<script type="application/octet-stream" id="pic-'+uid+'">').encode())
   fp.write(base64.b64encode(b))
   fp.write(b'</script>\n')
  fp.write(part2.encode('utf-8'))
 print('page',path.name,path.stat().st_size,'key',key)
 with (out/(path.stem+'_dizin.csv')).open('x',encoding='utf-8-sig',newline='') as fp:
  w=csv.writer(fp,delimiter=';');w.writerow('no case_id queue cluster id_a id_b source_a source_b v5_a v5_b scenario_a scenario_b keypoints mirror'.split())
  for c in cases:
   a,b=c['ids']
   w.writerow([c['no'],c['id'],c['kind'],c['cluster'],a,b,frames[a]['name'],frames[b]['name'],frames[a]['proposal'],frames[b]['proposal'],frames[a]['scenario'],frames[b]['scenario'],c['common'],c['mirror']])
