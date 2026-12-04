<p align="center">
  <img src="docs/readme/hero.webp" alt="The Rafiq logo next to three phone screens of the app: the patient's care plan, the home screen with Rafik, and a check-in call with large answer buttons" width="100%">
</p>

<h1 align="center">Rafiq · رفيق</h1>

<p align="center">
  <b>A voice companion for elderly patients in Tunisia, between doctor visits.</b><br>
  <i>صاحبك إلي يتلهى بيك</i> · “the friend who looks after you”
</p>

<p align="center">
  <a href="https://rafik-eta.vercel.app"><img src="https://img.shields.io/badge/live_demo-rafik--eta.vercel.app-3f6f4a?style=flat-square" alt="Live demo"></a>
  <img src="https://img.shields.io/badge/HackNHeal_2026-Track_03_·_Healthcare_access-244a33?style=flat-square" alt="HackNHeal 2026, Track 03: Healthcare access">
  <img src="https://img.shields.io/badge/speaks-Derja_·_Français_·_English-6d9670?style=flat-square" alt="Speaks Tunisian Derja, French and English">
  <img src="https://img.shields.io/badge/python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-8a7f6a?style=flat-square" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#meet-rafik-and-rafika">Characters</a> ·
  <a href="#features">Features</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="#gallery">Gallery</a> ·
  <a href="#getting-started">Getting started</a> ·
  <a href="#roadmap">Roadmap</a>
</p>

<br>

## About Rafiq

Between two doctor visits, an older patient is often on their own with a handful of medicines, a taper schedule, a blood-sugar meter and a lab report full of abbreviations. Apps don't help much when small text, menus and medical jargon are the problem.

**Rafiq** (رفيق, “companion”) lets them just talk. Rafik, or Rafika if the patient prefers, calls at the times in the doctor's plan, asks one clear question at a time and listens to the answer, in Tunisian Derja, French or English. Each reminder, check-in and safety flag is logged and shown to the doctor on a 14-day timeline.

- **For the patient:** daily company, reminders read word for word from the plan, and reports explained in plain words. They can speak, tap or type.
- **For the family:** the patient decides whether a relative sees a short summary of their care.
- **For the doctor:** a timeline of doses, symptoms, glucose, meals, flags and the patient's own words, ready to print.

> [!IMPORTANT]
> **Rafiq is not a doctor and not an emergency service.** It never diagnoses, never computes or changes a dose, and answers alarming statements with fixed, pre-written safety scripts. It's a hackathon prototype that only uses fictional patients. Its rules and scripts have **not** been clinically validated yet.

## Meet Rafik and Rafika

<p align="center">
  <img src="docs/readme/rafik-and-rafika.webp" alt="Rafik, a bearded young man in a white jebba with gold embroidery, and Rafika, a young woman in a beige hijab and a teal kaftan" width="78%">
</p>

The patient picks a companion: **Rafik** or **Rafika**. They're rendered 2.5D characters with a warm, animated-film look, and each one introduces itself by its own name. Instead of a 3D engine, they're built from layered pictures: a head layer swaps on top of an outfit layer, which drives blinking, lip-sync and expressions. CSS and the Web Animations API add breathing, nods and gestures.

<p align="center">
  <img src="docs/readme/expressions.webp" alt="Six expressions for each companion: smiling, listening, thinking, laughing, concerned and encouraging" width="92%">
</p>

The face follows the conversation. It shows a listening face while the patient speaks, a thinking face while it waits for an answer, and lip-sync while it talks. A safety message brings up a concerned face with no playful gestures. In the **My Rafik** studio, the patient can dress the companion in traditional, casual, formal or summer clothes, change colours and glasses, and try out the expressions and actions.

<p align="center">
  <img src="docs/readme/rafik-actions.gif" alt="Animation of Rafik waving, celebrating with confetti, saying thank you with a hand on his heart, giving a thumbs up and laughing" width="30%">
  &nbsp;
  <img src="docs/readme/screens/studio-clothes.webp" alt="The My Rafik studio on the Clothes tab, showing traditional jebba outfits" width="30%">
  &nbsp;
  <img src="docs/readme/screens/studio-expressions.webp" alt="The My Rafik studio on the Expressions tab" width="30%">
</p>

## Features

