'use strict';
const $=id=>document.getElementById(id),D=JSON.parse($('data').textContent),F=D.frames,C=D.cases;
const key='lukko.q2.'+D.key, findCase=i=>C.find(c=>c.id===i),buttons=[...document.querySelectorAll('[data-choice]')];
const make=(t,text='',cls='')=>{const el=document.createElement(t);el.textContent=text;if(cls)el.className=cls;return el};
const label={proposal:'Öneri',original:'Mevcut etiket',exclude:'Hariç tut',hold:'Beklet'},part={train:'Eğitim',val:'Doğrulama',test:'Test'};
const reasons={none:'',missing:'Eksik nesne',wrong_class:'Yanlış sınıf',extra:'Fazladan nesne',boundary:'Çizim sınırı'};
const short=i=>F[i].name.replace(/-?_jpg$/,'')+' · '+i.slice(0,6);
const imgUri=i=>'data:image/jpeg;base64,'+$('pic-'+i).textContent;
let entries=new Map(),pos=0,alt=0,changes=[],dirty=false,zoomData=null,showMask=true;
const now=()=>C[pos],resp=(c=now())=>entries.get(c.id)||{answer:'',option:null,note:''};
function message(txt,warn=false){$('status').textContent=txt;$('status').className=warn?'warn':''}
function pack(){
 const decisions=[];
 for(const c of C){
  const v=resp(c);if(!v.answer&&!v.note)continue;
  decisions.push({id:c.id,no:c.no,imageSha256:c.imageSha256,labelSha256:c.labelSha256,previous:c.previous,answer:v.answer,option:v.option,note:v.note})
 }
 return {version:D.version,key:D.key,inventory:D.inventory,plan:D.plan,decisionsSha:D.decisionsSha,current:now().id,
  completed:decisions.filter(v=>v.answer).length,decisions}
}
function verify(d){
 if(!d||!['version','key','inventory','plan','decisionsSha'].every(k=>d[k]===D[k])||!findCase(d.current)||!Array.isArray(d.decisions)||d.decisions.length>C.length)throw Error('header');
 const next=new Map();
 for(const v of d.decisions){
  const c=findCase(v.id);
  if(!c||next.has(c.id)||c.no!==v.no||c.imageSha256!==v.imageSha256||c.labelSha256!==v.labelSha256||c.previous!==v.previous||
  typeof v.answer!=='string'||(v.answer!==''&&!Object.hasOwn(label,v.answer))||typeof v.note!=='string'||v.note.length>800||
  (v.answer==='proposal'?!c.options.some(o=>o.digest===v.option):v.option!==null))throw Error('record');
  next.set(c.id,{answer:v.answer,option:v.option,note:v.note})
 }
 if(d.completed!==[...next.values()].filter(v=>v.answer).length)throw Error('total');
 return next
}
function persist(modified=false){
 if(modified)dirty=true;
 try{localStorage.setItem(key,JSON.stringify(pack()))}catch{message('Tarayıcı yerel kayda izin vermedi. JSON dosyasını indir.',true)}
}
function restore(d,parsed){
 entries=parsed;dirty=false;changes=[];go(C.indexOf(findCase(d.current)))
}
function warning(){
 const picks=[58,59].map(n=>{const c=C.find(a=>a.no===n);return c.options.find(o=>o.digest===resp(c).option)?.kind});
 if(picks.every(Boolean)&&picks[0]!==picks[1])return '58 ve 59 için farklı sayım yöntemleri seçildi. İki kararı karşılaştır.';
 return ''
}
function state(){
 const c=now(),r=resp(),n=pack().completed;
 $('count').textContent=n+' / '+C.length+' karar';
 $('caseList').replaceChildren(make('span','Kayıt','muted'));
 C.forEach((x,j)=>{
  const b=make('button',String(x.no),pos===j?'active':'');b.dataset.s=resp(x).answer;
  b.title=x.question+' · '+(label[resp(x).answer]||'Bekliyor');b.setAttribute('aria-current',String(pos===j));
  b.onclick=()=>go(j);$('caseList').append(b)
 });
 for(const b of buttons)b.setAttribute('aria-pressed',String(b.dataset.choice===r.answer&&(r.answer!=='proposal'||c.options[alt]?.digest===r.option)));
 const p=c.options.find(o=>o.digest===r.option);
 $('choice').textContent=p?p.title:label[r.answer]||'Bekliyor';
 $('choice').className='tag '+(r.answer==='hold'?'fix':r.answer?'keep':'');
 $('clear').disabled=!r.answer;$('undo').disabled=!changes.length;$('skip').disabled=n===C.length;
 if(warning())message(warning(),true)
}
function picture(i,polys,on){
 const pane=make('span','','picture'),img=new Image();img.alt=short(i);img.src=imgUri(i);pane.append(img);
 if(!on||!polys.length)return pane;
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 640 640');
 polys.forEach(([cls,...coords],j)=>{
  const col=cls===0?'#ff4383':'#23ebff',shape=document.createElementNS(ns,'polygon'),xy=coords.map(v=>v*640);
  shape.setAttribute('points',xy.join(' '));shape.setAttribute('stroke',col);shape.setAttribute('fill',col);shape.setAttribute('fill-opacity','.21');
  shape.setAttribute('stroke-width','2.6');shape.setAttribute('stroke-linejoin','round');svg.append(shape);
  if($('numbers').checked){
   const xs=xy.filter((_,k)=>!(k%2)),ys=xy.filter((_,k)=>k%2),mid=a=>Math.max(15,Math.min(625,(Math.min(...a)+Math.max(...a))/2));
   const t=document.createElementNS(ns,'text');t.setAttribute('x',mid(xs));t.setAttribute('y',mid(ys)+6);
   t.setAttribute('text-anchor','middle');t.setAttribute('style','font:700 21px Segoe UI;stroke:#102e3a;stroke-width:5px;paint-order:stroke;fill:white');t.textContent=j+1;svg.append(t)
  }
 });
 pane.append(svg);return pane
}
function sideData(s){
 const c=now(),v=c.options[alt],left=s==='left',i=left&&$('peer').value?$('peer').value:c.id;
 return {i,polys:left?F[i].polys:(v?v.polys:[]),title:left?(i===c.id?'Mevcut etiket':'Referans görüntü'):v?'Çizim önerisi':'Orijinal fotoğraf'}
}
function render(){
 const c=now(),v=c.options[alt];
 for(const side of ['left','right']){
  const {i,polys,title}=sideData(side),mark=$('mask').checked;
  $(side).replaceChildren(picture(i,polys,mark),make('span','⤢','expand'));
  $(side==='left'?'lt':'rt').textContent=title;
  $(side+'Tag').textContent=!polys.length||!mark?'Çizimsiz':polys.length+' çizim';
  const foot=$(side+'Foot');foot.replaceChildren(make('span',short(i)));
  for(let t=0;t<2;t++){
   const n=polys.filter(p=>p[0]===t).length;
   if(n)foot.append(make('span',n+(t?' kasis':' çukur'),'tag '+(t?'bump':'pot')))
  }
 }
 $('apply').hidden=!v;$('apply').textContent=v?'Seç · '+v.title:'Öneriyi seç';
 $('modes').replaceChildren();$('modes').hidden=c.options.length<2;
 if(c.options.length>1){
  $('modes').append(make('span','Sağda önizle','muted'));
  c.options.forEach((o,j)=>{
   const b=make('button',o.title);b.setAttribute('aria-pressed',String(j===alt));
   b.onclick=()=>{alt=j;render();state();if(!warning())message('Önizleme değişti. Karar için Seç düğmesini kullan.')};
   $('modes').append(b)
  })
 }
}
function go(n){
 if(n<0||n>=C.length)return;
 pos=n;const c=now(),r=resp();
 alt=Math.max(0,c.options.findIndex(o=>o.digest===r.option));
 $('prev').disabled=!n;$('next').disabled=n===C.length-1;$('index').textContent=(n+1)+' / '+C.length;
 $('title').textContent='Kayıt '+c.no+' · '+short(c.id);
 $('caption').textContent=[part[c.split]+' taslağı',c.previous==='fix'?'Düzelt':'Emin değilim',reasons[c.reason]].filter(Boolean).join(' · ');
 $('question').textContent=c.question;$('userNote').textContent=c.note?'Notun — “'+c.note+'”':'';
 $('userNote').hidden=!c.note;$('why').textContent=c.explanation;$('tip').textContent=c.tip;
 $('note').value=r.note;$('mask').checked=true;$('peer').replaceChildren(new Option('Mevcut etiket',''));
 c.references.forEach(i=>$('peer').append(new Option(short(i)+(F[i].answer==='keep'?' · Koru':''),i)));
 $('peer').disabled=!c.references.length;
 message(r.answer?'Seçim kayıtlı.':'Karar bekliyor.');render();state()
}
function choose(answer){
 const c=now(),r=resp(),option=answer==='proposal'?c.options[alt].digest:null;
 if(answer===r.answer&&option===r.option)return;
 changes.push({i:pos,a:r.answer,o:r.option});
 entries.set(c.id,{answer,option,note:r.note});
 message(answer?'Seçim kaydedildi.':'Karar kaldırıldı.');state();persist(true)
}
buttons.forEach(b=>b.onclick=()=>choose(b.dataset.choice));$('clear').onclick=()=>choose('');
$('undo').onclick=()=>{const x=changes.pop();if(!x)return;entries.set(C[x.i].id,{...resp(C[x.i]),answer:x.a,option:x.o});go(x.i);persist(true)};
$('note').oninput=e=>{entries.set(now().id,{...resp(),note:e.target.value});persist(true)};
$('skip').onclick=()=>{for(let k=1;k<=C.length;k++){const j=(pos+k)%C.length;if(!resp(C[j]).answer){go(j);break}}};
$('prev').onclick=()=>go(pos-1);$('next').onclick=()=>go(pos+1);
$('peer').onchange=$('mask').onchange=$('numbers').onchange=render;
function paintZoom(){
 $('viewport').replaceChildren(picture(zoomData.i,zoomData.polys,showMask));$('zoomMask').disabled=!zoomData.polys.length;
 $('zoomMask').textContent=showMask?'Çizimleri gizle':'Çizimleri göster'
}
function resetZoom(){$('viewport').classList.remove('big');$('zoomSize').textContent='2× büyüt';$('viewport').scrollTo(0,0)}
for(const side of ['left','right'])$(side).onclick=()=>{
 zoomData=sideData(side);showMask=$('mask').checked;
 $('zoomTitle').textContent=zoomData.title+' · '+short(zoomData.i);resetZoom();paintZoom();$('zoom').showModal()
};
function toggleSize(e){
 const v=$('viewport');if(v.classList.contains('big')){resetZoom();return}
 const b=v.getBoundingClientRect(),x=e?(e.clientX-b.left)/b.width:.5,y=e?(e.clientY-b.top)/b.height:.5;
 v.classList.add('big');$('zoomSize').textContent='Tam görünüm';v.scrollLeft=x*v.scrollWidth-v.clientWidth/2;v.scrollTop=y*v.scrollHeight-v.clientHeight/2
}
$('viewport').onclick=toggleSize;$('zoomSize').onclick=()=>toggleSize();$('zoomMask').onclick=()=>{showMask=!showMask;paintZoom()};$('close').onclick=()=>$('zoom').close();
document.addEventListener('keydown',e=>{
 if(e.target.matches('textarea,select,input[type=text]')||$('zoom').open||e.ctrlKey||e.metaKey||e.altKey)return;
 if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();go(pos+(e.key==='ArrowRight'?1:-1))}
});
$('save').onclick=()=>{
 const o=pack();verify(o);
 const a=make('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(o,null,2)],{type:'application/json'}));
 a.download='D1-duzeltme-kararlari-'+Date.now()+'.json';document.body.append(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(a.href),3500);dirty=false;message('JSON indirmesi başlatıldı.'+(warning()?' '+warning():''),!!warning());persist()
};
$('open').onclick=()=>$('upload').click();
$('upload').onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 try{
  if(file.size>500000)throw Error('size');
  const d=JSON.parse(await file.text()),parsed=verify(d);
  if(entries.size&&!confirm('Mevcut notların yerine dosyadaki kararlar yüklensin mi?'))return;
  restore(d,parsed);persist();if(!warning())message('Kararlar geri yüklendi.')
 }catch{message('Uyumsuz dosya. Mevcut kararların korundu.',true)}
 finally{e.target.value=''}
};
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
go(0);
try{const cached=localStorage.getItem(key);if(cached){const d=JSON.parse(cached);restore(d,verify(d));if(!warning())message('Yerel kararlar açıldı.')}}catch{message('Yerel kayıt açılamadı. JSON dosyanı sakla.',true)}
