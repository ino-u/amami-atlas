const CACHE='amami-atlas-shell-v1.21';
const ASSETS=['./','./index.html','./style.css?v=1.21','./app.js?v=1.21','./daily-facts.js?v=1.21','./assets/maps/manifest.json','./assets/maps/manifest.js','./assets/lookups/map04.js?v=1.21','./assets/lookups/map03.js?v=1.21','./assets/lookups/map01.js?v=1.21','./assets/lookups/map18.js?v=1.21','./assets/lookups/map19.js?v=1.21','./assets/lookups/map08.js?v=1.21','./assets/lookups/map05.js?v=1.21','./assets/lookups/map06.js?v=1.21','./assets/lookups/map07.js?v=1.21','./assets/lookups/map09.js?v=1.21','./assets/lookups/map10.js?v=1.21','./assets/lookups/map11.js?v=1.21','./assets/lookups/map12.js?v=1.21','./assets/lookups/map16.js?v=1.21','./assets/lookups/map24.js?v=1.21'];
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(ASSETS)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>key.startsWith('amami-atlas-shell-')&&key!==CACHE).map(key=>caches.delete(key)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
 const url=new URL(event.request.url),scope=new URL(self.registration.scope);
 if(event.request.method!=='GET'||url.origin!==scope.origin)return;
 const mapAsset=(url.pathname.startsWith(scope.pathname+'assets/maps/')&&url.pathname.endsWith('.webp'))||(url.pathname.startsWith(scope.pathname+'assets/lookups/')&&url.pathname.endsWith('.png'));
 const shell=ASSETS.some(a=>new URL(a,scope).pathname===url.pathname);
 if(!mapAsset&&!shell)return;
 const get=()=>fetch(event.request).then(async response=>{if(response.ok){const cache=await caches.open(CACHE);try{await cache.put(event.request,response.clone())}catch{}}return response});
 event.respondWith(mapAsset?caches.open(CACHE).then(cache=>cache.match(event.request)).then(hit=>hit||get()):get().catch(()=>caches.match(event.request).then(response=>response||Response.error())));
});