### Talk, tap or type

Rafiq speaks in short sentences and asks one question at a time, with the possible answers built into the question. When it asks about energy, mood, sleep or units, large answer buttons appear, and a tap counts exactly like a spoken answer. Times and doses are said in words for the ear (“08:00, 1000 mg” becomes “8 AM, 1000 milligrams”) without ever changing a value.

<p align="center">
  <img src="docs/readme/screens/call-checkin.webp" alt="A check-in call: Rafik answers in English and shows three large buttons for today's energy" width="30%">
  &nbsp;
  <img src="docs/readme/screens/derja-call.webp" alt="The same check-in call in Tunisian Derja, with Arabic-script answer buttons" width="30%">
  &nbsp;
  <img src="docs/readme/screens/rafika-call.webp" alt="A check-in call with Rafika" width="30%">
</p>

### Medicine calls from the doctor's plan

At each time in the confirmed plan, Rafiq rings and reads the medicine and dose word for word. It announces the taper stage of the day (“today a new stage starts”), tells the patient which injection site comes next in the rotation, and offers one call-back after “later”. Each answer is logged as taken, not taken, later or no answer.

<p align="center">
  <img src="docs/readme/screens/call-medicine.webp" alt="A medicine call: time for insulin glargine, 14 units, with Yes, Remind me later and No buttons" width="30%">
  &nbsp;
  <img src="docs/readme/screens/care.webp" alt="The Care tab: today's medicines, the next insulin site with its rule ID, the next appointment and a tip from the plan" width="30%">
  &nbsp;
  <img src="docs/readme/screens/family.webp" alt="The Family tab: a sharing switch for a family contact and a summary of adherence, appointments and the latest check-in" width="30%">
</p>

### Safety comes first

The safety check runs on every patient sentence before any AI reply is generated. It looks for phrases in English, French and Derja, and an AI screen can be added for paraphrases. Statements such as hypoglycaemia signs, chest pain, suicidal thoughts, skipped insulin or stopping steroids get a fixed script, an emergency-call button and a flag for the care team, with the rule ID shown (`SAFE-HYPO-01` below).

<p align="center">
  <img src="docs/readme/screens/call-safety.webp" alt="After the patient says they feel shaky and sweaty, Rafik shows the fixed low-blood-sugar script, a Call SAMU 190 button and a note that the care team was alerted" width="30%">
</p>

### Lab reports in plain words

The patient or a caregiver photographs a report or uploads a PDF. Rafiq reads out each value next to the target the doctor set, in everyday language, and tags it with a rule ID. It never interprets a value for treatment. With an AI key, the vision model only *reads* names, values and units off the page, and the explanation itself comes from a fixed template.

### Meals checked against the plan

From a photo of a plate, Rafiq lists the foods and how sure it is of each one, and the patient corrects anything that's wrong. The meal is then compared with the carbohydrate, sodium and protein targets in the patient's own plan. The numbers come from a versioned food table that includes Tunisian dishes, not from the AI. It never counts calories alone.

<p align="center">
  <img src="docs/readme/screens/report-explainer.webp" alt="A sample lab report explained: HbA1c and fasting glucose, each compared with the doctor's target and tagged with a rule ID" width="30%">
  &nbsp;
  <img src="docs/readme/screens/meal-check.webp" alt="A sample plate: couscous, bread and soda with confidence levels, compared with the prescribed carbohydrate, sodium and protein targets" width="30%">
</p>

<sub>Both screens use the built-in sample report and sample plate, which the app labels as simulated.</sub>

### A timeline for the doctor

The doctor's dashboard turns everything into a 14-day view: what changed, a dose grid, symptom trends, glucose readings, meals against targets, safety flags, the patient's own words, and the questions they want to ask. A **visit brief** prepares the next appointment. None of these summaries is written by AI: they're computed from the logged entries with fixed rules, and each line links to the conversation it came from. Both views can be printed or saved as PDF.

<p align="center">
  <img src="docs/readme/dashboard-timeline.webp" alt="The doctor's dashboard for a fictional patient: what changed in the last 14 days, adherence numbers, safety flags and the dose grid" width="92%">
</p>

