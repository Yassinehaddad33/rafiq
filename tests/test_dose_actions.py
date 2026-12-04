"""Answering a dose in the Care screen, without a call."""
from datetime import datetime, timedelta, timezone

from app import conversation, db, scheduler
from conftest import AMIRA, CLIN, KARIM

URL = "/api/patients/pat_amira/doses"


def post(client, status, med_id="metformin", slot="08:00", headers=AMIRA):
    return client.post(URL, json={"med_id": med_id, "slot": slot, "status": status}, headers=headers)


def test_taken_shows_in_today_and_summary(client):
    assert post(client, "taken").status_code == 200
    assert client.get("/api/patients/pat_amira", headers=AMIRA).json()["today_doses"]["metformin|08:00"] == "taken"
    s = client.get("/api/patients/pat_amira/summary?days=7", headers=AMIRA).json()
    assert s["adherence"]["metformin"]["grid"][f"{s['period']['end']}|08:00"] == "taken"


def test_last_answer_wins(client):
    post(client, "not_taken")
    post(client, "taken")
    assert client.get("/api/patients/pat_amira", headers=AMIRA).json()["today_doses"]["metformin|08:00"] == "taken"


def test_not_taken_returns_plan_wording_and_flags_insulin(client):
    assert post(client, "not_taken").json()["missed_dose_instruction"]
    post(client, "not_taken", med_id="glargine", slot="21:00")
    assert db.list_events("pat_amira", kind="flag")[-1]["rule_ids"] == ["SAFE-INSULIN-SKIP-01"]


def test_rejects_unknown_dose_other_patient_and_clinician(client):
    assert post(client, "taken", slot="13:00").status_code == 422
    assert post(client, "taken", med_id="nope").status_code == 422
    assert post(client, "skipped").status_code == 422
    assert post(client, "taken", headers=KARIM).status_code == 403
    assert post(client, "taken", headers=CLIN).status_code == 403


def test_later_calls_back_unless_answered_since(client):
    post(client, "later")
    old = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
    e = db.list_events("pat_amira", kind="dose")[-1]
    db.conn().execute("UPDATE events SET ts=? WHERE id=?", (old, e["id"]))
    db.conn().commit()
    post(client, "taken")   # took it before the call back
    assert scheduler.tick(datetime(2026, 1, 1, 3, 0, tzinfo=conversation.TZ)) == []
    post(client, "later", slot="20:00")
    e = db.list_events("pat_amira", kind="dose")[-1]
    db.conn().execute("UPDATE events SET ts=? WHERE id=?", (old, e["id"]))
    db.conn().commit()
    created = scheduler.tick(datetime(2026, 1, 1, 3, 0, tzinfo=conversation.TZ))
    assert [c["context"]["slot"] for c in created] == ["20:00"]
