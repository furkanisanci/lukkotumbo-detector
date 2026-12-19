from pozitif_tara import *
out=base/'D1_Pozitif_Tarama'
meta=json.loads((out/'tarama.json').read_text('utf-8'))
assert meta['inventory']==sha(inventory.read_bytes()) and meta['ids']==[r['id'] for r in rows]
def cat(i):
 return ('P' if int(rows[i]['pothole']) else '') + ('B' if int(rows[i]['speed_bump']) else '')
def split(i):return rows[i]['proposal']
def pairkey(i,j):return tuple(sorted([names[i],names[j]]))
def keycode(i,j):
 a,b=pairkey(i,j)
 return sha((a+'|'+b).encode())[:12]
def data(i,j,c,span,raw,cov,rev,dr,fl):
 s=max(dr,fl)
 a,u=parse(names[i]);b,v=parse(names[j])
 gap=abs(u-v) if a==b else 100000000
 area=min(1.,span/145)*min(1.,cov/5)
 qual=min(c/float(max(1,raw)),1.)
 # A small area or repeated texture is weak evidence, especially with few inliers.
 geo=(c**.5)*(.35+.65*area)*(.45+.55*qual)
 score=geo+3.1*max(s-.34,0)+(.36 if gap<=1 else .23 if gap<=4 else .0)
 return dict(i=i,j=j,c=c,span=span,raw=raw,cov=cov,rev=rev,dr=dr,fl=fl,s=s,gap=gap,area=area,qual=qual,geo=geo,
             score=score,diff=split(i)!=split(j),p='P' in cat(i)+cat(j),b='B' in cat(i)+cat(j),
             code=keycode(i,j))
best={}
with (out/'eslesmeler.csv').open() as f:
 reader=csv.reader(f);next(reader)
 for r in reader:
  x=data(*map(int,r[:7]),*map(float,r[7:]))
  k=pairkey(x['i'],x['j'])
  if k not in best or x['score']>best[k]['score']:best[k]=x
ps=sorted(best.values(),key=lambda x:-x['score'])
assert len({x['code'] for x in ps})==len(ps)
def summary(xs):
 return len(xs),Counter(('P' if x['p'] else 'B',x['diff'])for x in xs)
def listlines(xs):
 for x in xs:
  i,j=x['i'],x['j']
  print(x['code'],names[i],names[j],'T' if x['diff'] else '-',x['c'],x['span'],x['cov'],round(x['qual'],2),round(x['s'],2),round(x['score'],2))
