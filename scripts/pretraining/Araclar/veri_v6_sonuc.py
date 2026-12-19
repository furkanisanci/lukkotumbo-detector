"""Build the offline, read-only comparison from verified label files."""
from pathlib import Path
import base64,csv,hashlib,json
from html import escape
from birlestir import read_labels,put
root=Path.cwd()
v5=root/'Veri_v5'
out=root/'Veri_v6'
reg=out/'03_Kayitlar'
check=json.loads((reg/'kontrol.json').read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
for k,v in check['checksums'].items():assert sha((out/k).read_bytes())==v
def load(name):
 with (reg/name).open(encoding='utf-8-sig',newline='')as f:return list(csv.DictReader(f,delimiter=';'))
records=load('degisiklikler.csv')
inventory={r['id']:r for r in load('envanter.csv')}
def fmt(n):return f'{n:,}'.replace(',','.')
def row(m):
 fields=['goruntu','sadece_cukur','sadece_kasis','ikisi','negatif','cukur_maskesi','kasis_maskesi']
 label={'train':'Eğitim','val':'Doğrulama','test':'Test','all':'Toplam'}[m['bolum']]
 return '<tr><th scope="row">'+label+'</th>'+''.join('<td>'+fmt(m[k])+'</td>'for k in fields)+'</tr>'
table=''.join(map(row,check['summary']))
captions={22:'Eksik çukur eklendi. Mevcut kasis korundu.',35:'Yakındaki kasis de işaretlendi.',50:'Üst üste gelen dört çizimden yalnızca dördüncüsü kaldı.',64:'Kasis sınırı yolun eğimine göre düzeltildi.',48:'Üç çizimin sınırları değişti. Sınıf kasis olarak kaldı.',49:'Diğer görünümde de üç kasis olarak işaretlendi.',58:'Şeritler ayrı ayrı sayılmadı. Yakın ve uzak kasis için birer maske var.',59:'58 ile aynı sayım kuralı uygulandı. Altı çizim iki bölgeye indi.',33:'Tek çizimin doğru olduğunu belirttin. Orijinal TXT aynen korundu.',18:'Bu görüntü beklemede. Üç bölümün de dışında kaldı. Orijinali ve etiketi v5’te duruyor.',16:'İlk turda bu görüntüyü çıkardın. Aynı adı taşıyan diğer üç görüntü korundu.'}
cards=[]
order={'proposal':0,'original':1,'hold':2,'exclude':3}
for d in sorted(records,key=lambda r:(order[r['karar']],int(r['no']))):
 i=d['id'];n=int(d['no'])
 image=(v5/d['v5_goruntu']).read_bytes()
 assert sha(image)==d['image_sha256']
 b64=base64.b64encode(image).decode()
 old=(v5/d['v5_etiket']).read_bytes()
 assert sha(old)==d['v5_label_sha256']
 def annotations(data):
  polys,_,bad,_=read_labels(data)
  assert not bad
  return polys
 before=annotations(old)
 after=None
 if i in inventory:
  new=(out/inventory[i]['label_path']).read_bytes()
  assert sha(new)==d['label_sha256']
  after=annotations(new)
  assert (old!=new)==(d['karar']=='proposal')
 cards.append(dict(no=n,name=d['ad'],id=i,photo=b64,old=before,new=after,txt=captions[n],
    state={'proposal':'Düzeltildi','original':'Korundu','hold':'Beklemede','exclude':'Hariç'}[d['karar']],
    part={'train':'Eğitim','val':'Doğrulama','test':'Test','':'Bölümlerin dışında'}[d['bolum']]))
doc=r"""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>LukkoTumbo · D1 / Veri_v6</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f7;color:#142b34;font:15px/1.45 'Segoe UI',Arial,sans-serif}main,header>div{width:min(1100px,94%);margin:auto}header{background:#10343d;color:#f9ffff;padding:25px 0 22px}h1{font-size:clamp(23px,4vw,34px);margin:3px 0;line-height:1.2;letter-spacing:-.6px}header p{color:#ceebea;margin:7px 0 0}small{font-size:12px;letter-spacing:1.3px;font-weight:700;color:#8ce2d1}section{padding:20px 0 0}h2{font-size:21px;margin:0 0 10px;letter-spacing:-.3px}button{font:inherit;font-weight:600;border:1px solid #becdd0;background:white;color:#183943;cursor:pointer;padding:6px 12px;border-radius:7px}button:hover{background:#e3eeef}button[aria-current=true]{background:#0c6664;color:white;border-color:#0c6664}button:focus-visible,a:focus-visible{outline:3px solid #d07813;outline-offset:3px}.line,nav,.controls{display:flex;align-items:center;flex-wrap:wrap;gap:8px}.line{justify-content:space-between;margin-bottom:8px}nav{gap:6px;margin-bottom:12px}.tag{font-size:13px;color:#145454;border:1px solid #bbd6d4;border-radius:6px;background:#e2f3ee;padding:4px 8px}article,.box{background:white;border:1px solid #dce4e6;border-radius:12px;overflow:hidden}article{padding:14px 18px 17px}article p{margin:4px 0 12px}#title{font-weight:650;overflow-wrap:anywhere}#key{font-size:13px;color:#546974;overflow-wrap:anywhere}figure{margin:0;position:relative;min-width:0}figcaption{background:#183740;color:white;padding:7px 10px;font-size:14px;display:flex;align-items:center;flex-wrap:wrap;justify-content:space-between;gap:2px}#viewer{display:grid;grid-template-columns:1fr 1fr;gap:12px;max-width:980px;margin:auto}figure>div{position:relative;background:#d8e0e1;aspect-ratio:1}figure{overflow:hidden;border-radius:7px}img,svg{display:block;width:100%;height:100%}svg{position:absolute;inset:0}.hidden svg{display:none}polygon{stroke-width:2.6;fill-opacity:.2;stroke-linejoin:round;filter:drop-shadow(0 0 1px #152633)}.placeholder{display:grid;place-content:center;text-align:center;color:#4b6269;background:#eff4f4}.legend{font-size:14px;display:flex;gap:16px;align-items:center}.legend b{display:flex;align-items:center;gap:5px}.legend b:before{content:'';width:12px;height:12px;border-radius:50%;background:#ffaf27;border:1px solid #9e5f00}.legend b+b:before{background:#26e3da;border-color:#057574}.box{overflow:auto}table{width:100%;border-collapse:collapse;white-space:nowrap;font-variant-numeric:tabular-nums}td,th{text-align:right;padding:9px 12px;border-bottom:1px solid #e8edee}th:first-child{text-align:left}thead{font-size:13px;background:#e4efee}tbody tr:last-child{font-weight:700;background:#f8fbfb}ul{padding-left:22px;margin:0}li{margin-bottom:7px}footer{margin:20px 0 35px;display:flex;gap:18px;flex-wrap:wrap;border-top:1px solid #c4d4d7;padding-top:14px}a{color:#08615e;font-weight:600}p.note{color:#51636a;font-size:14px;margin:8px 0}
@media(max-width:690px){#viewer{grid-template-columns:1fr}article{padding:10px}.placeholder{aspect-ratio:auto;min-height:130px}nav button{padding:6px 9px}header{padding:17px 0}}
</style></head>
<body><header><div><small>LUKKOTUMBO　 /　 D1　 /　 VERİ V6</small><h1>8 etiket güncellendi, 1 etiket korundu</h1><p>10 kararın tamamı işlendi. 18 numara beklemede, önceki turdan 16 numara hariç. İkisi de v5’te saklanıyor.</p></div></header>
<main><section><div class="line"><h2>Önce ve sonra</h2><div class="controls"><span class="legend"><b>Çukur</b><b>Kasis</b></span><button id="toggle" aria-pressed="true">Maskeleri gizle</button></div></div>
<nav aria-label="İnceleme kayıtları"></nav>
<article><div class="line"><span id="title"></span><span id="state" class="tag"></span></div><p id="desc" aria-live="polite"></p><div id="viewer"></div></article>
<div class="line"><p id="key"></p><span class="controls"><button id="back">← Önceki</button><button id="next">Sonraki →</button></span></div></section>
<section><h2>3.181 görüntü · 4.487 maske</h2><div class="box"><table><thead><tr><th>Bölüm</th><th>Görüntü</th><th>Yalnız çukur</th><th>Yalnız kasis</th><th>İkisi</th><th>Negatif</th><th>Çukur maskesi</th><th>Kasis maskesi</th></tr></thead><tbody>%%TABLE%%</tbody></table></div>
<p class="note">767 görüntüde çukur, 1.873 görüntüde kasis var. Her iki sınıfın bulunduğu 23 görüntü bu iki sayıya da dahil. Negatif görüntülerin etiket dosyaları boş.</p></section>
<section><h2>Eğitimden önce</h2><ul>
<li><strong>Özel veri adayı.</strong> 67 öncelikli görüntü incelendi. Aktif 65 kaydın 57’si korundu, 8’i değişti. Diğer 3.116 görüntü bu turda tek tek incelenmedi. Bunların 917’sinde eski bir düzeltme işareti bulunuyor. Bu işaret tek başına etiket hatasını kanıtlamaz.</li>
<li><strong>Sahne kontrolü.</strong> 736 grup, tamamı içeride kalan 1.443 pozitif çift ve 22 negatif grup kendi bölümlerinde kaldı. Birebir aynı piksel içeriği bulunmadı. Bilinmeyen sahne benzerlikleri hâlâ olabilir.</li>
<li><strong>Dağılım.</strong> Eğitimdeki 295 negatif aynı gündüz serisinden, doğrulamadaki 206 negatif aynı gece serisinden. Doğrulamanın %43,1’i negatif. Yanlış alarmları ayrıca raporlayın. Kasis içeren 1.873 görüntünün 1.412’si eğitim, 160’ı doğrulama, 301’i testte.</li>
<li><strong>Proje bölümleri.</strong> İndirilen kaynaklarda test olarak geçen 412 görüntüden 119’u eğitim, 16’sı doğrulama, 277’si testte. Sonuçları projenin kendi ayrımına göre adlandırın. Model seçimi için test bölümünü kullanmayın.</li>
<li><strong>Kaynaklar.</strong> A, B, D ve E korundu. labels.zip dışarıda. Yalnızca dikdörtgen olduğu için hiçbir etiket elenmedi. 423 görüntüde 452 dikdörtgen kaldı. Orijinaller v5’te. Model eğitimi başlatılmadı.</li></ul></section>
<footer><a href="03_Kayitlar/degisiklikler.csv">11 kaydın ayrıntıları</a><a href="03_Kayitlar/bolum_ozeti.csv">Dağılım</a><a href="03_Kayitlar/envanter.csv">Envanter</a><a href="03_Kayitlar/kontrol.json">Kontrol kaydı</a><a href="data.yaml">Yerel data.yaml</a></footer></main>
<script id="cases" type="application/json">%%DATA%%</script>
<script>
const cards=JSON.parse(document.getElementById('cases').textContent),get=id=>document.getElementById(id),nav=document.querySelector('nav'),ns='http://www.w3.org/2000/svg';
let index=0;
function make(t,text){const el=document.createElement(t);if(text!==undefined)el.textContent=text;return el}
function panel(c,polys,title){
 const f=make('figure'),top=make('figcaption'),box=make('div');
 top.append(make('b',title),make('span',polys?polys.length+' maske':c.state));f.append(top,box);
 if(!polys){box.className='placeholder';box.append(make('strong','v6 dışında'),make('span','Orijinal dosya v5’te saklanıyor.'));return f}
 const img=make('img');img.alt=c.no+'. kayıt · '+title;img.src='data:image/jpeg;base64,'+c.photo;
 const svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 640 640');
 for(const [k,...xy] of polys){
  const poly=document.createElementNS(ns,'polygon'),color=k?'#26e3da':'#ffaf27';
  poly.setAttribute('fill',color);poly.setAttribute('stroke',color);poly.setAttribute('points',xy.map(v=>v*640).join(' '));svg.append(poly)
 }
 box.append(img,svg);return f
}
cards.forEach((c,j)=>{const b=make('button',c.no+(j>=8?' · '+c.state:''));b.onclick=()=>show(j);nav.append(b)});
function show(n){
 index=(n+cards.length)%cards.length;const c=cards[index];
 Array.from(nav.children).forEach((b,j)=>b.setAttribute('aria-current',String(j===index)));
 get('title').textContent=c.no+' / '+c.name;get('desc').textContent=c.txt;get('state').textContent=c.state+' · '+c.part;
 get('viewer').replaceChildren(panel(c,c.old,'v5 · Orijinal'),panel(c,c.new,'v6 · Sonuç'));
 get('key').textContent=(index+1)+' / '+cards.length+'　·　'+c.id;
}
get('back').onclick=()=>show(index-1);get('next').onclick=()=>show(index+1);
get('toggle').onclick=()=>{const off=get('viewer').classList.toggle('hidden');get('toggle').textContent=off?'Maskeleri göster':'Maskeleri gizle';get('toggle').setAttribute('aria-pressed',String(!off))};
document.addEventListener('keydown',e=>{if(e.ctrlKey||e.altKey||e.metaKey)return;if(e.key==='ArrowRight')show(index+1);if(e.key==='ArrowLeft')show(index-1)});
show(0);
</script></body></html>"""
put(out/'SONUC.html',doc.replace('%%TABLE%%',table).replace('%%DATA%%',json.dumps(cards,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')))
print('OK',len(cards),(out/'SONUC.html').stat().st_size)
