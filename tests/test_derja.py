"""Rafik in Tunisian Derja (Arabic script), the default language."""
import re
import string

from conftest import AMIRA, call, say

from app import companion, conversation, db, rules, safety

ARABIC = re.compile(r"[؀-ۿ]")


def _fields(tpl):
    return {f for _, f, _, _ in string.Formatter().parse(tpl) if f}


def _derja(client, pid="pat_amira"):
    db.update_patient(pid, language="ar")


def test_every_spoken_line_has_derja_with_the_same_placeholders():
    en, ar = conversation.T["en"], conversation.T["ar"]
    assert set(ar) == set(en)
    for k in en:
        e = en[k] if isinstance(en[k], list) else [en[k]]
        a = ar[k] if isinstance(ar[k], list) else [ar[k]]
        allowed = set().union(*map(_fields, e))
        for line in a:
            assert _fields(line) <= allowed, k
            assert not line or ARABIC.search(line), k


def test_companion_tables_cover_english_keys():
    assert set(companion.AR_SUPPORT) == set(companion.EN_SUPPORT)
    assert set(companion.EN_FOLLOW) <= set(companion.AR_FOLLOW)
    assert set(companion.EN) <= set(companion.AR)
    assert set(conversation.SCORE_REACT["en"]) == set(conversation.SCORE_REACT["ar"])
    assert set(conversation.MEMORY["en"]) == set(conversation.MEMORY["ar"])


def test_safety_scripts_exist_in_derja_and_keep_190():
    for name, s in rules.rules()["safety"]["scripts"].items():
        assert ARABIC.search(s["ar"]), name
        assert ("190" in s["ar"]) == ("190" in s["en"]), name
    assert "190" in safety.script_text("crisis", "ar", {})


def test_pill_call_in_derja(client):
    _derja(client)
    cid, first = call(client, "pat_amira", AMIRA, "pill", slot="08:00")
    assert ARABIC.search(" ".join(first["say"]))
    r = say(client, cid, AMIRA, "إيه خذيتو")
    assert r["step"] in ("anything", "chat", "ask_site") and ARABIC.search(" ".join(r["say"]))


def test_derja_no_and_later(client):
    assert conversation.classify_taken("لا") == "not_taken"
    assert conversation.classify_taken("لا، مازلت") == "not_taken"
    assert conversation.classify_taken("من بعد") == "later"
    assert conversation.classify_taken("لاباس") != "not_taken"   # "labes" is not "la"


def test_arabic_crisis_words_get_the_fixed_script(client):
    _derja(client)
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "ما عادش نحب نعيش")
    assert r["escalation"]["id"] == "SAFE-SUICIDE-01"
    assert "190" in " ".join(r["say"]) and ARABIC.search(" ".join(r["say"]))


def test_derja_feelings_and_numbers():
    assert companion.read("حاسس روحي وحدي برشا")[0] == "lonely"
    assert companion.read("موش لاباس اليوم") == ["mild_low"]
    assert conversation.parse_score("سبعة") == 7
    assert conversation.parse_score("٧") == 7


def test_output_filter_blocks_arabic_medicine_talk():
    assert conversation.filtered("خوذ الدّوا متاعك", "FB")[1]
    assert conversation.filtered("ما تقلقش، هذا عادي", "FB")[1]
    assert not conversation.filtered("نهارك زين؟", "FB")[1]


def test_glucose_units_in_derja():
    assert rules.parse_glucose("126 ميليغرام")["unit"] == "mg/dL"
    assert rules.parse_glucose("1.2 غرام في اللتر")["unit"] == "g/L"
    assert rules.parse_glucose("7 ميليمول")["unit"] == "mmol/L"
    assert rules.parse_glucose("السكر 130")["needs_unit"]


def test_meal_findings_in_derja():
    plan = {"diet": {"carbs_g_per_meal": 45, "sodium_mg_per_day": 1500, "protein_g_per_day": 60}}
    ev = rules.evaluate_meal([{"food_id": "couscous_dish", "grams": 300, "confidence": 0.9}], plan, "ar")
    assert ev["findings"] and all(ARABIC.search(f["message"]) for f in ev["findings"])
