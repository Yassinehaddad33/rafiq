// Rafiq, the 2.5D companion: rendered character layers (avatar/art/) stacked in the page and brought
// to life with motion. A head layer (expression) sits on a body layer (outfit or gesture pose); every
// head comes from aligned frames, so blinking and talking only swap the head, and every outfit shows
// the same face. Colours are re-tinted on a canvas with the masks made by scripts/build_avatar25d.py.
//
// Public API used by patient.js and studio.js:  window.RafikAvatar
//   setUser(id)                 remember the look per signed-in person (this device only)
//   show(view)                  "home" | "talk" | "avatar" | anything else (hides the rig)
//   setState(s)                 "idle" | "listening" | "thinking" | "speaking"
//   play(gesture)               see catalog.js GESTURES; returns seconds (0 if not played)
//   setMood(m)                  "warm" | "concern" (safety messages: concerned face, no playful gestures)
//   showExpression(id, secs)    show one expression for a while (the expressions screen)
//   persona()                   "male" | "female", so the voice matches the character
//   prefs / look / character    saved choices; the editor works on a draft:
//   beginEdit() draft setDraft(patch) setDraftCharacter(id) applyDraft() resetDraft() cancelEdit() dirty
//   portrait                    data: URL of the face, for chat bubbles (event "rafik-avatar" type "portrait")
//   layers(look, char)          {body, head} image URLs for picture cards
import { ART, ART_VERSION, CHARACTERS, OUTFITS, EXPRESSIONS, OUTFIT_COLORS, HIJAB_COLORS, SKIN_TONES, outfitOf, find } from "./catalog.js?v=17";
import * as Prefs from "./prefs.js?v=17";

const reduceMQ = matchMedia("(prefers-reduced-motion: reduce)");
const HOSTS = { home: "avHomeHost", talk: "avTalkHost", avatar: "avStudioHost" };
const emit = (type, detail = {}) => dispatchEvent(new CustomEvent("rafik-avatar", { detail: Object.assign({ type }, detail) }));
const T = s => (typeof window.tr === "function" ? window.tr(s) : s);
const wait = ms => new Promise(r => setTimeout(r, ms));
const url = (ch, file) => `${ART}/${ch}/${file}.webp?v=${ART_VERSION}`;

