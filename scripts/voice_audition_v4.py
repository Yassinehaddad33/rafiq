"""Audition ElevenLabs voices for Derja, French and English on Eleven v4 Turbo, to choose
the six ELEVENLABS_VOICE_RAFIK_* / ELEVENLABS_VOICE_RAFIKA_* voices (one per companion and language).

Run from the rafik folder:  .venv/bin/python scripts/voice_audition_v4.py            (all three languages)
                            .venv/bin/python scripts/voice_audition_v4.py ar fr      (some of them)
                            .venv/bin/python scripts/voice_audition_v4.py fr <voice_id> ...   (add your own candidates)
Then open data/voices/audition/index.html in a browser: every candidate of a language says the same
lines, so you only compare the voices.

The candidates were picked from metadata only (Tunisian accent for Derja, native French accent, a
conversational style; checked Dec 2026). Metadata can't say how natural a voice sounds, so the choice is
yours, by ear. The Derja lines need a native Tunisian listener: listen for MSA, Gulf or Moroccan
pronunciation, and for how the French words inside the sentences sound.
Each sample goes through the app's own path: voice.spoken (pronunciation), language_code, a single-use
token, the Text to Dialogue WebSocket. Never prints the API key or the token.
"First audio" on a Voice Library voice's first use includes a one-off warm-up (7-10 s seen in Dec 2026;
under 1 s on the next run). Run it twice before judging speed.
"""
import asyncio
import base64
import html
import json
import re
import sys
import time
from pathlib import Path

import websockets

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import config, voice  # noqa: E402

OUT = ROOT / "data" / "voices" / "audition"
NAMES = {"ar": "Tunisian Derja", "fr": "French", "en": "English"}
ENV = {"ar": "ELEVENLABS_VOICE_RAFIK(A)_DERJA", "fr": "ELEVENLABS_VOICE_RAFIK(A)_FR", "en": "ELEVENLABS_VOICE_RAFIK(A)_EN"}
# The same everyday lines for every candidate of a language: a greeting, an appointment reminder, small talk.
# Neutral about who speaks, so male and female voices say exactly the same words.
LINES = {
    "ar": ["عسلامة! شنوة أحوالك اليوم؟ ça va، رقدت مليح البارح؟",
           "ما تنساش، عندك rendez-vous مع الطبيب نهار الخميس، على العشرة متاع الصباح.",
           "باهي برشا. إيجا نحكيو شوية: شنوة عملت في الويكاند؟ جاوك الصغار؟",
           "خوذ وقتك، أنا هوني معاك، ما فماش مشكل."],
    "fr": ["Bonjour ! Comment ça va aujourd'hui ? Vous avez bien dormi ?",
           "Je vous rappelle votre rendez-vous chez le médecin jeudi, à dix heures du matin.",
           "Ah, c'est bien. Et ce week-end, les petits-enfants sont venus vous voir ?",
           "Prenez votre temps, je suis là, il n'y a pas d'urgence."],
    "en": ["Good morning! How are you feeling today? Did you sleep all right?",
           "Just a reminder: you have your doctor's appointment on Thursday, at ten in the morning.",
           "Oh, that's nice. And did the grandchildren come to see you this weekend?",
           "Take your time. I'm right here, there's no rush."],
}
# (voice_id, label from ElevenLabs' metadata). "account": already in your voices; the rest are Voice
# Library voices, usable by ID (add the one you choose to "My Voices" so it can't disappear from under you).
CANDIDATES = {
    "ar": [("GLRyn2pNxpZ4FAjmlY3z", "Rima M · female, young, Tunisian, conversational (customer care)"),
           ("nH7M8bGCLQbKoS0wBZj7", "Salim · male, middle-aged, Tunisian, narrative"),
           ("gKeccbJ6jkUi4aYA91nS", "Yasmin · female, middle-aged, Tunisian, narrative"),
           ("Ba3JsQQHj7eeXb9do3WO", "Wajdi Klai · male, middle-aged, Tunisian, social media (account)"),
           ("f58Cn2CxBAuINBenjpN4", "Ahmed · male, middle-aged, Tunisian, storytelling"),
           ("NlDOkbt1QjImRh4zGstz", "Adel · male, young, Tunisian, expressive"),
           ("DWzI1mgotR4xUap1D5w3", "Yos · male, middle-aged, Tunisian, social media"),
           ("Dv6WSkDK3iiT0FB9mO6T", "binetna 1 · generated, labelled ar-tunisian (account)"),
           ("EICuujKzIZ47x3KLUiQF", "binetna 2 · generated, described as Tunisian (account)")],
    "fr": [("GPAQQPp9dazaB2bl4zg9", "Victor · male, young, standard French, casual and conversational"),
           ("hqfrgApggtO1785R4Fsn", "Theodore · male, middle-aged, standard French, serene"),
           ("kENkNtk0xyzG09WW40xE", "Marcel · male, middle-aged, standard French, warm and conversational"),
           ("IbbR6Av0dWuQJS0b8JVT", "Hugo · male, young, standard French, warm and grounded"),
           ("YxrwjAKoUKULGd0g8K9Y", "Lucie · female, middle-aged, standard French, support agent"),
           ("d3AXX0BlgJHYFCuH9X88", "Emilie · female, middle-aged, standard French, podcast host"),
           ("HuLbOdhRlvQQN8oPP0AJ", "Claire · female, young, standard French, customer service"),
           ("CjIhvq3lIJsoH2c65cKR", "Jules · male, young, standard French, storyteller (account)")],
    "en": [("UgBBYS2sOqTuMpoF3BR0", "Mark · male, young, American, natural conversations"),
           ("DODLEQrClDo8wCz460ld", "Lauren · female, middle-aged, American, friendly and soft"),
           ("aMSt68OGf4xUZAnLpTU8", "Juniper · female, middle-aged, American, grounded"),
           ("cjVigY5qzO86Huf0OWal", "Eric · male, middle-aged, American, smooth (premade)"),
           ("iP95p4xoKVk53GoZ742B", "Chris · male, middle-aged, American, down-to-earth (premade)"),
           ("cgSgspJ2msm6clMCkdW9", "Jessica · female, young, American, warm (premade)"),
           ("Xb7hH8MSUJpSbSDYk0k2", "Alice · female, middle-aged, British, clear (premade)"),
           ("nPczCjzI2devNBz1zQrb", "Brian · male, middle-aged, American, deep (premade, the current default)")],
}


