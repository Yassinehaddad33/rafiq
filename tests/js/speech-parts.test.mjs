// Node checks for how patient.js cuts Rafik's answer into spoken parts for ElevenLabs.
// Run by tests/test_speech.py, or directly:  node tests/js/speech-parts.test.mjs
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";
import assert from "node:assert/strict";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = fs.readFileSync(path.join(root, "app/static/patient.js"), "utf8");
// the two pure functions, taken from the page script as they are
const start = src.indexOf("const PART_MIN"), end = src.indexOf("window.RafikSpeechParts");
assert.ok(start > 0 && end > start, "speech part functions not found in patient.js");
const { speechParts } = new Function(src.slice(start, end) + "\nreturn { speechParts, sentencesOf };")();

let passed = 0;
const test = (name, fn) => { fn(); passed++; console.log("ok -", name); };
const texts = parts => parts.map(p => p.text);

test("nothing is lost or reordered", () => {
  const lines = ["Hello Amira, it's Rafik.", "It's 08:00, time for your Metformin: 1000 mg, as Dr. Karim prescribed.", "Have you taken it?"];
  assert.equal(texts(speechParts(lines)).join(" "), lines.join(" "));
});

test("a number or an abbreviation is never cut in two", () => {
  const parts = texts(speechParts(["Your Prednisone is 2.5 mg today, as Dr. Karim prescribed. Have you taken it?"]));
  assert.ok(parts.every(p => !/\b2\.$/.test(p) && !/^5 mg/.test(p)), parts.join(" | "));
  assert.ok(parts.some(p => p.includes("2.5 mg")) && parts.some(p => p.includes("Dr. Karim")), parts.join(" | "));
});

test("tiny sentences are merged, so ElevenLabs never gets a lone word", () => {
  const parts = speechParts(["Great.", "Well done.", "Is there anything else you'd like to tell me today, Amira?"]);
  assert.ok(parts.every(p => p.text.length >= 10), texts(parts).join(" | "));
  assert.ok(parts.length <= 2);
});

test("a long sentence is split at a comma, below the browser voice's ~15 s limit", () => {
  const long = "I know the last few days have been hard, with the stiffness in the mornings, the tiredness after lunch, " +
    "the trips to the pharmacy and the clinic, and all the waiting, so I'm really glad you picked up today, Amira.";
  const parts = speechParts([long]);
  assert.ok(parts.length >= 2 && parts.every(p => p.text.length <= 180), texts(parts).join(" | "));
  assert.equal(texts(parts).join(" "), long);
});

test("each part knows the last line it reveals, in order", () => {
  const parts = speechParts(["First line here, said kindly to you.", "Second line here, also said kindly.", "And a third line, to finish properly?"]);
  const upto = parts.map(p => p.upto);
  assert.deepEqual(upto, [...upto].sort((a, b) => a - b));
  assert.equal(upto[upto.length - 1], 2);
});

test("Arabic question and comma marks are sentence and pause boundaries", () => {
  const parts = speechParts(["عسلامة يا أميرة، أنا رفيق. شنيّة أحوالك اليوم؟ نحب نسمع منك شوية على نهارك وعلى العايلة."]);
  assert.equal(texts(parts).join(" "), "عسلامة يا أميرة، أنا رفيق. شنيّة أحوالك اليوم؟ نحب نسمع منك شوية على نهارك وعلى العايلة.");
});

console.log(`${passed} speech part checks passed`);
