// "Customize Rafik" studio: clothes, accessories, colours and face, with a live, moving preview.
// Looks only change how Rafik is drawn; nothing here touches what he says or the care plan.
const Studio = (() => {
  const L = RafikLook;
  const CAT = [
    ["Traditional", [["jebba", "#f3eee3"], ["jebba", "#d8c3a0"], ["jebba", "#6e1f2a"]]],
    ["Casual", [["sweater", null], ["hoodie", "#e3dccd"], ["hoodie", "#33363d"]]],
    ["Formal", [["suit", "#33363d"], ["suit", "#283a5a"], ["shirt", "#c9dcf0"]]],
    ["Summer", [["summer", "#b9cfe0"], ["summer", "#d8c3a0"], ["summer", "#6f7451"]]],
  ];
  const NAMES = { sweater: "Sweater", jebba: "Jebba", hoodie: "Hoodie", shirt: "Shirt & tie", suit: "Suit", summer: "Linen shirt" };
  const PALETTE = [["Cream", "#f3eee3"], ["White", "#fbfaf6"], ["Sand", "#d8c3a0"], ["Camel", "#b8895a"], ["Terracotta", "#b0583f"], ["Burgundy", "#6e1f2a"],
    ["Olive", "#6f7451"], ["Forest", "#3f5a47"], ["Sage", "#8fa58a"], ["Sky blue", "#b9cfe0"], ["Navy", "#283a5a"], ["Charcoal", "#33363d"]];
  const HATS = [["Red", "#8f1d24"], ["Burgundy", "#5e1a22"], ["Black", "#232327"], ["Navy", "#22304a"]];
  const HAIR = [["natural", "Natural", "linear-gradient(135deg,#2a1d16,#4a3427)"], ["salt", "Salt & pepper", "repeating-linear-gradient(60deg,#2b2420 0 4px,#b9b4ad 4px 7px)"], ["silver", "Silver", "linear-gradient(135deg,#d9d6d0,#8f8b85)"]];
  const EXPR = [
    ["Happy", []], ["Smiling", ["mouth-rest"]], ["Talking", ["mouth-a"]], ["Surprised", ["listen-brows", "mouth-o"]],
    ["Thinking", ["listen-look-up", "mouth-mbp"]], ["Listening", ["listen-look-right", "mouth-rest"]], ["Wink", ["wink", "mouth-e"]], ["Laughing", ["listen-blink", "mouth-e"]],
  ];
  const BUST = [170, 250, 635, 774], HEAD = [230, 20, 610, 740], FACE = [250, 170, 550, 670];
  let root, draft, saved, tab = "clothes", pid = null, open = false, raf = 0, rig = null, renderGen = 0, hold = null;
  const big = () => innerWidth >= 1000;

  // ---------- thumbnails ----------
  const queue = [];
  let busy = false;
  function thumb(canvasEl, look, crop, extra) {
    queue.push({ canvasEl, look, crop, extra, gen: renderGen });
    if (!busy) { busy = true; setTimeout(pump, 0); }   // after the tile is in the page
  }
  async function pump() {
    busy = true;
    while (queue.length) {
      const j = queue.shift();
      if (j.gen !== renderGen || !j.canvasEl.isConnected) continue;
      try {
        const s = 0.26, r = await L.compose(j.look, s, !!j.extra);
        const c = j.canvasEl, x = c.getContext("2d"), [cx, cy, cw, ch] = j.crop.map(v => v * s);
        x.clearRect(0, 0, c.width, c.height);
        const draw = im => x.drawImage(im, cx, cy, cw, ch, 0, 0, c.width, c.height);
        draw(r.base);
        if (j.extra) for (const k of j.extra) {
          if (k === "wink") { x.save(); x.beginPath(); x.rect(0, 0, (520 * s - cx) / cw * c.width, c.height); x.clip(); draw(r.overlays["listen-blink"]); x.restore(); }
          else draw(r.overlays[k]);
        }
        r.top && draw(r.top);
        c.classList.add("ready");
      } catch (e) { }
      await new Promise(r => setTimeout(r, 0));
    }
    busy = false;
  }
  const tcanvas = () => h("canvas", { width: 220, height: 268, class: "th", "aria-hidden": "true" });

  // ---------- panel content ----------
  function tile(label, look, crop, selected, onPick, extra) {
    const c = tcanvas();
    const b = h("button", { class: "st-tile" + (selected ? " on" : ""), type: "button", "aria-pressed": selected ? "true" : "false", "aria-label": label, onclick: onPick },
      h("span", { class: "frame" }, c, h("span", { class: "tick", "aria-hidden": "true" }, icon("check", 14, 3))), h("span", { class: "cap" }, label));
    thumb(c, look, crop, extra);
    return b;
  }
  const section = (title, ic, ...kids) => {
    const body = h("div", { class: "st-grid" }, ...kids);
    const head = h("button", { class: "st-sec-h", type: "button", "aria-expanded": "true", onclick: () => { const on = head.getAttribute("aria-expanded") === "true"; head.setAttribute("aria-expanded", on ? "false" : "true"); body.hidden = on; } },
      ic ? icon(ic, 20) : null, h("span", {}, title), icon("chevron", 18));
    return h("div", { class: "st-sec" }, head, body);
  };
  const swatch = (label, bg, on, pick) => h("button", { class: "st-sw" + (on ? " on" : ""), type: "button", "aria-pressed": on ? "true" : "false", "aria-label": label, title: label, onclick: pick },
    h("span", { class: "dot", style: `background:${bg}` }, icon("check", 16, 3)), h("span", { class: "cap" }, label));
  function stepper(label, key, lo, hi) {
    const v = draft[key];
    const dots = h("span", { class: "dots", "aria-hidden": "true" }, ...[-2, -1, 0, 1, 2].map(i => h("i", { class: (i === v ? "on " : "") + (i === 0 ? "mid" : "") })));
    const set = d => { const n = Math.max(-2, Math.min(2, draft[key] + d)); if (n !== draft[key]) { draft[key] = n; changed(); } };
    return h("div", { class: "st-step", role: "group", "aria-label": label },
      h("div", { class: "lab" }, h("b", {}, label), h("span", { class: "muted" }, v === 0 ? tr("Natural") : tr(v < 0 ? lo : hi))),
      h("div", { class: "ctl" },
        h("button", { type: "button", class: "pm", "aria-label": tr(lo), onclick: () => set(-1), disabled: v <= -2 }, "−"),
        dots,
        h("button", { type: "button", class: "pm", "aria-label": tr(hi), onclick: () => set(1), disabled: v >= 2 }, "+")));
  }
  function renderBody() {
    renderGen++; queue.length = 0;
    const b = root.querySelector(".st-body"); b.innerHTML = "";
    for (const t of root.querySelectorAll(".st-tab")) { const on = t.dataset.tab === tab; t.classList.toggle("on", on); t.setAttribute("aria-selected", on ? "true" : "false"); }
    const d = draft;
    if (tab === "clothes") {
      const ic = { Traditional: "jebba", Casual: "hanger", Formal: "tie", Summer: "sun" };
      for (const [cat, items] of CAT) b.append(section(cat, ic[cat], ...items.map(([o, col]) => {
        const on = d.outfit === o && (d.color || L.OUTFITS[o]) === (col || L.OUTFITS[o]);
        const nm = PALETTE.find(p => p[1] === col);
        return tile(tr(NAMES[o]) + (nm && o !== "sweater" ? " · " + tr(nm[0]) : ""), Object.assign({}, d, { outfit: o, color: col }), BUST, on, () => { d.outfit = o; d.color = col; changed(); });
      })));
    } else if (tab === "accessories") {
      b.append(section(tr("Chechia"), "fez",
        tile(tr("None"), Object.assign({}, d, { hat: false }), HEAD, !d.hat, () => { d.hat = false; changed(); }),
        ...HATS.slice(0, 2).map(([n, c]) => tile(tr("Chechia") + " · " + tr(n), Object.assign({}, d, { hat: true, hat_color: c }), HEAD, d.hat && d.hat_color === c, () => { d.hat = true; d.hat_color = c; changed(); }))));
      b.append(section(tr("Glasses"), "glasses", ...[["none", "None"], ["classic", "Classic"], ["round", "Round gold"]].map(([g, n]) =>
        tile(tr(n), Object.assign({}, d, { glasses: g }), FACE, d.glasses === g, () => { d.glasses = g; changed(); }))));
    } else if (tab === "colors") {
      const outfitColors = d.outfit === "sweater" ? [["Original", L.OUTFITS.sweater], ...PALETTE] : PALETTE;
      const cur = d.color || L.OUTFITS[d.outfit];
      b.append(section(tr("Outfit colour") + " · " + tr(NAMES[d.outfit]), "palette", ...outfitColors.map(([n, c]) => swatch(tr(n), c, cur === c, () => { d.color = c === L.OUTFITS.sweater && d.outfit === "sweater" ? null : c; changed(); }))));
      b.append(section(tr("Chechia colour"), "fez", ...HATS.map(([n, c]) => swatch(tr(n), c, d.hat && d.hat_color === c, () => { d.hat = true; d.hat_color = c; changed(); }))));
      b.append(section(tr("Hair & beard"), "user", ...HAIR.map(([k, n, bg]) => swatch(tr(n), bg, d.hair === k, () => { d.hair = k; changed(); }))));
      root.querySelector(".st-body").lastChild.querySelector(".st-grid").classList.add("three");
    } else {
      b.append(section(tr("Beard"), "user", ...[["stubble", "Stubble"], ["short", "Short beard"], ["full", "Full beard"]].map(([k, n]) =>
        tile(tr(n), Object.assign({}, d, { beard: k }), FACE, d.beard === k, () => { d.beard = k; changed(); }))));
      b.append(h("div", { class: "st-sec" }, h("div", { class: "st-sec-h static" }, icon("face", 20), h("span", {}, tr("Face shape"))),
        h("div", { class: "st-steps" }, stepper(tr("Eyes"), "eyes", "Smaller", "Bigger"), stepper(tr("Nose"), "nose", "Slimmer", "Wider"),
          stepper(tr("Face"), "face", "Slimmer", "Rounder"), stepper(tr("Head"), "head", "Smaller", "Larger")),
        h("p", { class: "st-note" }, "Gentle changes only, so Rafik always stays Rafik.")));
    }
    hydrateIcons(b); translatePage(b);
    root.querySelector(".st-foot .apply").disabled = L.clean(draft) && JSON.stringify(L.clean(draft)) === JSON.stringify(L.clean(saved));
  }
  function renderExpressions() {
    const g = root.querySelector(".st-expr .grid"); g.innerHTML = "";
    for (const [n, ov] of EXPR) {
      const c = tcanvas();
      const b = h("button", { class: "st-ex", type: "button", "aria-label": tr(n), onclick: () => { hold = { ov, until: performance.now() + 2600 }; } },
        h("span", { class: "frame" }, c), h("span", { class: "cap" }, tr(n)));
      g.append(b); thumb(c, draft, FACE, ov);
    }
  }

  // ---------- live preview: Rafik moving in 2.5D ----------
  let previewGen = 0, yawDrag = 0, dragging = null, spin = null;
  async function renderPreview() {
    const my = ++previewGen, r = await L.compose(draft, big() ? 0.8 : 0.6, true);
    if (my !== previewGen || !open) return;
    const box = root.querySelector(".st-rig");
    box.innerHTML = "";
    const add = (c, cls) => { c.className = cls; box.append(c); return c; };
    rig = { base: add(r.base, "lay"), ov: {}, top: null };
    for (const n of L.OVERLAYS) rig.ov[n] = add(r.overlays[n], "lay ov");
    const wink = document.createElement("canvas"); wink.width = r.base.width; wink.height = r.base.height;
    const wx = wink.getContext("2d"); wx.beginPath(); wx.rect(0, 0, 520 * r.s, wink.height); wx.clip(); wx.drawImage(r.overlays["listen-blink"], 0, 0);
    rig.ov.wink = add(wink, "lay ov");
    if (r.top) rig.top = add(r.top, "lay");
    root.querySelector(".st-stage").classList.add("ready");
  }
  const reduce = matchMedia("(prefers-reduced-motion: reduce)");
  let nextBlink = 0, blinkUntil = 0, nextLook = 0, lookUntil = 0, lookAt = null;
  function frame(ms) {
    if (!open) return;
    raf = requestAnimationFrame(frame);
    const s = ms / 1000, still = reduce.matches;
    const room = root.querySelector(".st-room"), box = root.querySelector(".st-rig");
    let yaw = still ? 0 : 3 * Math.sin(s * 0.5) + 1 * Math.sin(s * 1.3 + 2);
    if (spin) { const t = (ms - spin) / 2600; if (t >= 1) spin = null; else yaw += 26 * Math.sin(t * Math.PI * 2) * (1 - t * 0.3); }
    yaw += yawDrag;
    if (!dragging) yawDrag *= 0.94;
    const pitch = still ? 0 : 1.1 * Math.sin(s * 0.37 + 1), fl = still ? 0 : -5 * Math.sin(s * 0.9);
    box.style.transform = `translateX(-50%) perspective(1200px) translateY(${fl.toFixed(1)}px) rotateY(${yaw.toFixed(2)}deg) rotateX(${(-pitch).toFixed(2)}deg)`;
    room.style.transform = `translateX(-50%) scale(1.14) translateX(${(-yaw * 2.2).toFixed(1)}px)`;
    if (!rig) return;
    // eyes and expressions
    if (!nextBlink) nextBlink = s + 1.2;
    if (s > nextBlink) { blinkUntil = s + 0.13; nextBlink = s + 2.6 + Math.random() * 3; }
    if (!nextLook) nextLook = s + 3;
    if (s > nextLook) { lookAt = ["listen-look-left", "listen-look-right", "listen-look-up"][Math.random() * 3 | 0]; lookUntil = s + 0.8 + Math.random(); nextLook = s + 3 + Math.random() * 4; }
    const want = new Set();
    if (hold && ms < hold.until) hold.ov.forEach(k => want.add(k)); else {
      hold = null;
      if (!still && s < lookUntil && lookAt) want.add(lookAt);
    }
    if (!still && s < blinkUntil && !want.has("wink")) want.add("listen-blink");
    for (const k in rig.ov) { const on = want.has(k) ? "1" : "0"; if (rig.ov[k].style.opacity !== on) rig.ov[k].style.opacity = on; }
  }

  // ---------- state ----------
  let tmr = 0;
  function changed() {
    renderBody();
    clearTimeout(tmr);
    tmr = setTimeout(() => { renderPreview(); if (big()) renderExpressions(); else renderExpressions(); }, 60);
  }

  function build() {
    const tabs = [["clothes", "Clothes", "shirt"], ["accessories", "Accessories", "fez"], ["colors", "Colors", "palette"], ["face", "Face", "face"]];
    root = h("div", { class: "studio", role: "dialog", "aria-modal": "true", "aria-labelledby": "stTitle" },
      h("div", { class: "st-wrap" },
        h("section", { class: "st-hero" },
          h("div", { class: "st-blob", "aria-hidden": "true" }),
          h("div", { class: "st-stage", onpointerdown: down },
            h("img", { class: "st-room", src: L.IMG + "rafik-listen-room.jpg", alt: "" }),
            h("div", { class: "st-rig", role: "img", "aria-label": "Preview of Rafik" }),
            h("div", { class: "st-shimmer", "aria-hidden": "true" })),
          h("div", { class: "st-top" },
            h("button", { class: "st-round", type: "button", "aria-label": "Close", onclick: close }, icon("back", 22)),
            h("div", { class: "st-brand" }, icon("heart", 20), h("span", {}, "Rafik"))),
          h("div", { class: "st-script", "aria-hidden": "true" }, h("span", {}, "Rafik"), h("i", {}, "♡")),
          h("div", { class: "st-companion" }, "Your caring companion", " ", icon("heart", 14)),
          h("button", { class: "st-rotate", type: "button", onclick: () => { spin = performance.now(); } }, icon("rotate", 18), h("span", {}, "Rotate")),
          h("div", { class: "st-hint" }, "Drag to turn Rafik")),
        h("section", { class: "st-expr" },
          h("div", { class: "st-expr-h" }, icon("spark", 20), h("h3", {}, "Expressions"), h("span", { class: "muted" }, "Tap one to see it")),
          h("div", { class: "grid" })),
        h("section", { class: "st-panel" },
          h("div", { class: "st-ptitle" }, icon("hanger", 22), h("h2", { id: "stTitle" }, "Customize Rafik"),
            h("button", { class: "st-x", type: "button", "aria-label": "Close", onclick: close }, icon("close", 20))),
          h("div", { class: "st-tabs", role: "tablist" }, ...tabs.map(([k, n, ic]) => h("button", { class: "st-tab", role: "tab", type: "button", "data-tab": k, onclick: () => { tab = k; renderBody(); } }, icon(ic, 24), h("span", {}, n)))),
          h("div", { class: "st-body" }),
          h("p", { class: "st-same" }, "Same Rafik, same voice: only his look changes."),
          h("div", { class: "st-foot" },
            h("button", { class: "btn ghost reset", type: "button", onclick: () => { draft = L.clean(L.DEFAULT); changed(); } }, icon("rotate", 18), "Reset"),
            h("button", { class: "btn primary apply", type: "button", onclick: apply }, "Apply Changes", icon("check", 18, 2.4))))));
    hydrateIcons(root); translatePage(root);
    root.addEventListener("keydown", e => { if (e.key === "Escape") close(); });
  }
  function down(e) {
    dragging = { x: e.clientX, start: yawDrag };
    const mv = ev => { yawDrag = Math.max(-32, Math.min(32, dragging.start + (ev.clientX - dragging.x) * 0.25)); };
    const up = () => { dragging = null; removeEventListener("pointermove", mv); removeEventListener("pointerup", up); };
    addEventListener("pointermove", mv); addEventListener("pointerup", up);
  }
  async function apply() {
    const btn = root.querySelector(".apply"); btn.disabled = true; btn.classList.add("busy");
    try { await L.save(draft, pid); saved = L.clean(draft); toast("Rafik's new look is saved"); close(); }
    catch (e) { toast("Could not save, please try again"); btn.disabled = false; }
    btn.classList.remove("busy");
  }
  function show(patientId) {
    pid = patientId; saved = L.current(); draft = L.clean(saved);
    if (!root) build();
    document.body.append(root); open = true; rig = null;
    root.querySelector(".st-stage").classList.remove("ready");
    renderBody(); renderPreview(); renderExpressions();
    requestAnimationFrame(() => root.classList.add("show"));
    cancelAnimationFrame(raf); raf = requestAnimationFrame(frame);
    setTimeout(() => root.querySelector(".st-tab.on").focus(), 50);
  }
  function close() {
    open = false; cancelAnimationFrame(raf); root.classList.remove("show");
    setTimeout(() => !open && root.remove(), 350);
    document.getElementById("openStudio")?.focus();
  }
  return { show, close };
})();
