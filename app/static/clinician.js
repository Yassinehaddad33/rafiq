// Shared dashboard. Doctor: linked patients, timeline and daily bilan, plan entry and confirmation,
// conversations, access log. Patient: the same timeline, bilan and conversations about themself, read-only.
let ME = null, PATIENTS = [], CUR = null, TAB = "summary", DAYS = 1, FOCUS_CALL = null;
const COND = { t2d: "Type 2 diabetes", steroid_taper: "Corticosteroid taper", general: "Everyday care" };
const condText = p => (p.plan?.problems?.length ? p.plan.problems : (p.plan?.conditions || p.conditions || []).map(c => COND[c] || c)).join(", ");
statusBadges($("#badges"));

async function init() {
  ME = await api("/api/me");
  $("#who").textContent = "· " + ME.name;
  $("#signout").onclick = signOut;
  $("#reset").classList.toggle("hidden", ME.id !== "clin_demo");
  if (ME.role === "patient") {
    document.title = "Rafik, my dashboard";
    $("#role").textContent = "My dashboard, shared with my doctor";
    $("#codeBadge").classList.add("hidden");
    $("#aside").innerHTML = "";
    $("#aside").append(h("a", { class: "pt", href: "/patient", style: "text-decoration:none;color:inherit" }, "← Back to Rafik"),
      h("p", { class: "small muted" }, "This is what your doctor sees. Only the doctors you linked in Settings can open it, and every visit is in the access log."));
    for (const b of $$('.tabs [data-tab="plan"]')) b.classList.add("hidden");
    return select(ME.id);
  }
  const { invite_code } = await api("/api/links");
  $("#code").textContent = invite_code;
  await loadPatients();
  if (!PATIENTS.length) {
    $("section").innerHTML = "";
    $("section").append(h("div", { class: "card" }, h("h2", {}, "No patients yet"),
      h("p", {}, "Give your patients this code. They type it when they create their account, or later in Rafik's settings:"),
      h("p", { style: "font-size:34px;font-weight:700;letter-spacing:4px;margin:6px 0" }, invite_code),
      h("p", { class: "small muted" }, "Once a patient links with you, their dashboard, daily bilan and conversations with Rafik appear here.")));
    return;
  }
  select(params.get("patient") || (PATIENTS.find(p => p.id === "pat_amira") || PATIENTS[0])?.id);
}
async function loadPatients() {
  PATIENTS = await api("/api/patients");
  const el = $("#patients"); el.innerHTML = "";
  for (const p of PATIENTS) el.append(h("button", { class: "pt" + (CUR && CUR.id === p.id ? " active" : ""), onclick: () => select(p.id) },
    h("div", { style: "font-weight:700" }, p.display_name, p.fictional ? h("span", { class: "muted small" }, " (fictional)") : null),
    h("div", { class: "small muted" }, [p.age, p.city, condText(p)].filter(Boolean).join(" · ")),
    h("div", { class: "small" }, p.plan_status === "confirmed" ? "✓ plan confirmed" : p.plan_status === "unconfirmed" ? "! plan awaiting your confirmation" : "no plan")));
}
async function select(id) {
  CUR = await api(`/api/patients/${id}`);
  for (const b of $$("#patients .pt")) b.classList.toggle("active", b.textContent.startsWith(CUR.display_name));
  show(TAB);
}
for (const b of $$(".tabs button")) b.onclick = () => show(b.dataset.tab);
function show(tab) {
  TAB = tab;
  for (const b of $$(".tabs button")) b.classList.toggle("active", b.dataset.tab === tab);
  for (const t of ["summary", "brief", "labs", "plan", "calls", "audit"]) $("#tab-" + t).classList.toggle("hidden", t !== tab);
  ({ summary: renderSummary, brief: renderBrief, labs: renderLabs, plan: renderPlan, calls: renderCalls, audit: renderAudit })[tab]();
}
$("#reset").onclick = async () => { await api("/api/demo/reset", { method: "POST" }); await loadPatients(); select(CUR.id); };

