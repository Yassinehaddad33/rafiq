"""Rafik as a companion: varied wording, listening, emotional support, memory. Safety scripts still win."""
import json
from types import SimpleNamespace

from app import companion, config, conversation, db, llm
from conftest import AMIRA, KARIM, call, say


def _all_lines():
    for table in (companion.EN, companion.FR, companion.EN_FOLLOW, companion.FR_FOLLOW, companion.EN_SUPPORT,
                  companion.FR_SUPPORT):
        for v in table.values():
            yield from v
    for table in (companion.EN_COND, companion.FR_COND):
        for v in table.values():
            yield from v
    yield from companion.EN_REFLECT + companion.FR_REFLECT


def test_companion_lines_never_say_medical_or_reassuring_things():
    for line in _all_lines():
        assert not conversation.BLOCKED_RE.search(line), line
        assert "normal" not in line.lower(), line


def test_feelings_and_topics_are_read():
    assert companion.read("I feel so lonely since my son left")[0] == "lonely"
    assert companion.read("not great, my wrists are stiff")[:2] == ["pain", "mild_low"]
    assert companion.read("fine thanks") == ["okay"]
    assert companion.read("je suis triste") == ["low"]
    assert companion.strong_feeling(companion.read("I'm really stressed about work")) == "anxious"
    assert companion.reflect("I'm sad because my daughter moved to France") == "because your daughter moved to France"


def test_lines_do_not_repeat_back_to_back():
    st = {}
    opts = ["a", "b", "c"]
    seq = [companion.pick(st, "k", opts) for _ in range(9)]
    assert all(x != y for x, y in zip(seq, seq[1:]))
    assert set(seq[:3]) == {"a", "b", "c"}


def test_calls_do_not_all_sound_the_same(client):
    openings = set()
    for _ in range(6):
        _, first = call(client, "pat_amira", AMIRA, "checkin")
        openings.add(" ".join(first["say"]))
    assert len(openings) >= 3


def test_low_mood_gets_listening_and_a_calming_exercise_then_the_checkin_resumes(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "I feel really down because my daughter moved to France")
    text = " ".join(r["say"])
    assert "your daughter moved to France" in text and r["step"] == "support_listen"
    r = say(client, cid, AMIRA, "I miss her, the house is quiet")
    assert r["step"] == "support_offer" and "minute" in r["say"][-1]
    r = say(client, cid, AMIRA, "yes ok")
    assert r["step"] == "support_after" and len(r["say"]) >= 4
    r = say(client, cid, AMIRA, "a little better, thank you")
    assert r["step"].startswith("score:")
    for t in ["4", "5", "6", "I cooked", "no", "no"]:
        r = say(client, cid, AMIRA, t)
    assert r["ended"]
    sym = db.list_events("pat_amira", kind="symptom")[-1]["data"]
    assert (sym["fatigue"], sym["mood"], sym["sleep"]) == (4, 5, 6)
    notes = [e["data"]["kind"] for e in db.list_events("pat_amira", kind="note")]
    assert "wellbeing" in notes


def test_breathing_for_stress_and_care_team_told_when_still_low(client):
    cid, _ = call(client, "pat_karim", KARIM, "checkin")
    say(client, cid, KARIM, "I'm so stressed, work is crazy")
    r = say(client, cid, KARIM, "deadlines everywhere")
    assert "breathing" in r["say"][-1]
    r = say(client, cid, KARIM, "sure")
    assert any("Breathe in" in s for s in r["say"])
    r = say(client, cid, KARIM, "still not great")
    assert any("care team" in s for s in r["say"])
    flags = [e["data"]["label"] for e in db.list_events("pat_karim", kind="flag")]
    assert any("emotional support" in f for f in flags)


