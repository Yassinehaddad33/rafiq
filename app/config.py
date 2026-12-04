"""Settings read from the environment (see .env.example)."""
import os
from pathlib import Path

try:  # optional: load a local .env file
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Values pasted through PowerShell pipes can arrive with a BOM or a trailing newline,
# which crashes HTTP headers ("ascii codec can't encode ﻿"): clean them once here.
for _k, _v in list(os.environ.items()):
    if _v != _v.strip().lstrip("﻿").strip():
        os.environ[_k] = _v.strip().lstrip("﻿").strip()

BASE_DIR = Path(__file__).resolve().parent
RULES_DIR = BASE_DIR / "rules"
STATIC_DIR = BASE_DIR / "static"

# On Vercel the code folder is read-only and every server is short-lived: keep the
# demo database in /tmp (it re-seeds itself when a fresh server starts).
ON_VERCEL = bool(os.environ.get("VERCEL"))
DB_PATH = os.environ.get("RAFIK_DB", "/tmp/rafik.db" if ON_VERCEL else str(BASE_DIR.parent / "data" / "rafik.db"))
# Supabase (or any Postgres): the connection string from Project Settings > Database.
# Empty = the local SQLite file above (tests, offline development).
DATABASE_URL = os.environ.get("DATABASE_URL", "")
TIMEZONE = os.environ.get("RAFIK_TZ", "Africa/Tunis")

# Claude. Leave ANTHROPIC_API_KEY empty to run in offline mode (rule-based replies,
# simulated meal detection). Everything medical works the same in both modes.
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")
RAFIK_MODEL = os.environ.get("RAFIK_MODEL", "claude-opus-5-5")
# Google Gemini works too: used when there is no Claude key (GEMINI_API_KEY or GOOGLE_API_KEY).
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or ""
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-lite-latest")
LLM_PROVIDER = "anthropic" if ANTHROPIC_API_KEY else "gemini" if GEMINI_API_KEY else None
RAFIK_OFFLINE = os.environ.get("RAFIK_OFFLINE", "").lower() in ("1", "true", "yes") or not LLM_PROVIDER

# Twilio. Leave empty to use the in-app (web) call screen only.
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_NUMBER = os.environ.get("TWILIO_FROM_NUMBER", "")
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL", "").rstrip("/")  # e.g. https://xxxx.ngrok.app
TWILIO_ENABLED = bool(TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER and PUBLIC_BASE_URL)

# Serverless hosts can't run the background call scheduler: calls start from the buttons there.
SCHEDULER_ENABLED = os.environ.get("RAFIK_SCHEDULER", "0" if ON_VERCEL else "1") not in ("0", "false", "no")
# Shared secret for /api/cron/tick (Supabase pg_cron sends it in the X-Cron-Secret header).
CRON_SECRET = os.environ.get("RAFIK_CRON_SECRET", "")
SCHEDULER_TICK_SECONDS = int(os.environ.get("RAFIK_TICK", "20"))

# ElevenLabs voices. Empty key = the browser's (or Twilio's) built-in voice.
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()


def _env(*names: str) -> str:
    """The first of these variables that is set (the new name first, then the older one it replaces)."""
    return next((v for v in (os.environ.get(n, "").strip() for n in names) if v), "")


