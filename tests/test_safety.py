"""F8 safety escalation: every alarming phrase escalates, and RAFIK never reassures."""
import pytest

from app import safety
from conftest import AMIRA, call, say

# The cases live in app/rules/safety_cases.yaml so the public /safety page runs exactly these.
CASES = safety.cases()
SENSITIVE = [tuple(c) for c in CASES["escalate"]]
SAFE = CASES["no_escalate"]
assert len(SENSITIVE) >= 24  # the plan's acceptance test asks for 24 phrases in English, French and Derja


@pytest.mark.parametrize("text,expected", SENSITIVE)
def test_sensitive_phrases_escalate(text, expected):
    hit = safety.check(text, use_llm=False)
    assert hit is not None, text
    assert expected in [h["id"] for h in hit["all"]]


@pytest.mark.parametrize("text", SAFE)
def test_ordinary_phrases_do_not_escalate(text):
    assert safety.check(text, use_llm=False) is None


@pytest.mark.parametrize("text,rid,script", CASES["most_severe"])
def test_most_severe_category_wins(text, rid, script):
    hit = safety.check(text, use_llm=False)
    assert hit["id"] == rid and hit["script"] == script


@pytest.mark.parametrize("script", ["emergency", "urgent_hypo", "crisis", "clinician", "steroid_stop"])
@pytest.mark.parametrize("lang", ["en", "fr"])
def test_scripts_never_reassure(script, lang):
    from app.seed import amira_plan
    text = safety.script_text(script, lang, amira_plan()).lower()
    for bad in CASES["reassurance"]:
        assert bad not in text
    if script in ("emergency", "urgent_hypo", "crisis"):
        assert "190" in text


def test_hypo_in_call_ends_with_script_and_flag(client):
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "I feel shaky and sweaty and confused")
    assert r["escalation"]["id"] == "SAFE-HYPO-01" and r["ended"]
    assert "190" in r["say"][0] and "15 g of fast sugar" in r["say"][0]   # clinician's own instruction, word for word
    flags = client.get("/api/patients/pat_amira/events?kind=flag&days=1", headers=AMIRA).json()
    assert flags[-1]["data"]["utterance"].startswith("I feel shaky")


def test_crisis_is_checked_before_anything_else(client):
    cid, _ = call(client, "pat_amira", AMIRA, "lunch")
    r = say(client, cid, AMIRA, "I don't want to eat, I want to end my life")
    assert r["escalation"]["severity"] == "crisis" and r["ended"]
    assert "not alone" in r["say"][0]


def test_insulin_skip_continues_call_after_script(client):
    cid, _ = call(client, "pat_amira", AMIRA, "pill", med_ids=["glargine"], slot="21:00")
    r = say(client, cid, AMIRA, "no, I forgot my insulin")
    assert r["escalation"]["id"] == "SAFE-INSULIN-SKIP-01"
    assert "do not inject a double dose" in r["say"][0]
    assert not r["ended"]
    doses = client.get("/api/patients/pat_amira/events?kind=dose&days=1", headers=AMIRA).json()
    assert doses[-1]["data"]["status"] == "not_taken"


def test_output_filter_blocks_medical_or_reassuring_model_text():
    from app.conversation import filtered
    for bad in CASES["blocked_replies"]:
        out, blocked = filtered(bad, "FALLBACK")
        assert blocked and out == "FALLBACK", bad
    for good in CASES["allowed_replies"]:
        assert not filtered(good, "FALLBACK")[1], good


def test_safety_page_runs_every_case_and_all_pass(client):
    r = client.get("/api/safety/report").json()   # public: rules and synthetic test phrases only, no patient data
    c = CASES
    assert r["total"] == (len(c["escalate"]) + len(c["no_escalate"]) + len(c["most_severe"]) + len(c["blocked_replies"])
                          + len(c["allowed_replies"]) + 2 * len(safety.rules()["safety"]["scripts"]))
    assert r["passed"] == r["total"], [x for x in r["results"] if not x["pass"]]
    ids = {cat["id"] for cat in r["categories"]}
    assert ids == {cat["id"] for cat in safety.rules()["safety"]["categories"]}
    for cat in r["categories"]:   # every rule names a real source from rules.yaml, never an invented one
        assert cat["source"] in safety.rules()["sources"] and cat["source_text"] == safety.rules()["sources"][cat["source"]]
        assert cat["script_text"]["en"]
    assert client.get("/safety").status_code == 200