// ---------------------------------------------------------------- images and recolouring
const images = new Map();
// replace a canvas's picture in one step (sized to the art on first use)
// (from: the previous picture, kept fully drawn underneath while the new one fades in to `alpha`)
function paint(cv, img, from = null, alpha = 1) {
  const w = img.naturalWidth || img.width, h = img.naturalHeight || img.height;
  if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
  const g = cv.getContext("2d");
  g.clearRect(0, 0, w, h);
  if (from && alpha < 1) { g.drawImage(from, 0, 0); g.globalAlpha = alpha; }
  g.drawImage(img, 0, 0); g.globalAlpha = 1;
}
// A talking head: the base face with only an oval around the mouth taken from a mouth-shape head.
// The drawn mouth-shape heads also widen the eyes, lift the brows and reshape the beard; showing them
// whole made the entire face jump on every syllable. Cached per pair of pictures (they are per look).
const MOUTH_HEADS = new Set(["ah", "ee", "oh", "m-mbp", "m-a", "m-o", "m-u", "m-e", "m-cons", "m-fv"]), mouthCache = new Map();
function mouthOn(base, shape, [x, y, rx, ry]) {
  const key = base.src + "|" + shape.src;
  if (mouthCache.has(key)) return mouthCache.get(key);
  const c = document.createElement("canvas"); c.width = base.naturalWidth; c.height = base.naturalHeight;
  const g = c.getContext("2d");
  g.drawImage(shape, 0, 0);
  g.globalCompositeOperation = "destination-in";   // keep the mouth oval, its edge feathered
  g.setTransform(rx, 0, 0, ry, x, y);
  const r = g.createRadialGradient(0, 0, 0, 0, 0, 1.2); r.addColorStop(0.75, "#000"); r.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = r; g.fillRect(-20, -20, 40, 40);
  g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "destination-over"; g.drawImage(base, 0, 0);
  if (mouthCache.size > 24) mouthCache.clear();
  mouthCache.set(key, c);
  return c;
}
const FADE_MS = 60;   // mouth shapes blend into each other instead of cutting
function loadImg(src) {
  if (!images.has(src)) images.set(src, new Promise((ok, no) => { const i = new Image(); i.decoding = "async"; i.onload = () => ok(i); i.onerror = () => { images.delete(src); no(new Error("missing " + src)); }; i.src = src; }));
  return images.get(src);
}
// an image fully decoded (ready to paint in the same frame it is shown)
const decodedSet = new Map();
function decoded(src) {
  if (!decodedSet.has(src)) decodedSet.set(src, loadImg(src).then(i => (i.decode ? i.decode().catch(() => { }) : null)).then(() => src, e => { decodedSet.delete(src); throw e; }));
  return decodedSet.get(src);
}
const hex = h => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const isSkin = (r, g, b) => {                       // warm skin tones (same rule as the build script)
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b), v = mx / 255, s = mx ? (mx - mn) / mx : 0;
  if (v < 0.3 || s < 0.36 || s > 0.8 || mx !== r) return 0;
  const hue = 60 * ((g - b) / (mx - mn || 1));        // degrees, red = 0
  return hue >= 4 && hue <= 44 ? 1 : 0;
};
// Re-tint a layer. Each job: { mask: Uint8Array|fn, color: [r,g,b] } keeps the shading (luminance).
function tint(data, w, h, jobs, tone, skinAt) {
  const d = data.data;
  for (const job of jobs) {
    // reference brightness of the area, so light and dark garments both take the new colour well
    let sum = [], n = 0;
    for (let p = 0, i = 0; p < w * h; p += 8, i += 32) { const m = job.at(p, d[i], d[i + 1], d[i + 2], (p / w) | 0); if (m > 0.5) { sum.push(0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]); n++; } }
    sum.sort((a, b) => a - b);
    const ref = Math.max(30, n ? sum[Math.floor(n * 0.85)] : 200);
    const [tr, tg, tb] = job.color;
    for (let p = 0, i = 0; p < w * h; p++, i += 4) {
      const m = job.at(p, d[i], d[i + 1], d[i + 2], (p / w) | 0);
      if (m <= 0) continue;
      const L = (0.3 * d[i] + 0.59 * d[i + 1] + 0.11 * d[i + 2]) / ref, k = Math.min(1.18, 0.12 + 0.88 * L);
      d[i] += (Math.min(255, tr * k) - d[i]) * m; d[i + 1] += (Math.min(255, tg * k) - d[i + 1]) * m; d[i + 2] += (Math.min(255, tb * k) - d[i + 2]) * m;
    }
  }
  // skin: the drawn skin mask when the art has one (shine and shadows included), else the colour rule
  if (tone) for (let p = 0, i = 0; p < w * h; p++, i += 4) {
    const m = d[i + 3] < 8 ? 0 : skinAt ? skinAt(p) : isSkin(d[i], d[i + 1], d[i + 2]);
    if (m <= 0) continue;
    for (let c = 0; c < 3; c++) d[i + c] += (Math.min(255, d[i + c] * tone[c]) - d[i + c]) * m;
  }
}
const layerCache = new Map();
// Recoloured layers, newest last. Capped so trying many colours in the editor can't fill the phone's memory:
// the oldest blob URL is revoked and its decoded picture released (a later request simply recolours again).
const LAYER_CAP = 48;
function remember(key, job) {
  layerCache.set(key, job);
  job.catch(() => layerCache.delete(key));
  while (layerCache.size > LAYER_CAP) {
    const [k, old] = layerCache.entries().next().value; layerCache.delete(k);
    old.then(u => { URL.revokeObjectURL(u); images.delete(u); decodedSet.delete(u); }, () => { });
  }
}
// one recolour per task (a few tens of ms each on a slow phone), so a burst of them never freezes the page
let tintChain = Promise.resolve();
function queued(fn) { const run = tintChain.then(() => new Promise(r => setTimeout(r))).then(fn); tintChain = run.catch(() => { }); return run; }
/** URL of a layer with this look's colours ("head" or "body" or "gesture"), recoloured on a canvas when needed */
async function layer(ch, kind, name, look) {
  const outfitHex = kind !== "head" && (find(OUTFIT_COLORS, look.outfitColor) || {}).color;
  const hair = ch === "female" && look.headwear !== "hijab";   // no hijab: the hair layers (face-only heads, bodies with hair)
  const hijabHex = ch === "female" && !hair && (find(HIJAB_COLORS, look.hijab) || {}).color;
  const tone = (find(SKIN_TONES, look.skin) || {}).id !== "original" ? find(SKIN_TONES, look.skin).tone : null;
  const file = (kind === "head" ? `head_${name}` : kind === "body" ? `body_${name}` : `gesture_${name}`) + (hair && kind !== "gesture" ? "_hair" : "");
  const src = url(ch, file);
  if (!outfitHex && !hijabHex && !tone) return src;
  const key = [ch, file, outfitHex, hijabHex, look.skin].join("|");
  if (layerCache.has(key)) { const hit = layerCache.get(key); layerCache.delete(key); layerCache.set(key, hit); return hit; }   // most recently used last
  const job = (async () => {
    const img = await loadImg(src), w = img.naturalWidth, h = img.naturalHeight;
    const c = document.createElement("canvas"); c.width = w; c.height = h;
    const g = c.getContext("2d", { willReadFrequently: true }); g.drawImage(img, 0, 0);
    const data = g.getImageData(0, 0, w, h);
    const masks = async file => { const m = await loadImg(url(ch, file)); const mc = document.createElement("canvas"); mc.width = w; mc.height = h; const mg = mc.getContext("2d", { willReadFrequently: true }); mg.drawImage(m, 0, 0, w, h); return mg.getImageData(0, 0, w, h).data; };
    const jobs = [];
    if (outfitHex) { const m = await masks(kind === "body" ? `mask_${name}${hair ? "_hair" : ""}` : `gmask_${name}`); jobs.push({ color: hex(outfitHex), at: p => m[p * 4] / 255 }); }
    if (hijabHex) {
      const m = await masks(kind === "head" ? `headmask_${name}` : kind === "body" ? `mask_${name}` : `gmask_${name}`);
      const chan = kind === "head" ? 0 : 1;
      jobs.push({ color: hex(hijabHex), at: p => m[p * 4 + chan] / 255 });
    }
    let skinAt = null;   // skin masks (B channel, from colour maps): the face is tinted whole, shine included
    const skinFile = !tone || kind === "gesture" ? null : hair ? (kind === "head" ? `headmask_${name}_hair` : `mask_${name}_hair`) : kind === "head" ? `headskin_${name}` : ch === "male" ? `mask_${name}` : null;
    if (skinFile) { const m = await masks(skinFile); skinAt = p => m[p * 4 + 2] / 255; }
    await queued(() => { tint(data, w, h, jobs, tone, skinAt); g.putImageData(data, 0, 0); });
    const blob = await new Promise(ok => c.toBlob(ok, "image/webp", 0.92));
    if (!blob) throw new Error("could not recolour " + file);   // canvas too large / out of memory
    return URL.createObjectURL(blob);
  })();
  remember(key, job);
  return job;
}

