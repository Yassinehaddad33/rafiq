<p align="center">
  <img src="docs/readme/hero.webp" alt="The Rafiq logo next to three phone screens of the app: the patient's care plan, the home screen with Rafik, and a check-in call with large answer buttons" width="100%">
</p>

<h1 align="center">Rafiq · رفيق</h1>

<h3 align="center">The voice companion that keeps care going between doctor visits</h3>

<p align="center">
  For patients in Tunisia, their families and their doctors.<br>
  <i>صاحبك اللي يتهلّا بيك</i> · “the friend who looks after you”
</p>

<p align="center">
  <a href="https://rafik-eta.vercel.app"><img src="https://img.shields.io/badge/▶_live_demo-rafik--eta.vercel.app-3f6f4a?style=for-the-badge" alt="Live demo"></a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/HackNHeal_2026-Track_03_·_Care_continuity-244a33?style=flat-square" alt="HackNHeal 2026, Track 03: Healthcare Access and Care Coordination">
  <img src="https://img.shields.io/badge/speaks-Derja_·_Français_·_English-6d9670?style=flat-square" alt="Speaks Tunisian Derja, French and English">
  <img src="https://img.shields.io/badge/python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/front_end-zero_build-c98a2b?style=flat-square" alt="Zero-build front end">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-8a7f6a?style=flat-square" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#about-rafiq"><b>About</b></a> &nbsp;·&nbsp;
  <a href="#built-for-track-03"><b>Track 03</b></a> &nbsp;·&nbsp;
  <a href="#meet-rafik-and-rafika"><b>Characters</b></a> &nbsp;·&nbsp;
  <a href="#features"><b>Features</b></a> &nbsp;·&nbsp;
  <a href="#how-it-works"><b>How it works</b></a> &nbsp;·&nbsp;
  <a href="#gallery"><b>Gallery</b></a> &nbsp;·&nbsp;
  <a href="#getting-started"><b>Getting started</b></a> &nbsp;·&nbsp;
  <a href="#roadmap"><b>Roadmap</b></a>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/readme/glance-dark.svg">
    <img src="docs/readme/glance-light.svg" alt="At a glance: 3 languages (Tunisian Derja, French, English); a safety check runs before any AI reply; no AI-written lines in the doctor's timeline; no API keys needed to run the demo" width="100%">
  </picture>
</p>

## About Rafiq

After a hospital visit, care doesn't stop, but the support often does. Between two consultations, a patient is left with a handful of medicines, a taper schedule or an injection plan, a blood-sugar meter, results split between a phone and a paper folder, a relative who helps with appointments, and no easy way to tell the care team that something has changed. Apps don't help much when small text, menus and medical jargon are part of the problem.

**Rafiq** (رفيق, “companion”) keeps the thread of care unbroken between visits. **Rafik**, or **Rafika** if the patient prefers, calls at the times in the doctor's confirmed plan, asks one clear question at a time and listens, in Tunisian Derja, French or English. Every reminder, check-in answer and safety flag is logged under clear access rules and shown to the doctor on a 14-day timeline. A relative sees only what the patient agrees to share.

<table>
  <tr>
    <td width="33%" valign="top">
      <h3>🧓 For the patient</h3>
      A friendly call instead of an app to learn. Reminders read word for word from the plan, reports explained in plain words, and one easy way to say “something changed”. Speak, tap or type.
    </td>
    <td width="33%" valign="top">
      <h3>👨‍👩‍👧 For the family</h3>
      The patient decides whether a relative sees a short summary of their care: adherence, the next appointment and the latest check-in. Never the conversations.
    </td>
    <td width="33%" valign="top">
      <h3>🩺 For the doctor</h3>
      A timeline of doses, symptoms, glucose, meals, flags and the patient's own words between consultations, built by fixed rules and ready to print.
    </td>
  </tr>
</table>

> [!IMPORTANT]
> **Rafiq is not a doctor, not a teleconsultation service and not an emergency service.** It never diagnoses, never computes or changes a dose, never decides on its own how urgent something is, and never invents the availability of a service. It answers alarming statements with fixed, pre-written safety scripts. It is a hackathon prototype that uses fictional patient data only, and its rules and scripts have **not** been clinically validated yet.

## Built for Track 03

