"""Fictional demo personas and a synthetic 14-day history (F12).

Everything here is invented. Seeded events are stored with simulated=1 and
shown with a "simulated" label in the app.
"""
from __future__ import annotations

import random
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config, db, rules

TZ = ZoneInfo(config.TIMEZONE)

# Bump when the demo personas change: an older demo database is then re-seeded on start.
SEED_VERSION = "3-mobile"

CLINICIAN = {"id": "clin_demo", "name": "Dr. Hela Gharbi (fictional)", "token": "demo-clinician"}


def amira_plan() -> dict:
    return {
        "conditions": ["t2d"],
        "prescriber": CLINICIAN["name"],
        "medications": [
            {"id": "metformin", "name": "Metformin", "dose": 1000, "unit": "mg", "route": "oral", "times": ["08:00", "20:00"],
             "instructions": "Take it with your meal.",
             "missed_dose_instruction": "skip the missed dose and take the next one at the usual time; never take two doses at once"},
            {"id": "glargine", "name": "Insulin glargine", "dose": 14, "unit": "units", "route": "injection", "times": ["21:00"],
             "is_insulin": True, "injection_sites": ["abdomen left", "abdomen right", "thigh left", "thigh right"],
             "missed_dose_instruction": "do not inject a double dose; call the practice for advice on when to inject"},
        ],
        "diet": {"carbs_g_per_meal": 60, "sodium_mg_per_day": 2300, "protein_g_per_day": 70,
                 "notes": "Prefer wholegrain bread, vegetables at each meal, water instead of soda."},
        "glucose": {"monitoring": True, "high_alert_mg_dl": 300,
                    "hypo_action": "if you feel shaky or your sugar is below 70 mg/dL, take 15 g of fast sugar, for example 3 sugar cubes or half a glass of juice, then check again after 15 minutes"},
        "schedule": {"lunch_time": "12:30", "checkin_windows": [["10:00", "11:30"], ["17:00", "19:00"]]},
        "targets": {"hba1c_percent": 7.0, "fasting_mg_dl": [80, 130]},
        "appointments": _appointments(1, "10:30", "General practice follow-up"),
        "family": {"name": "Yasmine", "relation": "daughter", "sharing": True},
    }


def _appointments(in_days: int, at: str, what: str) -> list[dict]:
    d = datetime.now(TZ).date() + timedelta(days=in_days)
    return [{"date": d.isoformat(), "time": at, "with": CLINICIAN["name"], "what": what, "place": "Cabinet médical, Sfax (fictional)"}]


def karim_plan(today) -> dict:
    start = today - timedelta(days=7)  # today is the first day of stage 2: shows a stage change in the demo
    return {
        "conditions": ["steroid_taper"],
        "prescriber": CLINICIAN["name"],
        "medications": [
            {"id": "prednisone", "name": "Prednisone", "route": "oral", "times": ["08:00"],
             "instructions": "Take it in the morning with breakfast.",
             "missed_dose_instruction": "take it as soon as you remember on the same day, never two doses on one day, and never stop suddenly",
             "taper": {"start_date": start.isoformat(),
                       "stages": [{"days": 7, "dose": 20, "unit": "mg"}, {"days": 7, "dose": 15, "unit": "mg"},
                                  {"days": 7, "dose": 10, "unit": "mg"}, {"days": 7, "dose": 7.5, "unit": "mg"},
                                  {"days": 14, "dose": 5, "unit": "mg"}]}},
            {"id": "hcq", "name": "Hydroxychloroquine", "dose": 200, "unit": "mg", "route": "oral", "times": ["20:00"],
             "missed_dose_instruction": "skip the missed dose and take the next one at the usual time"},
        ],
        "diet": {"sodium_mg_per_day": 2000, "protein_g_per_day": 80,
                 "notes": "Low salt while on corticosteroids; enough protein; limit sweets."},
        "glucose": {"monitoring": False},
        "schedule": {"lunch_time": "13:00", "checkin_windows": [["11:00", "12:00"], ["18:00", "20:00"]]},
        "appointments": _appointments(5, "09:00", "Rheumatology follow-up"),
        "family": {"name": "Sami", "relation": "brother", "sharing": True},
    }


def _at(day, hhmm: str, jitter_min: int = 0, rng=None) -> str:
    h, m = map(int, hhmm.split(":"))
    dt = datetime.combine(day, time(h, m), TZ) + timedelta(minutes=(rng.randint(0, jitter_min) if rng and jitter_min else 0))
    return dt.astimezone(timezone.utc).isoformat(timespec="seconds")


