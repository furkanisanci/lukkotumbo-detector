'use strict';
const $=id=>document.getElementById(id);
const D=JSON.parse($('data').textContent),F=D.items,Q=D.queues;
const listNames={first:'Öncelikli',classic:'İlk özel kontroller',other:'İkinci inceleme',unstable:'Benzer çekimde fark',mixed:'İki sınıf birlikte',over:'Örtüşen çizimler',wide:'Büyük maskeler',tiny:'Küçük / ince çizimler',blur:'Netlik ve kontrast',marked:'Kaynak düzeltme işareti',boxes:'Dikdörtgen içeren',neg:'Negatifler',settled:'Önceki 73 karar',all:'Tüm veri'};
const clsNames={all:'Tüm sınıflar',P:'Çukur içeren',B:'Kasis içeren',PB:'İki sınıf',N:'Negatif'};
const partNames={all:'Tüm bölümler',train:'Eğitim',val:'Doğrulama',test:'Test'};
const acts={keep:'Koru',fix:'Düzelt',exclude:'Hariç tut',unsure:'Emin değilim'};
const reasons={none:'Gerekçe seç · isteğe bağlı',boundary:'Çizim sınırı yanlış',wrong_class:'Yanlış sınıf',missing:'Eksik nesne',extra:'Fazladan nesne',overlap:'Örtüşme veya tekrar',negative:'Negatif etiketi hatalı',unclear:'Nesne seçilemiyor',blur:'Bozuk veya bulanık görüntü',variant:'Benzer çekimde etiket farkı',other:'Diğer'};
const headlines={quality33:'Önceki netlik notu',clear51:'Daha net görünen fotoğraf',other131:'Alternatif çukur görüntüsü',preferred263:'Önceki temsilci tercihi',classCheck:'Kasis sınıfını doğrula',history:'Önceki çukur incelemesi',disagree:'Benzer çekimde etiket farkı',compare:'Varyantları karşılaştır',mixed:'Her iki sınıfı kontrol et',overlap:'Çizimler örtüşüyor',wide:'Geniş etiket alanı',tiny:'Küçük veya ince çizim',blur:'Görünürlüğü kontrol et',correction:'Kaynakta düzeltme işareti',rectangle:'Dikdörtgen etiket',negative:'Negatif görüntü',chosen:'Önceki etiket seçimi',routine:'Genel etiket kontrolü'};
const shortLabels={quality33:'Netlik',clear51:'Net çekim',other131:'6. çift',preferred263:'Tercih edilen',classCheck:'Kasis sınıfı',history:'Geçmiş kayıt',disagree:'Etiket farkı',compare:'Varyant',mixed:'İki sınıf',overlap:'Örtüşme',wide:'Geniş alan',tiny:'İnce çizim',blur:'Görünürlük',correction:'Kaynak işareti',rectangle:'Dikdörtgen',negative:'Negatif',chosen:'Eski seçim',routine:'Genel'};
const fmt=n=>n.toLocaleString('tr-TR');
const make=(t,text='',css='')=>{let e=document.createElement(t);e.textContent=text;if(css)e.className=css;return e};
const opt=(el,key,txt)=>{const a=make('option',txt);a.value=key;el.append(a)};
const name=i=>F[i].name.replace(/_jpg$/i,'');
const ident=i=>name(i)+(F[i].siblings>1?' · '+i.slice(0,5):'');
const slug=i=>F[i].name+' · '+i.slice(0,7);
const source=i=>$('jpg-'+i)?'data:image/jpeg;base64,'+$('jpg-'+i).textContent:F[i].path;
const own=(o,k)=>typeof k==='string'&&Object.hasOwn(o,k);
const storageKey='lukko.qc.'+D.key;
const blank=()=>({answer:'',note:'',reason:'none',objects:[]});
let responses=new Map(),historyLog=[],dirty=false,queue='first',cls='all',part='all',list=Q.first,pos=0,focusLine=0;
let generation=0,zoomId='',zoomMark=true,zoomFlip=false,zoomFocus=0,canRender=true;
const id=()=>list[pos],res=(i=id())=>responses.get(i)||blank();
const buttons=[...document.querySelectorAll('[data-a]')];
const count=arr=>arr.reduce((s,i)=>s+(res(i).answer?1:0),0);
function message(t,w=false){$('state').textContent=t;$('state').className=w?'warn':''}
function explain(key,f){
 const reasonsText={
 quality33:'8. çiftte pic-33 bulanık görünüyordu. Çukurların sınırları seçiliyor mu? Karşılaştırmak için solda pic-51’i açabilirsin.',
 clear51:'8. çiftte daha net görünen pic-51. Özellikle aşağıda kadrajdan çıkan çukurun ve küçük su birikintilerinin sınırlarına bak.',
 other131:'6. çiftte pic-263’ü tercih etmiştin. Bu pic-131 görüntüsünün kendi çizimini ve netliğini ayrıca değerlendir.',
 preferred263:'6. çiftte tercih ettiğin pic-263. Çizim suyun yanı sıra çukurun kırık sınırlarını da kapsıyor mu?',
 classCheck:'Turkuaz alan gerçekten yükseltilmiş bir kasis mi? Yol yaması veya gölge olasılığını ve pembe çukur çizimlerini ayrı değerlendir.',
 history:f.name.startsWith('pic-288-')?'Önceki kontrol listesinde yer almıştı. Çizgi gerçek çukurun sınırını izliyor mu?':'Bu yolun farklı çekimlerinde etiket sayısı değişiyor. Görünen tüm çukurların ayrı ve doğru çizildiğine bak.',
 disagree:'Hizalanabilen benzer bir görüntüde en az bir sınıfın maskesi belirgin biçimde farklı. Soldan karşılaştırma fotoğrafını açıp eksik veya yanlış sınıf olup olmadığına bak.',
 compare:'Benzer çekimde maskeler farklı görünüyor. Açı ve kadrajın değişmiş olabileceğini dikkate al.',
 mixed:'Pembe çukur ve turkuaz kasis etiketlerinin ikisini de kontrol et. Su, gölge veya yol boyası yanıltabilir.',
 overlap:'Bir çizimin en az yarısı diğerinin içinde. Ayrı nesneler mi, aynı nesne iki kez mi çizilmiş?',
 wide:'En büyük çizim görüntünün yaklaşık %'+fmt(f.cover)+' kadarını kaplıyor. Nesnenin sınırları bu geniş alanı destekliyor mu?',
 tiny:'En küçük alan '+fmt(f.mini)+' piksel², en ince boyut '+fmt(f.narrow)+' piksel. Büyütüp nesnenin seçilip seçilmediğini kontrol et.',
 blur:'Görüntü ayrıntısı veya kontrast düşük. Nesneyi ve çizim sınırını ayırt edebiliyor musun?',
 correction:'Dışa aktarılan kayıtta düzeltme işareti açık. Çizimi doğrudan kontrol et. Kaynak işareti tek başına hata kanıtı sayılmaz.',
 rectangle:'Bu görüntüde '+f.boxes+' dikdörtgen var. Önceki kararına göre şekli korunuyor. Yalnızca gerçek nesneye uyumunu değerlendir.',
 negative:'Kaynakta negatif olarak onaylanmış. Görünen çukur veya kasis yoksa koru. Eksik etiket varsa Düzelt seç.',
 chosen:'Önceki incelemede seçilen sürüm gösteriliyor. Bu görüntüdeki mevcut çizimleri kontrol et.',
 routine:'Nesneler doğru sınıfta mı, eksik veya fazladan bir çizim var mı?'
 };
 return reasonsText[key]
}
function itemQuestion(i){
 const f=F[i],keys=f.flags;
 $('whyTitle').textContent=headlines[keys[0]];$('why').textContent=explain(keys[0],f);
 $('tags').replaceChildren();$('whyList').replaceChildren();
 for(const k of keys){
  $('tags').append(make('span',shortLabels[k],'tag '+(['disagree','overlap','classCheck','quality33'].includes(k)?'fix':'')));
  if(k!==keys[0])$('whyList').append(make('li',explain(k,f)))
 }
 $('whyMore').open=false;$('whyMore').hidden=keys.length<=1;
}
function filtered(q,c,p){
 return Q[q].filter(i=>(c==='all'||F[i].kind.includes(c))&&(p==='all'||F[i].split===p))
}
function data(){
 const entries=[];
 for(const i of Q.all){
  const r=res(i);
  if(!r.answer&&!r.note&&!r.objects.length&&r.reason==='none')continue;
  const f=F[i];
  entries.push({imageId:i,sourceName:f.name,imageSha256:f.sha,labelSha256:f.label,answer:r.answer,note:r.note,reason:r.reason,objects:r.objects.slice()})
 }
 return {version:D.version,key:D.key,inventory:D.inventory,plan:D.plan,queue,cls,part,currentId:id(),
  completedPriority:count(Q.first),completedTotal:count(Q.all),decisions:entries}
}
function verify(o){
 if(!o||o.version!==D.version||o.key!==D.key||o.inventory!==D.inventory||o.plan!==D.plan||
 !own(Q,o.queue)||!own(clsNames,o.cls)||!own(partNames,o.part)||!Array.isArray(o.decisions)||o.decisions.length>Q.all.length||
 !filtered(o.queue,o.cls,o.part).includes(o.currentId))throw Error('version');
 const records=new Map();
 for(const a of o.decisions){
  if(!own(F,a.imageId)||records.has(a.imageId))throw Error('identifier');
  const f=F[a.imageId];
  if(a.sourceName!==f.name||a.imageSha256!==f.sha||a.labelSha256!==f.label||
     (a.answer!==''&&!own(acts,a.answer))||!own(reasons,a.reason)||typeof a.note!=='string'||a.note.length>800||
     !Array.isArray(a.objects)||a.objects.length!==new Set(a.objects).size||
     a.objects.some(n=>!Number.isInteger(n)||n<1||n>f.polys.length))throw Error('record');
  records.set(a.imageId,{answer:a.answer,note:a.note,reason:a.reason,objects:a.objects.slice()})
 }
 const n=arr=>arr.filter(i=>records.get(i)?.answer).length;
 if(n(Q.first)!==o.completedPriority||n(Q.all)!==o.completedTotal)throw Error('count');
 return records
}
function persist(change=false){
 if(change)dirty=true;
 try{localStorage.setItem(storageKey,JSON.stringify(data()))}
 catch{message('Tarayıcı yerel kayda izin vermedi. JSON dosyasını indir.',true)}
}
function restore(o,records){
 responses=records;historyLog=[];dirty=false;switchList(o.queue,o.cls,o.part,o.currentId)
}
function jumpText(i,at){
 return (at+1)+'. '+ident(i)+(res(i).answer?' · '+acts[res(i).answer]:'')
}
function progress(){
 const r=res(),n=count(list),k=count(Q.first),t=count(Q.all);
 $('count').textContent='Öncelikli '+k+' / '+Q.first.length+' · Toplam '+fmt(t)+' karar';
 $('progressText').textContent='Bu listede '+fmt(n)+' / '+fmt(list.length);
 $('bar').style.width=(n/list.length*100)+'%';
 $('guide').textContent=k===Q.first.length?'67 öncelikli kaydı tamamladın. Kararları indirerek JSON dosyasını sakla. Diğer kayıtlar otomatik onaylanmaz.':'İlk 12 kayıt, 67 öncelikli görüntünün içinde. Dilediğin zaman indirip sonradan devam edebilirsin. Listeler kesişebilir. Her görüntü için tek karar saklanır.';
 for(const b of buttons){b.setAttribute('aria-pressed',String(r.answer===b.dataset.a));b.disabled=!canRender}
 $('choice').textContent=acts[r.answer]||'Bekliyor';$('choice').className='tag '+r.answer;
 $('undo').disabled=!historyLog.length;$('clear').disabled=!r.answer;$('skip').disabled=n===list.length;
 $('jump').options[pos].textContent=jumpText(id(),pos);
 const tally={keep:0,fix:0,exclude:0,unsure:0};for(const v of responses.values())if(v.answer)tally[v.answer]++;
 $('asideFoot').textContent=Object.entries(tally).map(([k,v])=>acts[k]+' '+v).join(' · ');
}
function switchList(q,c,p,target=''){
 queue=q;cls=c;part=p;
 if(!filtered(q,c,'all').length)cls='all';
 if(!filtered(q,cls,p).length)part='all';
 list=filtered(q,cls,part);
 $('queue').value=q;$('cls').replaceChildren();$('part').replaceChildren();
 for(const [k,v]of Object.entries(clsNames)){
  const n=filtered(q,k,'all').length;if(n)opt($('cls'),k,v+' ('+fmt(n)+')')
 }
 for(const [k,v] of Object.entries(partNames)){
  const n=filtered(q,cls,k).length;if(n)opt($('part'),k,v+' ('+fmt(n)+')')
 }
 $('cls').value=cls;$('part').value=part;
 const frag=document.createDocumentFragment();list.forEach((i,j)=>opt(frag,String(j),jumpText(i,j)));
 $('jump').replaceChildren(frag);
 go(Math.max(0,list.indexOf(target)))
}
function visit(i){
 if(list.includes(i))go(list.indexOf(i));
 else switchList(Q.first.includes(i)?'first':Q.other.includes(i)?'other':'all','all','all',i)
}
function draw(i,focus,mirror){
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
 svg.setAttribute('viewBox','0 0 640 640');svg.setAttribute('aria-hidden','true');
 const marks=[];
 F[i].polys.forEach(([c,...points],j)=>{
  if(focus&&focus!==j+1)return;
  const shape=document.createElementNS(ns,'polygon'),color=c===0?'#ff3f88':'#24eaff';
  const xy=points.map((a,n)=>(mirror&&n%2===0?1-a:a)*640);
  shape.setAttribute('points',xy.join(' '));shape.setAttribute('stroke',color);shape.setAttribute('stroke-width',focus?'3.6':'2.6');
  shape.setAttribute('stroke-linejoin','round');shape.setAttribute('fill',color);shape.setAttribute('fill-opacity',Number($('op').value)/100);svg.append(shape);
  if($('numbers').checked){
   const xs=xy.filter((_,k)=>k%2===0),ys=xy.filter((_,k)=>k%2===1);
   const cx=Math.max(16,Math.min(624,(Math.min(...xs)+Math.max(...xs))/2));
   let cy=Math.max(16,Math.min(624,(Math.min(...ys)+Math.max(...ys))/2));
   for(let z=0;z<5&&marks.some(m=>Math.hypot(m.x-cx,m.y-cy)<29);z++)cy=Math.max(16,Math.min(624,cy+(cy>480?-30:30)));
   marks.push({x:cx,y:cy,c:color,n:j+1})
  }
 });
 for(const {x,y,c,n}of marks){
  let a=document.createElementNS(ns,'circle'),t=document.createElementNS(ns,'text');
  a.setAttribute('cx',x);a.setAttribute('cy',y);a.setAttribute('r',14);a.setAttribute('fill','#102e3a');a.setAttribute('stroke',c);a.setAttribute('stroke-width',2.4);
  t.textContent=n;t.setAttribute('x',x);t.setAttribute('y',y+6);t.setAttribute('text-anchor','middle');t.setAttribute('fill','#fff');t.setAttribute('font-family','Segoe UI, sans-serif');t.setAttribute('font-size','17');t.setAttribute('font-weight','700');svg.append(a,t)
 }
 return svg
}
function picture(i,mask,mirror=false,focus=0){
 const wrap=make('span','','picture'),img=new Image();
 img.alt=slug(i);
 img.onerror=()=>{
  if(!wrap.isConnected)return;
  wrap.replaceChildren(make('span','Fotoğraf açılamadı. HTML dosyasını Veri_v5 klasörünün yanına geri koy.','error'));
  if(i===id()){canRender=false;progress();message('Görüntü yüklenene kadar karar verilemez.',true)}
 };
 img.src=source(i);if(mirror)img.style.transform='scaleX(-1)';wrap.append(img);
 if(mask&&F[i].polys.length)wrap.append(draw(i,focus,mirror));return wrap
}
function panel(side,i,mask,flip=false,focus=0){
 $(side).replaceChildren(picture(i,mask,flip,focus),make('span','⤢','expand'));
 const f=F[i],foot=$(side+'Foot');foot.replaceChildren(make('span',ident(i)));
 const tags=make('div','','flow');
 if(f.count[0])tags.append(make('span',f.count[0]+' çukur','tag pot'));
 if(f.count[1])tags.append(make('span',f.count[1]+' kasis','tag bump'));
 if(!f.polys.length)tags.append(make('span','Negatif','tag'));
 foot.append(tags)
}
function renderLeft(){
 const a=$('peer').value,compare=!!a,i=a||id(),flip=compare&&$('mirror').checked;
 panel('left',i,compare,flip);
 $('leftTitle').textContent=compare?'Benzer çekim':'Orijinal fotoğraf';
 $('leftTag').textContent=compare?(flip?'Referans · Aynalı':'Referans'):'Çizimsiz';
 $('leftTag').className='tag '+(compare?'fix':'');
 $('mirrorLabel').hidden=$('goPeer').hidden=!compare;
 const link=F[id()].aux.find(x=>x.id===a);
 $('peerInfo').textContent=compare?'Karar sağdaki '+ident(id())+' için geçerli. '+(link?.mirror?'Ayna benzerliği bulundu. ':'')+(link?.iou?'Hizalanmış alanlarda maske uyumu '+link.iou.map((v,j)=>v===null?'':(j?'kasis':'çukur')+' %'+fmt(Math.round(v*100))).filter(Boolean).join(', ')+'.':''):'Benzer görüntüyle kıyaslamak için solda gösterilecek kaydı seç.';
}
function renderMask(){
 const i=id(),f=F[i],visible=$('mask').checked;
 panel('right',i,visible,false,focusLine);
 $('maskTitle').textContent=!f.polys.length?'Negatif':!visible?'Çizim kapalı':focusLine?'Nesne '+focusLine:'Etiketli';
 $('maskTitle').className='tag '+(visible?'keep':'fix');
 const p=$('polyList');p.replaceChildren();
 const r=res();
 for(let n=0;n<=f.polys.length;n++){
  let b=make('button',n?(n+' · '+(f.polys[n-1][0]?'Kasis':'Çukur'))+(r.objects.includes(n)?' ●':''):'Tümü',n?f.polys[n-1][0]?'bump':'pot':'');
  b.setAttribute('aria-pressed',String(n===focusLine));b.classList.toggle('chosen',r.objects.includes(n));
  b.onclick=()=>{focusLine=n;$('mask').checked=true;const top=p.scrollTop;renderMask();p.scrollTop=top};p.append(b)
 }
 const marked=r.objects.includes(focusLine);
 $('flag').disabled=!focusLine;
 $('flag').textContent=focusLine?(marked?'#'+focusLine+' işaretini kaldır':'#'+focusLine+' işaretle'):'Nesne seç ve işaretle';
 const reasons=[];
 if(r.objects.length)reasons.push('İşaretli nesneler '+r.objects.map(v=>'#'+v).join(', '));
 if(f.overlap.length)reasons.push('Örtüşme '+f.overlap.map(v=>'#'+v[0]+' ve #'+v[1]+' (%'+Math.round(100*v[2])+')').join(' · '));
 $('focusHint').textContent=reasons.join('  /  ')||'Tek bir çizime odaklanmak için numarasını seç. Fotoğrafa tıklayarak büyüt.';
 $('leftTools').hidden=!f.polys.length
}
function go(at){
 if(at<0||at>=list.length)return;
 generation++;pos=at;focusLine=0;canRender=true;
 const i=id(),f=F[i],r=res(i);
 $('title').textContent=ident(i);
 $('caption').textContent='Veri_v5 · Paket '+f.pack+' · '+partNames[f.split]+' taslağı · '+f.polys.length+' çizim · Kimlik '+i.slice(0,8);
 $('prev').disabled=pos===0;$('next').disabled=pos===list.length-1;$('index').textContent=fmt(at+1)+' / '+fmt(list.length);$('jump').value=String(pos);
 $('note').value=r.note;$('reason').value=r.reason;$('mask').checked=true;$('mirror').checked=false;
 $('peer').replaceChildren();opt($('peer'),'','Orijinal fotoğraf');
 f.aux.forEach(x=>opt($('peer'),x.id,ident(x.id)+(x.mirror?' · Ayna':'')+' · '+F[x.id].polys.length+' çizim'));
 $('linkRow').hidden=!f.aux.length;
 itemQuestion(i);renderLeft();renderMask();$('polyList').scrollTop=0;progress();
 message(r.answer?'Seçimin · '+acts[r.answer]:'Karar bekliyor.')
}
function update(fields,saveUndo=false){
 const i=id(),before=res(i);
 if(saveUndo){historyLog.push({i,before});if(historyLog.length>3500)historyLog.shift()}
 responses.set(i,{...before,...fields});progress();persist(true)
}
function answer(val){
 if((val&&!canRender)||res().answer===val)return;
 message(val?'Seçimin · '+acts[val]:'Karar kaldırıldı. Notların korundu.');
 update({answer:val},true);
 const token=++generation;
 if(val&&$('auto').checked)setTimeout(()=>{
  if(token===generation&&pos<list.length-1&&!$('zoom').open&&![$('note'),$('reason')].includes(document.activeElement)){go(pos+1);persist()}
 },280)
}
function resetZoom(){
 $('viewport').classList.remove('big');$('zoomSize').textContent='2× büyüt';$('viewport').scrollTo(0,0)
}
function paintZoom(){
 $('viewport').replaceChildren(picture(zoomId,zoomMark,zoomFlip,zoomFocus));
 $('zoomMask').disabled=!F[zoomId].polys.length;
 $('zoomMask').textContent=zoomMark?'Çizimi gizle':'Çizimi göster'
}
function zoom(side){
 const right=side==='right',other=$('peer').value;
 zoomId=right?id():other||id();zoomFlip=!right&&!!other&&$('mirror').checked;
 zoomMark=right?$('mask').checked:!!other;
 zoomFocus=right?focusLine:0;
 $('zoomTitle').textContent=(right?'Karar · ':other?'Referans · ':'Orijinal · ')+ident(zoomId);
 resetZoom();paintZoom();$('zoom').showModal()
}
function toggleSize(e){
 const view=$('viewport');if(view.classList.contains('big')){resetZoom();return}
 const b=view.getBoundingClientRect(),rx=e?(e.clientX-b.left)/b.width:.5,ry=e?(e.clientY-b.top)/b.height:.5;
 view.classList.add('big');$('zoomSize').textContent='Tam görünüm';
 view.scrollLeft=rx*view.scrollWidth-view.clientWidth/2;view.scrollTop=ry*view.scrollHeight-view.clientHeight/2
}
$('viewport').onclick=toggleSize;$('zoomSize').onclick=()=>toggleSize();
$('zoomMask').onclick=()=>{zoomMark=!zoomMark;paintZoom()};
$('close').onclick=()=>$('zoom').close();$('left').onclick=()=>zoom('left');$('right').onclick=()=>zoom('right');
$('flag').onclick=()=>{
 if(!focusLine)return;
 const x=res().objects;update({objects:x.includes(focusLine)?x.filter(n=>n!==focusLine):[...x,focusLine].sort((a,b)=>a-b)},true);
 renderMask();message('Nesne işaretleri güncellendi. Kararını ayrıca seç.')
};
$('mask').onchange=renderMask;$('numbers').onchange=()=>{renderMask();renderLeft()};
$('op').oninput=()=>document.querySelectorAll('.panel polygon,.picture polygon').forEach(p=>p.setAttribute('fill-opacity',Number($('op').value)/100));
$('peer').onchange=()=>{$('mirror').checked=false;renderLeft()};$('mirror').onchange=renderLeft;
$('goPeer').onclick=()=>{if($('peer').value)visit($('peer').value)};
$('prev').onclick=()=>go(pos-1);$('next').onclick=()=>go(pos+1);$('jump').onchange=()=>go(Number($('jump').value));
$('queue').onchange=e=>{switchList(e.target.value,'all','all');persist()};
$('cls').onchange=e=>{switchList(queue,e.target.value,part);persist()};
$('part').onchange=e=>{switchList(queue,cls,e.target.value);persist()};
$('skip').onclick=()=>{for(let k=1;k<=list.length;k++){const a=(pos+k)%list.length;if(!res(list[a]).answer){go(a);break}}};
buttons.forEach(b=>b.onclick=()=>answer(b.dataset.a));$('clear').onclick=()=>answer('');
$('undo').onclick=()=>{
 const a=historyLog.pop();if(!a)return;
 const r=res(a.i);responses.set(a.i,{...r,answer:a.before.answer,objects:a.before.objects});
 visit(a.i);message('Son karar veya nesne işareti geri alındı.');persist(true)
};
$('note').oninput=e=>update({note:e.target.value});
$('reason').onchange=e=>update({reason:e.target.value});
function findItem(){
 const query=$('find').value.trim().toLowerCase();if(!query)return;
 const found=Q.all.filter(i=>i.startsWith(query)||F[i].name.toLowerCase().includes(query));
 if(!found.length){message('Bu ad veya kimlik bulunamadı.',true);return}
 const next=found[(found.indexOf(id())+1)%found.length];visit(next);
 message('Aramada '+found.length+' kayıt bulundu. Tekrar basarak diğer sonuca geçebilirsin.');window.scrollTo(0,0)
}
$('search').onclick=findItem;$('find').onkeydown=e=>{if(e.key==='Enter')findItem()};
document.addEventListener('keydown',e=>{
 if(e.target.matches('input:not([type=checkbox]),select,textarea,[contenteditable=true]')||e.ctrlKey||e.altKey||e.metaKey||$('zoom').open)return;
 if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();go(pos+(e.key==='ArrowRight'?1:-1))}
 if(!e.repeat&&['1','2','3','4'].includes(e.key)){e.preventDefault();answer(['keep','fix','exclude','unsure'][Number(e.key)-1])}
});
$('save').onclick=()=>{
 const o=data();verify(o);
 const a=make('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(o,null,2)],{type:'application/json'}));
 a.download='D1-kalite-kararlari-'+Date.now()+'.json';
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),3500);
 dirty=false;message('İndirme başlatıldı. JSON dosyasını sakla.');persist()
};
$('open').onclick=()=>$('upload').click();
$('upload').onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 try{
  if(file.size>16000000)throw Error('file');
  const o=JSON.parse(await file.text()),parsed=verify(o);
  if(responses.size&&!confirm('Mevcut notların yerine dosyadaki kararlar yüklensin mi?'))return;
  restore(o,parsed);message('Karar dosyası geri yüklendi.');persist()
 }catch{message('Dosya bu incelemeyle uyumlu değil. Mevcut kararların korundu.',true)}
 finally{e.target.value=''}
};
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
for(const [k,v] of Object.entries(listNames))opt($('queue'),k,v+' ('+fmt(Q[k].length)+')');
for(const [k,v] of Object.entries(reasons))opt($('reason'),k,v);
switchList('first','all','all');
try{const cached=localStorage.getItem(storageKey);if(cached){const o=JSON.parse(cached);restore(o,verify(o));message('Yerel kararlar açıldı.')}}catch{message('Yerel kayıt açılamadı. JSON dosyanı sakla.',true)}
