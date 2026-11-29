"""F6 meal check, F9 traceability, F10 summary, and access control (Law 2004-63)."""
from app import rules
from conftest import CLIN, KARIM, AMIRA


def test_meal_totals_come_from_the_food_table():
    items = [{"food_id": "couscous_dish", "grams": 100}, {"food_id": "bread_baguette", "grams": 100}]
    totals, _ = rules.meal_totals(items)
    f = rules.foods()["foods"]
    assert totals["carbs_g"] == round(f["couscous_dish"]["carbs_g"] + f["bread_baguette"]["carbs_g"], 1)


def test_targets_are_the_patients_own():
    items = [{"food_id": "fish", "grams": 150}, {"food_id": "salad_fresh", "grams": 150}]
    ev = rules.evaluate_meal(items, {"diet": {"carbs_g_per_meal": 45, "sodium_mg_per_day": 1500}})
    carb = next(f for f in ev["findings"] if f["rule_id"] == "MEAL-CARB-01")
    assert carb["level"] == "ok" and "45 g" in carb["message"]
    assert not any(f["rule_id"] == "MEAL-QUAL-VEG" for f in ev["findings"])


def test_every_finding_has_a_known_rule():
    idx = rules.rule_index()
    ev = rules.evaluate_meal([{"food_id": "soda"}, {"food_id": "pasta"}, {"food_id": "rice_white", "confidence": 0.3}],
                             {"diet": {"carbs_g_per_meal": 60, "sodium_mg_per_day": 2300, "protein_g_per_day": 70}})
    assert ev["findings"] and all(f["rule_id"] in idx for f in ev["findings"])
    assert any(f["rule_id"] == "MEAL-CONF-01" for f in ev["findings"])


def test_photo_then_patient_correction(client):
    m = client.post("/api/patients/pat_amira/meals", data={"demo": "1"}, headers=AMIRA).json()
    assert m["simulated"] and m["detected"][1]["confidence"] < 0.6
    fixed = [{"food_id": "couscous_dish", "grams": 250}, {"food_id": "salad_fresh", "grams": 150}, {"food_id": "water", "grams": 250}]
    r = client.put(f"/api/patients/pat_amira/meals/{m['event_id']}", json={"items": fixed}, headers=AMIRA).json()
    assert r["corrected"] and r["totals"]["carbs_g"] < m["totals"]["carbs_g"]
    assert not any(f["rule_id"] in ("MEAL-CONF-01", "MEAL-QUAL-SUGARDRINK") for f in r["findings"])
    assert r["detected"] == m["detected"]   # the original detection is kept for audit


def test_patient_cannot_read_another_patient(client):
    assert client.get("/api/patients/pat_karim", headers=AMIRA).status_code == 403
    assert client.get("/api/patients/pat_karim/summary", headers=AMIRA).status_code == 403
    assert client.get("/api/patients", headers=AMIRA).status_code == 403
    assert client.get("/api/patients/pat_karim", headers={"X-Rafik-Token": "nope"}).status_code == 401


def test_access_is_audited(client):
    client.get("/api/patients/pat_karim/summary", headers=CLIN)
    log = client.get("/api/patients/pat_karim/audit", headers=CLIN).json()
    assert any(r["action"] == "view_summary" and r["actor"] == "clinician:clin_demo" for r in log)
    # patients may see who read their own record, never someone else's
    assert client.get("/api/patients/pat_karim/audit", headers=KARIM).status_code == 200
    assert client.get("/api/patients/pat_karim/audit", headers=AMIRA).status_code == 403


def test_summary_highlights_are_traceable(client):
    s = client.get("/api/patients/pat_amira/summary", headers=CLIN).json()
    assert s["data_note"]["simulated_events"] > 0
    assert any("below 70 mg/dL" in h for h in s["highlights"])
    assert any("injection site" in h for h in s["highlights"])
    assert all(f["rule_ids"] for f in s["flags"])


def test_rules_file_sources_exist():
    r = rules.rules()
    for item in rules.rule_index().values():
        assert item["source"] in r["sources"], item["id"]
