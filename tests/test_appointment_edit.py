"""Editing an appointment: validation, confirmation-safe saving, permissions, and reminders following the change."""
import shutil
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app import conversation, db, scheduler
from tests.conftest import AMIRA, KARIM, CLIN


def _appt(client, headers=KARIM, pid="pat_karim"):
    return client.get(f"/api/patients/{pid}", headers=headers).json()["plan"]["appointments"][0]


def _body(a, **kw):
    return {"was": {"date": a["date"], "time": a["time"]}, "date": a["date"], "time": a["time"],
            "with": a["with"], "place": a.get("place", ""), "notes": "", **kw}


def test_patient_edits_and_plan_stays_confirmed(client):
    a = _appt(client)
    day = (conversation.local_now().date() + timedelta(days=9)).isoformat()
    r = client.put("/api/patients/pat_karim/appointments/0", headers=KARIM,
                   json=_body(a, date=day, time="14:15", place="Hôpital Habib Bourguiba", notes="Bring the blood test"))
    assert r.status_code == 200, r.text
    p = r.json()
    new = p["plan"]["appointments"][0]
    assert (new["date"], new["time"], new["place"], new["notes"]) == (day, "14:15", "Hôpital Habib Bourguiba", "Bring the blood test")
    assert new["what"] == a["what"]                    # fields the form does not show are kept
    assert p["plan_status"] == "confirmed"             # logistics, not a prescription
    ev = db.list_events("pat_karim", kind="appointment_change")[-1]["data"]
    assert ev["before"]["time"] == a["time"] and ev["after"]["time"] == "14:15"


def test_reminders_follow_the_new_time(client):
    a = _appt(client)
    day = conversation.local_now().date() + timedelta(days=3)
    client.put("/api/patients/pat_karim/appointments/0", headers=KARIM, json=_body(a, date=day.isoformat(), time="11:00"))
    p = db.get_patient("pat_karim")
    soon = datetime.combine(day, datetime.min.time()).replace(hour=9)   # 2 hours before the new time
    assert [w for w, x in scheduler.due_appointments(p, soon) if x["time"] == "11:00"] == ["appt_soon"]
    old_soon = datetime.combine(day, datetime.min.time()).replace(hour=7)   # 2 hours before the old 09:00
    assert scheduler.due_appointments(p, old_soon) == []


def test_invalid_values_rejected_and_nothing_saved(client):
    a = _appt(client)
    yesterday = (conversation.local_now().date() - timedelta(days=1)).isoformat()
    for bad in ({"date": yesterday}, {"date": "31/12"}, {"time": "25:00"}, {"time": "9h"}, {"with": "  "}):
        r = client.put("/api/patients/pat_karim/appointments/0", headers=KARIM, json=_body(a, **bad))
        assert r.status_code == 422, bad
    assert _appt(client) == a


def test_stale_screen_cannot_overwrite(client):
    a = _appt(client)
    r = client.put("/api/patients/pat_karim/appointments/0", headers=KARIM, json={**_body(a, time="15:00"), "was": {"date": a["date"], "time": "08:00"}})
    assert r.status_code == 409
    assert _appt(client) == a


def test_permissions(client):
    a = _appt(client)
    assert client.put("/api/patients/pat_karim/appointments/0", headers=AMIRA, json=_body(a, time="15:00")).status_code == 403
    assert client.put("/api/patients/pat_karim/appointments/5", headers=KARIM, json=_body(a)).status_code == 404
    assert client.put("/api/patients/pat_karim/appointments/0", json=_body(a)).status_code == 401
    r = client.put("/api/patients/pat_karim/appointments/0", headers=CLIN, json=_body(a, time="15:00"))   # linked doctor
    assert r.status_code == 200 and r.json()["plan"]["appointments"][0]["time"] == "15:00"


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_spoken_date_and_time_in_node():
    root = Path(__file__).resolve().parents[1]
    r = subprocess.run(["node", str(root / "tests" / "js" / "spoken-datetime.test.mjs")], cwd=root, capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