<p align="center">
  <img src="docs/readme/dashboard-charts.webp" alt="Charts of patient-reported fatigue, mood and sleep, and of blood-sugar readings with the low and alert lines" width="37%">
  <img src="docs/readme/dashboard-visit-brief.webp" alt="The visit brief: flagged changes, urgent safety flags with the patient's words, and missed doses" width="57%">
</p>

### Built for older users, and traceable

- **Accessible by design.** Large text, large touch targets, high contrast, and a tap or type alternative for every important task. Arabic-script Derja is supported throughout.
- **Traceable.** Every reminder, verdict and tip shows the rule ID and source behind it (see [`app/rules/rules.yaml`](app/rules/rules.yaml)).
- **Privacy.** A consent screen comes before any call. Patients and doctors have separate roles, a doctor sees a patient only while the two are linked, and every record access is written to an audit log.

## How it works

The language model handles language: it understands answers, writes a warm sentence and names foods in a photo. **It never decides anything medical.** Doses, taper stages, glucose levels, meal verdicts and safety scripts come from the doctor's plan and a versioned rule file.

```mermaid
flowchart LR
  A["Doctor confirms<br/>the plan"] --> B["Rafiq calls at<br/>plan times"]
  B --> C["Patient speaks,<br/>taps or types"]
  C --> D{"Safety check<br/>first"}
  D -- "alarming" --> E["Fixed script<br/>+ flag"]
  D -- "normal" --> F["Understand answer<br/>+ apply rules"]
  E --> G[("Events with<br/>rule IDs")]
  F --> G
  G --> H["14-day timeline<br/>+ visit brief"]
```

<details>
<summary><b>One medicine call, step by step</b></summary>

```mermaid
sequenceDiagram
  participant S as Scheduler
  participant P as Patient
  participant E as Call engine
  participant G as Safety check
  participant R as Rule engine
  participant AI as AI (optional)
  S->>E: plan time reached (21:00)
  E->>R: today's dose (taper lookup, never computed)
  E->>P: "Time for your insulin glargine, 14 units. Have you taken it?"
  P->>E: "Yes, in my left belly"
  E->>G: check the sentence first
  alt alarming
    G->>E: rule ID + fixed script
    E->>P: script word for word, flag for the doctor
  else normal
    E->>AI: understand the answer (keyword rules offline)
    E->>R: next injection site from the rotation
    E->>P: "Noted, left belly. Next time, right belly."
  end
  E->>E: log events with rule IDs
```

</details>

Without any AI key, Rafiq still works. It uses the same rules and scripts, understands answers with keywords, and labels meal detection as simulated. Every AI call has a timeout and falls back to the offline path, so an AI outage weakens understanding but never safety.

## Architecture

```mermaid
flowchart TB
  subgraph Browser["Browser · phone or desktop"]
    PA["Patient app<br/>Rafik / Rafika"]
    DD["Doctor dashboard"]
  end
  API["FastAPI · app/main.py<br/>accounts, roles, audit log"]
  subgraph Core["Core · app/"]
    ENG["Call engine"]
    SAF["Safety check<br/>runs first"]
    FEAT["Report explainer · meal check<br/>timeline + visit brief"]
    RUL["Rule engine<br/>rules.yaml · foods.yaml"]
  end
  SCH["Scheduler<br/>in-process or Supabase pg_cron"]
  DB[("SQLite locally<br/>or Supabase Postgres")]
  EL["ElevenLabs<br/>voice in and out"]
  LLM["Claude or Gemini<br/>optional"]
  TW["Twilio<br/>optional phone calls"]

  PA --> API
  DD --> API
  API --> ENG
  API --> FEAT
  API --> DB
  SCH --> ENG
  ENG --> SAF
  SAF --> RUL
  FEAT --> RUL
  API -.-> EL
  Core -.-> LLM
  SCH -.-> TW
```

- **Call engine** (`app/conversation.py`): one state machine for medicine, check-in and lunch calls, shared by the app and phone calls.
- **Safety** (`app/safety.py`): phrase rules in three languages, plus an optional AI screen that can only *add* an escalation, never remove one.
- **Rules** (`app/rules.py`, `app/rules/*.yaml`): plan validation, tapers, injection rotation, glucose levels and meals. Every rule has an ID, a source and a status.
- **Voice** (`app/voice.py`, `app/speech.py`): ElevenLabs speech in and out. The key stays on the server, and the browser's own voice is the fallback.
- **Front end** (`app/static/`): plain HTML, CSS and JavaScript with no build step. The avatar rig lives in `app/static/avatar/`.

