"""F2 pill calls, F5 check-ins, F7 glucose capture, lunch call, scheduler."""
from datetime import datetime, timedelta, timezone

from app import conversation, db, rules, scheduler
from conftest import CLIN, KARIM, AMIRA, call, say


def test_pill_call_states_dose_word_for_word(client):
    _, first = call(client, "pat_amira", AMIRA, "pill", slot="08:00")
    text = " ".join(first["say"])
    assert "Metformin: 1000 mg" in text and "Dr. Hela Gharbi" in text


def test_not_taken_reads_clinician_instruction(client):
    cid, _ = call(client, "pat_amira", AMIRA, "pill", slot="08:00")
    r = say(client, cid, AMIRA, "not yet, I forgot")
    assert "skip the missed dose" in r["say"][0]


def test_answers_are_understood():
    assert conversation.classify_taken("yes I did") == "taken"
    assert conversation.classify_taken("oui je l'ai pris le matin") == "taken"
    assert conversation.classify_taken("not yet") == "not_taken"
    assert conversation.classify_taken("plus tard") == "later"
    assert conversation.classify_taken("I took it, no problem") == "taken"


def test_unclear_answer_is_asked_again(client):
    cid, _ = call(client, "pat_amira", AMIRA, "pill", slot="08:00")
    r = say(client, cid, AMIRA, "what time is it?")
    assert "didn't understand" in r["say"][0]


def test_later_gets_one_call_back(client):
    cid, _ = call(client, "pat_amira", AMIRA, "pill", slot="08:00")
    say(client, cid, AMIRA, "later")
    e = db.list_events("pat_amira", kind="dose")[-1]
    old = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
    db.conn().execute("UPDATE events SET ts=? WHERE id=?", (old, e["id"]))
    db.conn().commit()
    created = scheduler.tick(datetime(2026, 1, 1, 3, 0, tzinfo=conversation.TZ))
    assert [c["kind"] for c in created] == ["pill"] and created[0]["context"]["med_ids"] == ["metformin"]
    assert scheduler.tick(datetime(2026, 1, 1, 3, 0, tzinfo=conversation.TZ)) == []   # only once


def test_checkin_turns_speech_into_scores(client):
    cid, first = call(client, "pat_karim", KARIM, "checkin")
    for t in ["not great, my wrists are stiff", "7", "6", "five", "4", "I worked from home", "no"]:
        r = say(client, cid, KARIM, t)
    assert r["ended"]
    sym = db.list_events("pat_karim", kind="symptom")[-1]["data"]
    assert (sym["fatigue"], sym["pain"], sym["mood"], sym["sleep"]) == (7, 6, 5, 4)
    assert "worked from home" in sym["notes"]


def test_glucose_without_unit_is_never_logged(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    for t in ["fine", "3", "7", "7", "nothing special"]:
        say(client, cid, AMIRA, t)
    r = say(client, cid, AMIRA, "it was 135")
    assert "milligrams per decilitre" in r["say"][0]
    r = say(client, cid, AMIRA, "I don't know")
    glus = [e for e in db.list_events("pat_amira", kind="glucose") if e["source"].startswith("call:")]
    assert glus == []
    notes = db.list_events("pat_amira", kind="note")
    assert notes[-1]["data"]["kind"] == "glucose_unit_missing"


def test_glucose_units_are_converted():
    assert rules.parse_glucose("1.2 g/L à jeun")["mg_dl"] == 120
    assert rules.parse_glucose("6.1 mmol")["mg_dl"] == 110
    assert rules.parse_glucose("98 mg/dl fasting")["context"] == "fasting"
    assert rules.evaluate_glucose(52, {})["level"] == "hypo_l2"


def test_low_glucose_in_call_escalates(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    for t in ["fine", "3", "7", "7", "nothing special"]:
        say(client, cid, AMIRA, t)
    r = say(client, cid, AMIRA, "62 mg/dL just now")
    assert r["ended"] and any("190" in s for s in r["say"])


def test_lunch_call_checks_against_targets(client):
    cid, _ = call(client, "pat_amira", AMIRA, "lunch")
    r = say(client, cid, AMIRA, "couscous with lamb and bread, and a coca")
    text = " ".join(r["say"])
    assert "above your prescribed 60 g per meal" in text
    meal = db.list_events("pat_amira", kind="meal")[-1]
    assert "MEAL-CARB-01" in meal["rule_ids"] and meal["data"]["planned"]


def test_scheduler_fires_once_at_plan_time(client):
    at8 = datetime(2026, 3, 2, 8, 1, tzinfo=conversation.TZ)
    created = scheduler.tick(at8)
    assert sorted((c["patient_id"], c["kind"]) for c in created) == [("pat_amira", "pill"), ("pat_karim", "pill")]
    assert scheduler.tick(at8) == []


def test_scheduler_respects_consent(client):
    client.post("/api/patients/pat_amira/consent", json={"accepted": False}, headers=AMIRA)
    created = scheduler.tick(datetime(2026, 3, 2, 8, 1, tzinfo=conversation.TZ))
    assert [c["patient_id"] for c in created] == ["pat_karim"]
    r = client.post("/api/patients/pat_amira/calls", json={"kind": "pill"}, headers=CLIN)
    assert r.status_code == 409


def test_checkin_times_vary_by_day_and_stay_in_window():
    a = scheduler.checkin_times("p", "2026-03-01", [["10:00", "11:30"]])[0]
    b = scheduler.checkin_times("p", "2026-03-02", [["10:00", "11:30"]])[0]
    assert "10:00" <= a <= "11:30" and "10:00" <= b <= "11:30"


def test_unanswered_call_is_logged_as_missed(client):
    c = client.post("/api/patients/pat_amira/calls", json={"kind": "pill", "slot": "08:00"}, headers=AMIRA).json()
    client.post(f"/api/calls/{c['id']}/decline", headers=AMIRA)
    d = db.list_events("pat_amira", kind="dose")[-1]
    assert d["data"]["status"] == "no_answer"
