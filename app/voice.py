"""Rafik's voice through ElevenLabs text-to-speech.

The key stays on the server: the browser asks /api/tts for audio and Twilio
plays /voice/<id>.mp3. If the key is missing or ElevenLabs fails, callers fall
back to the browser's speech synthesis or Twilio <Say>.
"""
import base64
import hashlib
import re
import threading
import time
from collections import OrderedDict

import httpx

from . import config, rules

API = "https://api.elevenlabs.io/v1"
# Calm and slow: high stability, little style exaggeration, slightly slower pace.
# Tuned for a calm, smooth, natural voice: steady but not flat, close to the original
# timbre, no dramatic style, a touch slower than normal speech.
SETTINGS = {"stability": 0.7, "similarity_boost": 0.9, "style": 0.0, "use_speaker_boost": True, "speed": 0.9}
# Derja: a little more expressive and less flat (warmer), still calm and slow enough for older listeners.
SETTINGS_AR = {"stability": 0.5, "similarity_boost": 0.85, "style": 0.25, "use_speaker_boost": True, "speed": 0.93}
# Best audio first; plans that don't allow it fall back automatically.
FORMATS = ["mp3_44100_192", "mp3_44100_128"]
_fmt = {"i": 0}
_budget = {"day": "", "used": 0}
LANG_CODES = {"en": "en", "fr": "fr", "ar": "ar"}

_cache: "OrderedDict[str, bytes]" = OrderedDict()
# When each character is spoken (from ElevenLabs' with-timestamps endpoint), so the face can mouth it.
_align: "OrderedDict[str, dict]" = OrderedDict()
# ElevenLabs refuses too many requests at once (2 on the free plan): queue them here.
_slots = threading.BoundedSemaphore(2)
_lock = threading.Lock()
_state = {"ok": None, "detail": "not checked", "checked_at": 0.0}
MAX_CACHE = 300


def enabled() -> bool:
    return bool(config.ELEVENLABS_API_KEY) and _state["ok"] is not False


def status() -> str:
    if not config.ELEVENLABS_API_KEY:
        return "browser voice (no ElevenLabs key)"
    if _state["ok"] is False:
        return f"browser voice (ElevenLabs failed: {_state['detail']})"
    return "ElevenLabs" + (" (working)" if _state["ok"] else " (not tested yet)")


_NAME = re.compile(r"\bR(?:AFIK|afik|AFIQ|afiq)\b")


def spoken(text: str, lang: str = "en") -> str:
    """Respell the name for the speech engine: ra-FEEK, stress on the second syllable.
    French already stresses the last syllable, so French text is left alone."""
    if lang == "fr":
        return text
    if lang == "ar":
        return pronounce(text)
    return _NAME.sub(config.RAFIK_SPOKEN_NAME, text)


def pronounce(text: str) -> str:
    """Respell words for the Derja voice from app/rules/pronunciation.yaml (what is shown on screen stays as written)."""
    table = rules.pronunciation().get("ar") or {}
    for k in sorted(table, key=len, reverse=True):
        text = re.sub(rf"(?<![\w/]){re.escape(k)}(?![\w/])", table[k], text)
    return text


PERSONAS = ("male", "female")


def voice_for(lang: str, persona: str = "male") -> str:
    """The ElevenLabs voice for a language and the companion the person chose (male by default)."""
    if persona == "female" and config.ELEVENLABS_VOICE_ID_FEMALE:
        return config.ELEVENLABS_VOICE_ID_FEMALE_AR if lang == "ar" else config.ELEVENLABS_VOICE_ID_FEMALE
    return config.ELEVENLABS_VOICE_ID_AR if lang == "ar" else config.ELEVENLABS_VOICE_ID


def key_for(text: str, lang: str, persona: str = "male") -> str:
    raw = f"{voice_for(lang, persona)}|{config.ELEVENLABS_MODEL}|{lang}|{text}"
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def cached(key: str) -> bytes | None:
    with _lock:
        return _cache.get(key)


def alignment(key: str) -> dict | None:
    """{"chars": str, "start": [ms], "end": [ms]} for audio made with timed=True, else None."""
    with _lock:
        return _align.get(key)


def _parse_alignment(a) -> dict | None:
    try:
        chars = a["characters"]
        start = [round(t * 1000) for t in a["character_start_times_seconds"]]
        end = [round(t * 1000) for t in a["character_end_times_seconds"]]
        if len(chars) == len(start) == len(end) and chars:
            return {"chars": "".join(chars), "start": start, "end": end}
    except (KeyError, TypeError, ValueError):
        pass
    return None