def _history_amira(pid: str, plan: dict, today):
    rng = random.Random(42)
    sites = plan["medications"][1]["injection_sites"]
    last_site = None
    for back in range(14, 0, -1):
        day = today - timedelta(days=back)
        for slot in ("08:00", "20:00"):
            st = rng.choices(["taken", "not_taken", "no_answer"], [0.82, 0.1, 0.08])[0]
            if back == 4 and slot == "20:00":
                st = "not_taken"
            db.add_event(pid, "dose", {"med_id": "metformin", "med": "Metformin", "status": st, "slot": slot, "dose": 1000, "unit": "mg"},
                         ts=_at(day, slot, 6, rng), source="seed", simulated=True)
        st = "taken" if rng.random() > 0.07 else "no_answer"
        db.add_event(pid, "dose", {"med_id": "glargine", "med": "Insulin glargine", "status": st, "slot": "21:00", "dose": 14, "unit": "units"},
                     ts=_at(day, "21:00", 5, rng), source="seed", simulated=True)
        if st == "taken":
            # early in the period she often reused the same site
            site = last_site if (back > 8 and last_site and rng.random() < 0.6) else rules.next_injection_site(sites, last_site)["next"]
            db.add_event(pid, "injection", {"med_id": "glargine", "site": site, "previous_site": last_site,
                                            "same_as_last": site == last_site,
                                            "suggested_next": rules.next_injection_site(sites, site)["next"]},
                         rule_ids=["INJ-ROT-01"], ts=_at(day, "21:03"), source="seed", simulated=True)
            last_site = site
        fat = max(0, min(10, round(4 + (3 if back in (4, 5) else 0) + rng.gauss(0, 1))))
        mood = max(0, min(10, round(6 - (2 if back in (4, 5) else 0) + rng.gauss(0, 1))))
        sleep = max(0, min(10, round(6 + rng.gauss(0, 1.2))))
        note = {5: "Tired after a family wedding, ate late.", 4: "Felt shaky before dinner, ate dates.",
                9: "Walked to the souk with my daughter."}.get(back, "")
        db.add_event(pid, "symptom", {"fatigue": fat, "mood": mood, "sleep": sleep, "notes": note, "extracted_by": "seed"},
                     ts=_at(day, "10:40", 30, rng), source="seed", simulated=True)
        fasting = round(rng.gauss(145, 22))
        if back == 4:
            db.add_event(pid, "glucose", {"value": 64, "unit": "mg/dL", "mg_dl": 64, "context": "before_meal", "level": "hypo_l1"},
                         rule_ids=["GLU-HYPO-L1", "GLU-UNIT-01"], ts=_at(day, "19:10"), source="seed", simulated=True)
            db.add_event(pid, "flag", {"label": "Symptoms that can mean low blood sugar", "severity": "urgent",
                                       "utterance": "I feel shaky and sweaty", "layer": "rules", "script": "urgent_hypo"},
                         rule_ids=["SAFE-HYPO-01"], ts=_at(day, "19:08"), source="seed", simulated=True)
        db.add_event(pid, "glucose", {"value": fasting, "unit": "mg/dL", "mg_dl": fasting, "context": "fasting",
                                      "level": rules.evaluate_glucose(fasting, plan)["level"]},
                     rule_ids=["GLU-UNIT-01"], ts=_at(day, "07:45", 10, rng), source="seed", simulated=True)
        if back % 2 == 0:
            items = rng.choice([
                [{"food_id": "couscous_dish", "grams": 380, "confidence": 0.85}, {"food_id": "bread_baguette", "grams": 60, "confidence": 0.8}],
                [{"food_id": "fish", "grams": 150, "confidence": 0.8}, {"food_id": "salad_fresh", "grams": 150, "confidence": 0.9},
                 {"food_id": "bread_wholegrain", "grams": 40, "confidence": 0.7}],
                [{"food_id": "pasta_sauce_dish", "grams": 320, "confidence": 0.8}, {"food_id": "soda", "grams": 330, "confidence": 0.9}],
                [{"food_id": "lablabi", "grams": 400, "confidence": 0.75}, {"food_id": "egg", "grams": 50, "confidence": 0.8}],
            ])
            ev = rules.evaluate_meal(items, plan)
            db.add_event(pid, "meal", {"source": "photo", "items": ev["items"], "totals": ev["totals"], "findings": ev["findings"],
                                       "corrected": False, "simulated": True},
                         rule_ids=ev["rule_ids"], ts=_at(day, "12:40", 20, rng), source="seed", simulated=True)
    db.add_event(pid, "note", {"kind": "question_for_doctor", "text": "Can I eat dates during Ramadan with my insulin?"},
                 ts=_at(today - timedelta(days=3), "18:20"), source="seed", simulated=True)