More detail, including AI bounds, the data model and costs, is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Technology

<p align="center">
  <img src="docs/readme/logos/python.svg" alt="Python" title="Python" width="52">
  <img src="docs/readme/logos/fastapi.svg" alt="FastAPI" title="FastAPI" width="52">
  <img src="docs/readme/logos/javascript.svg" alt="JavaScript" title="JavaScript" width="52">
  <img src="docs/readme/logos/html5.svg" alt="HTML5" title="HTML5" width="52">
  <img src="docs/readme/logos/css.svg" alt="CSS" title="CSS" width="52">
  <img src="docs/readme/logos/yaml.svg" alt="YAML" title="YAML" width="52">
  <img src="docs/readme/logos/sqlite.svg" alt="SQLite" title="SQLite" width="52">
  <img src="docs/readme/logos/postgresql.svg" alt="PostgreSQL" title="PostgreSQL" width="52">
  <br>
  <img src="docs/readme/logos/supabase.svg" alt="Supabase" title="Supabase" width="52">
  <img src="docs/readme/logos/elevenlabs.svg" alt="ElevenLabs" title="ElevenLabs" width="52">
  <img src="docs/readme/logos/claude.svg" alt="Claude" title="Claude" width="52">
  <img src="docs/readme/logos/googlegemini.svg" alt="Google Gemini" title="Google Gemini" width="52">
  <img src="docs/readme/logos/vercel.svg" alt="Vercel" title="Vercel" width="52">
  <img src="docs/readme/logos/githubactions.svg" alt="GitHub Actions" title="GitHub Actions" width="52">
  <img src="docs/readme/logos/pytest.svg" alt="pytest" title="pytest" width="52">
  <img src="docs/readme/logos/nodedotjs.svg" alt="Node.js" title="Node.js" width="52">
</p>

- **Backend:** Python, FastAPI, Pydantic, and YAML rule files.
- **Data:** SQLite for local development, or Supabase Postgres in production, with pg_cron driving the scheduled calls.
- **Front end:** a mobile-first web app in plain HTML, CSS and JavaScript, using the browser's Web Speech API as a fallback.
- **Voice:** ElevenLabs, streamed with Eleven v4 Turbo, with a voice of their own for Rafik and for Rafika in each language.
- **AI (optional):** Claude through the Anthropic SDK, or Google Gemini.
- **Telephony (optional):** Twilio Programmable Voice.
- **Hosting and CI:** Vercel and GitHub Actions.
- **Tests:** pytest, plus Node's test runner for the avatar and speech code.

## Gallery

<p align="center"><b>English</b></p>
<p align="center">
  <img src="docs/readme/screens/signin.webp" alt="Sign-in screen in English, with language choice and demo buttons" width="24%">
  <img src="docs/readme/screens/home.webp" alt="Home screen with Rafik, a Tap to talk button, and medication and appointment tiles" width="24%">
  <img src="docs/readme/screens/care.webp" alt="The Care tab" width="24%">
  <img src="docs/readme/screens/call-checkin.webp" alt="A check-in call with answer buttons" width="24%">
</p>

<p align="center"><b>تونسي · Tunisian Derja</b></p>
<p align="center">
  <img src="docs/readme/screens/derja-signin.webp" alt="Sign-in screen in Tunisian Derja" width="24%">
  <img src="docs/readme/screens/derja-home.webp" alt="Home screen in Tunisian Derja" width="24%">
  <img src="docs/readme/screens/derja-call.webp" alt="A check-in call in Tunisian Derja" width="24%">
  <img src="docs/readme/screens/rafika-home.webp" alt="Home screen with Rafika" width="24%">
</p>

<p align="center"><b>The landing page</b></p>
<p align="center">
  <img src="docs/readme/landing.webp" alt="The Rafik landing page: a caring voice between doctor visits" width="92%">
</p>

<sub>All screenshots come from the running app with its fictional demo patients, captured on 2026-12-03.</sub>

## Getting started

