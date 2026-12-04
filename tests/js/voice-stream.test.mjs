// Node checks for the streaming voice player in patient.js (Eleven v4 Turbo over the Text to Dialogue
// WebSocket), taken from the page script as it is, with fake MediaSource, WebSocket and <audio> player.
// Run by tests/test_voice_stream.py, or directly:  node tests/js/voice-stream.test.mjs
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";
import assert from "node:assert/strict";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = fs.readFileSync(path.join(root, "app/static/patient.js"), "utf8");
const a = src.indexOf("let EL_STREAM"), b = src.indexOf("function speak(", a);
assert.ok(a > 0 && b > a, "streaming player not found in patient.js");
const code = src.slice(a, b);
const tick = () => new Promise(r => setTimeout(r, 5));
const b64 = n => Buffer.alloc(n, 1).toString("base64");

function page(session = { url: "wss://x", voice_id: "v", voice_settings: {}, texts: ["Hello there.", "How are you?"] }, httpStatus = 200, who = "male") {
  const w = { sockets: [], appended: [], said: [], finished: 0, from: [], ended: false };
  class SB {
    constructor() { this.updating = false; this.total = 0; this.h = []; }
    get buffered() { const t = this.total; return { length: t ? 1 : 0, end: () => t }; }
    addEventListener(_, f) { this.h.push(f); }
    appendBuffer(bytes) { this.updating = true; w.appended.push(bytes.length); setTimeout(() => { this.total += bytes.length / 1000; this.updating = false; this.h.forEach(f => f()); }); }
  }
  class MS {
    constructor() { this.readyState = "closed"; w.ms = this; }
    addEventListener(_, f) { setTimeout(() => { this.readyState = "open"; f(); }); }
    addSourceBuffer() { return (w.sb = new SB()); }
    endOfStream() { this.readyState = "ended"; w.ended = true; PLAYER.duration = w.sb.total; }
  }
  class WS {
    constructor(url) { this.url = url; this.sent = []; w.sockets.push(this); setTimeout(() => this.onopen && this.onopen()); }
    send(m) { this.sent.push(JSON.parse(m)); }
    close() { if (this.closed) return; this.closed = true; setTimeout(() => this.onclose && this.onclose()); }
    msg(m) { this.onmessage({ data: JSON.stringify(m) }); }
  }
  const PLAYER = { currentTime: 0, duration: NaN, play() { w.playing = true; return Promise.resolve(); }, pause() { w.playing = false; } };
  const fetch = async (_, o) => (w.asked = JSON.parse(o.body), { ok: httpStatus === 200, status: httpStatus, json: async () => session, text: async () => "off" });
  const env = { MediaSource: Object.assign(MS, { isTypeSupported: () => true }), WebSocket: WS, PLAYER, fetch,
    URL: { createObjectURL: () => "blob:x", revokeObjectURL() { } }, window: (w.win = { MediaSource: MS }), console: { warn() { } },
    TOKEN: "t", LANG: "en", persona: () => who, VOICE_WAIT_MS: 200, finishSpeech: () => { w.finished++; } };
  const make = new Function(...Object.keys(env), `let GEN = 1, AUDIO = null;
    ${code}
    return { streamParts, interrupt() { GEN++; if (STREAM) { STREAM.ws.close(); STREAM = null; } }, get gen() { return GEN; }, get on() { return EL_STREAM; } };`);
  const app = make(...Object.values(env));
  const parts = session.texts.map((text, i) => ({ text, upto: i }));
  const run = () => app.streamParts(parts, app.gen, upto => w.said.push(upto), k => w.from.push(k));
  return { app, w, PLAYER, run };
}
const align = (text) => ({ chars: [...text], char_start_times_ms: [...text].map((_, i) => i * 10), char_durations_ms: [...text].map(() => 10) });

let passed = 0;
const test = async (name, fn) => { await fn(); passed++; console.log("ok -", name); };

await test("sends one voice, the whole answer, then flush and close", async () => {
  const { w, run } = page(); run(); await tick(); await tick();
  const sent = w.sockets[0].sent;
  assert.deepEqual(sent[0].voices, ["v"]);
  assert.deepEqual(sent.slice(1, 3).map(m => m.inputs[0].text), ["Hello there. ", "How are you? "]);
  assert.deepEqual(sent.slice(3), [{ flush: true }, { close_socket: true }]);
  assert.ok(!JSON.stringify(sent).includes("xi_api_key"), "the browser never sends a key");
});