**HackNHeal 2026, Track 03: Healthcare Access and Care Coordination.** The challenge asks how AI can help people access appropriate care and maintain continuity of care while respecting medical responsibilities and confidentiality. Rafiq focuses on **Area B: care continuity and support**, using diabetes (insulin rotation, meals, glucose) and lupus on a steroid taper as the clinical scenarios, because both depend heavily on following a structured plan between consultations.

**The situation we start from.** A patient leaves the hospital and needs ongoing follow-up. Some results are on a phone, others on paper. A relative helps with travel and appointments. Between consultations, the patient notices a change but doesn't know how to reach the care team or whether remote follow-up is possible. *(Fictional scenario modeled on the Track 03 brief.)*

**Why it matters.** The Afrobarometer 2025 survey on healthcare access in Tunisia documents persistent barriers to continuity of care, and the IDF Diabetes Atlas (2025) estimates about 1.39 million adults living with diabetes in Tunisia, 31.7% of them undiagnosed. Between brief consultations, medication errors, missed tapers and unlogged symptoms are where care breaks down.

> [!NOTE]
> **Clinical validation status.** Every clinical rule cites a published reference (ADA Standards of Care 2026, EULAR SLE 2023) and is tagged `guideline`, `prescription` or `project assumption` in [`docs/MEDICAL_VERIFICATION.md`](docs/MEDICAL_VERIFICATION.md). A formal review of the safety scripts, the Derja phrasing and the rules by licensed Tunisian clinicians is the first gate on our pre-pilot roadmap.

### How Rafiq covers care continuity

| Need | What Rafiq does | Status |
|---|---|:---:|
| **Report a change** between consultations | Check-in calls ask about energy, mood, sleep, symptoms and glucose, log the patient's own words, and flag alarming phrases for the care team | ✅ Met<br><sub>fictional data</sub> |
| **Understand and follow** the prescribed plan | Calls at confirmed plan times, reads medicine and dose word for word, announces the taper stage, gives the next injection site | ✅ Met |
| **Results scattered** between phone and paper | A photographed report or PDF is read out value by value next to the doctor's target, with a rule ID | 🟡 Partial<br><sub>sample is simulated; live photo reading needs an AI key and is not benchmarked</sub> |
| **Clinician visibility** between visits | 14-day timeline and visit brief, computed by fixed rules from the logs, printable | ✅ Met |
| **Family coordination** without privacy loss | The patient controls sharing with a switch; the relative sees a high-level summary and can send encouragement, never conversations or meal photos | ✅ Met |
| **Appointment continuity** | Next appointment on the Care tab, reminders the evening before and 2 hours before | 🟡 Partial<br><sub>push reminders need VAPID keys</sub> |
| **Confidentiality and access control** | Separate patient and doctor roles, doctor access only while linked, consent screen, audit log of every record access | ✅ Met<br><sub>encryption at rest on roadmap</sub> |
| **Remote support** between consultations | Asynchronous calls and check-ins that feed the doctor's timeline | 🟡 Partial<br><sub>structured follow-up, not live teleconsultation</sub> |

### Responsibilities and boundaries

| Role | ✅ Responsible for | ⛔ Never |
|---|---|---|
| **Doctor** | Writes and confirms the care plan, reviews the 14-day timeline, decides any treatment change | Hands clinical authority to the app or relies on AI-written medical summaries |
| **Patient** | Answers check-ins, grants consent, controls what family members can see | Receives unconfirmed dose changes, diagnoses or automatic triage decisions |
| **Family member** | Views the shared care summary and sends encouragement | Sees conversation transcripts, symptom details or meal photos |
| **Rafiq** | Reads the confirmed plan word for word, logs entries, triggers fixed safety scripts on red-flag phrases | Diagnoses, calculates or changes doses, scores urgency on its own, gives false reassurance or invents service availability |

### What Rafiq does not cover yet