// ---------------- timeline ----------------
async function renderLabs() {
  const el = $("#tab-labs"); el.innerHTML = "<p class='muted'>Loading…</p>";
  const events = await api(`/api/patients/${CUR.id}/events?days=36500&kind=note`);
  const reports = events.filter(e => e.data?.kind === "lab_report").sort((a, b) => b.ts.localeCompare(a.ts));
  el.innerHTML = "";
  el.append(h("div", { class: "card" }, h("h2", {}, `Lab reports · ${CUR.display_name}`),
    reports.length ? h("p", { class: "small muted" }, `${reports.length} uploaded report${reports.length === 1 ? "" : "s"}. Select one to see all extracted results.`) : h("p", { class: "muted" }, "No lab reports have been uploaded yet.")));
  for (const report of reports) {
    const d = report.data || {}, vals = d.values || [];
    const title = vals.length
      ? `${vals.slice(0, 2).map(v => v.name).join(", ")}${vals.length > 2 ? ` + ${vals.length - 2} more` : ""}`
      : "Lab report";
    const detail = h("div", { class: "small", style: "margin-top:10px" },
      d.report_date || d.laboratory || d.patient_name ? h("p", { class: "muted" }, [d.report_date && `Report date: ${d.report_date}`, d.laboratory && `Laboratory: ${d.laboratory}`, d.patient_name && `Patient: ${d.patient_name}`].filter(Boolean).join(" · ")) : null,
      vals.length ? h("div", {}, ...vals.map(v => h("div", { class: "medcard" },
        h("div", { class: "row" }, h("b", {}, v.name), h("span", { class: "badge" }, `${v.value} ${v.unit}`), v.reference_range ? h("span", { class: "muted" }, `Printed reference range: ${v.reference_range}`) : null),
        h("p", { style: "margin:6px 0" }, v.text || "No description was recorded for this result."),
        v.rule_ids?.length ? ruleChips(v.rule_ids) : null))) : h("p", {}, d.text || "No extracted results were saved for this report."),
      d.simulated ? h("p", { class: "badge sim" }, "Demo or simulated extraction") : null);
    el.append(h("details", { class: "card" }, h("summary", { style: "cursor:pointer" }, h("b", {}, title), ` · ${fmtTime(report.ts)}`), detail));
  }
}

