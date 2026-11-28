"""On serverless hosts each request can land on a different server with its own database.
The phone app carries a signed snapshot of the call so the conversation never breaks."""
from tests.conftest import AMIRA


def _switch_server(tmp_path, monkeypatch, n):
    from app import config, db, seed
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / f"other{n}.db"))
    db.reset_connection()
    seed.seed(force=True)


def test_call_survives_server_switches(client, tmp_path, monkeypatch):
    c = client.post("/api/patients/pat_amira/calls", json={"kind": "checkin"}, headers=AMIRA).json()
    _switch_server(tmp_path, monkeypatch, 1)
    r = client.post(f"/api/calls/{c['id']}/answer", headers={**AMIRA, "X-Rafik-Call": c["snapshot"]})
    assert r.status_code == 200, r.text
    snap = r.json()["snapshot"]
    for i, text in enumerate(["I'm fine", "4", "6"]):
        _switch_server(tmp_path, monkeypatch, 10 + i)
        r = client.post(f"/api/calls/{c['id']}/say", json={"text": text}, headers={**AMIRA, "X-Rafik-Call": snap})
        assert r.status_code == 200, r.text
        snap = r.json()["snapshot"]
    assert r.json()["step"] != "feeling"   # the conversation moved on, it did not restart


def test_forged_snapshot_is_refused(client, tmp_path, monkeypatch):
    c = client.post("/api/patients/pat_amira/calls", json={"kind": "checkin"}, headers=AMIRA).json()
    _switch_server(tmp_path, monkeypatch, 2)
    raw, sig = c["snapshot"].rsplit(".", 1)
    r = client.post(f"/api/calls/{c['id']}/answer", headers={**AMIRA, "X-Rafik-Call": raw + "." + "0" * 32})
    assert r.status_code == 404


def test_snapshot_cannot_be_used_by_another_patient(client, tmp_path, monkeypatch):
    c = client.post("/api/patients/pat_amira/calls", json={"kind": "checkin"}, headers=AMIRA).json()
    _switch_server(tmp_path, monkeypatch, 3)
    r = client.post(f"/api/calls/{c['id']}/answer", headers={"X-Rafik-Token": "demo-karim", "X-Rafik-Call": c["snapshot"]})
    assert r.status_code == 403


def test_meal_correction_on_another_server(client, tmp_path, monkeypatch):
    m = client.post("/api/patients/pat_amira/meals", data={"demo": "1"}, headers=AMIRA).json()
    _switch_server(tmp_path, monkeypatch, 4)
    r = client.put(f"/api/patients/pat_amira/meals/{m['event_id']}", json={"items": [{"food_id": "salad_fresh", "grams": 150}]}, headers=AMIRA)
    assert r.status_code == 200 and r.json()["corrected"] is True
