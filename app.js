'use strict';
const officialRoot = 'https://www.env.go.jp/park/amami/data/pdf/';
const groups = [
 {id:'park',label:'国立公園・保護',tone:'#3b6b56',wash:'#e2eee5',symbol:'保'},
 {id:'land',label:'地形・地質・土壌',tone:'#85623d',wash:'#f0e9db',symbol:'地'},
 {id:'climate',label:'気候・河川',tone:'#38777b',wash:'#e3f0ee',symbol:'水'},
 {id:'vegetation',label:'植生・地生態',tone:'#4b7341',wash:'#e8efdf',symbol:'森'},
 {id:'use',label:'土地利用・変化',tone:'#937b3b',wash:'#f3edd9',symbol:'変'},
 {id:'wildlife',label:'生物多様性・沿岸',tone:'#476d91',wash:'#e3edf5',symbol:'生'},
 {id:'season',label:'季節・自然文化',tone:'#956264',wash:'#f5e6e3',symbol:'季'},
 {id:'culture',label:'集落・文化財',tone:'#776187',wash:'#eee7f2',symbol:'文'}
];
const rows = [
 ['奄美群島国立公園',8,'park','公園 保護 区域'],
 ['奄美群島国立公園の立地',3.7,'park','島 位置 地理'],
 ['地形',6.9,'land','標高 山地 地形図'],
 ['地質',7.7,'land','岩石 地質図'],
 ['土壌',7,'land','土 地質'],
 ['暖かさの指数',7.5,'climate','気温 温度 気候'],
 ['雨量',7.8,'climate','降水量 気候'],
 ['河川・流域',9.4,'climate','川 水系 流域 マングローブ'],
 ['植生',13.3,'vegetation','植物 森林 植生図 照葉樹林'],
 ['地生態学図',15,'vegetation','地形 地質 生態'],
 ['土地利用（2014年）',7.5,'use','土地 利用 2014 森林 農地'],
 ['土地利用（1976年）',6.8,'use','土地 利用 1976 森林 農地'],
 ['土地利用の変化　森林、水田・農用地',4.6,'use','変遷 森林 水田 農地'],
 ['土地利用の変化　埋立地、ダム',3.8,'use','変遷 埋立 ダム'],
 ['日本の生物多様性ホットスポット　奄美群島',1.5,'wildlife','動物 植物 固有種 生態系'],
 ['沿岸域（マングローブ・サンゴ礁・藻場）',9.6,'wildlife','海 マングローブ 珊瑚 サンゴ 藻場'],
 ['特別天然記念物　アマミノクロウサギ',7.8,'wildlife','黒兎 ウサギ 動物 固有種'],
 ['世界自然遺産「奄美大島、徳之島、沖縄島北部及び西表島」',7.4,'park','世界遺産 登録 区域'],
 ['様々な保護地域制度',7.2,'park','自然保護 国有林 国立公園 保護区域'],
 ['生きものから季節を感じる　空',2.7,'season','鳥 昆虫 四季 渡り'],
 ['生きものから季節を感じる　海',2.8,'season','海 四季 生物'],
 ['ケンムン',2.5,'season','妖怪 民俗 伝承'],
 ['集落景観',5.4,'culture','集落 生活 景観'],
 ['文化財',8.5,'culture','文化 歴史 指定']
];
const maps=rows.map(([title,mb,group,keywords],i)=>({id:i+1,title,mb,group,keywords,url:officialRoot+'atlas'+String(i+4).padStart(2,'0')+'.pdf'}));
const $=id=>document.getElementById(id);
let bundled=new Map(),favorites=new Set(),selected='all',query='',view='grid',activeId=null,activePage=0,zoom=1,fit=true,toastTimer=null,openToken=0;
function prefRead(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}}
function prefWrite(key,value){try{localStorage.setItem(key,JSON.stringify(value))}catch{}}
favorites=new Set(prefRead('atlas-favorites',[]));view=prefRead('atlas-view','grid')==='list'?'list':'grid';
async function loadBundled(){try{let items=window.AMAMI_ATLAS_MANIFEST;if(!items){const res=await fetch('./assets/maps/manifest.json');if(!res.ok)throw new Error('HTTP '+res.status);items=await res.json();}bundled=new Map(items.filter(x=>Number.isInteger(x.id)&&x.pages?.length&&x.thumbnail).map(x=>[x.id,x]));}catch(e){toast('軽量版の一覧を読み込めません。原本PDFは利用できます。')}}
function availableRecord(id){return bundled.get(id)}
function filesize(bytes){if(bytes<1024*1024)return Math.max(1,Math.round(bytes/1024))+' KB';return (bytes/1024/1024).toFixed(1)+' MB'}
function toast(message){clearTimeout(toastTimer);$('toast').textContent=message;$('toast').classList.add('show');toastTimer=setTimeout(()=>$('toast').classList.remove('show'),3600)}
function favButton(n){return favorites.has(n)?'★':'☆'}
function toggleFavorite(id){if(favorites.has(id))favorites.delete(id);else favorites.add(id);prefWrite('atlas-favorites',[...favorites]);render();if(activeId===id)updateViewerFavorite()}
function norm(s){return String(s).normalize('NFKC').toLowerCase().replace(/\s+/g,' ').trim()}
function matches(m){if(selected==='favorite'&&!favorites.has(m.id))return false;if(!['all','favorite'].includes(selected)&&m.group!==selected)return false;const text=norm('map'+m.id+' map '+m.id+' '+m.title+' '+m.keywords+' '+groups.find(g=>g.id===m.group).label);return norm(query).split(' ').every(word=>text.includes(word))}
function renderFilters(){const opts=[{id:'all',label:'すべての資料',count:24},{id:'favorite',label:'お気に入り',count:favorites.size},...groups.map(g=>({...g,count:maps.filter(m=>m.group===g.id).length}))];$('filters').replaceChildren(...opts.map(item=>{const b=document.createElement('button');b.type='button';b.className='filter'+(selected===item.id?' active':'');b.setAttribute('aria-pressed',selected===item.id);const mark=document.createElement('span');mark.className='cat-dot';mark.style.setProperty('--swatch',item.tone||'#6c8779');mark.setAttribute('aria-hidden','true');const name=document.createElement('span');name.textContent=item.label;const count=document.createElement('span');count.className='count';count.textContent=item.count;b.append(mark,name,count);b.onclick=()=>{selected=item.id;render()};return b}));$('sectionTitle').textContent=opts.find(x=>x.id===selected)?.label||'すべての資料'}
function thumbURL(id){return bundled.get(id)?.thumbnail||null}
function createCard(m){const g=groups.find(x=>x.id===m.group),card=document.createElement('article');card.className='card';card.style.setProperty('--tone',g.tone);card.style.setProperty('--wash',g.wash);const open=document.createElement('button');open.className='card-open';open.type='button';open.setAttribute('aria-label','Map '+m.id+' '+m.title+' を閲覧');open.onclick=()=>openViewer(m.id);const cover=document.createElement('div');cover.className='cover';const t=thumbURL(m.id);if(t){cover.classList.add('hasImage');const im=document.createElement('img');im.src=t;im.alt='';im.loading='lazy';cover.append(im)}else{const c=document.createElement('div');c.className='cover-notes';const num=document.createElement('div');num.className='cover-map';num.textContent='Map '+String(m.id).padStart(2,'0');const kind=document.createElement('div');kind.className='cover-type';kind.textContent=g.label;const symbol=document.createElement('div');symbol.className='cover-symbol';symbol.setAttribute('aria-hidden','true');symbol.textContent=g.symbol;c.append(num,kind);cover.append(c,symbol)}
 const body=document.createElement('div');body.className='card-body';const kicker=document.createElement('div');kicker.className='card-kicker';if(bundled.has(m.id)){kicker.textContent='Map '+m.id+' ・ Web閲覧'}else{kicker.textContent='Map '+m.id+' ・ '+g.label}const title=document.createElement('h3');title.textContent=m.title;body.append(kicker,title);open.append(cover,body);
 const f=document.createElement('button');f.type='button';f.className='fav';f.textContent=favButton(m.id);f.setAttribute('aria-label','Map '+m.id+' お気に入り');f.setAttribute('aria-pressed',favorites.has(m.id));f.onclick=()=>toggleFavorite(m.id);
 const footer=document.createElement('div');footer.className='card-footer';const sz=document.createElement('span');sz.textContent=availableRecord(m.id)?'画像 '+filesize(availableRecord(m.id).bytes):'PDF '+m.mb+' MB';const link=document.createElement('a');link.target='_blank';link.rel='noopener noreferrer';link.href=m.url;link.textContent='原本PDF';footer.append(sz,link);card.append(open,footer,f);return card}
