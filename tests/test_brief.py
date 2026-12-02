"""Doctor visit brief: every flag, missed dose and quote links back to the conversation it came from."""
from conftest import AMIRA, CLIN, KARIM, call, say


def brief(client, pid, headers=CLIN):
    return client.get(f"/api/patients/{pid}/summary?days=30", headers=headers).json()


def test_live_call_lines_link_to_their_conversation(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    say(client, cid, AMIRA, "I feel shaky and sweaty")
    S = brief(client, "pat_amira")
    flag = next(f for f in S["flags"] if f["utterance"] == "I feel shaky and sweaty" and f["call_id"] == cid)
    assert "SAFE-HYPO-01" in flag["rule_ids"]
    quote = next(q for q in S["quotes"] if q["call_id"] == cid)
    assert quote["text"] == "I feel shaky and sweaty" and quote["label"] == "Safety flag"   # quoted as said, not rewritten
    call_doc = client.get(f"/api/calls/{cid}", headers=CLIN).json()
    assert any(t["text"] == "I feel shaky and sweaty" for t in call_doc["transcript"])


def test_missed_dose_links_to_the_reminder_call(client):
    cid, _ = call(client, "pat_amira", AMIRA, "pill", med_ids=["metformin"])
    say(client, cid, AMIRA, "no, I didn't take it")
    missed = brief(client, "pat_amira")["adherence"]["metformin"]["missed"]
    assert any(m["call_id"] == cid and m["status"] == "not_taken" for m in missed)


def test_seeded_flags_open_a_real_conversation(client):
    for pid, headers in (("pat_amira", AMIRA), ("pat_karim", KARIM)):
        S = brief(client, pid)
        f = S["flags"][-1]
        assert f["call_id"], pid
        c = client.get(f"/api/calls/{f['call_id']}", headers=headers).json()
        assert any(t["who"] == "patient" and t["text"] == f["utterance"] for t in c["transcript"])
        assert "190" in c["transcript"][-1]["text"] or "doctor" in c["transcript"][-1]["text"]   # the fixed script


def test_quotes_are_unique_and_capped(client):
    q = brief(client, "pat_amira")["quotes"]
    assert len(q) <= 12 and len({x["text"].lower() for x in q}) == len(q)
    assert all(x["text"] for x in q)


def test_brief_respects_patient_access(client):
    assert client.get("/api/patients/pat_amira/summary?days=30", headers=KARIM).status_code == 403


def test_concurrent_cold_starts_seed_the_demo_once(client):
    from app import db, seed
    db.conn().execute("UPDATE meta SET value='old' WHERE key='seed_version'")
    db.conn().commit()
    seed.seed()   # first instance reseeds
    db.conn().execute("UPDATE meta SET value='old' WHERE key='seed_version'")
    db.conn().commit()
    seed.seed()   # a second instance starting at the same time must not write the history again
    flags = [e for e in db.list_events("pat_amira") if e["kind"] == "flag"]
    assert len(flags) == 1
