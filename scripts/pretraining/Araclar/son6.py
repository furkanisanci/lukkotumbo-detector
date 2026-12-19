"""Build offline review only. Execute once from the D1 folder with the 917 decisions file."""
if not __debug__:raise RuntimeError("Run without -O")
from pathlib import Path
import json,csv,hashlib
def unique(p):
 m=dict(p)
 assert len(m)==len(p)
 return m
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
v=Path('Veri_v6');reg=v/'03_Kayitlar';out=Path('D1_917_Inceleme')
import sys,base64,hashlib
from birlestir import read_labels,put
decision=Path(sys.argv[1])
assert sha(decision)=='43e4c9cadc9c70433d12865518a96d17974815b4a683c22cbedc5f22d8114d6c'
j=json.loads(decision.read_bytes(),object_pairs_hook=unique)
chk=json.loads((out/'kontrol.json').read_bytes())
def js(fn):return json.loads((out/fn).read_text('utf-8').split('=',1)[1].strip()[:-1],object_pairs_hook=unique)
base=js('veri.js');detail=js('ek.js')
assert sha(reg/'envanter.csv')==j['inventory']==chk['v6']==detail['key']
assert sha(out/'veri.js')==j['viewer']==chk['viewer']==detail['viewer']
assert j['version']=='D1-917-v1'
with (reg/'envanter.csv').open(encoding='utf-8-sig')as f:V=unique([(r['id'],r)for r in csv.DictReader(f,delimiter=';')])
rec=unique([(c['no'],c)for c in base+detail['extra']])
ans=unique([(a['no'],a)for a in j['decisions']])
assert len(ans)==j['completed']==6
for k,a in ans.items():
 c=rec[k];i=c['id'];r=V[i]
 assert a['id']==i and a['source']==c['name']==r['source_name'] and a['pack']==c['pack']==r['kaynak'] and a['split']==c['split']==r['bolum']
 assert a['within917']==(c in base) and a['answer']in ('keep','fix','hold','exclude')
 assert a['imageSha256']==r['image_sha256']==sha(v/r['image_path'])
 assert a['labelSha256']==r['label_sha256']==sha(v/r['label_path'])
 assert [[float(v)for v in s.split()]for s in (v/r['label_path']).read_text().splitlines()]==c['new'] and len(c['new'])==c['n']

assert [*ans]==[26,29,66,'D710','D790','D840'] and all(a['split']=='test' for a in ans.values())
def picture(k):
 r=V[rec[k]['id']]
 p=v/r['image_path']
 assert sha(p)==r['image_sha256'] and sha(v/r['label_path'])==r['label_sha256']
 return 'data:image/jpeg;base64,'+base64.b64encode(p.read_bytes()).decode()

def poly(*coords):
 assert len(coords)%2==0 and len(coords)>=6
 return [1,*[round(v/640,8) for v in coords]]
def txt(polys):
 return (''.join(str(p[0])+' '+' '.join(str(x)for x in p[1:])+'\n' for p in polys)).encode('ascii')
def check(ps):
 encoded=txt(ps)
 p,rect,bad,cycles=read_labels(encoded)
 assert ps==p and not bad and len(cycles)==len(set(cycles))==len(ps) and all(a[0]==1 for a in ps)
 return hashlib.sha256(encoded).hexdigest()
# Coordinates are in the 640x640 decoded frame. Keep untouched vertices unchanged.
prev={k:rec[k]['new']for k in ans}
right26=poly(394,406,472,405,552,407,639,408,639,420,547,417,465,417,394,413)
right29=poly(332,408,414,407,501,408,582,410,639,413,639,423,583,422,502,419,415,419,332,416)
# The faint second row is inferred using the same sequence, positioned in each frame separately.
far710=poly(171,256,213,250,260,244,282,241,292,247,249,253,201,259,165,262)
far790=poly(360,237,408,243,458,249,503,256,510,263,481,260,427,252,381,246,353,243)
far840=poly(95,234,153,224,199,218,271,211,282,219,232,225,182,231,132,239,87,243)
a=prev[66]
near66=[a[0],
 poly(11,370,390,299,368,313,351,332,3,398),
 a[2],a[3],a[4],
 poly(444,433,614,391,633,422,431,459),a[6],
 poly(7,625,315,548,316,584,139,621,94,632,75,637,4,639),
 poly(387,530,636,467,636,512,358,574,370,560)]
b=prev['D790']
near790=[poly(7,455,235,514,247,536,254,551,4,489),
 poly(313,535,637,621,639,638,602,639,313,566),b[1],
 poly(43,413,58,395,175,419,191,448),
 poly(313,447,638,519,640,547,313,473),
 poly(102,378,119,359,162,368,166,392),
 poly(297,394,634,464,634,488,304,420),
 poly(141,348,158,338,159,351),
 poly(276,352,637,415,636,438,287,375)]
near840=[poly(101,585,324,532,327,556,190,586,162,585,138,587,116,594,99,600),
 poly(383,517,624,461,637,495,359,556,369,535)]
new={26:prev[26]+[right26],29:prev[29]+[right29],66:near66,
 'D710':prev['D710']+[far710],'D790':near790+[far790],'D840':near840+[far840]}
