// Rafiq's look, remembered on this device for each signed-in person.
// Stored in localStorage only (no health data, nothing sent to the server). Anything unknown or
// damaged is dropped and replaced by the defaults, so a bad value can never break the app.
import { CHARACTERS, OUTFITS, GLASSES, OUTFIT_COLORS, HIJAB_COLORS, HEADWEAR, SKIN_TONES, DEFAULT_PREFS } from "./catalog.js?v=16";

const KEY = "rafik_avatar_v3";
const has = (list, v) => typeof v === "string" && list.some(x => x.id === v);

export function sanitizeLook(ch, raw) {
  const out = structuredClone(DEFAULT_PREFS.looks[ch]);
  if (!raw || typeof raw !== "object") return out;
  if (has(OUTFITS[ch], raw.outfit)) out.outfit = raw.outfit;
  if (has(OUTFIT_COLORS, raw.outfitColor)) out.outfitColor = raw.outfitColor;
  if (ch === "female" && has(HEADWEAR, raw.headwear)) out.headwear = raw.headwear;
  if (has(HIJAB_COLORS, raw.hijab)) out.hijab = raw.hijab;
  if (has(GLASSES, raw.glasses)) out.glasses = raw.glasses;
  if (has(SKIN_TONES, raw.skin)) out.skin = raw.skin;
  return out;
}

export function sanitize(raw) {
  const p = structuredClone(DEFAULT_PREFS);
  if (!raw || typeof raw !== "object") return p;
  if (typeof raw.character === "string" && Object.hasOwn(CHARACTERS, raw.character)) p.character = raw.character;
  for (const ch of Object.keys(CHARACTERS)) p.looks[ch] = sanitizeLook(ch, raw.looks && raw.looks[ch]);
  return p;
}

const keyFor = user => `${KEY}:${user || "guest"}`;
export function load(user) {
  try { return sanitize(JSON.parse(localStorage.getItem(keyFor(user)) || "null")); }
  catch (e) { return sanitize(null); }
}
export function save(user, prefs) {
  try { localStorage.setItem(keyFor(user), JSON.stringify(sanitize(prefs))); return true; }
  catch (e) { return false; }   // private mode or storage full: the look still applies for this visit
}