// ---------------------------------------------------------------- the rig (DOM)
// one drawn mouth per sound group, all on the smile face (scripts/gen_mouths.py)
const HEADS_BY_VISEME = { rest: "smile", mbp: "m-mbp", a: "m-a", o: "m-o", u: "m-u", e: "m-e", cons: "m-cons", fv: "m-fv" };
const STATE_HEAD = { idle: "smile", listening: "listening", thinking: "thinking", speaking: "smile" };
// gestures: which drawn pose shows it (when the outfit has one), the face, and how the body moves
const GESTURE = {
  wave: { pose: "wave", head: "happy", secs: 2.6, motion: "rock", badge: "👋" },
  goodbye: { pose: "wave", head: "happy", secs: 2.8, motion: "rock", badge: "🙋" },
  thumbsUp: { pose: "thumbs", head: "happy", secs: 2.2, motion: "pop", badge: "👍" },
  celebrate: { pose: "celebrate", head: "laughing", secs: 2.8, motion: "jump", fx: "confetti", badge: "🎉" },
  heart: { pose: "heart", head: "encouraging", secs: 2.6, motion: "bow", fx: "hearts", badge: "❤️" },
  laugh: { head: "laughing", secs: 2.4, motion: "shake" },
  nod: { head: "smile", secs: 1.6, motion: "nod" },
  clap: { head: "happy", secs: 2.4, motion: "bounce", badge: "👏", pulse: true },
  dance: { head: "happy", secs: 5.2, motion: "dance", fx: "notes" },
  think: { head: "thinking", secs: 3, motion: "tilt", bubble: "💡" },
  surprise: { head: "surprised", secs: 2, motion: "startle" },
  encourage: { head: "encouraging", secs: 2.4, motion: "pop", badge: "💪" },
};

class Rafiq25D {
  constructor() {
    this.user = null; this.prefs = Prefs.load(null); this.draft = null;
    this.view = null; this.host = null; this.state = "idle"; this.mood = "warm"; this.gesture = null; this.override = null;
    this.headName = null; this.bodyKey = null; this.portrait = null; this.ok = true;
    this.level = 0; this.shape = "rest"; this.shapeSince = 0; this.nextBlink = 2; this.blinkUntil = 0; this.t0 = performance.now();
    this._build();
  }
  _build() {
    const r = this.rig = document.createElement("div");
    r.className = "r25"; r.setAttribute("role", "img"); r.setAttribute("aria-label", T("Rafik, your companion"));
    // The pictures are drawn into two canvases (body or gesture pose, and head) instead of swapping <img> sources.
    // A canvas is its own GPU texture, replaced whole in one step: on Android a src swap re-rasterised the whole
    // avatar layer tile by tile (lip-sync, ~13 times a second), so frames showed nothing or only some tiles.
    // A canvas also keeps its picture when the rig moves to another screen, so nothing is re-drawn there.
    r.innerHTML = `<div class="r25-move"><canvas class="r25-body"></canvas>
      <div class="r25-head"><canvas class="r25-h"></canvas><svg class="r25-glasses" aria-hidden="true"></svg></div>
      </div><div class="r25-fx" aria-hidden="true"></div>`;
    this.move = r.querySelector(".r25-move"); this.body = r.querySelector(".r25-body"); this.bodyImg = null;
    this.head = r.querySelector(".r25-head"); this.headCv = r.querySelector(".r25-h");
    this.glasses = r.querySelector(".r25-glasses"); this.fx = r.querySelector(".r25-fx"); this._props = {};
    r.addEventListener("contextmenu", e => e.preventDefault());   // the avatar canvases are UI, not pictures to save
    r.addEventListener("click", () => { if (!this.gesture && this.state !== "speaking") { this.play(["wave", "laugh", "thumbsUp", "nod"][Math.floor(Math.random() * 4)]); emit("tap"); } });
    requestAnimationFrame(t => this._frame(t));
    addEventListener("online", () => { if (!this.ok) this._refresh(true); });
  }

