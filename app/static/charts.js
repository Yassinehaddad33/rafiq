// Small dependency-free SVG charts for the clinician timeline.
// Follows the project's chart rules: thin 2px lines, one y-axis, legend for 2+ series,
// direct end labels (<=4 series), crosshair tooltip, and a table view.
const NS = "http://www.w3.org/2000/svg";
function s(tag, attrs = {}) { const el = document.createElementNS(NS, tag); for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, v); return el; }

function lineChart(container, { x, series, yMin = 0, yMax = 10, yTicks = [0, 5, 10], refLines = [], unit = "", xFormat = fmtDay, xTickFormat = null, height = 200, points = false }) {
  const tickFmt = xTickFormat || xFormat;
  container.innerHTML = "";
  const wrap = h("div", { class: "chart" });
  if (series.length > 1) wrap.append(h("div", { class: "legend" }, ...series.map(se => h("span", {}, h("i", { style: `background:${se.color}` }), se.name))));
  const W = 640, H = height, m = { l: 34, r: 92, t: 10, b: 24 };
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": series.map(x => x.name).join(", ") });
  const xs = x.map(v => +v), x0 = Math.min(...xs), x1 = Math.max(...xs);
  const X = v => m.l + ((+v - x0) / Math.max(1, x1 - x0)) * (W - m.l - m.r);
  const Y = v => m.t + (1 - (v - yMin) / (yMax - yMin)) * (H - m.t - m.b);
  for (const t of yTicks) {
    svg.append(s("line", { x1: m.l, x2: W - m.r, y1: Y(t), y2: Y(t), stroke: "#ece7de", "stroke-width": 1 }));
    const tx = s("text", { x: m.l - 6, y: Y(t) + 4, "text-anchor": "end", "font-size": 11, fill: "#5b6461" }); tx.textContent = t; svg.append(tx);
  }
  for (const r of refLines) {
    svg.append(s("line", { x1: m.l, x2: W - m.r, y1: Y(r.y), y2: Y(r.y), stroke: r.color || "#dc3c3d", "stroke-width": 1.5, "stroke-dasharray": "5 4" }));
    const tx = s("text", { x: W - m.r + 6, y: Y(r.y) + 4, "font-size": 11, fill: "#5b6461" }); tx.textContent = r.label; svg.append(tx);
  }
  const step = Math.max(1, Math.ceil(x.length / 7));
  const ticks = x.map((v, i) => i).filter(i => i % step === 0);
  for (const i of ticks) { const tx = s("text", { x: X(x[i]), y: H - 6, "text-anchor": "middle", "font-size": 11, fill: "#5b6461" }); tx.textContent = tickFmt(x[i]); svg.append(tx); }
  const labelYs = [];
  for (const se of series) {
    let d = "", pen = false;
    se.values.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? "L" : "M") + X(se.x ? se.x[i] : x[i]) + " " + Y(v); pen = true; });
    svg.append(s("path", { d, fill: "none", stroke: se.color, "stroke-width": 2, "stroke-linejoin": "round", "stroke-linecap": "round" }));
    if (points || se.points) se.values.forEach((v, i) => { if (v != null) svg.append(s("circle", { cx: X(se.x ? se.x[i] : x[i]), cy: Y(v), r: 4, fill: se.pointColor ? se.pointColor(v) : se.color, stroke: "#fff", "stroke-width": 2 })); });
    const lastI = se.values.map((v, i) => v != null ? i : -1).filter(i => i >= 0).pop();
    if (lastI != null && series.length <= 4) labelYs.push({ y: Y(se.values[lastI]), text: `${se.name} ${se.values[lastI]}${unit}` });
  }
  // direct end labels, spread so they never overlap
  labelYs.sort((a, b) => a.y - b.y);
  for (let i = 1; i < labelYs.length; i++) if (labelYs[i].y - labelYs[i - 1].y < 14) labelYs[i].y = labelYs[i - 1].y + 14;
  const overflow = labelYs.length ? labelYs[labelYs.length - 1].y - (H - m.b) : 0;
  if (overflow > 0) labelYs.forEach(l => l.y -= overflow);
  for (const l of labelYs) { const tx = s("text", { x: W - m.r + 6, y: l.y + 4, "font-size": 11.5, fill: "#1d2422" }); tx.textContent = l.text; svg.append(tx); }
  // crosshair + tooltip
  const cross = s("line", { y1: m.t, y2: H - m.b, stroke: "#9aa19e", "stroke-width": 1, visibility: "hidden" }); svg.append(cross);
  const hit = s("rect", { x: m.l, y: 0, width: W - m.l - m.r, height: H, fill: "transparent" }); svg.append(hit);
  const tip = h("div", { class: "tip" });
  const allX = [...new Set(series.flatMap(se => (se.x || x).map(Number)))].sort((a, b) => a - b);
  hit.addEventListener("mousemove", ev => {
    const pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY; const p = pt.matrixTransform(svg.getScreenCTM().inverse());
    let best = allX[0]; for (const v of allX) if (Math.abs(X(v) - p.x) < Math.abs(X(best) - p.x)) best = v;
    cross.setAttribute("x1", X(best)); cross.setAttribute("x2", X(best)); cross.setAttribute("visibility", "visible");
    const rows = series.map(se => { const xx = (se.x || x).map(Number); const i = xx.indexOf(best); return i >= 0 && se.values[i] != null ? `<div><span style="display:inline-block;width:10px;height:3px;background:${se.color};vertical-align:middle;margin-right:5px"></span>${se.name}: <b>${se.values[i]}${unit}</b>${se.notes && se.notes[i] ? " · " + se.notes[i] : ""}</div>` : ""; }).join("");
    tip.innerHTML = `<div class="muted">${xFormat(best)}</div>${rows || "<div class='muted'>no data</div>"}`;
    tip.style.display = "block";
    const r = wrap.getBoundingClientRect(); let left = ev.clientX - r.left + 12; if (left > r.width - 200) left -= 220;
    tip.style.left = left + "px"; tip.style.top = (ev.clientY - r.top - 10) + "px";
  });
  hit.addEventListener("mouseleave", () => { tip.style.display = "none"; cross.setAttribute("visibility", "hidden"); });
  wrap.append(svg, tip);
  // table view
  const tbl = h("table", { class: "hidden small" }, h("tr", {}, h("th", {}, "Date"), ...series.map(se => h("th", {}, se.name))),
    ...allX.map(v => h("tr", {}, h("td", {}, xFormat(v)), ...series.map(se => { const i = (se.x || x).map(Number).indexOf(v); return h("td", {}, i >= 0 && se.values[i] != null ? se.values[i] + unit : "–"); }))));
  const tg = h("button", { class: "chip noprint", type: "button", onclick: () => { tbl.classList.toggle("hidden"); tg.textContent = tbl.classList.contains("hidden") ? "show as table" : "hide table"; } }, "show as table");
  container.append(wrap, h("div", { style: "text-align:right" }, tg), tbl);
}

