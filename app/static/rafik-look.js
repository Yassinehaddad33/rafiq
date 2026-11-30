// Rafik's look: outfit, colours, chechia, glasses, beard, hair and gentle face shaping ("2.5D"),
// painted onto his talk-screen picture in layers that line up with the blink and mouth overlays,
// so float, sway, blink and letter-timed lip sync keep working with any look.
// The layers are made by scripts/build_rafik_look.py. Face shaping is a smooth image warp applied
// in the same way to the picture and every overlay, so eyes, mouth and lids stay aligned.
const RafikLook = (() => {
  const IMG = "/static/img/", LK = IMG + "look/", V = "?v=2", W = 1035, H = 1024;
  const DEFAULT = { outfit: "sweater", color: null, hat: false, hat_color: "#8f1d24", glasses: "none", beard: "full", hair: "natural", eyes: 0, nose: 0, face: 0, head: 0, pic: "" };
  // Painted looks (one finished picture each). They show as a still portrait: only the original Rafik
  // has the separate eye and mouth layers that blink and move with his voice.
  const PICS = {
    clothes: [["jebba-white", "White jebba"], ["jebba-sand", "Beige jebba"], ["jebba-green", "Green jebba"], ["burnous", "Burnous"],
      ["sweater-navy", "Navy sweater"], ["sweater-burgundy", "Burgundy sweater"], ["suit", "Suit"], ["linen", "Linen shirt"]],
    headwear: [["chechia-tassel", "Chechia with tassel"], ["chechia", "Chechia"], ["kufi", "White kufi"], ["cap", "Flat cap"]],
    glasses: [["glasses-tortoise", "Tortoiseshell glasses"], ["glasses-gold", "Gold glasses"], ["glasses-black", "Black glasses"], ["glasses-reading", "Reading glasses"]],
    combos: [["combo-chechia", "Chechia and beard"], ["combo-glasses", "Glasses and beard"], ["combo-both", "Chechia and glasses"]],
    beard: [["beard-none", "Clean shaven"], ["beard-stubble", "Light stubble"], ["beard-short", "Short beard"], ["beard-full", "Full beard"], ["beard-moustache", "Beard and moustache"], ["beard-grey", "Grey beard"]],
    hair: [["hair-black", "Black hair"], ["hair-salt", "Salt & pepper"], ["hair-short", "Short hair"], ["hair-grey", "Grey hair"], ["hair-grey-thin", "Grey, thinning"]],
    expressions: [["x-content", "Content"], ["x-smile", "Smiling"], ["x-laugh", "Laughing"], ["x-surprised", "Surprised"], ["x-thinking", "Thinking"], ["x-calm", "Calm"], ["x-shy", "Shy"]],
  };
  const PIC_IDS = new Set(Object.values(PICS).flat().map(p => p[0]));
  const PV = "?v=1", pic = (id, thumb) => IMG + "pics/" + id + (thumb ? "-" + thumb : "") + ".webp" + PV;
  const OUTFITS = { sweater: "#5d6a55", jebba: "#f3eee3", suit: "#33363d" };
  const OVERLAYS = ["listen-blink", "listen-brows", "listen-look-left", "listen-look-right", "listen-look-up",
    ...["rest", "cons", "e", "a", "o", "u", "fv", "mbp"].map(v => "mouth-" + v)];
  const KEY = "rafik_look";

  const clean = l => {
    const o = Object.assign({}, DEFAULT);
    for (const k in DEFAULT) if (l && l[k] !== undefined && l[k] !== "") o[k] = l[k];
    // The chechia, glasses and face-shape sliders are switched off until they have real painted art.
    o.hat = false; o.glasses = "none";
    for (const k of ["eyes", "nose", "face", "head"]) o[k] = 0;
    if (!OUTFITS[o.outfit]) o.outfit = "sweater";
    if (!PIC_IDS.has(o.pic)) o.pic = "";
    return o;
  };
  const same = (a, b) => JSON.stringify(clean(a)) === JSON.stringify(clean(b));
  const local = () => { try { return clean(JSON.parse(localStorage.getItem(KEY) || "null")); } catch (e) { return clean(null); } };

  // ---------- images and pixels ----------
  const cache = {};
  const load = src => cache[src] || (cache[src] = new Promise((ok, no) => {
    const i = new Image(); i.decoding = "async"; i.onload = () => ok(i); i.onerror = () => no(new Error("missing " + src)); i.src = src;
  }));
  const canvas = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; };
  const pixCache = {};
  async function pixels(src, w, h) {            // ImageData of an image drawn at w x h (cached)
    const k = src + "@" + w;
    if (!pixCache[k]) pixCache[k] = load(src).then(img => { const c = canvas(w, h), x = c.getContext("2d"); x.drawImage(img, 0, 0, w, h); return x.getImageData(0, 0, w, h); });
    const d = await pixCache[k];
    return new ImageData(new Uint8ClampedArray(d.data), w, h);
  }
  const hex = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16));
  // tintable cloth is painted in 90% grey; multiply the user's colour in where the mask says so
  function tint(d, mask, color) {
    if (!color) return d;
    const [r, g, b] = hex(color).map(v => v / 229.5), p = d.data, m = mask.data;
    for (let i = 0; i < p.length; i += 4) {
      const t = m[i] / 255; if (!t) continue;
      p[i] += (Math.min(255, p[i] * r) - p[i]) * t; p[i + 1] += (Math.min(255, p[i + 1] * g) - p[i + 1]) * t; p[i + 2] += (Math.min(255, p[i + 2] * b) - p[i + 2]) * t;
    }
    return d;
  }
  // the real knitted sweater in another colour: keep its light and texture, change the hue
  function recolor(d, mask, edge, color) {
    const [r, g, b] = hex(color), p = d.data, m = mask.data, e = edge.data;
    for (let i = 0; i < p.length; i += 4) {
      const greenish = p[i + 1] >= p[i] - 6 && p[i + 1] > p[i + 2] ? 1 : 0;   // the knit's fuzzy outline too
      const t = Math.max(m[i], e[i] * greenish) / 255; if (!t) continue;
      const l = (p[i] * .3 + p[i + 1] * .59 + p[i + 2] * .11) / 90;   // ~1 for the sweater's mid tone
      p[i] += (Math.min(255, r * l) - p[i]) * t; p[i + 1] += (Math.min(255, g * l) - p[i + 1]) * t; p[i + 2] += (Math.min(255, b * l) - p[i + 2]) * t;
    }
  }
  // grey hair: the lighter strands turn silver first (salt & pepper), or all of it (silver)
  function hairTone(d, mask, mode) {
    if (mode === "natural") return;
    const p = d.data, m = mask && mask.data, salt = mode === "salt";
    for (let i = 0; i < p.length; i += 4) {
      const t = (m ? m[i] / 255 : 1) * (p[i + 3] ? 1 : 0); if (!t) continue;
      const l = (p[i] * .3 + p[i + 1] * .59 + p[i + 2] * .11) / 255;
      const k = salt ? Math.min(1, Math.max(0, (l - 0.1) / 0.22)) * 0.9 : 0.92;
      const v = Math.min(255, salt ? 120 + l * 420 : 105 + l * 380);
      for (let c = 0; c < 3; c++) p[i + c] += (v * (c === 2 ? 1.02 : 1) - p[i + c]) * k * t;
    }
  }
  function mulAlpha(d, mask, invert) {
    const p = d.data, m = mask.data;
    for (let i = 3; i < p.length; i += 4) p[i] = p[i] * (invert ? 255 - m[i - 3] : m[i - 3]) / 255;
  }

  // ---------- 2.5D face shaping: one smooth warp for the picture and every overlay ----------
  const EYES = [[440, 418], [608, 452]];
  function field(look, s) {
    if (!look.eyes && !look.nose && !look.face && !look.head) return null;
    const x0 = Math.floor(150 * s), x1 = Math.ceil(900 * s), y0 = 0, y1 = Math.ceil(860 * s), w = x1 - x0, h = y1 - y0;
    const fx = new Float32Array(w * h), fy = new Float32Array(w * h);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
      const x = (x0 + i) / s, y = (y0 + j) / s;
      let dx = 0, dy = 0;
      for (const [cx, cy] of EYES) {                          // eyes: magnify or shrink around each eye
        const a = x - cx, b = y - cy, d2 = (a * a + b * b) / 6400;
        if (d2 < 1) { const k = look.eyes * 0.075 * (1 - d2) ** 2; dx -= a * k; dy -= b * k; }
      }
      { const a = x - 512, b = y - 512, d2 = a * a / 4200 + b * b / 8100;   // nose: narrower or wider
        if (d2 < 1) dx -= a * look.nose * 0.075 * (1 - d2) ** 2; }
      { const g = Math.exp(-(((y - 630) / 150) ** 2)) * (y < 840 ? 1 : 0);   // face: slimmer or rounder cheeks and jaw
        dx -= (x - 492) * look.face * 0.03 * g * Math.min(1, Math.max(0, (900 - Math.abs(x - 492) * 2) / 400)); }
      { const a = x - 532, b = y - 300, d2 = (a * a + b * b) / 108900;    // head: a little smaller or larger crown
        if (d2 < 1 && y < 560) { const k = look.head * 0.04 * (1 - d2) ** 2 * Math.min(1, (560 - y) / 120); dx -= a * k; dy -= b * k; } }
      fx[j * w + i] = x * s + dx * s; fy[j * w + i] = y * s + dy * s;
    }
    return { x0, y0, w, h, fx, fy };
  }
  function warp(c, f) {
    if (!f) return c;
    const x = c.getContext("2d"), cw = c.width, chh = c.height, src = x.getImageData(0, 0, cw, chh), out = x.getImageData(0, 0, cw, chh), S = src.data, O = out.data;
    for (let j = 0; j < f.h; j++) for (let i = 0; i < f.w; i++) {
      const X = f.x0 + i, Y = f.y0 + j; if (X >= cw || Y >= chh) continue;
      const sx = f.fx[j * f.w + i], sy = f.fy[j * f.w + i];
      const ix = Math.floor(sx), iy = Math.floor(sy), ax = sx - ix, ay = sy - iy, o = (Y * cw + X) * 4;
      if (ix < 0 || iy < 0 || ix >= cw - 1 || iy >= chh - 1) continue;
      const p00 = (iy * cw + ix) * 4, p10 = p00 + 4, p01 = p00 + cw * 4, p11 = p01 + 4;
      const w00 = (1 - ax) * (1 - ay) * S[p00 + 3], w10 = ax * (1 - ay) * S[p10 + 3], w01 = (1 - ax) * ay * S[p01 + 3], w11 = ax * ay * S[p11 + 3];
      const a = w00 + w10 + w01 + w11;
      O[o + 3] = a;
      if (a > 0) for (let k = 0; k < 3; k++) O[o + k] = (S[p00 + k] * w00 + S[p10 + k] * w10 + S[p01 + k] * w01 + S[p11 + k] * w11) / a;
    }
    x.putImageData(out, 0, 0);
    return c;
  }

  // ---------- beard: the same hairs for every mouth shape, each with its own opening for the lips ----------
  const BOX = [270, 430, 470, 420];
  async function beard(look, v, s) {
    const img = await load(LK + `beard-${look.beard}-${v}.webp${V}`);
    const c = canvas(Math.round(BOX[2] * s), Math.round(BOX[3] * s)), x = c.getContext("2d");
    x.drawImage(img, 0, 0, c.width, c.height);
    if (look.hair !== "natural") { const d = x.getImageData(0, 0, c.width, c.height); hairTone(d, null, look.hair); x.putImageData(d, 0, 0); }
    return c;
  }
  const atBox = (ctx, c, s) => ctx.drawImage(c, BOX[0] * s, BOX[1] * s, BOX[2] * s, BOX[3] * s);

  // ---------- compose one look at scale s ----------
  async function compose(look, s = 1, withOverlays = false) {
    look = clean(look);
    const w = Math.round(W * s), h = Math.round(H * s), put = (d) => { const c = canvas(w, h); c.getContext("2d").putImageData(d, 0, 0); return c; };
    const base = canvas(w, h), bx = base.getContext("2d");
    const o = look.outfit, dressed = o !== "sweater";
    const person = await pixels(IMG + "rafik-listen-person.webp", w, h);
    const hand = dressed ? await pixels(IMG + "rafik-listen-person.webp", w, h) : null;
    if (dressed) mulAlpha(person, await pixels(LK + "erase.png", w, h), true);
    else if (look.color && look.color !== OUTFITS.sweater) recolor(person, await pixels(LK + "sweater.png", w, h), await pixels(LK + "erase.png", w, h), look.color);
    if (look.hat) mulAlpha(person, await pixels(LK + "chechia-cut.png", w, h), true);
    hairTone(person, await pixels(LK + "hair.png", w, h), look.hair);
    bx.drawImage(put(person), 0, 0);
    if (dressed) {
      bx.drawImage(put(tint(await pixels(LK + `outfit-${o}.webp`, w, h), await pixels(LK + `outfit-${o}-tint.png`, w, h), look.color || OUTFITS[o])), 0, 0);
      mulAlpha(hand, await pixels(LK + "hand.png", w, h));
      bx.drawImage(put(hand), 0, 0);                         // his hand stays in front of the clothes
    }
    const bearded = look.beard !== "stubble";
    if (bearded) atBox(bx, await beard(look, "base", s), s);
    let top = null;
    if (look.hat || look.glasses !== "none") {
      top = canvas(w, h); const tx = top.getContext("2d");
      if (look.hat) tx.drawImage(put(tint(await pixels(LK + "chechia.webp" + V, w, h), await pixels(LK + "chechia-tint.png" + V, w, h), look.hat_color)), 0, 0);
      if (look.glasses !== "none") tx.drawImage(await load(LK + `glasses-${look.glasses}.webp`), 0, 0, w, h);
    }
    const f = field(look, s);
    warp(base, f); top && warp(top, f);
    let overlays = null;
    if (withOverlays) {
      overlays = {};
      for (const n of OVERLAYS) {
        const c = canvas(w, h), cx = c.getContext("2d");
        cx.drawImage(await load(IMG + `rafik-${n}.png`), 0, 0, w, h);
        if (bearded && n.startsWith("mouth-")) {                // the beard on top of this mouth's own chin, only where the overlay paints
          cx.globalCompositeOperation = "source-atop"; atBox(cx, await beard(look, n.slice(6), s), s); cx.globalCompositeOperation = "source-over";
        }
        overlays[n] = warp(c, f);
        await new Promise(r => setTimeout(r, 0));             // let the page breathe between layers
      }
    }
    return { base, top, overlays, warped: !!f, bearded, s };
  }

  // ---------- apply a look across the app ----------
  const toURL = c => new Promise(ok => c.toBlob(b => ok(URL.createObjectURL(b)), "image/png"));
  const urls = [];
  const keep = u => (urls.push(u), u);
  let applied = null, CUR = local();
  async function apply(look) {
    look = clean(look); CUR = look;
    const sig = JSON.stringify(look);
    if (sig === applied) return; applied = sig;
    if (look.pic) return applyPic(look, sig);
    const r = await compose(look, 1, true);
    if (JSON.stringify(CUR) !== sig) return;               // a newer look arrived meanwhile
    const old = urls.splice(0);
    const stage = document.getElementById("stage");
    stage && stage.classList.remove("still");
    if (stage) {
      const breath = stage.querySelector(".breath"), person = breath.querySelector(".person");
      person.onerror = null; person.src = keep(await toURL(r.base));
      for (const n of OVERLAYS) {
        const el = breath.querySelector(n.startsWith("mouth") ? `.mouth.v-${n.slice(6)}` : n === "listen-blink" ? ".lid" : n === "listen-brows" ? ".brows" : "." + n.slice(7));
        if (el) el.src = r.warped || (r.bearded && n.startsWith("mouth-")) ? keep(await toURL(r.overlays[n])) : IMG + `rafik-${n}.png`;
      }
      let t = breath.querySelector(".acc");
      if (!t) { t = Object.assign(document.createElement("img"), { className: "acc", alt: "" }); breath.append(t); }
      t.hidden = !r.top; if (r.top) t.src = keep(await toURL(r.top));
    }
    // home picture, call screen and the small round avatars
    const room = await load(IMG + "rafik-listen-room.jpg");
    const hero = canvas(W, H), hx = hero.getContext("2d");
    hx.drawImage(room, 0, 0); hx.drawImage(r.base, 0, 0); r.top && hx.drawImage(r.top, 0, 0);
    const heroURL = keep(await toURL(hero));
    const av = canvas(256, 256); av.getContext("2d").drawImage(hero, 222, 150, 600, 600, 0, 0, 256, 256);
    const avURL = av.toDataURL("image/jpeg", 0.9);
    for (const im of document.querySelectorAll(".hero > img")) { im.src = heroURL; im.classList.add("look"); im.classList.remove("pic"); }
    const bg = document.querySelector(".incoming .bg"); if (bg) bg.style.backgroundImage = `url(${heroURL})`;
    for (const im of document.querySelectorAll("img.avatar, .ringwrap img, .logo img.rafik-mini")) im.src = avURL;
    window.AVATAR_URL = avURL;
    try { AVATAR = avURL; } catch (e) { }                    // patient.js uses it for new chat bubbles
    setTimeout(() => old.forEach(u => URL.revokeObjectURL(u)), 4000);
    document.dispatchEvent(new CustomEvent("rafik-look", { detail: look }));
  }

  async function applyPic(look, sig) {
    const src = pic(look.pic), img = await load(src);
    if (JSON.stringify(CUR) !== sig) return;
    const old = urls.splice(0);
    const stage = document.getElementById("stage");
    if (stage) {
      stage.classList.add("still");                         // a painted look is a still portrait: no eye or mouth layers
      const breath = stage.querySelector(".breath");
      const person = breath.querySelector(".person"); person.onerror = null; person.src = src;
      const t = breath.querySelector(".acc"); if (t) t.hidden = true;
    }
    const av = canvas(256, 256); av.getContext("2d").drawImage(img, W / 2 - 260, 110, 520, 520, 0, 0, 256, 256);
    const avURL = av.toDataURL("image/jpeg", 0.9);
    for (const im of document.querySelectorAll(".hero > img")) { im.src = src; im.classList.add("look", "pic"); }
    const bg = document.querySelector(".incoming .bg"); if (bg) bg.style.backgroundImage = `url(${src})`;
    for (const im of document.querySelectorAll("img.avatar, .ringwrap img, .logo img.rafik-mini")) im.src = avURL;
    window.AVATAR_URL = avURL;
    try { AVATAR = avURL; } catch (e) { }
    setTimeout(() => old.forEach(u => URL.revokeObjectURL(u)), 4000);
    document.dispatchEvent(new CustomEvent("rafik-look", { detail: look }));
  }

  async function save(look, pid) {
    look = clean(look);
    try { localStorage.setItem(KEY, JSON.stringify(look)); } catch (e) { }
    if (pid) await api(`/api/patients/${pid}/look`, { method: "PUT", json: look });
    await apply(look);
  }
  async function boot(pid) {
    apply(local()).catch(() => { });
    if (!pid) return;
    try {
      const server = clean(await api(`/api/patients/${pid}/look`));
      if (!same(server, local())) { try { localStorage.setItem(KEY, JSON.stringify(server)); } catch (e) { } await apply(server); }
    } catch (e) { }
  }

  return { DEFAULT, OUTFITS, OVERLAYS, PICS, pic, clean, compose, apply, save, boot, current: () => CUR, load, IMG, W, H };
})();