  // ---------------------------------------------------------------- looks
  get character() { return (this.draft || this.prefs).character; }
  get look() { return this.prefs.looks[this.prefs.character]; }
  get shown() { const p = this.draft || this.prefs; return { ch: p.character, look: p.looks[p.character] }; }
  get dirty() { return !!this.draft && JSON.stringify(this.draft) !== JSON.stringify(this.prefs); }
  persona() { return this.prefs.character; }

  setUser(id) {
    if (id === this.user) return;
    this.user = id; this.prefs = Prefs.load(id); this.draft = null;
    this._refresh(true);
  }
  beginEdit() { this.draft = structuredClone(this.prefs); this._refresh(); emit("draft"); }
  setDraft(patch) {
    if (!this.draft) this.beginEdit();
    const ch = this.draft.character;
    this.draft.looks[ch] = Prefs.sanitizeLook(ch, Object.assign({}, this.draft.looks[ch], patch));
    this._refresh(); emit("draft");
  }
  setDraftCharacter(id) {
    if (!CHARACTERS[id]) return;
    if (!this.draft) this.beginEdit();
    if (this.draft.character === id) return;
    this.draft.character = id;
    this._refresh(false, true); emit("draft");
  }
  applyDraft() {
    if (!this.draft) return;
    this.prefs = Prefs.sanitize(this.draft); this.draft = structuredClone(this.prefs);
    Prefs.save(this.user, this.prefs);
    this._refresh(true); emit("change", { prefs: this.prefs }); emit("draft");
    if (!reduceMQ.matches) this.play("thumbsUp");
  }
  resetDraft() { this.draft = structuredClone(this.prefs); this._refresh(); emit("draft"); }
  cancelEdit() { this.draft = null; this._refresh(); emit("draft"); }
  /** body and head URLs for a look, for picture cards (default colours shown as chosen) */
  async layers(look, ch = this.character, head = "smile") {
    return { body: await layer(ch, "body", look.outfit, look), head: await layer(ch, "head", head, look) };
  }
  // legacy API kept for older callers
  setCharacter(id) { this.setDraftCharacter(id); this.applyDraft(); }
  updateLook(patch) { this.setDraft(patch); this.applyDraft(); }