Track 03 **Area A** (care navigation: finding appropriate nearby facilities, travel routes and cost estimates) is **not implemented**. When it is added, it will draw only from a verified directory so the system never invents availability. Live teleconsultation booking and travel logistics for relatives are also out of scope for this prototype. See the [roadmap](#roadmap).

## Meet Rafik and Rafika

<p align="center">
  <img src="docs/readme/rafik-and-rafika.webp" alt="Rafik, a bearded young man in a white jebba with gold embroidery, and Rafika, a young woman with shoulder-length dark hair and a teal kaftan" width="78%">
</p>

The patient chooses a companion: **Rafik** or **Rafika**. They are rendered 2.5D characters with a warm, animated-film look, and each introduces itself by its own name, in its own voice. Their look is the patient's choice: outfits, colours, glasses and, for Rafika, an optional hijab (she shows her hair by default). Instead of a heavy 3D engine, they are built from layered pictures: a head layer swaps over an outfit layer to drive blinking, lip-sync and expressions, while CSS and the Web Animations API handle breathing, nods and gestures.

<p align="center">
  <img src="docs/readme/expressions.webp" alt="Six expressions for each companion: smiling, listening, thinking, laughing, concerned and encouraging" width="92%">
</p>

The companion reacts to the conversation as it happens: listening while the patient speaks, thinking while it works, and lip-syncing while it talks. A safety alert switches at once to a concerned expression with no playful animations. In the **My Rafik** studio, patients choose outfits (traditional, casual, formal, summer), colours and glasses, and preview expressions.

<table>
  <tr>
    <td width="33%" align="center"><img src="docs/readme/rafik-actions.gif" alt="Animation of Rafik waving, celebrating with confetti, saying thank you with a hand on his heart, giving a thumbs up and laughing"><br><sub><b>Gestures</b> · wave, celebrate, thank you, thumbs up</sub></td>
    <td width="33%" align="center"><img src="docs/readme/screens/studio-clothes.webp" alt="The My Rafik studio on the Clothes tab, showing traditional jebba outfits"><br><sub><b>Studio</b> · traditional, casual, formal, summer</sub></td>
    <td width="33%" align="center"><img src="docs/readme/screens/studio-expressions.webp" alt="The My Rafik studio on the Expressions tab"><br><sub><b>Expressions</b> · preview any face</sub></td>
  </tr>
</table>

## Features

<table>
  <tr>
    <td width="33%" valign="top"><b>🗣️ <a href="#talk-tap-or-type">Talk, tap or type</a></b><br><sub>One clear question at a time, with big answer buttons on screen.</sub></td>
    <td width="33%" valign="top"><b>💊 <a href="#medicine-calls-from-the-doctors-plan">Medicine calls</a></b><br><sub>Doses read word for word, taper stages, injection-site rotation.</sub></td>
    <td width="33%" valign="top"><b>🛡️ <a href="#safety-comes-first">Safety first</a></b><br><sub>Red-flag phrases trigger fixed scripts and a care-team flag.</sub></td>
  </tr>
  <tr>
    <td width="33%" valign="top"><b>🧪 <a href="#lab-reports-in-plain-words">Lab reports in plain words</a></b><br><sub>Each value next to the doctor's own target, never a diagnosis.</sub></td>
    <td width="33%" valign="top"><b>🍽️ <a href="#meals-checked-against-the-plan">Meal checks</a></b><br><sub>Foods from a photo, compared with the plan's targets.</sub></td>
    <td width="33%" valign="top"><b>📈 <a href="#a-timeline-for-the-doctor">Doctor's timeline</a></b><br><sub>14 days of evidence and a printable visit brief.</sub></td>
  </tr>
</table>

### Talk, tap or type

Rafiq speaks in short sentences and asks one question at a time, with the possible answers inside the question. For energy, mood, sleep or insulin units, large answer buttons appear on screen, and a tap counts exactly like a spoken answer. Times and doses are put into words for the voice (“08:00, 1000 mg” becomes “8 AM, 1000 milligrams”) without ever changing a number.

<table>
  <tr>
    <td width="33%" align="center"><img src="docs/readme/screens/call-checkin.webp" alt="A check-in call: Rafik answers in English and shows three large buttons for today's energy"><br><sub><b>English</b> · big answer buttons</sub></td>
    <td width="33%" align="center"><img src="docs/readme/screens/derja-call.webp" alt="The same check-in call in Tunisian Derja, with Arabic-script answer buttons"><br><sub><b>Tunisian Derja</b> · Arabic script</sub></td>
    <td width="33%" align="center"><img src="docs/readme/screens/rafika-call.webp" alt="A check-in call with Rafika"><br><sub><b>Rafika</b> · her own voice and name</sub></td>
  </tr>
</table>

### Medicine calls from the doctor's plan

At each time in the confirmed plan, Rafiq rings and reads the medicine and dose word for word. It announces steroid taper stages (“today a new stage starts”), tells the patient which injection site comes next in the rotation, and calls back once if the patient taps “later”. Every answer is logged as taken, not taken, later or no answer.

<table>
  <tr>
    <td width="33%" align="center"><img src="docs/readme/screens/call-medicine.webp" alt="A medicine call: time for insulin glargine, 14 units, with Yes, Remind me later and No buttons"><br><sub><b>Medicine call</b> · yes, later or no</sub></td>
    <td width="33%" align="center"><img src="docs/readme/screens/care.webp" alt="The Care tab: today's medicines, the next insulin site with its rule ID, the next appointment and a tip from the plan"><br><sub><b>Care tab</b> · today's plan and next site</sub></td>
    <td width="33%" align="center"><img src="docs/readme/screens/family.webp" alt="The Family tab: a sharing switch for a family contact and a summary of adherence, appointments and the latest check-in"><br><sub><b>Family</b> · sharing the patient controls</sub></td>
  </tr>
</table>

### Safety comes first

<table>
  <tr>
    <td width="34%" align="center"><img src="docs/readme/screens/call-safety.webp" alt="After the patient says they feel shaky and sweaty, Rafik shows the fixed low-blood-sugar script, a Call SAMU 190 button and a note that the care team was alerted"></td>
    <td valign="middle">
      The safety check runs on every patient sentence <b>before</b> any AI reply is written. It matches red-flag phrases in Tunisian Derja, French and English, and an optional AI screen can only <i>add</i> an escalation, never remove one.
      <br><br>
      Low blood sugar, chest pain, suicidal thoughts, skipped insulin or stopping steroids suddenly each trigger:
      <ul>
        <li>a fixed, pre-written script, read word for word</li>
        <li>a direct <b>Call SAMU 190</b> button</li>
        <li>an immediate flag for the care team, tagged with its rule ID (<code>SAFE-HYPO-01</code> here)</li>
        <li>no answer buttons and no playful animation</li>
      </ul>
    </td>
  </tr>
</table>

### Lab reports in plain words

Results often end up split between phone photos and paper folders. The patient or a relative photographs a report or uploads a PDF. Rafiq reads each value next to the doctor's target range in plain language, tagged with a rule ID, without interpreting it clinically. With an AI key, the vision model only *extracts* test names, values and units; the explanation comes from a fixed template.

### Meals checked against the plan

From a plate photo, Rafiq lists the foods it detects with a confidence level so the patient can correct any item. Totals are then compared with the carbohydrate, sodium and protein targets in the patient's plan, using a versioned food table that includes Tunisian dishes. Calories are never guessed by AI.

<table>
  <tr>
    <td width="50%" align="center"><img src="docs/readme/screens/report-explainer.webp" alt="A sample lab report explained: HbA1c and fasting glucose, each compared with the doctor's target and tagged with a rule ID" width="62%"><br><sub><b>Report explainer</b> · each value next to its target</sub></td>
    <td width="50%" align="center"><img src="docs/readme/screens/meal-check.webp" alt="A sample plate: couscous, bread and soda with confidence levels, compared with the prescribed carbohydrate, sodium and protein targets" width="62%"><br><sub><b>Meal check</b> · correct, then recheck</sub></td>
  </tr>
</table>

<sub>Both screens show the built-in sample report and sample plate, which the app labels as simulated.</sub>

### A timeline for the doctor

The doctor's dashboard turns the logs into a 14-day view: what changed, a medicine adherence grid, symptom trends, glucose readings, meals against targets, safety flags, the patient's own words and the questions they want to ask. A printable **visit brief** sums up the priorities for the next consultation. None of it is written by AI: every line is computed by fixed rules from logged events and links back to the conversation it came from.

<p align="center">
  <img src="docs/readme/dashboard-timeline.webp" alt="The doctor's dashboard for a fictional patient: what changed in the last 14 days, adherence numbers, safety flags and the dose grid" width="92%">
</p>

<p align="center">
  <img src="docs/readme/dashboard-charts.webp" alt="Charts of patient-reported fatigue, mood and sleep, and of blood-sugar readings with the low and alert lines" width="37%">
  <img src="docs/readme/dashboard-visit-brief.webp" alt="The visit brief: flagged changes, urgent safety flags with the patient's words, and missed doses" width="57%">
</p>

### Accessible by design, traceable by default

| | |
|---|---|
| ♿ **Built for low digital literacy** | Large text, high contrast, big touch targets, Arabic-script Derja throughout, and a tap or type option for every voice action. |
| 🔎 **Traceable end to end** | Every reminder, flag and verdict shows its rule ID and clinical source (see [`app/rules/rules.yaml`](app/rules/rules.yaml)). |
| 🔐 **Private and auditable** | Consent comes before any call. Doctors see a patient only while linked, every record read and write is logged, and family members see summary figures only. |

## How it works

Rafiq keeps **communication** apart from **clinical logic**. AI handles language and perception; fixed rules control every medical threshold, dose lookup and safety escalation.

| Task | Controlled by | Without an AI key |
|---|---|---|
| Doses, taper stages and injection rotation | Rule engine (`rules.yaml`) | ✅ Identical, 100% rule-based |
| Red-flag detection and safety scripts | Phrase matcher (`safety_cases.yaml`) + an AI screen that can only add escalations | ✅ Phrase matcher and fixed scripts stay on |
| Understanding free speech | Language model (Derja, French, English) | Keyword rules + big answer buttons |
| Meal and lab report extraction | Vision model + versioned food and target tables | Built-in samples, labelled as simulated |
| Voice | ElevenLabs streaming speech | Browser speech |
| Doctor's 14-day timeline and visit brief | Rule-based aggregation | ✅ Identical, no AI text at all |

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

Every AI call has a strict time limit and falls back to the rule-based path on its own: an AI outage makes free speech less flexible but never weakens patient safety.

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

| Part | Where | What it does |
|---|---|---|
| **Call engine** | `app/conversation.py` | One state machine for medicine, check-in and lunch calls, in the app and on the phone |
| **Safety** | `app/safety.py` | Phrase rules in three languages plus an optional AI screen that can add escalations, never remove them |
| **Rules** | `app/rules.py`, `app/rules/*.yaml` | Plan completeness, steroid tapers, injection rotation, glucose bounds and nutrient targets; every rule has an ID, a source and an evidence status |
| **Voice** | `app/voice.py`, `app/speech.py` | ElevenLabs speech and transcription (key kept on the server), browser speech as fallback |
| **Front end** | `app/static/` | Plain HTML, CSS and JavaScript with no build step, including the layered 2.5D avatar in `app/static/avatar/` |

More on AI guardrails, the data schema and estimated running costs per patient in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Technology

<p align="center">
  <img src="docs/readme/logos/python.svg" alt="Python" title="Python" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/fastapi.svg" alt="FastAPI" title="FastAPI" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/javascript.svg" alt="JavaScript" title="JavaScript" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/html5.svg" alt="HTML5" title="HTML5" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/css.svg" alt="CSS" title="CSS" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/yaml.svg" alt="YAML" title="YAML" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/sqlite.svg" alt="SQLite" title="SQLite" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/postgresql.svg" alt="PostgreSQL" title="PostgreSQL" width="44">
  <br><br>
  <img src="docs/readme/logos/supabase.svg" alt="Supabase" title="Supabase" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/elevenlabs.svg" alt="ElevenLabs" title="ElevenLabs" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/claude.svg" alt="Claude" title="Claude" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/googlegemini.svg" alt="Google Gemini" title="Google Gemini" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/vercel.svg" alt="Vercel" title="Vercel" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/githubactions.svg" alt="GitHub Actions" title="GitHub Actions" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/pytest.svg" alt="pytest" title="pytest" width="44">&nbsp;&nbsp;
  <img src="docs/readme/logos/nodedotjs.svg" alt="Node.js" title="Node.js" width="44">
</p>

| Layer | Choice |
|---|---|
| **Backend** | Python 3.10+, FastAPI, Pydantic, YAML rule files |
| **Database** | SQLite locally, or Supabase Postgres in production with `pg_cron` for scheduled calls |
| **Front end** | Mobile-first web app in plain HTML, CSS and JavaScript, with browser speech as fallback |
| **Voice** | ElevenLabs low-latency speech, with separate voices for Rafik and Rafika in Derja, French and English |
| **AI** *(optional)* | Anthropic Claude or Google Gemini |
| **Telephony** *(optional)* | Twilio Programmable Voice |
| **Hosting and CI** | Vercel and GitHub Actions |
| **Testing** | `pytest` for the backend and safety rules, plus Node checks for the avatar and speech modules |

## Gallery

<table>
  <tr><td colspan="4" align="center"><b>English</b></td></tr>
  <tr>
    <td width="25%" align="center"><img src="docs/readme/screens/signin.webp" alt="Sign-in screen in English, with language choice and demo buttons"><br><sub>Sign in</sub></td>
    <td width="25%" align="center"><img src="docs/readme/screens/home.webp" alt="Home screen with Rafik, a Tap to talk button, and medication and appointment tiles"><br><sub>Home</sub></td>
    <td width="25%" align="center"><img src="docs/readme/screens/care.webp" alt="The Care tab"><br><sub>Care</sub></td>
    <td width="25%" align="center"><img src="docs/readme/screens/call-checkin.webp" alt="A check-in call with answer buttons"><br><sub>Check-in call</sub></td>
  </tr>
  <tr><td colspan="4" align="center"><b>تونسي · Tunisian Derja</b></td></tr>
  <tr>
    <td width="25%" align="center"><img src="docs/readme/screens/derja-signin.webp" alt="Sign-in screen in Tunisian Derja"><br><sub>الدخول</sub></td>
    <td width="25%" align="center"><img src="docs/readme/screens/derja-home.webp" alt="Home screen in Tunisian Derja"><br><sub>الرئيسية</sub></td>
    <td width="25%" align="center"><img src="docs/readme/screens/derja-call.webp" alt="A check-in call in Tunisian Derja"><br><sub>مكالمة</sub></td>
    <td width="25%" align="center"><img src="docs/readme/screens/rafika-home.webp" alt="Home screen with Rafika"><br><sub>رفيقة</sub></td>
  </tr>
</table>

<p align="center"><b>The landing page</b></p>
<p align="center">
  <img src="docs/readme/landing.webp" alt="The Rafik landing page: a caring voice between doctor visits" width="92%">
</p>

<sub>All screenshots come from the running app with fictional demo patients, captured on 2026-12-03.</sub>

## Getting started

You need **Node.js** and **Python 3.10+**. On Windows, run `winget install Python.Python.3.12`, or install it from python.org with “Add python.exe to PATH” ticked.

```bash
npm install     # creates a private Python environment (.venv) and installs dependencies
npm start       # starts the server and opens http://localhost:8000
```

`npm test` runs the full test suite, and `npm run reset` restores the fictional demo data and starts the app. Without npm: `python -m venv .venv`, activate it, run `pip install -r requirements.txt`, then `uvicorn app.main:app --port 8000`.

Open `http://localhost:8000` and pick **Try as a patient** or **Try as a doctor**, or go straight to a fictional persona:

| Persona | Demo link |
|---|---|
| 👩 **Amira, 58** · type 2 diabetes | `http://localhost:8000/patient?token=demo-amira` |
| 👨 **Karim, 34** · lupus on a prednisone taper | `http://localhost:8000/patient?token=demo-karim` |
| 🩺 **Dr. Hela Gharbi** · clinician | `http://localhost:8000/clinician?token=demo-clinician` |

> [!TIP]
> **It works with no API keys at all.** Calls ring in the browser, you can talk with the microphone in Chrome or type, and answers are understood with fixed rules. Copy `.env.example` to `.env` to switch on the optional services below.

| Setting | What it adds | Check it |
|---|---|---|
| `ELEVENLABS_API_KEY` | Natural voices for Rafik and Rafika (`ELEVENLABS_VOICE_RAFIK_DERJA`, `_FR`, `_EN` and `ELEVENLABS_VOICE_RAFIKA_DERJA`, `_FR`, `_EN`) | `npm run voice-check` |
| `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` | Natural conversation, free-speech understanding, the extra AI safety screen, live photo and report reading | `python scripts/llm_check.py` |
| `TWILIO_*` and `PUBLIC_BASE_URL` | Real outgoing phone calls | see below |
| `RAFIK_VAPID_PRIVATE_KEY` | Phone notifications for calls and appointment reminders (the evening before and 2 hours before). Generate it with `python -m app.push`; on iPhone (iOS 16.4+) add the app to the Home Screen first. Optional `RAFIK_VAPID_SUBJECT` (`mailto:` or `https:`) defaults to `PUBLIC_BASE_URL` | |
| `DATABASE_URL` | Supabase Postgres instead of local SQLite | |

<details>
<summary><b>📞 Real phone calls (Twilio)</b></summary>

1. Create a Twilio account and a voice-capable number (on a trial account, verify the numbers you will call).
2. Expose your local server with `ngrok http 8000` and set `PUBLIC_BASE_URL` to its HTTPS address.
3. Add `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN` and `TWILIO_FROM_NUMBER` to `.env`, then restart.
4. In the doctor's dashboard, open **Prescribed plan**, enter the patient's phone number, save, and click **Start a call now** with “Real phone call”.

</details>

<details>
<summary><b>🚀 Deploying (Vercel + Supabase)</b></summary>

`npx vercel --prod` deploys the app as a serverless function (`vercel.json`). Keep secrets in Vercel environment variables (for example `npx vercel env add ELEVENLABS_API_KEY production`), never in files. To keep records across restarts and run scheduled calls every minute, connect Supabase Postgres and `pg_cron` with [docs/SUPABASE_SETUP.md](docs/SUPABASE_SETUP.md). Without an external database, Vercel uses temporary storage that resets on cold starts.

Every push to `main` runs the tests and deploys to production through [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml).

</details>

<details>
<summary><b>🎬 Demo walkthrough</b></summary>

*Before presenting, run `npm run reset` so the demo data is clean.*

**The story:** care that continues between two consultations. The doctor's confirmed plan reaches the patient in plain language, and the patient's week comes back to the doctor as structured evidence.

1. **Doctor's 14-day timeline.** Open Dr. Hela's dashboard for Amira: missed doses, a low glucose reading, a repeated injection site and meals above her carbohydrate target.
2. **Plan completeness guard.** In **Prescribed plan**, delete a dose and save: Rafiq blocks the incomplete plan instead of guessing. (Put it back before continuing.)
3. **Medicine call and site rotation.** In Amira's app, start a **Medicine reminder call** and answer “yes”, then “left belly”. Rafiq logs the site and says to use the right belly next time (`INJ-ROT-01`). *(Optionally show Karim's steroid taper call.)*
4. **Simulated meal check.** Open **Try the sample plate**, correct the bread, and recheck against Amira's 60 g carbohydrate target.
5. **Check-in and companion switch.** Start a **Check-in call** and answer energy, mood and sleep by tapping or speaking. Open the wardrobe button, switch to **Rafika** and hear her greeting.
6. **Safety escalation, the core guardrail.** Start a **Check-in call** and say or type *“I feel shaky and sweaty”*. Rafiq shows the fixed low-blood-sugar script (`SAFE-HYPO-01`) and the `SAMU 190` button, and flags the care team, with no AI-written medical text.
7. **Evidence back to the doctor.** Refresh Dr. Hela's timeline: the new flag is there, with Amira's exact words linked to the conversation.

