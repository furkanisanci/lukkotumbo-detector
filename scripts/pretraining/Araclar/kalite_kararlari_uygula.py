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

review=Path(sys.argv[1])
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

# The returned export describes reviewer choices, never general training approval.
import base64
sys.path.insert(0,str(root/'Araclar'))
from birlestir import read_labels
from concurrent.futures import ThreadPoolExecutor
if not __debug__: raise RuntimeError("Assertions required")
assert Path(__file__).resolve().parents[1]==root.resolve()
assert sha(raw)=='0e18e61431a70650bde5c5993307fb21c3a35a695897ee90d3da20f9250e720d'
assert set(answers)==set(Q['first']) and d['completedTotal']==d['completedPriority']==len(answers)==67
assert Counter(ans(i)for i in answers)=={'keep':56,'fix':6,'exclude':1,'unsure':4}
assert all(not a['objects'] for a in answers.values())
dest=root/sys.argv[2]
assert dest.parent.resolve()==root.resolve() and not dest.exists()
def frame(n):return Q['first'][n-1]
def ref(s):
 candidates=[i for i in by if i.startswith(s)]
 assert len(candidates)==1
 return candidates[0]
assert all(ans(i)=='keep' for i in Q['classic']+Q['mixed'])
assert all(len({part(i) for i in by if split[i]['grup']==g})==1 for g in {split[i]['grup']for i in by})
def validate_source(i):
 r=by[i]
 assert r['image_sha256']==split[i]['image_sha256']==F[i]['sha'] and r['label_sha256']==split[i]['label_sha256']==F[i]['label']
 assert split[i]['training_approval']==r['training_approval']=='False'
 for kind in ['image','label']:
  p=(v5/r[kind+'_path']).resolve()
  assert p.is_relative_to(v5) and p.stem==i and sha(p.read_bytes())==r[kind+'_sha256']
with ThreadPoolExecutor(5) as pool:list(pool.map(validate_source,by))
print('Verified all underlying pairs',len(by),flush=True)
def valid(x):
 lines=[]
 for p in x:
  assert p[0] in (0,1) and all(math.isfinite(z) and 0<=z<=1 for z in p[1:])
  lines.append(str(p[0])+' '+' '.join(f'{v:.8f}' for v in p[1:]))
 b=('\n'.join(lines)+'\n').encode('ascii')
 rows_,rect,bad,norm=read_labels(b)
 assert len(x)==len(rows_)>0 and not bad and len(set(norm))==len(norm)
 return b
def poly(c,*points):
 assert len(points)%2==0
 return [c,*[round(v/640,8) for v in points]]
def orig(n):return F[frame(n)]['polys']
def one(n,*keep):return [orig(n)[k-1]for k in keep]
def shape(caption,polys,kind='candidate'):
 b=valid(polys)
 return dict(title=caption,kind=kind,polys=polys,digest=sha(b))
cases=[]
def record(n,title,body,tip,refs,options):
 i=frame(n);a=answers[i]
 assert ans(i) in ('fix','unsure') and len(options)==len({x['digest'] for x in options})
 others=[ref(r)for r in refs]
 assert all(split[t]['grup']==split[i]['grup'] for t in others)
 cases.append(dict(no=n,id=i,source=name(i),split=part(i),imageSha256=F[i]['sha'],labelSha256=F[i]['label'],
  question=title,explanation=body,tip=tip,previous=a['answer'],note=a['note'],reason=a['reason'],references=others,
  options=options))
# Coordinates are explicit review proposals for these exact image bytes. No label is replaced.
hole=poly(0,1,174,64,172,114,169,128,151,138,116,185,110,211,130,259,151,289,178,300,203,379,225,491,254,563,261,631,279,606,301,568,319,545,332,539,365,562,384,601,400,633,426,637,442,611,447,559,431,504,410,461,384,406,364,329,334,275,320,226,307,218,292,200,286,139,277,111,264,107,247,101,227,75,220,36,209,1,194)
record(22,'Eksik çukur','Üstteki kasis çizimi korunuyor. Aynı yolun koruduğun çekimlerini karşılaştırıp su birikintisinin bulunduğu bölge için bir çukur sınırı önerdim.','Yansıma gerçek çukurun çevresini gizleyebilir. Pembe sınırı kontrol et.',['347b9','c0f17','658fa'],[shape('Kasis + çukur',orig(22)+[hole])])
bump=poly(1,0,501,58,506,137,513,237,522,337,529,354,530,369,535,382,545,391,556,396,566,396,579,392,592,383,603,371,613,359,617,347,618,240,609,140,599,60,591,0,585)
record(35,'Öndeki kasis eksik','Uzak kasis çizimini korudum. Alt kenardaki sarı ve siyah kasis için ikinci bir maske önerdim. Aynalanmış diğer çekimde de iki etiket var.','Yeni maske alttaki kasisi soldaki görüntü sınırına kadar izliyor.',['a7e05'],[shape('İki kasis',orig(35)+[bump])])
record(50,'Tek kasis, dört çizim','Notunda tek kasis olduğunu belirttin. İlk üç dikdörtgen aynı bölgeyi parçalara ayırıyor. Dördüncü çizim yol boyunca uzanan kasisi tek parça olarak kapsıyor.','Öneride mevcut 4. çizim tek başına korunuyor.',[],[shape('Yalnızca 4. çizim',one(50,4))])
record(64,'Çizim sınırını daralt','Dikdörtgen görüntünün yaklaşık %92’sini kaplıyor. Aynı sahnenin diğer sürümünden yararlanıp çizgili bölgenin eğik kenarını izleyen bir sınır önerdim.','Kırpılmış yakın çekimde nesnenin yükseltisi zor seçiliyor. Çizgili bölgeyi değerlendir.',['5fb1b'],[shape('Eğik sınır',[poly(1,0,0,640,0,640,590,569,528,490,455,414,386,338,318,255,245,168,168,88,94,0,23)])])
# Two photos of the same dirt road. Do not change class based on the wrong_class flag alone.
m48=[poly(1,48,379,78,361,117,349,166,337,216,323,270,314,315,309,367,300,375,310,342,317,296,326,242,337,189,349,122,365,80,379),
     poly(1,12,424,47,403,92,387,138,378,186,372,234,362,284,355,350,350,366,356,347,365,292,370,228,380,185,386,138,398,81,411,43,425,4,435),
     poly(1,0,457,40,447,109,431,173,419,222,407,280,392,349,380,377,378,388,389,392,408,383,421,347,424,260,438,170,453,102,466,0,487)]
