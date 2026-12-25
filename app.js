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
let records=new Map(),bundled=new Map(),thumbURLs=new Map(),favorites=new Set(),selected='all',query='',view='grid',activeId=null,activePage=0,zoom=1,fit=true,imageURL=null,importTarget=null,busy=false,dbPromise=null,pdfPromise=null,toastTimer=null,openToken=0;
function prefRead(key,fallback){try{return JSON.parse(localStorage.getItem(key))??fallback}catch{return fallback}}
function prefWrite(key,value){try{localStorage.setItem(key,JSON.stringify(value))}catch{}}
favorites=new Set(prefRead('atlas-favorites',[]));view=prefRead('atlas-view','grid')==='list'?'list':'grid';
function db(){if(!dbPromise)dbPromise=new Promise((resolve,reject)=>{const req=indexedDB.open('amami-atlas-2023',1);req.onupgradeneeded=()=>req.result.createObjectStore('maps',{keyPath:'id'});req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error)});return dbPromise}
async function storeRequest(mode,action){const d=await db();return new Promise((resolve,reject)=>{const tx=d.transaction('maps',mode),req=action(tx.objectStore('maps'));tx.oncomplete=()=>resolve(req.result);tx.onerror=()=>reject(tx.error);tx.onabort=()=>reject(tx.error||new Error('保存処理が中断されました'));})}
async function loadRecords(){try{const items=await storeRequest('readonly',s=>s.getAll());records=new Map(items.map(x=>[x.id,x]));}catch(err){toast('端末保存にアクセスできません。ブラウザ設定を確認してください。')}}
async function loadBundled(){try{let items=window.AMAMI_ATLAS_MANIFEST;if(!items){const res=await fetch('./assets/maps/manifest.json');if(!res.ok)throw new Error('HTTP '+res.status);items=await res.json();}bundled=new Map(items.filter(x=>Number.isInteger(x.id)&&x.pages?.length&&x.thumbnail).map(x=>[x.id,x]));}catch(e){toast('軽量版の一覧を読み込めません。原本PDFは利用できます。')}}
function availableRecord(id){return records.get(id)||bundled.get(id)}
function filesize(bytes){if(bytes<1024*1024)return Math.max(1,Math.round(bytes/1024))+' KB';return (bytes/1024/1024).toFixed(1)+' MB'}
function toast(message){clearTimeout(toastTimer);$('toast').textContent=message;$('toast').classList.add('show');toastTimer=setTimeout(()=>$('toast').classList.remove('show'),3600)}
function favButton(n){return favorites.has(n)?'★':'☆'}
function toggleFavorite(id){if(favorites.has(id))favorites.delete(id);else favorites.add(id);prefWrite('atlas-favorites',[...favorites]);render();if(activeId===id)updateViewerFavorite()}
function norm(s){return String(s).normalize('NFKC').toLowerCase().replace(/\s+/g,' ').trim()}
function matches(m){if(selected==='favorite'&&!favorites.has(m.id))return false;if(selected==='saved'&&!records.has(m.id))return false;if(!['all','favorite','saved'].includes(selected)&&m.group!==selected)return false;const text=norm('map'+m.id+' map '+m.id+' '+m.title+' '+m.keywords+' '+groups.find(g=>g.id===m.group).label);return norm(query).split(' ').every(word=>text.includes(word))}
function renderFilters(){const opts=[{id:'all',label:'すべての資料',count:24},{id:'favorite',label:'お気に入り',count:favorites.size},{id:'saved',label:'取り込み済み',count:records.size},...groups.map(g=>({...g,count:maps.filter(m=>m.group===g.id).length}))];$('filters').replaceChildren(...opts.map(item=>{const b=document.createElement('button');b.type='button';b.className='filter'+(selected===item.id?' active':'');b.setAttribute('aria-pressed',selected===item.id);const mark=document.createElement('span');mark.className='cat-dot';mark.style.setProperty('--swatch',item.tone||'#6c8779');mark.setAttribute('aria-hidden','true');const name=document.createElement('span');name.textContent=item.label;const count=document.createElement('span');count.className='count';count.textContent=item.count;b.append(mark,name,count);b.onclick=()=>{selected=item.id;render()};return b}));$('sectionTitle').textContent=opts.find(x=>x.id===selected)?.label||'すべての資料'}
function thumbURL(id){const r=records.get(id);if(!r?.thumbnail)return bundled.get(id)?.thumbnail||null;if(!thumbURLs.has(id))thumbURLs.set(id,URL.createObjectURL(r.thumbnail));return thumbURLs.get(id)}
function invalidateThumb(id){if(thumbURLs.has(id)){URL.revokeObjectURL(thumbURLs.get(id));thumbURLs.delete(id)}}
function createCard(m){const g=groups.find(x=>x.id===m.group),r=records.get(m.id),card=document.createElement('article');card.className='card';card.style.setProperty('--tone',g.tone);card.style.setProperty('--wash',g.wash);const open=document.createElement('button');open.className='card-open';open.type='button';open.setAttribute('aria-label','Map '+m.id+' '+m.title+' を閲覧');open.onclick=()=>openViewer(m.id);const cover=document.createElement('div');cover.className='cover';const t=thumbURL(m.id);if(t){cover.classList.add('hasImage');const im=document.createElement('img');im.src=t;im.alt='';im.loading='lazy';cover.append(im)}else{const c=document.createElement('div');c.className='cover-notes';const num=document.createElement('div');num.className='cover-map';num.textContent='Map '+String(m.id).padStart(2,'0');const kind=document.createElement('div');kind.className='cover-type';kind.textContent=g.label;const symbol=document.createElement('div');symbol.className='cover-symbol';symbol.setAttribute('aria-hidden','true');symbol.textContent=g.symbol;c.append(num,kind);cover.append(c,symbol)}
 const body=document.createElement('div');body.className='card-body';const kicker=document.createElement('div');kicker.className='card-kicker';if(r){const dot=document.createElement('span');dot.className='saved-dot';kicker.append(dot,document.createTextNode('Map '+m.id+' ・ 端末保存済み'))}else if(bundled.has(m.id)){kicker.textContent='Map '+m.id+' ・ Web閲覧'}else{kicker.textContent='Map '+m.id+' ・ '+g.label}const title=document.createElement('h3');title.textContent=m.title;body.append(kicker,title);open.append(cover,body);
 const f=document.createElement('button');f.type='button';f.className='fav';f.textContent=favButton(m.id);f.setAttribute('aria-label','Map '+m.id+' お気に入り');f.setAttribute('aria-pressed',favorites.has(m.id));f.onclick=()=>toggleFavorite(m.id);
 const footer=document.createElement('div');footer.className='card-footer';const sz=document.createElement('span');sz.textContent=availableRecord(m.id)?'画像 '+filesize(availableRecord(m.id).bytes):'PDF '+m.mb+' MB';const link=document.createElement('a');link.target='_blank';link.rel='noopener noreferrer';link.href=m.url;link.textContent='原本PDF';footer.append(sz,link);card.append(open,footer,f);return card}
