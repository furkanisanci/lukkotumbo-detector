"""Generate read-only evidence from the saved files. No dataset edits."""
from pathlib import Path
import json,csv,base64,hashlib
from html import escape
from birlestir import read_labels,put
if not __debug__:raise RuntimeError("Enable assertion checks")
v6=Path('Veri_v6');v7=Path('Veri_v7');reg=v7/'03_Kayitlar'
def rows(p):
 with p.open(encoding='utf-8-sig')as f:return {r['id']:r for r in csv.DictReader(f,delimiter=';')}
def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
chk=read(reg/'kontrol.json')
assert all(sha((v7/k).read_bytes())==v for k,v in chk['checksums'].items())
old=rows(v6/'03_Kayitlar/envanter.csv')
V=rows(reg/'envanter.csv');changes=rows(reg/'degisiklikler.csv')
cases={r['id']:r for r in read(reg/'oneriler.json')['cases']}
decisions=read(reg/'son_6_kararlari.json')['decisions']
assert len(changes)==len(cases)==len(decisions)==6
assert set(V)==set(old) and set(changes)=={i for i in V if V[i]['label_sha256']!=old[i]['label_sha256']}
for k in ('image_sha256','bolum','grup','image_path','label_path','training_approval'):
 assert all(V[i][k]==old[i][k]for i in V)
descriptions={26:'Sol maske korundu. Sağdaki sarı-siyah parça eklendi.',29:'İkinci görünümde sağdaki boşluk giderildi. Yolun ortasındaki açıklık korundu.',66:'Ayna kenarındaki sınırlar daraltıldı. Alttaki çizim ayna sapının iki yanına ayrıldı.', 'D710':'Öndeki dört maske korundu. Silik görünen uzak sıra için bir maske eklendi.', 'D790':'Aynanın kestiği dört çizim iki parçaya ayrıldı. Uzak sıra eklendi.', 'D840':'Ön çizim ayna sapının iki yanına ayrıldı. Motorun kenarı maskeden çıkarıldı ve uzak sıra eklendi.'}
cards=[]
for a in decisions:
 i=a['id'];r=V[i];c=cases[i];p,=[o for o in c['options']if o['digest']==a['option']]
 img=(v7/r['image_path']).read_bytes()
 b=(v7/r['label_path']).read_bytes()
 before=(v6/r['label_path']).read_bytes()
 assert sha(b)==a['option']==r['label_sha256'] and sha(before)==a['labelSha256'] and sha(img)==a['imageSha256']
 first=read_labels(before)[0];last=read_labels(b)[0]
 assert first==c['original'] and last==p['polys']
 cards.append(dict(no=a['no'],name=r['source_name'],id=i,desc=descriptions[a['no']],old=first,new=last,paint=p['paint'],image=base64.b64encode(img).decode(),focus=c['focus'],txt=r['label_path']))
summary=''
for t in chk['summary']:
 name={'train':'Eğitim','val':'Doğrulama','test':'Test','all':'Toplam'}[t['bolum']]
 ns=[t[k]for k in ('goruntu','sadece_cukur','sadece_kasis','ikisi','negatif','cukur_maskesi','kasis_maskesi')]
 summary+='<tr><th>'+name+'</th>'+''.join('<td>'+f'{n:,}'.replace(',','.')+'</td>'for n in ns)+'</tr>'
