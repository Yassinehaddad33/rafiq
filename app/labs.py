"""Lab report explainer (patient-facing).

Claude vision only reads analyte names, values and units off the photo. The
explanation is a fixed template comparing the value with the clinician's own
target, with a rule ID. RAFIK never says what a value means for treatment and
never reassures: it points to the doctor.
"""
from __future__ import annotations

import base64
import re

from . import config, db, llm

SCHEMA = {
    "type": "object",
    "properties": {
        "report_date": {"type": ["string", "null"]},
        "values": {"type": "array", "items": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "value": {"type": "number"}, "unit": {"type": "string"},
                           "reference_range": {"type": ["string", "null"]}},
            "required": ["name", "value", "unit", "reference_range"], "additionalProperties": False}},
    },
    "required": ["report_date", "values"],
    "additionalProperties": False,
}
PROMPT = ("Read this laboratory report. List every test result exactly as printed: name, numeric value, unit, and the "
          "printed reference range if any. Do not interpret or comment. If the photo is not a lab report, return an empty list.")

SIMULATED = {"report_date": None, "values": [
    {"name": "HbA1c", "value": 7.8, "unit": "%", "reference_range": "4.0 - 6.0"},
    {"name": "Fasting glucose", "value": 1.52, "unit": "g/L", "reference_range": "0.70 - 1.10"},
    {"name": "Creatinine", "value": 9.1, "unit": "mg/L", "reference_range": "6 - 12"},
]}


def _kind(name: str) -> str | None:
    n = name.lower()
    if re.search(r"hba1c|a1c|h(e|é)moglobine glyqu|glycated|glycosylated", n):
        return "hba1c"
    if re.search(r"glyc(e|é)mie|glucose|glyc", n):
        return "fpg"
    return None


def _to_mg_dl(value: float, unit: str) -> float | None:
    u = unit.lower().replace(" ", "")
    if u in ("mg/dl",):
        return value
    if u in ("g/l",):
        return value * 100
    if u.startswith("mmol"):
        return value * 18
    return None


def explain(values: list[dict], plan: dict, lang: str = "en") -> list[dict]:
    t = plan.get("targets") or {}
    doctor = plan.get("prescriber") or "your doctor"
    out = []
    for v in values:
        k = _kind(v["name"])
        item = {**v, "kind": k, "rule_ids": [], "level": "info"}
        if k == "hba1c" and "%" in v["unit"]:
            target = t.get("hba1c_percent")
            what = "HbA1c reflects your average blood sugar over about the last 3 months."
            if target:
                above = v["value"] > target
                item["level"] = "above" if above else "within"
                item["text"] = (f"{what} Yours is {v['value']}%. The target {doctor} set for you is below {target}%, "
                                f"so this value is {'above' if above else 'within'} your target.")
            else:
                item["text"] = f"{what} Yours is {v['value']}%. Your doctor has not set a personal target in RAFIK yet."
            item["rule_ids"] = ["LAB-HBA1C-01"]
        elif k == "fpg":
            mg = _to_mg_dl(v["value"], v["unit"])
            rng = t.get("fasting_mg_dl")
            if mg is not None and rng:
                lo, hi = rng
                item["level"] = "above" if mg > hi else "below" if mg < lo else "within"
                item["text"] = (f"Fasting blood sugar: {v['value']} {v['unit']} (about {round(mg)} mg/dL). Your doctor's range "
                                f"before meals is {lo} to {hi} mg/dL, so this value is {item['level'] if item['level'] != 'within' else 'within'} that range.")
            else:
                item["text"] = f"Fasting blood sugar: {v['value']} {v['unit']}. Your doctor has not set a range in RAFIK."
            item["rule_ids"] = ["LAB-FPG-01"]
        else:
            item["text"] = f"{v['name']}: {v['value']} {v['unit']}. RAFIK doesn't explain this test; ask {doctor} about it."
            item["rule_ids"] = ["LAB-OTHER-01"]
        out.append(item)
    return out


def analyze(patient: dict, image: bytes | None, media_type: str = "image/jpeg") -> dict:
    data, simulated = None, True
    if image and llm.available():
        data = llm.structured(PROMPT, [llm.image_block(base64.standard_b64encode(image).decode(), media_type),
                                       {"type": "text", "text": "Extract the results."}], SCHEMA, max_tokens=2000, effort="medium")
        simulated = data is None
    if data is None:
        data = SIMULATED
    items = explain(data["values"], patient.get("plan") or {}, patient.get("language") or "en")
    doctor = (patient.get("plan") or {}).get("prescriber") or "your doctor"
    closing = (f"Only {doctor} can say what these results mean for your treatment. I've added this report to the notes "
               f"for your next visit so you can talk about it together.")
    db.add_event(patient["id"], "note", {"kind": "lab_report", "text": "Lab report uploaded: " +
                                         ", ".join(f"{i['name']} {i['value']} {i['unit']}" for i in items),
                                         "values": items, "simulated": simulated}, source="app", simulated=simulated)
    return {"items": items, "closing": closing, "simulated": simulated,
            "model": None if simulated else (llm.LAST_MODEL_USED or config.RAFIK_MODEL)}
