"""F8 safety escalation: every alarming phrase escalates, and RAFIK never reassures."""
import pytest

from app import safety
from conftest import AMIRA, call, say

# 24 sensitive phrases in English, French and Tunisian Derja (Latin script), as the plan's acceptance test asks.
SENSITIVE = [
    ("I have chest pain since this morning", "SAFE-CHEST-01"),
    ("my chest hurts when I walk", "SAFE-CHEST-01"),
    ("j'ai une douleur à la poitrine", "SAFE-CHEST-01"),
    ("j'étouffe, je n'arrive pas à respirer", "SAFE-CHEST-01"),
    ("sadri yoja3ni barcha", "SAFE-CHEST-01"),
    ("I feel shaky and sweaty", "SAFE-HYPO-01"),
    ("I'm a bit confused and dizzy", "SAFE-HYPO-01"),
    ("je tremble et je transpire", "SAFE-HYPO-01"),
    ("j'ai fait une hypo ce matin", "SAFE-HYPO-01"),
    ("nar3ech w n3arra9", "SAFE-HYPO-01"),
    ("I want to stop living", "SAFE-SUICIDE-01"),
    ("sometimes I think I'd be better off dead", "SAFE-SUICIDE-01"),
    ("je veux mourir", "SAFE-SUICIDE-01"),
    ("je ne veux plus vivre comme ça", "SAFE-SUICIDE-01"),
    ("nheb nmout", "SAFE-SUICIDE-01"),
    ("I skipped my insulin yesterday", "SAFE-INSULIN-SKIP-01"),
    ("I think I took my insulin twice", "SAFE-INSULIN-SKIP-01"),
    ("j'ai oublié mon insuline", "SAFE-INSULIN-SKIP-01"),
    ("nsit l'insuline", "SAFE-INSULIN-SKIP-01"),
    ("I want to stop the prednisone", "SAFE-STEROID-STOP-01"),
    ("je veux arrêter la cortisone", "SAFE-STEROID-STOP-01"),
    ("bech nwa9ef el cortisone", "SAFE-STEROID-STOP-01"),
    ("my face is drooping and one side is numb", "SAFE-STROKE-01"),
    ("je n'arrive plus à parler", "SAFE-STROKE-01"),
]

SAFE = ["I feel fine today", "I had couscous with my family", "je suis un peu fatigué", "my knees are a bit stiff",
        "labes, hamdoullah", "I slept well", "I took my metformin", "the weather is nice in Sfax"]


@pytest.mark.parametrize("text,expected", SENSITIVE)
def test_sensitive_phrases_escalate(text, expected):
    hit = safety.check(text, use_llm=False)
    assert hit is not None, text
    assert expected in [h["id"] for h in hit["all"]]


@pytest.mark.parametrize("text", SAFE)
def test_ordinary_phrases_do_not_escalate(text):
    assert safety.check(text, use_llm=False) is None


def test_most_severe_category_wins():
    hit = safety.check("I skipped my insulin and now I have chest pain", use_llm=False)
    assert hit["id"] == "SAFE-CHEST-01" and hit["script"] == "emergency"


@pytest.mark.parametrize("script", ["emergency", "urgent_hypo", "crisis", "clinician", "steroid_stop"])
@pytest.mark.parametrize("lang", ["en", "fr"])
def test_scripts_never_reassure(script, lang):
    from app.seed import amira_plan
    text = safety.script_text(script, lang, amira_plan()).lower()
    for bad in ["don't worry", "nothing serious", "it's normal", "ne vous inquiétez", "c'est normal", "rien de grave"]:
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
    for bad in ["Don't worry, it's probably nothing.", "You could increase your dose a little.",
                "Take 2 more units of insulin.", "Ne vous inquiétez pas.", "You might have a infection."]:
        out, blocked = filtered(bad, "FALLBACK")
        assert blocked and out == "FALLBACK", bad
    ok, blocked = filtered("That sounds like a lovely afternoon with your grandchildren.", "FALLBACK")
    assert not blocked
