# Rafik's voice and tone

How a reply goes from the language model to the patient's ear, and what each step may and may not change.

```
model reply ──► conversation.filtered() ──► shown on screen ──► voice.spoken() ──► ElevenLabs / Twilio <Say>
                 speech.clean_reply()                          speech.for_voice()
                 + BLOCKED words check                         + rules/pronunciation.yaml
```

## 1. The companion prompt (`app/conversation.py`, `PERSONA`)

- Rafik is a warm friend, never a doctor, nurse, pharmacist or therapist. The three hard rules are unchanged
  and still backed by the deterministic `BLOCKED` filter: a prompt is never the only safety layer.
- Voice first: every reply is spoken on a phone to an older listener, so one to three short sentences,
  one idea each, no lists, headings, emojis, brackets, abbreviations or symbols, at most one question, at the end.
- If the patient's words cannot be understood, Rafik says so and asks again instead of guessing.
- `AVOID_WORDS` tells the model, per language, the words the filter blocks. A kind reply that used one of them
  in a harmless sense (`"it's just nice to hear you"`, `يمكن`) used to be thrown away and replaced by a canned
  offline line. The filter itself is unchanged; a test checks that every listed word really is blocked.
- Gemini chat temperature 0.8 (was 0.9). Claude calls are unchanged.

## 2. Tidying model replies (`speech.clean_reply`)

Removes markdown, list bullets, emojis, `RAFIK:` prefixes and wrapping quotes; brackets become commas, spaced
dashes become pauses. No word is ever dropped, and `filtered()` checks the blocked words on both the raw and
the tidied text, so tidying can never let a blocked word through.

## 3. Text for the voice only (`speech.for_voice`, `voice.spoken`)

English and French only; the screen keeps the original text (CLAUDE.md section 6).

| Written | English | French |
|---|---|---|
| `08:00`, `20:00`, `12:00` | 8 AM, 8 PM, noon | 8 heures, 20 heures, midi |
| `8h30`, `24h/24` | – | 8 heures 30, 24 heures sur 24 |
| `2026-03-01` | March 1, 2026 | 1er mars 2026 |
| `1000 mg`, `1 mg`, `1,5 mg` | 1000 milligrams, 1 milligram | 1000 milligrammes, 1 virgule 5 milligramme |
| `126 mg/dL`, `1,26 g/L`, `mmol/L` | milligrams per deciliter... | milligrammes par décilitre... |
| `80-130`, `<70`, `7%` | 80 to 130, less than 70, 7 percent | 80 à 130, moins de 70, 7 pour cent |
| `1/2`, `2x/j`, `matin/soir` | one half, 2 times a day | un demi, 2 fois par jour, matin ou soir |
| `10 units`, `1 tablet` (plan data) | unchanged | 10 unités, 1 comprimé |
| `HbA1c`, `Dr.`, `RDV` | A one C, Doctor | hémoglobine glyquée, docteur, rendez-vous |

Rules that protect values:
- Digits are never rewritten, only the words around them (a test checks the digit counts).
- `1.000` / `1,000` may mean one thousand or one: it is left as written rather than guessed.
- Safety scripts sound exactly as written (a test checks every English and French script).
- Derja (`ar`) only gets the markup clean-up plus its own native-reviewed table in `rules/pronunciation.yaml`.

Abbreviations live in `app/rules/pronunciation.yaml` (`en:` and `fr:` tables): add a line whenever a word sounds wrong.

## 4. ElevenLabs settings (`app/voice.py`)

| | Before | Now (English and French) | Why |
|---|---|---|---|
| stability | 0.7 | 0.6 | Still steady, with more natural rise and fall (higher tends to a monotone read) |
| similarity_boost | 0.9 | 0.8 | Close to the original timbre; very high values can copy artefacts of the sample |
| style | 0.0 | 0.1 | A touch of warmth; higher adds latency and can sound theatrical |
| speed | 0.9 | 0.92 | Still slower than normal speech for older ears, without dragging |

These follow ElevenLabs' guidance and have not been checked by ear yet. Derja settings are unchanged: they need a native listener. The model stays `eleven_multilingual_v2`
(the most natural for French and Arabic; the faster Flash/Turbo models trade quality for latency).

French voice: Brian and Matilda are English voices and keep an English accent in French.
`ELEVENLABS_VOICE_ID_FR` / `ELEVENLABS_VOICE_ID_FEMALE_FR` select native French voices (empty = unchanged).

Listen before deciding (needs `ELEVENLABS_API_KEY`, writes `data/voices/`):

```
python scripts/voice_audition.py --settings                 # old vs new settings, English and French
python scripts/voice_audition.py --french <voice_id> ...    # French lines with Brian, Matilda and your candidates
```

## Not done yet

- Nobody has listened to the new settings or the normalized French yet; do that before deploying.
- The browser fallback voice (`patient.js`) still reads the raw text.
- Streaming audio and `previous_text`/`next_text` stitching would cut latency and smooth multi-sentence turns,
  but need changes to `/api/tts` and the player.
