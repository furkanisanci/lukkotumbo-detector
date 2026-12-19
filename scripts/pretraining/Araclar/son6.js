'use strict';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const data=JSON.parse($('#data').textContent), pics=JSON.parse($('#photos').textContent);
const list=data.cases, key='d1-final-six-'+data.key, ns='http://www.w3.org/2000/svg';
let records={},index=0,c,variant=0,crop=[0,0,640],focusIdx=-1,drag=null,enhance=false,stack=false;
const labels={proposal:'Öneriyi kabul et',original:'Mevcut kalsın',hold:'Beklet',exclude:'Hariç tut'};
const saved=x=>records[x.id]||{answer:'',option:null,note:''};
function make(tag,text){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;return el}
function node(tag,attrs){
 const el=document.createElementNS(ns,tag);
 for(const [k,v]of Object.entries(attrs))el.setAttribute(k,v);
 return el
}
function warn(){$('#feedback').textContent='Tarayıcı yerel kayıt yapamadı. Kapatmadan önce kararlarını indir.'}
try{
 const raw=JSON.parse(localStorage.getItem(key)||'{}');
 for(const x of list){
  const r=raw[x.id];
  if(r&&typeof r.note==='string'&&r.note.length<=750&&(Object.hasOwn(labels,r.answer)||r.answer==='')&&
    (r.answer==='proposal'?x.options.some(o=>o.digest===r.option):r.option===null))records[x.id]={answer:r.answer,option:r.option,note:r.note};
 }
}catch{warn()}
function persist(){try{localStorage.setItem(key,JSON.stringify(records))}catch{warn()}}
function view(no,title,ps,colors){
 const svg=node('svg',{viewBox:'0 0 640 640',role:'img','aria-label':title});
 svg.append(node('image',{x:0,y:0,width:640,height:640,href:pics[no]}));
 ps.forEach((p,i)=>{
  const points=p.slice(1).map(q=>q*640).join(' ');
  const shape=node('polygon',{points,'class':colors[i]});
  svg.append(shape);
 });
 return svg
}
function optionName(x,o){
 if(!o)return '';
 if(x.options.length===1)return 'Öneri';
 return o.kind==='suggested'?'Ayna düzeltmesi + uzak maske':'Yalnız ayna düzeltmesi'
}
function update(){
 const completed=list.filter(x=>saved(x).answer).length;
 $('#count').textContent=completed+' / 6 karar';$('#progress').value=completed;
 $('#continue').textContent=completed===list.length?'6 kararı indir · JSON':index===list.length-1?'Eksik karara git →':'Sonraki →';
 $('#download').disabled=!Object.keys(records).length;
 $('#download').textContent=completed===6?'6 kararı indir · JSON':'Kararları indir · JSON';
 $$('nav button').forEach((b,i)=>{
  const x=list[i],done=!!saved(x).answer;
  b.textContent=x.no+(done?' ✓':'');b.classList.toggle('done',done);b.setAttribute('aria-current',String(i===index));
  b.title=x.name+(done?' · '+labels[saved(x).answer]:'');
 });
 const r=saved(c), o=c.options.find(a=>a.digest===r.option),showing=c.options[variant];
 const mismatch=r.answer==='proposal'&&r.option!==showing.digest;
 for(const b of $$('[data-answer]'))b.setAttribute('aria-pressed',String(b.dataset.answer===r.answer&&!mismatch));
 $('#accept').textContent=c.options.length>1?'Gösterilen öneriyi kabul et':'Öneriyi kabul et';
 $('#picked').textContent=''+c.no+'　·　'+(r.answer==='proposal'?optionName(c,o)+' kabul edildi':r.answer?labels[r.answer]:'Henüz karar verilmedi')+
    (mismatch?'　·　Farklı öneriyi izliyorsun. Seçimin değişmedi.':'');
 $('#clear').disabled=!records[c.id];
}
function applyCrop(v,which=-1){
 const side=Math.min(640,Math.max(80,v[2]));
 crop=[Math.max(0,Math.min(640-side,v[0])),Math.max(0,Math.min(640-side,v[1])),side];
 focusIdx=which;
 for(const s of $$('#viewer svg'))s.setAttribute('viewBox',[crop[0],crop[1],side,side].join(' '));
 $('#viewer').classList.toggle('zoom',side<640);
 $('#scale').textContent=(640/side).toLocaleString('tr-TR',{maximumFractionDigits:1})+'×';
 $('#in').disabled=side<=80;$('#out').disabled=side>=640;
 $$('#focus button').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===0?side===640:i-1===which)));
}
function zoom(f,px=.5,py=.5){
 const s=Math.max(80,Math.min(640,crop[2]*f));
 applyCrop([crop[0]+(crop[2]-s)*px,crop[1]+(crop[2]-s)*py,s])
}
function visual(){
 const root=$('#viewer');
 for(const klass of ['lines','changes','vanish'])root.classList.toggle(klass,$('#layers').value===klass);
 root.classList.toggle('bright',enhance&&c.no!=='D710');root.classList.toggle('wash',enhance&&c.no==='D710');
 $('#contrast').setAttribute('aria-pressed',String(enhance));
 root.classList.toggle('stack',stack);$('#stack').textContent=stack?'Yan yana':'Alt alta';
}
function renderProposal(){
 const o=c.options[variant];
 $('#right .pane').replaceChildren(view(c.no,'Önerilen kasis maskeleri',o.polys,o.paint));
 $('#right figcaption span').textContent=o.polys.length+' çizim';
 $('#right figcaption b').textContent=c.options.length===1?'Öneri':variant===0?'Öneri A':'Öneri B';
 $$('[data-option]').forEach((b,i)=>b.setAttribute('aria-pressed',String(i===variant)));
 $('#desc').textContent=variant===0?c.body:'Bu seçenekte yalnızca ön plandaki çizimlerin ayna ve motor sınırları düzeltildi. Uzak bölgeye yeni maske eklenmedi.';
 const multi=new Set(o.parents.filter(n=>n>0&&o.parents.filter(j=>j===n).length>1)).size;
 $('#risk').hidden=!multi;
 $('#risk').textContent=multi?'Aynanın böldüğü '+multi+' çizim için görünür parçalar ayrı tutuldu. YOLO bu parçaları ayrı nesneler olarak sayabilir. '+o.polys.length+' çizim, '+o.polys.length+' fiziksel kasis olduğu anlamına gelmez.':'';
 applyCrop(crop,focusIdx);update()
}
function show(n){
 index=(n+list.length)%list.length;c=list[index];drag=null;
 const r=saved(c);variant=Math.max(0,c.options.findIndex(o=>o.digest===r.option));
 $('#title').textContent=c.no+'　'+c.title;
 $('#source').textContent=c.name+'　·　Paket '+c.pack+'　·　Test';
 $('#oldNote').textContent='Önceki notun　“'+c.note+'”';
 $('#trace').textContent='Görüntü kimliği　'+c.id+'　·　Önceki kararın　'+(c.previous==='keep'?'Koru':'Düzelt');
 $('#variant').hidden=c.options.length<2;$('#ref').hidden=c.no===26||c.no===29;$('#ref').open=false;
 $('#left .pane').replaceChildren(view(c.no,'Mevcut kasis maskeleri',c.original,c.original.map(()=>'old')));
 $('#left figcaption span').textContent=c.original.length+' çizim';
 $('#note').value=r.note;
 $('#focus').replaceChildren();
 [['Tümü',0,0,640],...c.focus].forEach(([name,x,y,s],i)=>{
  const b=make('button',name);b.onclick=()=>applyCrop([x,y,s],i-1);$('#focus').append(b)
 });
 crop=[0,0,640];focusIdx=-1;enhance=false;$('#layers').value='';renderProposal();visual();
}
function choose(answer){
 const note=$('#note').value;
 if(answer||note)records[c.id]={answer,option:answer==='proposal'?c.options[variant].digest:null,note};
 else delete records[c.id];
 persist();update()
}
for(const b of $$('[data-answer]'))b.onclick=()=>choose(b.dataset.answer);
for(const b of $$('[data-option]'))b.onclick=()=>{variant=Number(b.dataset.option);renderProposal()};
$('#clear').onclick=()=>{$('#note').value='';choose('')};
$('#note').oninput=()=>{
 const rec={...saved(c),note:$('#note').value};
 if(rec.answer||rec.note)records[c.id]=rec;else delete records[c.id];persist();update()
};
list.forEach((item,i)=>{const b=make('button',item.no);b.onclick=()=>show(i);$('nav').append(b)});
$('#prev').onclick=()=>show(index-1);$('#next').onclick=()=>show(index+1);
$('#contrast').onclick=()=>{enhance=!enhance;visual()};
$('#stack').onclick=()=>{stack=!stack;visual()};
$('#layers').onchange=visual;
$('#in').onclick=()=>zoom(.69);$('#out').onclick=()=>zoom(1/.69);
document.addEventListener('keydown',e=>{
 if(e.altKey||e.metaKey||e.ctrlKey||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;
 if(e.key==='ArrowRight')show(index+1);if(e.key==='ArrowLeft')show(index-1);
 if(e.key==='Escape')applyCrop([0,0,640]);
});
for(const pane of $$('.pane')){
 pane.ondblclick=e=>{const rect=pane.getBoundingClientRect();if(crop[2]<200)applyCrop([0,0,640]);else{
  const s=crop[2]*.45;applyCrop([crop[0]+crop[2]*(e.clientX-rect.left)/rect.width-s/2,crop[1]+crop[2]*(e.clientY-rect.top)/rect.height-s/2,s])
 }};
 pane.onpointerdown=e=>{if(crop[2]===640||!e.isPrimary)return;pane.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,pan:crop.slice(),ratio:crop[2]/pane.clientWidth}};
 pane.onpointermove=e=>{if(drag&&drag.id===e.pointerId)applyCrop([drag.pan[0]-(e.clientX-drag.x)*drag.ratio,drag.pan[1]-(e.clientY-drag.y)*drag.ratio,drag.pan[2]])};
 pane.onlostpointercapture=pane.onpointercancel=pane.onpointerup=()=>{drag=null}
}
for(const r of data.references){
 const f=make('figure'),cap=make('figcaption','Karar '+r.no.slice(1)+' · '+r.name),pane=make('div');
 pane.style.aspectRatio='1';pane.append(view(r.no,r.name,r.polys,r.polys.map(()=>'added')));f.append(cap,pane);$('.refs').append(f)
}
function exportFile(){
 const decisions=list.filter(x=>records[x.id]).map(x=>({
  no:x.no,id:x.id,source:x.name,split:x.split,pack:x.pack,within917:x.within917,imageSha256:x.imageSha256,labelSha256:x.labelSha256,
  previous:x.previous,answer:saved(x).answer,option:saved(x).option,note:saved(x).note
 }));
 return {version:data.version,key:data.key,inventory:data.inventory,viewer:data.viewer,decisionsSha:data.decisionsSha,
   completed:decisions.filter(x=>x.answer).length,decisions}
}
$('#download').onclick=()=>{
 const file=exportFile(),link=make('a');
 link.download='D1-son-6-kararlari-'+Date.now()+'.json';
 link.href=URL.createObjectURL(new Blob([JSON.stringify(file,null,2)],{type:'application/json'}));document.body.append(link);link.click();link.remove();
 setTimeout(()=>URL.revokeObjectURL(link.href),1500);
 $('#feedback').textContent='İndirme başlatıldı. Dosyada '+file.completed+' karar var.'
};
$('#continue').onclick=()=>{
 const first=list.findIndex(x=>!saved(x).answer);
 if(first===-1){$('#download').click();return}
 show(index===list.length-1?first:index+1);$('#navrow').scrollIntoView({block:'start'})
};
show(0);