  // A new look: the new body and the head it needs are fully decoded first, then both are shown in the
  // same frame (never a new body under an old head, never a half-loaded picture).
  async _refresh(portrait = false, swap = false) {
    const { ch, look } = this.shown, token = (this._tok = (this._tok || 0) + 1);
    try {
      const headName = this._wantedHead();
      const [bodySrc, headSrc] = await Promise.all([layer(ch, "body", look.outfit, look), layer(ch, "head", headName, look)]);
      await Promise.all([decoded(bodySrc), decoded(headSrc)]);
      if (token !== this._tok) return;
      if (swap && !reduceMQ.matches) await this._swapOut();
      if (token !== this._tok) return;
      this.rig.dataset.char = ch;
      this.rig.setAttribute("aria-label", T(ch === "female" ? "Rafika, your companion" : "Rafik, your companion"));
      this._glasses(ch, look.glasses);
      const [bodyImg, headImg] = await Promise.all([loadImg(bodySrc), loadImg(headSrc)]);   // already loaded: same frame
      if (token !== this._tok) return;
      this.posed = false; this.bodyImg = bodyImg; paint(this.body, bodyImg);
      this._showHeadNow(headImg, headName);
      this.bodyKey = look.outfit;
      this.lookKey = token;
      if (swap && !reduceMQ.matches) { this._swapIn(); this.play("wave"); }
      this.rig.classList.add("ready");
      this._recovered();
      this._preload(ch, look);
      if (portrait) this._makePortrait();
    } catch (e) { console.warn("[rafik] avatar art could not load:", e && e.message); this._fail(); }
  }
  _preload(ch, look) {   // every head of this look, decoded ahead, so lip-sync and expressions never wait
    for (const n of ["blink", ...Object.values(HEADS_BY_VISEME), "listening", "thinking", "happy", "laughing", "concerned", "surprised", "encouraging"]) layer(ch, "head", n, look).then(decoded).catch(() => { });
  }
  // the next head replaces the current one in a single step, once decoded (two faces never show at once)
  _showHeadNow(img, name, fade = false) {
    this._fade = fade && this.headPic && !reduceMQ.matches ? { from: this.headPic, t0: performance.now() } : null;
    this.headPic = img; this.headName = name;
    if (!this._fade) paint(this.headCv, img);   // else the loop fades it in
  }
  // called every frame with the head the state wants; one change at a time, the latest wish wins
  async _setHead(name) {
    this.wantHead = name;
    if (this._headBusy || name === this.headName || performance.now() < (this._headRetryAt || 0)) return;
    this._headBusy = true;
    try {
      while (this.wantHead !== this.headName) {
        const n = this.wantHead, token = this.lookKey, { ch, look } = this.shown;
        const src = await layer(ch, "head", n, look);
        await decoded(src); let img = await loadImg(src);
        const mouth = MOUTH_HEADS.has(n) && CHARACTERS[ch].mouth;
        if (mouth) {   // only the mouth changes: on the concerned face during safety messages, else the smile
          const bsrc = await layer(ch, "head", this.mood === "concern" ? "concerned" : "smile", look);
          await decoded(bsrc); img = mouthOn(await loadImg(bsrc), img, mouth);
        }
        if (token !== this.lookKey) break;            // the look changed meanwhile: _refresh shows the right head
        if (n !== this.wantHead) continue;            // took too long (cold cache): that syllable is gone, go to the current one
        this._showHeadNow(img, n, this.state === "speaking" || this.override === "__speak");
      }
    } catch (e) { this._headRetryAt = performance.now() + 3000; }   // keep the current head; don't re-request a missing one every frame
    this._headBusy = false;
  }
  _glasses(ch, kind) {
    const C = CHARACTERS[ch], [[lx, ly], [rx, ry]] = C.eyes, s = this.glasses;
    s.setAttribute("viewBox", `0 0 ${C.size[0]} ${C.size[1]}`);
    if (!kind || kind === "none") { s.innerHTML = ""; return; }
    const r = Math.abs(rx - lx) * 0.36, frame = kind === "sun" ? "#1f1a18" : kind === "round" ? "#6b4a35" : "#2b2a33";
    const lens = kind === "sun" ? `fill="url(#sunLens)"` : `fill="rgba(255,255,255,.10)"`;
    const shape = (x, y) => kind === "square"
      ? `<rect x="${x - r * 1.12}" y="${y - r * 0.82}" width="${r * 2.24}" height="${r * 1.64}" rx="${r * 0.42}" ${lens} stroke="${frame}" stroke-width="${r * 0.13}"/>`
      : `<ellipse cx="${x}" cy="${y}" rx="${r * (kind === "sun" ? 1.12 : 1.02)}" ry="${r * (kind === "sun" ? 0.92 : 1.0)}" ${lens} stroke="${frame}" stroke-width="${r * 0.12}"/>`;
    const mx = (lx + rx) / 2, my = (ly + ry) / 2 - r * 0.15, gap = Math.abs(rx - lx) / 2 - r * 1.05, arm = ch === "female" ? 1.24 : 1.55;
    s.innerHTML = `<defs><linearGradient id="sunLens" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3542" stop-opacity=".92"/><stop offset="1" stop-color="#15131a" stop-opacity=".9"/></linearGradient></defs>
      ${shape(lx, ly)}${shape(rx, ry)}
      <path d="M ${mx - gap} ${my} Q ${mx} ${my - r * 0.35} ${mx + gap} ${my}" fill="none" stroke="${frame}" stroke-width="${r * 0.11}" stroke-linecap="round"/>
      <path d="M ${lx - r * 1.08} ${ly - r * 0.2} L ${lx - r * arm} ${ly - r * 0.28}" stroke="${frame}" stroke-width="${r * 0.11}" stroke-linecap="round"/>
      <path d="M ${rx + r * 1.08} ${ry - r * 0.2} L ${rx + r * arm} ${ry - r * 0.28}" stroke="${frame}" stroke-width="${r * 0.11}" stroke-linecap="round"/>
      ${kind === "sun" ? `<path d="M ${lx - r * 0.5} ${ly - r * 0.45} q ${r * 0.3} ${-r * 0.2} ${r * 0.6} 0" stroke="rgba(255,255,255,.35)" stroke-width="${r * 0.09}" fill="none"/><path d="M ${rx - r * 0.5} ${ry - r * 0.45} q ${r * 0.3} ${-r * 0.2} ${r * 0.6} 0" stroke="rgba(255,255,255,.35)" stroke-width="${r * 0.09}" fill="none"/>` : ""}`;
  }
  _swapOut() { return this.move.animate([{ transform: "scale(1)", opacity: 1 }, { transform: "scale(.82) translateY(6%)", opacity: 0 }], { duration: 260, easing: "ease-in", fill: "forwards" }).finished.catch(() => { }); }
  _swapIn() {
    const a = this.move.animate([{ transform: "scale(.82) translateY(6%)", opacity: 0 }, { transform: "scale(1.04)", opacity: 1, offset: 0.7 }, { transform: "scale(1)", opacity: 1 }], { duration: 420, easing: "ease-out", fill: "forwards" });
    // it ends at rest: drop every held swap animation (overlapping swaps leave several) so the breathing shows again
    a.finished.then(() => { for (const x of this.move.getAnimations()) if (x.playState === "finished" && x.effect?.getTiming().fill === "forwards") x.cancel(); }, () => { });
  }
  _fail() {
    const was = this.ok;
    this.ok = false; window.RafikAvatar = null; for (const h of Object.values(HOSTS)) document.getElementById(h)?.closest(".av-scope")?.classList.remove("is-3d");
    if (was) emit("unavailable");
    // the photo face stands in meanwhile; try again by itself (back off up to a minute, sooner when the network returns)
    clearTimeout(this._retryT);
    this._retryMs = Math.min(60000, (this._retryMs || 2500) * 2);
    this._retryT = setTimeout(() => this._refresh(true), this._retryMs);
  }
  _recovered() {
    if (this.ok) return;
    this.ok = true; this._retryMs = 0; clearTimeout(this._retryT);
    window.RafikAvatar = this;
    emit("restored");   // patient.js shows the companion again on the current screen
  }

