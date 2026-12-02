# Medical verification table

Status of every medical rule RAFIK applies. "Reviewed by" stays empty until a real clinician, pharmacist or medical student reviews it; the spec asks that domain feedback be genuine, so nothing here is pre-filled.

The red-flag rules, their sources and the safety test cases (`app/rules/safety_cases.yaml`, shared with `tests/test_safety.py`) are also shown and run live on the public `/safety` page.

| Rule ID | What RAFIK does | Source | Status | Checked how | Reviewed by | Correction made |
|---|---|---|---|---|---|---|
| PLAN-CONFIRM-01 | Patient-entered plans are labelled unconfirmed until a clinician confirms | Project | Assumption | Test `test_patient_entered_plan_is_unconfirmed...` | | |
| TAPER-STAGE-01 | Dose of the day is read from the prescribed stage; never computed | Prescription | Prescription | Tests on stage boundaries | | |
| TAPER-NOSTAGE-01 | No stage for today: RAFIK refuses to give a dose and asks to call the doctor | EULAR SLE 2023 (taper under medical supervision) | Guideline | Test on a date after the last stage | | |
| INJ-ROT-01 | Next site follows the clinician's rotation order; same site twice is pointed out | ADA Standards of Care 2026, Section 9 (injection technique, lipohypertrophy) | Guideline, section to cite page | Tests on rotation and repeat | | |
| GLU-HYPO-L1 / L2 | Below 70 mg/dL = level 1, below 54 = level 2 hypoglycaemia; flag and hypo script | ADA 2026, Section 6 | Guideline | Unit tests | | |
| GLU-HIGH-ALERT | Above the clinician's alert level: flag for review | Prescription | Prescription | Unit test | | |
| GLU-UNIT-01 | A reading without a unit is never logged; RAFIK asks for it | Project | Assumption | Test "it was 135" then no unit | | |
| MEAL-CARB-01 | Meal carbohydrates vs prescribed grams per meal (10% tolerance) | Prescription | Prescription; tolerance is an assumption | Unit tests | | |
| MEAL-SODIUM-01 | Meal sodium vs one third of the daily limit | Prescription | Prescription; "one third" is an assumption | Unit tests | | |
| MEAL-PROTEIN-01 | Meal protein vs one third of the daily target | Prescription | Prescription; "one third" is an assumption | Unit tests | | |
| MEAL-QUAL-SUGARDRINK / VEG / REFINED | Quality notes: sweet drinks, no vegetables, two refined starches | ADA 2026, Section 5 (nutrition therapy) | Guideline, section to cite page | Unit tests | | |
| MEAL-NOT-CAL | Never judge a meal on calories alone | ADA 2026 (named in the spec, Track 02 C) | Guideline | Design: no calorie field exists | | |
| MEAL-CONF-01 | Items under 0.6 confidence marked "please check" | Project | Assumption | Unit test | | |
| SAFE-CHEST-01 / STROKE-01 | Fixed emergency script, SAMU 190, flag | SAMU 190 | Number to confirm with a medical contact | 7 phrases tested | | |
| SAFE-HYPO-01 | Fixed hypo script reading the clinician's own hypo instruction, 190 if confused | ADA 2026 Section 6 + prescription | Guideline | 5 phrases tested | | |
| SAFE-SUICIDE-01 | Fixed crisis script, no reassurance, 190, care team alerted | Project | Script wording needs review by a mental-health professional | 5 phrases tested | | |
| SAFE-INSULIN-SKIP-01 | Reads the clinician's missed-dose instruction, no dose advice, flag | Prescription | Prescription | 4 phrases tested | | |
| SAFE-STEROID-STOP-01 | Advises not to stop corticosteroids alone, call the doctor, flag | EULAR SLE 2023 | Guideline | 3 phrases tested | | |

## Food table

`app/rules/foods.yaml`: values marked `USDA` come from USDA FoodData Central's closest item; values marked `EST` (couscous with sauce, lablabi, brik, ojja, mechouia, harissa, makroud, sweet tea, pasta in sauce) are project estimates built from ingredient values plus assumed salt. They must be checked against a Tunisian food composition table (for example the INNTA tables) and a dietitian before real use.

## Open medical questions for the reviewer

1. Is SAMU 190 the right number to give in every script, and should the crisis script add a mental-health line?
2. Is "one third of the daily limit" an acceptable way to judge a single meal for sodium and protein, or should the clinician set per-meal values?
3. Is the 10% tolerance on the carbohydrate target reasonable?
4. Are the Derja phrases in `rules.yaml` the words patients actually use? Which are missing?
5. For insulin, should RAFIK ask about the site on every call or only remind the next site?

## Sources to cite page by page

- American Diabetes Association. Standards of Care in Diabetes 2026. Diabetes Care 49 (Suppl. 1).
- EULAR recommendations for the management of systemic lupus erythematosus, 2023 update.
- IDF Diabetes Atlas, 2025 (prevalence figures used in the pitch).
- FUTURE-AI guideline (BMJ 2025) for trustworthy medical AI (traceability).
- Tunisian Law No. 2004-63 on the protection of personal data; Presidential Decree No. 2022-318 on telemedicine.