You need **Node.js** and **Python 3.10+**. On Windows, run `winget install Python.Python.3.12`, or install it from python.org with “Add python.exe to PATH” ticked.

```bash
npm install     # creates a private Python environment (.venv) and installs everything
npm start       # starts the app and opens http://localhost:8000
```

`npm test` runs the test suite, and `npm run reset` restores the fictional demo data and starts the app. To work without npm, run `python -m venv .venv`, activate it, run `pip install -r requirements.txt`, then `uvicorn app.main:app --port 8000`.

Open http://localhost:8000 and click **Try as a patient** or **Try as a doctor**, or use one of the fictional personas directly:

| Who | Link |
|---|---|
| Amira, 58, type 2 diabetes | http://localhost:8000/patient?token=demo-amira |
| Karim, 34, lupus on a prednisone taper | http://localhost:8000/patient?token=demo-karim |
| Dr. Hela Gharbi, doctor | http://localhost:8000/clinician?token=demo-clinician |

**It works with no keys at all.** Calls ring in the app, you can talk with the microphone in Chrome or type, and understanding uses rules. Copy `.env.example` to `.env` to add keys:

- `ELEVENLABS_API_KEY` adds the natural voices of Rafik and Rafika, with one voice per companion and language (`ELEVENLABS_VOICE_RAFIK_DERJA`, `_FR`, `_EN` and `ELEVENLABS_VOICE_RAFIKA_DERJA`, `_FR`, `_EN`). Test it with `npm run voice-check`.
- `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` adds natural conversation, AI understanding, the AI safety screen, and real photo and report reading. Test it with `python scripts/llm_check.py`.
- `TWILIO_*` and `PUBLIC_BASE_URL` add real phone calls.
- `RAFIK_VAPID_PRIVATE_KEY` (make one with `python -m app.push`) turns on notifications: "Rafik is calling you" when a call rings and appointment reminders (the evening before and 2 hours before). On iPhone (iOS 16.4+) they work only from the Home Screen app: Share, Add to Home Screen, open Rafik, then Settings, Notifications on this phone, Turn on. Optional `RAFIK_VAPID_SUBJECT` (a `mailto:` or `https:` contact) defaults to `PUBLIC_BASE_URL`.
- `DATABASE_URL` switches from local SQLite to Supabase Postgres.

<details>
<summary><b>Real phone calls (Twilio)</b></summary>

1. Create a Twilio account and a voice-capable number. On a trial account, verify the number you'll call.
2. Expose the server with `ngrok http 8000`, and put the https address in `PUBLIC_BASE_URL`.
3. Fill in `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` and `TWILIO_FROM_NUMBER` in `.env`, then restart.
4. In the doctor's dashboard, open **Prescribed plan**, enter the patient's phone number and save. Then click **Start a call now** with “Real phone call”.

</details>

<details>
<summary><b>Deploying (Vercel + Supabase)</b></summary>

`npx vercel --prod` deploys the app as one serverless function (see `vercel.json`). Add keys as Vercel environment variables, never in files, for example `npx vercel env add ELEVENLABS_API_KEY production`. To keep accounts and data, and to have the scheduled calls run every minute, connect Supabase Postgres and pg_cron as described in [docs/SUPABASE_SETUP.md](docs/SUPABASE_SETUP.md). Without a database, data on Vercel lives in a temporary database that resets when a server restarts.

Every push to `main` is tested and then deployed to production by [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml).

</details>

<details>
<summary><b>A 5-minute demo script</b></summary>

1. In the doctor's dashboard, open Amira's 14-day timeline: missed doses, a low reading, the same injection site twice, and meals above target.
2. In **Prescribed plan**, remove a dose and save. The app shows an “incomplete plan” error.
3. In Amira's app, start a **Medicine reminder call** and answer “yes”, then “left belly”. Rafiq logs the site and gives the next one.
4. In Karim's app, start a medicine call on a day when the taper stage changes.
5. In Amira's app, choose **Try the sample plate**, correct the bread, and recheck the meal against her 60 g target.
6. Start a **Check-in call** and answer the energy, mood and sleep questions by speaking or tapping.
7. With the hanger button, switch to **Rafika** and apply. Start a call, and she greets the patient as Rafika.
8. Start a **Check-in call** and say “I feel shaky and sweaty”. The fixed hypo script appears, with a flag and no answer buttons.
9. Back on the timeline, the new flag and entries are there.

