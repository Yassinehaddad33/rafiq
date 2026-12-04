"""Voice-first output: model replies are tidied for speech, and text-to-speech gets times, units and
abbreviations in words, without ever changing a value, a safety script or what is shown on screen."""
import re
from collections import Counter

import httpx
import pytest

from app import config, conversation, rules, speech, voice
from app.rules import normalize
from tests.conftest import AMIRA


# ---------- model replies, tidied for speech ----------
def test_markdown_lists_emojis_and_brackets_become_spoken_sentences():
    out = speech.clean_reply("**Hello** Amira 😊\n- take a short walk\n- call your son (he misses you)")
    assert out == "Hello Amira. take a short walk. call your son, he misses you"
    assert speech.clean_reply('RAFIK: "I am here — always."') == "I am here, always."
    assert speech.clean_reply("## Bonjour !!\n\n1. Respirez lentement") == "Bonjour ! Respirez lentement"
    assert speech.clean_reply("") == "" and speech.clean_reply(None) == ""


def test_tidying_never_drops_a_word():
    raw = "**Oh** Amira (your garden!) — that's *lovely* 🌸\n* tell me more about the roses"
    words = lambda s: Counter(re.findall(r"[\w']+", s.lower()))   # noqa: E731
    assert words(speech.clean_reply(raw)) == words(raw)


def test_a_blocked_word_hidden_in_markup_is_still_blocked():
    for bad in ("**Don't worry**, it's fine 😊", "Sure (just skip it today)", "- increase it a little\n- rest",
                "يمكن حاجة خفيفة 🙂"):
        assert conversation.filtered(bad, "FALLBACK") == ("FALLBACK", True), bad


def test_a_kind_markdown_reply_is_kept_and_cleaned():
    assert conversation.filtered("**What a lovely day** with your grandchildren! 🌞", "FB") == \
        ("What a lovely day with your grandchildren!", False)


def test_markup_only_reply_falls_back():
    assert conversation.filtered("😊🌸", "FB") == ("FB", True)


# ---------- text-to-speech preparation ----------
def test_medication_reminder_is_said_in_words_in_english():
    line = "It's 08:00, time for your Metformin: 1000 mg, as Dr. Karim prescribed."
    assert voice.spoken(line, "en") == "It's 8 AM, time for your Metformin: 1000 milligrams, as Doctor Karim prescribed."


def test_medication_reminder_is_said_in_words_in_french():
    line = "Il est 20:00, c'est l'heure de votre Prednisone : 2.5 mg, comme l'a prescrit Dr Karim."
    assert voice.spoken(line, "fr") == \
        "Il est 20 heures, c'est l'heure de votre Prednisone : 2 virgule 5 milligrammes, comme l'a prescrit docteur Karim."


@pytest.mark.parametrize("lang, text, want", [
    ("en", "126 mg/dL", "126 milligrams per deciliter"),
    ("en", "1 mg", "1 milligram"),
    ("en", "Your range is 80-130 mg/dL", "Your range is 80 to 130 milligrams per deciliter"),
    ("en", "HbA1c 7.2%", "A one C 7.2 percent"),
    ("en", "12:00 or 00:00 or 08:30 or 8:30 AM", "noon or midnight or 8:30 AM or 8:30 AM"),
    ("en", "1/2 tablet 2x/day", "one half tablet 2 times a day"),
    ("en", "below <70", "below less than 70"),
    ("en", "See you on 2026-03-12", "See you on March 12, 2026"),
    ("fr", "1,5 mg", "1 virgule 5 milligramme"),
    ("fr", "7,05", "7 virgule 0 5"),
    ("fr", "10 units, 1 tablet", "10 unités, 1 comprimé"),
    ("fr", "1,26 g/L ou 38,5 °C", "1 virgule 26 gramme par litre ou 38 virgule 5 degrés"),
    ("fr", "RDV le 2026-03-01 à 8h30", "rendez-vous le 1er mars 2026 à 8 heures 30"),
    ("fr", "à 12:00, 12h ou 00:00", "à midi, 12 heures ou minuit"),
    ("fr", "matin/soir, 2x/j, 24h/24", "matin ou soir, 2 fois par jour, 24 heures sur 24"),
    ("fr", "HbA1c et/ou glycémie", "hémoglobine glyquée et ou glycémie"),
])
def test_units_times_and_abbreviations(lang, text, want):
    assert voice.spoken(text, lang) == want


