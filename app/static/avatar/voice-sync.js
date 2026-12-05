// What Rafik's mouth should be doing right now, shared by the 3D companion and the 2D fallback face.
// - level(): loudness of the voice that is playing (0..1), from a copy of the audio stream
//   (captureStream), so the sound itself is never rerouted. Where that's not available (Safari,
//   the browser's own voice) a speech-like rhythm stands in.
// - viseme(level): the mouth shape of the sound being said (M/B/P closed, F/V, A, E/I, O, U,
//   other consonants), timed from ElevenLabs' per-character timings, or estimated for the
//   browser's own voice. Returns null when Rafik is not speaking.
// Reads window.RAFIK_PLAYER (the <audio> element patient.js plays) and window.RAFIK_SPEECH
// (the text and timings of what is being said). Never touches either.
(() => {
  // ---- loudness of the voice that is playing ----
  let ctx = null, analyser = null, srcNode = null, stream = null, buf = null, peak = 0.08;   // keep the stream referenced, or Chrome garbage-collects it and the level goes flat
  const ensureCtx = () => {
    if (ctx) return;
    try { ctx = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { ctx = null; }
  };
  addEventListener("pointerdown", () => { ensureCtx(); ctx && ctx.state !== "running" && ctx.resume().catch(() => { }); }, { capture: true, passive: true });
  const player = () => window.RAFIK_PLAYER;
  const hook = () => {
    const p = player(), cap = p && p.captureStream;   // not Firefox's mozCaptureStream: it mutes the element
    if (!cap) return;
    ensureCtx(); if (!ctx) return;
    ctx.state !== "running" && ctx.resume().catch(() => { });
    try {
      // ONE capture for the player's whole life. Capturing again on every "playing" (each sentence, and again
      // after every buffering hiccup) left one more live audio copy running each time, more work for the
      // audio thread the longer a call went on.
      if (!stream) stream = cap.call(p);
      const track = stream.getAudioTracks().find(t => t.readyState === "live");
      if (!track) return;
      if (srcNode && srcNode._track === track) return;       // same sound as before: nothing to rewire
      if (srcNode) srcNode.disconnect();
      srcNode = ctx.createMediaStreamSource(new MediaStream([track]));   // analysed only, never connected to the speakers
      srcNode._track = track;
      if (!analyser) {
        analyser = Object.assign(ctx.createAnalyser(), { fftSize: 1024, smoothingTimeConstant: 0.2 });
        const mute = ctx.createGain(); mute.gain.value = 0;              // keeps the graph running; adds no sound
        analyser.connect(mute); mute.connect(ctx.destination);
      }
      srcNode.connect(analyser); buf = new Float32Array(analyser.fftSize);
    } catch (e) { analyser = null; }
  };
  let hooked = false;
  const attach = () => {
    if (hooked || !player()) return;
    hooked = true; player().addEventListener("playing", () => setTimeout(hook, 30));
  };
  attach(); addEventListener("DOMContentLoaded", attach);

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
  put("اآأإىة", "a");   // ع ح ه ء are throat consonants, not open vowels
  put("يئ", "e"); put("وؤ", "u"); put("بم", "mbp"); put("ف", "fv"); put("شج", "u");
  const visemeAt = (text, i) => {
    const c = (text[i] || " ").toLowerCase(), n = (text[i + 1] || "").toLowerCase(), p = (text[i - 1] || "").toLowerCase();
    if (/[ً-ْـ]/.test(c)) return i > 0 ? visemeAt(text, i - 1) : "rest";   // Arabic vowel marks, tatweel: keep the letter's shape
    if (/[\s.,;:!?¿¡"'«»()\-–—…،؟؛]/.test(c)) return "rest";
    if (c === "o" && n === "u" || c === "u" && p === "o") return "u";            // ou
    if ((c === "a" || c === "e") && n === "u" || c === "u" && (p === "a" || p === "e")) return "o";   // au, eau
    if (c === "h" && /[cs]/.test(p)) return "u";                                     // ch, sh: rounded lips
    if (c === "p" && n === "h") return "fv";                                         // ph
    return V[c] || (/[\p{L}\p{N}]/u.test(c) ? "cons" : "rest");
  };
  // A consonant takes the lips of the vowel next to it in the same word (coarticulation): the mouth
  // moves about once a syllable instead of on every letter. "cons" = no written vowel near (Arabic
  // script usually leaves short vowels out): viseme() then opens and closes with the voice's loudness.
  const VOWEL = new Set(["a", "e", "o", "u"]);
  const shapeAt = (text, i) => {
    const v = visemeAt(text, i);
    if (v !== "cons") return v;
    for (const k of [i + 1, i + 2, i - 1]) {
      const w = k >= 0 && k < text.length ? visemeAt(text, k) : "rest";
      if (VOWEL.has(w)) return w;
      if (w === "rest" && k > i) break;                                           // end of the word
    }
    return "cons";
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
    if (sp.est && sp.at && sp.bound) {                                              // only voices that report each word                                                          // browser voice: ~13 letters/s from the last word
      const i = sp.from + Math.floor((performance.now() - sp.at) / 1000 * 13);
      const end = sp.text.slice(sp.from).search(/\s|$/) + sp.from;                 // don't run past the current word
      return { text: sp.text, i: Math.min(i, end) };
    }
    return null;
  };

  // speaking, but the recorded voice hasn't started (still being made, or between parts): no fake talking
  const waiting = () => { const sp = window.RAFIK_SPEECH, p = player(); return (!sp || sp.player) && !!p && p.paused; };
  // mouth shape for this frame; `level` is the smoothed loudness the caller keeps
  const viseme = level => {
    if (waiting()) return "rest";
    const at = speechIndex();
    let want;
    if (at && at.i >= 0) want = shapeAt(at.text, at.i);
    else if (at) want = "rest";
    else want = "cons";                                                             // no text known: follow loudness
    if (want === "cons") want = level < 0.12 ? "rest" : level < 0.4 ? "cons" : "a";
    if (want !== "rest" && want !== "mbp" && level < 0.03 && realLevel() !== null) want = "rest";
    return want;
  };

  window.RafikVoiceSync = {
    VISEMES: ["rest", "cons", "e", "a", "o", "u", "fv", "mbp"],
    /** raw loudness this frame (0..1), real when the analyser can hear the voice, else a speech-like rhythm */
    level: seconds => realLevel() ?? (waiting() ? 0 : fakeLevel(seconds)),
    realLevel, viseme, visemeAt,
  };
})();
