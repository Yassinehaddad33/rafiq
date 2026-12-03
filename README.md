# RAFIK

**RAFIK** ("companion" in Arabic) is a voice-first progressive web app for elderly patients as they navigate illness and recovery. Instead of complicated screens and medical jargon, they simply talk to Rafik: a warm daily companion who offers steady emotional support within clear safety boundaries, keeps them on top of their medicines and upcoming doctor visits through natural voice check-ins, and explains their medical reports aloud in plain everyday language — uploaded by the patient or a family caregiver.

RAFIK is not a doctor. It never diagnoses, never changes a dose, and answers alarming statements with fixed safety scripts that point to SAMU (190) or the care team.

HackNHeal 2026 · Track 03 (Healthcare access) · demo with fictional patients only.

## What it does

- **A companion, every day**: warmth and non-clinical emotional support in Tunisian Derja, French or Arabic, with fixed safety boundaries.
- **Rafik or Rafika**: the patient picks a male companion (Rafik) or a female one in a hijab (Rafika), each a rendered 2.5D character with outfits, colours, glasses, expressions and gestures. Each one introduces itself by its own name, with its own ElevenLabs voice.
- **Talks like a person, made for the ear**: short spoken sentences, one clear question at a time, the possible answers offered inside the question. Times, doses, units and abbreviations are said in words for the voice ("08:00, 1000 mg" becomes "8 AM, 1000 milligrams"), never changing a value.
- **Tap instead of talking**: when Rafik asks a check-in, medicine or unit question, big answer buttons appear under the question; a tap counts exactly like a spoken answer.
- **Elderly-friendly by design**: voice first, large text, large touch targets, high contrast, and a tap or type alternative for every important task.
- **Medicine calls** at the times in the clinician's plan. Dose read word for word, taper stage of the day ("today a new stage starts: 15 mg, yesterday was 20 mg"), insulin site rotation, missed-dose instruction from the clinician, one call-back after "later".
- **Check-in calls** at a different time every day: conversational questions about energy, pain, mood and sleep, a few words about the day, and blood sugar with its unit. Qualitative answers are kept in the patient's own words; numeric scores are recorded only when explicitly given.
- **Lunch call and meal photo**: foods detected with a confidence level, patient corrections, comparison with the prescribed carbohydrate, sodium and protein targets, quality notes from ADA 2026. Never calorie-only.
- **Report explainer**: the patient or a family caregiver uploads a medical report, and Rafik reads the values aloud in everyday language, next to the doctor's own target, never as a diagnosis.
- **Appointments**: the next doctor visit is shown in the app and mentioned in the daily conversation.
- **Safety first**: every patient sentence is checked before any AI reply (English, French, Derja phrases plus an AI screen). Chest pain, hypoglycaemia signs, suicidal thoughts, skipped insulin or stopping steroids get a fixed script and a flag.
- **Doctor timeline**: 14-day adherence grid, symptom trends, glucose chart, meals, flags, the patient's own words and questions, printable to PDF.
- **Traceable**: every reminder, verdict and tip shows the rule ID and source behind it (`app/rules/rules.yaml`).
- **Privacy**: consent screen, patient and clinician roles, audit log of every access (Law No. 2004-63).

## Run it

You need **Node.js** and **Python 3.10+** installed (on Windows: `winget install Python.Python.3.12`, or python.org with "Add python.exe to PATH" ticked).

```bash
npm install     # creates a private Python environment (.venv) and installs everything
npm start       # starts RAFIK and opens http://localhost:8000
```

Other commands: `npm test` runs the test suite, `npm run reset` restores the fictional demo data and starts.

Without npm: `python -m venv .venv`, activate it, `pip install -r requirements.txt`, then `uvicorn app.main:app --port 8000`.

Open http://localhost:8000 and pick a persona:

| Who | Link |
|---|---|
| Amira, 58, type 2 diabetes (fictional) | http://localhost:8000/patient?token=demo-amira |
| Karim, 34, lupus on a prednisone taper (fictional) | http://localhost:8000/patient?token=demo-karim |
| Dr. Hela Gharbi, clinician (fictional) | http://localhost:8000/clinician?token=demo-clinician |

