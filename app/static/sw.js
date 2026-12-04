// Rafik service worker: shows reminders and "Rafik is calling you" pushes, and opens the app when tapped.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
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