  // ---------------------------------------------------------------- behaviour
  setState(s) { if (["idle", "listening", "thinking", "speaking"].includes(s)) { this.state = s; this._bubble(s === "thinking" ? "💭" : null); } }
  setMood(m) { this.mood = m === "concern" ? "concern" : "warm"; }
  showExpression(id, secs = 3) {
    const e = find(EXPRESSIONS, id); if (!e) return;
    clearTimeout(this._exprT); this.override = e.id === "speaking" ? "__speak" : e.head;
    this._exprT = setTimeout(() => { this.override = null; }, secs * 1000);
  }
  _wantedHead() {
    if (this.override === "__speak") return HEADS_BY_VISEME[["a", "e", "o", "rest"][Math.floor(performance.now() / 160) % 4]];
    if (this.override) return this.override;
    if (this.mood === "concern") return this.state === "speaking" && MOUTH_HEADS.has(HEADS_BY_VISEME[this.shape]) ? HEADS_BY_VISEME[this.shape] : "concerned";
    if (this.gesture) return this.gesture.head;
    if (this.state === "speaking") return HEADS_BY_VISEME[this.shape] || "smile";
    const h = STATE_HEAD[this.state] || "smile";
    return h === "smile" && performance.now() < this.blinkUntil ? "blink" : h;
  }

  /** play an action; returns its length in seconds (0 when not played) */
  play(name, { force = false } = {}) {
    const g = GESTURE[name === "greet" ? "wave" : name];
    if (!g) return 0;
    if (this.mood === "concern" && !force && !["nod", "heart"].includes(name)) return 0;
    const { ch, look } = this.shown, out = outfitOf(ch, look.outfit);
    const pose = g.pose && out && out.gestures && out.gestures.includes(g.pose) ? g.pose : null;
    const token = (this._g = (this._g || 0) + 1);
    this.gesture = { name, head: g.head, until: performance.now() + g.secs * 1000 };
    this._unpose();
    if (pose) layer(ch, "gesture", `${look.outfit}_${pose}`, look).then(src => decoded(src).then(() => loadImg(src))).then(img => { if (this._g === token && this.gesture) { this.posed = true; paint(this.body, img); } }).catch(() => { });
    // during a drawn pose the head stays exactly where the pose has it (it moves only with the body)
    this.rig.classList.toggle("posed", !!pose);
    if (!reduceMQ.matches) this._motion(g.motion, g.secs, !!pose);
    if (g.badge && !pose) this._badge(g.badge, g.secs, g.pulse);
    if (g.fx === "confetti") this._confetti(); if (g.fx === "hearts") this._floaters("❤️", 6); if (g.fx === "notes") this._floaters("🎵", 10, g.secs);
    if (g.bubble) this._bubble(g.bubble, g.secs);
    setTimeout(() => { if (this._g === token) { this.gesture = null; this._unpose(); this.rig.classList.remove("posed"); if (g.bubble) this._bubble(this.state === "thinking" ? "💭" : null); } }, g.secs * 1000);
    return g.secs;
  }
  get busy() { return !!this.gesture; }
  _unpose() { if (this.posed) { this.posed = false; if (this.bodyImg) paint(this.body, this.bodyImg); } }

