"""Lab report explainer (patient-facing).

Claude vision only reads analyte names, values and units off the photo or PDF. The
explanation is a fixed template comparing the value with the clinician's own
target, with a rule ID. RAFIK never says what a value means for treatment and
never reassures: it points to the doctor.
"""
from __future__ import annotations

import base64
import math
import re

from fastapi import HTTPException

from . import config, db, llm

SCHEMA = {
    "type": "object",
    "properties": {
        "report_date": {"type": ["string", "null"]},
        "laboratory": {"type": ["string", "null"]},
        "patient_name": {"type": ["string", "null"]},
        "values": {"type": "array", "items": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "value": {"type": "number"}, "value_text": {"type": "string"}, "unit": {"type": "string"},
                           "reference_range": {"type": ["string", "null"]},
                           "status": {"type": ["string", "null"]},
                           "comment": {"type": ["string", "null"]}},
            "required": ["name", "value", "value_text", "unit", "reference_range", "status", "comment"], "additionalProperties": False}},
    },
    "required": ["report_date", "values"],
    "additionalProperties": False,
}
PROMPT = ("Transcribe this laboratory report completely. Return every result row on every page, preserving the exact test name, "
          "numeric value, exact printed value text, unit, printed reference range, and any printed high/low/normal status or comment. "
          "The value_text field must copy the result cell exactly, including signs, prefixes, commas, and parenthetical values; "
          "do not simplify it. Also capture the "
          "report date, laboratory name, and patient name when printed. Do not omit rows, combine tests, convert units, infer "
          "missing values, or add clinical interpretation. Copy only text visible in the document. If any result is unreadable, "
          "or the document is not a lab report, return an empty values list instead of guessing.")

SIMULATED = {"report_date": None, "laboratory": None, "patient_name": None, "values": [
    {"name": "HbA1c", "value": 7.8, "unit": "%", "reference_range": "4.0 - 6.0", "status": None, "comment": None},
    {"name": "Fasting glucose", "value": 1.52, "unit": "g/L", "reference_range": "0.70 - 1.10", "status": None, "comment": None},
    {"name": "Creatinine", "value": 9.1, "unit": "mg/L", "reference_range": "6 - 12", "status": None, "comment": None},
]}


def _kind(name: str) -> str | None:
    n = name.lower()
    if re.search(r"hba1c|a1c|h(e|é)moglobine glyqu|glycated|glycosylated", n):
        return "hba1c"
    if re.search(r"fasting glucose|glucose, fasting|fasting \(plasma\)|glyc(e|é)mie à jeun", n):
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


LAB_T = {
    "en": {"hba1c_what": "HbA1c reflects your average blood sugar over about the last 3 months.",
           "hba1c_target": "{what} Yours is {value}%. The target {doctor} set for you is below {target}%, so this value is {verdict} your target.",
           "hba1c_none": "{what} Yours is {value}%. Your doctor has not set a personal target in RAFIK yet.",
           "fpg": "Fasting blood sugar: {value} {unit} (about {mg} mg/dL). Your doctor's range before meals is {lo} to {hi} mg/dL, so this value is {verdict} that range.",
           "fpg_none": "Fasting blood sugar: {value} {unit}. Your doctor has not set a range in RAFIK.",
           "other": "{name}: {value} {unit}. RAFIK doesn't explain this test; ask {doctor} about it.",
           "above": "above", "below": "below", "within": "within", "doctor": "your doctor",
           "closing": "Only {doctor} can say what these results mean for your treatment. I've added this report to the notes "
                      "for your next visit so you can talk about it together."},
    # Derja (Arabic script): same values, rule IDs and verdicts. Needs native-speaker and clinical review.
    "ar": {"hba1c_what": "الـ HbA1c يورّي المعدّل متاع السكر في الدم في الثلاثة شهور اللي فاتو تقريب.",
           "hba1c_target": "{what} متاعك {value}%. الهدف اللي حطّهولك {doctor} هو تحت {target}%، ماللا القيمة هاذي {verdict} الهدف متاعك.",
           "hba1c_none": "{what} متاعك {value}%. الطبيب متاعك مازال ما حطّش هدف شخصي في رفيق.",
           "fpg": "السكر على الريق: {value} {unit} (تقريب {mg} mg/dL). الحدود اللي حطّها الطبيب متاعك قبل الماكلة من {lo} لـ {hi} mg/dL، ماللا القيمة هاذي {verdict} الحدود هاذي.",
           "fpg_none": "السكر على الريق: {value} {unit}. الطبيب متاعك ما حطّش حدود في رفيق.",
           "other": "{name}: {value} {unit}. رفيق ما يفسّرش التحليل هذا؛ اسأل عليه {doctor}.",
           "above": "فوق", "below": "تحت", "within": "في حدود", "doctor": "الطبيب متاعك",
           "closing": "كان {doctor} برك اللي ينجم يقول شنوّة معنى النتايج هاذي للعلاج متاعك. زدت التحليل هذا في الملاحظات "
                      "متاع الزيارة الجاية باش تحكيو عليه مع بعضكم."},
}


