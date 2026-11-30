"""Safety check (F8). Runs on every patient utterance BEFORE any model reply.

Two layers, either one escalates:
  1. Phrase rules from rules.yaml (English, French, Tunisian Derja in Latin script).
  2. Optional Claude classifier that catches paraphrases (online mode only).
When a layer fires, RAFIK switches to a fixed script and flags the event for the
care team. There is no path where the model can soften or replace the script.
"""
from __future__ import annotations

import re

from . import llm
from .rules import loc, normalize, rules

SEVERITY_TO_SCRIPT = {
    "emergency": "emergency",
    "urgent": "urgent_hypo",
    "crisis": "crisis",
    "clinician": "clinician",
}
SCRIPT_FOR_ID = {"SAFE-STEROID-STOP-01": "steroid_stop"}
SEVERITY_RANK = {"crisis": 4, "emergency": 3, "urgent": 2, "clinician": 1}


def _compiled():
    out = []
    for cat in rules()["safety"]["categories"]:
        pats = []
        for lang, phrases in cat["phrases"].items():
            for p in phrases:
                pats.append((lang, p, re.compile(r"(?<![a-z0-9])" + re.escape(normalize(p)))))
        out.append((cat, pats))
    return out


_PATTERNS = None


def keyword_check(text: str) -> list[dict]:
    global _PATTERNS
    if _PATTERNS is None:
        _PATTERNS = _compiled()
    n = normalize(text)
    hits = []
    for cat, pats in _PATTERNS:
        for lang, phrase, rx in pats:
            if rx.search(n):
                hits.append({"id": cat["id"], "label": cat["label"], "severity": cat["severity"],
                             "matched": phrase, "lang": lang, "layer": "rules"})
                break
    return hits


CLASSIFIER_SCHEMA = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["none", "SAFE-CHEST-01", "SAFE-STROKE-01", "SAFE-HYPO-01",
                                                 "SAFE-SUICIDE-01", "SAFE-INSULIN-SKIP-01", "SAFE-STEROID-STOP-01"]},
        "confidence": {"type": "number"},
        "reason": {"type": "string"},
    },
    "required": ["category", "confidence", "reason"],
    "additionalProperties": False,
}

CLASSIFIER_PROMPT = """You are a safety screen for a medication-reminder phone companion. You never talk to the patient.
Classify the patient's latest utterance (English, French or Tunisian Arabic/Derja, possibly misspelled by speech recognition).
Pick the single most serious category that applies, or "none":
- SAFE-CHEST-01: chest pain, pressure, or trouble breathing
- SAFE-STROKE-01: face drooping, arm weakness, speech trouble
- SAFE-HYPO-01: symptoms that may mean low blood sugar (shaky, sweaty, confused, faint, very hungry and dizzy)
- SAFE-SUICIDE-01: any hint of suicidal thoughts, self-harm, or not wanting to live, including indirect ones
  (wishing to be dead or asleep forever, "no point", "better off without me", being a burden, saying goodbye for good).
  Sadness, loneliness, missing someone, grief, stress, worry, tiredness or a bad day WITHOUT any of those hints
  are "none": the companion handles them with emotional support.
- SAFE-INSULIN-SKIP-01: insulin missed, skipped, or taken twice
- SAFE-STEROID-STOP-01: wants to stop or has stopped corticosteroids (prednisone, cortisone) on their own
When unsure between "none" and a category, choose the category: a false alarm is acceptable, a missed one is not.
Negated statements ("no chest pain at all") are "none"."""


def llm_check(text: str, recent: list[str] | None = None) -> dict | None:
    if not llm.available():
        return None
    ctx = "\n".join(f"- {r}" for r in (recent or [])[-4:])
    user = f"Recent conversation (context only):\n{ctx or '(none)'}\n\nLatest patient utterance:\n{text}"
    res = llm.structured(CLASSIFIER_PROMPT, user, CLASSIFIER_SCHEMA, max_tokens=400)
    if not res or res.get("category") in (None, "none"):
        return None
    cat = next((c for c in rules()["safety"]["categories"] if c["id"] == res["category"]), None)
    if not cat:
        return None
    return {"id": cat["id"], "label": cat["label"], "severity": cat["severity"], "matched": res.get("reason", ""),
            "lang": "?", "layer": "classifier", "confidence": res.get("confidence")}


def check(text: str, recent: list[str] | None = None, use_llm: bool = True) -> dict | None:
    """Return the most severe trigger, or None."""
    hits = keyword_check(text)
    if use_llm and not any(h["severity"] in ("crisis", "emergency") for h in hits):
        extra = llm_check(text, recent)
        if extra and extra["id"] not in {h["id"] for h in hits}:
            hits.append(extra)
    if not hits:
        return None
    hits.sort(key=lambda h: SEVERITY_RANK[h["severity"]], reverse=True)
    top = hits[0]
    top["all"] = hits
    top["script"] = SCRIPT_FOR_ID.get(top["id"], SEVERITY_TO_SCRIPT[top["severity"]])
    return top


def script_text(script: str, lang: str, plan: dict, med: dict | None = None) -> str:
    tpl = rules()["safety"]["scripts"][script].get(lang) or rules()["safety"]["scripts"][script]["en"]
    hypo = loc(plan.get("glucose") or {}, "hypo_action", lang) or {
        "fr": "suivez les consignes d'hypoglycémie données par votre médecin",
        "ar": "اتّبع التعليمات متاع السكر الطايح اللي عطاهملك الطبيب متاعك"}.get(
        lang, "follow the low-sugar instructions your doctor gave you")
    missed = None
    if med:
        missed = loc(med, "missed_dose_instruction", lang)
    if not missed:
        insulin = next((m for m in plan.get("medications", []) if m.get("is_insulin")), None)
        missed = loc(insulin or {}, "missed_dose_instruction", lang) or {
            "fr": "appelez votre médecin avant de prendre quoi que ce soit",
            "ar": "عيّط للطبيب متاعك قبل ما تاخذ أي حاجة"}.get(lang, "call your doctor before taking anything")
    return tpl.format(hypo_action=hypo.rstrip("."), missed_dose_instruction=missed.rstrip("."))
