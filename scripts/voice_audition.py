"""Make labelled voice samples so the team can pick Rafik's voice and how he says his name.

Run from the rafik folder:  .venv\\Scripts\\python scripts\\voice_audition.py
Derja samples (same voices, a Tunisian line in Arabic script):  ... voice_audition.py --derja
For Eleven v4 Turbo (the app's voice) use scripts/voice_audition_v4.py instead; this script uses the HTTP model.
Put the ID of the voice you like best in .env as ELEVENLABS_VOICE_DERJA.
French samples (current voices plus any voice ids you add, e.g. native French voices from your
ElevenLabs Voice Library):  ... voice_audition.py --french <voice_id> <voice_id> ...
Put the best one in .env as ELEVENLABS_VOICE_FR.
Old vs new voice settings on the same lines (English and French):  ... voice_audition.py --settings
Writes data/voices/*.mp3 and data/voices/playlist.m3u (plays them all in order).
Never prints the API key.
"""
import sys
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app import config, voice  # noqa: E402

OUT = ROOT / "data" / "voices"
API = "https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_192"
LINE = "Hello Amira, it's {name}. Take a slow breath. I'm here with you, every day."
# calm, clean, deep: steady delivery, close to the voice's own timbre, no theatrics, a bit slow
CALM = {"stability": 0.7, "similarity_boost": 0.9, "style": 0.0, "use_speaker_boost": True, "speed": 0.9}

VOICES = {  # premade ElevenLabs male voices known for a deep, calm sound
    "1-Brian": "nPczCjzI2devNBz1zQrb",   # deep, resonant, comforting (current)
    "2-Adam": "pNInz6obpgDQGcFmaJgB",    # deep, warm
    "3-Eric": "cjVigY5qzO86Huf0OWal",    # smooth, trustworthy
    "4-George": "JBFqnCBsd6RMkjVDRZzb",  # warm, low, storyteller (British)
    "5-Bill": "pqHfZKP75CvOlQylNhV4",    # mature, calm
}
NAMES = {  # spellings that push the stress onto the second syllable: ra-FEEK
    "A-Rafeek": "Rafeek",
    "B-ruh-FEEK": "ruh-FEEK",
    "C-Rah-feeek": "Rah-feeek",
    "D-R'feek": "R'feek",
}


def say(vid, text, model="eleven_multilingual_v2", settings=None):
    r = httpx.post(API.format(vid=vid), headers={"xi-api-key": config.ELEVENLABS_API_KEY},
                   json={"text": text, "model_id": model, "voice_settings": settings or CALM}, timeout=60)
    if r.status_code != 200:
        try:
            d = r.json().get("detail")
            msg = d.get("status") if isinstance(d, dict) else d
        except Exception:
            msg = r.text[:120]
        return None, f"HTTP {r.status_code} {msg}"
    return r.content, None


DERJA = "عسلامة أميرة، أنا رفيق. شنيّة أحوالك اليوم؟ خذيت الدوا متاع الصباح؟ ردّ بالك على روحك، نعيّطلك من بعد."
# Real lines Rafik says, run through the same text-to-speech preparation as the app (voice.spoken)
SAMPLES = {
    "en": ["It's 08:00, time for your Metformin: 1000 mg, as Dr. Karim prescribed.",
           "Oh, that sounds like a lovely afternoon with your grandchildren. You must be proud of them, Amira."],
    "fr": ["Il est 08:00, c'est l'heure de votre Metformine : 2.5 mg, comme l'a prescrit Dr Karim.",
           "Ah, ça a l'air d'être un bel après-midi avec vos petits-enfants. Vous devez être fière d'eux, Amira."],
}


def main():
    if not config.ELEVENLABS_API_KEY:
        sys.exit("No ELEVENLABS_API_KEY in .env")
    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    extra = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--settings" in sys.argv:
        for lang, lines in SAMPLES.items():
            vid = voice.voice_for(lang)
            for n, line in enumerate(lines, 1):
                for label, st in (("before", voice.SETTINGS_BEFORE), ("now", voice.SETTINGS)):
                    audio, err = say(vid, voice.spoken(line, lang), settings=st)
                    made.append((f"settings-{lang}{n}-{label}.mp3", audio, err))
        return _save(made)
    if "--french" in sys.argv:
        ids = {"Brian": VOICES["1-Brian"], "Matilda": "XrExE9yKIg1WjnnlVkGX"}
        ids.update({f"extra{n}": vid for n, vid in enumerate(extra, 1)})
        for label, vid in ids.items():
            for n, line in enumerate(SAMPLES["fr"], 1):
                audio, err = say(vid, voice.spoken(line, "fr"), settings=voice.SETTINGS)
                made.append((f"french-{label}-{vid}-{n}.mp3", audio, err))
        return _save(made)
    if "--derja" in sys.argv:
        for label, vid in VOICES.items():
            audio, err = say(vid, DERJA)
            made.append((f"derja-{label}-{vid}.mp3", audio, err))
        return _save(made)
    # 1) how the name sounds: same voice (Brian), four spellings + an IPA phoneme version
    for label, spelled in NAMES.items():
        audio, err = say(VOICES["1-Brian"], LINE.format(name=spelled))
        made.append((f"name-{label}.mp3", audio, err))
    ipa = LINE.format(name='<phoneme alphabet="ipa" ph="rəˈfiːk">Rafik</phoneme>')
    audio, err = say(VOICES["1-Brian"], ipa, model="eleven_turbo_v2")
    made.append(("name-E-IPA-phoneme.mp3", audio, err))
    # 2) which voice: five deep calm voices, same line, spelling B
    for label, vid in VOICES.items():
        audio, err = say(vid, LINE.format(name=NAMES["B-ruh-FEEK"]))
        made.append((f"voice-{label}.mp3", audio, err))
    _save(made)


def _save(made):
    ok = []
    for fname, audio, err in made:
        if audio:
            (OUT / fname).write_bytes(audio)
            ok.append(fname)
            print(f"saved  {fname}  ({len(audio)} bytes)")
        else:
            print(f"FAILED {fname}: {err}")
    (OUT / "playlist.m3u").write_text("\n".join(ok) + "\n", encoding="utf-8")
    print(f"\n{len(ok)} samples in {OUT}")


if __name__ == "__main__":
    main()
