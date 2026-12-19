from kalite_tara import *
audit=json.loads((temp/'geometri.json').read_text('utf-8'))
assert audit['inv']==sha((logs/'envanter.csv').read_bytes()) and audit['split']==sha((draft/'bolum_taslagi.csv').read_bytes())
q=audit['data']
assert set(q)==set(by) and not any(x['bad'] or x['duplicate']for x in q.values())
area=lambda i:min([y['a']for y in q[i]['sh']]or [9e8])
edge=lambda i:min([min(y['w'],y['h'])for y in q[i]['sh']]or [9e8])
large=lambda i:max([y['a']for y in q[i]['sh']]or [0])
overlap=lambda i:max([v[2]for v in q[i]['overlaps']]or [0])
result=json.loads((temp/'varyantlar.json').read_text('utf-8'))
edges=sorted(result['matched'],key=lambda x:(x['minimum'],-x['corr']))
import base64
role=lambda i:split[i]['temsilci_ve_kalite']
def ordered(ids):
 return sorted(ids,key=lambda i:(name(i),i))
def distinct(ids):
 return list(dict.fromkeys(ids))
def select(test):return ordered(i for i in by if test(i))
def links(z):return [z['ids'][0],z['ids'][1]]
def choose(test):return distinct(i for z in edges if test(z) for i in links(z))
def perc(n):return round(n*100)
def count(i):return [int(by[i]['pothole']),int(by[i]['speed_bump'])]
def special(i):return role(i) or marks.get(i,'')
srcpairs=load(draft/'karar_ozeti.csv')
assert len(srcpairs)==32
pairs={int(a['no']):a for a in srcpairs}
def reviewed(n):return [pairs[n][t]for t in ('id_sol','id_sag')]
assert all(x in by for n in (6,8)for x in reviewed(n))
classic=reviewed(8)+select(lambda i:marks.get(i)=='classCheck')+select(lambda i:marks.get(i)=='history')+reviewed(6)
assert len(classic)==len(set(classic))==12
compare=choose(lambda z:z['corr']>=.94 and z['minimum']<.1)
mixed=select(lambda i:cat(i)=='PB')
over=select(lambda i:overlap(i)>=.5)
huge=sorted([i for i in by if large(i)>=.90*640*640],key=lambda i:-large(i))
def targetfamily(i):return name(i).startswith('image-31-_')
first=distinct(classic+sorted(compare,key=lambda i:(not targetfamily(i),name(i),i))+mixed+over+huge)
assert [len(x) for x in (compare,mixed,over,huge,first)]==[23,22,27,7,67]
diff=choose(lambda z:z['corr']>=.9 and z['minimum']<.35)
blur=select(lambda i:q[i]['sharp']<25 or q[i]['spread']<14)
tiny=select(lambda i:area(i)<150 or edge(i)<7)
wide=select(lambda i:large(i)>=.75*640*640)
other=[i for i in distinct(diff+tiny+blur+wide) if i not in first]
marked=select(lambda i:flag(i,'correction'))
boxes=select(lambda i:flag(i,'box'))
neg=select(lambda i:cat(i)=='N')
settled=select(lambda i:flag(i,'chosen'))
assert len(marked)==942 and len(boxes)==427 and len(neg)==564 and len(settled)==73
all_ids=distinct(first+other+marked+boxes+neg+ordered(by))
assert len(all_ids)==3183
queues=dict(first=first,classic=classic,other=other,unstable=diff,mixed=mixed,over=over,wide=wide,tiny=tiny,blur=blur,
            marked=marked,boxes=boxes,neg=neg,settled=settled,all=all_ids)
relations=defaultdict(list)
for z in edges:
 for a,b in (z['ids'],z['ids'][::-1]):
  relations[a].append(dict(id=b,mirror=z['flip'],match=z['corr'],iou=z['ious']))
fam=defaultdict(list)
for i in by:fam[name(i)].append(i)
forced={}
for n in (6,8):
 a,b=reviewed(n)
 forced[a]=b;forced[b]=a
def linksfor(i):
 arr=relations[i]
 special_id=forced.get(i)
 if special_id:
  arr=[next((x for x in arr if x['id']==special_id),dict(id=special_id,mirror=False))]+[x for x in arr if x['id']!=special_id]
 already={x['id']for x in arr}
 for j in fam[name(i)]:
  if j!=i and j not in already:arr.append(dict(id=j,mirror=False))
 if i in diff and not special_id:
  arr=sorted(arr,key=lambda x:(not (x.get('match',0)>=.9 and min([v for v in x.get('iou',[])if v is not None] or [1])<.35),))
 return arr
