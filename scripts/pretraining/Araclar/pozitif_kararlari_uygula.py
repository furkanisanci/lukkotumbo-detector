"""Verify the completed first positive review and compute a private draft, without publishing any data."""
from collections import Counter,defaultdict
from pathlib import Path
import sys,csv,hashlib,json,re
def uniq(pairs):
 assert len(pairs)==len(dict(pairs))
 return dict(pairs)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(path):
 with Path(path).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f,delimiter=';'))
assert Path.cwd().resolve()==Path(__file__).resolve().parents[1]
v5=Path('Veri_v5')
inventory=v5/'03_Kayitlar'/'envanter.csv'
rows=load(inventory)
by=uniq([(r['id'],r) for r in rows])
source=Path(sys.argv[1])
raw=source.read_bytes()
d=json.loads(raw,object_pairs_hook=uniq)
with Path('D1_Pozitif_Sahne_Karari.html').open('rb') as f:
 for line in f:
  if line.startswith(b'<script type="application/json" id="data">'):
   h=json.loads(line.split(b'id="data">')[1].split(b'</script>')[0],object_pairs_hook=uniq);break
assert h['version']==d['version']=='D1-positive-scenes-v1'
assert d['inventory']==h['inventory']==sha(inventory.read_bytes())
assert d['key']==h['key']==sha((h['version']+h['inventory']+json.dumps(h['cases'],sort_keys=True)).encode())
cs=uniq([(c['id'],c) for c in h['cases']])
first=[k for k in cs if cs[k]['kind']=='first']
answers=uniq([(a['caseId'],a) for a in d['decisions']])
assert len(first)==d['completedPriority']==32 and all(answers[k]['answer'] for k in first)
assert len([a for a in answers.values() if a['answer']])==d['completedTotal']
for k,a in answers.items():
 c=cs[k]
 assert c['ids']==a['frames'] and c['kind']==a['kind'] and a['answer'] in ['same','different','unsure','']
 assert [by[i]['source_name'] for i in c['ids']]==a['names']
 assert isinstance(a['note'],str) and len(a['note'])<=800
for k,f in h['frames'].items():
 r=by[k]
 assert r['image_sha256']==f['sha'] and r['label_sha256']==f['labelSha'] and r['source_name']==f['name'] and r['proposal']==f['proposal']
assert set(d['flaggedImages'])<=set(h['frames'])
old=Path('D1_Sahne_Kararlari')
prev=load(old/'tum_veri_senaryosu.csv')
draft=uniq([(r['id'],r)for r in prev])
assert set(by)==set(draft)
def cat(i):
 r=by[i]
 return ('P' if int(r['pothole']) else '') + ('B' if int(r['speed_bump']) else '') or 'N'
def mainpart(i):return draft[i]['senaryo_bolum']
def pair(k):return cs[k]['ids']
from collections import defaultdict, Counter
import numpy as np
assert __debug__
if not __debug__:raise RuntimeError('Assertions required')
assert set(answers)==set(first) and not d['flaggedImages']
assert Counter(a['answer'] for a in answers.values())=={'same':16,'unsure':16}
assert len(by)==3183 and len(set(r['image_sha256'] for r in rows))==3183
assert len(cs)==1446 and sum(c['v5'] for c in cs.values())==430
assert len(first)==32 and all(cs[k]['v5'] for k in first)
assert all(pair(k)[0]!=pair(k)[1] for k in cs)
oldmeta=json.loads((old/'kontrol.json').read_bytes())
assert oldmeta['envanter_sha256']==d['inventory'] and all(sha((old/name).read_bytes())==digest for name,digest in oldmeta['sha256'].items())
previous=json.loads((old/'kararlar.json').read_bytes())
assert previous['inventory']==d['inventory'] and len(previous['decisions'])==previous['completedPriority']==22
earlier={x['id_a']for x in load(old/'benzerlik_adaylari.csv')}|{x['id_b']for x in load(old/'benzerlik_adaylari.csv')}
assert len(earlier)==49 and earlier<=set(by)
assert all(r['training_approval']=='False' and set(r['packs'].split('+'))<=set('ABDE') for r in rows)
assert all(r['source_name']==draft[i]['source_name'] and r['proposal']==draft[i]['v5_proposal'] for i,r in by.items())

