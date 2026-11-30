// Service worker for /app only (the page where the Google Play app starts): keeps /app working with no signal, so
// the app still opens the company's own PlantPulse, whose pages are cached there. The rest of the website is not touched.
const CACHE = "plantpulse-app-v1";
const FILES = ["/app", "/app.webmanifest"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin || !url.pathname.startsWith("/app")) return;
  // Network first (new page text arrives at once), the cached copy when offline. The query (?change, ?lang) is kept
  // in the page's own location, so the cached /app serves every variant.
  e.respondWith(fetch(e.request).then((r) => {
    if (r.ok && url.pathname === "/app") {
      const copy = r.clone();
      caches.open(CACHE).then((c) => c.put("/app", copy));
    }
    return r;
  }).catch(() => caches.match(url.pathname === "/app" ? "/app" : e.request)));
});
