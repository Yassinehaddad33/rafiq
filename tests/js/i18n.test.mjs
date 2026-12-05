// Node checks for the interface languages in i18n.js. Run by tests/test_i18n.py, or directly:  node tests/js/i18n.test.mjs
import { fileURLToPath } from "node:url";
import path from "node:path";
import fs from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "..");
const src = fs.readFileSync(path.join(root, "app/static/i18n.js"), "utf8");
const load = stored => {
  const store = stored == null ? {} : { rafik_lang: stored };
  const ctx = { localStorage: { getItem: k => store[k] ?? null, setItem: (k, v) => { store[k] = v; } }, document: { documentElement: {} } };
  vm.createContext(ctx);
  vm.runInContext(src + "\nthis.api = { I18N, tr, setUiLang, get UI() { return UI; } };", ctx);
  return { ...ctx.api, store };
};

const { I18N } = load();
const noFr = Object.keys(I18N.ar).filter(k => I18N.fr[k] == null);
assert.deepEqual(noFr, [], "strings translated to Derja but not to French");

const a = load();   // first visit: Derja shown, but nothing is remembered as a choice
assert.equal(a.UI, "ar");
assert.equal(a.store.rafik_lang, undefined);
a.setUiLang("fr");
assert.equal(a.store.rafik_lang, undefined, "following the account's language is not a choice");
a.setUiLang("en", true);
assert.equal(a.store.rafik_lang, "en", "a picked language is remembered");

const b = load("fr");   // the picked language sticks on the next page
assert.equal(b.UI, "fr");
assert.equal(b.tr("Settings"), "Réglages");
console.log("ok - i18n");
