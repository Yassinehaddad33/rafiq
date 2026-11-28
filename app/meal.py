"""Meal photo analysis (F6).

Claude vision only names foods from our catalogue and estimates grams with a
confidence. Nutrient numbers come from foods.yaml and the verdict from the rule
engine, compared with the patient's own prescribed targets. The patient can
correct every item, and the correction is stored next to the original detection.
"""
from __future__ import annotations

import base64

from . import config, db, llm, rules
from .conversation import FOOD_SCHEMA, food_catalog_text

VISION_PROMPT = """You look at a photo of a meal for a patient app in Tunisia.
List each distinct food or drink you can see. For each one:
- food_id: the closest ID from the catalogue below, or "unknown" if nothing fits
- label: what you see, in a few words (e.g. "couscous with carrots and lamb")
- grams: your estimate of the portion in grams, judged from plate size and context
- confidence: 0 to 1, how sure you are of the food_id (lower it for hidden or mixed foods)
Do not give nutrition advice, numbers other than grams, or comments.
Catalogue:
"""

SIMULATED_DETECTION = [
    {"food_id": "couscous_dish", "label": "couscous with vegetables and sauce", "grams": 350, "confidence": 0.86},
    {"food_id": "bread_baguette", "label": "white bread", "grams": 80, "confidence": 0.58},
    {"food_id": "soda", "label": "can of soda", "grams": 330, "confidence": 0.9},
]


def detect(image_bytes: bytes | None, media_type: str = "image/jpeg") -> dict:
    if image_bytes and llm.available():
        b64 = base64.standard_b64encode(image_bytes).decode()
        res = llm.structured(VISION_PROMPT + food_catalog_text(),
                             [llm.image_block(b64, media_type), {"type": "text", "text": "Identify the foods in this meal."}],
                             FOOD_SCHEMA, max_tokens=1500, effort="medium")
        if res is not None:
            table = rules.foods()["foods"]
            items = []
            for it in res.get("items", []):
                if it["food_id"] not in table:
                    it["food_id"] = "unknown"
                it["confidence"] = max(0.0, min(1.0, float(it.get("confidence") or 0)))
                if not it.get("grams") and it["food_id"] in table:
                    it["grams"] = table[it["food_id"]]["typical_g"]
                items.append(it)
            return {"items": items, "simulated": False, "model": llm.LAST_MODEL_USED or config.RAFIK_MODEL}
    return {"items": [dict(i) for i in SIMULATED_DETECTION], "simulated": True, "model": "simulated-demo-detection"}


def analyze(patient: dict, image_bytes: bytes | None, media_type: str = "image/jpeg") -> dict:
    det = detect(image_bytes, media_type)
    lang = patient.get("language") or "en"
    ev = rules.evaluate_meal([i for i in det["items"] if i["food_id"] != "unknown"] +
                             [i for i in det["items"] if i["food_id"] == "unknown"], patient["plan"], lang)
    data = {"source": "photo", "detected": det["items"], "items": ev["items"], "totals": ev["totals"],
            "findings": ev["findings"], "targets": ev["targets"], "simulated": det["simulated"], "model": det["model"],
            "corrected": False, "rules_version": ev["rules_version"], "foods_version": ev["foods_version"]}
    e = db.add_event(patient["id"], "meal", data, rule_ids=ev["rule_ids"], source="app", simulated=det["simulated"])
    return {"event_id": e["id"], **data, "rule_ids": ev["rule_ids"]}


def correct(patient: dict, event_id: str, items: list[dict]) -> dict:
    e = db.get_event(event_id)
    if not e or e["patient_id"] != patient["id"] or e["kind"] != "meal":
        raise KeyError(event_id)
    lang = patient.get("language") or "en"
    for it in items:
        it["confidence"] = 1.0  # confirmed by the patient
        it["corrected_by_patient"] = True
    ev = rules.evaluate_meal(items, patient["plan"], lang)
    data = e["data"]
    data.update({"items": ev["items"], "totals": ev["totals"], "findings": ev["findings"], "corrected": True,
                 "corrected_at": db.now_iso()})
    db.update_event(event_id, data, ev["rule_ids"])
    return {"event_id": event_id, **data, "rule_ids": ev["rule_ids"]}
