"""ElevenLabs voice: server-side only, with a fallback when it is off or failing."""
import httpx

from tests.conftest import AMIRA, call


def _fake_post(status=200, body=b"ID3fake-mp3"):
    calls = []

    def post(url, headers=None, json=None, timeout=None):
        calls.append({"url": url, "headers": headers, "json": json})
        return httpx.Response(status, content=body if status == 200 else b'{"detail":{"status":"invalid_api_key"}}',
                              request=httpx.Request("POST", url))
    return post, calls


def _with_key(monkeypatch, status=200):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    post, calls = _fake_post(status)
    monkeypatch.setattr(voice.httpx, "post", post)
    return calls


def test_no_key_means_browser_voice(client, monkeypatch):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "")
    voice.reset()
    r = client.post("/api/tts", json={"text": "Hello"}, headers=AMIRA)
    assert r.status_code == 503
    assert "browser voice" in client.get("/api/status").json()["voice"]


def test_tts_needs_login(client):
    assert client.post("/api/tts", json={"text": "Hello"}).status_code in (401, 403)


def test_tts_returns_audio_and_caches(client, monkeypatch):
    calls = _with_key(monkeypatch)
    for _ in range(2):
        r = client.post("/api/tts", json={"text": "Take a slow breath.", "lang": "en"}, headers=AMIRA)
        assert r.status_code == 200 and r.headers["content-type"] == "audio/mpeg"
    assert len(calls) == 1                                    # second time from cache
    assert calls[0]["headers"]["xi-api-key"] == "sk_test"
    assert calls[0]["json"]["voice_settings"]["stability"] >= 0.6   # calm delivery
    assert "working" in client.get("/api/status").json()["voice"]


def test_bad_key_falls_back(client, monkeypatch):
    _with_key(monkeypatch, status=401)
    assert client.post("/api/tts", json={"text": "Hello"}, headers=AMIRA).status_code == 503
    assert "failed" in client.get("/api/status").json()["voice"]


def test_twilio_plays_elevenlabs_audio(client, monkeypatch):
    from app import config, telephony
    _with_key(monkeypatch)
    monkeypatch.setattr(config, "PUBLIC_BASE_URL", "https://rafik.example")
    cid, _ = call(client, "pat_amira", AMIRA, "checkin")
    xml = telephony._twiml({"id": cid, "context": {"lang": "en"}}, ["Hello Amira."], ended=False).body.decode()
    assert "<Play>https://rafik.example/voice/" in xml
    key = xml.split("/voice/")[1].split(".mp3")[0]
    assert client.get(f"/voice/{key}.mp3").content == b"ID3fake-mp3"


def test_twilio_says_when_voice_off(client, monkeypatch):
    from app import config, telephony, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "")
    voice.reset()
    xml = telephony._twiml({"id": "c1", "context": {"lang": "en"}}, ["Hello."], ended=True).body.decode()
    assert "<Say" in xml and "<Play>" not in xml


def test_name_is_respelled_for_speech_only(client, monkeypatch):
    from app import voice
    calls = _with_key(monkeypatch)
    assert voice.spoken("Hello Amira, it's RAFIK.") == "Hello Amira, it's Rafeek."
    assert voice.spoken("Bonjour, c'est RAFIK.", "fr") == "Bonjour, c'est RAFIK."
    client.post("/api/tts", json={"text": "I'm Rafik, your companion."}, headers=AMIRA)
    assert calls[0]["json"]["text"] == "I'm Rafeek, your companion."


