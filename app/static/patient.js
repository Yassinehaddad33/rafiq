// Rafik mobile app (patient). Talks to the same API as before; every medical
// sentence still comes from the server's rules and fixed safety scripts.
let ME = null, P = null, FOODS = null, CALL = null, LANG = "ar", MUTED = false;
let AVATAR = "/static/img/rafik-avatar.jpg";   // replaced by a picture of the 3D companion once it is ready
const screen = $("#screen");

// ---------- the 3D companion (avatar/index.js) ----------
// Every call is optional: without WebGL, window.RafikAvatar is null and the photo face is used.
const AV = (method, ...args) => { const A = window.RafikAvatar; return A && typeof A[method] === "function" ? A[method](...args) : undefined; };
let PREVIEW_AS = null;   // "Say hello" in the studio speaks as the character shown there, even before it is applied
const persona = () => PREVIEW_AS || (window.RafikAvatar && window.RafikAvatar.persona()) || "male";
const companionName = () => persona() === "female" ? "Rafika" : "Rafik";   // she introduces herself as Rafika, he as Rafik
function avatarState() {   // what the companion's body shows: speaking > thinking > listening > idle
  AV("setState", speaking ? "speaking" : (BUSY || UPLOADING) ? "thinking" : (listening || MIC.timer) ? "listening" : "idle");
}
addEventListener("rafik-avatar", e => {
  const d = e.detail || {};
  if (d.type === "ready" || d.type === "restored") { document.body.classList.add("av-3d"); const u = $("#avUnavailable"); if (u) u.hidden = true; if (ME) AV("setUser", ME.id); if (CURRENT) AV("show", CURRENT); }
  if (d.type === "unavailable" || d.type === "lost") { document.body.classList.remove("av-3d"); const u = $("#avUnavailable"); if (u) u.hidden = false; }
  if (d.type === "portrait" && d.url) {
    AVATAR = d.url;
    for (const img of $$("img.avatar, #incoming .ringwrap img")) img.src = d.url;
  }
});

// ---------- small helpers ----------
function hydrateIcons(root = document) {
  for (const el of root.querySelectorAll("[data-icon]")) {
    if (el.dataset.done) continue;
    el.dataset.done = 1;
    el.prepend(icon(el.dataset.icon, +(el.dataset.size || 22), +(el.dataset.sw || 1.8)));
  }
}
function toast(msg) { const t = $("#toast"); t.textContent = tr(msg); t.classList.add("show"); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove("show"), 2600); }
function sheet(content) {
  const b = $("#sheetBody"); b.innerHTML = ""; b.append(content); hydrateIcons(b);
  $("#sheet").classList.add("show"); $("#sheetBg").classList.add("show"); syncBack();
}
function closeSheet() { $("#sheet").classList.remove("show"); $("#sheetBg").classList.remove("show"); syncBack(); }
$("#sheetBg").onclick = closeSheet;
function whyChip(id) { const b = h("span", { class: "why", title: "Why? See the rule and its source" }, id); b.onclick = e => explainRule(id, e); return b; }
async function explainRule(id, e) {
  e && e.stopPropagation();
  const r = (await loadRules())[id];
  $$(".pop").forEach(p => p.parentNode.removeChild(p));
  const pop = h("div", { class: "pop" }, h("b", {}, id), h("div", {}, r ? (r.rule || r.text || "") : ""), r && r.source_text ? h("div", { class: "muted", style: "margin-top:6px" }, "Source: " + r.source_text) : null);
  screen.append(pop); setTimeout(() => document.addEventListener("click", () => pop.parentNode && pop.parentNode.removeChild(pop), { once: true }), 0);
}
const fmtDate = d => new Date(d + "T12:00:00").toLocaleDateString(LOCALE(), { weekday: "short", day: "numeric", month: "short" });
// first appointment today or later (seeded demo dates go stale)
function nextAppt() {
  const t = new Date().toLocaleDateString("en-CA");
  return (P.plan?.appointments || []).filter(a => a.date >= t).sort((a, b) => (a.date + a.time).localeCompare(b.date + b.time))[0];
}
function relDay(d) {
  const today = new Date(); today.setHours(12, 0, 0, 0);
  const diff = Math.round((new Date(d + "T12:00:00") - today) / 86400000);
  return diff === 0 ? tr("Today") : diff === 1 ? tr("Tomorrow") : diff > 1 && diff < 7 ? new Date(d + "T12:00:00").toLocaleDateString(LOCALE(), { weekday: "long" }) : fmtDate(d);
}
const first = n => (n || "").split(" ")[0];

// ---------- navigation ----------
const TABS = ["home", "care", "reports", "family"];
let CURRENT = "";
function go(view) {
  for (const v of $$(".view")) v.classList.toggle("active", v.id === "v-" + view);
  CURRENT = view;
  AV("show", view);
  $("#nav").classList.toggle("hide", !TABS.includes(view));
  for (const b of $$("#nav button")) b.classList.toggle("on", b.dataset.tab === view);
  if (view === "care") renderCare();
  if (view === "reports") renderReports();
  if (view === "family") renderFamily();
  if (view === "meal") renderMeal();
  const sc = $("#v-" + view + " .scroll"); if (sc) sc.scrollTop = 0;
  syncBack();
}
for (const b of $$("#nav button")) b.onclick = () => go(b.dataset.tab);
document.addEventListener("click", e => { const g = e.target.closest("[data-go]"); if (g) go(g.dataset.go); });

// The phone's Back button closes the sheet, then the screen, then the app: one history entry per open layer.
let DEPTH = (history.state && history.state.depth) || 0, unwinding = false;
const inCall = () => !!CALL && !CALL.ended;
function layers() {
  const view = !CURRENT || CURRENT === "home" ? 0 : inCall() && !["talk", "med"].includes(CURRENT) ? 2 : 1;   // 2: e.g. the meal scan opened from a call
  return view + ($("#sheet").classList.contains("show") ? 1 : 0);
}
function syncBack() {
  if (unwinding) return;   // history.go() is asynchronous: popstate calls this again
  const n = layers();
  while (DEPTH < n) history.pushState({ depth: ++DEPTH }, "");
  if (DEPTH > n) { unwinding = true; history.go(n - DEPTH); }
}
function goBack() {
  if ($("#incoming").classList.contains("show")) return;   // a ringing call is only answered or declined with its buttons
  if ($("#sheet").classList.contains("show")) return closeSheet();
  if (CURRENT === "avatar" && window.RafikStudio) return $("#avBack").click();   // asks about changes not applied
  if (["talk", "med"].includes(CURRENT)) return hangup();   // same as the Back button on screen
  go(inCall() ? "talk" : "home");
}
addEventListener("popstate", e => {
  DEPTH = (e.state && e.state.depth) || 0;
  if (unwinding) unwinding = false;
  else if (DEPTH < layers()) goBack();
  syncBack();
});

// ---------- boot ----------
async function init() {
  hydrateIcons();
  translatePage();
  const tick = () => { const d = new Date(); $("#clock").textContent = d.getHours() + ":" + String(d.getMinutes()).padStart(2, "0"); };
  tick(); if (!init.started) setInterval(tick, 5000);
  init.started = true;   // init can run again after a failed start: don't stack timers
  const foods = api("/api/foods");   // in parallel with /api/me: one round trip less before the home screen shows
  foods.catch(() => { });
  ME = await api("/api/me");
  if (ME.role !== "patient") { location.href = "/dashboard"; return; }
  window.RAFIK_ME_ID = ME.id; AV("setUser", ME.id);   // the companion's look is remembered per person
  FOODS = (await foods).foods;
  await refresh();
  $("#brandList").innerHTML = "";
  for (const t of ["Talk naturally", "Get clear answers", "Stay on track", "Feel supported"])
    $("#brandList").append(h("li", {}, icon("checkCircle", 20), t));
  go("home");
  pollRinging();   // opened from "Rafik is calling you": show the call now, not at the next poll
  if (!P.consent_at) consentSheet();
  setInterval(pollRinging, 3000);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) pollRinging(); });   // opened from a notification: ring at once
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => { });
    navigator.serviceWorker.addEventListener("message", e => { if (e.data && e.data.ring) pollRinging(); });
  }
}
// A failed start (bad network, server restarting) shows a retry over the app instead of wiping the page,
// so the person never has to reload. Signed-out (401) is still handled by api() -> sign-in page.
function start() {
  init().catch(e => {
    const box = h("div", { class: "boot-fail", role: "alertdialog", "aria-live": "assertive" },
      h("h2", {}, "Can't open Rafik"), h("p", {}, (e && e.message) || "Something went wrong."),
      h("button", { class: "btn", onclick: () => { box.remove(); start(); } }, "Try again"),
      h("a", { href: "/" }, "Start page"));
    document.body.append(box); translatePage(box); box.querySelector("button").focus();
  });
}
async function refresh() {
  P = await api(`/api/patients/${ME.id}`);
  const picked = (() => { try { return localStorage.getItem("rafik_lang"); } catch (e) { return null; } })();
  if (picked && picked !== P.language && ["ar", "fr", "en"].includes(picked))   // a language picked on this phone (e.g. on the sign-in page) sticks: Rafik speaks it too
    { await api(`/api/patients/${ME.id}/prefs`, { method: "POST", json: { language: picked } }); P = await api(`/api/patients/${ME.id}`); }
  LANG = P.language || "ar";
  if (LANG !== UI) { setUiLang(LANG); translatePage(); }   // the interface follows the language Rafik speaks
  const hr = new Date().getHours();
  $("#greet1").textContent = tr("{g}, {name}!", { g: tr(hr < 12 ? "Good morning" : hr < 18 ? "Good afternoon" : "Good evening"), name: first(P.display_name) });
  $("#greet2").textContent = tr("How are you feeling today?");
  const next = nextDose();
  $("#tileMed").textContent = !P.today.length ? tr("Your doctor adds them") : next ? `${next.name} · ${next.time}` : tr("All done today");
  const appt = nextAppt();
  $("#tileAppt").textContent = appt ? `${relDay(appt.date)} · ${appt.time}` : tr("None planned");
}
function doseState(m, t) {
  const st = (P.today_doses || {})[`${m.id}|${t}`];
  if (st === "taken") return ["done", "Completed"];
  if (st === "later") return ["wait", "Reminder set"];
  if (st) return ["miss", st === "no_answer" ? "Call missed" : "Not taken"];
  const now = new Date(), [hh, mm] = t.split(":").map(Number);
  return (now.getHours() * 60 + now.getMinutes()) < hh * 60 + mm ? ["wait", "Upcoming"] : ["wait", "Not confirmed yet"];
}
// Answer a dose without a call. Tapping another answer corrects it (the last answer counts).
function doseActions(m, t) {
  const cur = (P.today_doses || {})[`${m.id}|${t}`];
  // short visible label; the full sentence (which contains it) is the spoken name
  const btn = (status, label, full, ic) => h("button", { class: "chip" + (cur === status ? " solid" : ""), "aria-pressed": String(cur === status), "aria-label": full, onclick: async () => {
    group.querySelectorAll("button").forEach(b => b.disabled = true);
    try {
      const r = await api(`/api/patients/${ME.id}/doses`, { method: "POST", json: { med_id: m.id, slot: t, status } });
      await refresh(); renderCare();
      if (r.missed_dose_instruction) sheet(h("div", {}, h("h2", {}, "Thank you for telling me"), h("p", {}, h("b", {}, "From your plan: "), r.missed_dose_instruction),
        h("button", { class: "btn primary", onclick: closeSheet }, icon("check"), "OK")));
      else toast(status === "taken" ? "Saved. Well done!" : P.consent_at ? "Rafik will call you back in about 15 minutes" : "Saved. Turn on calls in Settings to get a reminder");
    } catch (e) { toast(e.message || "Could not save. Please try again."); group.querySelectorAll("button").forEach(b => b.disabled = false); }
  } }, icon(ic, 16), label);
  const group = h("div", { class: "dose-acts", role: "group", "aria-label": `${m.name} ${t}` },
    btn("taken", "Took it", "I took it", "check"), btn("later", "Later", "Remind me later", "clock"), btn("not_taken", "Didn't take", "I didn't take it", "close"));
  return group;
}
// Last 7 days from /summary. Only recorded answers count: a dose with no record is "no record", never "missed".
async function adherenceStrip(card) {
  let S;
  try { S = await api(`/api/patients/${ME.id}/summary?days=7`); } catch (e) { card.append(h("div", { class: "muted" }, "Couldn't load your last 7 days.")); return; }
  const adh = Object.values(S.adherence), row = h("div", { class: "adh7", role: "list" });
  for (const d of S.period.days) {
    let due = 0, taken = 0, no = 0;
    for (const a of adh) for (const s of a.slots) { due++; const st = a.grid[`${d}|${s}`]; if (st === "taken") taken++; else if (st === "not_taken") no++; }
    const label = !taken && !no ? tr("No record") : tr("{a} of {b} taken", { a: taken, b: due }) + (no ? ", " + tr("{n} not taken", { n: no }) : "");
    const [cls, g] = due && taken === due ? ["done", "✓"] : no ? ["miss", "✕"] : taken ? ["part", `${taken}/${due}`] : ["none", "–"];
    const day = new Date(d + "T12:00:00").toLocaleDateString(LOCALE(), { weekday: "short" });
    row.append(h("div", { class: "adh-day " + cls, role: "listitem", title: label, "aria-label": `${fmtDate(d)}: ${label}` }, h("span", { "aria-hidden": "true" }, day), h("b", { "aria-hidden": "true" }, g)));
  }
  card.append(row, h("div", { class: "muted", style: "margin-top:8px" }, tr("✓ all taken · ✕ not taken · – no record")));
}
function nextDose() {
  const now = new Date(), cur = now.getHours() * 60 + now.getMinutes();
  const all = P.today.flatMap(m => m.times.map(t => ({ ...m, time: t, mins: +t.slice(0, 2) * 60 + +t.slice(3) })));
  return all.filter(x => x.mins >= cur).sort((a, b) => a.mins - b.mins)[0] || null;
}

