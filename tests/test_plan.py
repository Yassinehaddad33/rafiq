"""F1 clinician plan entry, PLAN-CONFIRM-01, and the incomplete-plan case."""
import copy

from app import rules, seed
from conftest import CLIN, AMIRA


def test_demo_plans_are_complete():
    from datetime import date
    assert rules.validate_plan(seed.amira_plan()) == []
    assert rules.validate_plan(seed.karim_plan(date.today())) == []


def test_missing_dose_is_rejected():
    plan = seed.amira_plan()
    del plan["medications"][0]["dose"]
    errs = rules.validate_plan(plan)
    assert any("medications[0].dose" in e for e in errs)


def test_insulin_needs_rotation_and_t2d_needs_targets():
    plan = seed.amira_plan()
    plan["medications"][1]["injection_sites"] = ["abdomen left"]
    plan["diet"].pop("carbs_g_per_meal")
    plan["glucose"].pop("hypo_action")
    errs = " ".join(rules.validate_plan(plan))
    assert "injection_sites" in errs and "carbs_g_per_meal" in errs and "hypo_action" in errs


def test_unsupported_condition_and_bad_time():
    plan = seed.amira_plan()
    plan["conditions"] = ["asthma"]
    plan["medications"][0]["times"] = ["8h"]
    errs = " ".join(rules.validate_plan(plan))
    assert "asthma" in errs and "HH:MM" in errs


def test_api_rejects_incomplete_plan_and_keeps_old_one(client):
    plan = seed.amira_plan()
    plan["medications"][0]["missed_dose_instruction"] = ""
    r = client.put("/api/patients/pat_amira/plan", json={"plan": plan}, headers=CLIN)
    assert r.status_code == 422
    assert any("missed_dose_instruction" in e for e in r.json()["detail"]["errors"])
    p = client.get("/api/patients/pat_amira", headers=CLIN).json()
    assert p["plan"]["medications"][0]["missed_dose_instruction"]


def test_patient_entered_plan_is_unconfirmed_until_clinician_confirms(client):
    plan = copy.deepcopy(seed.amira_plan())
    r = client.put("/api/patients/pat_amira/plan", json={"plan": plan}, headers=AMIRA)
    assert r.json()["plan_status"] == "unconfirmed"
    cid = client.post("/api/patients/pat_amira/calls", json={"kind": "pill", "med_ids": ["metformin"], "slot": "08:00"}, headers=AMIRA).json()["id"]
    first = client.post(f"/api/calls/{cid}/answer", headers=AMIRA).json()["say"]
    assert any("hasn't confirmed" in s for s in first)
    r = client.post("/api/patients/pat_amira/plan/confirm", headers=CLIN)
    assert r.json()["plan_status"] == "confirmed" and r.json()["confirmed_by"]
