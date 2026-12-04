"""Each companion has its own ElevenLabs voice per language: ELEVENLABS_VOICE_RAFIK_DERJA / _FR / _EN and
ELEVENLABS_VOICE_RAFIKA_DERJA / _FR / _EN. A missing voice is never replaced by another language's voice
(wrong accent) or by the other companion's voice (wrong character): the browser's own voice speaks."""
import importlib

import httpx
import pytest

from tests.conftest import AMIRA

SIX = {"male": {"ar": "rafik-ar", "en": "rafik-en", "fr": "rafik-fr"},
       "female": {"ar": "rafika-ar", "en": "rafika-en", "fr": "rafika-fr"}}
TEXT = {"ar": "عسلامة", "en": "Hello", "fr": "Bonjour"}


def _fake(monkeypatch, voices=None):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", voices or {w: dict(v) for w, v in SIX.items()})
    voice.reset()
    calls = []

    def post(url, headers=None, json=None, timeout=None):
        calls.append(url.split("/text-to-speech/")[1].split("?")[0].split("/")[0])
        return httpx.Response(200, content=b"ID3voice", request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    return calls


@pytest.mark.parametrize("companion,name", [("male", "rafik"), ("female", "rafika")])
@pytest.mark.parametrize("lang", ["ar", "fr", "en"])
def test_each_companion_has_its_own_voice_per_language(client, monkeypatch, companion, name, lang):
    calls = _fake(monkeypatch)
    r = client.post("/api/tts", json={"text": TEXT[lang], "lang": lang, "companion": companion}, headers=AMIRA)
    assert r.status_code == 200 and calls == [f"{name}-{lang}"]


def test_no_companion_means_rafik(client, monkeypatch):
    calls = _fake(monkeypatch)
    assert client.post("/api/tts", json={"text": "Hello", "lang": "en"}, headers=AMIRA).status_code == 200
    assert calls == ["rafik-en"]                                 # pages from before this change


@pytest.mark.parametrize("bad", ["Female", "rafika", "", "robot", None, 1])
def test_an_unknown_companion_is_refused(client, monkeypatch, bad):
    calls = _fake(monkeypatch)
    r = client.post("/api/tts", json={"text": "Hello", "lang": "en", "companion": bad}, headers=AMIRA)
    assert r.status_code == 422 and calls == []                  # the browser voice says it, nothing guessed


def test_the_same_words_are_cached_once_per_companion(client, monkeypatch):
    calls = _fake(monkeypatch)
    for companion in ("male", "female", "male", "female"):
        assert client.post("/api/tts", json={"text": "Same words", "companion": companion}, headers=AMIRA).status_code == 200
    assert calls == ["rafik-en", "rafika-en"]                    # Rafik's audio is never replayed for Rafika


def test_a_missing_voice_is_never_borrowed(client, monkeypatch):
    from app import voice
    calls = _fake(monkeypatch, {"male": {"ar": "rafik-ar", "en": "rafik-en", "fr": ""},
                                "female": {"ar": "", "en": "rafika-en", "fr": "rafika-fr"}})
    for companion, lang in (("male", "fr"), ("female", "ar")):
        r = client.post("/api/tts", json={"text": TEXT[lang], "lang": lang, "companion": companion}, headers=AMIRA)
        assert r.status_code == 422                              # the browser's own voice says it
    assert voice.synth("عسلامة", "ar", companion="female") is None and calls == []
    assert voice.enabled()                                       # the other voices still use ElevenLabs
    assert client.post("/api/tts", json={"text": "Bonjour", "lang": "fr", "companion": "female"}, headers=AMIRA).status_code == 200
    assert calls == ["rafika-fr"]


def test_status_reports_all_six_without_the_ids(client, monkeypatch):
    from app import config
    _fake(monkeypatch, {"male": {"ar": "rafik-ar", "en": "rafik-en", "fr": ""},
                        "female": {"ar": "rafika-ar", "en": "", "fr": "rafika-fr"}})
    monkeypatch.setattr(config, "ELEVENLABS_VOICE_FROM", {
        "male": {"ar": "ELEVENLABS_VOICE_RAFIK_DERJA", "en": "default (Brian)", "fr": ""},
        "female": {"ar": "ELEVENLABS_VOICE_DERJA", "en": "", "fr": "ELEVENLABS_VOICE_RAFIKA_FR"}})
    r = client.get("/api/status")
    assert r.json()["voice_languages"] == {
        "rafik": {"ar": "set (ELEVENLABS_VOICE_RAFIK_DERJA)", "fr": "not set: browser voice", "en": "set (default (Brian))"},
        "rafika": {"ar": "set (ELEVENLABS_VOICE_DERJA)", "fr": "set (ELEVENLABS_VOICE_RAFIKA_FR)", "en": "not set: browser voice"}}
    assert not any(v in r.text for v in ("rafik-ar", "rafik-en", "rafika-ar", "rafika-fr"))


ALL = ["ELEVENLABS_VOICE_RAFIK_DERJA", "ELEVENLABS_VOICE_RAFIK_FR", "ELEVENLABS_VOICE_RAFIK_EN",
       "ELEVENLABS_VOICE_RAFIKA_DERJA", "ELEVENLABS_VOICE_RAFIKA_FR", "ELEVENLABS_VOICE_RAFIKA_EN",
       "ELEVENLABS_VOICE_DERJA", "ELEVENLABS_VOICE_FR", "ELEVENLABS_VOICE_EN",
       "ELEVENLABS_VOICE_ID", "ELEVENLABS_VOICE_ID_AR", "ELEVENLABS_VOICE_ID_FR",
       "ELEVENLABS_VOICE_ID_FEMALE", "ELEVENLABS_VOICE_ID_FEMALE_AR", "ELEVENLABS_VOICE_ID_FEMALE_FR"]


@pytest.fixture()
def env(monkeypatch):
    """Reload config with exactly the voice variables a test sets."""
    from app import config
    for n in ALL:
        monkeypatch.setenv(n, "")   # empty, not deleted: a reload would read .env's value again

    def load(**names):
        for n, v in names.items():
            monkeypatch.setenv(n, v)
        importlib.reload(config)
        return config
    yield load
    monkeypatch.undo()
    importlib.reload(config)


def test_the_six_variables(env):
    c = env(ELEVENLABS_VOICE_RAFIK_DERJA="a", ELEVENLABS_VOICE_RAFIK_FR="b", ELEVENLABS_VOICE_RAFIK_EN="c",
            ELEVENLABS_VOICE_RAFIKA_DERJA="d", ELEVENLABS_VOICE_RAFIKA_FR="e", ELEVENLABS_VOICE_RAFIKA_EN="f",
            ELEVENLABS_VOICE_DERJA="shared", ELEVENLABS_VOICE_ID_FEMALE="old-f")   # the new names win
    assert c.ELEVENLABS_VOICES == {"male": {"ar": "a", "fr": "b", "en": "c"}, "female": {"ar": "d", "fr": "e", "en": "f"}}
    assert c.ELEVENLABS_VOICE_FROM["female"]["ar"] == "ELEVENLABS_VOICE_RAFIKA_DERJA"


def test_shared_names_still_serve_both_during_migration(env):
    c = env(ELEVENLABS_VOICE_DERJA="derja", ELEVENLABS_VOICE_FR="french", ELEVENLABS_VOICE_EN="english",
            ELEVENLABS_VOICE_RAFIKA_EN="her-english")
    assert c.ELEVENLABS_VOICES == {"male": {"ar": "derja", "fr": "french", "en": "english"},
                                   "female": {"ar": "derja", "fr": "french", "en": "her-english"}}
    assert c.ELEVENLABS_VOICE_FROM["male"]["fr"] == "ELEVENLABS_VOICE_FR"


def test_an_old_female_variable_never_gives_rafik_her_voice(env):
    c = env(ELEVENLABS_VOICE_ID_FEMALE="old-her-en", ELEVENLABS_VOICE_ID_FEMALE_AR="old-her-ar",
            ELEVENLABS_VOICE_ID_FEMALE_FR="old-her-fr")
    assert c.ELEVENLABS_VOICES["female"] == {"ar": "old-her-ar", "fr": "old-her-fr", "en": "old-her-en"}
    assert c.ELEVENLABS_VOICES["male"] == {"ar": "", "fr": "", "en": "nPczCjzI2devNBz1zQrb"}   # before: hers in ar/fr


def test_an_old_male_variable_never_gives_rafika_his_voice(env):
    c = env(ELEVENLABS_VOICE_ID="old-his-en", ELEVENLABS_VOICE_ID_AR="old-his-ar", ELEVENLABS_VOICE_ID_FR="old-his-fr")
    assert c.ELEVENLABS_VOICES["male"] == {"ar": "old-his-ar", "fr": "old-his-fr", "en": "old-his-en"}
    assert c.ELEVENLABS_VOICES["female"] == {"ar": "", "fr": "", "en": ""}


def test_nothing_set(env):
    c = env()
    assert c.ELEVENLABS_VOICES == {"male": {"ar": "", "fr": "", "en": "nPczCjzI2devNBz1zQrb"},   # Brian: male
                                   "female": {"ar": "", "fr": "", "en": ""}}                    # no male default for her
    assert c.ELEVENLABS_VOICE_FROM["male"]["en"] == "default (Brian)"
