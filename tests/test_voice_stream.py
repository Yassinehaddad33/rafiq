"""Streaming voice: Eleven v4 Turbo over the Text to Dialogue WebSocket, opened by the browser with a
single-use token from /api/tts/stream. The API key must never leave the server."""
import shutil
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from tests.conftest import AMIRA

KEY = "sk_test_secret_key"


def _fake(monkeypatch, status=200):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", KEY)
    monkeypatch.setattr(config, "ELEVENLABS_STREAMING", True)
    monkeypatch.setattr(config, "ELEVENLABS_MODEL_ID", "eleven_v4_turbo")
    monkeypatch.setattr(config, "ELEVENLABS_VOICES", {"male": {"ar": "rafik-ar", "en": "rafik-en", "fr": "rafik-fr"},
                                                      "female": {"ar": "rafika-ar", "en": "rafika-en", "fr": "rafika-fr"}})
    voice.reset()
    calls = []

    def post(url, headers=None, json=None, timeout=None, **kw):
        calls.append((url, headers))
        body = b'{"token":"sutkn_once"}' if status == 200 else b'{"detail":{"status":"invalid_api_key"}}'
        return httpx.Response(status, content=body, request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    return calls


def _query(r):
    return {k: v[0] for k, v in parse_qs(urlparse(r.json()["url"]).query).items()}


def test_session_carries_a_single_use_token_never_the_key(client, monkeypatch):
    calls = _fake(monkeypatch)
    r = client.post("/api/tts/stream", json={"texts": ["عسلامة، لاباس عليك؟"], "lang": "ar", "voice": "male"}, headers=AMIRA)
    assert r.status_code == 200 and KEY not in r.text
    assert r.headers["cache-control"] == "no-store"
    assert r.json()["url"].startswith("wss://api.elevenlabs.io/v1/text-to-dialogue/stream-input?")
    q = _query(r)
    assert q["single_use_token"] == "sutkn_once" and q["model_id"] == "eleven_v4_turbo"
    assert q["language_code"] == "ar" and q["sync_alignment"] == "true" and q["output_format"].startswith("mp3_")
    assert r.json()["voice_id"] == "rafik-ar"
    url, headers = calls[0]
    assert url.endswith("/v1/single-use-token/ttd_websocket") and headers["xi-api-key"] == KEY


@pytest.mark.parametrize("companion,name", [("male", "rafik"), ("female", "rafika")])
@pytest.mark.parametrize("lang", ["ar", "fr", "en"])
def test_each_companion_has_its_own_voice_per_language(client, monkeypatch, companion, name, lang):
    _fake(monkeypatch)
    r = client.post("/api/tts/stream", json={"texts": ["Bonjour, ça va ?"], "lang": lang, "companion": companion}, headers=AMIRA)
    assert r.status_code == 200 and r.json()["voice_id"] == f"{name}-{lang}"


def test_no_companion_means_rafik_and_an_unknown_one_is_refused(client, monkeypatch):
    calls = _fake(monkeypatch)
    r = client.post("/api/tts/stream", json={"texts": ["Hello"], "lang": "en"}, headers=AMIRA)
    assert r.json()["voice_id"] == "rafik-en"                    # pages from before this change
    n = len(calls)
    for bad in ("Female", "rafika", "", "robot", None, 1):
        assert client.post("/api/tts/stream", json={"texts": ["Hello"], "lang": "en", "companion": bad},
                           headers=AMIRA).status_code == 422
    assert len(calls) == n                                       # no token made for a refused request


def test_one_companion_without_a_voice_does_not_borrow_the_other_ones(client, monkeypatch):
    from app import config
    calls = _fake(monkeypatch)
    monkeypatch.setitem(config.ELEVENLABS_VOICES, "female", {"ar": "", "en": "rafika-en", "fr": "rafika-fr"})
    assert client.post("/api/tts/stream", json={"texts": ["عسلامة"], "lang": "ar", "companion": "female"},
                       headers=AMIRA).status_code == 422
    assert calls == []
    r = client.post("/api/tts/stream", json={"texts": ["عسلامة"], "lang": "ar", "companion": "male"}, headers=AMIRA)
    assert r.json()["voice_id"] == "rafik-ar"


def test_no_voice_for_the_language_means_no_stream_and_no_token(client, monkeypatch):
    from app import config
    calls = _fake(monkeypatch)
    for who in ("male", "female"):
        monkeypatch.setitem(config.ELEVENLABS_VOICES[who], "ar", "")
    assert client.post("/api/tts/stream", json={"texts": ["عسلامة"], "lang": "ar"}, headers=AMIRA).status_code == 422
    assert calls == []


def test_derja_with_french_words_is_not_forced_to_arabic(client, monkeypatch):
    _fake(monkeypatch)
    r = client.post("/api/tts/stream", json={"texts": ["عندك rendez-vous غدوة الصباح."], "lang": "ar"}, headers=AMIRA)
    assert "language_code" not in _query(r)
    r = client.post("/api/tts/stream", json={"texts": ["Bonjour, je suis là."], "lang": "fr"}, headers=AMIRA)
    assert _query(r)["language_code"] == "fr"


def test_texts_come_back_as_they_should_be_spoken(client, monkeypatch):
    _fake(monkeypatch)
    r = client.post("/api/tts/stream", json={"texts": ["Hello, it's Rafik.", "See you soon."], "lang": "en"}, headers=AMIRA)
    texts = r.json()["texts"]
    assert len(texts) == 2 and "Rafeek" in texts[0]


def test_needs_a_signed_in_user(client, monkeypatch):
    _fake(monkeypatch)
    assert client.post("/api/tts/stream", json={"texts": ["Hello"]}).status_code == 401


def test_no_key_means_no_streaming_and_no_call_out(client, monkeypatch):
    from app import config
    calls = _fake(monkeypatch)
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "")
    assert client.post("/api/tts/stream", json={"texts": ["Hello"]}, headers=AMIRA).status_code == 503
    assert calls == []


