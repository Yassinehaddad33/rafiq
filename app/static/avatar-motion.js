// Rafik's blink and talking mouth on the talk screen, timed like Rayen's 3D avatar:
// a blink every 2.5-5.5 s, and the mouth follows the "speaking" state (not the audio level).
(() => {
  const stage = document.getElementById("stage"), face = stage && stage.querySelector(".face");
  if (!face) return;
  const view = stage.closest(".view"), reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const lid = face.querySelector(".lid"), m1 = face.querySelector(".m1"), m2 = face.querySelector(".m2");
  let nextBlink = 0, blinkUntil = 0, close = 0, shown = "";
  const show = (blink, mouth) => {
    const key = blink + "" + mouth;
    if (key === shown) return;
    shown = key;
    lid.style.opacity = blink ? 1 : 0;
    m1.style.opacity = mouth === 1 ? 1 : 0;
    m2.style.opacity = mouth === 2 ? 1 : 0;
  };
  const frame = ms => {
    requestAnimationFrame(frame);
    if (reduce.matches || document.hidden || !view.classList.contains("active")) { show(0, 0); return; }
    if (!nextBlink) nextBlink = ms + 2000;
    if (ms > nextBlink) { blinkUntil = ms + 130; nextBlink = ms + 2500 + Math.random() * 3000; }
    const s = ms / 1000;
    // the picture already has an open mouth; while talking, the lip rises and falls over it
    const target = stage.classList.contains("speaking") ? 1 - Math.abs(Math.sin(s * 11) * Math.sin(s * 4.3)) : 0;
    close += (target - close) * 0.35;
    show(ms < blinkUntil ? 1 : 0, Math.round(close * 2));
  };
  requestAnimationFrame(frame);
})();
