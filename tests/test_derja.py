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


# ---- mixed Tunisian speech, the patient's own words, pronunciation ----
def test_code_switched_tunisian_is_understood():
    assert companion.read("Ahla ça va labes aalik")[:2] == ["good", "okay"]
    assert companion.read("ana ta3bana barcha lyoum") == ["tired"]
    assert companion.read("mouch behi lyoum") == ["mild_low"]
    assert conversation.classify_taken("eyh khdhitou") == "taken"
    assert conversation.classify_taken("mazelt ma khdhitouch") == "not_taken"
    assert conversation.classify_taken("ba3d chwaya") == "later"
    assert conversation.parse_score("seb3a") == 7


def test_rafik_learns_their_words_and_says_them_their_way(client):
    from app import memory
    _derja(client)
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    say(client, cid, AMIRA, "Ahla, labes, 3aychek. ana ta3bana yesser")
    words = {w["id"] for w in memory.their_words("pat_amira")}
    assert {"labes", "aychek", "yesser"} <= words
    mems = client.get("/api/patients/pat_amira/memories", headers=AMIRA).json()["memories"]
    saved = [m for m in mems if m.get("word_id")]
    assert saved and all("ta3bana" not in m["quote"] for m in saved)   # the word only, never their sentence
    assert memory.in_their_words("pat_amira", ["تعبت برشا اليوم"]) == ["تعبت ياسر اليوم"]
    assert any("ياسر" in line for line in memory.for_prompt({"id": "pat_amira"}))


def test_safety_scripts_are_never_reworded(client):
    from app import memory
    _derja(client)
    memory.learn_words({"id": "pat_amira"}, "yesser")
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "ما عادش نحب نعيش")
    assert " ".join(r["say"]) == safety.script_text("crisis", "ar", {})


def test_pronunciation_respells_units_for_the_voice_only():
    from app import voice
    assert voice.spoken("1000 mg، 126 mg/dL", "ar") == "1000 ميليغرام، 126 ميليغرام في الديسيلتر"
    # the Derja table never leaks into English (English says its units in English words, see test_speech.py)
    assert voice.spoken("1000 mg", "en") == "1000 milligrams"


def test_speech_to_text_is_told_derja_is_arabic():
    from app import voice
    assert voice.STT_LANG["ar"] == "ara"   # auto-detect misheard short Derja answers


def test_everyday_derja_passes_the_safety_filter_but_advice_does_not():
    ok = ["يمكن تخرج شوية تتمشى؟", "وقفت عند الجيران اليوم؟", "نقصت من الخدمة؟", "الطقس حبسني في الدار",
          "على الدوام نحب نسمعك", "الدوار في راسك من الصباح؟"]
    for s in ok:
        assert conversation.filtered(s, "x") == (s, False), s
    for s in ["وقّف الدوا", "نقّص الدوزة متاعك", "ما تخافش، هذا عادي", "خوذ دواك"]:
        assert conversation.filtered(s, "x")[1] is True, s


def test_wrong_reply_language_is_caught():
    w = conversation.wrong_language
    assert w("I'm fine, thanks!", "ar") and w("كيف حالك؟ أنا بخير", "ar") and w("ماذا فعلت اليوم؟", "ar")
    assert not w("لاباس الحمد لله، وإنتي كيفاش حالك؟", "ar") and not w("باهي برشا، الماتش كان mezyen؟", "ar")
    assert w("لاباس", "fr") and not w("Très bien, merci !", "fr")


def test_derja_mistakes_found_in_simulation():
    from app import rules, safety
    assert conversation.classify_taken("mazelt, taw nechrbou") == "later"
    assert rules.parse_glucose("ma3malt chay lyoum")["found"] is False
    assert rules.parse_glucose("126mg")["value"] == 126
    assert conversation.parse_score("3la kol 7al 6") == 6
    assert [f["food_id"] for f in rules.match_foods_in_text("باش ناكل كسكسي بالحوت")] == ["couscous_dish", "fish"]
    assert rules.match_site("ضربتها في الكرش على اليسار", ["abdomen left", "abdomen right"]) == "abdomen left"
    assert conversation.site_name("thigh right", "ar") == "الفخذ على اليمين"
    med = {"instructions": "Take it with your meal.", "missed_dose_instruction": "unknown text"}
    assert rules.loc(med, "instructions", "ar") == "خوذو مع الماكلة."
    assert rules.loc(med, "missed_dose_instruction", "ar") == "unknown text"
    assert rules.loc(med, "instructions", "en") == "Take it with your meal."


def test_grief_in_derja_stops_the_checkin(client):
    _derja(client)
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    r = say(client, cid, AMIRA, "امي توفات الله يرحمها")
    assert r["step"] == "grief" and "البقاء لله" in r["say"][0]
    r = say(client, cid, AMIRA, "كانت تطيبلنا الكسكسي كل جمعة")
    assert r["step"] == "grief" and ARABIC.search(r["say"][-1])
    r = say(client, cid, AMIRA, "لا، يعطيك الصحة")
    assert r["ended"] and "الفراق" in r["say"][0]
