"""The voice follows the language, never the character: Rafik and Rafika share one ElevenLabs voice per
language (ELEVENLABS_VOICE_DERJA / _EN / _FR). A language without a voice is not spoken with another
language's voice: ElevenLabs stays out of it and the browser's own voice speaks."""
import httpx

from tests.conftest import AMIRA


def _fake(monkeypatch, voices=None):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", voices or {"ar": "derja-voice", "en": "english-voice", "fr": "french-voice"})
    voice.reset()
    calls = []

    def post(url, headers=None, json=None, timeout=None):
        calls.append(url)
        return httpx.Response(200, content=b"ID3voice", request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    return calls


def test_both_characters_use_the_same_voice_for_a_language(client, monkeypatch):
    calls = _fake(monkeypatch)
    for companion in ("male", "female"):   # older pages still send the character: it changes nothing
        r = client.post("/api/tts", json={"text": f"Bonjour {companion}", "lang": "fr", "voice": companion}, headers=AMIRA)
        assert r.status_code == 200
    assert len(calls) == 2 and all("/text-to-speech/french-voice" in u for u in calls)


def test_switching_language_switches_the_voice(client, monkeypatch):
    calls = _fake(monkeypatch)
    for text, lang in (("عسلامة", "ar"), ("Hello", "en"), ("Bonjour", "fr")):
        assert client.post("/api/tts", json={"text": text, "lang": lang}, headers=AMIRA).status_code == 200
    assert [u.split("/text-to-speech/")[1].split("?")[0] for u in calls] == ["derja-voice", "english-voice", "french-voice"]


def test_same_words_are_made_once_for_both_characters(client, monkeypatch):
    calls = _fake(monkeypatch)
    for companion in ("male", "female", "male"):
        assert client.post("/api/tts", json={"text": "Same words", "voice": companion}, headers=AMIRA).status_code == 200
    assert len(calls) == 1                                       # one voice, so one cache entry


def test_a_language_without_a_voice_is_not_spoken_with_another_accent(client, monkeypatch):
    from app import voice
    calls = _fake(monkeypatch, {"ar": "", "en": "english-voice", "fr": ""})
    r = client.post("/api/tts", json={"text": "Bonjour", "lang": "fr"}, headers=AMIRA)
    assert r.status_code == 422 and calls == []                  # the browser's French voice says it
    assert voice.synth("عسلامة", "ar") is None and calls == []
    assert voice.enabled()                                       # English still uses ElevenLabs
    assert client.post("/api/tts", json={"text": "Hello", "lang": "en"}, headers=AMIRA).status_code == 200
    assert client.get("/api/status").json()["voice_languages"] == {"ar": "not set: browser voice", "en": "set",
                                                                   "fr": "not set: browser voice"}


def test_language_variables_and_their_older_names(monkeypatch):
    import importlib

    from app import config
    for n in ("ELEVENLABS_VOICE_DERJA", "ELEVENLABS_VOICE_EN", "ELEVENLABS_VOICE_FR", "ELEVENLABS_VOICE_ID",
              "ELEVENLABS_VOICE_ID_AR", "ELEVENLABS_VOICE_ID_FR", "ELEVENLABS_VOICE_ID_FEMALE",
              "ELEVENLABS_VOICE_ID_FEMALE_AR", "ELEVENLABS_VOICE_ID_FEMALE_FR"):
        monkeypatch.delenv(n, raising=False)
    try:
        monkeypatch.setenv("ELEVENLABS_VOICE_ID", "old-default")      # was every language's voice
        monkeypatch.setenv("ELEVENLABS_VOICE_ID_FEMALE_FR", "old-french")
        importlib.reload(config)
        assert config.ELEVENLABS_VOICES == {"ar": "", "en": "old-default", "fr": "old-french"}   # Derja: not English
        monkeypatch.setenv("ELEVENLABS_VOICE_DERJA", "derja")
        monkeypatch.setenv("ELEVENLABS_VOICE_EN", "english")
        monkeypatch.setenv("ELEVENLABS_VOICE_FR", "french")
        importlib.reload(config)
        assert config.ELEVENLABS_VOICES == {"ar": "derja", "en": "english", "fr": "french"}       # new names win
        monkeypatch.delenv("ELEVENLABS_VOICE_EN")
        monkeypatch.delenv("ELEVENLABS_VOICE_ID")
        importlib.reload(config)
        assert config.ELEVENLABS_VOICES["en"] == "nPczCjzI2devNBz1zQrb"                           # English default
    finally:
        monkeypatch.undo()
        importlib.reload(config)