def components():
 parent={i:i for i in by}
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def merge(i,j):
  u,v=find(i),find(j)
  parent[max(u,v)]=min(u,v)
 held={}
 for i,r in by.items():
  # Full series for negatives. Keep existing recording / family blocks for positives.
  for key in ('name-'+r['source_name'].lower(),'group-'+draft[i]['senaryo_grup']):
   merge(held.setdefault(key,i),i)
 # Unreviewed edges impose a co-location constraint only, never a human label.
 for k,c in cs.items():merge(*pair(k))
 groups=defaultdict(list)
 gid={}
 for i in by:
  gid[i]=find(i)
  groups[gid[i]].append(i)
 return groups,gid
gs,gid=components()
parts=('train','val','test')
def describe(members):
 cats=Counter(cat(i) for i in members)
 return (len(members),cats['P'],cats['B'],cats['PB'],cats['N'])
def root(i):return by[i]['source_name']
partsizes={g:describe(ids) for g,ids in gs.items()}
mirrors={k for k,a in answers.items() if 'ayna' in a['note'].lower()}
assert len(mirrors)==10 and all(answers[k]['answer']=='unsure' and cs[k]['mirror'] for k in mirrors)
probmirror={k for k in first if cs[k]['mirror']}-mirrors
unsure={k for k in first if answers[k]['answer']=='unsure'}-mirrors
assert {cs[k]['no'] for k in unsure}=={7,8,9,20,27,31}
pref={first[n-1]:pair(first[n-1])[1] for n in (6,8)}
assert [root(i) for i in pref.values()]==['pic-263-_jpg','pic-51-_jpg']
# Separate source decision, preference for a representative, and tentative assignment.
fixed={}
def lock(g,s):
 assert fixed.setdefault(g,s)==s
for g,ids in gs.items():
 if partsizes[g][4]:
  assert len(ids)==partsizes[g][4] and len({mainpart(i) for i in ids})==1
  lock(g,mainpart(ids[0]))
 elif len(ids)>=100:
  lock(g,'train')
for k in mirrors|probmirror|set(pref):
 lock(gid[pair(k)[0]],'train')
# Maintain group boundaries. Class targets for non-negative photographs are
# derived from the approved total and the negative recording allocation.
assignment=fixed.copy()
def penalty(g,part):
 ids=gs[g]
 test_out=sum('test' in by[i]['source_splits'] and part!='test' for i in ids)
 val_out=sum('val' in by[i]['source_splits'] and part!='val' for i in ids)
 moved=sum(mainpart(i)!=part for i in ids)
 # Prefer source test, then validation, with minimal changes and diverse evaluation groups.
 return 20000*test_out+300*val_out+4*moved+(int(part!='train')*(len(ids)-1))
def solve(keys,needval,needtest,size):
 # Dynamic programming assigns each whole group once, with exact quotas.
 assert needval>=0 and needtest>=0
 keys=sorted(keys)
 value=np.full((needval+1,needtest+1),10**9,dtype=np.int32);value[0,0]=0
 decisions=[]
 for g in keys:
  n=size(g);assert n>0
  nextv=value+penalty(g,'train')
  action=np.zeros_like(value,dtype=np.uint8)
  if n<=needval:
   cand=value[:-n]+penalty(g,'val')
   take=cand<nextv[n:];action[n:][take]=1;nextv[n:][take]=cand[take]
  if n<=needtest:
   cand=value[:,:-n]+penalty(g,'test')
   take=cand<nextv[:,n:];action[:,n:][take]=2;nextv[:,n:][take]=cand[take]
  value=nextv;decisions.append(action)
 a,b=needval,needtest
 assert value[a,b]<10**9
 for g,action in zip(reversed(keys),reversed(decisions)):
  p=int(action[a,b]);assert g not in assignment
  assignment[g]=parts[p]
  if p==1:a-=size(g)
  elif p==2:b-=size(g)
 assert a==b==0

