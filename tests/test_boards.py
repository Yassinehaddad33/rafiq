"""Answer boards (tap instead of speaking) and the voice request's time limits."""
import shutil
import subprocess
from pathlib import Path

import httpx
import pytest

from app import boards, config, conversation, db, llm, voice
from tests.conftest import AMIRA, call, say

ROOT = Path(__file__).resolve().parents[1]


# ---------- boards from the call's own questions ----------
@pytest.mark.parametrize("lang", ["en", "fr", "ar"])
def test_every_checkin_question_gets_a_qualitative_board(lang):
    for field in boards.CHECKIN_CHOICES:
        b = boards.for_step(f"score:{field}", lang)
        assert b["kind"] == "choice" and b["title"]
        assert len(b["options"]) == 3
        assert all(o["label"] == o["value"] for o in b["options"])


def test_taken_board_sends_words_the_call_already_understands():
    for lang in ("en", "fr", "ar"):
        b = boards.for_step("ask_taken", lang)
        assert [o["value"] for o in b["options"]] == ["yes", "not yet", "later"]
        assert [conversation.classify_taken(o["value"]) for o in b["options"]] == ["taken", "not_taken", "later"]
    assert boards.for_step("ask_taken", "fr")["options"][0]["label"] == "Oui, je l'ai pris"


def test_no_board_for_open_questions():
    for step in (None, "feeling", "day", "chat", "anything", "lunch_plan", "glucose"):
        assert boards.for_step(step, "en") is None


def test_positive_checkin_moves_to_open_conversation_without_a_rating(client):
    cid, first = call(client, "pat_amira", AMIRA, "checkin")
    assert first["board"] is None                       # "how are you feeling?" stays an open question
    r = say(client, cid, AMIRA, "fine thanks")
    assert r["step"] == "day" and r["board"] is None
    assert not any("0 to 10" in line or "tired" in line.lower() for line in r["say"])


