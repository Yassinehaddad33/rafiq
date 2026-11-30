# RAFIK architecture

> **Update (accounts):** patients and doctors now sign up with email and password (`app/accounts.py`,
> scrypt hashes). A patient links to a doctor by typing the doctor's 6-letter code; a doctor can read a patient's
> record, daily bilan and conversations only while linked (`care_links`), and either side can unlink. Storage is
> Supabase Postgres when `DATABASE_URL` is set (SQLite otherwise), and Supabase pg_cron calls `/api/cron/tick`
> every minute for the scheduled calls. The shared dashboard (`/dashboard`) is the same page for both roles,
> read-only for the patient. Setup: `docs/SUPABASE_SETUP.md`. The rest of this document predates that change
> (for example, the default AI provider is Gemini when no Claude key is set).

RAFIK is a voice-first progressive web app that supports elderly patients as they navigate illness and recovery (HackNHeal 2026, Track 03). It offers daily companionship and non-clinical emotional support inside fixed safety boundaries, calls the patient at their medicine times, reminds them of upcoming doctor visits, checks in a few times a day, explains uploaded medical reports aloud in plain language, analyses meal photos against the patient's own prescribed targets, escalates alarming answers with fixed safety scripts, and turns everything into a 14-day timeline for the clinician.

**Design rule:** the language model handles language (understanding speech, a warm sentence, small talk, naming foods in a photo). It never decides anything medical. Doses, taper stages, meal verdicts, glucose levels and safety scripts all come from the clinician's plan and a versioned rule file, and every output carries the ID of the rule that produced it.

## 1. Components

```mermaid
flowchart LR
  subgraph Patient
    PA[Patient web app<br/>call screen, meal scan, glucose]
    PH[Patient phone]
  end
  subgraph Clinician
    CD[Clinician dashboard<br/>plan entry, timeline, transcripts, audit]
  end
  subgraph Backend[FastAPI backend]
    API[REST API + access control]
    SCH[Scheduler<br/>plan times, varied check-ins, call-backs]
    ENG[Call engine<br/>state machine per call]
    SAF[Safety check<br/>phrase rules + AI screen]
    RUL[Rule engine<br/>rules.yaml, foods.yaml]
    MEAL[Meal analysis]
    SUM[Doctor summary]
    TEL[Twilio webhooks]
    DB[(SQLite<br/>patients, calls, events, audit)]
  end
  CL[Claude API<br/>claude-opus-5-5]
  TW[Twilio Programmable Voice]

  PA <--> API
  CD <--> API
  API --> ENG & MEAL & SUM
  SCH --> ENG
  ENG --> SAF --> RUL
  ENG --> RUL
  MEAL --> RUL
  SAF -.optional.-> CL
  ENG -.understanding, warm sentence.-> CL
  MEAL -.vision.-> CL
  SCH --> TW <--> PH
  TW <--> TEL --> ENG
  ENG & MEAL & SUM & API --> DB
```

| Component | File | Role |
|---|---|---|
| API and pages | `app/main.py` | REST endpoints, token-based roles (patient, clinician), audit log of every record access |
| Call engine | `app/conversation.py` | One state machine for pill, check-in and lunch calls; shared by the web call screen and phone calls |
| Safety check | `app/safety.py` | Runs on every patient utterance before anything else; phrase rules in English, French and Derja, plus an optional Claude classifier for paraphrases |
| Rule engine | `app/rules.py`, `app/rules/rules.yaml`, `app/rules/foods.yaml` | Plan validation, taper lookup, injection rotation, glucose levels, meal evaluation; every rule has an ID, a source and a status |
| Meal analysis | `app/meal.py` | Claude vision names foods and grams with confidence; numbers come from the food table; patient correction stored next to the original |
| Report explainer | `app/labs.py` | Reads the values and units off an uploaded report, compares them with the clinician's own target, explains in plain words, and never interprets them for treatment |
| Scheduler | `app/scheduler.py` | Fires calls within 2 minutes of plan times, check-ins at a different time each day inside clinician windows, one call-back after "later", marks unanswered calls |
| Telephony | `app/telephony.py` | Twilio outbound calls; `<Say>` for RAFIK's voice, `<Gather input="speech">` for the patient's answer; signature validation |
| Doctor summary | `app/summary.py` | Deterministic 14-day timeline: adherence grid, symptom trends, glucose, meals, flags, questions for the doctor |
| Claude wrapper | `app/llm.py` | Official Anthropic SDK; structured outputs (JSON schema); server-side refusal fallbacks; returns `None` on any failure so callers use the offline path |
| Conversation memory | `app/memory.py` | One post-call extraction pass stores small non-clinical facts (family, routines, preferences) with the patient's quote, confidence and provenance; only confirmed memories reach the prompt |
| Demo data | `app/seed.py` | Two fictional personas and a synthetic 14-day history, stored with `simulated=1` |
| Front end | `app/static/` | Plain HTML/JS, no build step. Patient app, clinician dashboard, animated face (`face.js`), SVG charts (`charts.js`) |

