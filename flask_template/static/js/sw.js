// Service worker: lets DobrichAlert be installed as a phone app.
// Pages always come fresh from the server; when there is no internet the
// last saved copy (or a short "no connection" page) is shown instead.

const CACHE = "dobrichalert-v1";
const OFFLINE = "/offline";
const STATIC = ["/static/css/style.css", "/static/js/main.js", "/static/icons/icon-192.png", OFFLINE];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(STATIC)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key)))),
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET" || new URL(request.url).origin !== self.location.origin) return;

  event.respondWith(
    fetch(request)
      .then((response) => {
        if (response.ok) {
          const copy = response.clone();
          caches.open(CACHE).then((cache) => cache.put(request, copy));
        }
        return response;
      })
      .catch(async () => {
        const saved = await caches.match(request);
        if (saved) return saved;
        if (request.mode === "navigate") return caches.match(OFFLINE);
        return Response.error();
      }),
  );
});