// ---------- consent & settings ----------
function consentSheet() {
  sheet(h("div", {},
    h("h2", {}, tr(persona() === "female" ? "Hello {name}, I'm Rafika" : "Hello {name}, I'm Rafik", { name: first(P.display_name) })),
    h("p", {}, "I'll call you at your medicine times and a few times a day to see how you are. What you tell me, your meal photos and your readings are shared only with your care team, so they can see how your days really go."),
    h("p", {}, "I'm not a doctor and I never change your treatment. You can stop the calls at any time. Your data is protected under Tunisian Law No. 2004-63."),
    h("button", { class: "btn primary", onclick: async () => { await api(`/api/patients/${ME.id}/consent`, { method: "POST", json: { accepted: true } }); closeSheet(); await refresh(); toast("Thank you! Rafik is ready."); } }, icon("check"), "I agree, Rafik can call me")));
}
$("#openSettings").onclick = () => {
  const seg = h("div", { class: "seg" }, ...[["ar", "تونسي"], ["fr", "Français"], ["en", "English"]].map(([k, l]) => h("button", { class: LANG === k ? "on" : "", onclick: async () => { await api(`/api/patients/${ME.id}/prefs`, { method: "POST", json: { language: k } }); setUiLang(k, true); location.reload(); } }, l)));
  const consentSw = h("span", { class: "switch" + (P.consent_at ? " on" : "") });
  sheet(h("div", {},
    h("h2", {}, "Settings"),
    h("div", { class: "muted" }, "Call language"), seg,
    h("div", { class: "toggle" }, h("span", {}, h("b", {}, "Rafik can call me"), h("div", { class: "muted" }, "Consent to calls and sharing with my care team")),
      h("button", { onclick: async () => { const on = !P.consent_at; await api(`/api/patients/${ME.id}/consent`, { method: "POST", json: { accepted: on } }); await refresh(); consentSw.classList.toggle("on", !!P.consent_at); toast(on ? "Calls turned on" : "Calls stopped"); } }, consentSw)),
    h("div", { class: "toggle" }, h("span", {}, h("b", {}, "Plan"), h("div", { class: "muted" }, P.plan_status === "confirmed" ? tr("Confirmed by {name}", { name: P.confirmed_by }) : "Not yet confirmed by your doctor"))),
    notifyBox(),
    doctorBox,
    h("button", { class: "btn ghost", style: "margin-top:16px", onclick: signOut }, "Sign out")));
  drawDoctors(doctorBox);
};

// ---------- notifications on this phone (Web Push) ----------
// iPhone: only works from the Home Screen app (iOS 16.4+), and the permission prompt needs a tap.
function notifyBox() {
  const box = h("div", {});
  const ios = /iPhone|iPad|iPod/.test(navigator.userAgent), standalone = navigator.standalone || matchMedia("(display-mode: standalone)").matches;
  const row = (sub, btn) => box.replaceChildren(h("div", { class: "toggle" }, h("span", {}, h("b", {}, "Notifications on this phone"), h("div", { class: "muted" }, sub)), btn || ""));
  if (!("serviceWorker" in navigator && "PushManager" in window && "Notification" in window)) {
    row(ios && !standalone ? "On iPhone: tap Share, then Add to Home Screen, and open Rafik from there" : "This browser cannot show notifications");
    return box;
  }
  const on = () => row("Rafik's calls and reminders reach you even when the app is closed",
    h("button", { class: "chip", onclick: async () => { try { const r = await api(`/api/patients/${ME.id}/push/test`, { method: "POST" }); toast(r.sent ? "Test sent" : "Could not reach this phone. Tap Turn on again"); if (!r.sent) row("Off", h("button", { class: "chip", onclick: turnOn }, "Turn on")); } catch (e) { toast(e.message); } } }, "Test"));
  // the key is fetched before the tap: iPhone only shows the permission prompt if it is asked first thing in the tap
  let appKey = null;
  const keyReady = api("/api/push/key").then(({ key }) => { if (key) { const raw = atob(key.replace(/-/g, "+").replace(/_/g, "/")); appKey = Uint8Array.from(raw, c => c.charCodeAt(0)); } }).catch(() => { });
  const sameKey = s => { const k = s.options && s.options.applicationServerKey; return k && new Uint8Array(k).join() === appKey.join(); };
  const subscribe = async () => {
    await keyReady;
    if (!appKey) return toast("Notifications are not set up on the server yet");
    const reg = await navigator.serviceWorker.register("/sw.js"); await navigator.serviceWorker.ready;
    let sub = await reg.pushManager.getSubscription();
    if (sub && !sameKey(sub)) { await sub.unsubscribe(); sub = null; }   // made with an older server key: pushes to it fail
    sub = sub || await reg.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: appKey });
    await api(`/api/patients/${ME.id}/push`, { method: "POST", json: sub.toJSON() });
    return true;
  };
  const turnOn = () => Notification.requestPermission().then(async p => {   // no await before this line (iPhone)
    if (p !== "granted") return row("Blocked. Allow notifications for Rafik in your phone settings");
    if (await subscribe()) { toast("Notifications turned on"); on(); }
  }).catch(e => toast(tr("Could not turn on notifications") + " (" + (e.status || e.name || "?") + (e.message ? ": " + e.message : "") + ")"));
  if (Notification.permission === "denied") row("Blocked. Allow notifications for Rafik in your phone settings");
  else if (Notification.permission === "granted") { on(); subscribe().catch(() => row("Off", h("button", { class: "chip", onclick: turnOn }, "Turn on"))); }
  else row("Off", h("button", { class: "chip", onclick: turnOn }, "Turn on"));
  return box;
}

// ---------- my doctor: link with the doctor's code, or end the link ----------
const doctorBox = h("div", {});
async function drawDoctors(el) {
  el.innerHTML = "";
  const { doctors } = await api("/api/links");
  el.append(h("div", { class: "muted", style: "margin-top:14px" }, "My doctor"));
  for (const d of doctors) el.append(h("div", { class: "toggle" },
    h("span", {}, h("b", {}, d.display_name), h("div", { class: "muted" }, "Sees your dashboard, daily bilan and conversations")),
    h("button", { class: "chip", onclick: async () => { await api(`/api/links/${d.id}`, { method: "DELETE" }); toast("Your doctor no longer has access"); drawDoctors(el); } }, "Unlink")));
  const code = h("input", { placeholder: "Doctor's code, e.g. ABC123", maxlength: 12, "aria-label": "Doctor's code", style: "flex:1;min-width:0;min-height:48px;font-size:17px;padding:8px 12px;border-radius:12px;border:1.5px solid #ddd" });
  el.append(h("p", { class: "muted", style: "margin:8px 0" }, doctors.length ? "Add another doctor:" : "Ask your doctor for their code. Once linked, your doctor can read your conversations with Rafik and see your daily bilan. You can unlink at any time."),
    h("form", { style: "display:flex;gap:8px", onsubmit: async e => { e.preventDefault();
      try { const d = await api("/api/links", { method: "POST", json: { code: code.value } }); toast(tr("Linked with {name}", { name: d.display_name })); drawDoctors(el); } catch (ex) { toast(ex.message); } } },
      code, h("button", { class: "btn primary", style: "width:auto;height:48px;padding:0 22px" }, "Link")));
}

// ---------- calls ----------
const KIND_LABEL = { pill: "for your medicine", checkin: "to see how you are", lunch: "about lunch" };
async function pollRinging() {
  if (CALL || STARTING || !ME) return;
  try { const r = await api(`/api/patients/${ME.id}/calls?ringing=true`); if (r.length && !CALL && !STARTING) showIncoming(r[0]); } catch (e) { }
}
let ringTimer = null, actx = null;
function ring(on) {
  clearInterval(ringTimer); if (!on) return;
  const beep = () => { try { actx = actx || new AudioContext(); const t = actx.currentTime;
    for (const [f, dt] of [[660, 0], [880, .18]]) { const o = actx.createOscillator(), g = actx.createGain(); o.type = "sine"; o.frequency.value = f; g.gain.setValueAtTime(0, t + dt); g.gain.linearRampToValueAtTime(.07, t + dt + .03); g.gain.exponentialRampToValueAtTime(.0001, t + dt + .35); o.connect(g).connect(actx.destination); o.start(t + dt); o.stop(t + dt + .4); }
  } catch (e) { } };
  beep(); ringTimer = setInterval(beep, 1800);
}
function showIncoming(c) {
  CALL = c; CALL.snap = c.snapshot; $("#incoming .who").textContent = tr(companionName()); $("#incomingWhy").textContent = tr("is calling you") + " " + tr(KIND_LABEL[c.kind] || "");
  $("#incoming").classList.add("show"); ring(true);
}
// Whatever fails here, CALL is cleared: a call left in it would block every later one. A call the server
// still has ringing rings again at the next poll, which is the retry.
const callError = e => toast(e.status ? e.message : "No connection. Please try again.");
$("#declineBtn").onclick = async () => {
  if (!CALL) return;
  ring(false); $("#incoming").classList.remove("show");
  try { await api(`/api/calls/${CALL.id}/decline`, { method: "POST", headers: callHeaders() }); toast("Call declined"); }
  catch (e) { callError(e); }
  finally { CALL = null; }
  refresh().catch(() => { });
};
let STARTING = false;   // a double tap must not start or answer a call twice
async function connect(open) {
  if (STARTING) return;
  STARTING = true; PREVIEW_AS = null; micPaused = false;
  try { if (STT_OK) await micOpen(); if (open) await open(); await answer(); }
  catch (e) { micClose(); CALL = null; callError(e); }
  finally { STARTING = false; }
}
$("#acceptBtn").onclick = () => { ring(false); $("#incoming").classList.remove("show"); return connect(); };

function demoSlot() {
  // the dose slot nearest to now, so a "medicine call now" asks about the right dose
  const now = new Date(), cur = now.getHours() * 60 + now.getMinutes();
  const slots = [...new Set(P.today.flatMap(m => m.times))];
  return slots.sort((a, b) => Math.abs(+a.slice(0, 2) * 60 + +a.slice(3) - cur) - Math.abs(+b.slice(0, 2) * 60 + +b.slice(3) - cur))[0];
}
// The call travels with the phone (signed by the server), so it keeps going even when the
// host answers each request from a different server.
function callHeaders() { return CALL && CALL.snap ? { "X-Rafik-Call": CALL.snap } : {}; }

async function startCall(kind) {
  if (!P.consent_at) { PREVIEW_AS = null; return consentSheet(); }
  return connect(async () => {
    const json = { kind, channel: "web", companion: persona() };
    if (kind === "pill") json.slot = demoSlot();
    CALL = await api(`/api/patients/${ME.id}/calls`, { method: "POST", json }); CALL.snap = CALL.snapshot;
  });
}
$("#tapTalk").onclick = () => startCall("checkin");