m49=[poly(1,96,389,129,369,165,357,211,347,258,335,305,327,347,323,394,315,401,324,371,330,329,338,279,348,231,359,169,374,132,386),
     poly(1,68,428,100,409,140,394,181,386,225,380,269,370,317,363,378,359,391,365,374,373,324,379,264,388,225,394,182,405,132,416,97,429,61,438),
     poly(1,15,461,62,450,121,437,180,425,224,414,279,401,342,390,391,384,403,394,407,413,398,425,364,428,285,441,202,455,139,467,20,492)]
record(48,'1983 · sınır kararı','Üç dikdörtgen birbiriyle örtüşüyor. Aynı sahnenin üçüncü sürümündeki çizimleri de inceleyerek üç ayrı sınır hazırladım.','49. kayıtta sınıfı da sorguladın. Üç çıkıntının gerçekten kasis olduğu kesinleşene kadar iki kaydı da bekletmeni öneririm.',['a6b7a','ddd46'],[shape('Üç kasis varsayımı',m48,'conditional')])
record(49,'1983 · sınıf kararı','Yanlış sınıf işaretledin. Yeni sınıf belirtilmedi. Çizimdeki üç toprak şeridinin kasis olduğu doğrulanırsa kullanılabilecek sınırlar gösteriliyor.','Çukura otomatik çevirmedim. Emin değilsen beklet. Farklı bir sınıf veya nesne sayısı için not ekleyebilirsin.',['71543','a6b7a'],[shape('Üç kasis varsayımı',m49,'conditional')])
record(18,'1278 · belirsiz yol izi','Mevcut etiket uzaktaki dar enine çizgiyi kapsıyor. Yakın karelerde benzer bir iz var ancak kasisin sınırları kesin seçilemiyor.','Yeni bir sınır çizmedim. Belirsizlik sürüyorsa beklet.',['269e9','dcd3a','52b5a'],[])
record(33,'Karanlık sahnede eksik nesne','Sağdaki işaretli şeridin solunda, orta çizginin öte yanında ikinci kısa bir bölüm görünüyor. Diğer açıdaki görüntüde de iki parça işaretli.','Soldaki bölümün sınırı düşük kontrast nedeniyle yaklaşık. Emin değilsen beklet.',['35922','3e20f'],[shape('Sol parçayı ekle',orig(33)+[poly(1,0,339,14,340,41,345,71,352,68,359,37,354,12,349,0,347)],'conditional')])
for n,far,peer in [(58,2,'a3bfd'),(59,1,'532a5')]:
 stripes=[j for j in range(1,6) if j!=far]
 record(n,'Kasis dizisi · çifte sayım','Altıncı çizim yakındaki dört dar çizimin tümünü kapsıyor. Uzaktaki çizim ayrıca korunabilir. Testte aynı bölgeyi hem tek nesne hem dört parça saymamak önemli.',
  'Yakın diziyi tek kasis sayıyorsan iki bölgeyi, her şeridi ayrı sayıyorsan beş çizimi seç. İki karede aynı tanımı kullan.',
  [peer,'70695'],[shape('2 bölge · yakın ve uzak',one(n,far,6),'grouped'),shape('5 çizim · şeritler ve uzak',one(n,1,2,3,4,5),'stripes')])
assert {c['id'] for c in cases}=={i for i in by if ans(i) in ('fix','unsure')}
assert ans(frame(16))=='exclude' and sum(ans(i)=='exclude' for i in by)==1
assert [ans(x) for x in by if name(x)==name(frame(16))].count('keep')==3
print('Draft masks',[(c['no'],len(c['options']))for c in cases])