# One voice per companion and language (choose them with scripts/voice_audition_v4.py):
#   ELEVENLABS_VOICE_RAFIK_DERJA / _FR / _EN   and   ELEVENLABS_VOICE_RAFIKA_DERJA / _FR / _EN.
# Migration fallbacks, in order: the shared per-language names (ELEVENLABS_VOICE_DERJA / _FR / _EN, one voice
# for both), then the older per-character names: ELEVENLABS_VOICE_ID(_AR/_FR) was Rafik's,
# ELEVENLABS_VOICE_ID_FEMALE(_AR/_FR) Rafika's. A female variable never reaches Rafik, nor a male one Rafika.
# Nothing set = no ElevenLabs voice there (the browser's or Twilio's own voice speaks), never another
# language's voice with its accent. Only Rafik's English has a default: the premade "Brian".
_VOICE_ENV = {
    "male": {"ar": ("ELEVENLABS_VOICE_RAFIK_DERJA", "ELEVENLABS_VOICE_DERJA", "ELEVENLABS_VOICE_ID_AR"),
             "fr": ("ELEVENLABS_VOICE_RAFIK_FR", "ELEVENLABS_VOICE_FR", "ELEVENLABS_VOICE_ID_FR"),
             "en": ("ELEVENLABS_VOICE_RAFIK_EN", "ELEVENLABS_VOICE_EN", "ELEVENLABS_VOICE_ID")},
    "female": {"ar": ("ELEVENLABS_VOICE_RAFIKA_DERJA", "ELEVENLABS_VOICE_DERJA", "ELEVENLABS_VOICE_ID_FEMALE_AR"),
               "fr": ("ELEVENLABS_VOICE_RAFIKA_FR", "ELEVENLABS_VOICE_FR", "ELEVENLABS_VOICE_ID_FEMALE_FR"),
               "en": ("ELEVENLABS_VOICE_RAFIKA_EN", "ELEVENLABS_VOICE_EN", "ELEVENLABS_VOICE_ID_FEMALE")},
}
# Which variable each voice came from ("" = none set), for /api/status: names only, never the IDs.
ELEVENLABS_VOICE_FROM = {who: {lang: next((n for n in names if os.environ.get(n, "").strip()), "")
                               for lang, names in langs.items()} for who, langs in _VOICE_ENV.items()}
ELEVENLABS_VOICES = {who: {lang: _env(*names) for lang, names in langs.items()} for who, langs in _VOICE_ENV.items()}
if not ELEVENLABS_VOICES["male"]["en"]:
    ELEVENLABS_VOICES["male"]["en"], ELEVENLABS_VOICE_FROM["male"]["en"] = "nPczCjzI2devNBz1zQrb", "default (Brian)"
# The app's voice: Eleven v4 Turbo, streamed through the Text to Dialogue WebSocket (browser only).
ELEVENLABS_MODEL_ID = os.environ.get("ELEVENLABS_MODEL_ID", "").strip() or "eleven_v4_turbo"
# 0 = don't stream; the app then uses the per-sentence HTTP voice below (a quick way back if v4 sounds wrong).
ELEVENLABS_STREAMING = os.environ.get("ELEVENLABS_STREAMING", "1").strip().lower() not in ("0", "false", "no")
# The HTTP text-to-speech model: phone calls (Twilio plays a file) and the fallback when streaming fails.
# v4 is not available on that endpoint.
ELEVENLABS_MODEL = os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
# How text-to-speech should spell Rafik's name so it is said "ra-FEEK" (stress on the
# second syllable) and not "RAA-fik". Only the spoken audio changes, never the text shown.
RAFIK_SPOKEN_NAME = os.environ.get("RAFIK_SPOKEN_NAME", "Rafeek")
RAFIKA_SPOKEN_NAME = os.environ.get("RAFIKA_SPOKEN_NAME", "Rafeeka")   # the female companion, Rafika
# Public deployments: cap how many characters of speech ElevenLabs may generate per
# server per day, so a shared link can't use up the voice credits. 0 = no cap.
TTS_DAILY_CHARS = int(os.environ.get("RAFIK_TTS_DAILY_CHARS", "30000" if ON_VERCEL else "0"))
# Signs the call snapshots the phone app carries between requests, so a call keeps going
# when a serverless host sends the next request to another server.
SECRET = os.environ.get("RAFIK_SECRET") or os.environ.get("VERCEL_URL") or "rafik-local-dev"
# Speech to text for hands-free calls (ElevenLabs Scribe). Capped per server per day on Vercel.
ELEVENLABS_STT_MODEL = os.environ.get("ELEVENLABS_STT_MODEL", "scribe_v1")
STT_DAILY_REQUESTS = int(os.environ.get("RAFIK_STT_DAILY_REQUESTS", "600" if ON_VERCEL else "0"))
