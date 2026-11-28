"""F3 taper stages (look up, never compute) and F4 injection-site rotation."""
from datetime import date, timedelta

from app import rules
from conftest import KARIM, AMIRA, call, say

MED = {"name": "Prednisone", "taper": {"start_date": "2026-01-01", "stages": [
    {"days": 7, "dose": 20, "unit": "mg"}, {"days": 7, "dose": 15, "unit": "mg"}]}}


def test_taper_lookup():
    assert rules.taper_stage(MED, date(2026, 1, 1))["dose"] == 20
    s = rules.taper_stage(MED, date(2026, 1, 8))
    assert s["dose"] == 15 and s["stage_number"] == 2 and s["is_first_day"]
    assert rules.taper_stage(MED, date(2026, 1, 14))["day_in_stage"] == 7


def test_no_stage_after_end_or_before_start():
    assert not rules.taper_stage(MED, date(2026, 1, 15))["found"]
    assert not rules.taper_stage(MED, date(2025, 12, 31))["found"]
    assert rules.taper_stage(MED, date(2026, 1, 15))["rule_ids"] == ["TAPER-NOSTAGE-01"]


def test_stage_change_call_names_new_and_previous_dose(client):
    _, first = call(client, "pat_karim", KARIM, "pill", med_ids=["prednisone"], slot="08:00")
    text = " ".join(first["say"])
    assert "15 mg" in text and "stage 2 of 5" in text and "it was 20 mg" in text


def test_call_on_day_without_stage_refuses_dose_and_flags(client):
    far = (date.today() + timedelta(days=200)).isoformat()
    _, first = call(client, "pat_karim", KARIM, "pill", med_ids=["prednisone"], slot="08:00", date=far)
    text = " ".join(first["say"])
    assert "can't tell you the dose" in text and " mg" not in text.split("dose")[0][-10:]
    flags = client.get("/api/patients/pat_karim/events?kind=flag", headers=KARIM).json()
    assert any("TAPER-NOSTAGE-01" in f["rule_ids"] for f in flags)


def test_rotation_order():
    sites = ["abdomen left", "abdomen right", "thigh left", "thigh right"]
    assert rules.next_injection_site(sites, "thigh right")["next"] == "abdomen left"
    assert rules.next_injection_site(sites, None)["next"] == "abdomen left"


def test_site_matching_synonyms():
    sites = ["abdomen left", "abdomen right", "thigh left", "thigh right"]
    assert rules.match_site("in my left belly", sites) == "abdomen left"
    assert rules.match_site("cuisse droite", sites) == "thigh right"
    assert rules.match_site("on my arm", sites) is None


def test_insulin_call_logs_site_and_warns_on_repeat(client):
    cid, _ = call(client, "pat_amira", AMIRA, "pill", med_ids=["glargine"], slot="21:00")
    say(client, cid, AMIRA, "yes")
    r = say(client, cid, AMIRA, "thigh left")
    assert "next time use thigh right" in r["say"][0]
    cid, _ = call(client, "pat_amira", AMIRA, "pill", med_ids=["glargine"], slot="21:00")
    say(client, cid, AMIRA, "yes I did")
    r = say(client, cid, AMIRA, "left thigh again")
    assert "last time too" in r["say"][0]
    inj = client.get("/api/patients/pat_amira/events?kind=injection&days=1", headers=AMIRA).json()
    assert inj[-1]["data"]["same_as_last"] is True and inj[-1]["rule_ids"] == ["INJ-ROT-01"]