def synth(text: str, lang: str = "en", timed: bool = False, persona: str = "male") -> tuple[str, bytes] | None:
    """Return (key, mp3 bytes), or None if ElevenLabs is off or failed.
    timed=True asks for per-character timings too (same voice, same billing); read them with alignment(key)."""
    text = spoken((text or "").strip(), lang)
    if not text or not enabled():
        return None
    persona = persona if persona in PERSONAS else "male"
    k = key_for(text, lang, persona)
    hit = cached(k)
    if hit:
        return k, hit
    if config.TTS_DAILY_CHARS:
        day = time.strftime("%Y-%m-%d")
        if _budget["day"] != day:
            _budget.update(day=day, used=0)
        if _budget["used"] + len(text) > config.TTS_DAILY_CHARS:
            return None  # over today's cap: the browser voice takes over
        _budget["used"] += len(text)
    body = {"text": text, "model_id": config.ELEVENLABS_MODEL, "voice_settings": SETTINGS_AR if lang == "ar" else SETTINGS}
    if lang in LANG_CODES and config.ELEVENLABS_MODEL.startswith(("eleven_turbo_v2_5", "eleven_flash_v2_5")):
        body["language_code"] = LANG_CODES[lang]
    r = None
    for attempt in range(4):
        path = "/with-timestamps" if timed else ""
        try:
            with _slots:
                r = httpx.post(f"{API}/text-to-speech/{voice_for(lang, persona)}{path}?output_format={FORMATS[_fmt['i']]}",
                               headers={"xi-api-key": config.ELEVENLABS_API_KEY, "accept": "application/json" if timed else "audio/mpeg"},
                               json=body, timeout=30)
        except httpx.HTTPError as e:
            _mark(None, f"network: {type(e).__name__}")  # a network blip does not disable the voice
            r = None
        # timings not available here: carry on with plain audio
        if timed and r is not None and r.status_code in (404, 405, 422):
            timed = False
            continue
        # this plan can't have the 192 kbps format: use the next best one
        if r is not None and r.status_code in (400, 401, 403) and "format" in r.text.lower() and _fmt["i"] < len(FORMATS) - 1:
            _fmt["i"] += 1
            continue
        # busy (429) or a server hiccup: wait a moment and try again, same voice
        if r is not None and r.status_code not in (429, 500, 502, 503, 504):
            break
        time.sleep(0.5 * (2 ** attempt))
    if r is None:
        return None
    if r.status_code != 200:
        detail = _detail(r)
        # bad key or no credits: stop trying until restart; other errors are retried next time
        if r.status_code in (401, 402, 403) or "quota" in detail:
            _mark(False, f"HTTP {r.status_code} {detail}")
        return None
    audio, align = r.content, None
    if timed:
        try:
            data = r.json()
            audio = base64.b64decode(data["audio_base64"])
            align = _parse_alignment(data.get("alignment") or data.get("normalized_alignment") or {})
        except (ValueError, KeyError, TypeError):
            return None
    _mark(True, "ok")
    with _lock:
        _cache[k] = audio
        while len(_cache) > MAX_CACHE:
            _cache.popitem(last=False)
        if align:
            _align[k] = align
            while len(_align) > MAX_CACHE:
                _align.popitem(last=False)
    return k, audio


# Derja speakers mix in French (and Latin-letter Derja), so for "ar" Scribe detects the language itself
# instead of being forced to Arabic, which garbled the French words.
STT_LANG = {"en": "eng", "fr": "fra"}
_stt = {"ok": None, "detail": "not used yet", "day": "", "count": 0}


def stt_enabled() -> bool:
    return bool(config.ELEVENLABS_API_KEY) and _stt["ok"] is not False


def transcribe(audio: bytes, filename: str, content_type: str, lang: str = "en") -> str | None:
    """Speech to text with ElevenLabs Scribe. None means: use the browser's recognition."""
    if not audio or not stt_enabled():
        return None
    if config.STT_DAILY_REQUESTS:
        day = time.strftime("%Y-%m-%d")
        if _stt["day"] != day:
            _stt.update(day=day, count=0)
        if _stt["count"] >= config.STT_DAILY_REQUESTS:
            return None
        _stt["count"] += 1
    data = {"model_id": config.ELEVENLABS_STT_MODEL, "tag_audio_events": "false"}
    if lang in STT_LANG:
        data["language_code"] = STT_LANG[lang]
    r = None
    for attempt in range(3):
        try:
            with _slots:
                r = httpx.post(f"{API}/speech-to-text", headers={"xi-api-key": config.ELEVENLABS_API_KEY},
                               data=data, files={"file": (filename, audio, content_type)}, timeout=40)
        except httpx.HTTPError:
            r = None
        if r is not None and r.status_code not in (429, 500, 502, 503, 504):
            break
        time.sleep(0.4 * (2 ** attempt))
    if r is None:
        return None
    if r.status_code != 200:
        if r.status_code in (401, 402, 403):   # key without speech-to-text rights, or no credits
            _stt.update(ok=False, detail=f"HTTP {r.status_code} {_detail(r)}")
        return None
    _stt.update(ok=True, detail="ok")
    return (r.json().get("text") or "").strip()


def _detail(r: httpx.Response) -> str:
    try:
        d = r.json().get("detail")
        if isinstance(d, dict):
            return str(d.get("status") or d.get("message") or "")[:120]
        return str(d)[:120]
    except Exception:
        return r.text[:120]


def _mark(ok, detail):
    if ok is not None:
        _state["ok"] = ok
    _state["detail"] = detail
    _state["checked_at"] = time.time()


def reset():
    _state.update(ok=None, detail="not checked", checked_at=0.0)
    _fmt["i"] = 0
    _stt.update(ok=None, detail="not used yet", day="", count=0)
    with _lock:
        _cache.clear()
        _align.clear()


if __name__ == "__main__":
    # `python -m app.voice` : checks the key with one short sentence and saves a sample.
    import sys
    from pathlib import Path
    if not config.ELEVENLABS_API_KEY:
        print("No ELEVENLABS_API_KEY in .env: Rafik uses the browser voice.")
        sys.exit(1)
    out = synth("Hello, I'm Rafik. Take a slow breath. I'm here with you whenever you need me.", "en")
    if not out:
        print("ElevenLabs did NOT work:", _state["detail"])
        sys.exit(2)
    path = Path(config.DB_PATH).parent / "rafik-voice-sample.mp3"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out[1])
    print(f"ElevenLabs works ({config.ELEVENLABS_MODEL}, {FORMATS[_fmt['i']]}). Voice sample saved to {path} ({len(out[1])} bytes).")