  _motion(kind, secs, posed = false) {
    const ms = secs * 1000, m = this.move, h = this.head;
    const still = posed || this.shown.ch === "female";
    const anim = (el, frames, opts) => (still && el === h) ? null : el.animate(frames, Object.assign({ duration: ms, easing: "ease-in-out", composite: "add" }, opts));
    switch (kind) {
      case "rock": anim(m, [{ transform: "rotate(0)" }, { transform: "rotate(1.6deg)" }, { transform: "rotate(-1.2deg)" }, { transform: "rotate(1.2deg)" }, { transform: "rotate(0)" }]); break;
      case "pop": anim(m, [{ transform: "scale(1)" }, { transform: "scale(1.035) translateY(-1%)", offset: 0.25 }, { transform: "scale(1)" }]); break;
      case "jump": anim(m, [{ transform: "translateY(0)" }, { transform: "translateY(-5%)", offset: 0.2 }, { transform: "translateY(0)", offset: 0.4 }, { transform: "translateY(-4%)", offset: 0.6 }, { transform: "translateY(0)", offset: 0.8 }, { transform: "translateY(0)" }]); break;
      case "bow": anim(m, [{ transform: "rotate(0)" }, { transform: "translateY(1.5%) rotate(0)", offset: 0.4 }, { transform: "rotate(0)" }]); anim(h, [{ transform: "rotate(0)" }, { transform: "rotate(-3deg) translateY(1%)", offset: 0.45 }, { transform: "rotate(0)" }]); break;
      case "shake": anim(m, Array.from({ length: 13 }, (_, i) => ({ transform: `translateY(${i % 2 ? -0.7 : 0.3}%) rotate(${i % 2 ? 0.6 : -0.6}deg)` }))); break;
      case "nod": anim(h, [{ transform: "translateY(0) rotate(0)" }, { transform: "translateY(2.2%)" }, { transform: "translateY(0)" }, { transform: "translateY(2.2%)" }, { transform: "translateY(0)" }]); break;
      case "bounce": anim(m, Array.from({ length: 9 }, (_, i) => ({ transform: `translateY(${i % 2 ? -1.2 : 0}%)` }))); break;
      case "dance": anim(m, Array.from({ length: 17 }, (_, i) => ({ transform: `translate(${[0, 2, 0, -2][i % 4]}%, ${i % 2 ? -1.6 : 0}%) rotate(${[0, 3, 0, -3][i % 4]}deg)` }))); anim(h, Array.from({ length: 17 }, (_, i) => ({ transform: `rotate(${[0, -3, 0, 3][i % 4]}deg)` }))); break;
      case "tilt": anim(h, [{ transform: "rotate(0)" }, { transform: "rotate(4deg)", offset: 0.3 }, { transform: "rotate(4deg)", offset: 0.75 }, { transform: "rotate(0)" }]); break;
      case "startle": anim(m, [{ transform: "translateY(0) scale(1)" }, { transform: "translateY(-2.5%) scale(1.03)", offset: 0.15 }, { transform: "translateY(0) scale(1)" }]); break;
    }
  }
  _badge(emoji, secs, pulse) {
    const b = document.createElement("div"); b.className = "r25-badge" + (pulse ? " pulse" : ""); b.textContent = emoji;
    this.fx.append(b);
    b.animate([{ transform: "scale(0) rotate(-20deg)", opacity: 0 }, { transform: "scale(1.15) rotate(8deg)", opacity: 1, offset: 0.15 }, { transform: "scale(1) rotate(-6deg)", offset: 0.35 }, { transform: "scale(1) rotate(6deg)", offset: 0.6 }, { transform: "scale(1) rotate(0)", opacity: 1, offset: 0.85 }, { transform: "scale(.6)", opacity: 0 }], { duration: secs * 1000, easing: "ease-out" }).finished.then(() => b.remove(), () => b.remove());
  }
  _bubble(emoji, secs) {
    this.fx.querySelector(".r25-bubble")?.remove();
    if (!emoji) return;
    const b = document.createElement("div"); b.className = "r25-bubble"; b.innerHTML = `<span>${emoji}</span>`;
    this.fx.append(b);
    if (secs) setTimeout(() => b.remove(), secs * 1000);
  }
  _floaters(emoji, n, secs = 2.6) {
    for (let i = 0; i < n; i++) {
      const f = document.createElement("div"); f.className = "r25-float"; f.textContent = emoji;
      f.style.left = (14 + Math.random() * 72) + "%"; this.fx.append(f);
      f.animate([{ transform: "translateY(0) scale(.6)", opacity: 0 }, { opacity: 1, offset: 0.2 }, { transform: `translateY(-${120 + Math.random() * 120}%) translateX(${(Math.random() - 0.5) * 60}%) scale(1)`, opacity: 0 }],
        { duration: 1600 + Math.random() * 900, delay: i * (secs * 1000 / n) * 0.8, easing: "ease-out", fill: "backwards" }).finished.then(() => f.remove(), () => f.remove());
    }
  }
  _confetti() {
    const colors = ["#e8b04b", "#7fae84", "#d9796e", "#8db6dc", "#c79ad6"];
    for (let i = 0; i < 36; i++) {
      const c = document.createElement("i"); c.className = "r25-confetti"; c.style.background = colors[i % colors.length];
      c.style.left = (5 + Math.random() * 90) + "%"; this.fx.append(c);
      c.animate([{ transform: `translateY(-10%) rotate(0)`, opacity: 1 }, { transform: `translateY(${380 + Math.random() * 200}%) rotate(${360 + Math.random() * 360}deg)`, opacity: 0 }],
        { duration: 1700 + Math.random() * 900, delay: Math.random() * 300, easing: "cubic-bezier(.2,.6,.4,1)" }).finished.then(() => c.remove(), () => c.remove());
    }
  }