async function answer() {
  const r = await api(`/api/calls/${CALL.id}/answer`, { method: "POST", json: { companion: persona() }, headers: callHeaders() });
  REPLY_AT = performance.now();
  CALL.snap = r.snapshot || CALL.snap;
  LANG = r.lang || LANG; CALL.step = r.step; CALL.kind = r.kind; CALL.med_id = r.med_id; CALL.ended = r.ended; CALL.slot = r.context && r.context.slot;
  $("#chat").innerHTML = ""; $("#chips").innerHTML = ""; hideBoard();
  AV("setMood", "warm");
  if (r.kind === "pill") { go("med"); renderMed(r); }
  else { go("talk"); rafikSays(r.say, r); if (!r.escalation) setTimeout(() => AV("play", "greet"), 250); }
}
// One answer at a time, and the second tap of a double tap must not answer the question that just appeared.
let REPLY_AT = -Infinity;
const tooSoon = () => BUSY || performance.now() - REPLY_AT < 500;
async function send(text, typed) {
  const call = CALL;
  if (!call || call.ended || tooSoon()) return;
  if (typed) $("#typeIn").value = "";
  stopListening(); stopSpeech();
  let mine = null;
  if (CURRENT === "talk") { mine = addMe(text); showTyping(); }
  setChips(null); hideBoard();
  let r; BUSY = true; avatarState();   // no listening while we wait for Rafik's answer
  try { r = await api(`/api/calls/${call.id}/say`, { method: "POST", json: { text }, headers: callHeaders() }); }
  catch (e) {
    if (CALL !== call) return;   // hung up while waiting
    BUSY = false; avatarState(); hideTyping();
    if (!typed) { toast("Connection problem, please say it again"); listenTurn(); return; }
    if (mine) mine.remove();
    if (!$("#typeIn").value) $("#typeIn").value = text;   // keep what was written; not listening, which could overwrite it
    callError(e); return;
  }
  if (CALL !== call) return;   // hung up while waiting
  BUSY = false; REPLY_AT = performance.now(); avatarState(); hideTyping();
  call.snap = r.snapshot || call.snap;
  call.step = r.step; call.med_id = r.med_id; call.ended = r.ended;
  if (r.escalation && CURRENT !== "talk") go("talk");
  if (CURRENT === "med") renderMed(r);
  else rafikSays(r.say, r);
}
async function hangup() {
  const call = CALL, headers = callHeaders();
  stopSpeech(); micClose(); hideBoard(); hideTyping();
  CALL = null; BUSY = false; AV("setMood", "warm"); avatarState(); go("home");
  if (call && !call.ended) { try { await api(`/api/calls/${call.id}/hangup`, { method: "POST", headers }); } catch (e) { } }
  try { await refresh(); } catch (e) { return; }   // offline: the last known data stays
  if (CURRENT === "care" && !$("#careBody input")?.value) renderCare();   // opened meanwhile: show the doses just answered
}
$("#talkBack").onclick = hangup; $("#hangBtn").onclick = hangup; $("#medBack").onclick = hangup;
$("#muteBtn").onclick = () => { MUTED = !MUTED; $("#muteBtn").innerHTML = ""; $("#muteBtn").append(icon(MUTED ? "mute" : "speaker")); if (MUTED) stopSpeech(); toast(MUTED ? "Rafik's voice off" : "Rafik's voice on"); };
$("#typeForm").onsubmit = e => { e.preventDefault(); const t = $("#typeIn").value.trim(); if (t) send(t, true); };

// chat rendering
function addMe(text) {
  const el = h("div", { class: "msg me" }, h("span", {}, text));
  $("#chat").append(el); scrollChat(); return el;
}
let typingEl = null;
function showTyping() { typingEl = h("div", { class: "msgrow" }, h("img", { class: "avatar", src: AVATAR, alt: "" }), h("div", { class: "msg rafik" }, h("span", { class: "typing" }, h("i"), h("i"), h("i")))); $("#chat").append(typingEl); scrollChat(); }
function hideTyping() { if (typingEl && typingEl.parentNode) typingEl.parentNode.removeChild(typingEl); typingEl = null; }
function scrollChat() { const c = $("#chat"); requestAnimationFrame(() => c.scrollTo({ top: c.scrollHeight, behavior: "smooth" })); }
function rafikSays(sentences, r) {
  AV("setMood", r.escalation ? "concern" : "warm");   // safety messages: calm face, no playful gestures
  if (r.ended && !r.escalation) setTimeout(() => AV("play", "goodbye"), 400);
  if (r.escalation) {
    const urgent = ["crisis", "emergency", "urgent"].includes(r.escalation.severity);
    $("#chat").append(h("div", { class: "msgrow" }, h("img", { class: "avatar", src: AVATAR, alt: "" }),
      h("div", { class: "msg rafik alert" }, h("b", {}, icon("alert", 18), r.escalation.label || "Safety alert"), h("div", {}, sentences.join(" ")),
        urgent ? h("a", { class: "call190", href: "tel:190" }, icon("phone", 20), "Call SAMU 190") : null,
        h("div", { style: "margin-top:8px;font-size:12px;opacity:.85" }, "Your care team has been alerted · ", whyChip(r.escalation.id)))));
    hideBoard(); scrollChat(); speak(sentences, r.ended); setChips(r); return;
  }
  const row = h("div", { class: "msgrow" }, h("img", { class: "avatar", src: AVATAR, alt: "" }), h("div", { class: "msg rafik" }));
  $("#chat").append(row); scrollChat();
  const bubble = row.lastChild; let i = 0;
  const reveal = () => {
    if (i < sentences.length) { bubble.textContent = sentences.slice(0, ++i).join(" "); scrollChat(); }
    if (i >= sentences.length && r.board) showBoard(r.board);   // the question is being asked now: its answers appear
  };
  hideBoard();
  reveal();
  speak(sentences, r.ended, reveal);
  setChips(r);
}
// Answer board: big tappable answers for a rating or a choice question (built by app/boards.py on the
// server, from the call's own step or a checked tag from the model). A tap goes through send(), exactly
// like a spoken or typed answer, so the call logic and the safety checks see the same thing.
function hideBoard() { const el = $("#board"); if (!el) return; el.hidden = true; el.innerHTML = ""; $("#v-talk").classList.remove("board-on"); }
function showBoard(b) {
  const el = $("#board"); if (!el) return;
  hideBoard(); if (!b || !b.options || !b.options.length || !CALL || CALL.ended) return;
  el.setAttribute("aria-label", b.title || "");
  const pick = (opt, btn) => {
    if (tooSoon()) return;
    el.querySelectorAll("button").forEach(x => { x.disabled = true; });
    btn.classList.add("picked");
    setTimeout(() => { hideBoard(); send(opt.value); }, 160);   // a short flash so the choice is seen
  };
  const btn = (cls, o, aria) => h("button", { type: "button", class: cls, "aria-label": aria || o.label, onclick: e => pick(o, e.currentTarget) }, o.label);
  el.append(h("div", { class: "board-title" }, b.title || ""));
  if (b.kind === "scale") {
    el.append(h("div", { class: "board-scale" }, ...b.options.map(o => btn("board-num", o, `${o.label} / 10`))),
      h("div", { class: "board-ends", "aria-hidden": "true" }, h("span", {}, b.low || ""), h("span", {}, b.high || "")));
  } else {
    el.append(h("div", { class: "board-choices" + (b.options.length === 2 || b.options.length === 4 ? " two" : "") }, ...b.options.map(o => btn("board-choice", o))));
  }
  el.hidden = false; $("#v-talk").classList.add("board-on");
  requestAnimationFrame(scrollChat);   // after the chat area has shrunk, so the question stays in view
}
function setChips(r) {
  const box = $("#chips"); box.innerHTML = "";
  if (!r || !r.step) return;
  const add = (label, text, cls = "") => box.append(h("button", { class: "chip " + cls, type: "button", onclick: () => send(text || label) }, label));
  if (r.ended) { box.append(h("button", { class: "chip solid", onclick: hangup }, icon("homeLine", 18), "Back to home")); return; }
  const st = r.step;
  if (r.board) { /* the answer board shows these answers */ }
  else if (st === "ask_taken") { add("Yes", "yes", "solid"); add("Not yet", "not yet"); add("Later", "later"); }
  else if (st.startsWith("score:")) { for (let n = 0; n <= 10; n++) add(String(n)); }
  else if (st === "glucose_unit") { add("mg/dL"); add("g/L"); add("mmol/L"); }
  else if (st === "ask_site") { const m = P.plan.medications.find(x => x.id === CALL.med_id); (m?.injection_sites || []).forEach(s => add(s)); }
  if (st === "glucose") { add("I didn't measure", "no"); }
  else if (st === "anything" || st === "chat") { add("No, that's all", "no that's all", "solid"); }
  if (CALL && CALL.kind === "lunch") box.append(h("button", { class: "chip", onclick: () => go("meal") }, icon("camera", 18), "Scan my plate"));
}

// medication screen
function renderMed(r) {
  const med = P.plan.medications.find(m => m.id === (r.med_id || CALL.med_id));
  const hr = CALL.slot ? +CALL.slot.slice(0, 2) : new Date().getHours(), part = hr < 12 ? "morning" : hr < 17 ? "afternoon" : "evening";
  const today = med ? P.today.find(t => t.id === med.id) : null;
  $("#medTitle").textContent = r.ended ? tr("All done for now") : !med ? tr("Thank you, it's noted") : tr("It's time for your {part} medication", { part: tr(part) });
  $("#medDose").textContent = today ? `${today.name} · ${today.known ? today.dose + " " + today.unit : tr("no stage today")}` : "";
  $("#medDose").style.display = today && !r.ended ? "" : "none";
  const subs = { ask_taken: "Have you taken it?", ask_site: "Where did you inject it?", anything: "Anything else to tell Rafik?", chat: "Anything else to tell Rafik?" };
  $("#medSub").textContent = tr(r.ended ? "Thank you, take care." : (subs[r.step] || ""));
  const says = $("#medSays"); let i = 0;
  const reveal = () => { if (i < r.say.length) says.textContent = r.say.slice(0, ++i).join(" "); };
  says.style.animation = "none"; void says.offsetWidth; says.style.animation = "";
  reveal(); speak(r.say, r.ended, reveal);
  const box = $("#medActions"); box.innerHTML = "";
  const btn = (cls, ic, label, text) => box.append(h("button", { class: "btn " + cls, onclick: () => send(text) }, ic ? icon(ic, 24, 2.2) : null, label));
  if (r.ended) { box.append(h("button", { class: "btn primary", onclick: hangup }, icon("homeLine", 22), "Back to home")); }
  else if (r.step === "ask_taken") { btn("primary", "check", "Yes, I have", "yes"); btn("ghost", "clock", "Remind me later", "later"); btn("quiet", null, "No, I haven't taken it", "not yet"); }
  else if (r.step === "ask_site") {
    const sites = med?.injection_sites || [];
    const next = P.next_injection_site?.next;
    box.append(h("div", { style: "display:grid;grid-template-columns:1fr 1fr;gap:10px" }, ...sites.map(s => h("button", { class: "btn " + (s === next ? "primary" : "ghost"), style: "height:54px;font-size:15.5px", onclick: () => send(s) }, s))),
      h("div", { class: "muted", style: "text-align:center" }, "Suggested site is highlighted ", whyChip("INJ-ROT-01")));
  }
  else if (r.step === "anything" || r.step === "chat") {
    btn("primary", "check", "No, that's all", "no that's all");
    box.append(h("button", { class: "btn ghost", onclick: () => { go("talk"); rafikSays([r.say[r.say.length - 1]], r); } }, icon("chat", 22), "Talk to Rafik"));
  }
}

