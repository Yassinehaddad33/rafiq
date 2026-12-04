// Shared helpers for the RAFIK demo pages.
const params = new URLSearchParams(location.search);
// A ?token= link (the demo buttons) lasts for this tab only, so it never replaces a real sign-in.
if (params.get("token")) sessionStorage.setItem("rafik_token", params.get("token"));
const TOKEN = sessionStorage.getItem("rafik_token") || localStorage.getItem("rafik_token") || "";

async function api(path, opts = {}) {
  const headers = Object.assign({ "X-Rafik-Token": TOKEN }, opts.headers || {});
  if (opts.json !== undefined) { headers["Content-Type"] = "application/json"; opts.body = JSON.stringify(opts.json); }
  const r = await fetch(path, Object.assign({}, opts, { headers }));
  const ct = r.headers.get("content-type") || "";
  const data = ct.includes("json") ? await r.json() : await r.text();
  if (r.status === 401 && !path.startsWith("/api/auth/")) { signOut(); throw new Error("Please sign in again"); }
  if (!r.ok) {
    const d = data && data.detail;
    const e = new Error((d && (d.message || (typeof d === "string" ? d : null))) || r.statusText);
    e.status = r.status; e.data = data; throw e;
  }
  return data;
}

function signOut() { localStorage.removeItem("rafik_token"); localStorage.removeItem("rafik_role"); sessionStorage.removeItem("rafik_token"); location.href = "/"; }

const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
// Pages that load i18n.js get their interface text translated (see tr there); others stay as written.
const T = s => (typeof tr === "function" ? tr(s) : s);
const T_ATTR = ["title", "placeholder", "aria-label", "alt"];
function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (k === "class") el.className = v;
    else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "html") el.innerHTML = v;
    else if (v !== false && v != null) el.setAttribute(k, T_ATTR.includes(k) ? T(v) : v);
  }
  for (const kid of kids.flat()) if (kid != null && kid !== false) el.append(kid.nodeType ? kid : document.createTextNode(T(kid)));
  return el;
}
const fmtTime = iso => new Date(iso).toLocaleString([], { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
const fmtDay = d => new Date(d + "T12:00:00").toLocaleDateString([], { day: "numeric", month: "short" });
function closePops() { for (const p of $$(".pop")) p.parentNode && p.parentNode.removeChild(p); }

// "why?" chips: show the rule and its source.
let RULES = null;
async function loadRules() { if (!RULES) RULES = (await api("/api/rules")).rules; return RULES; }
function ruleChips(ids) {
  return h("span", {}, ...(ids || []).map(id => h("button", { class: "chip", type: "button", title: "Why? Show the rule and its source", onclick: e => showRule(id, e) }, id)));
}
async function showRule(id, ev) {
  ev.stopPropagation();
  const rules = await loadRules();
  const r = rules[id];
  closePops();
  const pop = h("div", { class: "pop" },
    h("b", {}, id),
    h("div", {}, r ? r.rule : "Unknown rule"),
    r ? h("div", { class: "muted small", style: "margin-top:6px" }, "Source: " + r.source_text) : null,
    r && r.status ? h("div", { class: "small", style: "margin-top:4px" }, "Status: " + r.status) : null);
  document.body.append(pop);
  const x = Math.min(ev.clientX, innerWidth - 400), y = Math.min(ev.clientY + 12, innerHeight - pop.offsetHeight - 10);
  pop.style.left = Math.max(8, x) + "px"; pop.style.top = y + "px";
  setTimeout(() => document.addEventListener("click", closePops, { once: true }), 0);
}

async function statusBadges(el) {
  try {
    const s = await api("/api/status");
    const online = s.ai_status === "configured";
    const aiLabel = online ? `${s.ai_provider} configured` : "Offline mode (no AI key)";
    el.append(
      h("span", { class: "badge " + (online ? "ok" : "sim"), title: `${aiLabel}${s.model ? ` · ${s.model}` : ""}` }, aiLabel),
      h("span", { class: "badge " + (s.phone_calls === "twilio" ? "ok" : "sim"), title: s.phone_calls }, s.phone_calls === "twilio" ? "Phone calls: Twilio" : "Calls: in-app (simulated)"),
      h("span", { class: "badge", title: "Version of the rule file" }, "Rules " + s.rules_version));
  } catch (e) { /* ignore */ }
}
const SEVERITY = { crisis: ["critical", "Crisis"], emergency: ["critical", "Emergency"], urgent: ["serious", "Urgent"], clinician: ["warning", "For clinician"] };
function severityTag(sev) {
  const [cls, label] = SEVERITY[sev] || ["warning", sev];
  return h("span", { class: "status " + cls }, h("span", { class: "dot" }), (cls === "critical" ? "⚠ " : "! ") + label);
}
