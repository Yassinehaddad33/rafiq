"""Conversation memory: only attributed, non-clinical facts are stored and used."""
from app import conversation, db, llm, memory

from conftest import AMIRA, KARIM

PID = "pat_amira"


def _call(text: str, cid: str = "call_test") -> dict:
    return {"id": cid, "transcript": [{"who": "patient", "text": text}], "state": {}}


def test_offline_extraction_stores_nothing(client):
    assert memory.extract(_call("My daughter Leila visits every Sunday."), db.get_patient(PID)) == []
    assert db.list_events(PID, kind="memory") == []


def test_only_attributed_non_clinical_memories_are_stored(client, monkeypatch):
    said = "My daughter Leila visits every Sunday. I hate the smell of mloukhia. I take 14 units of insulin."
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "structured", lambda *a, **k: {"memories": [
        {"category": "family", "text": "daughter Leila visits every Sunday",
         "quote": "My daughter Leila visits every Sunday", "confidence": 0.9},
        {"category": "dislike", "text": "hates the smell of mloukhia",
         "quote": "I hate the smell of mloukhia", "confidence": 0.75},
        {"category": "preference", "text": "takes 14 units of insulin",
         "quote": "I take 14 units of insulin", "confidence": 0.95},
        {"category": "family", "text": "has a son who is a doctor",
         "quote": "my son is a doctor", "confidence": 0.9},
        {"category": "family", "text": "maybe something",
         "quote": "My daughter Leila visits every Sunday", "confidence": 0.4},
    ]})
    added = memory.extract(_call(said), db.get_patient(PID))
    assert [e["data"]["text"] for e in added] == ["daughter Leila visits every Sunday",
                                                  "hates the smell of mloukhia"]
    assert [e["data"]["status"] for e in added] == ["confirmed", "proposed"]


def test_memory_is_not_stored_twice(client, monkeypatch):
    item = {"category": "routine", "text": "walks to the souk on Tuesdays",
            "quote": "I walk to the souk on Tuesdays", "confidence": 0.9}
    monkeypatch.setattr(llm, "available", lambda: True)
    monkeypatch.setattr(llm, "structured", lambda *a, **k: {"memories": [item]})
    call, patient = _call("I walk to the souk on Tuesdays."), db.get_patient(PID)
    assert len(memory.extract(call, patient)) == 1
    assert memory.extract(call, patient) == []


def test_only_confirmed_memories_reach_the_prompt(client):
    db.add_event(PID, "memory", {"text": "daughter Leila visits Sundays", "category": "family", "status": "confirmed"})
    db.add_event(PID, "memory", {"text": "hates mloukhia", "category": "dislike", "status": "proposed"})
    lines = memory.for_prompt(db.get_patient(PID))
    assert any("Leila" in line for line in lines)
    assert not any("mloukhia" in line for line in lines)
    assert "Leila" in conversation.patient_facts(db.get_patient(PID))


def test_patient_reviews_confirms_and_forgets_a_memory(client):
    e = db.add_event(PID, "memory", {"text": "daughter Leila visits Sundays", "category": "family", "status": "proposed"})
    assert client.get(f"/api/patients/{PID}/memories", headers=AMIRA).json()["memories"][0]["id"] == e["id"]
    assert client.get(f"/api/patients/{PID}/memories", headers=KARIM).status_code == 403
    r = client.post(f"/api/patients/{PID}/memories/{e['id']}", json={"status": "confirmed"}, headers=AMIRA)
    assert r.json()["status"] == "confirmed"
    assert client.delete(f"/api/patients/{PID}/memories/{e['id']}", headers=AMIRA).status_code == 200
    assert db.get_event(e["id"]) is None
