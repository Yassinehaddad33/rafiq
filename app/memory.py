"""Conversation memory: small non-clinical facts Rafik learns from calls.

Extraction runs once when a call ends. A candidate must be in a non-clinical
category, quote a verbatim sentence from the transcript, and clear a confidence
threshold. Memory never feeds safety, doses or rules; it only adds warm context
to the conversation prompt. Patients can review, confirm and forget.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone

from . import db, llm
from .rules import normalize

CATEGORIES = {"family", "routine", "preference", "language", "dislike", "important_date",
              "activity", "food", "work", "place"}
MIN_CONFIDENCE = 0.7
AUTO_CONFIRM = 0.85
MAX_ACTIVE = 30
PROMPT_LIMIT = 8
TTL_DAYS = 180

# Memory must never become a shadow clinical record. Category whitelist plus this
# guard; doses and safety stay in rules.yaml and safety.py.
CLINICAL_RE = re.compile(
    r"\b(mg|units?|doses?|dosage|insulin|prednison\w*|cortison\w*|metformin|medic\w*|m[eé]dicament\w*|"
    r"diagnos\w*|prescri\w*|treatment|traitement|symptom\w*|glucose|blood sugar|tension)\b", re.I)

MEMORY_SCHEMA = {
    "type": "object",
    "properties": {"memories": {"type": "array", "items": {
        "type": "object",
        "properties": {
            "category": {"type": "string", "enum": sorted(CATEGORIES)},
            "text": {"type": "string"},
            "quote": {"type": "string"},
            "confidence": {"type": "number"},
        },
        "required": ["category", "text", "quote", "confidence"],
        "additionalProperties": False}}},
    "required": ["memories"],
    "additionalProperties": False,
}

SYSTEM = """Read this call transcript and list small, durable, NON-MEDICAL facts the patient stated
about themselves that would make the next call warmer: family, routines, preferences, language,
dislikes, important dates, activities, food, work, places.
Rules: only facts the patient said about themselves, never infer or guess; never include symptoms,
medicines, doses, diagnoses, test results or anything clinical; quote the exact patient sentence that
supports each fact; confidence 0-1; at most 6; return an empty list if there is nothing durable."""


def _norm(text: str) -> str:
    return normalize(text).strip(" .,!?;:")


def _transcript(call: dict) -> str:
    lines = [f"patient: {t['text']}" for t in call.get("transcript", [])
             if t.get("who") == "patient" and (t.get("text") or "").strip()]
    return "\n".join(lines)[:4000]


def _clean(item, transcript: str, existing: set[str]) -> dict | None:
    try:
        category = str(item["category"])
        text = " ".join(str(item["text"]).split())
        quote = " ".join(str(item["quote"]).split())
        confidence = float(item["confidence"])
    except (KeyError, TypeError, ValueError):
        return None
    if category not in CATEGORIES or not text or not quote or len(text) > 200:
        return None
    if not 0 <= confidence <= 1 or confidence < MIN_CONFIDENCE:
        return None
    if normalize(quote) not in transcript:  # no quote, no memory: blocks invented facts
        return None
    if CLINICAL_RE.search(text) or CLINICAL_RE.search(quote):
        return None
    if _norm(text) in existing:
        return None
    return {"text": text, "category": category, "quote": quote[:300],
            "confidence": round(confidence, 2),
            "status": "confirmed" if confidence >= AUTO_CONFIRM else "proposed"}


def extract(call: dict, patient: dict) -> list[dict]:
    """One bounded pass over the patient's turns. No-op offline."""
    if not llm.available():
        return []
    text = _transcript(call)
    if len(text) < 40:
        return []
    res = llm.structured(SYSTEM, text, MEMORY_SCHEMA, max_tokens=800)
    if not res:
        return []
    transcript = normalize(text)
    existing = {_norm(e["data"].get("text", "")) for e in db.list_events(patient["id"], kind="memory")
                if e["data"].get("status") != "rejected"}
    added = []
    for item in (res.get("memories") or [])[:6]:
        m = _clean(item, transcript, existing)
        if not m:
            continue
        existing.add(_norm(m["text"]))
        added.append(db.add_event(patient["id"], "memory", {**m, "call_id": call["id"]},
                                  source=f"call:{call['id']}"))
    return added


def list_memories(pid: str) -> list[dict]:
    """Active memories, newest first, deduped, expired ones dropped."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=TTL_DAYS)).isoformat(timespec="seconds")
    out, seen = [], set()
    for e in reversed(db.list_events(pid, since_iso=cutoff, kind="memory")):
        d = e["data"]
        if d.get("status") == "rejected":
            continue
        key = _norm(d.get("text", ""))
        if not key or key in seen:
            continue
        seen.add(key)
        out.append({"id": e["id"], "ts": e["ts"], **d})
        if len(out) >= MAX_ACTIVE:
            break
    return out


def for_prompt(patient: dict) -> list[str]:
    pid = patient.get("id")
    if not pid:
        return []
    lines = []
    for m in list_memories(pid):
        if m.get("status") != "confirmed":
            continue
        lines.append(f'Patient said: "{m["text"]}" ({m["category"].replace("_", " ")}, {m["ts"][:10]}). '
                     "Use it only if it fits; do not recite the list.")
        if len(lines) >= PROMPT_LIMIT:
            break
    return lines


def _own(pid: str, eid: str) -> dict:
    e = db.get_event(eid)
    if not e or e["patient_id"] != pid or e["kind"] != "memory":
        raise KeyError(eid)
    return e


def set_status(pid: str, eid: str, status: str) -> dict:
    if status not in ("confirmed", "rejected"):
        raise ValueError(status)
    e = _own(pid, eid)
    data = {**e["data"], "status": status}
    db.update_event(eid, data)
    return {"id": eid, **data}


def forget(pid: str, eid: str) -> None:
    _own(pid, eid)
    db.delete_event(eid)