## 2. Call flow

```mermaid
sequenceDiagram
  participant S as Scheduler
  participant T as Twilio / web call screen
  participant P as Patient
  participant E as Call engine
  participant G as Safety check
  participant R as Rule engine
  participant C as Claude
  S->>E: plan time reached (pill 21:00)
  E->>R: dose for today (taper lookup, never computed)
  E->>T: "It's 21:00, time for your insulin glargine: 14 units, as Dr. X prescribed. Have you taken it?"
  T->>P: rings, speaks
  P->>T: "Yes, in my left belly"
  T->>E: transcript
  E->>G: check utterance FIRST
  alt alarming (chest pain, hypo signs, suicidal thoughts, skipped insulin, stopping steroids)
    G->>E: rule ID + fixed script
    E->>T: script word for word (+ SAMU 190 when urgent), flag for clinician
  else normal
    E->>C: classify / extract (JSON schema)  [offline: keyword rules]
    E->>R: next injection site from rotation
    E->>T: "Noted abdomen left. Next time use abdomen right."
  end
  E->>E: log events with rule IDs
```

Call types and steps:

| Call | Steps | Events written |
|---|---|---|
| Pill (F2, F3, F4) | announce each due medicine with dose from the plan (taper stage and "new stage today" when relevant), ask taken / not taken / later; insulin: ask site, give next site | `dose`, `injection`, `flag` |
| Check-in (F5, F7) | open question, Claude extracts 0-10 scores and a question for the doctor; missing scores asked one by one; "tell me about your day"; glucose reading with unit (asked again if missing, never logged without it) | `symptom`, `glucose`, `note`, `flag` |
| Lunch (F6) | "What are you planning to eat?", foods mapped to the food table, compared with the prescribed targets, invite to scan the plate | `meal` |
| End | "Anything else?", up to 3 turns of bounded small talk; health questions are noted for the doctor | `note` |

The web call screen speaks RAFIK's reply one sentence at a time (browser speech synthesis), so RAFIK starts talking as soon as the first sentence arrives, then listens again automatically (browser speech recognition, with typing as fallback). Over the phone the same sentences go into one TwiML response.

## 3. Where AI is used, and how it is bounded

| AI task | Input | Output | Bound |
|---|---|---|---|
| Understanding answers | patient utterance | `taken / not_taken / later / unclear`; check-in scores 0-10, summary, question for doctor (JSON schema) | Keyword rules run first; out-of-range numbers dropped; offline fallback |
| Food naming (speech and photo) | utterance or photo + food catalogue | `food_id`, label, grams, confidence (JSON schema) | IDs must exist in `foods.yaml`; nutrient numbers come from the table; items below 0.6 confidence marked "please check"; patient corrects |
| Safety screen | utterance + last turns | one of 6 safety categories or none | Can only **add** an escalation; phrase rules already fire without it; script text is fixed |
| Warm sentence / small talk | conversation | 1-2 spoken sentences | System prompt forbids medical content; output filter replaces any sentence mentioning doses, medicines, diagnoses, "don't worry"-style reassurance |

Model: `claude-opus-5-5` (set `RAFIK_MODEL` to change), low effort for conversation, medium for vision, structured outputs for every extraction, server-side refusal fallbacks enabled. The model actually used is stored with extracted data (`extracted_by`). Without an API key RAFIK runs in **offline mode**: same rules, keyword understanding, simulated meal detection labelled as such.

## 4. Data model

SQLite (`data/rafik.db`), five tables:

- `patients`: profile, `plan_json`, `plan_status` (`unconfirmed` / `confirmed`), `confirmed_by`, `consent_at`, access token, `fictional` flag.
- `clinicians`: name and access token.
- `calls`: kind, channel (`web` / `phone`), status, context (date, slot, medicines), state, full transcript.
- `events`: the timeline. `kind` in `dose, injection, symptom, glucose, meal, flag, note, call, memory`; `data_json`; `rule_ids`; `source` (`call:<id>`, `app`, `seed`); `simulated`.
- `audit`: who read or changed which record, when.

Plan JSON (validated by `rules.validate_plan`, incomplete plans rejected with the list of missing fields):