</details>

## Project structure

```
app/
├── main.py              API routes, role-based access control, pages
├── conversation.py      Call state machine (medicine, check-in, meal calls)
├── safety.py            Safety check before any AI, fixed escalation scripts
├── rules.py             Rule engine
├── rules/               rules.yaml, foods.yaml, derja.yaml, safety_cases.yaml …
├── labs.py, meal.py     Plain-language lab explainer, nutrient meal check
├── summary.py           14-day timeline and visit brief, built by rules
├── voice.py, speech.py  ElevenLabs speech in and out, text prepared for speaking
├── llm.py               Claude / Gemini wrapper with time limits and offline fallback
├── scheduler.py, telephony.py, accounts.py, memory.py, db.py
└── static/              Patient app, doctor dashboard, landing page, 2.5D avatar
design/                  Brand logo and layered avatar source sheets
docs/                    Architecture, medical verification, voice guide, avatar, setup
scripts/                 Launcher, voice and AI checks, avatar build tools
tests/                   pytest backend and safety suite, Node checks for avatar and speech
```

## Documentation

| Document | What's inside |
|---|---|
| 🏗️ **[Architecture](docs/ARCHITECTURE.md)** | Components, data flow, AI boundaries, cost estimates and feature status |
| 🩺 **[Medical verification](docs/MEDICAL_VERIFICATION.md)** | Rule-by-rule clinical citations and open questions for medical reviewers |
| 🗣️ **[Voice and tone](docs/VOICE_AND_TONE.md)** | The companion prompt, text prepared for speech, answer boards, ElevenLabs settings |
| 🎭 **[The 2.5D companion](docs/AVATAR_25D.md)** | How the layered characters are built, their assets and limitations |
| 🗄️ **[Supabase setup](docs/SUPABASE_SETUP.md)** | Postgres schema, environment variables and `pg_cron` scheduling |
| 🧪 **[Test log](docs/TEST_LOG.md)** | Output of the automated test suite |