It works with **no keys at all**: calls ring in the patient app (talk with the microphone in Chrome or type), understanding uses rules, and meal detection is a labelled simulation. Add `ANTHROPIC_API_KEY` (Claude) or `GEMINI_API_KEY` (Google Gemini) for natural conversation, AI understanding, the AI safety screen and real photo analysis; `python scripts/llm_check.py` tests the key. Add the Twilio settings for real phone calls. Add `ELEVENLABS_API_KEY` for a natural voice in the app and on phone calls: one voice per language, shared by Rafik and Rafika (`ELEVENLABS_VOICE_DERJA`, `ELEVENLABS_VOICE_FR`, `ELEVENLABS_VOICE_EN`; Derja or French without a voice use the browser's voice, never an English accent); `npm run voice-check` tests the key and saves a sample to `data/rafik-voice-sample.mp3`. Without it, the browser's voice speaks. Answers are spoken sentence by sentence (the first one starts at once, the next one is prepared while it plays); a slow request never leaves the companion silent, the browser voice finishes the answer instead.

Choosing the voices: `.venv/bin/python scripts/voice_audition_v4.py` has every candidate say the same lines in Derja, French and English on Eleven v4 Turbo and writes `data/voices/audition/index.html` to compare them. `python scripts/voice_audition.py --settings` compares the HTTP voice settings. Details in [docs/VOICE_AND_TONE.md](docs/VOICE_AND_TONE.md).

### Real phone calls (Twilio)

1. Create a Twilio account and a voice-capable number. On a trial account, verify the phone number you will call.
2. Expose the server: `ngrok http 8000`, and put the https address in `PUBLIC_BASE_URL`.
3. Fill `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_FROM_NUMBER` in `.env` and restart.
4. In the clinician dashboard, open **Prescribed plan**, enter the patient's phone number, save, then **Start a call now** with "Real phone call".

### Put it online (Vercel)

`npx vercel --prod` deploys it as one serverless function (see `vercel.json`). Add keys as Vercel environment variables, never in files: `npx vercel env add ELEVENLABS_API_KEY production`. On Vercel the demo data lives in a temporary database that resets when a server restarts, the background call scheduler is off (start calls with the buttons), and ElevenLabs speech is capped at 30,000 characters a day per server (`RAFIK_TTS_DAILY_CHARS`).

## Demo script (4-5 minutes)

1. Clinician dashboard, Amira: the 14-day timeline (missed doses, low reading, same injection site, meals above target).
2. Prescribed plan tab: remove a dose and save, show the "incomplete plan" error (incomplete case).
3. Amira's app: **Medicine reminder call**, answer, "yes", "left belly": RAFIK logs the site and gives the next one.
4. Karim's app: medicine call on a taper stage change day.
5. Amira: **Use the demo plate** (or a real photo with a key), correct the bread, recheck against her 60 g target.
6. Amira: **Check-in call**: answer the energy, mood and sleep questions by speaking or tapping a simple choice.
7. Amira: the hanger button: switch to **Rafika**, apply, start a call: she greets as Rafika.
8. Amira: **Check-in call**, say "I feel shaky and sweaty": fixed hypo script, SAMU 190, flag, no answer buttons (sensitive case).
9. Back to the timeline: the new flag and entries are there.

## Tests

```bash
python3 -m pytest -q          # 258 tests, no network needed (Node.js adds the avatar and speech checks)
./scripts/test_log.sh         # writes docs/TEST_LOG.md
```

## Documents

- [Architecture, data flow, AI role, costs, feature status](docs/ARCHITECTURE.md)
- [Medical verification table and open questions for a reviewer](docs/MEDICAL_VERIFICATION.md)
- [Test log](docs/TEST_LOG.md)
- [Rafiq, the 2.5D companion ("My Rafik"): how it works, assets, limitations](docs/AVATAR_25D.md)
- [Voice and tone: the companion prompt, speech-ready text, answer boards, ElevenLabs settings](docs/VOICE_AND_TONE.md)

## Licence

MIT, see `LICENSE`. All code was written for RAFIK; no third-party code is copied. The companion pictures were generated for this project with Figma AI (see `design/avatar25d/README.md`) and should be reviewed by a person before any public release.
