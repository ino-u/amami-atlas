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
 ['奄美群島国立公園','park','公園 保護 区域'],
 ['奄美群島国立公園の立地','park','島 位置 地理'],
 ['地形','land','標高 山地 地形図'],
 ['地質','land','岩石 地質図'],
 ['土壌','land','土 地質'],
 ['暖かさの指数','climate','気温 温度 気候'],
 ['雨量','climate','降水量 気候'],
 ['河川・流域','climate','川 水系 流域 マングローブ'],
 ['植生','vegetation','植物 森林 植生図 照葉樹林'],
 ['地生態学図','vegetation','地形 地質 生態'],
 ['土地利用（2014年）','use','土地 利用 2014 森林 農地'],
 ['土地利用（1976年）','use','土地 利用 1976 森林 農地'],
 ['土地利用の変化　森林、水田・農用地','use','変遷 森林 水田 農地'],
 ['土地利用の変化　埋立地、ダム','use','変遷 埋立 ダム'],
 ['日本の生物多様性ホットスポット　奄美群島','wildlife','動物 植物 固有種 生態系'],
 ['沿岸域（マングローブ・サンゴ礁・藻場）','wildlife','海 マングローブ 珊瑚 サンゴ 藻場'],
 ['特別天然記念物　アマミノクロウサギ','wildlife','黒兎 ウサギ 動物 固有種'],
 ['世界自然遺産「奄美大島、徳之島、沖縄島北部及び西表島」','park','世界遺産 登録 区域'],
 ['様々な保護地域制度','park','自然保護 国有林 国立公園 保護区域'],
 ['生きものから季節を感じる　空','season','鳥 昆虫 四季 渡り'],
 ['生きものから季節を感じる　海','season','海 四季 生物'],
 ['ケンムン','season','妖怪 民俗 伝承'],
 ['集落景観','culture','集落 生活 景観'],
 ['文化財','culture','文化 歴史 指定']
];
const maps=rows.map(([title,group,keywords],i)=>({id:i+1,title,group,keywords,url:officialRoot+'atlas'+String(i+4).padStart(2,'0')+'.pdf'}));
const $=id=>document.getElementById(id);
let bundled=new Map(),selected='all',query='',view='grid',activeId=null,activePage=0,zoom=1,fit=true,toastTimer=null,openToken=0;
function prefRead(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}}
function prefWrite(key,value){try{localStorage.setItem(key,JSON.stringify(value))}catch{}}
view=prefRead('atlas-view','grid')==='list'?'list':'grid';
async function loadBundled(){try{let items=window.AMAMI_ATLAS_MANIFEST;if(!items){const res=await fetch('./assets/maps/manifest.json');if(!res.ok)throw new Error('HTTP '+res.status);items=await res.json();}bundled=new Map(items.filter(x=>Number.isInteger(x.id)&&x.pages?.length&&x.thumbnail).map(x=>[x.id,x]));}catch(e){toast('地図データを読み込めません。原本PDFは利用できます。')}}
function availableRecord(id){return bundled.get(id)}
function toast(message){clearTimeout(toastTimer);$('toast').textContent=message;$('toast').classList.add('show');toastTimer=setTimeout(()=>$('toast').classList.remove('show'),3600)}
function norm(s){return String(s).normalize('NFKC').toLowerCase().replace(/\s+/g,' ').trim()}
function matches(m){if(!['all'].includes(selected)&&m.group!==selected)return false;const text=norm('map'+m.id+' map '+m.id+' '+m.title+' '+m.keywords+' '+groups.find(g=>g.id===m.group).label);return norm(query).split(' ').every(word=>text.includes(word))}
function renderFilters(){const opts=[{id:'all',label:'すべての資料',count:24},...groups.map(g=>({...g,count:maps.filter(m=>m.group===g.id).length}))];$('filters').replaceChildren(...opts.map(item=>{const b=document.createElement('button');b.type='button';b.className='filter'+(selected===item.id?' active':'');b.setAttribute('aria-pressed',selected===item.id);const mark=document.createElement('span');mark.className='cat-dot';mark.style.setProperty('--swatch',item.tone||'#6c8779');mark.setAttribute('aria-hidden','true');const name=document.createElement('span');name.textContent=item.label;const count=document.createElement('span');count.className='count';count.textContent=item.count;b.append(mark,name,count);b.onclick=()=>{selected=item.id;render()};return b}));$('sectionTitle').textContent=opts.find(x=>x.id===selected)?.label||'すべての資料'}
function thumbURL(id){return bundled.get(id)?.thumbnail||null}
function createCard(m){const g=groups.find(x=>x.id===m.group),card=document.createElement('article');card.className='card';card.style.setProperty('--tone',g.tone);card.style.setProperty('--wash',g.wash);const open=document.createElement('button');open.className='card-open';open.type='button';open.setAttribute('aria-label','Map '+m.id+' '+m.title+' を閲覧');open.onclick=()=>openViewer(m.id);const cover=document.createElement('div');cover.className='cover';const t=thumbURL(m.id);if(t){cover.classList.add('hasImage');const im=document.createElement('img');im.src=t;im.alt='';im.loading='lazy';cover.append(im)}else{const c=document.createElement('div');c.className='cover-notes';const num=document.createElement('div');num.className='cover-map';num.textContent='Map '+String(m.id).padStart(2,'0');const kind=document.createElement('div');kind.className='cover-type';kind.textContent=g.label;const symbol=document.createElement('div');symbol.className='cover-symbol';symbol.setAttribute('aria-hidden','true');symbol.textContent=g.symbol;c.append(num,kind);cover.append(c,symbol)}
 const body=document.createElement('div');body.className='card-body';const kicker=document.createElement('div');kicker.className='card-kicker';kicker.textContent='Map '+m.id;const title=document.createElement('h3');title.textContent=m.title;body.append(kicker,title);if(lookupAvailable(m.id,bundled.get(m.id))){const badge=document.createElement('span');badge.className='lookup-badge';badge.textContent='📍 地点参照';body.append(badge)}open.append(cover,body);
 const footer=document.createElement('div');footer.className='card-footer';const link=document.createElement('a');link.target='_blank';link.rel='noopener noreferrer';link.href=m.url;link.textContent='原本PDF';footer.append(link);card.append(open,footer);return card}