def active(i):return ans(i)!='exclude'
def held(i):return ans(i) in ('fix','unsure')
kept=[i for i in by if active(i)]
assert len(kept)==3182
assert sum(split[i]['onceki_49']=='1' for i in kept)==49
assert all(not r['training_approval']=='True' for r in rows)
assert all(part(x['id_a'])==part(x['id_b'])for x in load(draft/'eslesme_kontrolu.csv'))
assert [sum(part(i)==s for i in kept)for s in parts]==[2228,478,476]
assert [sum(part(i)==s and not held(i)for i in kept)for s in parts]==[2220,478,474]
status={'keep':'incelemede_koru','fix':'duzeltme_bekliyor','unsure':'karar_bekliyor','exclude':'taslak_disi','pending':'incelenmedi'}
def recordrow(i):
 a=answers.get(i,{})
 return dict(no=F[i]['order'],id=i,source_name=name(i),bolum=part(i),grup=split[i]['grup'],cevap=ans(i),gerekce=a.get('reason',''),
    not_metni=a.get('note',''),isaretli_nesne='|'.join(str(n)for n in a.get('objects',[])),durum=status[ans(i)],kaynak_duzeltme_isareti=int(flag(i,'correction')),
    kaynak_cukur=by[i]['pothole'],kaynak_kasis=by[i]['speed_bump'],kaynak_goruntu=F[i]['sha'],kaynak_etiket=F[i]['label'],
    training_approval='False')
ledger=[recordrow(i) for i in Q['first']]
summary=[]
for s in parts:
 members=[i for i in by if part(i)==s]
 counts=Counter(ans(i) for i in members)
 after=[i for i in members if active(i)]
 summary.append(dict(bolum=s,onceki=len(members),koru=counts['keep'],duzelt=counts['fix'],belirsiz=counts['unsure'],haric=counts['exclude'],
  incelenmeyen=counts['pending'],taslak=len(after),bekleyen_10_disinda=sum(not held(i) for i in after),
  mevcut_cukur_var=sum('P' in cat(i) for i in after),mevcut_kasis_var=sum('B' in cat(i) for i in after),
  mevcut_iki_sinif=sum(cat(i)=='PB' for i in after),negatif=sum(cat(i)=='N' for i in after)))
images={i for c in cases for i in c['references']+[c['id']]}
images.add(frame(16))
frameInfo={i:dict(name=name(i),sha=F[i]['sha'],label=F[i]['label'],polys=F[i]['polys'],part=part(i),answer=ans(i),no=F[i]['order']) for i in sorted(images)}
payload=dict(version='D1-quality-followup-v1',decisionsSha=sha(raw),inventory=d['inventory'],plan=d['plan'],viewerKey=d['key'],cases=cases,frames=frameInfo,excluded=frame(16))
payload['key']=sha(ser(payload))
def write(name,b):
 with (dest/name).open('xb')as f:f.write(b)
def csvout(name,items):
 with (dest/name).open('x',encoding='utf-8-sig',newline='')as f:
  w=csv.DictWriter(f,fieldnames=list(items[0]),delimiter=';');w.writeheader();w.writerows(items)
def fmt(obj):return json.dumps(obj,indent=2,ensure_ascii=False).encode('utf-8')
template=(root/'Araclar/kalite_sonuc.sablon').read_text('utf-8')
pic=[]
for i in sorted(images):
 pic.append('<script type="application/octet-stream" id="pic-'+i+'">'+base64.b64encode((v5/by[i]['image_path']).read_bytes()).decode('ascii')+'</script>')
for token,replacement in [('%%DATA%%',ser(payload).decode('ascii').replace('<',r'\u003c')),('%%IMAGES%%','\n'.join(pic)),('%%JS%%',(root/'Araclar/kalite_sonuc.js').read_text('utf-8'))]:
 assert template.count(token)==1
 template=template.replace(token,replacement)
dest.mkdir(exist_ok=False)
write('kararlar.json',raw)
csvout('karar_ozeti.csv',ledger)
csvout('bolum_ozeti.csv',summary)
csvout('aday_taslagi.csv',[recordrow(i) for i in kept])
csvout('bekleyen_10.csv',[recordrow(c['id']) for c in cases])
write('oneriler.json',fmt(payload))
write('SONUC.html',template.encode('utf-8'))
write('kontrol.json',fmt(dict(karar_sha256=sha(raw),anahtar=payload['key'],envanter=d['inventory'],onceki_plan=d['plan'],
   aday_sayisi=len(kept),acik_kayitlar=10,incelenmeyen=3116,grup_sayisi=len({split[i]['grup'] for i in kept}),
   egitim=False,degisen_kaynak_etiket=0,haric=[frame(16)],karar_sayilari=Counter(map(ans,answers)),
   kaynak_duzeltme_bekleyen=sum(ans(i)=='pending' for i in Q['marked']),dagilim=summary,
   sha256={p.name:sha(p.read_bytes())for p in sorted(dest.iterdir())})))
print('saved',dest.name,summary)
