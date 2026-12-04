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

These follow ElevenLabs' guidance and have not been checked by ear yet. Derja settings are unchanged: they need a native listener.
They apply to the HTTP voice (`ELEVENLABS_MODEL`, default `eleven_multilingual_v2`), which is now used for phone calls and as the
fallback. The streaming voice (section 8) only accepts `stability` and `similarity`, taken from the same table; `style` and
`speed` are not available there, so the 0.92 speed for older ears does not apply to it.

## 4b. Voices: one per companion and language (`app/config.py`, `voice.voice_for(lang, companion)`)

Rafik and Rafika each have their own voice in each language. The page sends `companion` (`male` / `female`,
the character on screen) to `/api/tts` and `/api/tts/stream`; nothing sent = Rafik (pages from before);
any other value = 422 (the browser voice speaks, nothing is guessed).

| Companion | Derja (`ar`) | French | English | Fallbacks while migrating, in order | Unset |
|---|---|---|---|---|---|
| Rafik | `ELEVENLABS_VOICE_RAFIK_DERJA` | `ELEVENLABS_VOICE_RAFIK_FR` | `ELEVENLABS_VOICE_RAFIK_EN` | shared `ELEVENLABS_VOICE_DERJA` / `_FR` / `_EN`, then `ELEVENLABS_VOICE_ID_AR` / `_ID_FR` / `_ID` | browser voice; English: premade "Brian" |
| Rafika | `ELEVENLABS_VOICE_RAFIKA_DERJA` | `ELEVENLABS_VOICE_RAFIKA_FR` | `ELEVENLABS_VOICE_RAFIKA_EN` | shared `ELEVENLABS_VOICE_DERJA` / `_FR` / `_EN`, then `ELEVENLABS_VOICE_ID_FEMALE_AR` / `_FEMALE_FR` / `_FEMALE` | browser voice (no default: Brian is male) |

The older `ELEVENLABS_VOICE_ID_FEMALE*` names were Rafika's and are read for her only; before this change
they could become the shared voice and so Rafik's. A missing voice is never replaced by another language's
voice (wrong accent) or the other companion's (wrong character): the endpoints answer 422 for it, no
ElevenLabs request is made, the browser voice says the answer, and the other voices keep ElevenLabs.
`/api/status` → `voice_languages` shows all six and which variable each comes from, never the IDs. Phone
calls (Twilio) still speak as Rafik.

**Choosing the six voices.** `.venv/bin/python scripts/voice_audition_v4.py` (or `... ar`, `... fr <voice_id>`)
makes every candidate of a language say the same everyday lines through the app's own v4 Turbo path, and writes
`data/voices/audition/index.html` with a player per voice. Candidates were picked from ElevenLabs metadata
(Tunisian accent for Derja, native French accent, conversational style). Metadata can't judge naturalness, so
the choice is made by ear. Voice Library voices work by ID without being added to the account. Their first use
takes 7–10 s to start (a one-off warm-up; under 1 s afterwards). Add the chosen voices to "My Voices" so the
owner can't withdraw them from under the app.

Listen before deciding (needs `ELEVENLABS_API_KEY`, writes `data/voices/`):

```
python scripts/voice_audition.py --settings                 # old vs new settings, English and French
python scripts/voice_audition.py --french <voice_id> ...    # French lines with Brian, Matilda and your candidates
```

## 5. How Rafik asks (`PERSONA`, "How you ask")