def allocated(s,category):
 return sum(partsizes[g][category] for g,t in assignment.items() if t==s)
for category,target in [(3,(3,3)),(1,(112,112)),(2,(157,299))]:
 keys=[g for g in gs if g not in assignment and partsizes[g][category]>0]
 solve(keys,target[0]-allocated('val',category),target[1]-allocated('test',category),lambda g:partsizes[g][category])
assert set(gs)==set(assignment)
def split(i):return assignment[gid[i]]
ss={s:[i for i in by if split(i)==s] for s in parts}
assert [describe(ss[s])for s in parts]==[(2228,520,1397,16,295),(478,112,157,3,206),(477,112,299,3,63)]
def together(ids):return len({split(i) for i in ids})==1
assert all(together(pair(k)) for k in cs) and all(together(a['frames']) for a in previous['decisions'])
assert all(split(i)=='train' for k in mirrors|probmirror for i in pair(k))
assert all(together([i for i in by if draft[i]['seri']==s])for s in ('01_4885','02_0036'))
assert len(gs)==736 and len({gid[i] for k in first for i in pair(k)})==31
assert len({i for k in first for i in pair(k)})==64
assert [sum(int(by[i][col]) for i in by) for col in ('pothole','speed_bump','rectangles')]==[2461,2037,462]
assert sum('chosen' in r['flags'].split('|')for r in rows)==73
for s,ids in ss.items():
 print(s,describe(ids),'groups',len({gid[i]for i in ids}),'src test',sum('test' in by[i]['source_splits'] for i in ids),
 'src val',sum('val' in by[i]['source_splits'] for i in ids),'changes',sum(mainpart(i)!=s for i in ids),
 '49',sum(i in earlier for i in ids),'polys',sum(int(by[i]['pothole']) for i in ids),sum(int(by[i]['speed_bump']) for i in ids))
print('first32',Counter(split(pair(k)[0]) for k in first))
print('reviewed classes',Counter((cs[k]['p'],answers[k]['answer'])for k in first))
print('unreviewed',len(cs)-len(first),'mirror suggestions',len(probmirror))
print('quality',[(root(i),split(i))for i in by if draft[i]['ek_kontrol']=='1'])
from html import escape
import base64
dest=Path(sys.argv[2])
assert dest.parent.resolve()==Path.cwd().resolve() and not dest.exists()
assert sha(raw)=='6fccfab426b662eb6deb7fc8877227ffed2a9be4ef6c7ef3c4379e574ccd9877'
assert len(answers)==32 and sum(cs[k]['p'] for k in first)==8
assert [sum('test' in by[i]['source_splits'] for i in ss[s])for s in parts]==[119,16,277]
assert [sum('val' in by[i]['source_splits'] for i in ss[s])for s in parts]==[15,174,11]
assert len(probmirror)==3
assert len({gid[i] for i in by if cat(i)=='N'})==58
def csvout(name,records):
 with (dest/name).open('x',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]),delimiter=';')
  w.writeheader();w.writerows(records)
def save(name,b):
 with (dest/name).open('xb') as f:f.write(b)
def jsout(obj):return json.dumps(obj,ensure_ascii=False,indent=2).encode('utf-8')
def shortname(i):return root(i).removesuffix('_jpg')
def action(k):
 if k in mirrors:return 'ayna_notu'
 if k in unsure:return 'belirsiz_birlikte'
 return 'ayni_sahne'
def role(i):
 if i==pref[first[5]]:return 'tercih_pic263'
 if i==pref[first[7]]:return 'net_pic51'
 if i==pair(first[5])[0]:return 'pic263_tercih_edildi'
 if i==pair(first[7])[0]:return 'goruntu_kalitesi_kontrol'
 return ''
def pct(n):return ('%.1f'%(100*n/len(rows))).replace('.',',')
def fmt(n):return format(n,',').replace(',','.')
def digest_ok(i):
 r=by[i]
 for kind in ('image','label'):
  p=(v5/r[kind+'_path']).resolve()
  assert p.is_relative_to(v5.resolve()) and p.stem==i and sha(p.read_bytes())==r[kind+'_sha256']