def test_checkin_uses_qualitative_choices_and_accepts_a_tap(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    say(client, cid, AMIRA, "I've been tired today")
    r = say(client, cid, AMIRA, "very tired")
    assert r["step"].startswith("score:") and r["board"]["id"] == r["step"]
    assert r["board"]["kind"] == "choice"
    r = say(client, cid, AMIRA, r["board"]["options"][0]["value"])
    assert r["step"] != "score:mood"
    say(client, cid, AMIRA, "Good")
    say(client, cid, AMIRA, "Well")
    r = say(client, cid, AMIRA, "no")                   # no glucose reading today
    if r["step"] == "anything":
        say(client, cid, AMIRA, "no")
    saved = db.list_events("pat_amira", kind="symptom")[-1]["data"]
    assert "fatigue: very tired" in saved["notes"].lower()   # kept in the patient's own words


def test_no_board_during_a_safety_script(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "I've been tired today")
    assert r["board"] and r["board"]["kind"] == "choice"
    r = say(client, cid, AMIRA, "I have crushing chest pain and I can't breathe")
    assert r["escalation"] and r["board"] is None


# ---------- boards the model asks for ----------
def test_tags_are_stripped_and_only_known_kinds_count():
    assert boards.split_tag("Is it better or worse? [board:change]") == ("Is it better or worse?", "change")
    assert boards.split_tag("Ok. [board:dance]") == ("Ok.", None)
    assert boards.split_tag("No tag here.") == ("No tag here.", None)
    assert "board" not in boards.split_tag("[[board:yesno]] Did you go out today? [board:yesno]")[0]


def test_model_board_needs_the_matching_question():
    assert boards.from_model("yesno", "That sounds lovely.", "en") is None                     # no question
    assert boards.from_model("scale", "How strong is it?", "en") is None                        # 0 to 10 not said
    b = boards.from_model("scale", "Oh dear. From 0 to 10, how strong is the pain?", "en")
    assert b["kind"] == "scale" and b["options"][4]["value"] == "4 out of 10"
    assert b["title"] == "From 0 to 10, how strong is the pain?"
    b = boards.from_model("change", "Je vois. C'est mieux, pareil, ou moins bien qu'hier ?", "fr")
    assert [o["label"] for o in b["options"]] == ["Mieux", "Pareil", "Moins bien"]


def test_a_tag_is_never_shown_or_spoken():
    from app import speech
    assert speech.clean_reply("Did you sleep well? [board:yesno]") == "Did you sleep well?"
    assert voice.spoken("Did you sleep well? [board:yesno]", "en") == "Did you sleep well?"


@pytest.fixture()
def chatty_model(monkeypatch):
    """The model is on, and always answers a chat turn with a yes/no question and its tag."""
    monkeypatch.setattr(config, "RAFIK_OFFLINE", False)
    monkeypatch.setattr(llm, "structured", lambda *a, **k: None)
    monkeypatch.setattr(llm, "chat", lambda system, messages, **k: "Oh, that's nice. Did you go out for a walk today? [board:yesno]")


def test_model_question_brings_its_board_and_no_means_no_not_goodbye(client, chatty_model):
    cid, _ = call(client, "pat_amira", AMIRA, "pill", slot="08:00")
    r = say(client, cid, AMIRA, "yes")
    while r["step"] not in ("anything", "chat"):
        r = say(client, cid, AMIRA, "yes")
    r = say(client, cid, AMIRA, "my daughter visited this morning")
    assert r["say"][-1].endswith("today?") and "board" not in r["say"][-1]
    assert r["board"]["id"] == "model:yesno" and [o["value"] for o in r["board"]["options"]] == ["Yes", "No", "Not sure"]
    r = say(client, cid, AMIRA, "No")                    # the tapped answer to Rafik's question
    assert not r["ended"]
    r = say(client, cid, AMIRA, "no that's all")         # "that's all" still ends the call
    assert r["ended"]


def test_plain_no_to_anything_else_still_ends_the_call(client):
    cid, _ = call(client, "pat_amira", AMIRA, "pill", slot="08:00")
    r = say(client, cid, AMIRA, "yes")
    while r["step"] not in ("anything", "chat") and not r["ended"]:
        r = say(client, cid, AMIRA, r["board"]["options"][0]["value"] if r.get("board") else "yes")
    assert say(client, cid, AMIRA, "no")["ended"]


def test_the_model_is_told_how_to_ask_and_which_tags_exist():
    s = conversation.PERSONA
    assert "How you ask" in s and "Never guess a cause" in s
    for kind in boards.MODEL_KINDS:
        assert f"[board:{kind}]" in s


# ---------- the voice request never outlives the server ----------
def _key(monkeypatch, post):
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    monkeypatch.setattr(voice.time, "sleep", lambda s: None)
    monkeypatch.setattr(voice.httpx, "post", post)


def test_neighbouring_sentences_are_sent_for_one_intonation(client, monkeypatch):
    bodies = []

    def post(url, headers=None, json=None, timeout=None):
        bodies.append(json)
        assert timeout <= voice.REQUEST_TIMEOUT
        return httpx.Response(200, content=b"ID3ok", request=httpx.Request("POST", url))
    _key(monkeypatch, post)
    r = client.post("/api/tts", json={"text": "Have you taken it?", "lang": "en", "previous_text": "It's 08:00, 1000 mg.",
                                      "next_text": ""}, headers=AMIRA)
    assert r.status_code == 200
    assert bodies[0]["previous_text"] == "It's 8 AM, 1000 milligrams." and "next_text" not in bodies[0]


def test_refused_context_is_dropped_not_fatal(client, monkeypatch):
    bodies = []

    def post(url, headers=None, json=None, timeout=None):
        bodies.append(dict(json))
        if "previous_text" in json:
            return httpx.Response(422, content=b'{"detail":"unexpected field"}', request=httpx.Request("POST", url))
        return httpx.Response(200, content=b"ID3ok", request=httpx.Request("POST", url))
    _key(monkeypatch, post)
    r = client.post("/api/tts", json={"text": "Hello.", "previous_text": "Hi."}, headers=AMIRA)
    assert r.status_code == 200 and "previous_text" not in bodies[-1]


def test_a_slow_elevenlabs_answers_502_in_time_and_stays_on(client, monkeypatch):
    calls = []

    def post(url, headers=None, json=None, timeout=None):
        calls.append(timeout)
        raise httpx.ReadTimeout("slow", request=httpx.Request("POST", url))
    _key(monkeypatch, post)
    monkeypatch.setattr(voice, "TTS_DEADLINE", 2.5)
    r = client.post("/api/tts", json={"text": "Hello there."}, headers=AMIRA)
    assert r.status_code == 502                    # "try again": the browser says this part only
    assert voice.enabled()                         # ElevenLabs is not switched off for the rest of the call
    assert calls and all(t <= 2.5 for t in calls)


def test_busy_elevenlabs_answers_502_not_503(client, monkeypatch):
    _key(monkeypatch, lambda url, **k: httpx.Response(503, content=b"busy", request=httpx.Request("POST", url)))
    assert client.post("/api/tts", json={"text": "Hello."}, headers=AMIRA).status_code == 502
    assert voice.enabled()


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_speech_parts_in_node():
    r = subprocess.run(["node", str(ROOT / "tests" / "js" / "speech-parts.test.mjs")], cwd=ROOT, capture_output=True,
                       text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