async function renderSummary() {
  const el = $("#tab-summary"); el.innerHTML = "<p class='muted'>Loading…</p>";
  const S = await api(`/api/patients/${CUR.id}/summary?days=${DAYS}`);
  el.innerHTML = "";
  const period = DAYS === 1 ? "today" : `the last ${DAYS} days`;
  el.append(h("div", { class: "noprint", role: "group", "aria-label": "Period", style: "display:flex;gap:8px;margin-bottom:12px" },
    ...[[1, "Today's bilan"], [7, "7 days"], [14, "14 days"]].map(([d, l]) => h("button", { class: DAYS === d ? "primary" : "", "aria-pressed": String(DAYS === d), onclick: () => { DAYS = d; renderSummary(); } }, l))));
  const head = h("div", { class: "card" },
    h("div", { class: "row" },
      h("div", { style: "flex:1" }, h("h2", { style: "margin:0" }, `${S.patient.name}, ${S.patient.age}, ${S.patient.city}`),
        h("div", { class: "muted small" }, `${DAYS === 1 ? fmtDay(S.period.end) : fmtDay(S.period.start) + " to " + fmtDay(S.period.end)} · ${condText(CUR) || "no plan yet"} · plan ${S.patient.plan_status}${S.patient.confirmed_by ? " by " + S.patient.confirmed_by : ""}`)),
      S.data_note.simulated_events ? h("span", { class: "badge sim", title: "Synthetic demo history" }, `${S.data_note.simulated_events} of ${S.data_note.events} entries simulated`) : null,
      h("button", { class: "noprint", onclick: () => print() }, "🖨 Print / save as PDF")),
    h("p", { class: "small muted", style: "margin:8px 0 0" }, S.data_note.text));
  const hl = h("div", { class: "card" }, h("h2", {}, `What changed ${period}`),
    S.highlights.length ? h("ul", { style: "margin:0;padding-left:20px" }, ...S.highlights.map(x => h("li", { style: "margin:3px 0" }, x))) : h("p", { class: "muted" }, "Nothing notable."),
    h("p", { class: "small muted", style: "margin-bottom:0" }, "Highlights are computed from the logged entries with fixed rules; no AI writes this summary."));
  const adh = Object.values(S.adherence);
  const kpis = h("div", { class: "kpis", style: "margin-bottom:16px" },
    ...adh.map(a => h("div", { class: "kpi" }, h("div", { class: "v" }, a.rate == null ? "–" : a.rate + "%"), h("div", { class: "l" }, `${a.name}: doses confirmed taken (${a.taken}/${a.logged})`))),
    h("div", { class: "kpi" }, h("div", { class: "v" }, S.flags.length), h("div", { class: "l" }, "safety flags")),
    S.injections.count ? h("div", { class: "kpi" }, h("div", { class: "v" }, S.injections.same_site_repeats), h("div", { class: "l" }, "same injection site twice in a row")) : null);
  const flags = h("div", { class: "card" }, h("h2", {}, "Safety flags"),
    ...(S.flags.length ? S.flags.map(f => h("div", { class: "flag " + (f.severity === "clinician" ? "clinician" : "") },
      h("div", { class: "row" }, severityTag(f.severity), h("b", {}, f.label), h("span", { class: "muted small" }, fmtTime(f.ts)), f.simulated ? h("span", { class: "badge sim" }, "simulated") : null),
      f.utterance ? h("div", { class: "small", style: "margin-top:4px" }, `Patient said: "${f.utterance}"`) : null,
      h("div", { class: "small muted" }, f.script ? `RAFIK gave the fixed "${f.script}" script · ` : "", f.layer ? `detected by ${f.layer === "rules" ? "phrase rules" : "AI safety screen"} ` : "", ruleChips(f.rule_ids))))
      : [h("p", { class: "muted" }, "No flags.")]));
  const doses = h("div", { class: "card" }, h("h2", {}, "Doses, day by day"), h("div", { id: "doseGrid" }));
  const sym = h("div", { class: "card" }, h("h2", {}, "Patient-reported symptoms (0–10)"), h("div", { id: "symChart" }),
    h("p", { class: "small muted" }, "Daily average of check-in answers. Higher is worse for fatigue and pain, better for mood and sleep. Lived experience, not a measure of disease activity."));
  el.append(head, hl, kpis, flags, doses, sym);
  doseGrid($("#doseGrid"), S.period.days, S.adherence);
  const symColors = { fatigue: "var(--s1)", pain: "var(--s2)", mood: "var(--s3)", sleep: "var(--s4)" };
  const names = { fatigue: "Fatigue", pain: "Pain/stiffness", mood: "Mood", sleep: "Sleep" };
  const series = Object.entries(S.symptoms).filter(([, v]) => v.some(x => x != null)).map(([k, v]) => ({ name: names[k], color: getComputedStyle(document.documentElement).getPropertyValue(symColors[k].slice(4, -1)).trim(), values: v }));
  lineChart($("#symChart"), { x: S.period.days.map(d => new Date(d + "T12:00:00").getTime()), series, xFormat: v => fmtDay(new Date(+v).toISOString().slice(0, 10)), points: true });
  if (S.glucose.length) {
    const g = h("div", { class: "card" }, h("h2", {}, "Blood sugar readings (mg/dL)"), h("div", { id: "gluChart" }),
      h("p", { class: "small muted" }, "Dashed lines: 70 mg/dL (level 1 hypoglycaemia, ADA 2026) and the alert level you set. ", ruleChips(["GLU-HYPO-L1", "GLU-HIGH-ALERT"])));
    el.append(g);
    const xs = S.glucose.map(r => new Date(r.ts).getTime());
    const high = CUR.plan?.glucose?.high_alert_mg_dl;
    lineChart($("#gluChart"), { x: xs, series: [{ name: "Glucose", color: "#257de0", values: S.glucose.map(r => r.mg_dl), notes: S.glucose.map(r => r.context || ""), points: true, pointColor: v => v < 70 ? "#dc3c3d" : "#257de0" }],
      yMin: 40, yMax: Math.max(320, ...S.glucose.map(r => r.mg_dl)) + 10, yTicks: [70, 140, 200, 300], refLines: [{ y: 70, label: "70 low" }].concat(high ? [{ y: high, label: `${high} alert`, color: "#f18a59" }] : []),
      unit: "", xTickFormat: v => new Date(+v).toLocaleDateString([], { day: "numeric", month: "short" }), xFormat: v => new Date(+v).toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) });
  }
  const meals = h("div", { class: "card" }, h("h2", {}, "Meals checked against the prescribed targets"),
    S.meals.length ? h("table", {}, h("tr", {}, h("th", {}, "When"), h("th", {}, "Foods"), h("th", {}, "Carbs g"), h("th", {}, "Sodium mg"), h("th", {}, "Protein g"), h("th", {}, "Above target")),
      ...S.meals.slice().reverse().map(m => h("tr", {}, h("td", {}, fmtTime(m.ts), m.simulated ? h("div", {}, h("span", { class: "badge sim" }, "simulated")) : null, m.corrected ? h("div", { class: "small muted" }, "corrected by patient") : null),
        h("td", {}, m.items.join(", ")), h("td", {}, Math.round(m.totals?.carbs_g ?? 0)), h("td", {}, Math.round(m.totals?.sodium_mg ?? 0)), h("td", {}, Math.round(m.totals?.protein_g ?? 0)),
        h("td", {}, ...m.over.map(f => h("div", { class: "small" }, f.message, " ", ruleChips([f.rule_id])))))))
      : h("p", { class: "muted" }, "No meals logged."),
    h("p", { class: "small muted" }, `Targets: ${CUR.plan?.diet?.carbs_g_per_meal ? CUR.plan.diet.carbs_g_per_meal + " g carbohydrates per meal · " : ""}${CUR.plan?.diet?.sodium_mg_per_day ? CUR.plan.diet.sodium_mg_per_day + " mg sodium per day · " : ""}${CUR.plan?.diet?.protein_g_per_day ? CUR.plan.diet.protein_g_per_day + " g protein per day" : ""}. Nutrient values come from the RAFIK food table, not from the AI.`));
  const qs = h("div", { class: "card" }, h("h2", {}, "Questions the patient wants to ask you"),
    S.questions.length ? h("ul", {}, ...S.questions.map(q => h("li", {}, `"${q.text}" `, h("span", { class: "muted small" }, fmtDay(q.day))))) : h("p", { class: "muted" }, "None."));
  const notes = h("div", { class: "card" }, h("h2", {}, "In the patient's words"),
    S.symptom_notes.length ? h("ul", {}, ...S.symptom_notes.slice().reverse().map(n => h("li", {}, `"${n.notes}" `, h("span", { class: "muted small" }, fmtDay(n.day))))) : h("p", { class: "muted" }, "No notes."));
  const diet = CUR.plan?.diet || {};
  if (S.meals.length || diet.carbs_g_per_meal || diet.sodium_mg_per_day || diet.protein_g_per_day) el.append(meals);
  el.append(h("div", { class: "grid2" }, qs, notes));
  if (S.injections.count) el.append(h("div", { class: "card" }, h("h2", {}, "Insulin injection sites"),
    h("p", {}, Object.entries(S.injections.sites).map(([k, v]) => `${k}: ${v}`).join(" · ")),
    S.injections.repeats.length ? h("p", { class: "small" }, "Same site twice in a row on: " + S.injections.repeats.map(r => `${fmtDay(r.day)} (${r.site})`).join(", "), " ", ruleChips(["INJ-ROT-01"])) : null));
}