for i in by:digest_ok(i)
print('Verified',len(by),'pairs',flush=True)
label={'same':'Aynı sahne','unsure':'Emin değilim'}
partlabel={'train':'Eğitim','val':'Doğrulama','test':'Test'}
notes={6:'Temsilci tercihi sağdaki pic-263. Soldaki görüntü korunuyor.',
       7:'Kontrast farklı. Yol yüzeyindeki çatlaklar ve su birikintisi benzer.',
       8:'Sağdaki pic-51 daha net. Soldaki pic-33 ayrıca kalite kontrolünde.',
       9:'Bakış açısı farklı. Çukurların sırası ve arka plandaki araçlar benzer.',
       20:'Kamera açısı değişiyor. Kasisin konumu ve sabit çevre örtüşüyor.',
       27:'Parlaklık ve kontrast farklı. Kasis, yol ve araç aynası örtüşüyor.',
       31:'Kasisin üstündeki hareketli nesneler değişse de çevre örtüşüyor.'}
decisions=[]; candidates=[]; group_rows=[]; stats=[]; roster=[]; cards=[]
in_review={i:k for k in first for i in pair(k)}
group_checks=defaultdict(list)
direct=defaultdict(list)
for k,c in cs.items():
 l,r=pair(k);g=gid[l]
 assert gid[r]==g
 direct[l].append(k);direct[r].append(k);group_checks[g].append(k)
 candidates.append(dict(no=c['no'],case_id=k,id_a=l,id_b=r,ad_a=root(l),ad_b=root(r),v5_a=by[l]['proposal'],v5_b=by[r]['proposal'],
                        karar=answers[k]['answer'] if k in answers else '',durum='kullanici_karari' if k in answers else 'otomatik_aday',
                        otomatik_ayna_ipucu=int(c['mirror']),grup=g,taslak_a=split(l),taslak_b=split(r)))
for k in first:
 a=answers[k];l,r=pair(k);c=cs[k];num=c['no'];s=split(l)
 decision=dict(no=num,case_id=k,id_sol=l,id_sag=r,sol=root(l),sag=root(r),karar=a['answer'],not_metni=a['note'],
              yorum=action(k),otomatik_ayna_ipucu=int(c['mirror']),temsilci_onerisi=pref.get(k,''),
              v5_sol=by[l]['proposal'],v5_sag=by[r]['proposal'],grup=gid[l],taslak=s)
 decisions.append(decision)
 def fig(i):
  data=base64.b64encode((v5/by[i]['image_path']).read_bytes()).decode('ascii')
  sub=' · Önerilen temsilci' if i==pref.get(k) else ' · Kalite kontrolü' if role(i)=='goruntu_kalitesi_kontrol' else ''
  return f'<figure><img alt="{escape(root(i))}" width="640" height="640" loading="lazy" src="data:image/jpeg;base64,{data}"><figcaption>{escape(shortname(i))}{sub}</figcaption></figure>'
 tag=action(k)
 info=notes.get(num,'Ayna notu nedeniyle iki yön aynı eğitim grubunda.' if k in mirrors else 'Tarama ayrıca ayna benzerliği buldu.' if k in probmirror else '')
 note=f"<p class='quote'>“{escape(a['note'])}”</p>" if a['note'] else ''
 cards.append(f"""<article data-group="{tag}" data-class="{'P' if c['p'] else 'B'}" data-split="{s}" data-no="{num}">
 <header><strong>{num:02d} · {'Çukur' if c['p'] else 'Kasis'}</strong><span>{label[a['answer']]}</span></header>
 <div class="pics">{fig(l)}{fig(r)}</div>
 <div class="txt"><p class="route">{partlabel[by[l]['proposal']]} + {partlabel[by[r]['proposal']]} → İkisi de {partlabel[s].lower()} bölümünde</p>{note}<p>{escape(info)}</p></div>
 </article>""")