async def sample(lang: str, vid: str) -> tuple[bytes, float | None, str]:
    config.ELEVENLABS_VOICES["male"][lang] = vid  # this process only: the app's own path, with this voice
    s = voice.stream_session(LINES[lang], lang, "male")
    if not s:
        return b"", None, f"no session: {voice.stream_status()}"
    assert s["voice_id"] == vid, "the session would speak with another voice"   # never substitute silently
    t0, first, audio = time.monotonic(), None, bytearray()
    async with websockets.connect(s["url"], open_timeout=10) as ws:
        await ws.send(json.dumps({"voices": [vid], "voice_settings": s["voice_settings"]}))
        for t in s["texts"]:
            await ws.send(json.dumps({"inputs": [{"text": t + " ", "voice_id": vid}]}))
        await ws.send(json.dumps({"flush": True}))
        await ws.send(json.dumps({"close_socket": True}))
        async for raw in ws:
            m = json.loads(raw)
            if m.get("error"):
                return bytes(audio), first, f"{m.get('error')}: {m.get('message')}"
            if m.get("audio"):
                first = first or time.monotonic() - t0
                audio += base64.b64decode(m["audio"])
            if m.get("is_final"):
                break
    return bytes(audio), first, ""


def page(results: dict) -> str:
    rows = []
    for lang, items in results.items():
        rows.append(f"<h2>{NAMES[lang]} → <code>{ENV[lang]}</code></h2><ol class=lines>"
                    + "".join(f"<li>{html.escape(t)}</li>" for t in LINES[lang]) + "</ol>")
        for vid, label, fname, first, err in items:
            player = f'<audio controls preload=none src="{fname}"></audio>' if fname else f"<b>failed</b> {html.escape(err)}"
            rows.append(f"<div class=c><div><b>{html.escape(label)}</b><br><code>{vid}</code>"
                        f"{f' · first audio {first:.2f} s' if first else ''}</div>{player}</div>")
    return ("<!doctype html><meta charset=utf-8><title>Rafiq voice audition</title><style>"
            "body{font:16px/1.5 system-ui;max-width:60rem;margin:2rem auto;padding:0 1rem}"
            ".c{display:flex;gap:1rem;align-items:center;justify-content:space-between;padding:.6rem 0;"
            "border-bottom:1px solid #ccc}.lines{color:#555}code{font-size:.85em}</style>"
            "<h1>Rafiq voice audition (Eleven v4 Turbo)</h1><p>Same lines for every voice of a language. "
            "Put the ID you prefer in <code>.env</code> (and in Vercel) under the variable shown. "
            "A Voice Library voice's first use includes a warm-up of several seconds: judge speed on a second run.</p>"
            + "".join(rows))


async def main():
    if not config.ELEVENLABS_API_KEY:
        sys.exit("No ELEVENLABS_API_KEY in .env")
    langs = [a for a in sys.argv[1:] if a in LINES] or list(LINES)
    extra = [a for a in sys.argv[1:] if a not in LINES]
    results = {}
    for lang in langs:
        (OUT / lang).mkdir(parents=True, exist_ok=True)
        cands = CANDIDATES[lang] + [(v, "your candidate") for v in extra]
        for who in ("female", "male"):   # the voices set now for Rafik and Rafika
            current = config.ELEVENLABS_VOICES[who].get(lang)
            if current and current not in {v for v, _ in cands}:
                cands.insert(0, (current, f"set now for {'Rafika' if who == 'female' else 'Rafik'}"))
        print(f"\n{NAMES[lang]}")
        results[lang] = []
        for n, (vid, label) in enumerate(cands, 1):
            try:
                audio, first, err = await sample(lang, vid)
            except (OSError, websockets.WebSocketException) as e:
                audio, first, err = b"", None, f"connection failed: {type(e).__name__}"
            fname = ""
            if audio and not err:
                fname = f"{lang}/{n:02d}-{re.sub(r'[^a-z0-9]+', '-', label.split(' ·')[0].lower()).strip('-')}.mp3"
                (OUT / fname).write_bytes(audio)
            results[lang].append((vid, label, fname, first, err))
            print(f"  {n:2d}. {label[:60]:60} {vid}  " + (f"first audio {first:.2f}s" if fname else f"FAILED {err}"))
    (OUT / "index.html").write_text(page(results), encoding="utf-8")
    print(f"\nOpen {OUT / 'index.html'} to compare.")


if __name__ == "__main__":
    asyncio.run(main())