function render(){renderFilters();const filtered=maps.filter(matches);$('grid').className='cards'+(view==='list'?' list':'');$('grid').replaceChildren(...filtered.map(createCard));$('empty').hidden=filtered.length>0;$('resultCount').textContent=filtered.length+' 件';$('gridView').setAttribute('aria-pressed',view==='grid');$('listView').setAttribute('aria-pressed',view==='list')}
function setView(v){view=v;prefWrite('atlas-view',v);render()}
$('search').addEventListener('input',e=>{query=e.target.value;render()});$('gridView').onclick=()=>setView('grid');$('listView').onclick=()=>setView('list');$('resetFilters').onclick=()=>{selected='all';query='';$('search').value='';render()};
function syncBody(){document.body.classList.toggle('modal-open',!!document.querySelector('dialog[open]'))}
function closeViewer(){if($('viewer').open)$('viewer').close()}
$('viewer').addEventListener('close',()=>{openToken++;activeId=null;releaseImage();syncBody()});
$('closeViewer').onclick=closeViewer;
function releaseImage(){clearLookup();$('mapImage').removeAttribute('src')}
function openViewer(id){if(!maps.some(m=>m.id===id))return;activeId=id;activePage=0;fit=true;zoom=1;if(!$('viewer').open)$('viewer').showModal();syncBody();showViewer()}
function showViewer(){
 const m=maps.find(x=>x.id===activeId);if(!m)return;
 const r=availableRecord(m.id),token=++openToken;releaseImage();
 $('viewerNumber').textContent='Map '+m.id+' / '+groups.find(g=>g.id===m.group).label;
 $('viewerTitle').textContent=m.title;$('viewerSource').href=m.url;$('unloadedSource').href=m.url;
 $('prevMap').disabled=m.id===1;$('nextMap').disabled=m.id===24;$('zoomTools').hidden=!r;
 $('unloaded').hidden=!!r;$('imageStage').hidden=!r;$('pageControls').hidden=!r||r.pages.length<2;
 configureLookup(m.id,r);if(!r){$('canvasArea').classList.remove('can-pan');return;}
 activePage=Math.max(0,Math.min(r.pages.length-1,activePage));$('pageCounter').textContent=(activePage+1)+' / '+r.pages.length;
 $('prevPage').disabled=activePage===0;$('nextPage').disabled=activePage===r.pages.length-1;
 const page=r.pages[activePage],im=$('mapImage'); im.alt=m.title+'（'+(activePage+1)+'ページ）';
 im.onload=()=>{if(token===openToken)applyZoom(true)};
 im.onerror=()=>{if(token!==openToken)return;$('imageStage').hidden=true;$('unloaded').hidden=false;$('zoomTools').hidden=true;configureLookup(m.id,null)};
 im.src=page.url;
}
function fitWidth(){const area=$('canvasArea'),image=$('mapImage');const padding=innerWidth<=760?10:26;return Math.min(image.naturalWidth,Math.max(1,area.clientWidth-padding),Math.max(1,area.clientHeight-padding)*image.naturalWidth/Math.max(1,image.naturalHeight))}
// Keep the map coordinate under the user's finger/cursor fixed while zooming.
function zoomAnchor(clientX,clientY){
 const im=$('mapImage').getBoundingClientRect(),a=$('canvasArea').getBoundingClientRect();
 const x=clientX??(a.left+a.width/2),y=clientY??(a.top+a.height/2);
 return {x:Math.max(0,Math.min(1,(x-im.left)/Math.max(1,im.width))),y:Math.max(0,Math.min(1,(y-im.top)/Math.max(1,im.height))),clientX:x,clientY:y};
}
const MAX_NATIVE_SCALE=5;
function maxZoom(){const n=$('mapImage').naturalWidth;const base=fitWidth();return n&&base?Math.max(1,MAX_NATIVE_SCALE*n/base):12}
function applyZoom(reset=false,anchor=null){
 const im=$('mapImage'),area=$('canvasArea');if(!im.naturalWidth)return;
 const point=reset?null:(anchor||zoomAnchor());
 const base=fitWidth(),width=Math.max(1,Math.min(im.naturalWidth*MAX_NATIVE_SCALE,Math.round(base*zoom)));
 zoom=width/base;im.style.width=width+'px';im.style.height='auto';
 $('zoomValue').textContent=Math.round(width/im.naturalWidth*100)+'%';
 $('imageStage').style.width=Math.max(area.clientWidth,width+(innerWidth<=760?10:26))+'px';
 area.classList.toggle('can-pan',area.scrollWidth>area.clientWidth||area.scrollHeight>area.clientHeight);
 if(reset)area.scrollTo(0,0);
 else if(point){const r=im.getBoundingClientRect();area.scrollLeft+=r.left+r.width*point.x-point.clientX;area.scrollTop+=r.top+r.height*point.y-point.clientY}
 positionLookup();
 $('zoomIn').disabled=width>=im.naturalWidth*MAX_NATIVE_SCALE;
 $('zoomOut').disabled=width<=Math.max(1,Math.round(base*.6));
}
function setZoom(v,anchor=null){zoom=Math.max(.6,Math.min(maxZoom(),v));fit=false;applyZoom(false,anchor)}
$('zoomIn').onclick=()=>setZoom(zoom*1.4);$('zoomOut').onclick=()=>setZoom(zoom/1.4);$('fitZoom').onclick=()=>{zoom=1;fit=true;applyZoom(true)};$('prevMap').onclick=()=>openViewer(activeId-1);$('nextMap').onclick=()=>openViewer(activeId+1);$('prevPage').onclick=()=>{activePage--;zoom=1;fit=true;showViewer()};$('nextPage').onclick=()=>{activePage++;zoom=1;fit=true;showViewer()};window.addEventListener('resize',()=>{if($('viewer').open&&availableRecord(activeId))applyZoom(fit)});
let drag=null;const area=$('canvasArea');area.addEventListener('pointerdown',e=>{if(e.pointerType!=='mouse'||e.button!==0||!availableRecord(activeId)||!area.classList.contains('can-pan'))return;drag={x:e.clientX,y:e.clientY,left:area.scrollLeft,top:area.scrollTop};area.setPointerCapture(e.pointerId);area.classList.add('dragging');e.preventDefault()});area.addEventListener('pointermove',e=>{if(drag){area.scrollLeft=drag.left+drag.x-e.clientX;area.scrollTop=drag.top+drag.y-e.clientY}});for(const event of ['pointerup','pointercancel','lostpointercapture'])area.addEventListener(event,()=>{drag=null;area.classList.remove('dragging')});
area.addEventListener('wheel',e=>{if(e.ctrlKey&&availableRecord(activeId)){e.preventDefault();setZoom(zoom*(e.deltaY<0?1.18:1/1.18),zoomAnchor(e.clientX,e.clientY))}},{passive:false});
let pinch=null;
const distance=ts=>Math.hypot(ts[0].clientX-ts[1].clientX,ts[0].clientY-ts[1].clientY);
const midpoint=ts=>({clientX:(ts[0].clientX+ts[1].clientX)/2,clientY:(ts[0].clientY+ts[1].clientY)/2});
area.addEventListener('touchstart',e=>{if(e.touches.length===2&&availableRecord(activeId)){const m=midpoint(e.touches);pinch={distance:distance(e.touches),zoom,anchor:zoomAnchor(m.clientX,m.clientY)};e.preventDefault();}},{passive:false});
area.addEventListener('touchmove',e=>{if(pinch&&e.touches.length===2){e.preventDefault();setZoom(pinch.zoom*distance(e.touches)/Math.max(1,pinch.distance),{...pinch.anchor,...midpoint(e.touches)});}},{passive:false});
for(const ev of ['touchend','touchcancel'])area.addEventListener(ev,()=>{pinch=null});
$('viewer').addEventListener('keydown' ,e=>{if(e.key==='+'||e.key==='='){e.preventDefault();setZoom(zoom*1.4)}if(e.key==='-'){e.preventDefault();setZoom(zoom/1.4)}});
// Each supported map has a lossless indexed mask aligned to its bundled
// image. The same interaction can be reused for additional map legends.
const lookupMaps=window.AMAMI_ATLAS_LOOKUPS||{};
function lookupAvailable(id,record){const conf=lookupMaps[id];return conf&&record?.sourceSha256===conf.sourceSha256?conf:null}