def reasons(i):
 tags=[]
 if role(i)=='goruntu_kalitesi_kontrol':tags.append('quality33')
 if role(i)=='net_pic51':tags.append('clear51')
 if role(i)=='pic263_tercih_edildi':tags.append('other131')
 if role(i)=='tercih_pic263':tags.append('preferred263')
 if i in marks:tags.append(marks[i])
 if i in compare:tags.append('disagree')
 elif i in diff:tags.append('compare')
 if i in mixed:tags.append('mixed')
 if i in over:tags.append('overlap')
 if i in wide:tags.append('wide')
 if i in tiny:tags.append('tiny')
 if i in blur:tags.append('blur')
 if flag(i,'correction'):tags.append('correction')
 if flag(i,'box'):tags.append('rectangle')
 if flag(i,'negative'):tags.append('negative')
 if flag(i,'chosen'):tags.append('chosen')
 return tags or ['routine']
def item(i):
 r=by[i]
 return dict(name=name(i),sha=r['image_sha256'],label=r['label_sha256'],path='Veri_v5/'+r['image_path'].replace('\\','/'),pack=r['packs'],
             split=part(i),kind=cat(i),flags=reasons(i),polys=q[i]['polys'],count=count(i),boxes=int(r['rectangles']),aux=linksfor(i),
             overlap=[a for a in q[i]['overlaps'] if a[2]>=.5],cover=round(large(i)/4096,1),mini=round(area(i),1) if cat(i)!='N' else 0,
             narrow=round(edge(i),1) if cat(i)!='N' else 0,siblings=len(fam[name(i)]),
             order=1+all_ids.index(i))
items={i:item(i)for i in all_ids}
pinned=set(first+other)
pinned.update(x['id']for i in first+other for x in items[i]['aux'])
assert all(set(x['id']for x in a['aux'])<=set(by) for a in items.values())
assert all(a['path']==f'Veri_v5/01_Birlesik/images/{i}.jpg'for i,a in items.items())
ver='D1-mask-quality-v1'
stats=dict(total=len(by),poly=sum(len(q[i]['polys'])for i in by),checked=result['checked'],matched=len(edges),embedded=len(pinned))
def ser(d):return json.dumps(d,sort_keys=True,ensure_ascii=True,separators=(',',':'))
data=dict(version=ver,inventory=audit['inv'],plan=audit['split'],items=items,queues=queues,stats=stats)
data['key']=sha(ser(data).encode())
print('queues',{k:len(v)for k,v in queues.items()},stats,data['key'])
print('initial 12',[(name(i),items[i]['flags'][0])for i in classic])
print('tag summary',Counter(a['flags'][0] for i,a in items.items() if i in first))
if len(sys.argv)>1:
 dest=root/sys.argv[1]
 assert dest.parent.resolve()==root and not dest.exists() and dest.suffix=='.html'
 t=(root/'Araclar'/'kalite_karar.sablon').read_text('utf-8')
 for token,body in [('%%LOGIC%%',(root/'Araclar'/'kalite_karar.js').read_text('utf-8')),('%%DATA%%',ser(data).replace('<',r'\u003c'))]:
  assert t.count(token)==1
  t=t.replace(token,body)
 left,right=t.split('%%JPG%%')
 with dest.open('xb') as f:
  f.write(left.encode('utf-8'))
  for i in sorted(pinned):
   buf=(root/items[i]['path']).read_bytes()
   assert sha(buf)==items[i]['sha']
   f.write(f'<script type="application/octet-stream" id="jpg-{i}">'.encode()+base64.b64encode(buf)+b'</script>\n')
  f.write(right.encode('utf-8'))
 with (temp/(dest.stem+'_dizin.csv')).open('x',encoding='utf-8-sig',newline='')as f:
  w=csv.writer(f,delimiter=';')
  w.writerow(['sira','id','kaynak','taslak','liste','gerekceler','karsilastirma','image_sha256','label_sha256'])
  for i,r in items.items():
   w.writerow([r['order'],i,r['name'],r['split'],'|'.join(t for t,lst in queues.items()if i in lst),'|'.join(r['flags']),'|'.join(a['id'] for a in r['aux']),r['sha'],r['label']])
 save(dest.stem+'_kontrol.json',dict(version=ver,key=data['key'],inventory=data['inventory'],plan=data['plan'],queues=queues,html=sha(dest.read_bytes()),stats=stats))
 print('HTML',dest.name,dest.stat().st_size)