doc="""<!doctype html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>LukkoTumbo · Veri_v7 sonuçları</title>
<style>
*{box-sizing:border-box}body{margin:0;font:15px/1.5 'Segoe UI',Arial,sans-serif;color:#17333b;background:#f3f7f7}header{background:#113942;color:white;padding:22px 0 20px}main,header div{width:min(1080px,94%);margin:auto}
small{letter-spacing:2px;font-weight:700;color:#99edda}h1,h2,p{margin:4px 0}h1{font-size:clamp(22px,3.5vw,30px)}h2{font-size:19px}nav,.line,.row,footer{display:flex;align-items:center;gap:8px;flex-wrap:wrap}.line{justify-content:space-between}nav{margin:16px 0 12px}nav button{flex:1}button{color:#153f49;background:white;border:1px solid #a9c4c8;border-radius:7px;font:inherit;font-weight:600;cursor:pointer;padding:7px 13px}button:hover{background:#e1edee}button[aria-pressed=true],button[aria-current=true]{background:#086961;color:white;border-color:#086961}
article,section{background:white;border:1px solid #d2e1e3;border-radius:12px;margin-bottom:12px;padding:14px 17px}
#controls{margin-top:8px;font-size:14px}#viewer{margin:12px auto;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;max-width:920px}figure{margin:0;border-radius:8px;overflow:hidden}figcaption{padding:7px 11px;background:#173b48;color:white;font-weight:600}figure+figure figcaption{background:#0c6159}figure div{position:relative;aspect-ratio:1;overflow:hidden;background:#d6e4e4}
img,svg{position:absolute;display:block;width:100%;height:100%;left:0;top:0}polygon{stroke-width:1.8;stroke-linejoin:round;fill-opacity:.16;filter:drop-shadow(0 0 1px #163139);vector-effect:non-scaling-stroke}.hide svg{display:none}.high img{filter:brightness(.66) contrast(2)}.extra img{filter:brightness(.55) contrast(5.5)}.hint,#legend{font-size:14px;color:#496069}
#legend{justify-content:center;gap:8px 18px}#legend span:before{content:'';display:inline-block;background:var(--c);width:11px;height:11px;border-radius:3px;border:1px solid #6a858a;margin-right:6px}a{color:#00635c;font-weight:600}#src{overflow-wrap:anywhere}.scroller{overflow:auto}table{width:100%;border-collapse:collapse;margin:10px 0;font-size:14px;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}th:first-child{text-align:left}th,td{padding:8px;border-bottom:1px solid #d9e4e5}thead,tbody tr:last-child{background:#e9f4f2;font-weight:700}footer{gap:15px;margin:15px 0 35px}.warning{margin-top:11px;padding:9px;background:#fff4dc;border-radius:6px;color:#67420d}
@media(max-width:640px){article,section{padding:11px}nav{display:grid;grid-template-columns:repeat(3,1fr)}#viewer{grid-template-columns:1fr}button{padding:6px 9px}}
</style></head><body>
<header><div><small>LUKKOTUMBO　/　D1　/　VERİ V7</small><h1>6 test etiketi güncellendi</h1><p>3.181 görüntü korundu. Eğitim ve doğrulama dosyaları aynı kaldı.</p></div></header>
<main><nav aria-label="Görüntü seç"></nav>
<article><div class="line"><h2 id="src"></h2><a id="label">v7 etiketini aç</a></div><p id="desc" aria-live="polite"></p>
<div class="line" id="controls"><div class="row" id="zones"></div><div class="row"><button id="contrast">Kontrast</button><button id="toggle">Çizimleri gizle</button></div></div>
<div id="viewer"></div><div id="legend" class="row"><span style="--c:#ffb14c">Önceki</span><span style="--c:#28fbe1">Yeni</span><span style="--c:#67baff">Düzeltilen</span><span style="--c:white">Korunan</span></div>
<p class="warning">6 karede toplam çizim sayısı 20’den 31’e yükseldi. 5 maske eklendi. Aynanın kapattığı yerler çıkarılınca 6 ek parça oluştu. YOLO ayrı satırlardaki parçaları ayrı nesneler olarak sayabilir.</p></article>
<section><h2>Bölüm ve sınıf dağılımı</h2><div class="scroller"><table><thead><tr><th>Bölüm</th><th>Görüntü</th><th>Yalnız çukur</th><th>Yalnız kasis</th><th>İkisi</th><th>Negatif</th><th>Çukur maskesi</th><th>Kasis maskesi</th></tr></thead><tbody>%%TABLE%%</tbody></table></div>
<p>4.498 maske kontrol edildi. 736 grubun her biri tek bölümde kaldı. 3.175 etiket dosyası v6 ile birebir aynı.</p>
<p class="hint">Özel veri adayı. 71 aktif görüntü için bireysel kalite kararı kaydedildi. 3.110 görüntüde bireysel maske kararı yok. Önceki 16 numaralı kayıt hariç, 18 numaralı kayıt beklemede. Bu sürüm eğitim için otomatik olarak onaylanmadı.</p>
<p class="hint">Doğrulamada 206 negatifin tamamı tek gece serisinden geliyor. Bu görüntüler doğrulamanın %43,1’ini oluşturuyor. Model seçimi için test verisini kullanmayın.</p></section>
<footer><a href="03_Kayitlar/degisiklikler.csv">Altı değişiklik</a><a href="03_Kayitlar/bolum_ozeti.csv">Dağılım</a><a href="03_Kayitlar/envanter.csv">Envanter</a><a href="03_Kayitlar/kontrol.json">Kontrol kaydı</a><a href="data.yaml">data.yaml</a></footer></main>
<script type="application/json" id="data">%%CARDS%%</script>
<script>
const el=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)],items=JSON.parse(el('#data').textContent),ns='http://www.w3.org/2000/svg';
const color={old:'#ffb14c',added:'#28fbe1',adjusted:'#67baff',same:'#fff'};
let index=0;
function tag(name,text){const e=document.createElement(name);if(text!==undefined)e.textContent=text;return e}
function panel(c,old){
 const list=old?c.old:c.new,fig=tag('figure'),box=tag('div'),img=tag('img'),svg=document.createElementNS(ns,'svg');
 const title=(old?'v6 · Önceki':'v7 · Uygulanan')+'　 /　'+list.length+' çizim';
 img.src='data:image/jpeg;base64,'+c.image;img.alt=c.name+' '+title;svg.setAttribute('viewBox','0 0 640 640');
 list.forEach((p,i)=>{const polygon=document.createElementNS(ns,'polygon'),col=color[old?'old':c.paint[i]];
 polygon.setAttribute('points',p.slice(1).map(v=>v*640).join(' '));polygon.setAttribute('stroke',col);polygon.setAttribute('fill',col);svg.append(polygon)});
 box.append(img,svg);fig.append(tag('figcaption',title),box);return fig
}
function zoom(j,x,y,s){
 for(const e of all('#viewer img,#viewer svg'))Object.assign(e.style,{width:(64000/s)+'%',height:(64000/s)+'%',left:(-100*x/s)+'%',top:(-100*y/s)+'%'});
 all('#zones button').forEach((b,k)=>b.setAttribute('aria-pressed',String(k===j)))
}
function show(n){
 index=(n+items.length)%items.length;const c=items[index];el('#src').textContent=c.no+'　'+c.name;el('#desc').textContent=c.desc;el('#label').href=c.txt;
 all('nav button').forEach((b,j)=>b.setAttribute('aria-current',String(index===j)));
 el('#viewer').className='';el('#toggle').textContent='Çizimleri gizle';el('#contrast').setAttribute('aria-pressed','false');
 el('#viewer').replaceChildren(panel(c,true),panel(c,false));el('#zones').replaceChildren();
 [['Tümü',0,0,640],...c.focus].forEach(([name,x,y,s],j)=>{const b=tag('button',name);b.onclick=()=>zoom(j,x,y,s);el('#zones').append(b)});zoom(0,0,0,640)
}
items.forEach((c,j)=>{const b=tag('button',c.no);b.onclick=()=>show(j);el('nav').append(b)});
el('#toggle').onclick=()=>{el('#toggle').textContent=el('#viewer').classList.toggle('hide')?'Çizimleri göster':'Çizimleri gizle'};
el('#contrast').onclick=()=>el('#contrast').setAttribute('aria-pressed',String(el('#viewer').classList.toggle(items[index].no==='D710'?'extra':'high')));
document.addEventListener('keydown',e=>{if(e.key==='ArrowRight')show(index+1);if(e.key==='ArrowLeft')show(index-1)});show(0);
</script></body></html>"""
put(v7/'SONUC.html',doc.replace('%%TABLE%%',summary).replace('%%CARDS%%',json.dumps(cards,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')))
print('Verified selected files, 6 cards, complete v6 to v7 comparison',sha((v7/'SONUC.html').read_bytes()))