def test_busy_elevenlabs_is_retried_not_dropped(client, monkeypatch):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    monkeypatch.setattr(voice.time, "sleep", lambda s: None)
    answers = [429, 429, 200]

    def post(url, headers=None, json=None, timeout=None):
        code = answers.pop(0)
        return httpx.Response(code, content=b"ID3ok" if code == 200 else b'{"detail":{"status":"too_many_concurrent_requests"}}',
                              request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    r = client.post("/api/tts", json={"text": "Hello Amira, it's RAFIK. How are you feeling?"}, headers=AMIRA)
    assert r.status_code == 200 and r.content == b"ID3ok"
    assert "working" in client.get("/api/status").json()["voice"]


def test_best_audio_format_with_fallback(client, monkeypatch):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    urls = []

    def post(url, headers=None, json=None, timeout=None):
        urls.append(url)
        if "192" in url:
            return httpx.Response(403, content=b'{"detail":{"status":"output_format_not_allowed"}}', request=httpx.Request("POST", url))
        return httpx.Response(200, content=b"ID3ok", request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    assert client.post("/api/tts", json={"text": "Hi"}, headers=AMIRA).status_code == 200
    assert "mp3_44100_192" in urls[0] and "mp3_44100_128" in urls[1]
    assert "working" in client.get("/api/status").json()["voice"]


def test_speech_to_text(client, monkeypatch):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    seen = {}

    def post(url, headers=None, data=None, files=None, json=None, timeout=None):
        seen.update(url=url, data=data, name=files["file"][0])
        return httpx.Response(200, json={"text": " I feel a bit tired. "}, request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    r = client.post("/api/stt", files={"audio": ("turn.webm", b"\x1a" * 2000, "audio/webm")}, data={"lang": "fr"}, headers=AMIRA)
    assert r.status_code == 200 and r.json()["text"] == "I feel a bit tired."
    assert seen["url"].endswith("/speech-to-text") and seen["data"]["language_code"] == "fra"


def test_speech_to_text_falls_back(client, monkeypatch):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    monkeypatch.setattr(voice.httpx, "post", lambda url, **k: httpx.Response(401, json={"detail": {"status": "missing_permissions"}}, request=httpx.Request("POST", url)))
    r = client.post("/api/stt", files={"audio": ("turn.webm", b"\x1a" * 2000, "audio/webm")}, headers=AMIRA)
    assert r.status_code == 503
    assert "browser" in client.get("/api/status").json()["listening"]


def test_tiny_recording_is_silence(client):
    r = client.post("/api/stt", files={"audio": ("turn.webm", b"\x1a" * 100, "audio/webm")}, headers=AMIRA)
    assert r.status_code == 200 and r.json()["text"] == ""


def test_speech_to_text_hiccup_is_retryable(client, monkeypatch):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    monkeypatch.setattr(voice.time, "sleep", lambda s: None)
    monkeypatch.setattr(voice.httpx, "post", lambda url, **k: httpx.Response(502, request=httpx.Request("POST", url)))
    r = client.post("/api/stt", files={"audio": ("turn.webm", b"\x1a" * 2000, "audio/webm")}, headers=AMIRA)
    assert r.status_code == 502   # the page tries again instead of giving up on ElevenLabs


def test_tts_with_timing_returns_audio_and_letter_times(client, monkeypatch):
    """The face mouths each sound: ElevenLabs' with-timestamps endpoint gives when each character is spoken."""
    import base64
    import json as _json
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()
    calls = []

    def post(url, headers=None, json=None, timeout=None):
        calls.append(url)
        body = {"audio_base64": base64.b64encode(b"ID3timed").decode(),
                "alignment": {"characters": list("Hi"), "character_start_times_seconds": [0.0, 0.12],
                              "character_end_times_seconds": [0.12, 0.3]}}
        return httpx.Response(200, content=_json.dumps(body).encode(), request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    r = client.post("/api/tts", json={"text": "Hi", "lang": "en", "timing": True}, headers=AMIRA)
    assert r.status_code == 200
    out = r.json()
    assert base64.b64decode(out["audio"]) == b"ID3timed"
    assert out["alignment"] == {"chars": "Hi", "start": [0, 120], "end": [120, 300]}
    assert "/with-timestamps" in calls[0]


def test_tts_timing_unavailable_still_speaks(client, monkeypatch):
    from app import config, voice
    monkeypatch.setattr(config, "ELEVENLABS_API_KEY", "sk_test")
    voice.reset()

    def post(url, headers=None, json=None, timeout=None):
        if "/with-timestamps" in url:
            return httpx.Response(422, content=b'{"detail":"nope"}', request=httpx.Request("POST", url))
        return httpx.Response(200, content=b"ID3plain", request=httpx.Request("POST", url))
    monkeypatch.setattr(voice.httpx, "post", post)
    out = client.post("/api/tts", json={"text": "Hello", "timing": True}, headers=AMIRA).json()
    assert out["alignment"] is None and out["audio"]
