// Rafik's 2D photo face on the talk screen: the FALLBACK used only when the 3D companion
// (avatar/*.js) can't run (no WebGL). While the 3D companion is shown, #stage has the class
// "is-3d" and this loop rests. One loop drives everything so the motions stay in step:
// - head pose: slow idle sway/float (as in Rayen's 3D avatar), nods and tilts that follow his voice,
//   with the room behind moving less than he does (depth);
// - mouth: the shape of the sound being said (M/B/P closed, F/V, A, E/I, O, U, other consonants), timed
//   from ElevenLabs' per-character timings, or estimated for the browser's own voice;
// - eyes: a blink every 2.5-5.5 s, short glances, eyebrows lifting on stressed words.
// Loudness comes from a copy of the audio stream (captureStream), so the sound itself is never rerouted.
// Where that's not available (Safari, the browser's own voice), a speech-like rhythm stands in.
(() => {
  const stage = document.getElementById("stage"), face = stage && stage.querySelector(".face");
  if (!face) return;
  const view = stage.closest(".view"), room = stage.querySelector(".room");
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  const q = s => face.querySelector(s);
  const lid = q(".lid"), brows = q(".brows");
  const MOUTH = {}; face.querySelectorAll(".mouth").forEach(m => { MOUTH[m.className.match(/v-(\w+)/)[1]] = m; });
  const looks = { left: q(".look-left"), right: q(".look-right"), up: q(".look-up") };

  // loudness and mouth shapes come from avatar/voice-sync.js, shared with the 3D companion
  const VS = window.RafikVoiceSync;
  if (!VS) return;

  // ---- state ----
  let level = 0, prevLevel = 0, nod = 0, nodV = 0, tilt = 0, tiltTarget = 0;
  let nextBlink = 0, blinkUntil = 0, nextGlance = 0, glanceUntil = 0, glance = null;
  let browUntil = 0, lastBrow = 0, shown = {}, shape = null, shapeSince = 0;
  const set = (el, on) => { if (el && shown[el.className] !== on) { shown[el.className] = on; el.style.opacity = on ? 1 : 0; } };
  const rest = () => {
    face.style.transform = room.style.transform = "";
    set(lid, 0); set(brows, 0); Object.values(MOUTH).forEach(m => set(m, 0)); Object.values(looks).forEach(l => set(l, 0));
  };

  let last = 0;
  const frame = ms => {
    requestAnimationFrame(frame);
    if (reduce.matches || document.hidden || !view.classList.contains("active") || stage.classList.contains("is-3d")) { if (last) { rest(); last = 0; } return; }
    const dt = Math.min(0.05, last ? (ms - last) / 1000 : 0.016); last = ms;
    const s = ms / 1000, talking = stage.classList.contains("speaking");

    // voice level, smoothed: fast attack, slower release, like a jaw
    const raw = talking ? VS.level(s) : 0;
    level += (raw - level) * (raw > level ? 0.6 : 0.16);
    stage.dataset.level = level.toFixed(2);

    // stressed syllable: a quick rise in loudness -> small nod, sometimes the eyebrows
    const rise = level - prevLevel; prevLevel = level;
    if (talking && rise > 0.18) {
      nodV += 0.9 + rise * 2;
      if (s - lastBrow > 2.2 && Math.random() < 0.35) { browUntil = s + 0.35 + Math.random() * 0.3; lastBrow = s; }
      if (Math.random() < 0.15) tiltTarget = (Math.random() - 0.5) * 3.2;
    }
    // nod spring
    nodV += (-nod * 60 - nodV * 9) * dt; nod += nodV * dt;
    if (!talking && Math.random() < dt * 0.2) tiltTarget = (Math.random() - 0.5) * 2.4;   // listening: an occasional curious tilt
    tilt += (tiltTarget - tilt) * dt * 1.5;

    // head pose: idle sway + float + breathing (Rayen's 0.04 rad sway ~ 2.3 deg), plus speech motion
    const yaw = 2.3 * Math.sin(s * 0.5) + 0.8 * Math.sin(s * 1.3 + 2) + (talking ? level * 1.2 * Math.sin(s * 2.1) : 0);
    const pitch = 0.9 * Math.sin(s * 0.37 + 1) + nod * 2.2 + (talking ? level * 0.8 : 0);
    const roll = 0.6 * Math.sin(s * 0.29) + tilt;
    const ty = -4 * Math.sin(s * 0.9) - nod * 2 - (talking ? level * 2 : 0);
    const tx = 3 * Math.sin(s * 0.5);
    face.style.transform = `perspective(1100px) translate(${tx.toFixed(2)}px, ${ty.toFixed(2)}px) rotateY(${yaw.toFixed(2)}deg) rotateX(${(-pitch).toFixed(2)}deg) rotateZ(${roll.toFixed(2)}deg)`;
    room.style.transform = `scale(1.06) translate(${(-tx * 0.35 - yaw * 0.9).toFixed(2)}px, ${(-ty * 0.25).toFixed(2)}px)`;

    // mouth: the shape of the sound being said; the still picture's smile when he isn't talking
    let want = null;
    if (talking) want = VS.viseme(level);
    // hold each shape at least 55 ms so fast letters don't flicker (closed lips always show: they matter most)
    if (want !== shape && (s - shapeSince > 0.055 || want === "mbp" || want === null)) { shape = want; shapeSince = s; }
    for (const k in MOUTH) set(MOUTH[k], k === shape);

    // eyes
    if (!nextBlink) nextBlink = s + 1.5;
    if (s > nextBlink) { blinkUntil = s + 0.13; nextBlink = s + 2.5 + Math.random() * 3 + (Math.random() < 0.15 ? -2 : 0); }
    if (!nextGlance) nextGlance = s + 3;
    if (s > nextGlance) {
      const r = Math.random();
      glance = r < 0.4 ? "left" : r < 0.8 ? "right" : "up";
      glanceUntil = s + (talking ? 0.5 : 0.8) + Math.random() * 0.9;
      nextGlance = s + (talking ? 4 : 3) + Math.random() * 4;
      if (Math.random() < 0.5) blinkUntil = Math.max(blinkUntil, s + 0.11);        // people often blink as their eyes move
    }
    const looking = s < glanceUntil ? glance : null;
    Object.entries(looks).forEach(([k, el]) => set(el, k === looking));
    set(brows, s < browUntil);
    set(lid, s < blinkUntil);
  };
  requestAnimationFrame(frame);
})();
