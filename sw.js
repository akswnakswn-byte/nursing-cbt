/* 서비스워커 — 네트워크 우선, 실패하면 캐시(오프라인 대비)
   내용을 크게 바꾼 뒤에는 CACHE 이름의 버전(v8)을 올려주세요. */
var CACHE = "nursing-cbt-v8";
var ASSETS = [
  "./",
  "index.html",
  "style.css",
  "app.js",
  "config.js",
  "data.js",
  "manifest.json",
  "about.html",
  "privacy.html",
  "study/index.html",
  "study/kna.html",
  "study/kna-2.html",
  "study/care.html",
  "study/care-2.html",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/apple-touch-icon.png"
];

self.addEventListener("install", function (e) {
  e.waitUntil(
    caches
      .open(CACHE)
      .then(function (c) {
        return c.addAll(ASSETS);
      })
      .then(function () {
        return self.skipWaiting();
      })
      .catch(function () {})
  );
});

self.addEventListener("activate", function (e) {
  e.waitUntil(
    caches
      .keys()
      .then(function (keys) {
        return Promise.all(
          keys.map(function (k) {
            if (k !== CACHE) return caches.delete(k);
          })
        );
      })
      .then(function () {
        return self.clients.claim();
      })
  );
});

self.addEventListener("fetch", function (e) {
  var req = e.request;
  if (req.method !== "GET") return;
  var url;
  try {
    url = new URL(req.url);
  } catch (err) {
    return;
  }
  if (url.origin !== self.location.origin) return;

  e.respondWith(
    fetch(req)
      .then(function (res) {
        if (res && res.ok) {
          var copy = res.clone();
          caches.open(CACHE).then(function (c) {
            c.put(req, copy);
          });
        }
        return res;
      })
      .catch(function () {
        return caches.match(req).then(function (hit) {
          if (hit) return hit;
          if (req.mode === "navigate") return caches.match("./");
          return new Response("", { status: 504 });
        });
      })
  );
});
