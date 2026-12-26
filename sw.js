/* Service Worker – Gesundheits-Lexikon
   Kern (Seite, Daten, Soforthilfe): erst Netz, nach 4 s oder offline aus dem Speicher.
   Bilder/Vorschaubilder/Transkripte: aus dem Speicher, sonst Netz (werden beim Ansehen gespeichert). */
// WICHTIG: Cache-Namen NIE ändern – darin liegt die Offline-Version der Nutzer (Bilder, Transkripte).
const CORE = "lex-core-v1", MEDIA = "lex-media-v1", TEXT = "lex-text-v1";
const CORE_FILES = ["./", "data.js?v=202612261915", "hilfe.js?v=202612261915", "manifest.webmanifest", "icons/icon-192.png", "icons/favicon-32.png", "icons/icon.svg"];

self.addEventListener("install", ev => {
  // cache:"reload" – sonst kann der Browser-Zwischenspeicher eine alte Seite liefern
  ev.waitUntil(caches.open(CORE).then(c => c.addAll(CORE_FILES.map(f => new Request(f, {cache:"reload"})))).then(() => self.skipWaiting()));
});
/* Alte Fassungen von data.js/hilfe.js entfernen (nur diese – Bilder und Transkripte bleiben unberührt) */
async function altesWeg(){
  const c = await caches.open(CORE), neu = new Set(CORE_FILES.map(f => new URL(f, self.registration.scope).href));
  for (const r of await c.keys()) if (/\/(data|hilfe)\.js$/.test(new URL(r.url).pathname) && !neu.has(r.url)) await c.delete(r);
}
self.addEventListener("activate", ev => {
  ev.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith("lex-") && ![CORE, MEDIA, TEXT].includes(k)).map(k => caches.delete(k))))
    .then(altesWeg).then(() => self.clients.claim()));
});

const holen = async (c, key) => (await c.match(key)) || c.match(key, {ignoreSearch:true});   // erst genau diese Version, sonst irgendeine

async function netFirst(ev, key, ms){
  const c = await caches.open(CORE);
  const net = fetch(ev.request).then(async r => { if (r && r.ok) await c.put(key, r.clone()).catch(() => {}); return r; });
  ev.waitUntil(net.catch(() => {}));
  try {
    const r = await Promise.race([net, new Promise((_, rej) => setTimeout(() => rej(new Error("langsam")), ms))]);
    if (r && r.ok) return r;
    return (await holen(c, key)) || r;
  } catch (e) {
    return (await holen(c, key)) || net;
  }
}
async function cacheFirst(req, name){
  const c = await caches.open(name);
  const m = await c.match(req, {ignoreSearch:true});
  if (m) return m;
  const r = await fetch(req);
  if (r && r.ok) c.put(req, r.clone()).catch(() => {});
  return r;
}
async function staleWhileRevalidate(req, name){
  const c = await caches.open(name);
  const m = await c.match(req, {ignoreSearch:true});
  const net = fetch(req).then(r => { if (r && r.ok) c.put(req, r.clone()).catch(() => {}); return r; }).catch(() => m || Response.error());
  return m || net;
}

self.addEventListener("fetch", ev => {
  const req = ev.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;
  const p = url.pathname, start = new URL(self.registration.scope).pathname;
  if (req.mode === "navigate") {   // nur die Startseite selbst, nicht z. B. ein direkt geöffnetes Symbol
    if (p === start || p === start + "index.html") ev.respondWith(netFirst(ev, "./", 4000));
    return;
  }
  if (/\/(data|hilfe)\.js$/.test(p) || p.endsWith("manifest.webmanifest")) return ev.respondWith(netFirst(ev, req, 4000));
  if (/\/(bilder|thumbs|icons)\//.test(p)) return ev.respondWith(cacheFirst(req, MEDIA));
  if (/\/transkripte\//.test(p) || p.endsWith("/tsuche.js")) return ev.respondWith(staleWhileRevalidate(req, TEXT));
});