for g in sorted(gs):
 ids=gs[g]
 group_rows.append(dict(grup=g,taslak=assignment[g],goruntu=len(ids),yalniz_cukur=partsizes[g][1],yalniz_kasis=partsizes[g][2],
  iki_sinif=partsizes[g][3],negatif=partsizes[g][4],eski_grup_sayisi=len({draft[i]['senaryo_grup'] for i in ids}),
  kullanici_ciftleri='|'.join(str(cs[k]['no'])for k in group_checks[g]if k in answers),
  ek_otomatik_cift=sum(k not in answers for k in group_checks[g]),kaynak_test=sum('test' in by[i]['source_splits']for i in ids)))
for i,r in by.items():
 k=in_review.get(i)
 roster.append(dict(id=i,source_name=root(i),packs=r['packs'],source_splits=r['source_splits'],v5_proposal=r['proposal'],
     onceki_senaryo=mainpart(i),taslak=split(i),grup=gid[i],onceki_grup=draft[i]['senaryo_grup'],
     pothole=r['pothole'],speed_bump=r['speed_bump'],rectangles=r['rectangles'],flags=r['flags'],
     onceki_49=int(i in earlier),negatif_karar=draft[i]['insan_karari'],pozitif_cift=cs[k]['no'] if k else '',
     pozitif_karar=answers[k]['answer'] if k else '',ayna_notu=int(k in mirrors),ek_otomatik_cift=sum(q not in answers for q in direct[i]),
     temsilci_ve_kalite=role(i),ek_kontrol=draft[i]['ek_kontrol'],training_approval=r['training_approval'],
     image_sha256=r['image_sha256'],label_sha256=r['label_sha256']))
for s in parts:
 ids=ss[s];n,p,b,m,neg=describe(ids)
 stats.append(dict(bolum=s,toplam=n,yuzde=pct(n),yalniz_cukur=p,yalniz_kasis=b,iki_sinif=m,negatif=neg,cukur_var=p+m,kasis_var=b+m,
   cukur_poligonu=sum(int(by[i]['pothole']) for i in ids),kasis_poligonu=sum(int(by[i]['speed_bump']) for i in ids),
   grup=len({gid[i] for i in ids}),kaynak_test=sum('test' in by[i]['source_splits'] for i in ids),
   kaynak_val=sum('val' in by[i]['source_splits'] for i in ids),onceki_49=sum(i in earlier for i in ids)))
tbody=''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in (partlabel[r['bolum']],fmt(r['toplam']),'%'+r['yuzde'],fmt(r['cukur_var']),fmt(r['kasis_var']),r['iki_sinif'],r['negatif'],r['grup']))+'</tr>' for r in stats)
page=(Path('Araclar')/'pozitif_sonuc.sablon').read_text('utf-8')
for key,val in [('%%ROWS%%',tbody),('%%CARDS%%',''.join(cards))]:
 assert page.count(key)==1
 page=page.replace(key,val)
dest.mkdir(exist_ok=False)
save('kararlar.json',raw)
csvout('karar_ozeti.csv',decisions)
csvout('bolum_taslagi.csv',roster)
csvout('bolum_ozeti.csv',stats)
csvout('gruplar.csv',group_rows)
csvout('eslesme_kontrolu.csv',candidates)
save('SONUC.html',page.encode('utf-8'))
save('kontrol.json',jsout(dict(kaynak=source.name,karar_sha256=sha(raw),envanter_sha256=h['inventory'],inceleme_anahtari=d['key'],
    durum='taslak',egitim_baslatildi=False,dogrulanan_goruntu_etiket=len(rows),gruplar=len(gs),pozitif_karar=len(answers),
    ayna_notlari=[cs[k]['no']for k in first if k in mirrors],belirsiz_diger=[cs[k]['no']for k in first if k in unsure],
    negatif_grup=len(previous['decisions']),otomatik_aday=len(cs)-len(answers),onceki_49_korundu=True,bolumler=stats,
    sha256={p.name:sha(p.read_bytes()) for p in sorted(dest.iterdir())})))
print('saved',dest,flush=True)