```json
{
  "conditions": ["t2d"], "prescriber": "Dr. ...",
  "medications": [{"id": "glargine", "name": "Insulin glargine", "dose": 14, "unit": "units", "times": ["21:00"],
                   "is_insulin": true, "injection_sites": ["abdomen left", "abdomen right", "thigh left", "thigh right"],
                   "missed_dose_instruction": "..."},
                  {"id": "prednisone", "name": "Prednisone", "times": ["08:00"], "missed_dose_instruction": "...",
                   "taper": {"start_date": "2026-11-21", "stages": [{"days": 7, "dose": 20, "unit": "mg"}]}}],
  "diet": {"carbs_g_per_meal": 60, "sodium_mg_per_day": 2300, "protein_g_per_day": 70},
  "glucose": {"monitoring": true, "high_alert_mg_dl": 300, "hypo_action": "..."},
  "schedule": {"lunch_time": "12:30", "checkin_windows": [["10:00", "11:30"], ["17:00", "19:00"]]}
}
```

## 5. Rules, sources and versions

`app/rules/rules.yaml` (version `2026.11.28-1`) holds every safety phrase, script, glucose threshold, meal rule, taper and rotation rule. Each rule has `id`, `source` and `status`:

- `guideline`: from a named guideline (ADA Standards of Care 2026 sections 5, 6, 9; EULAR SLE 2023).
- `prescription`: the value comes from the clinician's plan (targets, doses, missed-dose and hypo instructions).
- `assumption`: project choice awaiting medical review (e.g. confidence threshold 0.6, sodium per meal = daily limit / 3).

`app/rules/foods.yaml` (version `2026.11.28-1`): 33 foods including Tunisian dishes, per 100 g, with provenance `USDA` (FoodData Central) or `EST` (project estimate for home-cooked dishes, to be checked against a Tunisian food composition table).

The app shows rule IDs as "why?" chips; clicking one shows the rule text and source (`GET /api/rules`). The summary and meal results record the rule-file and food-table versions.

## 6. Confidentiality and access (Law No. 2004-63)

- Demo uses fictional patients only; seeded history is flagged `simulated` everywhere it appears.
- Consent screen before any call; no calls without consent (scheduler and API both check); patient can withdraw.
- Role-based access: a patient token sees only that patient; clinician tokens see their patients; `401`/`403` otherwise (tested).
- Every record read and change is written to the audit log, visible to the clinician.
- Data is stored on the RAFIK server; only the current utterance or photo is sent to the Claude API for processing; no names are sent in extraction prompts except the first name used for the warm sentence.
- Not production-ready: demo tokens instead of real authentication, no encryption at rest, no hosting agreement. See limitations.

## 7. Code organisation

```
app/
  main.py           API, access control, pages
  conversation.py   call engine, templates (en, fr), output filter
  safety.py         safety check and scripts
  rules.py          rule engine
  rules/rules.yaml  versioned rule file with sources
  rules/foods.yaml  nutrient table with provenance
  meal.py           photo analysis and correction
  scheduler.py      automatic calls
  telephony.py      Twilio webhooks
  summary.py        doctor timeline
  llm.py            Claude wrapper
  seed.py           fictional personas and synthetic history
  db.py, config.py
  static/           patient.html, clinician.html, index.html, *.js, app.css
tests/              89 automated tests (see docs/TEST_LOG.md)
docs/               this file, medical verification, test log
```

## 8. Costs (estimates, to verify)

| Item | Assumption | Estimate per patient per month |
|---|---|---|
| Claude, calls | ~5 calls a day x ~4 requests x ~1,500 input + 200 output tokens, Opus 5.5 at $4 / $20 per million | about $0.04 per call, about **$6** a month |
| Claude, meal photos | 1 photo a day, ~2,500 input + 400 output tokens | about **$0.5** |
| Twilio voice | ~5 calls x ~1.5 min a day; outbound per-minute rate to Tunisian mobiles from Twilio's pricing page (not yet checked) | 225 min x rate |
| Hosting | one small VM + SQLite (or Postgres) serves hundreds of patients | a few dollars shared |

Ways to cut cost, to be measured before use: a smaller model for extraction (`RAFIK_MODEL=claude-haiku-5-5` is roughly 40x cheaper per token), prompt caching of the fixed system prompts, local telephony (a Tunisian SIP provider) instead of international calling.

## 9. Scalability and reliability

- The scheduler is a single in-process loop with a unique trigger key per patient, day and slot, so a restart never double-calls. For many patients: move it to a worker with a job queue, and SQLite to PostgreSQL.
- Every AI call has a timeout and falls back to rule-based behaviour, so a Claude outage degrades understanding but never safety (phrase rules and scripts are local).
- Twilio failures fall back to the in-app call screen.
- Unmeasured assumptions: speech recognition accuracy in Derja over the phone, Twilio delivery to Tunisian numbers, food recognition accuracy on Tunisian dishes.

