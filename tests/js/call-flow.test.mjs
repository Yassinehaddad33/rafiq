// Node checks for the call and Back-button code in patient.js, taken from the page script as it is.
// Run by tests/test_call_flow.py, or directly:  node tests/js/call-flow.test.mjs
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";
import assert from "node:assert/strict";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = fs.readFileSync(path.join(root, "app/static/patient.js"), "utf8");
const cut = (from, to) => { const a = src.indexOf(from), b = src.indexOf(to, a); assert.ok(a > 0 && b > a, from); return src.slice(a, b); };
const code = cut("// The phone's Back button", "// ---------- boot") + cut("// ---------- calls", "// chat rendering");

function page() {
  const els = {}, w = { posts: [], toasts: [], fail: false, gate: null, ringing: [], reply: { say: ["ok"], step: "ask_taken" } };
  const $ = id => els[id] ||= { value: "", textContent: "", innerHTML: "", append() { }, click() { this.onclick && this.onclick(); },
    classList: { s: new Set(), add(x) { this.s.add(x); }, remove(x) { this.s.delete(x); }, contains(x) { return this.s.has(x); } } };
  const hist = { stack: [null], i: 0, get state() { return this.stack[this.i]; },
    pushState(st) { this.stack.splice(++this.i, Infinity, st); },
    go(n) { setTimeout(() => { this.i += n; w.pop({ state: this.state }); }); } };
  const api = async (url, o = {}) => {
    if (o.method === "POST") w.posts.push(url);
    if (w.gate) await w.gate;
    if (w.fail) throw new TypeError("Failed to fetch");
    if (url.includes("ringing")) return w.ringing;
    if (url.endsWith("/calls")) return { id: "new", kind: "checkin", snapshot: "s" };
    return w.reply;
  };
  const env = { $, api, history: hist, w, window: {}, addEventListener: (t, f) => { w.pop = f; }, performance: { now: () => w.now },
    toast: m => w.toasts.push(m), tr: s => s, persona: () => "male", companionName: () => "Rafik", AV() { }, avatarState() { },
    micOpen: async () => true, micClose() { }, stopSpeech() { }, stopListening() { }, listenTurn() { w.listened = true; }, hideBoard() { }, showTyping() { },
    hideTyping() { }, setChips() { }, renderMed() { }, rafikSays() { }, renderCare() { }, consentSheet() { }, icon() { },
    addMe: () => ({ remove() { w.bubbleRemoved = true; } }), refresh: async () => { if (w.fail) throw new TypeError("Failed to fetch"); } };
  w.now = 10000;
  const make = new Function(...Object.keys(env), `let CALL = null, CURRENT = "home", ME = { id: "p" }, P = { consent_at: 1, today: [] }, LANG = "en",
    PREVIEW_AS = null, micPaused = false, STT_OK = true, BUSY = false, MUTED = false, AudioContext;
    function go(v) { CURRENT = v; syncBack(); }
    function closeSheet() { $("#sheet").classList.remove("show"); syncBack(); }
    ${code}
    return { send, startCall, hangup, pollRinging, showIncoming, go, syncBack, layers, get call() { return CALL; }, set call(c) { CALL = c; }, get view() { return CURRENT; } };`);
  const app = make(...Object.values(env));
  return { app, w, $, hist, back: async () => { if (!hist.i) return "left the app"; hist.go(-1); await tick(); await tick(); } };
}
const tick = () => new Promise(r => setTimeout(r, 5));
let passed = 0;
const test = async (name, fn) => { await fn(); passed++; console.log("ok -", name); };
const live = (kind = "checkin") => ({ id: "c", kind, snap: "s" });

await test("a decline or accept that fails never blocks the next call", async () => {
  for (const btn of ["#declineBtn", "#acceptBtn"]) {
    const { app, w, $ } = page();
    app.showIncoming(live("pill")); w.fail = true; await $(btn).onclick(); await tick();
    assert.equal(app.call, null, btn); assert.deepEqual(w.toasts, ["No connection. Please try again."]);
    w.fail = false; w.ringing = [live("pill")]; await app.pollRinging();
    assert.equal(app.call.id, "c", "rings again " + btn);
    await $("#declineBtn").onclick();
  }
});

await test("hanging up offline goes home", async () => {
  const { app, w } = page(); app.call = live(); app.go("talk"); w.fail = true;
  await app.hangup(); assert.equal(app.view, "home"); assert.equal(app.call, null);
});

await test("a double tap starts one call and sends one answer", async () => {
  const { app, w } = page();
  await Promise.all([app.startCall("checkin"), app.startCall("checkin")]);
  assert.equal(w.posts.filter(u => u.endsWith("/calls")).length, 1);
  w.now += 1000; await Promise.all([app.send("yes"), app.send("yes")]);
  w.now += 200; await app.send("yes");   // late second tap, on the next question's button
  assert.equal(w.posts.filter(u => u.endsWith("/say")).length, 1);
  w.now += 1000; await app.send("yes");
  assert.equal(w.posts.filter(u => u.endsWith("/say")).length, 2);
});

await test("a poll answered while a call starts does not replace it", async () => {
  const { app, w } = page(); let open; w.gate = new Promise(r => { open = r; }); w.ringing = [live("pill")];
  const poll = app.pollRinging(), start = app.startCall("checkin"); open(); await Promise.all([poll, start]);
  assert.equal(app.call.id, "new");
});

await test("an answer that arrives after hang-up leaves the next call alone", async () => {
  const { app, w } = page(); app.call = live(); app.go("talk"); let open; w.gate = new Promise(r => { open = r; });
  const sent = app.send("hello"), hung = app.hangup(), next = live(); app.call = next; open(); await Promise.all([sent, hung]);
  assert.equal(next.step, undefined);
});

await test("typed text survives a failed send, without listening over it", async () => {
  const { app, w, $ } = page(); app.call = live(); app.go("talk"); w.fail = true;
  $("#typeIn").value = "my chest hurts"; $("#typeForm").onsubmit({ preventDefault() { } }); await tick();
  assert.equal($("#typeIn").value, "my chest hurts"); assert.ok(w.bubbleRemoved && !w.listened);
  w.fail = false; $("#typeForm").onsubmit({ preventDefault() { } }); await tick();
  assert.equal($("#typeIn").value, "");
});

await test("Back closes the sheet, then the screen, then the app", async () => {
  const { app, $, back } = page();
  app.go("care"); $("#sheet").classList.add("show"); app.syncBack();
  await back(); assert.ok(!$("#sheet").classList.contains("show")); assert.equal(app.view, "care");
  await back(); assert.equal(app.view, "home");
  assert.equal(await back(), "left the app");
});

await test("Back goes from a meal scan to the call, then hangs up; a ringing call ignores it", async () => {
  const { app, $, back } = page();
  app.call = live("lunch"); app.go("talk"); app.go("meal");
  await back(); assert.equal(app.view, "talk"); assert.ok(app.call);
  await back(); assert.equal(app.view, "home"); assert.equal(app.call, null);
  app.go("care"); app.showIncoming(live("pill")); await back();
  assert.equal(app.view, "care"); assert.ok(app.call && $("#incoming").classList.contains("show"));
  await $("#declineBtn").onclick();
});

await test("leaving by the on-screen buttons leaves no extra Back steps", async () => {
  const { app, $, hist } = page();
  app.go("care"); $("#sheet").classList.add("show"); app.syncBack();
  $("#sheet").classList.remove("show"); app.syncBack(); app.go("home"); await tick(); await tick(); await tick();
  assert.equal(hist.i, 0);
});

console.log(`${passed} call flow checks passed`);
