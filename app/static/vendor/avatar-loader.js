// Loads the 3D Rafik the first time the talk screen opens; on any failure the photo stays.
(() => {
  const stage = document.getElementById("stage"), view = stage && stage.closest(".view");
  if (!view || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const mo = new MutationObserver(async () => {
    if (!view.classList.contains("active")) return;
    mo.disconnect();
    try { await (await import("/static/vendor/avatar.mjs")).mount(stage, view); }
    catch (err) { console.warn("[avatar] keeping the photo:", err); }
  });
  mo.observe(view, { attributes: true, attributeFilter: ["class"] });
})();
