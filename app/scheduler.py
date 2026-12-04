"""Fires calls at the times in each patient's plan (F2), plus varied check-ins."""
from __future__ import annotations

import asyncio
import logging
import random
from datetime import datetime, timedelta, timezone

from . import config, conversation, db, push, telephony

log = logging.getLogger("rafik.scheduler")
WINDOW_MIN = 2            # a scheduled call fires within 2 minutes of its time
RING_TIMEOUT_MIN = 3      # unanswered web calls count as missed after 3 minutes
RECALL_AFTER_MIN = 15     # "later" answers get one call back
DEFAULT_CHECKIN_WINDOWS = [["10:00", "11:30"], ["17:00", "19:00"]]
APPT_EVENING_BEFORE = "18:00"   # appointment reminder the evening before...
APPT_LEAD_MIN = 120              # ...and 2 hours before


def _minutes(hhmm: str) -> int:
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def checkin_times(patient_id: str, day: str, windows: list[list[str]]) -> list[str]:
    """Deterministic 'random' time inside each window, different every day."""
    rng = random.Random(f"{patient_id}|{day}")
    out = []
    for a, b in windows:
        lo, hi = _minutes(a), _minutes(b)
        m = rng.randint(lo, max(lo, hi))
        out.append(f"{m // 60:02d}:{m % 60:02d}")
    return out


def start_call(patient: dict, kind: str, slot: str | None = None, med_ids=None, channel: str | None = None,
               on=None, companion: str = "male") -> dict:
    if channel is None:
        channel = "phone" if (config.TWILIO_ENABLED and patient.get("phone")) else "web"
    ctx = conversation.build_context(patient, kind, slot=slot, med_ids=med_ids, on=on)
    ctx["companion"] = "female" if companion == "female" else "male"
    call = db.create_call(patient["id"], kind, channel, ctx)
    if channel == "phone":
        try:
            telephony.place_call(call, patient["phone"])
        except Exception as e:  # network or account problem: fall back to the app
            log.warning("phone call failed (%s), falling back to web call", e)
            db.conn().execute("UPDATE calls SET channel='web' WHERE id=?", (call["id"],))
            db.conn().commit()
            call = db.get_call(call["id"])
    if call["channel"] == "web":   # the app may be closed: wake the phone so the call screen can ring
        push.notify(patient, "call", url=f"/patient?call={call['id']}", tag=f"call-{call['id']}")
    return call


def due_slots(patient: dict, now_local: datetime) -> list[tuple[str, str]]:
    plan = patient.get("plan") or {}
    day = now_local.date().isoformat()
    now_m = now_local.hour * 60 + now_local.minute
    slots: list[tuple[str, str]] = []
    times = sorted({t for m in plan.get("medications", []) for t in (m.get("times") or [])})
    for t in times:
        if 0 <= now_m - _minutes(t) < WINDOW_MIN:
            slots.append(("pill", t))
    sched = plan.get("schedule") or {}
    if sched.get("lunch_time") and 0 <= now_m - _minutes(sched["lunch_time"]) < WINDOW_MIN:
        slots.append(("lunch", sched["lunch_time"]))
    for t in checkin_times(patient["id"], day, sched.get("checkin_windows") or []):
        if 0 <= now_m - _minutes(t) < WINDOW_MIN:
            slots.append(("checkin", t))
    return slots


def due_appointments(patient: dict, now_local: datetime) -> list[tuple[str, dict]]:
    """Appointment reminders that are due now: ("appt_tomorrow" | "appt_soon", appointment)."""
    today, now_m, out = now_local.date(), now_local.hour * 60 + now_local.minute, []
    for a in (patient.get("plan") or {}).get("appointments") or []:
        try:
            day, at = datetime.fromisoformat(a["date"]).date(), _minutes(a["time"])
        except (KeyError, ValueError, TypeError):
            continue
        if day == today + timedelta(days=1) and 0 <= now_m - _minutes(APPT_EVENING_BEFORE) < WINDOW_MIN:
            out.append(("appt_tomorrow", a))
        if day == today and 0 <= now_m - (at - APPT_LEAD_MIN) < WINDOW_MIN:
            out.append(("appt_soon", a))
    return out


def tick(now_local: datetime | None = None) -> list[dict]:
    now_local = now_local or conversation.local_now()
    created = []
    for p in db.list_patients():
        if not p.get("consent_at"):
            continue
        if not p.get("plan"):  # no doctor plan yet: Rafik still checks in twice a day as a friend
            p = {**p, "plan": {"schedule": {"checkin_windows": DEFAULT_CHECKIN_WINDOWS}}}
        for kind, slot in due_slots(p, now_local):
            key = f"{p['id']}|{now_local.date().isoformat()}|{kind}|{slot}"
            if db.claim_trigger(key):
                created.append(start_call(p, kind, slot=slot if kind == "pill" else None))
        for what, a in due_appointments(p, now_local):
            if db.claim_trigger(f"{p['id']}|{a['date']}|{a['time']}|{what}"):
                push.notify(p, what, tag=f"appt-{a['date']}", ttl=3600, time=a["time"])
        # one call back after "later"
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=RECALL_AFTER_MIN)).isoformat()
        since = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
        doses = db.list_events(p["id"], since_iso=since, kind="dose")
        for i, e in enumerate(doses):
            # answered since (e.g. "I took it" in the app): no call back
            answered = any((x["data"]["med_id"], x["data"].get("slot")) == (e["data"]["med_id"], e["data"].get("slot")) for x in doses[i + 1:])
            if e["data"].get("status") == "later" and not answered and e["ts"] <= cutoff and db.claim_trigger(f"recall|{e['id']}"):
                created.append(start_call(p, "pill", slot=e["data"].get("slot"), med_ids=[e["data"]["med_id"]]))
    # unanswered calls
    ring_cut = (datetime.now(timezone.utc) - timedelta(minutes=RING_TIMEOUT_MIN)).isoformat()
    for c in db.all_ringing_calls():
        if c["created_at"] <= ring_cut and c["channel"] == "web":
            conversation.mark_missed(c)
    return created


async def run_forever():
    log.info("scheduler started (tick %ss)", config.SCHEDULER_TICK_SECONDS)
    while True:
        try:
            tick()
        except Exception:
            log.exception("scheduler tick failed")
        await asyncio.sleep(config.SCHEDULER_TICK_SECONDS)