## 10. Feature status (for Annex B)

| # | Function | Status | Evidence |
|---|---|---|---|
| F1 | Clinician plan entry, patient drafts "unconfirmed", incomplete plan rejected | Met | `tests/test_plan.py` |
| F2 | Scheduled pill calls, dose word for word, taken / not taken / later / no answer logged | Met | `tests/test_calls.py` |
| F3 | Taper stage named from the plan, new-stage notice, no stage = refuse and flag | Met | `tests/test_taper_injection.py` |
| F4 | Injection-site rotation and same-site warning | Met (simulated history) | `tests/test_taper_injection.py` |
| F5 | Check-in speech into 0-10 scores and notes | Met offline; Claude extraction partial (needs accuracy test on 10 scripted answers with a key) | `tests/test_calls.py`, `tests/test_llm_path.py` |
| F6 | Meal photo with confidence, patient correction, comparison with prescribed targets | Partial: rule side met; recognition accuracy on Tunisian dishes not yet measured | `tests/test_meal_access_summary.py` |
| F7 | Glucose reading with unit and context, never logged without unit | Met | `tests/test_calls.py` |
| F8 | Safety escalation, 24 phrases in en/fr/Derja, no reassurance | Met (100% of the 24 test phrases) | `tests/test_safety.py` |
| F9 | Every output traceable to a rule ID and source | Met | `tests/test_meal_access_summary.py` |
| F10 | 14-day doctor timeline, print to PDF | Met | dashboard, `tests/test_meal_access_summary.py` |
| F11 | Real phone calls | Implemented, simulated in tests; needs Twilio account and number | `tests/test_twilio.py` |
| F12 | 14-day history | Simulated, labelled | `app/seed.py` |
| F13 | Clinical validation | Unmet, out of scope | |

## 11. Known limitations

- Phrase rules over-escalate negated sentences ("no chest pain") when the AI screen is off; this is deliberate (a false alarm is safer than a miss) but adds noise for the clinician.
- Derja is covered with Latin-script spellings only; Arabic-script Derja and real speech-recognition output in Derja are untested.
- Nutrient values for home-cooked Tunisian dishes are estimates (`EST`) pending a Tunisian food composition source.
- Emergency number (SAMU 190) and all scripts need review by a medical contact before any real use.
- The browser speech features depend on the browser (best in Chrome); typing always works.
- Conversation memory is extracted only when a call ends through hang-up or the Twilio status callback. A call abandoned without either can miss that pass. Memories expire after 180 days, and clinical content is rejected by a category whitelist and a vocabulary guard rather than by prompt alone.

## Rafik's look (customization studio)

The "Customize" button on the home screen opens a studio (`app/static/studio.js`, `studio.css`) where the patient picks Rafik's clothes, chechia, glasses, beard, hair colour and gentle face shape. It is appearance only: nothing reaches the conversation, the plan or the safety rules.

- **Layers.** `scripts/build_rafik_look.py` paints the outfits, beards, chechia and glasses as 1035x1024 layers (`app/static/img/look/`) that line up with the talk-screen picture and its blink and mouth overlays. Clothes are painted in neutral grey and tinted in the browser.
- **Composition.** `app/static/rafik-look.js` composes the picture in a canvas, writes it into the talk stage (so `avatar-motion.js` keeps doing float, sway, blink and letter-timed lip sync), and reuses it for the home picture, call screen and chat avatars.
- **2.5D face shaping.** Eyes, nose, face and head are changed with one smooth warp applied identically to the picture and every overlay, so lids and mouths stay aligned. Steps are limited to -2..+2.
- **Painted looks.** `scripts/build_rafik_pics.py` cuts the owner's Gemini picture grids into 37 single looks (`app/static/img/pics/`): outfits, headwear, glasses, combined looks, beards, hair and 7 expressions. Each is lined up on the same face position and size, its plain background replaced by one cream, and its edges faded into a soft portrait vignette, plus small tile thumbnails. A painted look is a still portrait: the talk stage gets the `still` class, which hides the eye and mouth overlays, so it keeps the float and speaking motion but does not blink or move its lips. Only the original Rafik does. The choice is stored as `pic` (an id from the list; the browser ignores unknown ids and the server only accepts `^[a-z][a-z-]{0,39}$`). The chechia, glasses and face-shape controls from the drawn layers are switched off in `RafikLook.clean`.
- **Storage.** `GET/PUT /api/patients/{pid}/look` keeps the choice per patient in the `meta` table (key `look:<pid>`, validated JSON, no schema change). Only the patient can change it; a linked clinician can read it. The browser also caches it in `localStorage` for a fast first paint.
