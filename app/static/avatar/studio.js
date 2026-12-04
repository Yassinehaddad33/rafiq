// "My Rafiq": the character editor. Changes show at once on the big preview (a draft); "Apply
// changes" saves them, "Reset" goes back to the saved look. Picture cards are the real layers
// stacked (body + head + glasses), so every card shows exactly what the companion will look like.
import { CHARACTERS, CATEGORIES, OUTFITS, EXPRESSIONS, GLASSES, HEADWEAR, OUTFIT_COLORS, HIJAB_COLORS, SKIN_TONES, GESTURES } from "./catalog.js?v=10";

const A = () => window.RafikAvatar;
// the companion's name follows the character: she is Rafika, he is Rafik (English text is the translation key)
const her = ch => ch === "female";
const panel = document.getElementById("avPanel");
const T = s => (typeof window.tr === "function" ? window.tr(s) : s);
const TABS = ["clothes", "accessories", "colors", "expressions", "actions"];
let tab = (() => { try { const t = sessionStorage.getItem("rafik_av_tab"); return TABS.includes(t) ? t : "clothes"; } catch (e) { return "clothes"; } })();
const closed = new Set();

// a picture of the companion: body + head (+ glasses), cropped to the bust or the face
function stack(ch, look, { head = "smile", crop = "bust" } = {}) {
  const box = h("span", { class: "av-stack " + crop, "data-char": ch });
  const av = A(); if (!av) return box;
  av.layers(look, ch, head).then(({ body, head: hd }) => {
    box.append(h("img", { src: body, alt: "", loading: "lazy" }), h("img", { src: hd, alt: "", loading: "lazy" }));
    if (look.glasses && look.glasses !== "none") box.insertAdjacentHTML("beforeend", av.glassesMarkup(ch, look.glasses));
  }).catch(() => { });
  return box;
}
function card(label, on, click, pic) {
  return h("button", { class: "av-card", type: "button", "aria-pressed": on ? "true" : "false", onclick: click }, pic, h("span", { class: "av-card-t" }, label));
}
function section(id, icon, title, ...kids) {
  const isClosed = closed.has(id);
  const head = h("button", { class: "av-sec-h", type: "button", "aria-expanded": isClosed ? "false" : "true", onclick: () => { isClosed ? closed.delete(id) : closed.add(id); render(); } },
    h("span", { class: "av-sec-ic", "aria-hidden": "true" }, icon), h("span", { class: "av-sec-t" }, title), h("span", { class: "av-chev", "aria-hidden": "true" }, "⌃"));
  return h("section", { class: "av-sec" + (isClosed ? " closed" : "") }, head, isClosed ? null : h("div", { class: "av-sec-b" }, ...kids));
}
function swatches(list, current, pick, swatchOf = c => c.swatch || c.color || "linear-gradient(135deg,#fff 0 50%,#d8ccb8 50%)") {
  return h("div", { class: "av-swatches" }, ...list.map(c => h("button", { class: "av-sw", type: "button", "aria-pressed": current === c.id ? "true" : "false", "aria-label": c.label, onclick: () => pick(c.id) },
    h("i", { style: `background:${swatchOf(c)}` }), c.label)));
}

function clothesTab(av) {
  const { ch, look } = av.shown;
  return CATEGORIES.map(cat => section("cat-" + cat.id, cat.icon, cat.label,
    h("div", { class: "av-cards" }, ...OUTFITS[ch].filter(o => o.cat === cat.id).map(o =>
      card(o.label, look.outfit === o.id, () => av.setDraft({ outfit: o.id, outfitColor: "original" }), stack(ch, Object.assign({}, look, { outfit: o.id, outfitColor: "original" })))))));
}
function accessoriesTab(av) {
  const { ch, look } = av.shown, out = [];
  if (ch === "female") out.push(section("hijab", "🧕", "Hijab", h("div", { class: "av-cards" }, ...HEADWEAR.map(w =>
    card(w.label, look.headwear === w.id, () => av.setDraft({ headwear: w.id }), stack(ch, Object.assign({}, look, { headwear: w.id }), { crop: "face" }))))));
  out.push(section("glasses", "👓", "Glasses", h("div", { class: "av-cards" }, ...GLASSES.map(g =>
    card(g.label, look.glasses === g.id, () => av.setDraft({ glasses: g.id }), stack(ch, Object.assign({}, look, { glasses: g.id }), { crop: "face" }))))));
  return out;
}
function colorsTab(av) {
  const { ch, look } = av.shown, out = [section("ocol", "🎨", "Outfit colour", swatches(OUTFIT_COLORS, look.outfitColor, id => av.setDraft({ outfitColor: id })))];
  if (ch === "female" && look.headwear === "hijab") out.push(section("hcol", "🧕", "Hijab colour", swatches(HIJAB_COLORS, look.hijab, id => av.setDraft({ hijab: id }))));
  out.push(section("skin", "✋", "Skin tone", swatches(SKIN_TONES, look.skin, id => av.setDraft({ skin: id }))));
  return out;
}
function expressionsTab(av) {
  const { ch, look } = av.shown;
  return [section("expr", "😊", "Expressions", h("div", { class: "av-cards" }, ...EXPRESSIONS.map(e =>
    card(e.label, false, ev => { av.showExpression(e.id, 4); const b = ev.currentTarget; b.classList.add("on"); setTimeout(() => b.classList.remove("on"), 4000); }, stack(ch, look, { head: e.head, crop: "face" }))))),
  h("p", { class: "muted av-note" }, her(ch) ? "Tap an expression to see it on Rafika." : "Tap an expression to see it on Rafik.")];
}
export function gestureGrid(after) {
  const av = A(); if (!av) return null;
  const grid = h("div", { class: "av-gestures" });
  for (const g of GESTURES) {
    const b = h("button", { class: "av-gesture", type: "button", onclick: () => {
      const d = av.play(g.id);
      if (!d) { window.toast && toast(her(av.shown.ch) ? "Rafika stays calm during this call" : "Rafik stays calm during this call"); return; }
      b.classList.add("on"); setTimeout(() => b.classList.remove("on"), d * 1000);
      after && after(g.id);
    } }, h("span", { "aria-hidden": "true" }, g.emoji), g.label);
    grid.append(b);
  }
  return grid;
}
function actionsTab(av) {
  const ch = av.shown.ch;
  const say = h("button", { class: "btn ghost av-say", type: "button", onclick: () => { if (!(window.rafikPreviewVoice && window.rafikPreviewVoice(ch))) window.toast && toast("Finish the call first"); } },
    h("span", { "aria-hidden": "true", style: "font-size:20px" }, "🗣️"), her(ch) ? "Hear Rafika say hello" : "Hear Rafik say hello");
  return [section("actions", "👋", "Tap an action", gestureGrid()), say];
}
const RENDER = { clothes: clothesTab, accessories: accessoriesTab, colors: colorsTab, expressions: expressionsTab, actions: actionsTab };