// Dose grid: one row per medicine slot, one cell per day. Status = color + glyph + tooltip.
const DOSE = { taken: ["#0aac23", "✓", "taken"], not_taken: ["#dc3c3d", "✕", "not taken"], no_answer: ["#f18a59", "–", "no answer"],
  unconfirmed: ["#f18a59", "?", "unconfirmed"], unclear: ["#f18a59", "?", "unclear"], later: ["#fbb315", "…", "later (no call-back answer)"], unknown_stage: ["#dc3c3d", "!", "no prescribed stage"] };
function doseGrid(container, days, adherence) {
  container.innerHTML = "";
  const grid = h("div", { class: "dosegrid", style: `grid-template-columns: 170px repeat(${days.length}, 1fr)` });
  grid.append(h("div", {}), ...days.map((d, i) => h("div", { class: "small muted", style: "text-align:center" }, i % 2 === 0 ? String(new Date(d + "T12:00:00").getDate()) : "")));
  for (const a of Object.values(adherence)) for (const slot of a.slots) {
    grid.append(h("div", { class: "lbl" }, `${a.name} ${slot}`));
    for (const d of days) {
      const st = a.grid[`${d}|${slot}`];
      const [c, g, l] = st ? (DOSE[st] || ["#9aa19e", "?", st]) : ["#efefef", "", "no record"];
      grid.append(h("div", { class: "cell", style: `background:${c};color:${st ? "#fff" : "#999"}`, title: `${a.name} ${slot}, ${fmtDay(d)}: ${l}` }, g));
    }
  }
  container.append(grid, h("div", { class: "legend", style: "margin-top:8px" },
    ...["taken", "not_taken", "no_answer", "later"].map(k => h("span", {}, h("span", { class: "cell", style: `display:inline-flex;width:16px;height:16px;border-radius:4px;background:${DOSE[k][0]};color:#fff;font-size:10px;align-items:center;justify-content:center;margin-right:4px` }, DOSE[k][1]), DOSE[k][2]))));
}