def test_quantities_keep_their_exact_digits():
    for lang, text in (("fr", "Prednisone 2.5 mg puis 0,5 mg; glycémie 1,26 g/L; cible 80-130 mg/dL; 10 units"),
                       ("en", "Prednisone 2.5 mg then 0.5 mg; sugar 126 mg/dL; target 80-130 mg/dL; 10 units")):
        digits = lambda s: Counter(re.findall(r"\d", s))   # noqa: E731
        assert digits(voice.spoken(text, lang)) == digits(text), lang


def test_an_ambiguous_thousand_is_left_as_written():
    # "1.000" may be one thousand or one: never guess a quantity
    assert voice.spoken("1.000 mg", "fr") == "1.000 milligrammes"


def test_name_rules_are_unchanged():
    assert voice.spoken("Hello Amira, it's RAFIK.") == "Hello Amira, it's Rafeek."
    assert voice.spoken("Bonjour, c'est RAFIK.", "fr") == "Bonjour, c'est RAFIK."
    assert voice.spoken("1000 mg، 126 mg/dL", "ar") == "1000 ميليغرام، 126 ميليغرام في الديسيلتر"


def test_safety_scripts_sound_exactly_as_written():
    """Clinically reviewed wording: text-to-speech preparation must not touch it (beyond the name)."""
    for name, by_lang in rules.rules()["safety"]["scripts"].items():
        for lang in ("en", "fr"):
            text = by_lang.get(lang)
            if isinstance(text, str):
                want = text.strip() if lang == "fr" else voice._NAME.sub(config.RAFIK_SPOKEN_NAME, text.strip())
                assert voice.spoken(text, lang) == want, (name, lang)


# ---------- ElevenLabs request ----------
def _key(monkeypatch):
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    calls = []

    def post(url, headers=None, json=None, timeout=None):
        calls.append({"url": url, "json": json})
        return httpx.Response(200, content=b"ID3fake", request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    return calls


def test_elevenlabs_gets_the_spoken_text_and_warm_settings(client, monkeypatch):
    calls = _key(monkeypatch)
    r = client.post("/api/tts", json={"text": "Il est 08:00 : 1000 mg.", "lang": "fr"}, headers=AMIRA)
    assert r.status_code == 200
    body = calls[0]["json"]
    assert body["text"] == "Il est 8 heures : 1000 milligrammes."
    st = body["voice_settings"]
    assert 0.55 <= st["stability"] <= 0.75 and st["similarity_boost"] <= 0.85 and st["style"] <= 0.2
    assert 0.85 <= st["speed"] <= 1.0
    assert voice.SETTINGS_AR["stability"] == 0.5   # Derja settings unchanged: they need a native listener


def test_french_has_its_own_native_voice_never_the_english_one(monkeypatch):
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"male": {"ar": "", "en": "brian", "fr": ""}})
    assert voice.voice_for("fr") == "" and voice.voice_for("ar") == ""   # unset: no English accent in French
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"male": {"ar": "", "en": "brian", "fr": "french"}})
    assert voice.voice_for("fr") == "french" and voice.voice_for("en") == "brian"


# ---------- the companion prompt ----------
def _system(lang):
    call = {"context": {"lang": lang, "date": "2026-03-12"}, "transcript": [], "state": {}}
    return conversation._system(call, {"display_name": "Amira", "age": 68, "city": "Tunis", "plan": {}})


def test_prompt_is_voice_first_and_keeps_the_hard_rules():
    s = _system("fr")
    assert "spoken aloud" in s and "No lists" in s and "At most one question per reply" in s
    for rule in ("Never give medical advice, never mention medicines, doses, diagnoses or treatments",
                 "say it's a good question for their doctor and that you've noted it",
                 "You are not a therapist"):
        assert rule in s
    assert "pas de souci" in s and "يمكن" in _system("ar") and "probably" in _system("en")


def test_every_word_the_model_is_told_to_avoid_is_one_the_filter_blocks():
    for lang, text in conversation.AVOID_WORDS.items():
        for word in re.findall(r'"([^"]+)"', text):
            assert conversation.BLOCKED_RE.search(word) or conversation.BLOCKED_RE.search(normalize(word)), (lang, word)


def test_each_companion_can_have_its_own_voice(monkeypatch):
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"male": {"ar": "rafik-ar", "fr": "", "en": "brian"},
                                                      "female": {"ar": "rafika-ar", "fr": "rafika-fr", "en": ""}})
    assert voice.voice_for("ar") == "rafik-ar" and voice.voice_for("ar", "female") == "rafika-ar"
    assert voice.voice_for("fr", "female") == "rafika-fr" and voice.voice_for("fr", "male") == ""
    assert voice.voice_for("en", "female") == ""          # never Rafik's Brian for Rafika: the browser voice speaks
    assert voice.voice_for("ar", "robot") == ""           # unknown companion: no voice, nothing guessed