  // ---------------------------------------------------------------- screens
  show(view) {
    this.view = view;
    const id = HOSTS[view], host = id && document.getElementById(id);
    if (!host) { this.host = null; return; }
    if (this.host !== host) { host.append(this.rig); this.host = host; }
    for (const h of Object.values(HOSTS)) document.getElementById(h)?.closest(".av-scope")?.classList.add("is-3d");
    host.classList.add("ready");
    if (view !== "avatar" && this.draft) this.cancelEdit();
    emit("view", { view });
  }
  _visible() { if (!this.host || document.hidden) return false; const v = this.host.closest(".view"); return !v || v.classList.contains("active"); }

  // ---------------------------------------------------------------- loop: blinking, breathing, lip-sync
  _frame(ms) {
    requestAnimationFrame(t => this._frame(t));
    if (!this.ok || !this._visible() || !this.rig.classList.contains("ready")) return;
    const s = (ms - this.t0) / 1000, voice = window.RafikVoiceSync;
    if (s > this.nextBlink) { this.blinkUntil = ms + 150; this.nextBlink = s + 2.6 + Math.random() * 3.2; }
    if (this.state === "speaking" && voice) {
      const raw = voice.level(s); this.level += (raw - this.level) * (raw > this.level ? 0.6 : 0.16);
      const want = voice.viseme(this.level) || "rest";
      if (want !== this.shape && (s - this.shapeSince > 0.08 || want === "mbp")) { this.shape = want; this.shapeSince = s; }
    } else { this.shape = "rest"; this.level *= 0.9; }
    this._setHead(this._wantedHead());
    if (this._fade) {
      const a = (ms - this._fade.t0) / FADE_MS;
      paint(this.headCv, this.headPic, a < 1 ? this._fade.from : null, Math.max(0, a));
      if (a >= 1) this._fade = null;
    }
    // breathing is a CSS animation (avatar.css); only the head's tilt and nod follow the voice here
    if (!reduceMQ.matches) {
      const talk = this.state === "speaking" ? this.level : 0;
      const tilt = 0.5 * Math.sin(s * 0.45) + (this.state === "listening" ? 0.9 : 0) + talk * 0.4 * Math.sin(s * 2.3);
      const still = this.shown.ch === "female";   // the hijab or hair continues on the body picture: the head never moves on its own
      this._prop("--tilt", still ? "0deg" : Math.max(-1.2, Math.min(1.2, tilt)).toFixed(2) + "deg");
      this._prop("--nod", still ? "0%" : (talk * 0.35).toFixed(2) + "%");
    }
  }
  // set on the head only, and only when the value changes: a custom property set on the whole rig restyled every layer each frame
  _prop(k, v) { if (this._props[k] !== v) { this._props[k] = v; this.head.style.setProperty(k, v); } }

  // a picture of the face for chat bubbles and the incoming-call screen
  async _makePortrait() {
    try {
      const { ch, look } = { ch: this.prefs.character, look: this.look }, C = CHARACTERS[ch];
      const [b, h] = await Promise.all([layer(ch, "body", look.outfit, look).then(loadImg), layer(ch, "head", "smile", look).then(loadImg)]);
      const size = 192, c = document.createElement("canvas"); c.width = c.height = size;
      const g = c.getContext("2d"), crop = 470, x0 = (C.eyes[0][0] + C.eyes[1][0]) / 2 - crop / 2, y0 = Math.max(0, C.headTop - 25);   // the whole face, centred between the eyes
      g.fillStyle = "#f1e6d6"; g.fillRect(0, 0, size, size);
      g.drawImage(b, x0, y0, crop, crop, 0, 0, size, size); g.drawImage(h, x0, y0, crop, crop, 0, 0, size, size);
      if (look.glasses !== "none") { const svg = new XMLSerializer().serializeToString(this._glassesFor(ch, look.glasses)); const gi = await loadImg("data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg)); g.drawImage(gi, x0, y0, crop, crop, 0, 0, size, size); }
      this.portrait = c.toDataURL("image/png");
      emit("portrait", { url: this.portrait });
    } catch (e) { /* keep the previous picture */ }
  }
  _glassesFor(ch, kind) {
    const saved = this.glasses.cloneNode(true), cur = this.glasses.innerHTML, vb = this.glasses.getAttribute("viewBox");
    this._glasses(ch, kind); const out = this.glasses.cloneNode(true);
    out.setAttribute("xmlns", "http://www.w3.org/2000/svg"); out.setAttribute("width", CHARACTERS[ch].size[0]); out.setAttribute("height", CHARACTERS[ch].size[1]);
    this.glasses.innerHTML = cur; if (vb) this.glasses.setAttribute("viewBox", vb); void saved;
    return out;
  }
  glassesMarkup(ch, kind) { return this._glassesFor(ch, kind).outerHTML; }
}

const avatar = new Rafiq25D();
window.RafikAvatar = avatar;
if (window.RAFIK_ME_ID) avatar.setUser(window.RAFIK_ME_ID); else avatar._refresh(true);
const active = document.querySelector(".view.active");
if (active) avatar.show(active.id.replace(/^v-/, ""));
emit("ready");