await test("asks for the voice of the companion on screen", async () => {
  for (const who of ["male", "female"]) {
    const { w, run } = page(undefined, 200, who); run(); await tick();
    assert.equal(w.asked.companion, who); assert.equal(w.asked.lang, "en");
  }
});

await test("chunks are appended in order, playback starts, the end finishes the turn", async () => {
  const { w, PLAYER, run } = page(); run(); await tick(); await tick();
  const ws = w.sockets[0];
  ws.msg({ audio: b64(100), alignment: align("Hello there. ") });
  ws.msg({ audio: b64(200), alignment: align("How are you? ") });
  await tick(); await tick();
  assert.deepEqual(w.appended, [100, 200]); assert.ok(w.playing, "plays once 0.25 s is buffered");
  ws.msg({ is_final_audio_for_turn: true }); ws.msg({ is_final: true }); await tick(); await tick();
  assert.ok(w.ended, "stream ended"); PLAYER.onended(); await tick();
  assert.equal(w.finished, 1); assert.deepEqual(w.from, []); assert.ok(w.said.includes(Infinity));
});

await test("an interruption drops late chunks and closes the socket", async () => {
  const { app, w, run } = page(); run(); await tick(); await tick();
  const ws = w.sockets[0];
  ws.msg({ audio: b64(300), alignment: align("Hello there. ") }); await tick(); await tick();
  app.interrupt(); ws.msg({ audio: b64(400) }); await tick(); await tick();
  assert.deepEqual(w.appended, [300]); assert.ok(ws.closed);
  assert.equal(w.finished, 0); assert.deepEqual(w.from, [], "nothing else is said for the old answer");
});

await test("an error before any sound hands the answer to the per-part voice", async () => {
  const { w, run } = page(); run(); await tick(); await tick();
  w.sockets[0].msg({ error: "voice_not_found", message: "x", code: 1008 }); await tick();
  assert.deepEqual(w.from, [0]); assert.ok(w.sockets[0].closed);
});

await test("no sound in time hands the answer to the per-part voice", async () => {
  const { w, run } = page(); run(); await new Promise(r => setTimeout(r, 260));
  assert.deepEqual(w.from, [0]);
});

await test("streaming off on the server: per-part voice now and for the next answers", async () => {
  const { app, w, run } = page(undefined, 503); await run();
  assert.deepEqual(w.from, [0]); assert.equal(app.on, false);
});

await test("no voice for this language: the fallback says it, streaming stays on for the others", async () => {
  const { app, w, run } = page(undefined, 422); await run();
  assert.deepEqual(w.from, [0]); assert.equal(app.on, true); assert.equal(w.sockets.length, 0);
});

await test("a connection lost mid-answer plays what arrived, then says the missing parts", async () => {
  const { w, PLAYER, run } = page(); run(); await tick(); await tick();
  const ws = w.sockets[0];
  ws.msg({ audio: b64(300), alignment: align("Hello there. ") }); await tick(); await tick();
  ws.close(); await tick(); await tick();
  assert.ok(w.ended, "what arrived is played to its end"); assert.deepEqual(w.from, []);
  PLAYER.onended(); await tick();
  assert.deepEqual(w.from, [1], "the second part, which never arrived, is said next");
});

await test("lip-sync timings line up whether ElevenLabs counts them per chunk or from the start", async () => {
  const timed = (text, t0) => ({ chars: [...text], char_start_times_ms: [...text].map((_, i) => t0 + i * 30), char_durations_ms: [...text].map(() => 30) });
  for (const second of [0, 400]) {   // 0: each chunk starts at 0; 400: counted from the start of the answer
    const { w, run } = page(); run(); await tick(); await tick();
    const ws = w.sockets[0];
    ws.msg({ audio: b64(400), alignment: timed("Hello there. ", 0) });
    await tick(); await tick();
    ws.msg({ audio: b64(400), alignment: timed("How are you? ", second) });
    await tick(); await tick();
    const a = w.win.RAFIK_SPEECH.align;
    assert.equal(a.start[13], 400, `second chunk lands at 0.4 s (timings from ${second})`);
  }
});

console.log(`${passed} voice stream checks passed`);
