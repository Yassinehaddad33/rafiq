// "Customize Rafik" studio: painted outfits, headwear, glasses, beards and hair, with a live preview.
// Looks only change how Rafik is drawn; nothing here touches what he says or the care plan.
const Studio = (() => {
  const L = RafikLook;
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
  function picTile(id, label, kind) {
    const on = draft.pic === id;
    const im = h("img", { class: "th", src: L.pic(id, kind || "t"), alt: "", loading: "lazy", decoding: "async", "aria-hidden": "true" });
    im.onload = () => im.classList.add("ready");
    return h("button", { class: "st-tile pic" + (on ? " on" : ""), type: "button", "aria-pressed": on ? "true" : "false", "aria-label": label,
      onclick: () => { draft.pic = id; changed(); } },
      h("span", { class: "frame" }, im, h("span", { class: "tick", "aria-hidden": "true" }, icon("check", 14, 3))), h("span", { class: "cap" }, label));
  }
  const picSection = (title, ic, key) => section(tr(title), ic, ...L.PICS[key].map(([id, n]) => picTile(id, tr(n), key === "clothes" ? "b" : "t")));
  const section = (title, ic, ...kids) => {
    const body = h("div", { class: "st-grid" }, ...kids);
    const head = h("button", { class: "st-sec-h", type: "button", "aria-expanded": "true", onclick: () => { const on = head.getAttribute("aria-expanded") === "true"; head.setAttribute("aria-expanded", on ? "false" : "true"); body.hidden = on; } },
      ic ? icon(ic, 20) : null, h("span", {}, title), icon("chevron", 18));
    return h("div", { class: "st-sec" }, head, body);
  };
  function renderBody() {
    renderGen++; queue.length = 0;
    const b = root.querySelector(".st-body"); b.innerHTML = "";
    for (const t of root.querySelectorAll(".st-tab")) { const on = t.dataset.tab === tab; t.classList.toggle("on", on); t.setAttribute("aria-selected", on ? "true" : "false"); }
    const d = draft;
    if (tab === "clothes") {
      const orig = tile(tr("Original Rafik"), L.clean(L.DEFAULT), BUST, !d.pic, () => { draft = L.clean(L.DEFAULT); changed(); });
      b.append(section(tr("Original"), "heart", orig));
      b.append(h("p", { class: "st-note" }, "Only the original Rafik blinks and moves his lips while he talks. The other looks are painted portraits."));
      b.append(picSection("Outfits", "shirt", "clothes"));
    } else if (tab === "accessories") {
      b.append(picSection("Headwear", "fez", "headwear"));
      b.append(picSection("Glasses", "glasses", "glasses"));
      b.append(picSection("Combined looks", "spark", "combos"));
    } else {
      b.append(picSection("Beard", "user", "beard"));
      b.append(picSection("Hair", "face", "hair"));
    }
    hydrateIcons(b); translatePage(b);
    root.querySelector(".st-foot .apply").disabled = L.clean(draft) && JSON.stringify(L.clean(draft)) === JSON.stringify(L.clean(saved));
  }
  function renderExpressions() {
    const g = root.querySelector(".st-expr .grid"); g.innerHTML = "";
    for (const [id, n] of L.PICS.expressions) {
      const im = h("img", { class: "th", src: L.pic(id, "t"), alt: "", loading: "lazy", decoding: "async" });
      im.onload = () => im.classList.add("ready");
      const b = h("button", { class: "st-ex", type: "button", "aria-label": tr(n), onclick: () => { hold = { pic: id, until: performance.now() + 3200 }; } },
        h("span", { class: "frame" }, im), h("span", { class: "cap" }, tr(n)));
      g.append(b);
    }
  }

  // ---------- live preview: Rafik moving in 2.5D ----------
  let previewGen = 0, yawDrag = 0, dragging = null, spin = null;
  async function renderPreview() {
    const my = ++previewGen, stage = root.querySelector(".st-stage"), box = root.querySelector(".st-rig");
    const add = (c, cls) => { c.className = cls; box.append(c); return c; };
    const xpic = () => { rig.x = add(h("img", { alt: "" }), "lay xpic"); };
    if (draft.pic) {
      const im = h("img", { alt: "", src: L.pic(draft.pic) });
      try { await im.decode(); } catch (e) { }
      if (my !== previewGen || !open) return;
      box.innerHTML = ""; stage.classList.add("pic");
      rig = { base: add(im, "lay"), ov: {}, top: null }; xpic();
      stage.classList.add("ready");
      return;
    }
    const r = await L.compose(draft, big() ? 0.8 : 0.6, true);
    if (my !== previewGen || !open) return;
    box.innerHTML = ""; stage.classList.remove("pic");
    rig = { base: add(r.base, "lay"), ov: {}, top: null };
    for (const n of L.OVERLAYS) rig.ov[n] = add(r.overlays[n], "lay ov");
    if (r.top) rig.top = add(r.top, "lay");
    xpic();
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
    if (hold && ms >= hold.until) hold = null;
    const showX = hold ? hold.pic : null;
    if (rig.x) {
      if (showX && !rig.x.src.includes("/" + showX + ".webp")) rig.x.src = L.pic(showX);
      const o = showX ? "1" : "0"; if (rig.x.style.opacity !== o) rig.x.style.opacity = o;
    }
    if (!showX && !still && s < lookUntil && lookAt) want.add(lookAt);
    if (!showX && !still && s < blinkUntil) want.add("listen-blink");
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
    const tabs = [["clothes", "Clothes", "shirt"], ["accessories", "Accessories", "fez"], ["face", "Hair & beard", "face"]];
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
