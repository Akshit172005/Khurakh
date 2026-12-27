/* Lets Khurakh open without internet. Always tries the network first, so an
   update shows straight away; the saved copy is only for when that fails.
   Searches, questions and everything else sent to the API are never saved. */

const CACHE = "khurakh-v2";
const SHELL = ["/", "/style.css", "/i18n.js", "/script.js", "/mymeds.js", "/manifest.webmanifest", "/icon-192.png", "/icon-512.png", "/icon.svg"];

self.addEventListener("install", (e) => {
    e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL.map((u) => new Request(u, { cache: "reload" })))).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
    e.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((k) => k.startsWith("khurakh-") && k !== CACHE).map((k) => caches.delete(k))))
        .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
    const url = new URL(e.request.url);
    // One saved copy per file, whatever its ?v= number.
    const path = url.pathname === "/index.html" ? "/" : url.pathname;
    if (e.request.method !== "GET" || url.origin !== location.origin || !SHELL.includes(path)) return;
    e.respondWith((async () => {
        const cache = await caches.open(CACHE);
        try {
            const res = await fetch(e.request);
            if (res.ok) e.waitUntil(cache.put(path, res.clone()));
            return res;
        } catch (err) {
            const saved = await cache.match(path);
            if (saved) return saved;
            throw err;
        }
    })());
});