# Each output row keeps the reference of its source row, or 0 for additions.
links={26:[1,0],29:[1,0],66:[1,2,3,4,5,6,7,8,8],'D710':[1,2,3,4,0],
 'D790':[1,1,2,3,3,4,4,5,5,0],'D840':[1,1,0]}
def option(k,ps,key):
 parents=links[k][:len(ps)]
 assert len(ps)==len(parents)
 return dict(kind=key,polys=ps,digest=check(ps),parents=parents,
             paint=['added'if ref==0 else 'same'if prev[k][ref-1]==p else 'adjusted'for ref,p in zip(parents,ps)])
def choices(k):
 opts=[option(k,new[k],'suggested')]
 if k in ('D790','D840'):opts.append(option(k,new[k][:-1],'visible_only'))
 return opts
for k in ans:
 assert len(set(links[k])-{0})==len(prev[k])
 for opt in choices(k):
  assert opt['digest']!=ans[k]['labelSha256']
  print(k,opt['kind'],len(opt['polys']),opt['paint'])

texts={
 26:('Sağdaki eksik parça','Soldaki maskeyi korudum. Yolun sağında görünen sarı-siyah parça için ikinci bir maske çizdim. Ortadaki boşluk iki maskenin dışında.', [['Sağ parça',319,260,321]]),
 29:('İkinci görünümde sağ parça','Bu karede sağ parça daha uzun görünüyor. Maskeyi bu görüntünün kenarlarına göre çizdim. Soldaki maske aynı kaldı.', [['Sağ parça',309,252,331]]),
 66:('Ayna çevresindeki sınırlar','Yakındaki yükseltileri ayrı, uzaktaki maskeyi olduğu gibi bıraktım. Ayna kenarına değen iki sınırı daralttım. En alttaki çizimi ayna sapının iki yanına ayırdım.', [['Ayna sapı',208,391,249],['Ayna kenarı',261,249,271],['Uzak bölge',51,128,244]]),
 'D710':('Uzaktaki silik sıra','Öndeki dört çizimi korudum. Fazla aydınlık olan bu karede uzaktaki sıra silik. 700 ve 720 karelerini referans alarak bir uzak maske önerdim. Kontrastı artırıp kontrol edebilirsin.', [['Uzak bölge',119,154,205],['Yakın bölge',0,105,455]]),
 'D790':('Aynanın iki yanı ve uzak sıra','Aynanın kestiği dört çizimi görünür parçalara ayırdım. Sol alttaki küçük çizimi korudum. Uzaktaki sıra için bir maske ekledim. Aynanın sol üstündeki küçük parça özellikle incelemeye değer.', [['Ayna',68,258,352],['Uzak bölge',323,151,211],['Küçük parça',105,274,131]]),
 'D840':('Ön plandaki çizim ve uzak sıra','Öndeki çizimi ayna sapı ve motorun ön kısmından ayırdım. Uzaktaki beyaz sıra için de bir maske önerdim. Yükselti olduğundan emin değilsen yalnızca ön plandaki düzeltmeyi seçebilirsin.', [['Uzak bölge',55,109,256],['Ayna sapı',201,404,236],['Alt kenar',44,484,156]])
}
cases=[]
for k,a in ans.items():
 title,body,focus=texts[k]
 r=rec[k]
 cases.append(dict(no=k,id=r['id'],name=r['name'],split=a['split'],pack=a['pack'],within917=a['within917'],imageSha256=a['imageSha256'],labelSha256=a['labelSha256'],previous=a['answer'],note=a['note'],title=title,body=body,focus=focus,original=prev[k],options=choices(k)))
def digest(b):return hashlib.sha256(b).hexdigest()
def ser(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode('ascii')
references=[dict(no=k,name=rec[k]['name'],id=rec[k]['id'],imageSha256=V[rec[k]['id']]['image_sha256'],polys=rec[k]['new'])for k in ['K58','K59']]
data=dict(version='D1-final-six-v1',inventory=j['inventory'],viewer=j['viewer'],decisionsSha=sha(decision),cases=cases,references=references)
data['key']=digest(ser(data))
qa=Path('D1_Son6_Kontrol')
assert all(not (qa/n).exists()for n in ['oneriler.json','kontrol.json'])
dest=Path('D1_Son_6_Karari.html')
assert not dest.exists()
def embed(x):
 return json.dumps(x,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
images={k:picture(k)for k in [*ans,'K58','K59']}
template=Path('Araclar/son6.sablon').read_text('utf-8')
script=Path('Araclar/son6.js').read_text('utf-8')
doc=template.replace('%%JS%%',script).replace('%%PHOTO%%',embed(images)).replace('%%DATA%%',embed(data))
assert '%%' not in doc
put(qa/'oneriler.json',embed(data))
put(dest,doc)
put(qa/'kontrol.json',json.dumps(dict(version=data['version'],key=data['key'],inventory=j['inventory'],html=sha(dest),proposals=sha(qa/'oneriler.json'),decisionsSha=sha(decision)),indent=2))
print('OK',dest.name,len(cases),dest.stat().st_size,data['key'])
