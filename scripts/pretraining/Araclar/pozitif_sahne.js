'use strict';
const $=id=>document.getElementById(id);
const D=JSON.parse($('data').textContent), F=D.frames, C=D.cases;
const byId=new Map(C.map(c=>[c.id,c])), byCluster=new Map();
for(const c of C){
 if(!byCluster.has(c.cluster))byCluster.set(c.cluster,[]);
 byCluster.get(c.cluster).push(c)
}
const queueNames={first:'İlk tur',cross:'Diğer bölüm geçişleri',inside:'Aynı bölüm',more:'Ek karşılaştırmalar',all:'Tüm çiftler'};
const classes={all:'Tüm sınıflar',p:'Çukur içeren',b:'Kasis içeren'};
const labels={train:'Eğitim',val:'Doğrulama',test:'Test'};
const scores={same:'Aynı sahne',different:'Farklı sahneler',unsure:'Emin değilim'};
const queues=Object.fromEntries(Object.keys(queueNames).map(k=>[k,k==='all'?C:C.filter(c=>c.kind===k)]));
const answerButtons=Array.from(document.querySelectorAll('[data-answer]'));
const storageKey='lukko.positive.'+D.key;
const textNum=n=>n.toLocaleString('tr-TR');
const make=(tag,text='',css='')=>{let node=document.createElement(tag);node.textContent=text;if(css)node.className=css;return node};
const blank=()=>({answer:'',note:''});
let answers=new Map(),flagged=new Set(),historyLog=[],dirty=false,writeOK=true;
let queue='first',cls='all',list=queues.first,pos=0,zoomIndex=0,renderId=0;
const current=()=>list[pos], result=(c=current())=>answers.get(c.id)||blank();
const ready=arr=>arr.reduce((s,c)=>s+(result(c).answer?1:0),0);
const subset=(q,k)=>queues[q].filter(c=>k==='all'||c[k]);
const name=id=>F[id].name.replace(/_jpg$/i,'');
const uri=id=>'data:image/jpeg;base64,'+$('pic-'+id).textContent;
const pad=n=>String(n).padStart(2,'0');
function notice(s,warning=false){$('message').textContent=s;$('message').className=warning?'warn':''}
function progress(){
 const n=ready(queues.first), total=ready(C);
 $('progress').textContent='İlk tur '+n+' / '+queues.first.length+' · Toplam '+total+' karar';
 $('done').textContent='Bu listede '+ready(list)+' / '+list.length+' karar';
 $('marked').textContent=flagged.size?'Etiket kontrolü için işaretlenen '+flagged.size+' fotoğraf':'';
 $('intro').textContent=n===queues.first.length?'İlk tur tamamlandı. Kararları indirip JSON dosyasını paylaşabilirsin. Diğer listeler isteğe bağlı.':'İlk turda '+queues.first.length+' çift var. Bu turu bitirip kararları indirmen yeterli. Diğer listeler isteğe bağlı.';
 const val=result().answer;
 answerButtons.forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.answer===val)));
 $('clear').disabled=!val;$('undo').disabled=!historyLog.length;
 $('skip').disabled=ready(list)===list.length;
 const start=Math.floor(pos/32)*32,end=Math.min(start+32,list.length);
 $('steps').replaceChildren();$('steps').style.setProperty('--n',end-start);
 for(let i=start;i<end;i++){
  let btn=make('button'),a=result(list[i]).answer;
  btn.dataset.choice=a;btn.setAttribute('aria-current',String(i===pos));
  btn.title=(i+1)+'. çift · '+(scores[a]||'Karar bekliyor');btn.setAttribute('aria-label',btn.title);
  btn.onclick=()=>go(i);$('steps').append(btn)
 }
 const opt=$('jump').options[pos];if(opt)opt.textContent=jumpText(current(),pos);
}
function pack(){
 const decisions=[];
 for(const c of C){
  const a=result(c);
  if(a.answer||a.note)decisions.push({caseId:c.id,kind:c.kind,frames:c.ids,names:c.ids.map(i=>F[i].name),answer:a.answer,note:a.note})
 }
 return {version:D.version,inventory:D.inventory,key:D.key,queue,cls,currentId:current().id,
         completedPriority:ready(queues.first),completedTotal:ready(C),flaggedImages:Array.from(flagged),decisions}
}
function persist(change=false){
 if(change)dirty=true;
 try{localStorage.setItem(storageKey,JSON.stringify(pack()));writeOK=true}catch{writeOK=false}
 if(!writeOK)notice('Tarayıcı yerel kayda izin vermedi. Devam etmek için kararları indir.',true)
}
function check(state){
 if(!state||state.version!==D.version||state.inventory!==D.inventory||state.key!==D.key||
    !Array.isArray(state.decisions)||!Array.isArray(state.flaggedImages)||!Object.hasOwn(queueNames,state.queue)||!Object.hasOwn(classes,state.cls))throw Error('header');
 const resume=subset(state.queue,state.cls);
 if(!resume.some(c=>c.id===state.currentId))throw Error('position');
 const next=new Map(),flags=new Set(state.flaggedImages);
 if(flags.size!==state.flaggedImages.length||[...flags].some(id=>typeof id!=='string'||!Object.hasOwn(F,id)))throw Error('flag');
 for(const a of state.decisions){
  const c=byId.get(a.caseId);
  if(!c||next.has(c.id)||a.kind!==c.kind||JSON.stringify(a.frames)!==JSON.stringify(c.ids)||
     JSON.stringify(a.names)!==JSON.stringify(c.ids.map(i=>F[i].name))||typeof a.answer!=='string'||
     (a.answer!==''&&!Object.hasOwn(scores,a.answer))||typeof a.note!=='string'||a.note.length>800)throw Error('answer');
  next.set(c.id,{answer:a.answer,note:a.note})
 }
 const answered=arr=>arr.filter(c=>next.get(c.id)?.answer).length;
 if(answered(queues.first)!==state.completedPriority||answered(C)!==state.completedTotal)throw Error('count');
 return {next,flags}
}
function restore(state,parsed){
 answers=parsed.next;flagged=parsed.flags;historyLog=[];dirty=false;
 selectList(state.queue,state.cls,state.currentId)
}
function addOption(el,val,txt){
 let opt=make('option',txt);opt.value=val;el.append(opt)
}
function jumpText(c,i){return (i+1)+' · '+c.ids.map(name).join(' ↔ ')+(result(c).answer?' · '+scores[result(c).answer]:'')}
function selectList(q,k,id=''){
 queue=q;cls=k;
 if(!subset(q,k).length)cls='all';
 list=subset(q,cls);
 $('queue').value=q;$('cls').replaceChildren();
 for(const [key,val] of Object.entries(classes)){
  let n=subset(q,key).length;if(n)addOption($('cls'),key,val+' ('+n+')')
 }
 $('cls').value=cls;$('jump').replaceChildren();
 list.forEach((c,i)=>addOption($('jump'),String(i),jumpText(c,i)));
 go(Math.max(0,list.findIndex(c=>c.id===id)))
}
function showCase(c){
 if(list.includes(c))go(list.indexOf(c));
 else selectList(c.kind,'all',c.id)
}
function overlay(id){
 const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');
 svg.setAttribute('viewBox','0 0 640 640');svg.setAttribute('aria-hidden','true');
 for(const [cat,points] of F[id].polys){
  const p=document.createElementNS(ns,'polygon'),color=cat===0?'#ff4785':'#21e0ff';
  p.setAttribute('points',points.map(v=>v*640).join(' '));p.setAttribute('stroke',color);p.setAttribute('stroke-width','3');
  p.setAttribute('fill',color);p.setAttribute('fill-opacity','.24');p.setAttribute('stroke-linejoin','round');svg.append(p)
 }
 return svg
}
function picture(id,side){
 let pane=make('div','','panel'),img=new Image();
 img.src=uri(id);img.alt=F[id].name;pane.append(img);
 if($('masks').checked)pane.append(overlay(id));
 if(side===1&&$('flip').checked)pane.style.transform='scaleX(-1)';
 return pane
}
function renderDeck(){
 $('deck').replaceChildren();
 current().ids.forEach((id,j)=>{
  const f=F[id],fig=make('figure','','card'),head=make('figcaption');
  head.append(make('strong',name(id)),make('span',labels[f.proposal]+' · v5','tag '+f.proposal));
  const pic=make('button','','photo');pic.setAttribute('aria-label','Büyüt · '+f.name);
  pic.append(picture(id,j),make('span','⤢'));pic.onclick=()=>showZoom(j);
  const foot=make('div','','subline'),groups=make('div','','tools');
  if(f.count[0])groups.append(make('span',f.count[0]+' çukur','tag pothole'));
  if(f.count[1])groups.append(make('span',f.count[1]+' kasis','tag bump'));
  if(j===1&&$('flip').checked)groups.append(make('span','Aynalı','tag flag'));
  const mark=make('label'),check=make('input');check.type='checkbox';check.checked=flagged.has(id);
  check.onchange=()=>{
   if(check.checked)flagged.add(id);else flagged.delete(id);
   notice(check.checked?'Etiket kontrolü için işaretlendi.':'Etiket işareti kaldırıldı.');
   progress();persist(true)
  };
  mark.append(check,'Etiketi kontrol et');foot.append(groups,mark);fig.append(head,pic,foot);$('deck').append(fig)
 })
}
function showZoom(j){
 zoomIndex=j;const id=current().ids[j];
 $('zoomTitle').textContent=name(id)+(j===1&&$('flip').checked?' · Aynalı':'');
 $('bigPic').replaceChildren(picture(id,j));$('zm').setAttribute('aria-pressed',String($('masks').checked));
 $('zm').textContent=$('masks').checked?'Etiketleri gizle':'Etiketleri göster';
 if(!$('zoom').open)$('zoom').showModal()
}
function renderRelated(){
 $('related').replaceChildren();
 if(!$('similar').open)return;
 for(const c of byCluster.get(current().cluster)){
  if(c===current())continue;
  const b=make('button'),tile=make('div','','panel');
  for(const i of c.ids){
   let img=new Image();img.loading='lazy';img.alt=name(i);img.src=uri(i);tile.append(img)
  }
  const a=result(c).answer;if(a)b.dataset.choice=a;
  b.append(make('span','#'+c.no+' · '+(scores[a]||queueNames[c.kind])),tile,make('span',c.ids.map(name).join(' ↔ ')));
  b.onclick=()=>{showCase(c);window.scrollTo(0,0)};$('related').append(b)
 }
}
function go(i){
 if(i<0||i>=list.length)return;
 pos=i;renderId++;const c=current();
 $('prev').disabled=i===0;$('next').disabled=i===list.length-1;$('index').textContent=(i+1)+' / '+list.length;
 $('jump').value=String(pos);$('flip').checked=false;$('note').value=result().note;
 $('title').textContent=(c.p&&c.b?'Çukur ve kasis':c.p?'Çukur':'Kasis')+' · Çift '+pad(c.no);
 const evidence=c.common>=6?c.common+' ortak görsel nokta':c.near?'Yakın dosya numaraları ve benzer görünüm':'Benzer görünüm';
 $('caption').textContent=(c.v5?'V5 taslağında farklı bölümler':c.scenario?'Alternatif taslakta farklı bölümler':'Aynı bölümdeki adaylar')+' · '+evidence+(c.mirror?' · Ayna olasılığı':'');
 const count=byCluster.get(c.cluster).length-1;
 $('similar').open=false;$('similar').hidden=count===0;
 $('relTitle').textContent='Bu gruptaki diğer çiftleri gör ('+count+')';
 $('related').replaceChildren();notice(result().answer?'Seçimin · '+scores[result().answer]:'1 / 2 / 3 ile karar ver. ← ve → ile gezin.');
 renderDeck();progress();
}
function answer(val){
 const c=current(),old=result();
 if(val===old.answer)return;
 historyLog.push({id:c.id,answer:old.answer});
 if(historyLog.length>1500)historyLog.shift();
 answers.set(c.id,{answer:val,note:old.note});
 notice(val?'Seçimin · '+scores[val]:'Karar kaldırıldı. Notun korundu.');
 progress();persist(true);const requested=++renderId;
 if(val&&$('auto').checked)setTimeout(()=>{
  if(requested===renderId&&!$('zoom').open&&document.activeElement!==$('note')&&pos<list.length-1){go(pos+1);persist()}
 },240)
}
$('undo').onclick=()=>{
 const prev=historyLog.pop();if(!prev)return;
 const c=byId.get(prev.id);
 answers.set(c.id,{answer:prev.answer,note:result(c).note});showCase(c);notice('Son karar geri alındı.');persist(true)
};
$('queue').onchange=e=>{selectList(e.target.value,'all');persist()};
$('cls').onchange=e=>{selectList(queue,e.target.value);persist()};
$('jump').onchange=e=>go(Number(e.target.value));
$('similar').ontoggle=renderRelated;
$('prev').onclick=()=>go(pos-1);$('next').onclick=()=>go(pos+1);
$('masks').onchange=renderDeck;$('flip').onchange=renderDeck;
$('other').onclick=()=>showZoom(1-zoomIndex);
$('close').onclick=$('bigPic').onclick=()=>$('zoom').close();
$('zm').onclick=()=>{$('masks').checked=!$('masks').checked;renderDeck();showZoom(zoomIndex)};
$('skip').onclick=()=>{
 for(let j=1;j<=list.length;j++){
  const i=(pos+j)%list.length;if(!result(list[i]).answer){go(i);break}
 }
};
answerButtons.forEach(b=>b.onclick=()=>answer(b.dataset.answer));
$('clear').onclick=()=>answer('');
$('note').oninput=e=>{
 answers.set(current().id,{answer:result().answer,note:e.target.value});persist(true)
};
document.addEventListener('keydown',e=>{
 if(e.target.matches('input:not([type=checkbox]),select,textarea,[contenteditable=true]')||e.ctrlKey||e.altKey||e.metaKey)return;
 if(e.key==='ArrowLeft'||e.key==='ArrowRight'){
  e.preventDefault();if($('zoom').open)showZoom(1-zoomIndex);else go(pos+(e.key==='ArrowRight'?1:-1))
 }else if(!$('zoom').open&&!e.repeat&&['1','2','3'].includes(e.key)){e.preventDefault();answer(['same','different','unsure'][Number(e.key)-1])}
});
$('save').onclick=()=>{
 const state=pack();check(state);
 const a=make('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(state,null,2)],{type:'application/json'}));
 a.download='D1-pozitif-sahne-kararlari-'+Date.now()+'.json';
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),3500);
 dirty=false;persist();notice('İndirme başlatıldı. JSON dosyasını sakla.')
};
$('open').onclick=()=>$('upload').click();
$('upload').onchange=async e=>{
 const file=e.target.files[0];if(!file)return;
 try{
  if(file.size>12000000)throw Error('file');
  const o=JSON.parse(await file.text()),parsed=check(o);
  if((answers.size||flagged.size)&&!confirm('Bu ekrandaki karar ve notların yerine dosyadakiler yüklensin mi?'))return;
  restore(o,parsed);notice('Kararlar geri yüklendi.');persist()
 }catch{notice('Bu dosya incelemeyle uyumlu değil. Mevcut kararların korundu.',true)}
 finally{e.target.value=''}
};
window.addEventListener('beforeunload',e=>{if(dirty){e.preventDefault();e.returnValue=''}});
for(const [k,val] of Object.entries(queueNames))addOption($('queue'),k,val+' ('+textNum(queues[k].length)+')');
$('method').textContent='Veri_v5 içindeki '+textNum(D.stats.total)+' pozitif fotoğraf tarandı. '+textNum(D.stats.compared)+' görsel çiftinin genel görünümü karşılaştırıldı. '+textNum(D.stats.tested)+' adayda ortak noktalar incelendi. Ekrandaki '+textNum(C.length)+' aday çifti '+textNum(Object.keys(F).length)+' farklı fotoğraftan oluşuyor. İlk tur, farklı bölümlere düşen 32 ayrı grubu örnekliyor. Sonraki listeler isteğe bağlı. Ek karşılaştırmalar zaten bağlantılı görüntüler arasındaki diğer eşleşmeleri içerir.';
selectList('first','all');
try{
 const cached=localStorage.getItem(storageKey);
 if(cached){const o=JSON.parse(cached);restore(o,check(o));notice('Önceki yerel notlar açıldı.')}
}catch{notice('Yerel kayıt açılamadı. Kararlarını JSON olarak indir.',true)}