// ---------------- visit brief ----------------
// One printable page for the next appointment. Every line is a logged entry (fixed wording, no AI) and links to
// the conversation it came from, so the doctor can check it in one click.
const BRIEF_DAYS = 30;
const MISS_LABEL = { not_taken: "not taken", no_answer: "reminder not answered", unconfirmed: "not confirmed", unclear: "answer unclear", unknown_stage: "no prescribed stage" };
function srcLink(cid) {
  return cid ? h("button", { class: "chip", type: "button", title: "Open the conversation this comes from", onclick: () => { FOCUS_CALL = cid; show("calls"); } }, "↗ conversation")
    : null;   // entered in the app or seeded: nothing to open
}
async function renderBrief() {
  const el = $("#tab-brief"); el.innerHTML = "<p class='muted'>Loading…</p>";
  const S = await api(`/api/patients/${CUR.id}/summary?days=${BRIEF_DAYS}`);
  el.innerHTML = "";
  const appt = (CUR.plan?.appointments || []).filter(a => a.date >= S.period.end).sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time))[0];
  const flags = S.flags.slice(0, 8);
  const missed = Object.values(S.adherence).map(a => ({ ...a, miss: a.missed.filter(m => m.status !== "later") })).filter(a => a.miss.length);
  const card = (title, ...kids) => h("div", { class: "card" }, h("h2", {}, title), ...kids);
  el.append(
    h("div", { class: "card" },
      h("div", { class: "row" },
        h("div", { style: "flex:1" }, h("h2", { style: "margin:0" }, `Visit brief: ${S.patient.name}${S.patient.age ? ", " + S.patient.age : ""}`),
          h("div", { class: "muted small" }, `${fmtDay(S.period.start)} to ${fmtDay(S.period.end)} (${BRIEF_DAYS} days) · ${condText(CUR) || "no plan yet"} · plan ${S.patient.plan_status}${S.patient.confirmed_by ? " by " + S.patient.confirmed_by : ""}`),
          appt ? h("div", { class: "small", style: "margin-top:4px" }, `Next appointment: ${fmtDay(appt.date)} ${appt.time || ""} · ${appt.what || ""} ${appt.with ? "with " + appt.with : ""}`) : null),
        S.data_note.simulated_events ? h("span", { class: "badge sim" }, `${S.data_note.simulated_events} of ${S.data_note.events} entries simulated`) : null,
        h("button", { class: "noprint", onclick: () => print() }, "🖨 Print / save as PDF")),
      h("p", { class: "small muted", style: "margin:8px 0 0" }, "Built from the logged entries with fixed rules; no AI writes this page. Patient-reported, not a diagnosis. Each line links to the conversation it came from.")),
    card("Flagged changes",
      S.highlights.length ? h("ul", { style: "margin:0 0 8px;padding-left:20px" }, ...S.highlights.map(x => h("li", {}, x))) : h("p", { class: "muted" }, "Nothing notable in this period."),
      ...flags.map(f => h("div", { class: "flag " + (f.severity === "clinician" ? "clinician" : "") },
        h("div", { class: "row" }, severityTag(f.severity), h("b", {}, f.label), h("span", { class: "muted small" }, fmtTime(f.ts)), f.simulated ? h("span", { class: "badge sim" }, "simulated") : null),
        f.utterance ? h("div", { class: "small", style: "margin-top:4px" }, `Patient said: "${f.utterance}"`) : null,
        h("div", { class: "small muted" }, ruleChips(f.rule_ids), srcLink(f.call_id)))),
      S.flags.length > flags.length ? h("p", { class: "small muted" }, `${S.flags.length - flags.length} older flag(s) in the Bilan tab.`) : null),
    card("Missed doses",
      missed.length ? h("div", {}, ...missed.map(a => h("div", { style: "margin-bottom:8px" },
        h("b", {}, `${a.name}: ${a.miss.length} of ${a.logged} logged doses missed or unconfirmed`),
        h("ul", { class: "small", style: "margin:4px 0 0;padding-left:20px" }, ...a.miss.slice(-10).reverse().map(m => h("li", {}, `${fmtDay(m.day)}${m.slot ? " " + m.slot : ""}: ${MISS_LABEL[m.status] || m.status} `, srcLink(m.call_id)))),
        a.miss.length > 10 ? h("div", { class: "small muted" }, `and ${a.miss.length - 10} earlier`) : null)))
        : h("p", { class: "muted" }, "No missed doses logged.")),
    h("div", { class: "grid2" },
      card("In the patient's own words",
        S.quotes.length ? h("ul", { style: "padding-left:20px;margin:0" }, ...S.quotes.map(q => h("li", { style: "margin:4px 0" }, `"${q.text}" `,
          h("span", { class: "muted small" }, `${q.label}, ${fmtDay(q.day)} `), q.simulated ? h("span", { class: "badge sim" }, "simulated") : null, srcLink(q.call_id))))
          : h("p", { class: "muted" }, "Nothing recorded yet."),
        h("p", { class: "small muted" }, "Quoted as logged, never rewritten.")),
      card("Questions the patient wants to ask you",
        S.questions.length ? h("ul", { style: "padding-left:20px;margin:0" }, ...S.questions.map(q => h("li", { style: "margin:4px 0" }, `"${q.text}" `, h("span", { class: "muted small" }, fmtDay(q.day) + " "), srcLink(q.call_id))))
          : h("p", { class: "muted" }, "None."))));
}