One question per reply, at the end, about one thing; the possible answers inside the question ("better, the same,
or worse than yesterday?"); plain words; no negative or leading questions. When the patient raises a symptom, at most
two or three short questions to describe it for their doctor (where, how strong 0 to 10, since when, better or
worse, what brings it on), never a cause, a meaning or advice. The deterministic safety check still runs on every
patient sentence before the model sees it. The scripted check-in questions are unchanged (their wording feeds the
scores the doctor sees, so changing them needs clinical review).

## 6. Answer boards (`app/boards.py`, `#board` in `patient.html`)

Big tappable answers appear under Rafik's bubble when he reaches a rating or choice question. A tap sends the
option's value through `/api/calls/{id}/say`, exactly like a spoken answer.

| When | Board | Value sent |
|---|---|---|
| Check-in scores (`score:fatigue/pain/mood/sleep`) | 0 to 10 with labelled ends | `0`…`10` |
| "Have you taken it?" (talk screen) | Yes / Not yet / Later | `yes`, `not yet`, `later` |
| Glucose unit | mg/dL, g/L, mmol/L | the unit |
| Injection site | the plan's sites | the site |
| Model chat question + tag | yes/no, 0 to 10, how often, better/same/worse, since when | the label, in the call's language |

The model asks for a board with a tag such as `[board:change]` at the end of its reply. The server keeps only
known tags, only when the reply really ends on a question (and says "0 to 10" for a scale), and strips every tag
before the text is shown or spoken. No board appears during a safety question or an escalation script.
A "No" tapped (or said) in answer to Rafik's own question no longer ends the call; "that's all" or "bye" still do.

## 7. Audio pipeline and the freezes

| Cause | Fix |
|---|---|
| The whole answer was one TTS request: nothing played until all of it was generated | `patient.js` cuts it into sentence parts (tiny ones merged, long ones split at a comma, never inside a number or after "Dr."), plays the first part as soon as it arrives and fetches the next while the current one plays |
| A slow request could outlive the 30 s server limit (4 tries x 30 s), then the browser retried: up to a minute of silence | `voice.synth` has one 20 s deadline (12 s per try, back-off inside it); the browser gives each part 12 s, then its own voice says the rest of that answer |
| Any failure answered 503, which switched ElevenLabs off for the rest of the session | 503 only when ElevenLabs is really off (no key, bad key, no credits, daily cap); a passing failure is 502 and the next part tries again |
| A tap while Rafik spoke could replace his audio with the silent "unlock" clip, cutting him off | The player is only unlocked while idle; an interrupted unlock no longer re-arms it |
| Lip-sync captured a new copy of the audio stream on every playback and never released it | One capture for the player's life; rewired only when the sound source changes |
| Chrome's own voice stops long utterances after about 15 s | Parts are at most 180 characters |

Each part carries `previous_text`/`next_text` so ElevenLabs keeps one intonation across parts (request stitching);
if a plan refuses those fields, the request is retried without them. This per-part HTTP path is now the fallback
for the streaming voice below.

## 8. Streaming voice: Eleven v4 Turbo over the Text to Dialogue WebSocket

```
patient.js speak() ─► POST /api/tts/stream {texts, lang}               (signed-in user only)
                        └─ voice.stream_session: the language's voice, speech-ready text,
                           language_code, single-use token (POST /v1/single-use-token/ttd_websocket)
                   ◄─ {url: wss://api.elevenlabs.io/v1/text-to-dialogue/stream-input?...single_use_token=…,
                       voice_id, voice_settings, texts}
patient.js ─► WebSocket (browser → ElevenLabs directly)
              {"voices":[id], "voice_settings":…}, one {"inputs":[{text, voice_id}]} per part, {"flush":true}, {"close_socket":true}
           ◄─ {"audio": base64 MP3, "alignment": per-chunk timings} … {"is_final_audio_for_turn":true} {"is_final":true}
              MP3 appended to the existing <audio> player through MediaSource; playback starts at 0.25 s buffered
```

- **Key safety.** The API key never leaves the server. The browser gets a single-use token (valid 15 minutes,
  consumed on connect; a reused token is refused). The token type is `ttd_websocket`: the API refuses
  `tts_websocket` tokens on this endpoint. That was checked against the live API in December 2026; the token
  docs did not list it then. Vercel can't host a WebSocket proxy, so the browser connects directly.
- **One voice per connection** (v4 Turbo). Each answer opens its own connection with its language's voice,
  resolved on the server before the token is made, so switching language never mixes voices in one session.
- **Language.** `language_code` is pinned to the patient's language only when the answer is in one script. A Derja
  answer containing French or English words in Latin letters (`rendez-vous`, `ça va`) is left to auto-detection,
  because forcing `ar` reads the French as Arabic. The same applies to French or English answers containing Arabic.
- **Interruptions.** `stopSpeech()` (hang-up, a new answer, a tap) bumps the turn counter, pauses the player and
  closes the socket; chunks that still arrive for the old turn are dropped.
- **Timeouts.** The whole answer is sent at once, followed by `close_socket`, so the 20 s inactivity timeout and
  `keep_alive` don't come into play. No sound within 12 s, an error message, or a socket closed early before any
  sound: the per-part HTTP voice says the answer. Lost mid-answer: what arrived plays to its end, then the per-part
  voice says the parts that never arrived. Each new answer opens a new connection, which is how it reconnects.
- **Lip-sync.** Alignment timings arrive per chunk, starting at 0. They are shifted to the chunk's place in the
  stream and fed to `voice-sync.js` as before.
- **Where it runs.** Browsers with MP3 MediaSource: Chrome/Edge on desktop and Android, Firefox, desktop Safari.
  iPhone Safari has no `MediaSource` and keeps the per-part HTTP voice. Twilio phone calls keep the HTTP voice,
  because Twilio plays a finished file.
- **Switch off** with `ELEVENLABS_STREAMING=0` (the per-part HTTP voice comes back). `/api/status` shows `voice_streaming`.
- **Cost.** It uses the same daily character cap (`RAFIK_TTS_DAILY_CHARS`). Each open connection holds one of the
  plan's concurrent "dialogue sessions"; when they are all in use, new connections are refused and the fallback speaks.

### Testing the three languages

1. Server side: `.venv/bin/python scripts/voice_audition_v4.py` (see 4b). The configured voice is always the
   first sample of its language.
2. In the browser (the real player, on a desktop and on an Android phone): sign in as a patient, open
   **My Rafik**, tap **Hear Rafik say hello**, then choose Rafika and tap again: the voice must be the same.
   Switch the app language (Derja, English, French) and repeat: the voice changes with the language. Then start
   a call, and while the companion is talking, hang up or tap to interrupt: the sound must stop at once and
   nothing from the old answer may play afterwards.
3. Check `/api/status` → `voice_streaming` reads `eleven_v4_turbo … (working)` and `voice_languages` shows the
   three languages as `set`. In DevTools → Network → WS you should see `text-to-dialogue/stream-input` with a
   `single_use_token`, and never `xi_api_key`.

## Not done yet

- Nobody has chosen the three voices by ear yet (`scripts/voice_audition_v4.py`). Derja on v4 Turbo needs a native Tunisian listener: listen for
  MSA or Gulf pronunciation and for how the French words sound inside Derja sentences.
- The streaming player has been checked in Node with fake browser objects (`tests/js/voice-stream.test.mjs`),
  but not yet in a real Chrome or on an Android phone.

- Nobody has listened to the new settings, the normalized French or the part-by-part playback yet; do that
  with a key before deploying.
- The browser fallback voice (`patient.js`) still reads the raw text.
- Derja labels on the answer boards need a native speaker's review.