function render(){renderFilters();const filtered=maps.filter(matches);$('grid').className='cards'+(view==='list'?' list':'');$('grid').replaceChildren(...filtered.map(createCard));$('empty').hidden=filtered.length>0;$('resultCount').textContent=filtered.length+' 件';const count=maps.filter(m=>availableRecord(m.id)).length;$('savedCount').textContent=count+' / 24';$('progressFill').style.width=count/24*100+'%';$('sizeLabel').textContent=count===24?'全資料を閲覧できます':'一部の資料は原本PDFをご利用ください';$('gridView').setAttribute('aria-pressed',view==='grid');$('listView').setAttribute('aria-pressed',view==='list')}
function setView(v){view=v;prefWrite('atlas-view',v);render()}
$('search').addEventListener('input',e=>{query=e.target.value;render()});$('gridView').onclick=()=>setView('grid');$('listView').onclick=()=>setView('list');$('resetFilters').onclick=()=>{selected='all';query='';$('search').value='';render()};
function updateViewerFavorite(){$('viewerFav').textContent=favButton(activeId);$('viewerFav').setAttribute('aria-pressed',favorites.has(activeId))}
function syncBody(){document.body.classList.toggle('modal-open',!!document.querySelector('dialog[open]'))}
function closeViewer(){if($('viewer').open)$('viewer').close()}
$('viewer').addEventListener('close',()=>{openToken++;activeId=null;releaseImage();syncBody()});
$('closeViewer').onclick=closeViewer;$('viewerFav').onclick=()=>toggleFavorite(activeId);
function releaseImage(){clearLookup();$('mapImage').removeAttribute('src')}
function openViewer(id){if(!maps.some(m=>m.id===id))return;activeId=id;activePage=0;fit=true;zoom=1;$('fetchNote').textContent='';if(!$('viewer').open)$('viewer').showModal();syncBody();showViewer()}
function showViewer(){
 const m=maps.find(x=>x.id===activeId);if(!m)return;
 const r=availableRecord(m.id),token=++openToken;releaseImage();
 $('viewerNumber').textContent='Map '+m.id+' / '+groups.find(g=>g.id===m.group).label;
 $('viewerTitle').textContent=m.title;$('viewerSource').href=m.url;$('unloadedSource').href=m.url;
 $('viewerMeta').textContent=r?'Web軽量版'+' '+filesize(r.bytes)+' • 原本 '+m.mb+' MB':'原本PDF '+m.mb+' MB';
 $('prevMap').disabled=m.id===1;$('nextMap').disabled=m.id===24;$('zoomTools').hidden=!r;
 $('unloaded').hidden=!!r;$('imageStage').hidden=!r;$('pageControls').hidden=!r||r.pages.length<2;updateViewerFavorite();
 configureLookup(m.id,r);if(!r){$('canvasArea').classList.remove('can-pan');return;}
 activePage=Math.max(0,Math.min(r.pages.length-1,activePage));$('pageCounter').textContent=(activePage+1)+' / '+r.pages.length;
 $('prevPage').disabled=activePage===0;$('nextPage').disabled=activePage===r.pages.length-1;
 const page=r.pages[activePage],im=$('mapImage'); im.alt=m.title+'（'+(activePage+1)+'ページ）';
 im.onload=()=>{if(token===openToken)applyZoom(true)};
 im.onerror=()=>{if(token!==openToken)return;$('imageStage').hidden=true;$('unloaded').hidden=false;$('zoomTools').hidden=true;configureLookup(m.id,null);$('fetchNote').textContent='軽量画像を読み込めませんでした。接続を確認して再度開くか、原本PDFをご利用ください。'};
 im.src=page.url;
}
function fitWidth(){const area=$('canvasArea'),image=$('mapImage');const padding=innerWidth<=760?10:26;return Math.min(image.naturalWidth,Math.max(1,area.clientWidth-padding),Math.max(1,area.clientHeight-padding)*image.naturalWidth/Math.max(1,image.naturalHeight))}
function applyZoom(reset=false){const im=$('mapImage'),area=$('canvasArea');if(!im.naturalWidth)return;const x=(area.scrollLeft+area.clientWidth/2)/Math.max(1,area.scrollWidth),y=(area.scrollTop+area.clientHeight/2)/Math.max(1,area.scrollHeight);const base=fitWidth();im.style.width=Math.max(1,Math.round(base*zoom))+'px';im.style.height='auto';$('zoomValue').textContent=Math.round(base*zoom/im.naturalWidth*100)+'%';$('imageStage').style.width=Math.max(area.clientWidth,base*zoom+(innerWidth<=760?10:26))+'px';$('canvasArea').classList.toggle('can-pan',area.scrollWidth>area.clientWidth||area.scrollHeight>area.clientHeight);if(reset){area.scrollTo(0,0)}else{area.scrollLeft=x*area.scrollWidth-area.clientWidth/2;area.scrollTop=y*area.scrollHeight-area.clientHeight/2}positionLookup()}
function setZoom(v){zoom=Math.max(.6,Math.min(12,v));fit=false;applyZoom()}
$('zoomIn').onclick=()=>setZoom(zoom*1.4);$('zoomOut').onclick=()=>setZoom(zoom/1.4);$('fitZoom').onclick=()=>{zoom=1;fit=true;applyZoom(true)};$('prevMap').onclick=()=>openViewer(activeId-1);$('nextMap').onclick=()=>openViewer(activeId+1);$('prevPage').onclick=()=>{activePage--;zoom=1;fit=true;showViewer()};$('nextPage').onclick=()=>{activePage++;zoom=1;fit=true;showViewer()};window.addEventListener('resize',()=>{if($('viewer').open&&availableRecord(activeId))applyZoom(fit)});
let drag=null;const area=$('canvasArea');area.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button!==0||!availableRecord(activeId)||!area.classList.contains('can-pan'))return;drag={x:e.clientX,y:e.clientY,left:area.scrollLeft,top:area.scrollTop};area.setPointerCapture(e.pointerId);area.classList.add('dragging');e.preventDefault()});area.addEventListener('pointermove',e=>{if(drag){area.scrollLeft=drag.left+drag.x-e.clientX;area.scrollTop=drag.top+drag.y-e.clientY}});for(const event of ['pointerup','pointercancel','lostpointercapture'])area.addEventListener(event,()=>{drag=null;area.classList.remove('dragging')});
area.addEventListener('wheel',e=>{if(e.ctrlKey&&availableRecord(activeId)){e.preventDefault();setZoom(zoom*(e.deltaY<0?1.18:1/1.18))}},{passive:false});
let pinch=null;
const distance=ts=>Math.hypot(ts[0].clientX-ts[1].clientX,ts[0].clientY-ts[1].clientY);
area.addEventListener('touchstart',e=>{if(e.touches.length===2&&availableRecord(activeId)){pinch={distance:distance(e.touches),zoom};e.preventDefault();}},{passive:false});
area.addEventListener('touchmove',e=>{if(pinch&&e.touches.length===2){e.preventDefault();setZoom(pinch.zoom*distance(e.touches)/Math.max(1,pinch.distance));}},{passive:false});
for(const ev of ['touchend','touchcancel'])area.addEventListener(ev,()=>{pinch=null});
$('viewer').addEventListener('keydown' ,e=>{if(e.key==='+'||e.key==='='){e.preventDefault();setZoom(zoom*1.4)}if(e.key==='-'){e.preventDefault();setZoom(zoom/1.4)}});
// Each supported map has a lossless indexed mask aligned to its bundled
// image. The same interaction can be reused for additional map legends.
const lookupMaps=window.AMAMI_ATLAS_LOOKUPS||{};
const maskCache=new Map();
let lookupConfig=null,lookupEnabled=true,lookupPoint=null,lookupGeneration=0;
const lookupPointers=new Set();
let lookupTap=null;
function clearLookup(){
 lookupGeneration++;lookupPoint=null;$('lookupPin').hidden=true;$('lookupPopup').hidden=true;
}
function configureLookup(id,record){
 clearLookup();
 const config=lookupMaps[id];
 lookupConfig=config&&record?.sourceSha256===config.sourceSha256?config:null;
 lookupEnabled=true;
 $('lookupToggle').hidden=!lookupConfig;
 $('lookupToggle').setAttribute('aria-pressed','true');
 $('lookupHint').hidden=!lookupConfig;
 $('canvasArea').classList.toggle('lookup-active',!!lookupConfig);
}
$('lookupToggle').onclick=()=>{
 lookupEnabled=!lookupEnabled;
 $('lookupToggle').setAttribute('aria-pressed',String(lookupEnabled));
 $('lookupHint').hidden=!lookupEnabled;
 area.classList.toggle('lookup-active',lookupEnabled);
 if(!lookupEnabled)clearLookup();
};
$('lookupClose').onclick=clearLookup;
function getMask(conf){
 if(!maskCache.has(conf.mask)){
  const task=new Promise((resolve,reject)=>{
   const im=new Image();im.onload=()=>{
    try{
     if(im.naturalWidth!==conf.width||im.naturalHeight!==conf.height)throw Error('mask size');
     const canvas=document.createElement('canvas');canvas.width=conf.width;canvas.height=conf.height;
     const ctx=canvas.getContext('2d',{willReadFrequently:true});ctx.drawImage(im,0,0);resolve(ctx);
    }catch(err){reject(err)}
   };
   im.onerror=()=>reject(Error('mask unavailable'));im.src=conf.mask;
  }).catch(err=>{maskCache.delete(conf.mask);throw err});
  maskCache.set(conf.mask,task);
 }
 return maskCache.get(conf.mask);
}
function lookupText(title,names,detail){
 $('lookupResultTitle').textContent=title;
 const result=$('lookupResults');result.replaceChildren();
 for(const item of names){
  const row=document.createElement('div');row.className='lookup-result';
  const chip=document.createElement('span');chip.className='lookup-swatch';chip.style.backgroundColor=item.color;
  const text=document.createElement('div'),name=document.createElement('strong'),meta=document.createElement('span');
  name.textContent=item.name;meta.textContent=item.group+' · '+item.period;
  text.append(name,meta);row.append(chip,text);result.append(row);
 }
 if(detail){const note=document.createElement('p');note.textContent=detail;result.append(note)}
 positionLookup();
}
function positionLookup(){
 if(!lookupPoint||$('lookupPin').hidden)return;
 const rect=$('mapImage').getBoundingClientRect(),ar=area.getBoundingClientRect();
 const x=rect.left+rect.width*lookupPoint.x,y=rect.top+rect.height*lookupPoint.y;
 const pop=$('lookupPopup');
 if(x<ar.left||x>ar.right||y<ar.top||y>ar.bottom){pop.hidden=true;return}
 pop.hidden=false;
 const pw=pop.offsetWidth,ph=pop.offsetHeight;
 let left=x+12;if(left+pw>ar.right-8)left=x-pw-12;
 if(left<ar.left+8)left=Math.max(ar.left+8,Math.min(x-pw/2,ar.right-pw-8));
 let top=y-ph-12;if(top<ar.top+5)top=y+14;
 if(top+ph>ar.bottom-5)top=Math.max(ar.top+5,ar.bottom-ph-5);
 pop.style.left=left+'px';pop.style.top=top+'px';
}
area.addEventListener('scroll',positionLookup,{passive:true});
async function inspectLocation(clientX,clientY){
 if(!lookupConfig||!lookupEnabled||activePage!==lookupConfig.page-1||!$('mapImage').naturalWidth)return;
 const rect=$('mapImage').getBoundingClientRect();
 const x=(clientX-rect.left)/rect.width,y=(clientY-rect.top)/rect.height;
 if(x<0||x>=1||y<0||y>=1)return;
 const config=lookupConfig,token=++lookupGeneration;
 lookupPoint={x,y};const pin=$('lookupPin');pin.style.left=(x*100)+'%';pin.style.top=(y*100)+'%';pin.hidden=false;
 lookupText(config.title+'（参考）',[],'判定中…');
 try{
  const ctx=await getMask(config);
  if(token!==lookupGeneration)return;
  const px=Math.min(config.width-1,Math.floor(x*config.width)),py=Math.min(config.height-1,Math.floor(y*config.height));
  const radius=Math.max(2,Math.min(15,Math.round(2.5*config.width/rect.width)));
  const l=Math.max(0,px-radius),t=Math.max(0,py-radius),w=Math.min(config.width,px+radius+1)-l,h=Math.min(config.height,py+radius+1)-t;
  const pixels=ctx.getImageData(l,t,w,h).data;
  const center=pixels[4*((py-t)*w+px-l)];
  if(!config.classes[center]){lookupText('判定対象外',[],'海域・凡例・地質データのない位置です。');return}
  const tally={};let unknown=0,total=0;
  for(let dy=0;dy<h;dy++)for(let dx=0;dx<w;dx++){
   if(Math.hypot(l+dx-px,t+dy-py)>radius)continue;
   total++;const key=pixels[4*(dy*w+dx)];if(config.classes[key])tally[key]=(tally[key]||0)+1;else unknown++;
  }
  const alternatives=Object.entries(tally).filter(([k,n])=>Number(k)!==center&&n>=Math.max(2,total*.08)).sort((a,b)=>b[1]-a[1]);
  const ambiguous=alternatives.length>0||unknown/total>.15;
  const candidates=[config.classes[center],...alternatives.slice(0,2).map(([k])=>config.classes[k])];
  lookupText(ambiguous?'境界付近・候補':config.title+'（参考）',candidates,ambiguous?'位置や境界によって異なります。拡大して再確認してください。':'');
 }catch(e){if(token===lookupGeneration)lookupText('判定できません',[],'参照データを読み込めません。再読み込みしてお試しください。')}
}
area.addEventListener('pointerdown',e=>{
 lookupPointers.add(e.pointerId);
 if(lookupPointers.size>1){lookupTap=null;return}
 if(lookupConfig&&lookupEnabled&&e.button===0&&e.target===$('mapImage')){
  lookupTap={id:e.pointerId,x:e.clientX,y:e.clientY};
 }
},true);
area.addEventListener('pointermove',e=>{
 if(lookupTap?.id===e.pointerId&&Math.hypot(e.clientX-lookupTap.x,e.clientY-lookupTap.y)>7)lookupTap=null;
},true);
area.addEventListener('pointerup',e=>{
 if(lookupTap?.id===e.pointerId&&lookupPointers.size===1&&Math.hypot(e.clientX-lookupTap.x,e.clientY-lookupTap.y)<=7){
  inspectLocation(e.clientX,e.clientY);
 }
 lookupPointers.delete(e.pointerId);lookupTap=null;
},true);
area.addEventListener('pointercancel',e=>{lookupPointers.delete(e.pointerId);lookupTap=null},true);
area.addEventListener('touchstart',e=>{if(e.touches.length>1)lookupTap=null;},{passive:true});
window.addEventListener('pointerup',e=>{lookupPointers.delete(e.pointerId);if(lookupTap?.id===e.pointerId)lookupTap=null});

(async()=>{await loadBundled();render();if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('./sw.js').catch(()=>{})})();