## Roadmap

**Working today:** voice and tap check-ins in Tunisian Derja, French and English · scheduled medicine calls from a confirmed plan · steroid taper announcements and insulin injection rotation · fixed red-flag safety scripts with clinician flags · lab report explainer · meal checks against prescribed nutrient targets · 14-day clinician timeline and printable visit brief · accounts with doctor–patient linking and audit logs · family sharing the patient controls · the Rafik and Rafika studio · ElevenLabs streaming voice · optional Twilio phone calls.

**Next, before any clinical pilot:**

- [ ] **Care navigation (Track 03 Area A):** a verified directory of nearby healthcare facilities and pharmacies, never inventing availability
- [ ] **Help for relatives:** appointment accompaniment and travel coordination for family caregivers
- [ ] **Regulatory and legal review:** remote follow-up checked against Tunisian Presidential Decree No. 2022-318 (telemedicine) and Law No. 2004-63 (personal data protection)
- [ ] **Clinical sign-off:** every rule, safety script, emergency instruction and clinical phrase reviewed by licensed healthcare professionals
- [ ] **Derja speech benchmark:** transcription accuracy and voice naturalness tested with native Derja speakers of different ages
- [ ] **Modern Standard Arabic:** MSA as its own language option next to Derja, French and English
- [ ] **Tunisian nutrition data:** plate recognition benchmarked on local dishes, estimated values replaced by an official Tunisian food composition table
- [ ] **Phone-call testing:** Twilio calls checked end to end across Tunisian mobile networks
- [ ] **Security hardening:** encryption at rest and a written data retention and deletion policy before any real patient record
- [ ] **More animation:** full gesture poses for every outfit and for Rafika
- [ ] **Self-hosted voice option:** an open-weight local speech engine tested alongside ElevenLabs

