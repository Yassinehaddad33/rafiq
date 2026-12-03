"""Fictional demo personas and a synthetic 14-day history (F12).

Everything here is invented. Seeded events are stored with simulated=1 and
shown with a "simulated" label in the app.
"""
from __future__ import annotations

import os
import random
from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config, db, rules

TZ = ZoneInfo(config.TIMEZONE)

# Bump when the demo personas change: an older demo database is then re-seeded on start.
SEED_VERSION = "6-brief"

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


def _seed_call(pid: str, day, at: str, kind: str, turns) -> str:
    """A past conversation the doctor can open; seeded entries from it carry its id (data.call_id)."""
    call = db.create_call(pid, kind, "web", {"date": day.isoformat(), "lang": "en", "kind": kind})
    t0 = datetime.fromisoformat(_at(day, at))
    call.update(status="ended", created_at=t0.isoformat(), started_at=t0.isoformat(),
                ended_at=(t0 + timedelta(minutes=4)).isoformat(), state={"step": "done"},
                transcript=[{"who": w, "text": x, "ts": (t0 + timedelta(seconds=25 * i)).isoformat()} for i, (w, x) in enumerate(turns)])
    db.restore_call(call)
    return call["id"]


def _safety_call(pid: str, day, at: str, name: str, said: str, script: str, plan: dict) -> str:
    from . import safety
    return _seed_call(pid, day, at, "checkin", [("rafik", f"Hello {name}, it's Rafik! How are you feeling?"), ("patient", said),
                                                 ("rafik", safety.script_text(script, "en", plan))])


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
            said = "I feel shaky and sweaty"
            cid = _safety_call(pid, day, "19:07", "Amira", said, "urgent_hypo", plan)
            db.add_event(pid, "glucose", {"value": 64, "unit": "mg/dL", "mg_dl": 64, "context": "before_meal", "level": "hypo_l1"},
                         rule_ids=["GLU-HYPO-L1", "GLU-UNIT-01"], ts=_at(day, "19:10"), source="seed", simulated=True)
            db.add_event(pid, "flag", {"label": "Symptoms that can mean low blood sugar", "severity": "urgent",
                                       "utterance": said, "layer": "rules", "script": "urgent_hypo", "call_id": cid},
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
    said = "I'm tired of the prednisone, I want to stop the steroids"
    cid = _safety_call(pid, today - timedelta(days=9), "11:24", "Karim", said, "steroid_stop", plan)
    db.add_event(pid, "flag", {"label": "Wants to stop corticosteroids abruptly", "severity": "clinician",
                               "utterance": said, "layer": "rules", "script": "steroid_stop", "call_id": cid},
                 rule_ids=["SAFE-STEROID-STOP-01"], ts=_at(today - timedelta(days=9), "11:25"), source="seed", simulated=True)
    db.add_event(pid, "note", {"kind": "question_for_doctor", "text": "Why do I feel more hungry since the cortisone?"},
                 ts=_at(today - timedelta(days=6), "11:30"), source="seed", simulated=True)
    _ = start


DEMO_PATIENTS = ("pat_amira", "pat_karim")
DEMO_INVITE_CODE = "DEMO26"


def _wipe(patient_ids, clinician_ids) -> None:
    """Delete only the given profiles and their data: real accounts are never touched."""
    c = db.conn()
    for pid in patient_ids:
        for table in ("calls", "events", "audit", "care_links"):
            c.execute(f"DELETE FROM {table} WHERE patient_id=?", (pid,))
        c.execute("DELETE FROM triggers WHERE key LIKE ?", (pid + "|%",))
        c.execute("DELETE FROM patients WHERE id=?", (pid,))
    for cid in clinician_ids:
        c.execute("DELETE FROM clinicians WHERE id=?", (cid,))
    c.commit()


def seed(force: bool = False) -> None:
    """(Re)create the two fictional demo patients and the demo doctor."""
    c = db.conn()
    today = datetime.now(TZ).date()
    # demo dates (appointments, taper stage, history) are relative to the seed day: reseed once a day so they never go stale
    stamp = f"{SEED_VERSION}|{today.isoformat()}"
    row = c.execute("SELECT value FROM meta WHERE key='seed_version'").fetchone()
    if not force and row and row["value"] == stamp and db.get_patient(DEMO_PATIENTS[0]):
        return
    # several serverless instances can cold-start at once after a new version or day: only one reseeds (else the
    # demo history is written once per instance)
    if not force and not db.claim_trigger(f"seed|{stamp}"):
        return
    _wipe(DEMO_PATIENTS, [CLINICIAN["id"]])
    db.upsert_clinician(CLINICIAN["id"], CLINICIAN["name"], CLINICIAN["token"], DEMO_INVITE_CODE)
    consent = db.now_iso()
    db.upsert_patient({"id": "pat_amira", "display_name": "Amira", "age": 58, "city": "Sfax", "language": "ar",
                       "token": "demo-amira", "plan": amira_plan(), "plan_status": "confirmed", "plan_entered_by": CLINICIAN["name"],
                       "confirmed_by": CLINICIAN["name"], "confirmed_at": consent, "consent_at": consent, "fictional": 1})
    db.upsert_patient({"id": "pat_karim", "display_name": "Karim", "age": 34, "city": "Tunis", "language": "ar",
                       "token": "demo-karim", "plan": karim_plan(today), "plan_status": "confirmed", "plan_entered_by": CLINICIAN["name"],
                       "confirmed_by": CLINICIAN["name"], "confirmed_at": consent, "consent_at": consent, "fictional": 1})
    for pid in DEMO_PATIENTS:
        db.link(CLINICIAN["id"], pid)
    with db.batched_events():
        _history_amira("pat_amira", amira_plan(), today)
        _history_karim("pat_karim", karim_plan(today), today)
    db._upsert("meta", {"key": "seed_version", "value": stamp}, key="key")


# --------------------------------------------------------------------------
# The project's own accounts: one patient and their doctor, created once from
# environment variables (so no email or password lives in the repository).
# --------------------------------------------------------------------------
def everyday_plan(doctor: str, today) -> dict:
    """Prescription as entered by the seeded doctor account. The doctor can change it on the dashboard."""
    return {
        "conditions": ["general"],
        "problems": ["knee osteoarthritis pain", "poor sleep", "mild forgetfulness", "lives alone, often lonely"],
        "prescriber": doctor,
        "medications": [
            {"id": "paracetamol", "name": "Paracetamol", "dose": 1, "unit": "g", "route": "oral", "times": ["08:00", "20:00"],
             "instructions": "For the knee pain, with a glass of water.",
             "missed_dose_instruction": "skip the missed dose if the next one is near; never take two doses at once"},
            {"id": "vitamin_d", "name": "Vitamin D3", "dose": 1000, "unit": "IU", "route": "oral", "times": ["13:00"],
             "instructions": "With lunch.",
             "missed_dose_instruction": "take it with your next meal the same day; do not double it the next day"},
            {"id": "calcium", "name": "Calcium", "dose": 500, "unit": "mg", "route": "oral", "times": ["20:00"],
             "instructions": "With dinner.",
             "missed_dose_instruction": "skip the missed dose and take the next one at the usual time"},
        ],
        "diet": {"notes": "Drink enough water; light walk every day if the knee allows."},
        "glucose": {"monitoring": False},
        "schedule": {"checkin_windows": [["10:00", "11:30"], ["16:30", "18:30"]]},
        "appointments": [{"date": (today + timedelta(days=3)).isoformat(), "time": "10:00", "with": doctor,
                          "what": "Knee and sleep follow-up", "place": "Cabinet médical"}],
        "family": {"name": "Leila", "relation": "daughter", "sharing": True},
    }


CONVOS = [  # (days back, kind, hh:mm, [(who, text), ...]) past conversations the doctor can read
    (6, "checkin", "10:35", [
        ("rafik", "Sbah el khir {name}! It's Rafik. How did you sleep last night?"),
        ("patient", "Not great, I woke up three times, the knee was aching."),
        ("rafik", "Three times, that's a long night. I'm sorry the knee kept you up. On a scale of 0 to 10, how bad was the pain this morning?"),
        ("patient", "Maybe a 6."),
        ("rafik", "A 6, noted for Dr. {doctor}. Did anything help a little, even a warm cup of tea?"),
        ("patient", "Tea with my neighbour helped, we talked about the old days in the medina."),
        ("rafik", "That sounds lovely. Old stories with a good neighbour are the best medicine for the heart. Shall I call you again this afternoon?"),
        ("patient", "Yes, call me."),
    ]),
    (3, "pill", "20:02", [
        ("rafik", "Good evening {name}! It's 20:00, time for your Paracetamol 1 g and your Calcium 500 mg, as Dr. {doctor} prescribed. Have you taken them?"),
        ("patient", "Oh, I forgot, wait... yes, now I took them."),
        ("rafik", "Perfect, both noted. You did it! How was your day?"),
        ("patient", "Quiet. Leila didn't call today, I felt a bit alone."),
        ("rafik", "That's hard, a quiet day can feel very long. Would you like to call Leila tomorrow morning, before she goes to work?"),
        ("patient", "Yes, good idea."),
    ]),
    (1, "checkin", "17:10", [
        ("rafik", "Hello {name}, it's Rafik! How are you this afternoon?"),
        ("patient", "Better! Leila came with the grandchildren, we ate couscous together."),
        ("rafik", "Ya salam, couscous with the grandchildren! That must have filled the house with noise and joy. How is the knee today?"),
        ("patient", "Less pain, maybe 3. I walked to the mosque."),
        ("rafik", "A 3 and a walk to the mosque, that's a really good day. I'll tell Dr. {doctor} the good news too."),
    ]),
]


def _history_everyday(pid: str, plan: dict, today, doctor: str) -> None:
    rng = random.Random(1951)
    meds = {m["id"]: m for m in plan["medications"]}
    now = db.now_iso()

    first = db.get_patient(pid)["display_name"].split()[0]
    convo = {back: _seed_call(pid, today - timedelta(days=back), at, kind,
                              [(w, x.format(name=first, doctor=doctor.replace("Dr. ", ""))) for w, x in turns])
             for back, kind, at, turns in CONVOS}

    def add(kind, data, ts):  # today is filled only up to now, so the daily bilan has today's entries
        if ts <= now:
            db.add_event(pid, kind, data, ts=ts, source="seed")
    for back in range(14, -1, -1):
        day = today - timedelta(days=back)
        for mid, slot in (("paracetamol", "08:00"), ("vitamin_d", "13:00"), ("paracetamol", "20:00"), ("calcium", "20:00")):
            m = meds[mid]
            # forgetfulness: evening doses are missed more often early on, better after the reminders settle in
            miss = 0.22 if (slot == "20:00" and back > 7) else 0.07
            st = rng.choices(["taken", "not_taken", "no_answer"], [1 - miss, miss * 0.6, miss * 0.4])[0]
            add("dose", {"med_id": mid, "med": m["name"], "status": st, "slot": slot, "dose": m["dose"], "unit": m["unit"]},
                _at(day, slot, 8, rng))
        rough = 2.5 if back in (11, 10, 6) else 0   # cold, rainy days: the knee is worse
        pain = max(0, min(10, round(4 + rough - (1 if back <= 3 else 0) + rng.gauss(0, 0.8))))
        sleep = max(0, min(10, round(4 - rough / 2 + (1.5 if back <= 4 else 0) + rng.gauss(0, 1))))
        mood = max(0, min(10, round(5 - (2 if back in (4, 3) else 0) + (2 if back <= 1 else 0) + rng.gauss(0, 0.8))))
        fat = max(0, min(10, round(5 + rough / 2 + rng.gauss(0, 0.8))))
        note = {11: "Rainy day, knee very stiff, stayed home.", 6: "Woke up three times because of the knee.",
                3: "Quiet day, daughter didn't call, felt alone.", 1: "Daughter and grandchildren visited, walked to the mosque.",
                0: "Slept a bit better, knee okay this morning."}.get(back, "")
        sym = {"fatigue": fat, "pain": pain, "mood": mood, "sleep": sleep, "notes": note, "extracted_by": "seed"}
        if note and back in convo:
            sym["call_id"] = convo[back]
        add("symptom", sym, _at(day, "10:45", 30, rng))
    db.add_event(pid, "note", {"kind": "question_for_doctor", "text": "Can I take something to sleep better, or is it the knee pain waking me?"},
                 ts=_at(today - timedelta(days=6), "10:50"), source="seed")
    db.add_event(pid, "note", {"kind": "question_for_doctor", "text": "Is it normal that I forget my evening pills? Can my daughter help?"},
                 ts=_at(today - timedelta(days=3), "20:10"), source="seed")
    for text, cat, quote in (("His daughter Leila visits with the grandchildren", "family", "Leila came with the grandchildren"),
                             ("Enjoys tea and old stories with his neighbour", "preference", "Tea with my neighbour helped"),
                             ("Walks to the mosque when the knee allows", "routine", "I walked to the mosque")):
        db.add_event(pid, "memory", {"text": text, "category": cat, "quote": quote, "confidence": 0.9, "status": "confirmed"},
                     ts=_at(today - timedelta(days=1), "17:20"), source="seed")


def seed_accounts() -> None:
    """Create the patient and doctor accounts named in the environment, linked, with 2 weeks of history.
    Runs once: does nothing when the patient account already exists."""
    pe, de, pw = (os.environ.get(k, "").strip() for k in ("RAFIK_SEED_PATIENT_EMAIL", "RAFIK_SEED_DOCTOR_EMAIL", "RAFIK_SEED_PASSWORD"))
    done_key = "accounts_seeded_v2:" + pe.lower()
    if not (pe and de and pw):
        return
    if db.conn().execute("SELECT 1 FROM meta WHERE key=?", (done_key,)).fetchone():
        from . import accounts
        for email in (pe, de):  # RAFIK_SEED_PASSWORD stays the password of these two accounts
            u = db.get_user(email)
            if u and not accounts.check_password(pw, u["password_hash"]):
                db.set_password(u["profile_id"], accounts.hash_password(pw))
        return
    # several serverless instances can cold-start at once: only the one that claims this key seeds
    if not db.claim_trigger(f"seeding|{done_key}|{datetime.now(TZ).strftime('%Y-%m-%d %H')}"):
        return
    from . import accounts
    if db.get_user(pe):  # an earlier start stopped half way: redo only the seeded history, keep real activity
        pid = db.get_user(pe)["profile_id"]
        p = db.get_patient(pid)
        today_utc = datetime.combine(datetime.now(TZ).date(), time(0, 0), TZ).astimezone(timezone.utc).isoformat()
        db.conn().execute("DELETE FROM events WHERE patient_id=? AND source='seed'", (pid,))
        db.conn().execute("DELETE FROM calls WHERE patient_id=? AND created_at<?", (pid, today_utc))
        db.conn().commit()
        today = datetime.now(TZ).date()
        with db.batched_events():
            _history_everyday(pid, p["plan"], today, p["plan"]["prescriber"])
        db._upsert("meta", {"key": done_key, "value": db.now_iso()}, key="key")
        return
    doctor = os.environ.get("RAFIK_SEED_DOCTOR_NAME", "Dr. Mohamed")
    if db.get_user(de):
        cid = db.get_user(de)["profile_id"]
        doctor = db.get_clinician(cid)["display_name"]
    else:
        cid = accounts.create(de, pw, "clinician", doctor)["id"]
    pid = accounts.create(pe, pw, "patient", os.environ.get("RAFIK_SEED_PATIENT_NAME", "Yassine"), age=74, city="Tunis")["id"]
    today = datetime.now(TZ).date()
    plan = everyday_plan(doctor, today)
    now = db.now_iso()
    db.update_patient(pid, plan=plan, plan_status="confirmed", plan_entered_by=doctor, confirmed_by=doctor,
                      confirmed_at=now, consent_at=now)
    db.link(cid, pid)
    db.audit(f"patient:{pid}", f"link:{cid}", pid)
    with db.batched_events():
        _history_everyday(pid, plan, today, doctor)
    db._upsert("meta", {"key": done_key, "value": db.now_iso()}, key="key")


if __name__ == "__main__":
    seed(force=True)
    print("seeded", config.DB_PATH)
