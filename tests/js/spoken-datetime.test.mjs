// Node checks for how patient.js reads a spoken date or time when an appointment is changed by voice.
// Run by tests/test_appointment_edit.py, or directly:  node tests/js/spoken-datetime.test.mjs
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";
import assert from "node:assert/strict";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = fs.readFileSync(path.join(root, "app/static/patient.js"), "utf8");
const start = src.indexOf("const latinDigits"), end = src.indexOf("let DICT");
assert.ok(start > 0 && end > start, "spoken date/time functions not found in patient.js");
const { spokenTime, spokenDate } = new Function(src.slice(start, end) + "\nreturn { spokenTime, spokenDate };")();

const dec = new Date(2026, 11, 5);   // 5 December 2026
let passed = 0;
const test = (name, fn) => { fn(); passed++; console.log("ok -", name); };

test("clear times are read", () => {
  assert.equal(spokenTime("à 10h30"), "10:30");
  assert.equal(spokenTime("10:30"), "10:30");
  assert.equal(spokenTime("vers 9h"), "09:00");
  assert.equal(spokenTime("14 h 15"), "14:15");
  assert.equal(spokenTime("على ١٠:٣٠"), "10:30");   // Arabic-Indic digits
});

test("unclear times are left for the patient to pick", () => {
  for (const s of ["à dix heures", "الصباح", "10", "25:00", "10:75", "le 14/12"]) assert.equal(spokenTime(s), null, s);
});

test("clear dates are read day first", () => {
  assert.equal(spokenDate("le 14/12", dec), "2026-12-14");
  assert.equal(spokenDate("14.12.2026", dec), "2026-12-14");
  assert.equal(spokenDate("3/1", dec), "2027-01-03");   // already past this year: next year
  assert.equal(spokenDate("١٤/١٢", dec), "2026-12-14");
});

test("impossible or unclear dates are refused", () => {
  for (const s of ["31/02", "14/13", "mardi prochain", "10:30", "غدوة"]) assert.equal(spokenDate(s, dec), null, s);
});

console.log(`${passed} passed`);