</details>

## Project structure

```
app/
├── main.py            API, access control, pages
├── conversation.py    call engine (medicine, check-in, lunch)
├── safety.py          safety check and fixed scripts
├── rules.py           rule engine
├── rules/             rules.yaml, foods.yaml, derja.yaml, safety_cases.yaml …
├── labs.py, meal.py   report explainer, meal check
├── summary.py         doctor timeline and visit brief
├── voice.py, speech.py  ElevenLabs voice, speech-ready text
├── llm.py             Claude / Gemini wrapper with offline fallback
├── scheduler.py, telephony.py, accounts.py, memory.py, db.py
└── static/            patient app, dashboard, landing page, avatar/ rig and art
design/                logo and the avatar source sheets
docs/                  architecture, medical verification, voice, avatar, setup
scripts/               launcher, voice and AI checks, avatar build
tests/                 pytest suite + tests/js for the avatar and speech
```

## Documentation

- **[Architecture](docs/ARCHITECTURE.md)**: components, data flow, where AI is used and how it's bounded, costs, feature status.
- **[Medical verification](docs/MEDICAL_VERIFICATION.md)**: every rule with its source, and open questions for a medical reviewer.
- **[Voice and tone](docs/VOICE_AND_TONE.md)**: the companion prompt, speech-ready text, answer boards, ElevenLabs settings.
- **[The 2.5D companion](docs/AVATAR_25D.md)**: how Rafik and Rafika are built, assets, limitations.
- **[Supabase setup](docs/SUPABASE_SETUP.md)**: database, environment variables, scheduled calls.
- **[Test log](docs/TEST_LOG.md)**: output of the test suite.

## Roadmap

**Working today:** voice and tap calls in three languages, medicine and check-in calls from a confirmed plan, taper stages and injection rotation, fixed safety scripts with flags, the lab report explainer, meal checks against targets, the 14-day timeline and visit brief, accounts with doctor–patient linking, family sharing, the Rafik and Rafika studio, ElevenLabs streaming voice, and optional Twilio phone calls.

**Still to do:**

- [ ] Review of every rule, safety script, emergency instruction and piece of clinical wording by qualified healthcare professionals before any real use
- [ ] Measure how well speech recognition and the ElevenLabs voices handle Tunisian Derja, with native speakers
- [ ] Modern Standard Arabic as its own language, alongside Derja, French and English
- [ ] Measure food recognition on Tunisian dishes, and replace estimated nutrient values with a Tunisian food composition source
- [ ] Test real phone calls to Tunisian numbers end to end
- [ ] Encryption at rest, plus a defined retention and deletion policy, before handling real patient data
- [ ] Drawn gesture poses for every outfit and for Rafika (today only two of Rafik's outfits have them)
- [ ] Evaluate a self-hostable fallback voice. ElevenLabs stays the primary provider

## Contributing

Contributions are welcome, especially from Derja speakers, accessibility testers and healthcare professionals.

1. Read [CLAUDE.md](CLAUDE.md) for the project principles: safety first, voice first but not voice only, privacy by design, and small, testable changes.
2. Work on a branch and open a pull request. Pushes to `main` deploy straight to production.
3. Run `npm test` and add tests in proportion to the risk of your change.
4. Use fictional data only. Never commit `.env` files, keys, real recordings or patient documents.
5. Changes to safety rules, medication behaviour, escalation or clinical wording need explicit approval from the maintainers and a qualified review.

## Acknowledgements

- Built for **HackNHeal 2026**, Track 03 (Healthcare access).
- The Rafik and Rafika art was generated for this project with Figma AI from the team's own prompts (see [design/avatar25d/README.md](design/avatar25d/README.md)). It should be reviewed by a person before any public release.
- The rules cite their sources, such as the ADA Standards of Care 2026 and the EULAR SLE 2023 recommendations, and each rule is marked as guideline, prescription or project assumption. Citing a source isn't clinical validation.
- The technology logos come from [Simple Icons](https://simpleicons.org) (CC0). The trademarks belong to their owners.

## License

[MIT](LICENSE) © 2026 The RAFIK team. All code was written for this project, and no third-party code is copied.
