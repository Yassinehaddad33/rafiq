// Node checks for the 2.5D companion's data: the catalog and the preference store.
// Run by tests/test_avatar_25d.py, or directly:  node tests/js/avatar25d.test.mjs
import { pathToFileURL, fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";
import assert from "node:assert/strict";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const mod = p => import(pathToFileURL(path.join(root, "app/static/avatar", p)).href);
const mem = new Map();
globalThis.localStorage = { getItem: k => (mem.has(k) ? mem.get(k) : null), setItem: (k, v) => mem.set(k, String(v)), removeItem: k => mem.delete(k) };

const C = await mod("catalog.js");
const P = await mod("prefs.js");
let passed = 0;
const test = (name, fn) => { fn(); passed++; console.log("ok -", name); };

test("male and female characters, each with outfits in all four categories", () => {
  assert.deepEqual(Object.keys(C.CHARACTERS).sort(), ["female", "male"]);
  for (const ch of ["male", "female"]) for (const cat of C.CATEGORIES) assert.ok(C.OUTFITS[ch].some(o => o.cat === cat.id), `${ch} ${cat.id}`);
});

test("every outfit in the catalog has its picture", () => {
  for (const ch of ["male", "female"]) for (const o of C.OUTFITS[ch]) assert.ok(fs.existsSync(path.join(root, "app/static/avatar/art", ch, `body_${o.id}.webp`)), `${ch} ${o.id}`);
});

test("ten expressions, each shown by a drawn head", () => {
  assert.equal(C.EXPRESSIONS.length, 10);
  for (const ch of ["male", "female"]) for (const e of C.EXPRESSIONS) assert.ok(fs.existsSync(path.join(root, "app/static/avatar/art", ch, `head_${e.head}.webp`)), `${ch} ${e.id}`);
});

test("the action panel offers the required actions", () => {
  const ids = C.GESTURES.map(g => g.id);
  for (const need of ["wave", "dance", "laugh", "clap", "nod", "thumbsUp", "celebrate", "goodbye"]) assert.ok(ids.includes(need), need);
});

test("damaged or hostile preferences fall back to safe defaults", () => {
  assert.deepEqual(P.sanitize(null), C.DEFAULT_PREFS);
  assert.deepEqual(P.sanitize("<script>"), C.DEFAULT_PREFS);
  const p = P.sanitize({ character: "robot", looks: { male: { outfit: "__proto__", outfitColor: "javascript:x", glasses: "<img>", chechia: "navy" } } });   // an old saved chechia is simply dropped
  assert.equal(p.character, "male");
  assert.equal(p.looks.male.outfit, C.DEFAULT_PREFS.looks.male.outfit);
  assert.equal(p.looks.male.outfitColor, "original");
  assert.equal(p.looks.male.glasses, "none");
  assert.equal(p.looks.male.chechia, undefined);
});

test("outfits stay with the character they belong to", () => {
  assert.equal(P.sanitizeLook("male", { outfit: "kaftan_teal" }).outfit, "jebba_white");
  assert.equal(P.sanitizeLook("female", { outfit: "suit_black" }).outfit, "dress_cream");
  assert.equal(P.sanitizeLook("female", { outfit: "blazer_navy", hijab: "sage" }).hijab, "sage");
});

test("the look is remembered per person on this device", () => {
  const p = P.sanitize(null); p.character = "female"; p.looks.female.outfit = "kaftan_burgundy";
  assert.ok(P.save("pat_a", p));
  assert.equal(P.load("pat_a").looks.female.outfit, "kaftan_burgundy");
  assert.equal(P.load("pat_b").character, "male");
  const real = globalThis.localStorage; globalThis.localStorage = { getItem() { throw new Error("blocked"); }, setItem() { throw new Error("blocked"); } };
  assert.equal(P.save("pat_a", p), false);
  assert.deepEqual(P.load("pat_a"), C.DEFAULT_PREFS);
  globalThis.localStorage = real;
});

console.log(`\n${passed} avatar checks passed`);
