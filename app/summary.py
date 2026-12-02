"""Doctor summary (F10): turns calls and app entries into a one-page timeline.

All text here is computed from logged events with fixed wording. No model writes
the summary, so every line can be traced back to the events behind it.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from statistics import mean
from zoneinfo import ZoneInfo

from . import config, db

TZ = ZoneInfo(config.TIMEZONE)
MISSED = {"not_taken", "no_answer", "unconfirmed", "unclear", "unknown_stage"}


def _local_day(ts: str) -> str:
    return datetime.fromisoformat(ts).astimezone(TZ).date().isoformat()


def _call_id(e: dict) -> str | None:
    """The conversation an entry came from, so every line in the brief links back to it."""
    src = e.get("source") or ""
    return e["data"].get("call_id") or (src[5:] if src.startswith("call:") else None)


QUOTE_NOTES = {"shared": "Shared", "wellbeing": "How they feel", "grief": "Grief"}  # questions have their own list


def build(patient: dict, days: int = 14) -> dict:
    today = datetime.now(TZ).date()
    start = today - timedelta(days=days - 1)
    since = datetime.combine(start, datetime.min.time(), TZ).astimezone(timezone.utc).isoformat()
    events = db.list_events(patient["id"], since_iso=since)
    day_list = [(start + timedelta(days=i)).isoformat() for i in range(days)]

    # adherence
    meds = {m["id"]: m for m in (patient.get("plan") or {}).get("medications", [])}
    adherence = {}
    for mid, m in meds.items():
        doses = [e for e in events if e["kind"] == "dose" and e["data"].get("med_id") == mid]
        # the last answer for a slot wins (e.g. "later" then "taken" on the call back)
        by_slot = {}
        for e in doses:
            by_slot[(_local_day(e["ts"]), e["data"].get("slot"))] = e
        final = list(by_slot.values())
        c = Counter(e["data"]["status"] for e in final)
        expected = len(final)
        missed = sorted(((_local_day(e["ts"]), e["data"].get("slot"), e["data"]["status"], _call_id(e)) for e in final
                         if e["data"]["status"] in MISSED | {"later"}), key=lambda m: (m[0], m[1] or "", m[2]))
        adherence[mid] = {"name": m["name"], "logged": expected, "taken": c.get("taken", 0),
                          "rate": round(100 * c.get("taken", 0) / expected) if expected else None,
                          "by_status": dict(c), "slots": sorted(m.get("times") or []),
                          "grid": {f"{d}|{sl}": e["data"]["status"] for (d, sl), e in by_slot.items()},
                          "missed": [{"day": d, "slot": s, "status": st, "call_id": cid} for d, s, st, cid in missed]}

    # symptoms per day
    sym = defaultdict(lambda: defaultdict(list))
    for e in events:
        if e["kind"] == "symptom":
            for k in ("fatigue", "pain", "mood", "sleep"):
                v = e["data"].get(k)
                if isinstance(v, (int, float)):
                    sym[_local_day(e["ts"])][k].append(v)
    symptom_series = {k: [round(mean(sym[d][k]), 1) if sym[d][k] else None for d in day_list]
                      for k in ("fatigue", "pain", "mood", "sleep")}
    symptom_notes = [{"ts": e["ts"], "day": _local_day(e["ts"]), "notes": e["data"].get("notes"),
                      "scores": {k: e["data"].get(k) for k in ("fatigue", "pain", "mood", "sleep")},
                      "simulated": bool(e["simulated"]), "call_id": _call_id(e)}
                     for e in events if e["kind"] == "symptom" and e["data"].get("notes")]

    glucose = [{"ts": e["ts"], "day": _local_day(e["ts"]), "mg_dl": e["data"]["mg_dl"], "context": e["data"].get("context"),
                "level": e["data"].get("level"), "rule_ids": e["rule_ids"], "simulated": bool(e["simulated"])}
               for e in events if e["kind"] == "glucose"]

    meals = [{"id": e["id"], "ts": e["ts"], "day": _local_day(e["ts"]), "source": e["data"].get("source"),
              "items": [i.get("name") or i.get("label") for i in e["data"].get("items", [])],
              "totals": e["data"].get("totals"), "corrected": e["data"].get("corrected", False),
              "over": [f for f in e["data"].get("findings", []) if f["level"] in ("over", "under")],
              "rule_ids": e["rule_ids"], "simulated": bool(e["simulated"])}
             for e in events if e["kind"] == "meal"]

    flags = sorted([{"id": e["id"], "ts": e["ts"], "day": _local_day(e["ts"]), **e["data"], "rule_ids": e["rule_ids"],
                     "simulated": bool(e["simulated"]), "call_id": _call_id(e)} for e in events if e["kind"] == "flag"],
                   key=lambda f: f["ts"], reverse=True)

    questions = [{"ts": e["ts"], "day": _local_day(e["ts"]), "text": e["data"]["text"], "call_id": _call_id(e)}
                 for e in events if e["kind"] == "note" and e["data"].get("kind") == "question_for_doctor"]

    # The patient's own words, quoted as logged (never rewritten), newest first, each with the entry it came from.
    quotes, seen = [], set()
    for e in reversed(events):
        d = e["data"]
        if e["kind"] == "flag":
            text, label = d.get("utterance"), "Safety flag"
        elif e["kind"] == "symptom":
            text, label = d.get("notes"), "Check-in"
        elif e["kind"] == "note" and d.get("kind") in QUOTE_NOTES:
            text, label = d.get("text"), QUOTE_NOTES[d["kind"]]
        else:
            continue
        key = (text or "").strip().lower()
        if key and key not in seen:
            seen.add(key)
            quotes.append({"ts": e["ts"], "day": _local_day(e["ts"]), "text": text.strip(), "label": label,
                           "call_id": _call_id(e), "simulated": bool(e["simulated"])})

    inj = [e for e in events if e["kind"] == "injection"]
    injections = {"count": len(inj), "same_site_repeats": sum(1 for e in inj if e["data"].get("same_as_last")),
                  "sites": dict(Counter(e["data"]["site"] for e in inj)),
                  "repeats": [{"day": _local_day(e["ts"]), "site": e["data"]["site"]} for e in inj if e["data"].get("same_as_last")]}

    calls_missed = sum(1 for e in events if e["kind"] == "call" and e["data"].get("status") == "no_answer")

    highlights = []
    for a in adherence.values():
        n_missed = len([m for m in a["missed"] if m["status"] != "later"])
        if n_missed:
            highlights.append(f"{a['name']}: {n_missed} dose(s) missed or unconfirmed out of {a['logged']} logged ({a['rate']}% confirmed taken).")
    for k, label in (("fatigue", "Fatigue"), ("pain", "Pain/stiffness"), ("mood", "Mood"), ("sleep", "Sleep")):
        s = symptom_series[k]
        half = len(s) // 2
        a = [v for v in s[:half] if v is not None]
        b = [v for v in s[half:] if v is not None]
        if len(a) >= 3 and len(b) >= 3 and abs(mean(b) - mean(a)) >= 1.5:
            direction = "rose" if mean(b) > mean(a) else "fell"
            highlights.append(f"{label} {direction} from an average of {mean(a):.1f} to {mean(b):.1f} (0-10, patient-reported) between the first and second half of the period.")
    lows = [g for g in glucose if (g["level"] or "").startswith("hypo")]
    if lows:
        highlights.append(f"{len(lows)} glucose reading(s) below 70 mg/dL (ADA level 1/2 hypoglycaemia).")
    if injections["same_site_repeats"]:
        highlights.append(f"Same injection site used twice in a row {injections['same_site_repeats']} time(s).")
    over_carb = [m for m in meals if any(f["rule_id"] == "MEAL-CARB-01" for f in m["over"])]
    if over_carb:
        highlights.append(f"{len(over_carb)} of {len(meals)} logged meal(s) above the prescribed carbohydrate target per meal.")
    if flags:
        highlights.append(f"{len(flags)} safety flag(s) raised, most recent: {flags[0]['label']} ({flags[0]['day']}).")
    if calls_missed:
        highlights.append(f"{calls_missed} RAFIK call(s) not answered.")

    n_sim = sum(1 for e in events if e["simulated"])
    return {
        "patient": {"id": patient["id"], "name": patient["display_name"], "age": patient.get("age"), "city": patient.get("city"),
                    "conditions": (patient.get("plan") or {}).get("conditions", []), "fictional": bool(patient.get("fictional")),
                    "plan_status": patient.get("plan_status"), "confirmed_by": patient.get("confirmed_by")},
        "period": {"start": start.isoformat(), "end": today.isoformat(), "days": day_list},
        "highlights": highlights, "adherence": adherence, "symptoms": symptom_series, "symptom_notes": symptom_notes[-10:],
        "glucose": glucose, "meals": meals, "flags": flags, "questions": questions, "quotes": quotes[:12], "injections": injections,
        "calls_missed": calls_missed,
        "data_note": {"events": len(events), "simulated_events": n_sim,
                      "text": "Patient-reported data collected by RAFIK. Not a diagnosis; symptom scores describe lived experience, not disease activity."},
        "generated_at": db.now_iso(),
    }