def test_switched_off_by_config(client, monkeypatch):
    from app import config
    calls = _fake(monkeypatch)
    monkeypatch.setattr(config, "ELEVENLABS_STREAMING", False)
    assert client.post("/api/tts/stream", json={"texts": ["Hello"]}, headers=AMIRA).status_code == 503
    assert calls == []


def test_refused_token_stops_streaming_but_keeps_the_http_voice(client, monkeypatch):
    from app import voice
    calls = _fake(monkeypatch, status=401)
    assert client.post("/api/tts/stream", json={"texts": ["Hello"]}, headers=AMIRA).status_code == 503
    assert client.post("/api/tts/stream", json={"texts": ["Hello"]}, headers=AMIRA).status_code == 503
    assert len(calls) == 1                      # not asked again until restart
    assert voice.enabled() and not voice.stream_enabled()


def test_too_much_text_is_refused(client, monkeypatch):
    _fake(monkeypatch)
    assert client.post("/api/tts/stream", json={"texts": ["a" * 2001]}, headers=AMIRA).status_code == 400
    assert client.post("/api/tts/stream", json={"texts": []}, headers=AMIRA).status_code == 400
    assert client.post("/api/tts/stream", json={"texts": ["a"] * 41}, headers=AMIRA).status_code == 400


def test_daily_cap_applies_to_streaming(client, monkeypatch):
    from app import config
    calls = _fake(monkeypatch)
    monkeypatch.setattr(config, "TTS_DAILY_CHARS", 10)
    assert client.post("/api/tts/stream", json={"texts": ["This is longer than ten characters."]}, headers=AMIRA).status_code == 503
    assert calls == []


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_browser_stream_player_in_node():
    root = Path(__file__).resolve().parents[1]
    r = subprocess.run(["node", str(root / "tests" / "js" / "voice-stream.test.mjs")], cwd=root, capture_output=True,
                       text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