## Contributing

Contributions are welcome, especially from Tunisian Derja speakers, accessibility testers and healthcare professionals.

1. Read [CLAUDE.md](CLAUDE.md) and [docs/MEDICAL_VERIFICATION.md](docs/MEDICAL_VERIFICATION.md) for the core guardrails: safety first, voice first (never voice only), privacy by design, and a strict split between AI language tasks and fixed rules.
2. Work on a feature branch and open a pull request (`main` deploys to production).
3. Run `npm test` and add unit and safety tests in proportion to the risk of your change.
4. Use fictional data only. Never commit `.env` files, API keys, real voice recordings or real patient documents.
5. Any change to safety scripts, medication logic, escalation thresholds or clinical wording needs maintainer sign-off and clinical review.

## Acknowledgements

- Built for **HackNHeal 2026**, Track 03 (*Healthcare Access and Care Coordination*), Area B: care continuity and support.
- The Rafik and Rafika artwork was generated for this project with Figma AI from the team's prompts; Rafika's hair was added with FLUX.1 Kontext [dev] (see [design/avatar25d/README.md](design/avatar25d/README.md)) and should get a human design review before public release.
- Clinical rules cite published guidelines, including the ADA Standards of Care 2026 and the EULAR SLE 2023 recommendations, tagged by evidence type (`guideline`, `prescription` or `project assumption`). Citing a source is not clinical validation.
- Technology icons come from [Simple Icons](https://simpleicons.org) (CC0); trademarks belong to their owners.

---

<p align="center">
  <b>Rafiq · رفيق</b><br>
  <sub>Made with care for HackNHeal 2026 · <a href="LICENSE">MIT</a> © 2026 The Rafiq team · all application code written for this project</sub>
</p>
