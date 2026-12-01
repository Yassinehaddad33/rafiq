"""The female companion introduces herself as Rafika, the male one as Rafik, in every language."""
import pytest

from app import conversation, db, voice
from tests.conftest import AMIRA, say


def _start(client, lang, companion=None, answer_as=None):
    db.update_patient("pat_amira", language=lang)
    body = {"kind": "checkin"}
    if companion:
        body["companion"] = companion
    c = client.post("/api/patients/pat_amira/calls", json=body, headers=AMIRA).json()
    first = client.post(f"/api/calls/{c['id']}/answer", json={"companion": answer_as} if answer_as else None, headers=AMIRA).json()
    return c["id"], " ".join(first["say"])


@pytest.mark.parametrize("lang, him, her", [("en", "RAFIK", "Rafika"), ("fr", "RAFIK", "Rafika"), ("ar", "رفيق", "رفيقة")])
def test_greeting_says_who_is_calling(client, lang, him, her):
    _, hello = _start(client, lang)
    assert him in hello and her not in hello
    _, hello = _start(client, lang, companion="female")
    assert her in hello


def test_a_scheduled_call_takes_the_companion_chosen_in_the_app_when_answered(client):
    _, hello = _start(client, "en", answer_as="female")
    assert "Rafika" in hello


def test_rafika_speaks_of_herself_in_the_feminine_in_french():
    call = {"context": {"lang": "fr", "companion": "female"}, "state": {}}
    assert conversation.as_companion(call, "Je suis désolé, c'est beaucoup.") == "Je suis désolée, c'est beaucoup."
    assert conversation.as_companion(call, "Je suis vraiment content pour vous.") == "Je suis vraiment contente pour vous."
    assert conversation.as_companion(call, "Vous êtes content ?") == "Vous êtes content ?"      # the patient is not changed
    him = {"context": {"lang": "fr", "companion": "male"}, "state": {}}
    assert conversation.as_companion(him, "Je suis désolé.") == "Je suis désolé."


def test_the_model_is_told_its_name(client):
    call = {"context": {"lang": "en", "date": "2026-03-12"}, "transcript": [], "state": {"companion": "female"}}
    s = conversation._system(call, {"display_name": "Amira", "age": 68, "city": "Tunis", "plan": {}})
    assert s.startswith("You are Rafika, a woman")
    call["state"]["companion"] = "male"
    assert conversation._system(call, {"display_name": "Amira", "plan": {}}).startswith("You are Rafik, a man")


def test_rafika_is_said_ra_fee_ka():
    assert voice.spoken("Hello Amira, it's Rafika.", "en") == "Hello Amira, it's Rafeeka."
    assert voice.spoken("Hello Amira, it's RAFIK.", "en") == "Hello Amira, it's Rafeek."
    assert voice.spoken("Rafika", "ar") == "رفيقة"


def test_whole_call_keeps_her_name(client):
    cid, _ = _start(client, "en", companion="female")
    r = say(client, cid, AMIRA, "fine thanks")
    assert r["say"] and "RAFIK" not in " ".join(r["say"])