def explain(values: list[dict], plan: dict, lang: str = "en") -> list[dict]:
    L = LAB_T.get(lang, LAB_T["en"])
    t = plan.get("targets") or {}
    doctor = plan.get("prescriber") or L["doctor"]
    out = []
    for v in values:
        k = _kind(v["name"])
        display_value = v.get("value_text") or v["value"]
        item = {**v, "kind": k, "rule_ids": [], "level": "info"}
        if k == "hba1c" and "%" in v["unit"]:
            target = t.get("hba1c_percent")
            if target:
                above = v["value"] > target
                item["level"] = "above" if above else "within"
                item["text"] = L["hba1c_target"].format(what=L["hba1c_what"], value=display_value, doctor=doctor, target=target,
                                                        verdict=L[item["level"]])
            else:
                item["text"] = L["hba1c_none"].format(what=L["hba1c_what"], value=display_value)
            item["rule_ids"] = ["LAB-HBA1C-01"]
        elif k == "fpg":
            mg = _to_mg_dl(v["value"], v["unit"])
            rng = t.get("fasting_mg_dl")
            if mg is not None and rng:
                lo, hi = rng
                item["level"] = "above" if mg > hi else "below" if mg < lo else "within"
                item["text"] = L["fpg"].format(value=display_value, unit=v["unit"], mg=round(mg), lo=lo, hi=hi, verdict=L[item["level"]])
            else:
                item["text"] = L["fpg_none"].format(value=display_value, unit=v["unit"])
            item["rule_ids"] = ["LAB-FPG-01"]
        else:
            item["text"] = L["other"].format(name=v["name"], value=display_value, unit=v["unit"], doctor=doctor)
            item["rule_ids"] = ["LAB-OTHER-01"]
        if v.get("status") or v.get("comment"):
            item["text"] += " " + " ".join(x for x in (v.get("status"), v.get("comment")) if x)
        out.append(item)
    return out


def analyze(patient: dict, image: bytes | None, media_type: str = "image/jpeg", demo: bool = False) -> dict:
    if demo:
        data, simulated = SIMULATED, True
    else:
        simulated = False
        if not image:
            raise HTTPException(422, "Choose a report photo or PDF to scan.")
        if not llm.available():
            raise HTTPException(503, "Report scanning is unavailable right now. Please try again later.")
        b64 = base64.standard_b64encode(image).decode()
        block = llm.document_block(b64) if media_type == "application/pdf" else llm.image_block(b64, media_type)
        try:
            data = llm.structured(PROMPT, [block,
                                           {"type": "text", "text": "Extract only result rows visibly printed in this report. If no lab results can be read, return an empty values list."}],
                                  SCHEMA, max_tokens=5000, effort="high", timeout=9 if config.ON_VERCEL else 20)
        except Exception as e:
            raise HTTPException(502, "We couldn't scan this report. Please try again with a clearer photo or PDF.") from e
        if data is None:
            raise HTTPException(502, "Report scanning failed. Check your connection and try again.")
        values = data.get("values") if isinstance(data, dict) else None
        if not isinstance(values, list):
            raise HTTPException(502, "Report scanning returned an incomplete result. Please try again.")
        if not values:
            raise HTTPException(422, "No lab results could be read. Try a clearer, well-lit photo or a readable PDF.")
        if any(not isinstance(v, dict) or not isinstance(v.get("name"), str) or not v["name"].strip()
               or not isinstance(v.get("unit"), str) or not v["unit"].strip()
               or isinstance(v.get("value"), bool) or not isinstance(v.get("value"), (int, float))
               or not math.isfinite(v["value"]) for v in values):
            raise HTTPException(422, "Some report results could not be read reliably. Try a clearer photo or PDF.")
    items = explain(data["values"], patient.get("plan") or {}, patient.get("language") or "en")
    L = LAB_T.get(patient.get("language") or "en", LAB_T["en"])
    closing = L["closing"].format(doctor=(patient.get("plan") or {}).get("prescriber") or L["doctor"])
    db.add_event(patient["id"], "note", {"kind": "lab_report", "report_date": data.get("report_date"),
                                         "laboratory": data.get("laboratory"), "patient_name": data.get("patient_name"), "text": "Lab report uploaded: " +
                                         ", ".join(f"{i['name']} {i.get('value_text') or i['value']} {i['unit']}" for i in items),
                                         "values": items, "simulated": simulated}, source="app", simulated=simulated)
    return {"items": items, "closing": closing, "report_date": data.get("report_date"), "laboratory": data.get("laboratory"),
            "patient_name": data.get("patient_name"), "simulated": simulated,
            "model": None if simulated else (llm.LAST_MODEL_USED or llm.model_name())}