// ---------------- plan ----------------
function field(label, input, cls = "") { return h("label", { class: "field " + cls }, label, input); }
function inp(val, attrs = {}) { return h("input", Object.assign({ value: val ?? "" }, attrs)); }
function stagesToText(st) { return (st || []).map(s => `${s.days}d ${s.dose} ${s.unit}`).join(", "); }
function textToStages(t) {
  return t.split(",").map(x => x.trim()).filter(Boolean).map(x => { const m = x.match(/^(\d+)\s*d(?:ays?)?\s+([\d.]+)\s*(\S+)$/i); return m ? { days: +m[1], dose: +m[2], unit: m[3] } : { days: 0, dose: "", unit: "", raw: x }; });
}
function renderPlan() {
  const el = $("#tab-plan"); el.innerHTML = "";
  const plan = JSON.parse(JSON.stringify(CUR.plan || { conditions: [], medications: [], diet: {}, glucose: {}, schedule: {} }));
  const status = h("div", { class: "card" }, h("div", { class: "row" },
    CUR.plan_status === "confirmed" ? h("span", { class: "status good" }, h("span", { class: "dot" }), `✓ Confirmed by ${CUR.confirmed_by} on ${fmtTime(CUR.confirmed_at)}`)
      : h("span", { class: "status warning" }, h("span", { class: "dot" }), `! Entered by ${CUR.plan_entered_by || "the patient"}, not confirmed`),
    h("span", { class: "spacer", style: "flex:1" }),
    CUR.plan_status !== "confirmed" && CUR.plan ? h("button", { class: "primary", onclick: async () => { await api(`/api/patients/${CUR.id}/plan/confirm`, { method: "POST" }); CUR = await api(`/api/patients/${CUR.id}`); loadPatients(); renderPlan(); } }, "Confirm this plan") : null),
    h("p", { class: "small muted", style: "margin-bottom:0" }, "Reminders repeat these values word for word. RAFIK never computes or changes a dose. Saving here confirms the plan in your name."));
  const conds = h("div", { class: "row" }, ...Object.entries(COND).map(([k, l]) => {
    const cb = h("input", { type: "checkbox" }); cb.checked = plan.conditions.includes(k);
    cb.onchange = () => { plan.conditions = plan.conditions.filter(c => c !== k).concat(cb.checked ? [k] : []); }; return h("label", {}, cb, " ", l);
  }));
  const general = h("div", { class: "card" }, h("h2", {}, "Patient and prescriber"),
    h("div", { class: "grid3" },
      field("Conditions", conds),
      field("Prescriber", inp(plan.prescriber, { oninput: e => plan.prescriber = e.target.value })),
      field("Health problems (comma separated)", inp((plan.problems || []).join(", "), { oninput: e => plan.problems = e.target.value.split(",").map(x => x.trim()).filter(Boolean) })),
      field("Call language", (() => { const s = h("select", {}, h("option", { value: "en" }, "English"), h("option", { value: "fr" }, "Français")); s.value = CUR.language || "en"; s.id = "lang"; return s; })()),
      field("Phone number for real calls (Twilio)", inp(CUR.phone, { id: "phone", placeholder: "+216…" }))));
  const medsWrap = h("div", {});
  const drawMeds = () => {
    medsWrap.innerHTML = "";
    plan.medications.forEach((m, i) => {
      const isTaper = !!m.taper;
      const tcb = h("input", { type: "checkbox" }); tcb.checked = isTaper;
      tcb.onchange = () => { if (tcb.checked) m.taper = { start_date: new Date().toISOString().slice(0, 10), stages: [] }; else delete m.taper; drawMeds(); };
      const icb = h("input", { type: "checkbox" }); icb.checked = !!m.is_insulin;
      icb.onchange = () => { m.is_insulin = icb.checked; m.route = icb.checked ? "injection" : m.route; drawMeds(); };
      medsWrap.append(h("div", { class: "medcard" }, h("div", { class: "fields" },
        field("Medicine", inp(m.name, { oninput: e => { m.name = e.target.value; if (!m.id) m.id = e.target.value.toLowerCase().replace(/\W+/g, "_"); } })),
        isTaper ? field("Dose", h("span", { class: "small muted", style: "padding:8px 0" }, "from taper stages")) : field("Dose", inp(m.dose, { type: "number", step: "any", oninput: e => m.dose = e.target.value === "" ? "" : +e.target.value })),
        isTaper ? h("div") : field("Unit", inp(m.unit, { placeholder: "mg, units, tablet", oninput: e => m.unit = e.target.value })),
        field("Times (HH:MM, comma separated)", inp((m.times || []).join(", "), { oninput: e => m.times = e.target.value.split(",").map(x => x.trim()).filter(Boolean) })),
        field("Instructions read on the call", inp(m.instructions, { oninput: e => m.instructions = e.target.value }), "wide"),
        field("If a dose is missed (your instruction)", inp(m.missed_dose_instruction, { oninput: e => m.missed_dose_instruction = e.target.value }), "wide"),
        h("label", { class: "small" }, icb, " Insulin (injection site rotation)"), h("label", { class: "small" }, tcb, " Taper with stages"),
        m.is_insulin ? field("Rotation sites in order (comma separated)", inp((m.injection_sites || []).join(", "), { oninput: e => m.injection_sites = e.target.value.split(",").map(x => x.trim()).filter(Boolean) }), "wide") : null,
        isTaper ? field("Taper start date", inp(m.taper.start_date, { type: "date", oninput: e => m.taper.start_date = e.target.value })) : null,
        isTaper ? field("Stages: days and dose, e.g. 7d 20 mg, 7d 15 mg", inp(stagesToText(m.taper.stages), { oninput: e => m.taper.stages = textToStages(e.target.value) }), "full") : null,
        h("div", { class: "full", style: "text-align:right" }, h("button", { type: "button", onclick: () => { plan.medications.splice(i, 1); drawMeds(); } }, "Remove medicine")))));
    });
    medsWrap.append(h("button", { type: "button", onclick: () => { plan.medications.push({ id: "med" + (plan.medications.length + 1), name: "", times: [], route: "oral" }); drawMeds(); } }, "+ Add a medicine"));
  };
  drawMeds();
  plan.diet = plan.diet || {}; plan.glucose = plan.glucose || {}; plan.schedule = plan.schedule || {};
  const num = (obj, k) => inp(obj[k], { type: "number", step: "any", oninput: e => obj[k] = e.target.value === "" ? null : +e.target.value });
  const mon = h("input", { type: "checkbox" }); mon.checked = !!plan.glucose.monitoring; mon.onchange = () => plan.glucose.monitoring = mon.checked;
  const diet = h("div", { class: "card" }, h("h2", {}, "Diet targets and glucose"),
    h("div", { class: "grid3" },
      field("Carbohydrates per meal (g)", num(plan.diet, "carbs_g_per_meal")), field("Sodium per day (mg)", num(plan.diet, "sodium_mg_per_day")), field("Protein per day (g)", num(plan.diet, "protein_g_per_day")),
      h("label", { class: "small" }, mon, " Patient measures blood sugar"), field("High alert level (mg/dL)", num(plan.glucose, "high_alert_mg_dl")),
      field("Lunch call time", inp(plan.schedule.lunch_time, { placeholder: "12:30", oninput: e => plan.schedule.lunch_time = e.target.value }))),
    field("Hypoglycaemia instruction (read word for word in the safety script)", h("textarea", { rows: 2, oninput: e => plan.glucose.hypo_action = e.target.value }, plan.glucose.hypo_action || "")),
    field("Check-in windows (HH:MM-HH:MM, comma separated)", inp((plan.schedule.checkin_windows || []).map(w => w.join("-")).join(", "), { oninput: e => plan.schedule.checkin_windows = e.target.value.split(",").map(x => x.trim().split("-").map(y => y.trim())).filter(w => w.length === 2 && w[0]) })));
  const errBox = h("div", { class: "hidden errors" });
  const save = h("div", { class: "card" }, errBox, h("div", { class: "row", style: "margin-top:8px" },
    h("button", { class: "primary big", onclick: async () => {
      errBox.classList.add("hidden");
      try {
        CUR = Object.assign(CUR, await api(`/api/patients/${CUR.id}/plan`, { method: "PUT", json: { plan, language: $("#lang").value, phone: $("#phone").value } }));
        CUR = await api(`/api/patients/${CUR.id}`); loadPatients(); renderPlan();
      } catch (e) {
        errBox.innerHTML = ""; errBox.classList.remove("hidden");
        errBox.append(h("b", {}, e.message), h("ul", {}, ...((e.data?.detail?.errors) || []).map(x => h("li", {}, x))));
      }
    } }, "Save and confirm plan")));
  const calls = h("div", { class: "card" }, h("h2", {}, "Start a call now (demo)"),
    h("p", { class: "small muted" }, "Rings the patient's app (or phone, if Twilio is set up). Optionally pretend it is another day, to show a taper stage change."),
    h("div", { class: "row" },
      h("select", { id: "callKind" }, h("option", { value: "pill" }, "Medicine reminder"), h("option", { value: "checkin" }, "Check-in"), h("option", { value: "lunch" }, "Lunchtime")),
      h("select", { id: "callMed" }, h("option", { value: "" }, "first medicine"), ...(CUR.plan?.medications || []).map(m => h("option", { value: m.id }, m.name))),
      h("input", { id: "callDate", type: "date", title: "Pretend date (optional)" }),
      h("select", { id: "callChannel" }, h("option", { value: "web" }, "In-app call"), h("option", { value: "phone" }, "Real phone call")),
      h("button", { class: "primary", onclick: async () => {
        try {
          const c = await api(`/api/patients/${CUR.id}/calls`, { method: "POST", json: { kind: $("#callKind").value, med_ids: $("#callMed").value ? [$("#callMed").value] : null, date: $("#callDate").value || null, channel: $("#callChannel").value } });
          $("#callMsg").textContent = `Calling ${CUR.display_name}… open the patient's app to answer.`;
        } catch (e) { $("#callMsg").textContent = e.message; }
      } }, "📞 Call")), h("div", { id: "callMsg", class: "small", style: "margin-top:6px" }));
  el.append(status, general, h("div", { class: "card" }, h("h2", {}, "Prescribed medicines"), medsWrap), diet, save, calls);
}