// ---------- voice ----------
// Rafik always speaks with his ElevenLabs voice ("Brian"), served by our backend so the
// key never reaches the browser. The text appears sentence by sentence in step with the
// audio. Only if ElevenLabs fails or is too slow does a browser voice take over.
let speaking = false, onDone = null, onSentence = null, GEN = 0, AUDIO = null, EL_VOICE = true;
const PLAYER = new Audio(); PLAYER.preload = "auto"; PLAYER.setAttribute("playsinline", "");
window.RAFIK_PLAYER = PLAYER;   // avatar-motion.js reads its loudness for lip-sync (it never reroutes the sound)
const SILENT = "data:audio/wav;base64,UklGRmQGAABXQVZFZm10IBAAAAABAAEAQB8AAIA+AAACABAAZGF0YUAGAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA";
let unlocked = false;
function unlockAudio() {
  if (unlocked) return; unlocked = true;
  // Only an idle player is unlocked. Before, a tap while Rafik was talking could swap his voice for this
  // silent clip (cutting him off mid-answer), and an interrupted unlock (AbortError) re-armed that trap.
  if (!speaking && PLAYER.paused) {
    try { PLAYER.src = SILENT; const p = PLAYER.play(); p && p.catch(e => { if (e && e.name === "NotAllowedError") unlocked = false; }); } catch (e) { unlocked = false; }
  }
  try { const u = new SpeechSynthesisUtterance(" "); u.volume = 0; speechSynthesis.speak(u); } catch (e) { }
  try { actx = actx || new AudioContext(); actx.resume && actx.resume(); } catch (e) { }
}
document.addEventListener("pointerdown", unlockAudio, true);
document.addEventListener("touchend", unlockAudio, true);
// An answer is spoken in short parts cut at sentence ends (tiny ones merged, long ones split at a comma):
// the first part is asked for at once so Rafik starts talking quickly, the next one is fetched while the
// current one plays, and each request carries the sentences around it so the intonation flows as one answer.
// Before, the whole answer was ONE request: nothing played until all of it was made, and a slow or failed
// request left Rafik silent for up to a minute.
const PART_MIN = 40, PART_MAX = 180, VOICE_WAIT_MS = 12000;
function sentencesOf(line) {
  const out = []; let start = 0, m; const re = /[.!?…؟]+["»”')]?(?=\s)/g;
  while ((m = re.exec(line))) {
    // "Dr. Karim", "1. ...": a dot after an abbreviation or a number is not the end of a sentence
    if (m[0] === "." && /(?:^|\s)(?:Dr|Pr|Mr|Mrs|Ms|Mme|M|St|etc|ex|vs|e\.g|i\.e|\d+)$/i.test(line.slice(start, m.index))) continue;
    out.push(line.slice(start, m.index + m[0].length).trim()); start = m.index + m[0].length;
  }
  const rest = line.slice(start).trim(); if (rest) out.push(rest);
  return out;
}
function speechParts(lines) {
  const parts = [];
  lines.forEach((line, li) => {
    for (let s of sentencesOf(String(line || ""))) {
      while (s.length > PART_MAX) {   // too long for one breath (and for Chrome's own voice, which stops after ~15 s)
        const cut = Math.max(s.lastIndexOf(", ", PART_MAX), s.lastIndexOf("; ", PART_MAX), s.lastIndexOf("، ", PART_MAX));
        if (cut < PART_MIN) break;
        parts.push({ text: s.slice(0, cut + 1), upto: li }); s = s.slice(cut + 2).trim();
      }
      const last = parts[parts.length - 1];
      if (last && (last.text.length < PART_MIN || s.length < PART_MIN) && last.text.length + s.length < PART_MAX) { last.text += " " + s; last.upto = li; }
      else if (s) parts.push({ text: s, upto: li });
    }
  });
  return parts;
}
window.RafikSpeechParts = speechParts;   // for tests
async function fetchVoice(text, before, after) {
  if (!EL_VOICE) return null;
  for (let attempt = 0; attempt < 2; attempt++) {
    const ctl = new AbortController(), timer = setTimeout(() => ctl.abort(), VOICE_WAIT_MS);
    try {
      const r = await fetch("/api/tts", { method: "POST", signal: ctl.signal, headers: { "X-Rafik-Token": TOKEN, "Content-Type": "application/json" },
        body: JSON.stringify({ text, lang: LANG, companion: persona(), timing: true, previous_text: before || "", next_text: after || "" }) });
      if (r.ok) {
        // audio plus when each character is spoken, so the face can mouth the sounds
        const j = await r.json(), bin = atob(j.audio), bytes = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
        const blob = new Blob([bytes], { type: "audio/mpeg" }); blob.align = j.alignment || null;
        return blob;
      }
      // 503: ElevenLabs is off for good (no key, no credits): the browser voice from now on.
      // 502: too slow this once: the browser says this part, the next part tries ElevenLabs again.
      if (r.status === 503 || r.status === 404) { EL_VOICE = false; console.warn("[rafik] ElevenLabs voice unavailable:", await r.text()); return null; }
      if (r.status === 502 || r.status === 422) return null;   // 422: no ElevenLabs voice for this language
    } catch (e) { if (e && e.name === "AbortError") return null; }   // no answer in time: never leave Rafik frozen
    finally { clearTimeout(timer); }
    await new Promise(ok => setTimeout(ok, 600));
  }
  return null;
}
// ---- streaming: Eleven v4 Turbo, the whole answer on one Text to Dialogue WebSocket ----
// Our server hands out a single-use token, so the ElevenLabs key never reaches the browser. The MP3 is
// appended to the same <audio> player as it arrives (MediaSource): Rafik starts talking after a fraction
// of a second, and the face's lip-sync, its loudness meter and the phone's audio unlock all keep working.
// Browsers without MP3 MediaSource (iPhone Safari) keep the per-part voice.
// Interrupted (stopSpeech changes GEN): the socket is closed and late chunks are dropped.
// Fails before the first sound: the per-part voice says the answer. Fails mid-answer: what arrived
// plays to its end, then the per-part voice says the parts that never arrived.
let EL_STREAM = !!(window.MediaSource && MediaSource.isTypeSupported && MediaSource.isTypeSupported("audio/mpeg")), STREAM = null;
const STREAM_START_S = 0.25;   // audio buffered before playback starts, to ride over the first network jitter
// which part is being said at character i of the spoken text (starts: where each part begins)
const partAt = (starts, i) => { let k = 0; while (k + 1 < starts.length && starts[k + 1] <= i) k++; return k; };
async function streamParts(parts, gen, revealTo, fromPart) {
  let s = null;
  try {
    const r = await fetch("/api/tts/stream", { method: "POST", headers: { "X-Rafik-Token": TOKEN, "Content-Type": "application/json" },
      body: JSON.stringify({ texts: parts.map(p => p.text), lang: LANG, companion: persona() }) });
    if (r.ok) s = await r.json();
    else if (r.status === 503 || r.status === 404) { EL_STREAM = false; console.warn("[rafik] streaming voice unavailable:", await r.text()); }
  } catch (e) { }
  if (gen !== GEN) return;
  if (!s) return fromPart(0);
  const starts = []; let n = 0; for (const t of s.texts) { starts.push(n); n += t.length + 1; }   // +1: the space sent after each part
  const align = { chars: "", start: [], end: [] }, queue = [], ms = new MediaSource(), ws = new WebSocket(s.url), st = STREAM = { ws };
  let sb = null, started = false, ended = false, over = false, resumeAt = parts.length, saying = 0, wait = null, guard = null;
  const stop = () => { clearTimeout(wait); clearTimeout(guard); try { ws.close(); } catch (e) { } if (STREAM === st) STREAM = null; };
  const finish = () => {
    if (over) return; over = true; stop();
    if (gen !== GEN) return;
    if (resumeAt < parts.length) return fromPart(resumeAt);
    revealTo(Infinity); finishSpeech(gen);
  };
  const fail = () => {
    if (ended || over || gen !== GEN) return;
    ended = true; stop();
    if (!started) { over = true; return fromPart(0); }
    resumeAt = s.texts.findIndex((t, k) => starts[k] + t.length > align.chars.length);
    if (resumeAt < 0) resumeAt = parts.length;
    pump();   // ends the stream: what arrived plays out, then finish() hands over
  };
  const start = () => {
    started = true; revealTo(parts[0].upto);
    const p = PLAYER.play(); p && p.catch(() => { if (!over && gen === GEN) { over = true; stop(); fromPart(0); } });
  };
  const pump = () => {
    if (!sb || sb.updating || gen !== GEN || ms.readyState !== "open") return;
    const buffered = sb.buffered.length ? sb.buffered.end(sb.buffered.length - 1) : 0;
    if (!started && (ended || buffered >= STREAM_START_S)) start();
    const c = queue.shift();
    if (c) {
      // shift each chunk's timings to where the chunk lands in the stream. ElevenLabs' docs don't say whether
      // they start at 0 per chunk or count from the start of the answer: timings that already begin past the
      // previous chunk's end are taken as counted from the start (shifting those again made the mouth drift).
      const a = c.a, t0 = a && a.char_start_times_ms && a.char_start_times_ms[0], last = align.end[align.end.length - 1] || 0;
      const at = last > 300 && t0 >= last - 150 ? 0 : buffered * 1000;
      if (a && a.chars) a.chars.forEach((ch, i) => { align.chars += ch; align.start.push(at + a.char_start_times_ms[i]); align.end.push(at + a.char_start_times_ms[i] + a.char_durations_ms[i]); });
      try { sb.appendBuffer(c.bytes); } catch (e) { fail(); }
    } else if (ended) {
      try { ms.endOfStream(); } catch (e) { }
      const d = PLAYER.duration;   // some phones never fire "ended": don't let the call get stuck waiting for it
      if (isFinite(d)) guard = setTimeout(finish, (d - PLAYER.currentTime + 2.5) * 1000);
    }
  };
  if (PLAYER._url) URL.revokeObjectURL(PLAYER._url);
  AUDIO = PLAYER; PLAYER._url = URL.createObjectURL(ms); PLAYER.src = PLAYER._url;
  window.RAFIK_SPEECH = { align, text: s.texts.join(" "), player: true };   // for the face's lip-sync
  PLAYER.onloadedmetadata = null;
  PLAYER.ontimeupdate = () => {
    if (gen !== GEN || !align.start.length) return;
    const t = PLAYER.currentTime * 1000; let i = 0;
    while (i < align.start.length && align.start[i] <= t) i++;
    saying = partAt(starts, i); revealTo(parts[saying].upto);
  };
  PLAYER.onended = () => { if (gen === GEN) finish(); };
  PLAYER.onerror = () => { if (gen !== GEN) return; if (!started) fail(); else { ended = true; resumeAt = saying; finish(); } };   // say the broken part again
  ms.addEventListener("sourceopen", () => {
    if (gen !== GEN) return;
    try { sb = ms.addSourceBuffer("audio/mpeg"); sb.mode = "sequence"; } catch (e) { return fail(); }
    sb.addEventListener("updateend", pump); pump();
  }, { once: true });
  ws.onopen = () => {
    // one voice per connection on v4 Turbo; the whole answer at once, then flush and close
    ws.send(JSON.stringify({ voices: [s.voice_id], voice_settings: s.voice_settings }));
    s.texts.forEach(t => { if (t) ws.send(JSON.stringify({ inputs: [{ text: t + " ", voice_id: s.voice_id }] })); });
    ws.send(JSON.stringify({ flush: true })); ws.send(JSON.stringify({ close_socket: true }));
  };
  ws.onmessage = e => {
    if (gen !== GEN) return stop();
    let m; try { m = JSON.parse(e.data); } catch (x) { return; }
    if (m.error) { console.warn("[rafik] streaming voice error:", m.error, m.message); return fail(); }
    if (m.audio) queue.push({ bytes: Uint8Array.from(atob(m.audio), ch => ch.charCodeAt(0)), a: m.alignment });
    if (m.is_final) ended = true;
    pump();
  };
  ws.onclose = () => { if (!ended) fail(); };   // closed before the end (network, timeout): see fail()
  wait = setTimeout(() => { if (!started) fail(); }, VOICE_WAIT_MS);   // no sound in time: never leave Rafik frozen
}
function speak(sentences, ended, perSentence) {
  stopSpeech(); stopTurn(); const gen = GEN;   // mic off while Rafik talks
  onSentence = perSentence; onDone = () => afterSpeech(ended);
  if (MUTED) {
    let k = 1; const step = () => { if (gen !== GEN) return; if (k++ < sentences.length) { perSentence && perSentence(); setTimeout(step, 700); } else onDone(); }; setTimeout(step, 700); return;
  }
  speaking = true; $("#stage").classList.add("speaking"); avatarState();
  const parts = speechParts(sentences);
  let shown = 1;   // the first line is already on screen
  const revealTo = upto => { while (shown < sentences.length && shown <= upto) { shown++; onSentence && onSentence(); } };
  if (!parts.length) { revealTo(Infinity); return finishSpeech(gen); }
  const audio = [];
  const get = k => audio[k] || (audio[k] = fetchVoice(parts[k].text, parts[k - 1] && parts[k - 1].text, parts[k + 1] && parts[k + 1].text));
  const play = async k => {
    if (gen !== GEN) return;
    if (k >= parts.length) { revealTo(Infinity); return finishSpeech(gen); }
    const blob = await get(k);
    if (gen !== GEN) return;
    if (!blob) return browserParts(parts, k, gen, revealTo);   // ElevenLabs off or too slow: the browser says the rest
    revealTo(parts[k].upto);
    if (k + 1 < parts.length) get(k + 1);                       // fetch the next part while this one plays
    playPart(blob, parts[k].text, gen, () => play(k + 1), () => browserParts(parts, k, gen, revealTo));
  };
  if (EL_VOICE && EL_STREAM) streamParts(parts, gen, revealTo, play);   // falls back to play(k) on its own
  else play(0);
}
function finishSpeech(gen) {
  if (gen !== GEN) return;
  speaking = false; window.RAFIK_SPEECH = null; $("#stage").classList.remove("speaking"); avatarState(); onDone && onDone();
}
function playPart(blob, text, gen, next, fail) {
  if (PLAYER._url) URL.revokeObjectURL(PLAYER._url);
  AUDIO = PLAYER; PLAYER._url = URL.createObjectURL(blob); PLAYER.src = PLAYER._url;
  window.RAFIK_SPEECH = { align: blob.align, text, player: true };   // for the face's lip-sync
  let done = false, guard = null;
  const once = f => { if (done || gen !== GEN) return; done = true; clearTimeout(guard); f(); };
  AUDIO.ontimeupdate = null;
  AUDIO.onended = () => once(next);
  // some phones never fire "ended": don't let the call get stuck waiting for it
  AUDIO.onloadedmetadata = () => { const d = AUDIO && AUDIO.duration; if (d && isFinite(d)) guard = setTimeout(() => once(next), (d + 2.5) * 1000); };
  AUDIO.onerror = () => once(fail);
  const p = AUDIO.play(); p && p.catch(() => once(fail));
}
// Fallback only: a calm browser voice of the same gender as the chosen companion.
const MALE = /\b(Andrew|Brian|Guy|Christopher|Eric|Roger|Davis|Steffan|Ryan|Thomas|David|Mark|Daniel|Henri|Paul|Remy|Rémy|Claude|Alain|Jean|Hamed|Hedi|Naayf|Shakir|Male)\b/i;
// Android has no ar-TN text-to-speech voice and silently picks an unrelated one; ar-SA is installed widely.
// Edge's Tunisian "Hedi" is still found by name in pickVoice().
const SPEECH_LANG = { ar: "ar-SA", fr: "fr-FR", en: "en-US" };
const FEMALE = /female|zira|hazel|susan|aria|jenny|michelle|denise|julie|hortense|sonia|libby|emma|ava|samantha|karen|moira|tessa|amelie|amélie|audrey|marie/i;
const FEMALE_OK = /\b(Reem|Amany|Salma|Zariyah|Layla|Mouna|Denise|Julie|Hortense|Eloise|Vivienne|Aria|Jenny|Michelle|Emma|Ava|Sonia|Libby|Samantha|Zira|Female)\b/i;
function pickVoice() {
  const want = LANG === "fr" || LANG === "ar" ? LANG : "en";
  if (persona() === "female") {   // the female companion: a female voice, Tunisian first for Derja
    const fs = speechSynthesis.getVoices().filter(v => v.lang.toLowerCase().startsWith(want) && (FEMALE.test(v.name) || FEMALE_OK.test(v.name)));
    const ftn = fs.filter(v => /tn/i.test(v.lang));
    return (LANG === "ar" && ftn[0]) || fs.find(v => /natural|online|neural/i.test(v.name)) || fs[0] || null;
  }
  const vs = speechSynthesis.getVoices().filter(v => v.lang.toLowerCase().startsWith(want) && !FEMALE.test(v.name));
  // Derja: a Tunisian voice first (Edge has "Hedi, Arabic (Tunisia)"), then any male Arabic one
  const tn = vs.filter(v => /tn/i.test(v.lang));
  return (LANG === "ar" && (tn.find(v => MALE.test(v.name)) || tn[0])) ||
    vs.find(v => MALE.test(v.name) && /natural|online|neural/i.test(v.name)) || vs.find(v => MALE.test(v.name)) || null;
}
function browserParts(parts, from, gen, revealTo) {
  if (gen !== GEN) return;
  if (!("speechSynthesis" in window)) { revealTo(Infinity); return finishSpeech(gen); }
  let i = from;
  const next = () => {
    if (gen !== GEN) return;
    if (i >= parts.length) { revealTo(Infinity); return finishSpeech(gen); }
    const part = parts[i++]; revealTo(part.upto); browserSay(part.text, next);
  };
  next();
}
function browserSay(text, next) {
  // say "ra-FEEK" (stress on the second syllable), not "RAA-fik"
if (LANG !== "fr") {
  text = text
    .replace(/\bR(AFIKA|afika|AFIQA|afiqa)\b/g, "Rafeeka")
    .replace(/\bR(AFIK|afik|AFIQ|afiq)\b/g, "Rafeek");
}
const u = new SpeechSynthesisUtterance(text);
const v = pickVoice();
u.lang = v ? v.lang : (SPEECH_LANG[LANG] || "en-US");
if (v) u.voice = v;
else if (persona() === "female") u.pitch = 1.1;   // no male voice: the default one at its own pitch (0.8 sounded robotic)
  u.rate = .92;
  // the browser voice gives no timings: the face estimates them, re-synced at each word
  const sp = window.RAFIK_SPEECH = { text, est: true, at: 0, from: 0 };
  u.onstart = () => { sp.at = performance.now(); };
  u.onboundary = e => { sp.from = e.charIndex; sp.at = performance.now(); sp.bound = true; };   // many voices never send these: the face then follows a speech rhythm
  let done = false; const once = () => { if (!done) { done = true; next(); } };
  u.onend = u.onerror = once;
  setTimeout(once, 4000 + text.length * 110);   // Chrome sometimes never fires "end"
  speechSynthesis.speak(u);
}
function stopSpeech() {
  GEN++; speaking = false; window.RAFIK_SPEECH = null;
  if (STREAM) { try { STREAM.ws.close(); } catch (e) { } STREAM = null; }   // an interrupted answer: no more of its audio
  if (AUDIO) { try { AUDIO.pause(); AUDIO.ontimeupdate = AUDIO.onended = AUDIO.onerror = AUDIO.onloadedmetadata = null; } catch (e) { } AUDIO = null; }
  try { speechSynthesis.cancel(); } catch (e) { }
  $("#stage").classList.remove("speaking"); avatarState();
}
function afterSpeech(ended) {
  if (ended) { stopTurn(); if (CURRENT === "talk") setTimeout(() => { if (CALL && CALL.ended && !$("#chat .alert")) hangup(); }, 3500); return; }
  setTimeout(listenTurn, 150);   // a breath after Rafik stops, so the mic doesn't catch his last word
}

// "Say hello" in the My Rafik studio: one short greeting in the person's language, with lip-sync
const HELLO_TEXT = { ar: "عسلامة! أنا رفيق، ديما معاك.", fr: "Bonjour ! Je suis Rafik, je suis là avec vous.", en: "Hello! I'm Rafik. I'm here with you." };
const HELLO_TEXT_F = { ar: "عسلامة! أنا رفيقة، ديما معاك.", fr: "Bonjour ! Je suis Rafika, je suis là avec vous.", en: "Hello! I'm Rafika. I'm here with you." };
window.rafikPreviewVoice = ch => {
  if (CALL && !CALL.ended) return false;
  PREVIEW_AS = ch === "female" || ch === "male" ? ch : null;
  const hello = persona() === "female" ? HELLO_TEXT_F : HELLO_TEXT;
  speak([hello[LANG] || hello.en], true); return true;
};
$("#talkGestures").onclick = () => { const grid = window.RafikStudio && window.RafikStudio.gestureGrid(closeSheet); if (grid) sheet(h("div", {}, h("h2", {}, "Rafik's gestures"), grid)); };

// ---------- hands-free listening, like a phone call ----------
// The mic opens once when the call starts and stays open until hang-up. After each of
// Rafik's answers we listen right away (no tap), notice when the patient stops talking
// (1.1 s of silence), turn the recording into text with ElevenLabs on our server, and
// reply. While Rafik speaks the mic is muted so he never hears himself. If the server
// can't transcribe, the browser's own speech recognition takes over, in a loop.
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const ANDROID = /Android/i.test(navigator.userAgent);
// Android speech services commonly lack the Tunisia-specific ar-TN recognition
// pack. The closest widely installed Arabic recognition locale is Saudi Arabic.
const RECOGNITION_LANG = { ar: "ar-SA", fr: "fr-FR", en: "en-US" };
const MIC = { stream: null, src: null, an: null, buf: null, rec: null, timer: null, mime: "", finish: null, noise: 0 };
// Android's native recognizer avoids MediaRecorder container/codec mismatches
// and prevents simultaneous capture through SpeechRecognition and getUserMedia.
let STT_OK = !(ANDROID && SR), STT_FAILS = 0, STT_EMPTY = 0, BROWSER_EMPTY = 0, micPaused = false, rec = null, listening = false, BUSY = false, UPLOADING = false, TURN = 0;
// a phone that suspended the audio (screen lock, app switch) gets it back on the next tap
document.addEventListener("pointerdown", () => { if (actx && actx.state === "suspended") actx.resume().catch(() => { }); }, true);

async function micOpen() {
  if (MIC.stream) return true;
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    toast("This page cannot access the microphone. Open Rafik over HTTPS and check browser permissions.");
    return false;
  }
  // SpeechRecognition can still capture speech in browsers without MediaRecorder.
  if (!window.MediaRecorder) return false;
  try {
    MIC.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } });
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) throw new Error("Audio analysis is not supported by this browser");
    actx = actx || new AudioContextClass();
    if (actx.state === "suspended") { try { await actx.resume(); } catch (e) { } }
    MIC.src = actx.createMediaStreamSource(MIC.stream);
    MIC.an = actx.createAnalyser(); MIC.an.fftSize = 2048; MIC.buf = new Float32Array(MIC.an.fftSize);
    MIC.src.connect(MIC.an);
    MIC.mime = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"].find(t => MediaRecorder.isTypeSupported && MediaRecorder.isTypeSupported(t)) || "";
    // Measure the room once, now, before Rafik's greeting. Before, each turn measured it during its own
    // first 0.4 s: a patient who answered right away was measured as "room noise", the threshold rose
    // above their own voice, and the first answer was missed or cut ("I didn't catch that").
    const lv = []; for (let i = 0; i < 8; i++) { await new Promise(ok => setTimeout(ok, 40)); if (i > 1) lv.push(level()); }
    lv.sort((a, b) => a - b); MIC.noise = lv[lv.length >> 1] || 0;
    setTrack(false);
    return true;
  } catch (e) {
    if (MIC.stream) MIC.stream.getTracks().forEach(t => t.stop());
    MIC.stream = null;
    if (e && e.name === "NotAllowedError") toast("Allow microphone access in your browser settings, then tap the mic again");
    else if (e && e.name === "NotFoundError") toast("No microphone was found. You can type your answer below.");
    else if (e && e.name === "NotReadableError") toast("The microphone is busy in another app. Close it and tap the mic again.");
    else { console.warn("[rafik] microphone setup failed:", e); toast("The microphone could not start. Tap the mic to retry, or type below."); }
    return false;
  }
}
function setTrack(on) { if (MIC.stream) MIC.stream.getAudioTracks().forEach(t => { t.enabled = on; }); }
function micClose() {
  stopTurn();
  if (MIC.stream) MIC.stream.getTracks().forEach(t => t.stop());
  try { MIC.src && MIC.src.disconnect(); } catch (e) { }
  MIC.stream = MIC.src = MIC.an = null;
}
function level() {
  MIC.an.getFloatTimeDomainData(MIC.buf);
  let sum = 0; for (let i = 0; i < MIC.buf.length; i++) sum += MIC.buf[i] * MIC.buf[i];
  return Math.sqrt(sum / MIC.buf.length);
}
function showListening(on, text) {
  for (const id of ["#listenPill", "#medListen"]) { const el = $(id); if (el) el.classList.toggle("off", !on); }
  if (on) AV("setState", speaking ? "speaking" : "listening"); else avatarState();
  if (text) { text = tr(text); $("#listenTxt").textContent = text; const m = $("#medListenTxt"); if (m) m.textContent = text; }
  $("#talkMic").classList.toggle("live", on);
}