def test_very_low_mood_score_opens_support(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    for t in ["not great today", "5"]:
        say(client, cid, AMIRA, t)
    r = say(client, cid, AMIRA, "2")
    assert r["step"] == "support_listen" and "2 out of 10" in r["say"][0]


def test_declining_the_exercise_is_respected(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    say(client, cid, AMIRA, "I feel so lonely")
    say(client, cid, AMIRA, "nobody visits anymore")
    r = say(client, cid, AMIRA, "no thanks")
    assert r["step"].startswith("score:")


def test_crisis_words_still_get_the_fixed_script_during_support(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    say(client, cid, AMIRA, "I feel really down today")
    r = say(client, cid, AMIRA, "I want to end my life")
    assert r["escalation"]["severity"] == "crisis" and r["ended"] and "not alone" in r["say"][0]


def test_rafik_remembers_the_last_checkin(client):
    db.add_event("pat_amira", "symptom", {"fatigue": 3, "mood": 3, "sleep": 6, "notes": ""})
    _, first = call(client, "pat_amira", AMIRA, "checkin")
    assert "Last time" in " ".join(first["say"])


def test_goodbye_remembers_what_was_talked_about(client):
    cid, _ = call(client, "pat_amira", AMIRA, "lunch")
    say(client, cid, AMIRA, "couscous")
    say(client, cid, AMIRA, "my grandchildren are visiting this weekend")
    r = say(client, cid, AMIRA, "no that's all")
    assert r["ended"] and "family" in r["say"][-1]


def test_claude_gets_the_patient_context_and_the_call_so_far(client, monkeypatch):
    sent = []

    class Msgs:
        def create(self, **kw):
            sent.append(kw)
            return SimpleNamespace(content=[SimpleNamespace(type="text", text="Oh, a full house! That sounds lively.")],
                                   stop_reason="end_turn", model=kw["model"])
    monkeypatch.setattr(config, "RAFIK_OFFLINE", False)
    monkeypatch.setattr(llm, "_client", SimpleNamespace(beta=SimpleNamespace(messages=Msgs()), messages=Msgs()))
    monkeypatch.setattr(conversation, "classify_taken", lambda text: "taken")
    cid, _ = call(client, "pat_amira", AMIRA, "lunch")
    monkeypatch.setattr(conversation, "extract_foods_from_speech", lambda text: [])
    say(client, cid, AMIRA, "not sure yet")
    r = say(client, cid, AMIRA, "my grandchildren are all here today")
    assert r["say"][0] == "Oh, a full house! That sounds lively."
    system = sent[-1]["system"]
    assert "type 2 diabetes" in system and "Amira" in system and "Never give medical advice" in system
    assert any("grandchildren" in m["content"] for m in sent[-1]["messages"])


def _fake_screen(monkeypatch, flagged):
    from app import safety

    def llm_check(text, recent=None):
        if any(f in text for f in flagged):
            return {"id": "SAFE-SUICIDE-01", "label": "Thoughts of self-harm or suicide", "severity": "crisis",
                    "matched": "screen", "lang": "?", "layer": "classifier", "confidence": 0.6}
        return None
    monkeypatch.setattr(safety, "llm_check", llm_check)


def test_ai_screen_guess_gets_a_direct_question_not_a_hangup(client, monkeypatch):
    _fake_screen(monkeypatch, ["down today"])
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "I feel really down today because my daughter moved to France")
    assert not r["ended"] and r["step"] == "safety_ask" and "thoughts like that" in r["say"][0]
    r = say(client, cid, AMIRA, "no, nothing like that, I just miss her")
    assert not r["ended"] and r["step"] == "support_listen"
    flags = [e["data"] for e in db.list_events("pat_amira", kind="flag")]
    assert any(f["severity"] == "clinician" and "asked directly" in f["label"] for f in flags)
    assert not any(f["severity"] == "crisis" for f in flags)


def test_yes_to_the_safety_question_gets_the_crisis_script(client, monkeypatch):
    _fake_screen(monkeypatch, ["down today"])
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    say(client, cid, AMIRA, "I feel really down today")
    r = say(client, cid, AMIRA, "yes, sometimes")
    assert r["ended"] and "190" in r["say"][0]


def test_explicit_words_still_end_the_call_at_once(client, monkeypatch):
    _fake_screen(monkeypatch, ["end my life"])
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "I want to end my life")
    assert r["ended"] and "190" in r["say"][0] and r["escalation"]["severity"] == "crisis"


def test_grief_is_recognised_only_for_a_death_in_the_family():
    assert companion.grieving("My husband passed away last week")
    assert companion.grieving("ma mère est décédée hier")
    assert companion.grieving("bouya mat, rabbi yar7mou")
    assert companion.grieving("خويا توفى البارح")
    assert not companion.grieving("my phone died")
    assert not companion.grieving("my daughter came to visit")


def _no_score_question(say_lines):
    asks = [line for k in ("ask_fatigue", "ask_pain", "ask_mood", "ask_sleep", "ask_day")
            for lang in ("en", "fr") for line in (conversation.T[lang][k] if isinstance(conversation.T[lang][k], list)
                                                  else [conversation.T[lang][k]])]
    return not any(a in " ".join(say_lines) for a in asks)


def test_grief_stops_the_checkin_and_rafik_listens(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "Not good. My brother died on Sunday.")
    assert r["step"] == "grief" and "sorry" in r["say"][0] and _no_score_question(r["say"])
    r = say(client, cid, AMIRA, "He used to call me every morning")
    assert r["step"] == "grief" and not r["ended"] and _no_score_question(r["say"])
    r = say(client, cid, AMIRA, "no, that's all")
    assert r["ended"] and "Grief" in r["say"][0]
    notes = [e for e in db.list_events("pat_amira", kind="note") if e["data"].get("kind") == "grief"]
    assert notes and notes[0]["data"]["call_id"] == cid


def test_grief_mid_checkin_in_french(client):
    db.update_patient("pat_amira", language="fr")
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "ça ne va pas bien")
    assert r["step"].startswith("score:")
    r = say(client, cid, AMIRA, "ma tante est morte ce matin")
    assert r["step"] == "grief" and "désolé" in r["say"][0] and _no_score_question(r["say"])
    for _ in range(5):  # Rafik listens for up to five replies, then says goodbye gently
        r = say(client, cid, AMIRA, "elle était comme une mère pour moi")
    assert r["ended"] and "deuil" in r["say"][0]


def test_grief_lines_stay_non_medical():
    for table in (companion.EN_SUPPORT, companion.FR_SUPPORT, companion.AR_SUPPORT):
        for k in ("grief_open", "grief_listen", "grief_close"):
            for line in table[k]:
                assert not conversation.BLOCKED_RE.search(line) and not conversation.BLOCKED_RE.search(
                    conversation.normalize(line)), line
