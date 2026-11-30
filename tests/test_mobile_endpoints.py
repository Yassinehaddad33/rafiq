"""Endpoints added for the phone app: preferences, notes, lab report explainer."""
from tests.conftest import AMIRA, KARIM, CLIN, call


def test_prefs_keep_plan_confirmed(client):
    r = client.post("/api/patients/pat_amira/prefs", json={"language": "fr", "family_sharing": False}, headers=AMIRA)
    assert r.status_code == 200
    p = client.get("/api/patients/pat_amira", headers=AMIRA).json()
    assert p["language"] == "fr"
    assert p["plan"]["family"]["sharing"] is False
    assert p["plan_status"] == "confirmed"


def test_patient_cannot_change_other_patient(client):
    assert client.post("/api/patients/pat_karim/prefs", json={"language": "fr"}, headers=AMIRA).status_code in (403, 404)
    assert client.post("/api/patients/pat_karim/notes", json={"kind": "question_for_doctor", "text": "hi"}, headers=AMIRA).status_code in (403, 404)


def test_question_note_is_logged(client):
    r = client.post("/api/patients/pat_amira/notes", json={"kind": "question_for_doctor", "text": "Why is my HbA1c high?"}, headers=AMIRA).json()
    assert not r.get("escalation")
    s = client.get("/api/patients/pat_amira/summary?days=14", headers=CLIN).json()
    assert any("HbA1c" in (q.get("text") or str(q)) for q in s["questions"])


def test_alarming_note_escalates(client):
    r = client.post("/api/patients/pat_amira/notes", json={"kind": "family_message", "text": "I have chest pain right now"}, headers=AMIRA).json()
    assert r["escalation"]
    assert "190" in r["escalation"]["script"]


def test_unknown_note_kind_rejected(client):
    assert client.post("/api/patients/pat_amira/notes", json={"kind": "dose_change", "text": "x"}, headers=AMIRA).status_code in (400, 422)


def test_lab_report_compares_with_doctor_targets(client):
    r = client.post("/api/patients/pat_amira/lab-report", data={"demo": "1"}, headers=AMIRA).json()
    assert r["simulated"] is True
    levels = {i["name"]: i["level"] for i in r["items"]}
    assert levels["HbA1c"] == "above"
    assert any(lv == "info" for lv in levels.values())  # unknown tests are passed to the doctor
    text = " ".join(i["text"] for i in r["items"]) + r["closing"]
    for bad in ("don't worry", "nothing serious", "normal for you"):
        assert bad not in text.lower()
    assert "doctor" in r["closing"].lower() or "Dr." in r["closing"]


def test_pill_call_returns_med_id_and_slot(client):
    _, first = call(client, "pat_amira", AMIRA, "pill", slot="21:00", channel="web")
    assert first["med_id"] == "insulin_glargine" or first["med_id"]
    assert first["context"]["slot"] == "21:00"


def test_patient_view_has_today_and_appointments(client):
    p = client.get("/api/patients/pat_karim", headers=KARIM).json()
    assert p["plan"]["appointments"][0]["time"] == "09:00"
    assert "today_doses" in p and p["today"]


def test_look_is_saved_per_patient_and_validated(client):
    assert client.get("/api/patients/pat_amira/look", headers=AMIRA).json()["outfit"] == "sweater"   # default
    look = {"outfit": "jebba", "color": "#6e1f2a", "hat": True, "glasses": "round", "beard": "short", "hair": "salt", "eyes": 1, "nose": -1}
    r = client.put("/api/patients/pat_amira/look", json=look, headers=AMIRA)
    assert r.status_code == 200
    got = client.get("/api/patients/pat_amira/look", headers=AMIRA).json()
    assert {k: got[k] for k in look} == look
    assert client.get("/api/patients/pat_karim/look", headers=KARIM).json()["outfit"] == "sweater"  # not shared
    assert client.put("/api/patients/pat_amira/look", json={"pic": "chechia-tassel"}, headers=AMIRA).status_code == 200
    assert client.get("/api/patients/pat_amira/look", headers=AMIRA).json()["pic"] == "chechia-tassel"
    for bad in ({"outfit": "cape"}, {"color": "red"}, {"eyes": 5}, {"glasses": "<script>"}, {"pic": "../../etc/passwd"}, {"pic": "A<b>"}):
        assert client.put("/api/patients/pat_amira/look", json=bad, headers=AMIRA).status_code == 422


def test_look_cannot_be_read_or_changed_by_others(client):
    assert client.put("/api/patients/pat_karim/look", json={"outfit": "suit"}, headers=AMIRA).status_code in (403, 404)
    assert client.get("/api/patients/pat_karim/look", headers=AMIRA).status_code in (403, 404)
    assert client.put("/api/patients/pat_amira/look", json={"outfit": "suit"}, headers=CLIN).status_code == 403


def test_lab_report_accepts_pdf_as_document(client, monkeypatch):
    from app import llm
    seen = {}
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "structured", lambda system, user, *a, **k: seen.setdefault("user", user) and
                        {"report_date": None, "values": [{"name": "HbA1c", "value": 8.1, "unit": "%", "reference_range": None}]})
    r = client.post("/api/patients/pat_amira/lab-report", headers=AMIRA,
                    files={"photo": ("report.pdf", b"%PDF-1.4 synthetic", "application/pdf")})
    assert r.status_code == 200 and r.json()["simulated"] is False
    assert seen["user"][0]["type"] == "document"
    assert seen["user"][0]["source"]["media_type"] == "application/pdf"


def test_lab_report_rejects_fake_pdf(client):
    r = client.post("/api/patients/pat_amira/lab-report", headers=AMIRA,
                    files={"photo": ("report.pdf", b"<html>not a pdf</html>", "application/pdf")})
    assert r.status_code == 415


def test_lab_report_pdf_needs_patient_access(client):
    r = client.post("/api/patients/pat_karim/lab-report", headers=AMIRA,
                    files={"photo": ("report.pdf", b"%PDF-1.4 synthetic", "application/pdf")})
    assert r.status_code in (403, 404)