async function listenTurn() {
  if (!CALL || CALL.ended || micPaused || speaking || BUSY || UPLOADING) return;
  if (!["talk", "med"].includes(CURRENT)) return;
  if (MIC.stream && !MIC.stream.getAudioTracks().some(t => t.readyState === "live")) { micClose(); await micOpen(); }   // mic was taken away: reopen it
  if (!CALL || CALL.ended || micPaused || speaking || BUSY || UPLOADING) return;
  if (STT_OK && MIC.stream) return vadTurn();
  return startListening();
}

function vadTurn() {
  stopTurn(); const turn = TURN;
  if (actx && actx.state === "suspended") actx.resume().catch(() => { });
  setTrack(true); showListening(true, "Listening...");
  const chunks = []; let r;
  try { r = new MediaRecorder(MIC.stream, MIC.mime ? { mimeType: MIC.mime } : undefined); }
  catch (e) { STT_OK = false; return startListening(); }
  MIC.rec = r;
  r.ondataavailable = e => { if (e.data && e.data.size) chunks.push(e.data); };
  r.start(250);
  const t0 = performance.now(); let noise = MIC.noise, start = 0, last = 0, heard = false;
  const finish = keep => {
    clearInterval(MIC.timer); MIC.timer = null; MIC.finish = null;
    // Keep the source track enabled until MediaRecorder has flushed its final
    // dataavailable chunk. Android browsers can otherwise finalize a silent or
    // truncated recording when the track is disabled before stop() completes.
    if (!keep) setTrack(false);
    r.onstop = keep ? async () => {
      MIC.rec = null;
      setTrack(false);
      const blob = new Blob(chunks, { type: r.mimeType || MIC.mime || "audio/webm" });
      showListening(true, "Got it...");
      UPLOADING = true; const text = await sttUpload(blob); UPLOADING = false;
      if (turn !== TURN || !CALL || CALL.ended) return;                   // hung up, or answered another way meanwhile
      showListening(false);
      // A successful HTTP response can still contain no words (common with short
      // answers and noisy clips). Retrying the same recorder/STT path forever made
      // the patient hear the same prompt again and again. Treat an empty result as
      // an STT failure too, then hand this turn to the browser recognizer.
      // One empty result (a cough, a too-short clip) no longer drops ElevenLabs for the rest of the call:
      // the browser's recognizer (ar-SA) understands Derja poorly. Two in a row still hand over.
      if (SR && (text === "off" || (text === "" && ++STT_EMPTY >= 2) || (text === null && ++STT_FAILS >= 2))) {
        STT_OK = false;
        toast("Sorry, I didn't catch that. Please say it again.");
        // Android can keep the getUserMedia device reserved even after its track
        // is disabled. Release it before handing capture to SpeechRecognition,
        // which otherwise opens and closes its own microphone in a retry loop.
        micClose();
        return startListening();
      }   // server can't transcribe: release its device before browser recognition
      if (text) { STT_FAILS = STT_EMPTY = 0; return send(text); }
      toast("Sorry, I didn't catch that. Please say it again.");
      listenTurn();                                                       // keep listening
    } : () => { MIC.rec = null; };
    try { r.state !== "inactive" ? r.stop() : r.onstop(); } catch (e) { }
  };
  MIC.finish = () => finish(heard);
  MIC.timer = setInterval(() => {
    if (!MIC.an) return;
    const now = performance.now(), l = level();
    if (now - t0 < 250) return;   // the tail of Rafik's voice; still recorded, so an early answer keeps its start
    const thr = Math.max(0.012, noise * 2.8);
    if (l > thr) {
      if (!start) start = now;
      last = now;
      if (!heard && now - start > 200) { heard = true; showListening(true, "I'm listening..."); }
    } else if (!heard) {
      if (start && now - last > 300) start = 0;                           // a click or a cough, not speech
      MIC.noise = noise = noise * 0.97 + l * 0.03;                        // follow the room's noise, across turns
    }
    if (heard && (now - last > 1100 || now - start > 30000)) finish(true); // you stopped talking (or 30 s max)
    else if (!heard && now - t0 > 20000) { finish(false); setTimeout(listenTurn, 50); } // long silence: fresh recording, keep listening
  }, 50);
}

