"""The companion's voice matches the character chosen in "My Rafik" (same provider: ElevenLabs)."""
import httpx

from tests.conftest import AMIRA


def _fake(monkeypatch, fail_voice=None):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    monkeypatch.setattr(config, "ELEVENLABS_VOICE_ID", "male-voice")
    monkeypatch.setattr(config, "ELEVENLABS_VOICE_ID_AR", "male-voice-ar")
    monkeypatch.setattr(config, "ELEVENLABS_VOICE_ID_FEMALE", "female-voice")
    monkeypatch.setattr(config, "ELEVENLABS_VOICE_ID_FEMALE_AR", "female-voice")
    voice.reset()
    calls = []

    def post(url, headers=None, json=None, timeout=None):
        calls.append(url)
        if fail_voice and f"/text-to-speech/{fail_voice}" in url:
            return httpx.Response(404, content=b'{"detail":{"status":"voice_not_found"}}', request=httpx.Request("POST", url))
        return httpx.Response(200, content=b"ID3voice", request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    return calls


def test_default_and_male_use_the_usual_voice(client, monkeypatch):
    calls = _fake(monkeypatch)
    assert client.post("/api/tts", json={"text": "Hello", "lang": "en"}, headers=AMIRA).status_code == 200
    assert client.post("/api/tts", json={"text": "Hello again", "lang": "en", "voice": "male"}, headers=AMIRA).status_code == 200
    assert all("/text-to-speech/male-voice" in u for u in calls)


def test_female_companion_speaks_with_the_female_voice(client, monkeypatch):
    calls = _fake(monkeypatch)
    r = client.post("/api/tts", json={"text": "Hello", "lang": "en", "voice": "female"}, headers=AMIRA)
    assert r.status_code == 200 and r.content == b"ID3voice"
    assert "/text-to-speech/female-voice" in calls[0]


def test_unknown_persona_is_treated_as_the_default(client, monkeypatch):
    calls = _fake(monkeypatch)
    assert client.post("/api/tts", json={"text": "Hello", "voice": "robot"}, headers=AMIRA).status_code == 200
    assert "/text-to-speech/male-voice" in calls[0]


def test_female_voice_failure_falls_back_to_the_default_voice(client, monkeypatch):
    calls = _fake(monkeypatch, fail_voice="female-voice")
    r = client.post("/api/tts", json={"text": "Hello", "lang": "en", "voice": "female"}, headers=AMIRA)
    assert r.status_code == 200 and r.content == b"ID3voice"
    assert any("female-voice" in u for u in calls) and "/text-to-speech/male-voice" in calls[-1]


def test_each_voice_is_cached_separately(client, monkeypatch):
    from app import voice
    calls = _fake(monkeypatch)
    for persona in ("male", "female", "male", "female"):
        assert client.post("/api/tts", json={"text": "Same words", "voice": persona}, headers=AMIRA).status_code == 200
    assert len(calls) == 2                                      # one per voice, then from the cache
    assert voice.key_for("Same words", "en", "male") != voice.key_for("Same words", "en", "female")


def test_derja_keeps_its_own_voice_for_the_male_companion(client, monkeypatch):
    calls = _fake(monkeypatch)
    assert client.post("/api/tts", json={"text": "عسلامة", "lang": "ar"}, headers=AMIRA).status_code == 200
    assert "/text-to-speech/male-voice-ar" in calls[0]