def _history_karim(pid: str, plan: dict, today):
    rng = random.Random(7)
    start = datetime.fromisoformat(plan["medications"][0]["taper"]["start_date"]).date()
    for back in range(14, 0, -1):
        day = today - timedelta(days=back)
        med = plan["medications"][0]
        d = rules.dose_for(med, day)
        if d["known"]:
            st = "taken" if rng.random() > 0.08 else "later"
            db.add_event(pid, "dose", {"med_id": "prednisone", "med": "Prednisone", "status": st, "slot": "08:00", "dose": d["dose"],
                                       "unit": d["unit"], "taper_stage": d["taper"]["stage_number"]},
                         rule_ids=d["rule_ids"], ts=_at(day, "08:00", 8, rng), source="seed", simulated=True)
            if st == "later":
                db.add_event(pid, "dose", {"med_id": "prednisone", "med": "Prednisone", "status": "taken", "slot": "08:00",
                                           "dose": d["dose"], "unit": d["unit"], "taper_stage": d["taper"]["stage_number"]},
                             rule_ids=d["rule_ids"], ts=_at(day, "08:20"), source="seed", simulated=True)
        st = rng.choices(["taken", "not_taken"], [0.88, 0.12])[0]
        db.add_event(pid, "dose", {"med_id": "hcq", "med": "Hydroxychloroquine", "status": st, "slot": "20:00", "dose": 200, "unit": "mg"},
                     ts=_at(day, "20:00", 8, rng), source="seed", simulated=True)
        flare = 2.5 if back in (10, 9, 8) else 0
        pain = max(0, min(10, round(3 + flare + rng.gauss(0, 1))))
        fat = max(0, min(10, round(4 + flare + rng.gauss(0, 1))))
        mood = max(0, min(10, round(6 - flare / 2 + rng.gauss(0, 1))))
        sleep = max(0, min(10, round(5 + rng.gauss(0, 1.3))))
        note = {10: "Knees and wrists stiff in the morning, missed work.", 8: "Still stiff, hard to climb the stairs.",
                3: "Better week, went back to the gym lightly."}.get(back, "")
        db.add_event(pid, "symptom", {"fatigue": fat, "pain": pain, "mood": mood, "sleep": sleep, "notes": note, "extracted_by": "seed"},
                     ts=_at(day, "11:20", 30, rng), source="seed", simulated=True)
    db.add_event(pid, "flag", {"label": "Wants to stop corticosteroids abruptly", "severity": "clinician",
                               "utterance": "I'm tired of the prednisone, I want to stop the steroids", "layer": "rules",
                               "script": "steroid_stop"},
                 rule_ids=["SAFE-STEROID-STOP-01"], ts=_at(today - timedelta(days=9), "11:25"), source="seed", simulated=True)
    db.add_event(pid, "note", {"kind": "question_for_doctor", "text": "Why do I feel more hungry since the cortisone?"},
                 ts=_at(today - timedelta(days=6), "11:30"), source="seed", simulated=True)
    _ = start


def seed(force: bool = False) -> None:
    c = db.conn()
    row = c.execute("SELECT value FROM meta WHERE key='seed_version'").fetchone()
    if not force and row and row[0] == SEED_VERSION and c.execute("SELECT COUNT(*) FROM patients").fetchone()[0]:
        return
    for table in ("patients", "clinicians", "calls", "events", "triggers", "audit"):
        c.execute(f"DELETE FROM {table}")
    c.commit()
    today = datetime.now(TZ).date()
    db.upsert_clinician(CLINICIAN["id"], CLINICIAN["name"], CLINICIAN["token"])
    consent = db.now_iso()
    db.upsert_patient({"id": "pat_amira", "display_name": "Amira", "age": 58, "city": "Sfax", "language": "en",
                       "token": "demo-amira", "plan": amira_plan(), "plan_status": "confirmed", "plan_entered_by": CLINICIAN["name"],
                       "confirmed_by": CLINICIAN["name"], "confirmed_at": consent, "consent_at": consent, "fictional": 1})
    db.upsert_patient({"id": "pat_karim", "display_name": "Karim", "age": 34, "city": "Tunis", "language": "en",
                       "token": "demo-karim", "plan": karim_plan(today), "plan_status": "confirmed", "plan_entered_by": CLINICIAN["name"],
                       "confirmed_by": CLINICIAN["name"], "confirmed_at": consent, "consent_at": consent, "fictional": 1})
    _history_amira("pat_amira", amira_plan(), today)
    c.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('seed_version', ?)", (SEED_VERSION,))
    c.commit()
    _history_karim("pat_karim", karim_plan(today), today)


if __name__ == "__main__":
    seed(force=True)
    print("seeded", config.DB_PATH)