async function sttUpload(blob) {
  if (!blob || blob.size < 800) return "";
  const ext = (blob.type.includes("mp4") ? "m4a" : blob.type.includes("ogg") ? "ogg" : "webm");
  const fd = new FormData(); fd.append("audio", blob, "turn." + ext); fd.append("lang", LANG);
  try {
    const r = await fetch("/api/stt", { method: "POST", headers: { "X-Rafik-Token": TOKEN }, body: fd });
    if (r.status === 503 || r.status === 404) return "off";
    if (r.status >= 500) return null;
    if (!r.ok) return "";
    return ((await r.json()).text || "").trim();
  } catch (e) { return null; }
}

// Backup: the browser's own speech recognition (Chrome, Edge, Safari), restarted in a loop.
function startListening() {
  if (!SR) { micHint(); return; }
  if (listening || !CALL || CALL.ended || micPaused || speaking) return;
  rec = new SR(); rec.lang = RECOGNITION_LANG[LANG] || "en-US"; rec.interimResults = true;
  let fin = "", blocked = false;
  rec.onresult = ev => { let inter = ""; for (const x of ev.results) { if (x.isFinal) fin = x[0].transcript; else inter += x[0].transcript; } $("#typeIn").value = fin || inter; };
  rec.onerror = ev => {
    const error = ev && ev.error || "";
    if (/not-allowed|service-not-allowed/.test(error)) { blocked = true; micHint(); }
    else if (/language-not-supported|network|audio-capture/.test(error)) {
      blocked = true;
      toast(error === "language-not-supported"
        ? "Arabic speech recognition is unavailable in this browser. Please type your answer or switch to French or English."
        : "Speech recognition stopped. Tap the mic to try again, or type your answer.");
    }
  };
  rec.onend = () => {
    listening = false; showListening(false);
    const t = fin.trim();
    if (t) { BROWSER_EMPTY = 0; $("#typeIn").value = ""; send(t); }
    else if (!blocked && ++BROWSER_EMPTY <= 1) setTimeout(listenTurn, 300);
    else if (!blocked) { micPaused = true; toast("I couldn't hear words. Tap the mic to try again, or type your answer."); }
  };
  try { rec.start(); listening = true; showListening(true, "Listening..."); } catch (e) { micHint(); }
}
let hinted = false;
function micHint() {   // some phones only let the microphone start from a tap
  if (hinted) return; hinted = true;
  toast("Tap the green mic to answer, or type below");
}
function stopTurn() {
  TURN++;
  if (MIC.timer) { clearInterval(MIC.timer); MIC.timer = null; }
  MIC.finish = null;
  if (MIC.rec) { const r = MIC.rec; MIC.rec = null; r.onstop = null; try { r.state !== "inactive" && r.stop(); } catch (e) { } }
  setTrack(false);
  if (rec && listening) { rec.onend = null; try { rec.abort(); } catch (e) { } }
  listening = false; showListening(false);
}
const stopListening = stopTurn;
$("#talkMic").onclick = async () => {
  if (UPLOADING) return;                                     // still turning your words into text
  if (MIC.finish) { MIC.finish(); return; }                  // you're talking: send it now
  if (MIC.timer || listening) { micPaused = true; stopTurn(); toast("Mic paused. Tap it to talk again."); return; }
  micPaused = false; stopSpeech();
  if (!MIC.stream && STT_OK) await micOpen();
  listenTurn();
};

// ---------- My Care ----------
function renderCare() {
  const body = $("#careBody"); body.innerHTML = "";
  const pb = $("#planBadge"); pb.innerHTML = "";
  pb.append(P.plan_status === "confirmed" ? h("span", { class: "sim ok" }, "✓ Confirmed plan") : h("span", { class: "sim" }, "Not confirmed"));
  const medCard = h("div", { class: "card" }, h("div", { class: "card-h" }, "Today's medication"));
  for (const m of P.today) for (const t of m.times) {
    const [cls, label] = doseState(m, t);
    medCard.append(h("div", { class: "medrow dose" },
      h("div", { class: "pillbox" + (m.is_insulin ? " inj" : "") }, icon(m.is_insulin ? "drop" : "pill", 26, 1.6)),
      h("div", { style: "flex:1;min-width:0" }, h("h3", {}, m.name), h("div", { class: "muted" }, m.known ? h("bdi", {}, `${m.dose} ${m.unit}`) : tr("No stage today"), ` · ${t}`),
        m.taper ? h("div", { class: "muted" }, tr("Taper stage {a} of {b}, day {c}", { a: m.taper.stage_number, b: m.taper.stage_count, c: m.taper.day_in_stage })) : null,
        h("div", { class: "state " + cls }, cls === "done" ? icon("checkCircle", 18) : cls === "miss" ? icon("alert", 16) : icon("clock", 16), label)),
      m.known ? doseActions(m, t) : null));
  }
  if (P.next_injection_site?.next) medCard.append(h("div", { class: "result ok", style: "margin-top:14px" }, "Next insulin site: ", h("b", {}, P.next_injection_site.next), " ", whyChip("INJ-ROT-01")));
  body.append(h("div", { class: "lead" }, tr("Here's your day, {name}.", { name: first(P.display_name) })), medCard);
  if (P.today.length) { const wk = h("div", { class: "card" }, h("h3", {}, "My last 7 days")); body.append(wk); adherenceStrip(wk); }
  const appt = nextAppt();
  if (appt) body.append(h("div", { class: "card" }, h("div", { class: "medrow" }, h("span", { class: "badge-ic blue big" }, icon("calendar", 28)),
    h("div", { style: "flex:1;min-width:0" }, h("h3", {}, "Next Appointment"), h("div", { class: "muted" }, `${relDay(appt.date)} · ${appt.time}`), h("div", { class: "muted" }, appt.with),
      appt.place ? h("div", { class: "muted" }, appt.place) : null, appt.notes ? h("div", { class: "muted" }, appt.notes) : null),
    h("button", { class: "btn ghost small", onclick: () => editAppt(appt) }, "Change"))));
  if (P.plan.diet?.notes) body.append(h("div", { class: "card tip" }, icon("bell", 24), h("div", {}, h("b", {}, "From your plan: "), P.plan.diet.notes)));
  if (P.plan.glucose?.monitoring) {
    const inp = h("input", { class: "field", placeholder: "e.g. 126 mg/dL" }), out = h("div");
    const save = h("button", { class: "btn primary small", onclick: async () => {
      out.innerHTML = "";
      try {
        const r = await api(`/api/patients/${ME.id}/glucose`, { method: "POST", json: { text: inp.value } });
        const lv = r.evaluation.level; inp.value = "";
        out.append(h("div", { class: "result " + (lv.startsWith("hypo") ? "bad" : lv === "high" ? "warn" : "ok") },
          lv.startsWith("hypo") ? tr("Low reading. Your plan says: {action}. If you feel confused or unwell, call SAMU 190.", { action: P.plan.glucose.hypo_action }) : lv === "high" ? "Above the alert level your doctor set. Your care team will see it." : "Saved. Thank you!", " ", ...r.evaluation.rule_ids.map(whyChip)));
      } catch (e) { out.append(h("div", { class: "result bad" }, e.message)); }
    } }, "Save");
    body.append(h("div", { class: "card" }, h("div", { class: "medrow" }, h("span", { class: "badge-ic rose" }, icon("drop")), h("div", {}, h("h3", {}, "Blood sugar"), h("div", { class: "muted" }, "Type the number with its unit"))), h("div", { class: "inline" }, inp, save), out));
  }
  body.append(h("button", { class: "row-card", onclick: () => go("meal") }, h("span", { class: "badge-ic amber" }, icon("camera")), h("span", { class: "grow" }, h("div", { class: "t" }, "Scan my meal"), h("div", { class: "s" }, "Rafik checks it against your targets")), icon("chevron")));
  const times = [...new Set(P.plan.medications.flatMap(m => m.times))].sort().join(", ");
  body.append(h("div", { class: "card", style: "margin-top:12px" }, h("h3", {}, "Rafik will call you"), h("div", { class: "muted" },
    tr("For medicines at {times}", { times }) + (P.plan.schedule?.lunch_time ? tr(", at lunch ({time})", { time: P.plan.schedule.lunch_time }) : "") + (P.checkin_times_today?.length ? tr(", and around {times} to ask how you are.", { times: P.checkin_times_today.join(` ${tr("and")} `) }) : ".")),
    h("div", { class: "chips left" },
      h("button", { class: "chip", onclick: () => startCall("pill") }, icon("pill", 16), "Medicine call now"),
      h("button", { class: "chip", onclick: () => startCall("lunch") }, icon("plate", 16), "Lunch call now"))));
  body.append(h("button", { class: "row-card", onclick: openMemories },
    h("span", { class: "badge-ic blue" }, icon("spark")),
    h("span", { class: "grow" }, h("div", { class: "t" }, "What Rafik remembers"), h("div", { class: "s" }, "Learned from your calls — you can remove anything")),
    icon("chevron")));
}

