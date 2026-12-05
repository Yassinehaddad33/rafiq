// Node checks for the lip-sync mouth shapes (app/static/avatar/voice-sync.js).
// Run by tests/test_avatar_25d.py, or directly:  node tests/js/voice-sync.test.mjs
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const code = fs.readFileSync(path.join(root, "app/static/avatar/voice-sync.js"), "utf8");
let now = 0;
const win = { addEventListener() { }, performance: { now: () => now } };
win.window = win;
vm.runInNewContext(code, win);
const VS = win.RafikVoiceSync;
let passed = 0;
const test = (name, fn) => { fn(); passed++; console.log("ok -", name); };
const at = (text, i, level = 0.3) => { win.RAFIK_SPEECH = { text, est: true, at: 1, from: 0, bound: true }; now = 1 + (i / 13) * 1000 + 1; return VS.viseme(level); };

test("consonants take the shape of the vowel next to them", () => {
  assert.equal(at("bonjour", 3), "u");     // j before "ou"
  assert.equal(at("mama", 0), "mbp");      // closed lips always show
  assert.equal(at("salut", 0), "a");       // s before a
});

test("throat letters are not open vowels; consonants alone follow loudness", () => {
  assert.equal(VS.visemeAt("ع", 0), "cons");
  assert.equal(VS.visemeAt("ح", 0), "cons");
  assert.equal(at("كتب", 1, 0.05), "rest");
  assert.equal(at("كتب", 1, 0.6), "a");
});

test("browser voice without word timings: the mouth follows a rhythm, never freezes on the first word", () => {
  win.RAFIK_SPEECH = { text: "hello there my friend", est: true, at: 1, from: 0 };   // no boundary event ever came
  now = 5000;
  assert.equal(VS.viseme(0.05), "rest");
  assert.equal(VS.viseme(0.6), "a");
});

test("Arabic letters keep their own mouth shapes", () => {
  assert.equal(VS.visemeAt("ي", 0), "e");
  assert.equal(VS.visemeAt("و", 0), "u");
  assert.equal(VS.visemeAt("م", 0), "mbp");
  assert.equal(VS.visemeAt("ف", 0), "fv");
});

test("the voice is still on its way: mouth shut and still, no fake talking", () => {
  win.RAFIK_PLAYER = { paused: true };
  win.RAFIK_SPEECH = null;                                        // the voice request hasn't answered yet
  assert.equal(VS.viseme(0.6), "rest");
  assert.equal(VS.level(1.3), 0);
  win.RAFIK_SPEECH = { align: { chars: "", start: [], end: [] }, text: "salut", player: true };   // stream not started
  assert.equal(VS.viseme(0.6), "rest");
  win.RAFIK_SPEECH = { text: "hello there", est: true, at: 1, from: 0 };   // the browser's own voice: not the player
  assert.equal(VS.viseme(0.6), "a");
  win.RAFIK_PLAYER = undefined;
});

console.log(`${passed} voice sync checks passed`);
