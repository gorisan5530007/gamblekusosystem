/* AI単勝の専用アプリの通知の受け口(2026-12-30)。デスクの sw.js とは別(範囲は /tan/ だけ)。ページの中身は保存しない */
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(self.clients.claim()));
self.addEventListener("push", e => {
  let d = {}; try { d = e.data ? e.data.json() : {}; } catch (err) {}
  e.waitUntil(self.registration.showNotification(d.title || "AI単勝", { body: d.body || "", tag: d.tag || undefined, icon: "icon-192.png", badge: "icon-192.png" }).then(() => self.clients.matchAll({ type: "window" })).then(cs => cs.forEach(c => c.postMessage({ type: "new" }))));
});
self.addEventListener("notificationclick", e => {
  e.notification.close();
  e.waitUntil(self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(cs => { for (const c of cs) if (c.url.startsWith(self.registration.scope) && "focus" in c) { c.postMessage({ type: "new" }); return c.focus(); } return self.clients.openWindow(new URL("index.html", self.registration.scope).href); }));
});