// ---------- Change an appointment ----------
// Touch: the fields. Voice: the mic beside each field fills it from what you say. A spoken date or time is used only
// when it holds clear numbers ("14/12", "10:30", "10h30"); otherwise we show what we heard and let the patient pick.
// Every change is shown again and saved only after "Yes, save". Reminders follow by themselves (the scheduler reads the plan).
const latinDigits = s => s.replace(/[٠-٩]/g, d => d.charCodeAt(0) - 0x660).replace(/[۰-۹]/g, d => d.charCodeAt(0) - 0x6F0);
function spokenTime(s) {
  const m = latinDigits(s).match(/\b([01]?\d|2[0-3])\s*[:hH]\s*([0-5]\d)?(?!\d)/);
  return m ? `${m[1].padStart(2, "0")}:${m[2] || "00"}` : null;
}
function spokenDate(s, today = new Date()) {   // day/month[/year], the Tunisian order
  const m = latinDigits(s).match(/\b(\d{1,2})\s*[\/.\-]\s*(\d{1,2})(?:\s*[\/.\-]\s*(\d{2}|\d{4}))?(?!\d)/);
  if (!m) return null;
  const iso = (y, mo, d) => `${y}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
  const t = iso(today.getFullYear(), today.getMonth() + 1, today.getDate());
  let y = m[3] ? (m[3].length === 2 ? 2000 + +m[3] : +m[3]) : today.getFullYear();
  if (!m[3] && iso(y, m[2], m[1]) < t) y++;   // "3/1" said in December means next January
  const d = new Date(y, m[2] - 1, m[1]);
  return d.getMonth() === m[2] - 1 && d.getDate() === +m[1] ? iso(y, m[2], m[1]) : null;   // rejects 31/02
}
let DICT = null;
async function dictate(btn, use) {
  if (DICT) { DICT.stop(); return; }   // second tap: finished talking
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } }); }
  catch (e) { toast("Allow the microphone, or type it instead"); return; }
  const rec = new MediaRecorder(stream), chunks = [];
  const stop = () => { clearTimeout(DICT && DICT.timer); if (rec.state !== "inactive") rec.stop(); };
  const mark = on => { btn.classList.toggle("primary", on); btn.setAttribute("aria-pressed", on ? "true" : "false"); };
  rec.ondataavailable = e => chunks.push(e.data);
  rec.onstop = async () => {
    stream.getTracks().forEach(x => x.stop()); DICT = null; mark(false);
    const text = await sttUpload(new Blob(chunks, { type: rec.mimeType }));
    if (text === "off" || text === null) toast("Voice is not available right now. Please type it.");
    else if (!text) toast("Sorry, I didn't catch that. Please say it again.");
    else use(text);
  };
  rec.start(); DICT = { stop, timer: setTimeout(stop, 12000) }; mark(true);
  toast("Listening... tap the mic again when you finish.");
}
function editAppt(a, draft = a, err = "") {
  const today = new Date().toLocaleDateString("en-CA");
  const f = {
    date: h("input", { class: "field", type: "date", min: today }), time: h("input", { class: "field", type: "time" }),
    with: h("input", { class: "field", maxlength: 120 }), place: h("input", { class: "field", maxlength: 200 }),
    notes: h("textarea", { class: "field", rows: 3, maxlength: 500 }),
  };
  for (const k in f) f[k].value = draft[k] || "";   // .value, not a child text node: the page translator must never touch what was typed
  const heard = (text, what) => toast(tr("I heard \"{text}\". Please choose the {what} on the screen.", { text, what: tr(what) }));
  const voice = {
    date: t => { const d = spokenDate(t); if (d && d >= today) f.date.value = d; else heard(t, "date"); },
    time: t => { const v = spokenTime(t); if (v) f.time.value = v; else heard(t, "time"); },
    with: t => { f.with.value = t; }, place: t => { f.place.value = t; }, notes: t => { f.notes.value = (f.notes.value + " " + t).trim(); },
  };
  const LABEL = { date: "Date", time: "Time", with: "Doctor", place: "Place", notes: "Notes" };
  const row = k => {
    const id = "appt-" + k; f[k].id = id;
    return h("div", { style: "margin-top:12px" }, h("label", { for: id }, h("b", {}, LABEL[k])),
      h("div", { class: "inline", style: "margin-top:6px" }, f[k],
        h("button", { type: "button", class: "btn ghost small", "aria-label": tr("Say the {what}", { what: tr(LABEL[k]) }), "aria-pressed": "false",
          onclick: e => dictate(e.currentTarget, voice[k]) }, icon("mic", 22))));
  };
  const msg = h("div", { role: "alert", class: err ? "result bad" : "" }, err);
  sheet(h("div", {}, h("h2", { style: "margin:0 0 4px" }, "Change appointment"),
    h("div", { class: "muted" }, "Type or tap the mic and say it. You will check everything before it is saved."),
    ...Object.keys(f).map(row), h("div", { style: "height:12px" }), msg,
    h("button", { class: "btn primary", style: "margin-top:12px", onclick: () => {
      const d = { date: f.date.value, time: f.time.value, with: f.with.value.trim(), place: f.place.value.trim(), notes: f.notes.value.trim() };
      const problem = !d.date ? "Please choose a date." : d.date < today ? "The date is in the past." : !d.time ? "Please choose a time." : !d.with ? "Please write who the appointment is with." : "";
      if (problem) { msg.className = "result bad"; msg.textContent = tr(problem); return; }
      confirmAppt(a, d, LABEL);
    } }, icon("check", 20), "Check the changes")));
}
function confirmAppt(a, d, LABEL) {
  const show = (k, v) => !v ? "–" : k === "date" ? fmtDate(v) : v;
  const changed = Object.keys(LABEL).filter(k => (a[k] || "") !== d[k]);
  if (!changed.length) { closeSheet(); toast("Nothing was changed."); return; }
  const msg = h("div", { role: "alert" });
  const save = h("button", { class: "btn primary", onclick: async () => {
    save.disabled = true; msg.className = ""; msg.textContent = "";
    try {
      await api(`/api/patients/${ME.id}/appointments/${P.plan.appointments.findIndex(x => x.date === a.date && x.time === a.time)}`, { method: "PUT", json: { was: { date: a.date, time: a.time }, ...d } });
      closeSheet(); await refresh(); renderCare(); toast("Saved. Reminders updated.");
    } catch (e) {
      if (e.status === 409) { closeSheet(); await refresh(); renderCare(); toast(e.message); return; }   // someone else changed it: show the fresh one
      save.disabled = false; msg.className = "result bad"; msg.textContent = tr(e.message || "Not saved. Please try again.");   // the draft stays on screen
    }
  } }, icon("check", 20), "Yes, save");
  sheet(h("div", {}, h("h2", { style: "margin:0 0 10px" }, "Save these changes?"),
    ...changed.map(k => h("div", { class: "card", style: "margin:0 0 8px" }, h("b", {}, LABEL[k]),
      h("div", { class: "muted" }, tr("Before:"), " ", h("del", {}, show(k, a[k]))), h("div", {}, tr("Now:"), " ", h("b", {}, show(k, d[k]))))),
    msg, save, h("div", { style: "height:10px" }),
    h("button", { class: "btn ghost", onclick: () => editAppt(a, d) }, "Change something")));
  save.focus();
}

// ---------- What Rafik remembers ----------
async function openMemories() {
  const r = await api(`/api/patients/${ME.id}/memories`);
  const box = h("div", {},
    h("h2", { style: "margin:0 0 6px" }, "What Rafik remembers"),
    h("div", { class: "muted", style: "margin-bottom:14px" }, "Only everyday things you told him — never medical details. Remove anything that is wrong."));
  if (!r.memories.length) box.append(h("div", { class: "muted" }, "Nothing yet. After a call, the little things you share will appear here."));
  for (const m of r.memories) {
    box.append(h("div", { class: "medrow" },
      h("div", { style: "flex:1;min-width:0" }, h("div", {}, m.text),
        h("div", { class: "muted" }, m.status === "proposed" ? "Is this right?" : m.word_id ? "A word you use" : m.category.replace("_", " "))),
      m.status === "proposed" ? h("button", { class: "chip", onclick: async () => {
        await api(`/api/patients/${ME.id}/memories/${m.id}`, { method: "POST", json: { status: "confirmed" } });
        openMemories();
      } }, "Yes") : null,
      h("button", { class: "chip", onclick: async () => {
        await api(`/api/patients/${ME.id}/memories/${m.id}`, { method: "DELETE" });
        toast("Forgotten"); openMemories();
      } }, "Forget")));
  }
  box.append(h("button", { class: "btn quiet", onclick: closeSheet }, "Close"));
  sheet(box);
}

// ---------- Reports ----------
let LAB = null;
let REPORT_STATUS = null;
let REPORT_RENDER_ID = 0;
async function renderReports() {
  const renderId = ++REPORT_RENDER_ID;
  const body = $("#reportBody"); body.innerHTML = "";
  const file = h("input", { type: "file", accept: "image/*", capture: "environment", class: "hidden" });
  file.onchange = async () => {
    const f = file.files[0]; if (!f) return;
    REPORT_STATUS = { kind: "loading", text: "Preparing your report photo..." }; renderReports();
    const photo = await shrinkPhoto(f, 2400, true);
    const fd = new FormData(); fd.append("photo", photo, "report.jpg"); analyzeLab(fd);
  };
  const pdf = h("input", { type: "file", accept: "application/pdf", class: "hidden" });
  pdf.onchange = () => { if (pdf.files[0]) { const fd = new FormData(); fd.append("photo", pdf.files[0]); analyzeLab(fd); } };
  body.append(h("div", { class: "card" }, h("div", { class: "doc" },
    h("div", { class: "paper" }, h("b", {}, "Lab Report"), h("small", {}, "(Results)"), h("i"), h("i", { style: "width:70%" }), h("i"), h("i", { style: "width:55%" }), h("i"), LAB ? h("span", { class: "ok" }, icon("checkCircle", 30, 2)) : null),
    h("div", {}, h("div", { class: "doc-t" }, LAB ? "Your report has been uploaded." : "Got a lab report?"),
      h("div", { class: "muted", style: "margin-top:8px;font-size:14.5px" }, LAB ? "Rafik explains it in simple terms." : "Take a photo or choose a PDF, and Rafik explains each value against the targets your doctor set.")))));
  if (!LAB) {
    body.append(h("button", { class: "btn primary compact", onclick: () => file.click() }, icon("camera", 20), "Photograph my report"), file,
      h("button", { class: "btn primary compact", onclick: () => pdf.click() }, icon("upload", 20), "Choose a PDF report"), pdf,
      h("button", { class: "btn quiet", onclick: () => { const fd = new FormData(); fd.append("demo", "1"); analyzeLab(fd); } }, "Try with a sample report"));
  } else {
    if (LAB.simulated) body.append(h("div", { style: "margin:2px 0 10px" }, h("span", { class: "sim" }, "Sample report (simulated reading)")));
    const ex = h("div", { class: "msg rafik wide" }, h("div", { class: "ex-h" }, icon("speaker", 18), "Here's what your report says"));
    if (LAB.report_date || LAB.laboratory || LAB.patient_name) ex.append(h("div", { class: "muted small", style: "margin-bottom:8px" },
      [LAB.report_date && `Report date: ${LAB.report_date}`, LAB.laboratory && `Laboratory: ${LAB.laboratory}`, LAB.patient_name && `Patient: ${LAB.patient_name}`].filter(Boolean).join(" · ")));
    const LV = { above: "Above your target", below: "Below your range", within: "Within your target", info: "Ask your doctor" };
    for (const it of LAB.items) ex.append(h("div", { class: "lab" }, h("div", { class: "nm" }, h("span", {}, it.name), h("span", { class: "lv " + it.level }, LV[it.level] || it.level)),
      it.reference_range ? h("div", { class: "muted small" }, `Printed reference range: ${it.reference_range}`) : null,
      h("div", { style: "margin-top:4px" }, it.text, " ", ...(it.rule_ids || []).map(whyChip))));
    ex.append(h("div", { class: "closing" }, LAB.closing));
    body.append(h("div", { class: "msgrow top" }, h("img", { class: "avatar", src: AVATAR, alt: "" }), ex));
    body.append(h("button", { class: "btn primary", onclick: askQuestion }, icon("chat", 22), "Ask a Question"),
      h("button", { class: "btn quiet", onclick: () => { LAB = null; renderReports(); } }, "Upload another report"));
  }
  const statusState = REPORT_STATUS;
  const statusEl = statusState && h("div", { class: "result " + (statusState.kind === "error" ? "bad" : "warn"), role: "status", "aria-live": "polite" }, statusState.text);
  if (statusEl) body.append(statusEl);
  const summaryCard = h("div", { class: "card", style: "margin-top:16px" },
    h("h3", {}, "My last 14 days"),
    h("div", { class: "muted", style: "margin-bottom:12px" }, "This is what your doctor sees at your next visit."),
    h("div", { class: "statgrid" },
      h("div", { class: "stat" }, h("div", { class: "v" }, "…"), h("div", { class: "l" }, "doses confirmed taken")),
      h("div", { class: "stat" }, h("div", { class: "v" }, "…"), h("div", { class: "l" }, "check-ins with Rafik")),
      h("div", { class: "stat" }, h("div", { class: "v" }, "…"), h("div", { class: "l" }, "meals checked")),
      h("div", { class: "stat" }, h("div", { class: "v" }, "…"), h("div", { class: "l" }, "questions for your doctor"))));
  body.append(summaryCard);
  try {
    const events = await api(`/api/patients/${ME.id}/events?days=36500&kind=note`);
    if (renderId !== REPORT_RENDER_ID) return;
    const reports = events.filter(e => e.data?.kind === "lab_report").sort((a, b) => b.ts.localeCompare(a.ts));
    body.append(h("div", { class: "card", style: "margin-top:16px" }, h("h3", {}, "Previous lab reports"),
      reports.length ? h("p", { class: "muted small" }, "Select a report to view its saved results and details.") : h("p", { class: "muted" }, "Your uploaded reports will appear here.")));
    for (const report of reports) {
      const d = report.data || {}, vals = d.values || [];
      const title = vals.length
        ? `${vals.slice(0, 2).map(v => v.name).join(", ")}${vals.length > 2 ? ` + ${vals.length - 2} more` : ""}`
        : "Lab report";
      const info = h("div", { style: "margin-top:10px" },
        d.report_date || d.laboratory || d.patient_name ? h("p", { class: "muted small" }, [d.report_date && `Report date: ${d.report_date}`, d.laboratory && `Laboratory: ${d.laboratory}`, d.patient_name && `Patient: ${d.patient_name}`].filter(Boolean).join(" · ")) : null);
      if (vals.length) for (const it of vals) info.append(h("div", { class: "lab" },
        h("div", { class: "nm" }, h("span", {}, it.name), h("span", { class: "lv " + (it.level || "info") }, ({ above: "Above your target", below: "Below your range", within: "Within your target", info: "Ask your doctor" })[it.level] || it.level || "Ask your doctor")),
        it.reference_range ? h("div", { class: "muted small" }, `Printed reference range: ${it.reference_range}`) : null,
        h("div", { style: "margin-top:4px" }, it.text || `${it.name}: ${it.value} ${it.unit}.`),
        ...(it.rule_ids || []).map(whyChip)));
      else info.append(h("p", {}, d.text || "No extracted results were saved for this report."));
      if (d.simulated) info.append(h("p", { class: "sim" }, "Demo or simulated extraction"));
      body.append(h("details", { class: "card" }, h("summary", { style: "cursor:pointer" }, h("b", {}, title), ` · ${fmtTime(report.ts)}`), info));
    }
  } catch (e) { if (renderId !== REPORT_RENDER_ID) return; toast("Couldn't load previous lab reports."); }
  try {
    const S = await api(`/api/patients/${ME.id}/summary?days=14`);
    if (renderId !== REPORT_RENDER_ID) return;
    const adh = Object.values(S.adherence); const taken = adh.reduce((a, x) => a + (x.taken || 0), 0), logged = adh.reduce((a, x) => a + (x.logged || 0), 0);
    const chk = (S.symptoms && Object.values(S.symptoms)[0] || []).filter(x => x && x.value != null || typeof x === "number").length;
    summaryCard.replaceWith(h("div", { class: "card", style: "margin-top:16px" }, h("h3", {}, "My last 14 days"), h("div", { class: "muted", style: "margin-bottom:12px" }, "This is what your doctor sees at your next visit."),
      h("div", { class: "statgrid" },
        h("div", { class: "stat" }, h("div", { class: "v" }, logged ? Math.round(100 * taken / logged) + "%" : "–"), h("div", { class: "l" }, "doses confirmed taken")),
        h("div", { class: "stat" }, h("div", { class: "v" }, chk || "–"), h("div", { class: "l" }, "check-ins with Rafik")),
        h("div", { class: "stat" }, h("div", { class: "v" }, (S.meals || []).length), h("div", { class: "l" }, "meals checked")),
        h("div", { class: "stat" }, h("div", { class: "v" }, (S.questions || []).length), h("div", { class: "l" }, "questions for your doctor")))));
  } catch (e) { }
}
async function analyzeLab(fd) {
  REPORT_STATUS = { kind: "loading", text: "Reading your report..." };
  renderReports();
  const ctl = new AbortController(), timeout = setTimeout(() => ctl.abort(), 90000);
  try {
    LAB = await api(`/api/patients/${ME.id}/lab-report`, { method: "POST", body: fd, signal: ctl.signal });
    REPORT_STATUS = null;
  } catch (e) {
    LAB = null;
    REPORT_STATUS = { kind: "error", text: e.name === "AbortError"
      ? "Report scanning took too long. Check your connection and try again."
      : !e.status ? "Couldn't reach the report scanner. Check your connection and try again."
        : e.message || "We couldn't scan this report. Please try again." };
  } finally { clearTimeout(timeout); }
  renderReports();
}
function escalationSheet(esc) {
  sheet(h("div", {}, h("h2", { style: "color:var(--red)" }, esc.label || "Please get help now"), h("p", {}, esc.script), h("a", { class: "call190", href: "tel:190" }, icon("phone", 20), "Call SAMU 190")));
}
function askQuestion() {
  const ta = h("textarea", { class: "field", rows: 4, placeholder: "e.g. Why is my HbA1c above my target?" });
  sheet(h("div", {}, h("h2", {}, "Ask a question"), h("p", {}, "Rafik adds your question to the notes for your next visit, so your doctor can answer it."), ta,
    h("div", { style: "height:12px" }),
    h("button", { class: "btn primary", onclick: async () => {
      if (!ta.value.trim()) return;
      const r = await api(`/api/patients/${ME.id}/notes`, { method: "POST", json: { kind: "question_for_doctor", text: ta.value } });
      closeSheet();
      if (r.escalation) escalationSheet(r.escalation); else toast("Added to your doctor's notes");
    } }, icon("send", 20), "Send to my doctor's notes")));
  setTimeout(() => ta.focus(), 300);
}

// ---------- Family ----------
async function renderFamily() {
  const body = $("#familyBody"); body.innerHTML = "";
  const fam = P.plan.family || { name: tr("your family"), sharing: false };
  const sw = h("span", { class: "switch" + (fam.sharing ? " on" : "") });
  body.append(h("div", { class: "lead" }, "Your loved ones' view of your care, all in one place."),
    h("div", { class: "card toggle solo" }, h("span", {}, h("b", {}, tr("Share with {name}", { name: fam.name })), h("div", { class: "muted" }, `${fam.relation ? fam.relation[0].toUpperCase() + fam.relation.slice(1) + " · " : ""}${tr("fictional contact")}`)),
      h("button", { "aria-label": "Toggle sharing", onclick: async () => { await api(`/api/patients/${ME.id}/prefs`, { method: "POST", json: { family_sharing: !fam.sharing } }); await refresh(); renderFamily(); } }, sw)));
  if (!fam.sharing) { body.append(h("div", { class: "card muted" }, tr("Sharing is off. {name} sees nothing until you turn it on.", { name: fam.name }))); return; }
  let rate = "–"; const last = P.last_checkin;
  try { const S = await api(`/api/patients/${ME.id}/summary?days=7`); const a = Object.values(S.adherence); const t = a.reduce((x, y) => x + (y.taken || 0), 0), l = a.reduce((x, y) => x + (y.logged || 0), 0); rate = l ? Math.round(100 * t / l) + "%" : "–"; } catch (e) { }
  const appt = nextAppt();
  const item = (cls, ic, t, s) => h("div", { class: "card" }, h("div", { class: "medrow" }, h("span", { class: "badge-ic " + cls }, icon(ic)), h("div", {}, h("h3", {}, t), h("div", { class: "muted" }, s))));
  const quote = last ? (last.notes ? `"${String(last.notes).split("|")[0].trim()}"` : tr("Mood {m}/10, fatigue {f}/10", { m: last.mood ?? "–", f: last.fatigue ?? "–" })) : "No check-in yet";
  body.append(
    item("sage", "checkCircle", "Medication Adherence", tr("{rate} this week", { rate })),
    item("blue", "calendar", "Upcoming Appointments", appt ? `${relDay(appt.date)} · ${appt.time}` : "None planned"),
    item("sage", "chat", "Latest Check-in", quote),
    h("div", { class: "muted", style: "margin:4px 4px 14px" }, tr("{name} never sees your conversations or meal photos, only this summary.", { name: fam.name })),
    h("button", { class: "btn primary", onclick: () => {
      const ta = h("textarea", { class: "field", rows: 3, placeholder: tr("A message for {name}...", { name: fam.name }) });
      sheet(h("div", {}, h("h2", {}, tr("Message {name}", { name: fam.name })), ta, h("div", { style: "height:12px" }),
        h("button", { class: "btn primary", onclick: async () => { if (!ta.value.trim()) return; const r = await api(`/api/patients/${ME.id}/notes`, { method: "POST", json: { kind: "family_message", text: ta.value } }); closeSheet(); if (r.escalation) escalationSheet(r.escalation); else toast(tr("Message sent to {name} (demo)", { name: fam.name })); } }, icon("send", 20), "Send")));
    } }, icon("send", 22), "Send a Message"));
}

// ---------- Meal ----------
let MEAL = null, MEAL_IMG = null;
// Phone cameras give 12-50 MP photos. Shown and sent as they are, each one held 50-200 MB of decoded pixels
// on the phone, uploaded slowly and could pass the server's 8 MB limit. One decode here shrinks it to at most
// 1600 px (plenty to recognise food; re-encoding also drops the photo's location metadata).
// If the browser can't do it, the original file is used, as before.
async function shrinkPhoto(file, max = 1600, forceJpeg = false) {
  try {
    const bmp = await createImageBitmap(file);   // honours the camera's EXIF rotation
    const k = Math.min(1, max / Math.max(bmp.width, bmp.height));
    const c = document.createElement("canvas"); c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
    c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height); bmp.close();
    const blob = await new Promise(ok => c.toBlob(ok, "image/jpeg", 0.85));
    c.width = c.height = 0;   // free the canvas memory now, not at the next garbage collection
    return blob && (forceJpeg || blob.size < file.size) ? blob : file;
  } catch (e) { return file; }
}
function setMealImg(blob) { if (MEAL_IMG) URL.revokeObjectURL(MEAL_IMG); MEAL_IMG = blob ? URL.createObjectURL(blob) : null; }
function renderMeal() {
  const body = $("#mealBody"); body.innerHTML = "";
  const file = h("input", { type: "file", accept: "image/*", capture: "environment", class: "hidden" });
  const gallery = h("input", { type: "file", accept: "image/*", class: "hidden" });   // no capture: opens the photo library
  file.onchange = gallery.onchange = async (ev) => {
    const f = ev.target.files[0]; if (!f) return;
    const small = await shrinkPhoto(f); setMealImg(small);
    const fd = new FormData(); fd.append("photo", small, small === f ? f.name : "meal.jpg"); analyzeMeal(fd);
  };
  if (MEAL_IMG) body.append(h("img", { class: "photo", src: MEAL_IMG, alt: "Your meal", decoding: "async" }));
  if (!MEAL) {
    body.append(h("div", { class: "lead" }, "Show Rafik your plate."),
      h("div", { class: "card muted", style: "font-size:14.5px" }, "Rafik lists what it sees and how sure it is. You fix anything wrong, then Rafik compares the meal with the targets your doctor set: carbohydrates, salt and protein, never calories alone."),
      h("button", { class: "btn primary", onclick: () => file.click() }, icon("camera", 22), "Take a photo"), file,
      h("button", { class: "btn ghost", style: "margin-top:12px", onclick: () => gallery.click() }, icon("upload", 22), "Choose a photo"), gallery,
      h("button", { class: "btn quiet", onclick: () => { setMealImg(null); const fd = new FormData(); fd.append("demo", "1"); analyzeMeal(fd); } }, "Try the sample plate"));
    return;
  }
  if (MEAL.simulated) body.append(h("div", { style: "margin-bottom:10px" }, h("span", { class: "sim" }, "Sample plate (simulated detection)")));
  const items = MEAL.items.map(i => ({ ...i }));
  const list = h("div", { class: "card" }, h("h3", { style: "margin-bottom:6px" }, MEAL.corrected ? "Your corrected plate" : "What Rafik sees"));
  items.forEach((it, idx) => {
    const sel = h("select", { "aria-label": "food" }, h("option", { value: "unknown" }, "Something else"), ...Object.entries(FOODS).map(([id, f]) => h("option", { value: id }, f.name)));
    sel.value = FOODS[it.food_id] ? it.food_id : "unknown";
    const g = h("input", { type: "number", min: 0, step: 10, value: Math.round(it.grams || 0), "aria-label": "grams" });
    sel.onchange = () => { it.food_id = sel.value; if (FOODS[sel.value]) { g.value = FOODS[sel.value].typical_g; it.grams = +g.value; } };
    g.onchange = () => it.grams = +g.value;
    const c = Math.round((it.confidence ?? 1) * 100), low = c < 60 || it.known === false;
    list.append(h("div", { class: "food" },
      h("div", { style: "min-width:0" }, sel, h("div", { class: "conf" + (low ? " low" : "") }, h("i", { style: `width:${c}%` })),
        h("div", { class: "muted", style: "font-size:12px;margin-top:3px" }, c >= 100 ? "Confirmed by you" : low ? tr("{c}% sure, please check", { c }) : tr("{c}% sure", { c }))),
      h("div", { class: "grams" }, g, h("span", { class: "muted" }, "g")),
      h("button", { class: "x", "aria-label": "Remove", onclick: () => { items.splice(idx, 1); MEAL.items = items; renderMeal(); } }, icon("close", 18))));
  });
  list.append(h("div", { class: "chips left" },
    h("button", { class: "chip", onclick: () => { items.push({ food_id: "salad_fresh", grams: FOODS.salad_fresh ? FOODS.salad_fresh.typical_g : 100, confidence: 1 }); MEAL.items = items; renderMeal(); } }, icon("plus", 16), "Add food"),
    h("button", { class: "chip solid", onclick: async () => { MEAL = await api(`/api/patients/${ME.id}/meals/${MEAL.event_id}`, { method: "PUT", json: { items: items.map(i => ({ food_id: i.food_id, label: i.label, grams: +i.grams })) } }); MEAL.corrected = true; renderMeal(); toast("Rechecked with your corrections"); } }, icon("check", 16), "Recheck")));
  const t = MEAL.totals;
  const verdict = h("div", { class: "card" }, h("h3", {}, "Compared with your plan"),
    h("div", { class: "totals" }, h("div", {}, h("b", {}, Math.round(t.carbs_g) + " g"), h("small", {}, "carbs")), h("div", {}, h("b", {}, Math.round(t.sodium_mg)), h("small", {}, "mg sodium")), h("div", {}, h("b", {}, Math.round(t.protein_g) + " g"), h("small", {}, "protein"))));
  const IC = { over: "alert", under: "alert", ok: "checkCircle", suggest: "leaf", check: "alert" };
  for (const f of MEAL.findings) verdict.append(h("div", { class: "find " + f.level }, icon(IC[f.level] || "spark", 18), h("span", {}, f.message, " ", whyChip(f.rule_id))));
  verdict.append(h("div", { class: "muted", style: "margin-top:10px;font-size:12.5px" }, "Photo estimates can be wrong, so please check the list. Numbers come from Rafik's food table."));
  body.append(list, verdict, h("button", { class: "btn quiet", onclick: () => { MEAL = null; setMealImg(null); renderMeal(); } }, "Scan another meal"));
  if (CALL && !CALL.ended) body.append(h("button", { class: "btn ghost", onclick: () => go("talk") }, icon("chat", 20), "Back to my call with Rafik"));
}
async function analyzeMeal(fd) {
  const b = $("#mealBody"); b.innerHTML = ""; b.append(h("div", { class: "card", style: "text-align:center" }, h("div", { class: "typing center" }, h("i"), h("i"), h("i")), h("div", { class: "muted" }, "Rafik is looking at your plate...")));
  try { MEAL = await api(`/api/patients/${ME.id}/meals`, { method: "POST", body: fd }); renderMeal(); } catch (e) { toast(e.message); MEAL = null; renderMeal(); }
}

start();
