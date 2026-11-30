// Rafik's face on the talk screen. One loop drives everything so the motions stay in step:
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

  // ---- loudness of the voice that is playing ----
  let ctx = null, analyser = null, srcNode = null, stream = null, buf = null, peak = 0.08;   // keep the stream referenced, or Chrome garbage-collects it and the level goes flat
  const ensureCtx = () => {
    if (ctx) return;
    try { ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { ctx = null; }
  };
  addEventListener("pointerdown", () => { ensureCtx(); ctx && ctx.state !== "running" && ctx.resume().catch(() => { }); }, { capture: true, passive: true });
  const hook = () => {
    const p = window.RAFIK_PLAYER, cap = p && p.captureStream;   // not Firefox's mozCaptureStream: it mutes the element
    if (!cap) return;
    ensureCtx(); if (!ctx) return;
    ctx.state !== "running" && ctx.resume().catch(() => { });
    try {
      stream = cap.call(p);
      if (!stream.getAudioTracks().length) return;
      if (srcNode) srcNode.disconnect();
      srcNode = ctx.createMediaStreamSource(stream);        // analysed only, never connected to the speakers
      if (!analyser) {
        analyser = Object.assign(ctx.createAnalyser(), { fftSize: 1024, smoothingTimeConstant: 0.2 });
        const mute = ctx.createGain(); mute.gain.value = 0;              // keeps the graph running; adds no sound
        analyser.connect(mute); mute.connect(ctx.destination);
      }
      srcNode.connect(analyser); buf = new Float32Array(analyser.fftSize);
    } catch (e) { analyser = null; }
  };
  const player = () => window.RAFIK_PLAYER;
  if (player()) player().addEventListener("playing", () => setTimeout(hook, 30));
  const realLevel = () => {
    const p = player();
    if (!analyser || !ctx || ctx.state !== "running" || !p || p.paused) return null;
    analyser.getFloatTimeDomainData(buf);
    let sum = 0; for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
    const rms = Math.sqrt(sum / buf.length);
    peak = Math.max(rms, peak * 0.995, 0.03);
    return Math.min(1, Math.max(0, (rms - 0.006) / (peak * 0.85)));
  };
  // speech-like stand-in: syllables ~5/s riding on slower phrase swells, with short pauses
  const fakeLevel = s => {
    const syl = Math.max(0, Math.sin(s * 31) * 0.6 + Math.sin(s * 17.3) * 0.4);
    const phrase = 0.55 + 0.45 * Math.sin(s * 1.9) * Math.sin(s * 0.7 + 1);
    return Math.max(0, syl * phrase * 1.15 - (Math.sin(s * 0.9) > 0.93 ? 1 : 0));
  };

  // ---- which mouth shape each letter needs (English, French, Derja in Latin or Arabic script) ----
  const V = {};
  const put = (chars, v) => { for (const c of chars) V[c] = v; };
  put("aàâäáã", "a"); put("eéèêëiîïíyÿ", "e"); put("oôöó", "o"); put("uùûüúw", "u");
  put("mbp", "mbp"); put("fv", "fv");
  put("اآأإىةعحهء", "a"); put("يئ", "e"); put("وؤ", "u"); put("بم", "mbp"); put("ف", "fv"); put("شج", "u");
  const visemeAt = (text, i) => {
    const c = (text[i] || " ").toLowerCase(), n = (text[i + 1] || "").toLowerCase(), p = (text[i - 1] || "").toLowerCase();
    if (/[\u064B-\u0652\u0640]/.test(c)) return i > 0 ? visemeAt(text, i - 1) : "rest";   // Arabic vowel marks, tatweel: keep the letter's shape
    if (/[\s.,;:!?¿¡"'«»()\-–—…،؟؛]/.test(c)) return "rest";
    if (c === "o" && n === "u" || c === "u" && p === "o") return "u";            // ou
    if ((c === "a" || c === "e") && n === "u" || c === "u" && (p === "a" || p === "e")) return "o";   // au, eau
    if (c === "h" && /[cs]/.test(p)) return "u";                                     // ch, sh: rounded lips
    if (c === "p" && n === "h") return "fv";                                         // ph
    return V[c] || (/[\p{L}\p{N}]/u.test(c) ? "cons" : "rest");
  };
  // index of the character being said right now
  let ptr = 0;
  const speechIndex = () => {
    const sp = window.RAFIK_SPEECH, p = player();
    if (!sp) return null;
    if (sp.align && p && !p.paused) {
      const t = p.currentTime * 1000 + 35, a = sp.align;                            // look 35 ms ahead, like real speakers
      if (ptr >= a.start.length || a.start[ptr] > t) ptr = 0;
      while (ptr < a.start.length - 1 && a.end[ptr] <= t) ptr++;
      if (t > a.end[a.end.length - 1] + 80) return { text: a.chars, i: -1 };
      return { text: a.chars, i: ptr };
    }
    if (sp.player && p && !p.paused && p.duration) {                                // audio without timings: spread evenly
      const i = Math.floor(p.currentTime / p.duration * sp.text.length);
      return { text: sp.text, i };
    }
    if (sp.est && sp.at) {                                                          // browser voice: ~13 letters/s from the last word
      const i = sp.from + Math.floor((performance.now() - sp.at) / 1000 * 13);
      const end = sp.text.slice(sp.from).search(/\s|$/) + sp.from;                 // don't run past the current word
      return { text: sp.text, i: Math.min(i, end) };
    }
    return null;
  };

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
    if (reduce.matches || document.hidden || !view.classList.contains("active")) { if (last) { rest(); last = 0; } return; }
    const dt = Math.min(0.05, last ? (ms - last) / 1000 : 0.016); last = ms;
    const s = ms / 1000, talking = stage.classList.contains("speaking");

    // voice level, smoothed: fast attack, slower release, like a jaw
    const raw = talking ? (realLevel() ?? fakeLevel(s)) : 0;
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
    if (talking) {
      const at = speechIndex();
      if (at && at.i >= 0) want = visemeAt(at.text, at.i);
      else if (at) want = "rest";
      else want = level < 0.07 ? "rest" : level < 0.25 ? "cons" : level < 0.55 ? "e" : "a";   // no text known: follow loudness
      if (want !== "rest" && want !== "mbp" && level < 0.03 && realLevel() !== null) want = "rest";
    }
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