const maskCache=new Map();
let lookupConfig=null,lookupEnabled=true,lookupPoint=null,lookupGeneration=0;
const lookupPointers=new Set();
let lookupTap=null;
function clearLookup(){
 lookupGeneration++;lookupPoint=null;$('lookupPin').hidden=true;$('lookupPopup').hidden=true;
}
function configureLookup(id,record){
 clearLookup();
 lookupConfig=lookupAvailable(id,record);
 if(lookupConfig&&activePage!==lookupConfig.page-1)lookupConfig=null;
 lookupEnabled=true;
 $('lookupToggle').hidden=!lookupConfig;
 $('lookupToggle').setAttribute('aria-pressed','true');
 $('lookupHint').hidden=!lookupConfig;
 $('lookupHint').textContent=lookupConfig?.hint||'地図上をタップすると、凡例の地質名・年代を表示します（参考）';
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
 $('lookupPopup').classList.toggle('lookup-composite',!!lookupConfig&&(lookupConfig.title==='地生態学図'||!!lookupConfig.channels||!!lookupConfig.areaBits||!!lookupConfig.hydrology||!!lookupConfig.cultureSymbols));
 const result=$('lookupResults');result.replaceChildren();
 for(const item of names){
  const row=document.createElement('div');row.className='lookup-result';
  const chip=document.createElement('span');chip.className='lookup-swatch';chip.style.backgroundColor=item.color;
  const text=document.createElement('div'),name=document.createElement('strong'),meta=document.createElement('span');
  name.textContent=item.name;meta.textContent=[item.group,item.detail||item.period].filter(Boolean).join(' · ');
  text.append(name,meta);
  if(item.fields){const fields=document.createElement('dl');fields.className='lookup-fields';for(const [label,value] of item.fields){const dt=document.createElement('dt'),dd=document.createElement('dd');dt.textContent=label;dd.textContent=value;fields.append(dt,dd)}text.append(fields)}
  row.append(chip,text);result.append(row);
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
 let top=y-ph-36;if(top<ar.top+5)top=y+14;
 if(top+ph>ar.bottom-5)top=Math.max(ar.top+5,ar.bottom-ph-5);
 pop.style.left=left+'px';pop.style.top=top+'px';
}
area.addEventListener('scroll',positionLookup,{passive:true});
// Multi-survey maps store independent legend codes in separate RGB channels.
// Only a class at the chosen point can be asserted; close boundaries are
// candidates, and overlaps show each survey rather than hiding one.
function inspectSurveyLayers(config,pixels,px,py,l,t,w,h,radius){
 const centerIndex=4*((py-t)*w+px-l);
 const centers=[],alternatives=[],notes=[];
 let ambiguous=false,unlisted=false;
 for(const ch of config.channels){
  const center=pixels[centerIndex+ch];
  if(center===config.unlistedCode)unlisted=true;
  if(!config.classes[center])continue;
  centers.push(center);
  const tally={};let unknown=0,total=0;
  for(let dy=0;dy<h;dy++)for(let dx=0;dx<w;dx++){
   if(Math.hypot(l+dx-px,t+dy-py)>radius)continue;
   total++;const code=pixels[4*(dy*w+dx)+ch];
   if(config.classes[code])tally[code]=(tally[code]||0)+1;else unknown++;
  }
  const near=Object.entries(tally).filter(([k,n])=>Number(k)!==center&&n>=Math.max(2,total*.08));
  if(near.length||unknown/total>.15)ambiguous=true;
  for(const [k,n] of near)alternatives.push([Number(k),n/total]);
 }
 if(!centers.length){
  lookupText('判定対象外',[],unlisted?'原図の凡例で特定できない色のため、分類しません。':config.noDataMessage);
  return;
 }
 alternatives.sort((a,b)=>b[1]-a[1]);
 const codes=[...new Set([...centers,...alternatives.slice(0,2).map(a=>a[0])])];
 if(centers.length>1)notes.push('異なる調査の図示範囲が重なっています。調査年ごとに参照してください。');
 if(ambiguous)notes.push('境界付近です。拡大して位置を再確認してください。');
 if(unlisted)notes.push('凡例で特定できない色も含まれています。');
 lookupText(ambiguous?'境界付近・候補':centers.length>1?'沿岸域（複数調査・参考）':config.title+'（参考）',
   codes.map(k=>config.classes[k]),notes.join(' '));
}
// Independent membership bits preserve all overlapping protection areas.
// Point symbols are tested only at the exact tapped pixel, never inferred
// from nearby labels or the extent of a monument's legal designation.
function inspectAreaBits(config,pixels,px,py,l,t,w,h,radius){
 const idx=4*((py-t)*w+px-l),center=pixels[idx],symbol=pixels[idx+1];
 const tally=new Map(config.areaBits.map(a=>[a.bit,0]));
 let total=0;
 for(let dy=0;dy<h;dy++)for(let dx=0;dx<w;dx++){
  if(Math.hypot(l+dx-px,t+dy-py)>radius)continue;
  total++;const v=pixels[4*(dy*w+dx)];
  for(const a of config.areaBits)if(v&a.bit)tally.set(a.bit,tally.get(a.bit)+1);
 }
 const names=[];let ambiguous=false,inside=0;
 for(const a of config.areaBits){
  const inArea=!!(center&a.bit),fraction=tally.get(a.bit)/total;
  if(inArea){inside++;if(fraction<.85){ambiguous=true;names.push({...a,name:'境界候補：'+a.name})}else names.push(a)}
  else if(fraction>=.15){ambiguous=true;names.push({...a,name:'境界候補：'+a.name})}
 }
 const marker=config.pointSymbols[symbol];
 if(marker)names.push(marker);
 if(!names.length){lookupText('判定対象外',[],config.noDataMessage);return}
 const notes=[];
 if(inside>1)notes.push('複数の保護制度が重なっています。');
 if(ambiguous)notes.push('境界付近です。拡大して位置を再確認してください。');
 notes.push('2023年版の参考情報です。最新の指定・規制は公式資料で確認してください。');
 lookupText(ambiguous?'境界付近・候補':config.title+'（参考）',names,notes.join(' '));
}
// Map8: an exact mapped river stroke does not establish basin membership,
// and a coloured DEM catchment does not establish the name of its outlet.
function inspectHydrology(config,pixels,px,py,l,t,w,h,radius){
 const idx=4*((py-t)*w+px-l),basin=pixels[idx],river=pixels[idx+1],lake=pixels[idx+2];
 const names=[],notes=[];
 if(config.rivers[river])names.push(config.rivers[river]);
 if(lake===1)names.push(config.lake);
 let total=0,same=0,mapped=0;
 for(let dy=0;dy<h;dy++)for(let dx=0;dx<w;dx++){
  if(Math.hypot(l+dx-px,t+dy-py)>radius)continue;
  total++;const b=pixels[4*(dy*w+dx)];if(b===basin)same++;if(b)mapped++;
 }
 let border=false;
 if(basin&&config.basins[basin]){
  border=same/total<.85;
  names.push({name:border?'境界付近：標高から算出した流域':'標高から算出した流域',color:config.basins[basin],group:'DEMによる流域',detail:'原図の流域区分。河川名・流域名は推定しません。'});
 }else if(mapped/total>=.15){border=true;notes.push('原図の流域算出範囲の境界付近です。')}
 if(!basin)notes.push('この位置は原図に流域の算出結果がありません。河川がないという意味ではありません。');
 if(border)notes.push('拡大して位置を再確認してください。');
 if(names.length||border)notes.push('刊行時点の参考情報で、洪水・浸水リスクを示す地図ではありません。');
 lookupText(names.length||border?(border?'流域境界付近（参考）':config.title+'（参考）'):'判定対象外',names,notes.join(' '));
}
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
  if(config.cultureSymbols){
   const idx=4*((py-t)*w+px-l);
   const names=[...new Set([pixels[idx],pixels[idx+1],pixels[idx+2]])].map(k=>config.cultureSymbols[k]).filter(Boolean);
   if(!names.length){lookupText('判定対象外',[],config.noDataMessage);return}
   lookupText(names.length>1?'記号の重なり（候補）':'文化財（参考）',names,
    (names.length>1?'複数の記号が重なる位置です。拡大して確認してください。 ':'')+'2023年版の記号位置です。指定範囲・最新の指定状況は公式資料で確認してください。');
   return;
  }
  if(config.hydrology){inspectHydrology(config,pixels,px,py,l,t,w,h,radius);return}
  if(config.areaBits){inspectAreaBits(config,pixels,px,py,l,t,w,h,radius);return}
  if(config.channels){inspectSurveyLayers(config,pixels,px,py,l,t,w,h,radius);return}
  const center=pixels[4*((py-t)*w+px-l)];
  if(!config.classes[center]){lookupText('判定対象外',[],center===config.unlistedCode?'原図の凡例で特定できない色のため、分類しません。':(config.noDataMessage||'海域・凡例・参照データのない位置です。'));return}
  const tally={};let unknown=0,total=0;
  for(let dy=0;dy<h;dy++)for(let dx=0;dx<w;dx++){
   if(Math.hypot(l+dx-px,t+dy-py)>radius)continue;
   total++;const key=pixels[4*(dy*w+dx)];if(config.classes[key])tally[key]=(tally[key]||0)+1;else unknown++;
  }
  const alternatives=Object.entries(tally).filter(([k,n])=>Number(k)!==center&&n>=Math.max(2,total*.08)).sort((a,b)=>b[1]-a[1]);
  const ambiguous=alternatives.length>0||unknown/total>.15;
  const codes=[center,...alternatives.slice(0,2).map(([k])=>Number(k))];
  const uncertain=codes.some(k=>config.classes[k].candidates);
  const ids=[...new Set(codes.flatMap(k=>config.classes[k].candidates||[k]))];
  const candidates=ids.map(k=>config.classes[k]).filter(Boolean);
  const detail=[ambiguous?'位置や境界によって異なります。拡大して再確認してください。':'',uncertain?'同じ色や模様の凡例を区別できないため、候補を表示しています。':''].filter(Boolean).join(' ');
  lookupText(ambiguous?'境界付近・候補':uncertain?'判定候補（参考）':config.title+'（参考）',candidates,detail);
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

// Rotate a curated, source-linked fact once per Japanese calendar day.
// A seeded shuffle means every device sees the same choice for that day;
// the full set is used before any item repeats, without a server or timer job.
const dailyFacts=(window.AMAMI_DAILY_FACTS||[]).filter(f=>Number.isInteger(f.map)&&maps.some(m=>m.id===f.map)&&f.title&&f.text);
const DAY_MS=86400000,JST_OFFSET=9*60*60*1000;
function jstDay(ms=Date.now()){return Math.floor((ms+JST_OFFSET)/DAY_MS)}
function shuffleFacts(cycle){
 const order=dailyFacts.map((_,i)=>i);
 let seed=(Math.imul(cycle,0x9e3779b1)^0x85ebca6b)>>>0;
 const random=()=>{seed=(seed+0x6D2B79F5)>>>0;let t=seed;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);return ((t^(t>>>14))>>>0)/4294967296};
 for(let i=order.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[order[i],order[j]]=[order[j],order[i]]}
 // Keep the two dates already announced for the initial release when expanding to 100.
 if(cycle===0&&order.length===100){for(const [i,fact] of [[0,8],[1,9]]){const j=order.indexOf(fact);[order[i],order[j]]=[order[j],order[i]]}}
 return order;
}
function dailyFactForDay(day){
 const n=dailyFacts.length;if(!n)return null;
 const slot=day-Math.floor(Date.UTC(2026,11,25)/DAY_MS);
 const cycle=Math.floor(slot/n),index=((slot%n)+n)%n;
 const order=shuffleFacts(cycle);
 // The previous cycle's last element never changes when its first two are swapped.
 if(n>2&&order[0]===shuffleFacts(cycle-1)[n-1])[order[0],order[1]]=[order[1],order[0]];
 return dailyFacts[order[index]];
}
let dailyTimer=null,dailyShownDay=null;
function refreshDailyFact(){
 if(!dailyFacts.length)return;
 const now=Date.now(),day=jstDay(now),fact=dailyFactForDay(day);
 if(day!==dailyShownDay&&fact){
  const map=maps.find(m=>m.id===fact.map);
  $('dailyTitle').textContent=fact.title;$('dailyText').textContent=fact.text;
  $('dailyDate').textContent=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',month:'long',day:'numeric'}).format(now);
  $('dailyDate').dateTime=new Date(day*DAY_MS).toISOString().slice(0,10);
  $('dailySource').textContent='出典：Map '+map.id+' '+map.title;
  $('dailyMap').setAttribute('aria-label','出典のMap '+map.id+' '+map.title+' を閲覧');
  $('dailyMap').onclick=()=>openViewer(map.id);
  $('dailyFact').hidden=false;dailyShownDay=day;
 }
 clearTimeout(dailyTimer);
 dailyTimer=setTimeout(refreshDailyFact,Math.max(500,(day+1)*DAY_MS-JST_OFFSET-now+100));
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refreshDailyFact()});
(async()=>{await loadBundled();render();refreshDailyFact();if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('./sw.js').catch(()=>{})})();