// ---------------- calls ----------------
async function renderCalls() {
  const el = $("#tab-calls"); el.innerHTML = "";
  const calls = await api(`/api/patients/${CUR.id}/calls`);
  if (!calls.length) { el.append(h("div", { class: "card" }, h("p", { class: "muted" }, ME.role === "patient" ? "No conversations yet. Talk to Rafik from the home screen." : "No conversations yet. Start one from the Prescribed plan tab or the patient's app."))); return; }
  const focus = FOCUS_CALL; FOCUS_CALL = null;
  if (focus && !calls.some(c => c.id === focus)) { try { calls.unshift(await api(`/api/calls/${focus}`)); } catch (e) { /* gone */ } }
  for (const c of calls) {
    const esc = c.state?.escalated;
    el.append(h("details", { class: "card", id: "call-" + c.id, open: c.id === focus ? "" : null },
      h("summary", { style: "cursor:pointer" }, h("b", {}, { pill: "Medicine reminder", checkin: "Check-in", lunch: "Lunchtime" }[c.kind]), ` · ${fmtTime(c.created_at)} · ${c.status}${c.transcript?.length ? ` · ${c.transcript.length} messages` : ""}`, esc ? h("span", { style: "margin-left:8px" }, ruleChips([esc])) : null),
      h("div", { class: "transcript small", style: "margin-top:8px" }, ...(c.transcript || []).map(t => h("div", { class: t.who === "rafik" ? "r" : "" }, h("b", {}, t.who === "rafik" ? "Rafik: " : CUR.display_name + ": "), t.text)))));
  }
  const target = focus && document.getElementById("call-" + focus);
  if (target) { target.scrollIntoView({ block: "start" }); target.querySelector("summary").focus(); }
}

// ---------------- audit ----------------
async function renderAudit() {
  const el = $("#tab-audit"); el.innerHTML = "";
  const rows = await api(`/api/patients/${CUR.id}/audit`);
  el.append(h("div", { class: "card" }, h("h2", {}, "Who accessed this record"),
    h("p", { class: "small muted" }, "Every read and change of the record is logged (Law No. 2004-63: access limited to the patient and their care team)."),
    h("table", {}, h("tr", {}, h("th", {}, "When"), h("th", {}, "Who"), h("th", {}, "Action")), ...rows.map(r => h("tr", {}, h("td", {}, fmtTime(r.ts)), h("td", {}, r.actor), h("td", {}, r.action))))));
}

init().catch(e => { document.querySelector("main").innerHTML = `<div class="card"><h2>Can't open the dashboard</h2><p>${e.message}. Open it from the <a href="/">start page</a>.</p></div>`; });
