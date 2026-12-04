"""F11 phone path: the Twilio webhooks drive the same call engine (no real call is placed in tests)."""
from conftest import AMIRA


def test_twiml_flow(client):
    c = client.post("/api/patients/pat_amira/calls", json={"kind": "pill", "slot": "08:00", "channel": "web"}, headers=AMIRA).json()
    r = client.post(f"/twilio/voice/{c['id']}", data={"CallSid": "CA1"})
    # the phone voice gets the spoken form (app/speech.py): units and times in words, same values
    assert r.status_code == 200 and "<Gather" in r.text and "Metformin: 1000 milligrams" in r.text and 'language="en-US"' in r.text
    assert "8 AM" in r.text
    r = client.post(f"/twilio/gather/{c['id']}", data={"SpeechResult": "yes I took it"})
    assert "noted" in r.text and "<Gather" in r.text
    r = client.post(f"/twilio/gather/{c['id']}", data={"SpeechResult": "no that's all"})
    assert "<Hangup" in r.text


def test_twiml_escalation_hangs_up_after_script(client):
    c = client.post("/api/patients/pat_amira/calls", json={"kind": "checkin", "channel": "web"}, headers=AMIRA).json()
    client.post(f"/twilio/voice/{c['id']}", data={})
    r = client.post(f"/twilio/gather/{c['id']}", data={"SpeechResult": "I have chest pain"})
    assert "190" in r.text and "<Hangup" in r.text


def test_no_answer_status_marks_missed(client):
    c = client.post("/api/patients/pat_amira/calls", json={"kind": "pill", "slot": "20:00", "channel": "web"}, headers=AMIRA).json()
    client.post(f"/twilio/status/{c['id']}", data={"CallStatus": "no-answer"})
    assert client.get(f"/api/calls/{c['id']}", headers=AMIRA).json()["status"] == "missed"


def test_phone_call_speaks_with_the_chosen_companions_voice(monkeypatch):
    from app import config, telephony
    asked = []
    monkeypatch.setattr(config, "PUBLIC_BASE_URL", "https://example.test")
    monkeypatch.setattr(telephony.tts_voice, "synth", lambda s, lang, companion="male": asked.append(companion) or ("k1", b""))
    for who, want in (("female", "female"), ("male", "male"), (None, "male"), ("robot", "male")):
        asked.clear()
        r = telephony._twiml({"id": "c1", "context": {"lang": "en", "companion": who}, "state": {}}, ["Hello."], True)
        assert asked == [want] and "/voice/k1.mp3" in r.body.decode()