function render(){renderFilters();const filtered=maps.filter(matches);$('grid').className='cards'+(view==='list'?' list':'');$('grid').replaceChildren(...filtered.map(createCard));$('empty').hidden=filtered.length>0;$('resultCount').textContent=filtered.length+' 件';const count=maps.filter(m=>availableRecord(m.id)).length;$('savedCount').textContent=count+' / 24';$('progressFill').style.width=count/24*100+'%';const total=[...records.values()].reduce((n,r)=>n+r.bytes,0);$('sizeLabel').textContent=records.size?'端末保存 '+records.size+'件（'+filesize(total)+'）':'端末への取り込み不要';$('gridView').setAttribute('aria-pressed',view==='grid');$('listView').setAttribute('aria-pressed',view==='list')}
function setView(v){view=v;prefWrite('atlas-view',v);render()}
$('search').addEventListener('input',e=>{query=e.target.value;render()});$('gridView').onclick=()=>setView('grid');$('listView').onclick=()=>setView('list');$('resetFilters').onclick=()=>{selected='all';query='';$('search').value='';render()};
function updateViewerFavorite(){$('viewerFav').textContent=favButton(activeId);$('viewerFav').setAttribute('aria-pressed',favorites.has(activeId))}
function syncBody(){document.body.classList.toggle('modal-open',!!document.querySelector('dialog[open]'))}
function closeViewer(){if($('viewer').open)$('viewer').close()}
$('viewer').addEventListener('close',()=>{openToken++;activeId=null;releaseImage();syncBody()});
$('closeViewer').onclick=closeViewer;$('viewerFav').onclick=()=>toggleFavorite(activeId);
function releaseImage(){if(imageURL){URL.revokeObjectURL(imageURL);imageURL=null}$('mapImage').removeAttribute('src')}
function openViewer(id){if(!maps.some(m=>m.id===id))return;activeId=id;activePage=0;fit=true;zoom=1;$('fetchNote').textContent='';if(!$('viewer').open)$('viewer').showModal();syncBody();showViewer()}
function showViewer(){
 const m=maps.find(x=>x.id===activeId);if(!m)return;
 const r=availableRecord(m.id),local=records.has(m.id),token=++openToken;releaseImage();
 $('viewerNumber').textContent='Map '+m.id+' / '+groups.find(g=>g.id===m.group).label;
 $('viewerTitle').textContent=m.title;$('viewerSource').href=m.url;$('unloadedSource').href=m.url;
 $('viewerMeta').textContent=r?(local?'端末保存':'Web軽量版')+' '+filesize(r.bytes)+' • 原本 '+m.mb+' MB':'原本PDF '+m.mb+' MB';
 $('prevMap').disabled=m.id===1;$('nextMap').disabled=m.id===24;$('zoomTools').hidden=!r;$('removeMap').hidden=!local;
 $('unloaded').hidden=!!r;$('imageStage').hidden=!r;$('pageControls').hidden=!r||r.pages.length<2;updateViewerFavorite();
 if(!r){$('canvasArea').classList.remove('can-pan');return;}
 activePage=Math.max(0,Math.min(r.pages.length-1,activePage));$('pageCounter').textContent=(activePage+1)+' / '+r.pages.length;
 $('prevPage').disabled=activePage===0;$('nextPage').disabled=activePage===r.pages.length-1;
 const page=r.pages[activePage],im=$('mapImage'); im.alt=m.title+'（'+(activePage+1)+'ページ）';
 im.onload=()=>{if(token===openToken)applyZoom(true)};
 im.onerror=()=>{if(token!==openToken)return;$('imageStage').hidden=true;$('unloaded').hidden=false;$('zoomTools').hidden=true;$('fetchNote').textContent='軽量画像を読み込めませんでした。接続を確認して再度開くか、原本PDFをご利用ください。'};
 if(local){imageURL=URL.createObjectURL(page.blob);im.src=imageURL;}else{im.src=page.url;}
}
function fitWidth(){const area=$('canvasArea'),image=$('mapImage');const padding=innerWidth<=760?10:26;return Math.min(image.naturalWidth,Math.max(1,area.clientWidth-padding),Math.max(1,area.clientHeight-padding)*image.naturalWidth/Math.max(1,image.naturalHeight))}
function applyZoom(reset=false){const im=$('mapImage'),area=$('canvasArea');if(!im.naturalWidth)return;const x=(area.scrollLeft+area.clientWidth/2)/Math.max(1,area.scrollWidth),y=(area.scrollTop+area.clientHeight/2)/Math.max(1,area.scrollHeight);const base=fitWidth();im.style.width=Math.max(1,Math.round(base*zoom))+'px';im.style.height='auto';$('zoomValue').textContent=Math.round(base*zoom/im.naturalWidth*100)+'%';$('imageStage').style.width=Math.max(area.clientWidth,base*zoom+(innerWidth<=760?10:26))+'px';$('canvasArea').classList.toggle('can-pan',area.scrollWidth>area.clientWidth||area.scrollHeight>area.clientHeight);if(reset){area.scrollTo(0,0)}else{area.scrollLeft=x*area.scrollWidth-area.clientWidth/2;area.scrollTop=y*area.scrollHeight-area.clientHeight/2}}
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
$('removeMap').onclick=async()=>{const id=activeId;if(!id||!confirm('この資料の軽量画像を端末から削除しますか？ 原本PDFには影響しません。'))return;try{await storeRequest('readwrite',s=>s.delete(id));records.delete(id);invalidateThumb(id);render();showViewer();toast('資料を端末から削除しました')}catch(e){toast('削除できませんでした')}};
function openImport(target=null){if(busy)return;importTarget=target;$('fileInput').value='';$('fileInput').multiple=!target;$('importContext').textContent=target?'Map '+target+' ｜ '+maps.find(m=>m.id===target).title:'最大24資料をまとめて取り込めます。';$('importProgress').replaceChildren();if(!$('importDialog').open)$('importDialog').showModal();syncBody()}
function closeImport(){if(!busy)$('importDialog').close()}
$('importAll').onclick=()=>openImport();$('viewerImport').onclick=()=>openImport(activeId);$('viewerLoad').onclick=()=>openImport(activeId);$('closeImport').onclick=closeImport;$('finishImport').onclick=closeImport;$('importDialog').addEventListener('close',syncBody);$('importDialog').addEventListener('cancel',e=>{if(busy)e.preventDefault()});
$('fileInput').addEventListener('change',e=>{const files=[...e.target.files];e.target.value='';processFiles(files)});
for(const ev of ['dragenter','dragover'])$('dropzone').addEventListener(ev,e=>{e.preventDefault();$('dropzone').classList.add('dragover')});for(const ev of ['dragleave','drop'])$('dropzone').addEventListener(ev,e=>{e.preventDefault();$('dropzone').classList.remove('dragover')});$('dropzone').addEventListener('drop',e=>processFiles([...e.dataTransfer.files]));
function info(message,cls=''){const p=document.createElement('div');p.textContent=message;p.className=cls;$('importProgress').append(p);$('importProgress').scrollTop=$('importProgress').scrollHeight}
function detectMap(filename){const name=norm(filename);let match=name.match(/(?:^|[^a-z])atlas[_\s-]*0*(\d{1,2})(?=[^0-9]|$)/);if(match){const id=Number(match[1])-3;if(id>=1&&id<=24)return id}match=name.match(/(?:^|[^a-z])map[_\s-]*0*(\d{1,2})(?=[^0-9]|$)/);if(match){const id=Number(match[1]);if(id>=1&&id<=24)return id}return null}
function assignMap(filename){return new Promise(resolve=>{$('assignName').textContent=filename;$('assignSelect').replaceChildren(...maps.map(m=>{const option=document.createElement('option');option.value=m.id;option.textContent='Map '+m.id+' '+m.title;return option}));const d=$('assignDialog');let answer=null;const cleanup=()=>resolve(answer);d.addEventListener('close',cleanup,{once:true});$('skipAssign').onclick=()=>d.close();$('confirmAssign').onclick=()=>{answer=Number($('assignSelect').value);d.close()};d.showModal()})}
function setBusy(value){busy=value;$('fileInput').disabled=value;$('quality').disabled=value;$('closeImport').disabled=value;$('finishImport').disabled=value;$('tryFetch').disabled=value}
async function processFiles(files){if(!files.length||busy)return;if(importTarget&&files.length>1){info('個別取り込みでは1ファイルを選んでください。','error');return}setBusy(true);try{let successes=0;for(const f of files){let id=importTarget||detectMap(f.name);if(!id)id=await assignMap(f.name);if(!id){info(f.name+'：スキップ');continue}if(records.has(id)&&!confirm('Map '+id+' の保存済み資料を上書きしますか？')){info('Map '+id+'：スキップ');continue}let status;try{status=document.createElement('div');status.textContent='Map '+id+' を変換中…';$('importProgress').append(status);await importFile(f,id,Number($('quality').value));successes++;status.textContent='Map '+id+'：保存完了 ('+filesize(records.get(id).bytes)+')';status.className='success';render()}catch(err){if(status)status.remove();info('Map '+id+'：'+(err.message||'取り込みできませんでした'),'error')}}if(successes)toast(successes+' 件の資料を保存しました')}finally{setBusy(false);if(activeId&&$('viewer').open)showViewer()}}
async function readPDF(){if(!pdfPromise)pdfPromise=import('https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.min.mjs').then(pdf=>{pdf.GlobalWorkerOptions.workerSrc='https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/pdf.worker.min.mjs';return pdf}).catch(()=>{pdfPromise=null;throw new Error('PDF変換ライブラリを読み込めません。ネット接続を確認するか、WebPを取り込んでください。')});return pdfPromise}
function canvasBlob(canvas,type='image/webp',q=.92){return new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(new Error('画像の生成に失敗しました')),type,q))}
async function thumbFromBlob(blob){const bmp=await createImageBitmap(blob);const canvas=document.createElement('canvas'),scale=Math.min(420/bmp.width,250/bmp.height,1);canvas.width=Math.max(1,Math.round(bmp.width*scale));canvas.height=Math.max(1,Math.round(bmp.height*scale));const cx=canvas.getContext('2d');cx.fillStyle='#fff';cx.fillRect(0,0,canvas.width,canvas.height);cx.drawImage(bmp,0,0,canvas.width,canvas.height);bmp.close();const result=await canvasBlob(canvas,'image/webp',.78);canvas.width=canvas.height=1;return result}
async function importFile(file,id,longEdge){const isPDF=file.type==='application/pdf'||/\.pdf$/i.test(file.name);let pages=[];if(isPDF){const lib=await readPDF();const root='https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/';const doc=await lib.getDocument({data:new Uint8Array(await file.arrayBuffer()),cMapUrl:root+'cmaps/',cMapPacked:true,standardFontDataUrl:root+'standard_fonts/',isEvalSupported:false,enableXfa:false}).promise;try{if(doc.numPages>12)throw new Error('最大12ページのPDFに対応しています。資料を分けて取り込んでください。');for(let n=1;n<=doc.numPages;n++){const page=await doc.getPage(n),initial=page.getViewport({scale:1});const scale=Math.min(longEdge/Math.max(initial.width,initial.height),Math.sqrt(16000000/(initial.width*initial.height)));const vp=page.getViewport({scale});const canvas=document.createElement('canvas');canvas.width=Math.ceil(vp.width);canvas.height=Math.ceil(vp.height);const ctx=canvas.getContext('2d',{alpha:false});await page.render({canvasContext:ctx,viewport:vp,background:'#fff'}).promise;const blob=await canvasBlob(canvas);pages.push({blob,width:canvas.width,height:canvas.height});canvas.width=canvas.height=1;page.cleanup()}}finally{await doc.destroy()}}else if(/^image\/(webp|jpeg|png)$/.test(file.type)||/\.(webp|jpe?g|png)$/i.test(file.name)){const bmp=await createImageBitmap(file);const scale=Math.min(longEdge/Math.max(bmp.width,bmp.height),1,Math.sqrt(16000000/(bmp.width*bmp.height)));const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(bmp.width*scale));canvas.height=Math.max(1,Math.round(bmp.height*scale));const cx=canvas.getContext('2d',{alpha:false});cx.fillStyle='#fff';cx.fillRect(0,0,canvas.width,canvas.height);cx.drawImage(bmp,0,0,canvas.width,canvas.height);bmp.close();const preserveWebP=(file.type==='image/webp'||/\.webp$/i.test(file.name))&&scale===1;const blob=preserveWebP?file:await canvasBlob(canvas);pages.push({blob,width:canvas.width,height:canvas.height});canvas.width=canvas.height=1}else throw new Error('PDF・WebP・JPEG・PNGのみ対応');const thumbnail=await thumbFromBlob(pages[0].blob),bytes=pages.reduce((n,p)=>n+p.blob.size,thumbnail.size);const record={id,pages,thumbnail,bytes,sourceName:file.name,created:Date.now()};await storeRequest('readwrite',s=>s.put(record));records.set(id,record);invalidateThumb(id)}
$('tryFetch').onclick=async()=>{if(busy||!activeId)return;const id=activeId,m=maps[id-1];setBusy(true);$('fetchNote').textContent='公式PDFを取得中…';try{const res=await fetch(m.url,{mode:'cors',credentials:'omit',signal:AbortSignal.timeout(45000)});if(!res.ok)throw new Error('HTTP '+res.status);const blob=await res.blob();if(!blob.size)throw new Error('取得できませんでした');$('fetchNote').textContent='PDFを軽量画像に変換中…';const file=new File([blob],m.url.split('/').pop(),{type:'application/pdf'});await importFile(file,id,4200);render();if(activeId===id)showViewer();toast('Map '+id+' を端末に保存しました')}catch(err){if(activeId===id)$('fetchNote').textContent='直接取り込めませんでした。原本PDFを開いて端末に保存し、取り込みボタンから選択してください。'}finally{setBusy(false)}};
$('assignDialog').addEventListener('close',syncBody);
(async()=>{await Promise.all([loadRecords(),loadBundled()]);render();if('serviceWorker'in navigator&&location.protocol==='https:')navigator.serviceWorker.register('./sw.js').catch(()=>{})})();