function renderChars(av) {
  const box = document.getElementById("avChars"); if (!box) return;
  box.innerHTML = "";
  for (const c of Object.values(CHARACTERS)) {
    const look = (av.draft || av.prefs).looks[c.id];
    // Rafika comes twice, without and with the hijab: the choice is right there, next to the characters
    const kinds = c.id === "female" ? HEADWEAR.map(w => ({ w: w.id, label: w.id === "hijab" ? "Female, hijab" : c.label })) : [{ label: c.label }];
    for (const k of kinds) {
      const on = av.character === c.id && (!k.w || look.headwear === k.w);
      box.append(h("button", { class: "av-char", type: "button", "aria-pressed": on ? "true" : "false",
        onclick: () => { av.setDraftCharacter(c.id); if (k.w) av.setDraft({ headwear: k.w }); } },
        stack(c.id, k.w ? Object.assign({}, look, { headwear: k.w }) : look, { crop: "face" }), k.label));
    }
  }
}
function render() {
  if (!panel) return;
  const av = A();
  for (const b of document.querySelectorAll("[data-tab-av]")) b.setAttribute("aria-selected", b.dataset.tabAv === tab ? "true" : "false");
  document.querySelector(".av-studio-stage")?.classList.toggle("zoom", ["accessories", "expressions"].includes(tab));
  const keep = panel.scrollTop;
  panel.innerHTML = "";
  if (!av) { panel.append(h("p", { class: "muted" }, "Rafik's pictures could not load. Your choices are saved and the call works as usual.")); return; }
  renderChars(av);
  panel.append(...RENDER[tab](av));
  panel.setAttribute("aria-labelledby", "avTab-" + tab);
  panel.scrollTop = keep;
  const apply = document.getElementById("avApply"), reset = document.getElementById("avReset");
  if (apply) apply.disabled = !av.dirty;
  if (reset) reset.disabled = !av.dirty;
}

for (const b of document.querySelectorAll("[data-tab-av]")) b.addEventListener("click", () => {
  tab = b.dataset.tabAv; try { sessionStorage.setItem("rafik_av_tab", tab); } catch (e) { }
  panel.scrollTop = 0; render();
});
document.getElementById("avApply")?.addEventListener("click", () => {
  A()?.applyDraft();
  window.toast && toast(her(A()?.persona()) ? "Saved. Rafika looks great!" : "Saved. Rafik looks great!");
});
document.getElementById("avReset")?.addEventListener("click", () => A()?.resetDraft());
// leaving with changes not applied: ask, in large clear buttons
document.getElementById("avBack")?.addEventListener("click", () => {
  const av = A();
  if (!av || !av.dirty || typeof sheet !== "function") { go("home"); return; }
  sheet(h("div", {}, h("h2", {}, "Keep your changes?"),
    h("button", { class: "btn primary", onclick: () => { av.applyDraft(); closeSheet(); go("home"); } }, "Apply changes"),
    h("button", { class: "btn ghost", style: "margin-top:10px", onclick: () => { av.cancelEdit(); closeSheet(); go("home"); } }, "Leave without saving")));
});
addEventListener("rafik-avatar", e => {
  const t = e.detail && e.detail.type;
  if (t === "view" && e.detail.view === "avatar") { A()?.beginEdit(); }
  if (["draft", "change", "ready", "unavailable"].includes(t)) { cancelAnimationFrame(render._p); render._p = requestAnimationFrame(render); }
});
window.RafikStudio = { gestureGrid, render };
render();
