// Rafik service worker: shows reminders and "Rafik is calling you" pushes, and opens the app when tapped.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
// The app's own files (scripts, pictures) come from this phone's cache at once and are refreshed in the
// background, so opening Rafik doesn't wait for the server to wake up. Pages are asked from the server first
// (up to PAGE_WAIT_MS, then the cached copy): a cached page named the old ?v= scripts, so an update only showed
// on the second opening. API calls and audio always go to the server.
const SHELL = "rafik-shell-v2", PAGE_WAIT_MS = 3000;
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== SHELL).map(k => caches.delete(k))))));
self.addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  if (!(u.pathname.startsWith("/static/") || u.pathname === "/patient" || u.pathname === "/")) return;
  const key = u.pathname.startsWith("/static/") ? e.request : u.pathname;   // a page is kept once, whatever its ?call=
  const fresh = caches.open(SHELL).then(c => fetch(e.request).then(r => { if (r.ok) c.put(key, r.clone()); return r; }));
  e.waitUntil(fresh.catch(() => { }));   // refresh the copy in the background
  if (key !== e.request) {   // a page: the server's copy when it answers in time
    const late = new Promise(ok => setTimeout(ok, PAGE_WAIT_MS)).then(() => caches.match(key));
    e.respondWith(Promise.race([fresh.catch(() => null), late]).then(r => r || caches.match(key)).then(r => r || fresh));
    return;
  }
  e.respondWith(caches.match(key).then(hit => hit || fresh));
});
self.addEventListener("push", e => {
  let d = {}; try { d = e.data.json(); } catch (_) { d = { title: "Rafik", body: e.data ? e.data.text() : "" }; }
  e.waitUntil(self.registration.showNotification(d.title || "Rafik", {
    body: d.body || "", tag: d.tag || "rafik", data: { url: d.url || "/patient" },
    icon: "/static/icons/icon-192.png", badge: "/static/icons/icon-192.png", requireInteraction: true, renotify: true }));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || "/patient";
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(list => {
    // app already open: bring it forward and make it check for the ringing call at once
    for (const c of list) if (new URL(c.url).pathname === "/patient" && "focus" in c) { c.postMessage({ ring: true }); return c.focus(); }
    return self.clients.openWindow(url);
  }));
});
