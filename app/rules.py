"""Rule engine. Deterministic, versioned, and traceable: every output carries rule IDs.

The language model never decides anything in this file.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, timedelta
from functools import lru_cache

import yaml

from . import config


@lru_cache
def rules() -> dict:
    with open(config.RULES_DIR / "rules.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache
def derja() -> dict:
    """Everyday Tunisian words Rafik notices and reuses (app/rules/derja.yaml)."""
    with open(config.RULES_DIR / "derja.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache
def pronunciation() -> dict:
    with open(config.RULES_DIR / "pronunciation.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache
def plan_text() -> dict:
    with open(config.RULES_DIR / "plan_text.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def loc(obj: dict, key: str, lang: str):
    """Plan text in the call's language: the plan's own key_<lang> field, then the reviewed table, then the original."""
    own = obj.get(f"{key}_{lang}")
    if own:
        return own
    text = obj.get(key)
    return (plan_text().get(lang) or {}).get(text.strip(), text) if isinstance(text, str) else text


@lru_cache
def foods() -> dict:
    with open(config.RULES_DIR / "foods.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def rule_index() -> dict[str, dict]:
    """All rules by ID, with their source text, for the 'why?' link."""
    r = rules()
    out = {}
    for section in ("glucose", "meal", "injection", "taper", "plan", "lab"):
        for item in r.get(section, []):
            out[item["id"]] = {**item, "section": section, "source_text": r["sources"].get(item["source"], item["source"])}
    for cat in r["safety"]["categories"]:
        out[cat["id"]] = {"id": cat["id"], "rule": f"Safety trigger: {cat['label']}", "source": cat["source"],
                          "section": "safety", "severity": cat["severity"],
                          "source_text": r["sources"].get(cat["source"], cat["source"])}
    return out


def normalize(text: str) -> str:
    """Lowercase, strip accents, unify apostrophes and whitespace."""
    t = unicodedata.normalize("NFKD", text.lower())
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = t.replace("’", "'").replace("`", "'")
    return re.sub(r"\s+", " ", t).strip()


# --------------------------------------------------------------------------
# Plan validation (F1)
# --------------------------------------------------------------------------
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
CONDITIONS = {"t2d", "steroid_taper", "general"}  # general: everyday care, no condition-specific rules


def validate_plan(plan: dict) -> list[str]:
    """Return a list of human-readable problems. Empty list = plan is complete."""
    errs: list[str] = []
    if not isinstance(plan, dict):
        return ["plan must be an object"]
    conds = plan.get("conditions") or []
    if not conds:
        errs.append("conditions: at least one condition is required (t2d, steroid_taper or general)")
    for c in conds:
        if c not in CONDITIONS:
            errs.append(f"conditions: '{c}' is not supported; RAFIK rules exist only for {sorted(CONDITIONS)}")
    if not plan.get("prescriber"):
        errs.append("prescriber: name of the prescribing clinician is required")
    meds = plan.get("medications") or []
    if not meds:
        errs.append("medications: at least one prescribed medication is required")
    for i, m in enumerate(meds):
        p = f"medications[{i}]"
        if not m.get("name"):
            errs.append(f"{p}.name is required")
        taper = m.get("taper")
        if not taper:
            if m.get("dose") in (None, ""):
                errs.append(f"{p}.dose is required")
            if not m.get("unit"):
                errs.append(f"{p}.unit is required (e.g. mg, units, tablet)")
        times = m.get("times") or []
        if not times:
            errs.append(f"{p}.times: at least one intake time is required")
        for t in times:
            if not TIME_RE.match(str(t)):
                errs.append(f"{p}.times: '{t}' is not HH:MM")
        if not m.get("missed_dose_instruction"):
            errs.append(f"{p}.missed_dose_instruction: the clinician's instruction for a missed dose is required")
        if m.get("is_insulin"):
            sites = m.get("injection_sites") or []
            if len(sites) < 2:
                errs.append(f"{p}.injection_sites: an insulin plan needs a rotation of at least 2 sites")
        if taper:
            try:
                date.fromisoformat(taper.get("start_date", ""))
            except ValueError:
                errs.append(f"{p}.taper.start_date must be YYYY-MM-DD")
            stages = taper.get("stages") or []
            if not stages:
                errs.append(f"{p}.taper.stages: at least one stage is required")
            for j, s in enumerate(stages):
                if not isinstance(s.get("days"), int) or s["days"] <= 0:
                    errs.append(f"{p}.taper.stages[{j}].days must be a positive integer")
                if s.get("dose") in (None, ""):
                    errs.append(f"{p}.taper.stages[{j}].dose is required")
                if not s.get("unit"):
                    errs.append(f"{p}.taper.stages[{j}].unit is required")
    if "t2d" in conds:
        diet = plan.get("diet") or {}
        if diet.get("carbs_g_per_meal") in (None, ""):
            errs.append("diet.carbs_g_per_meal is required for type 2 diabetes")
        g = plan.get("glucose") or {}
        if not g.get("hypo_action"):
            errs.append("glucose.hypo_action: the clinician's hypoglycaemia instruction is required for type 2 diabetes")
    if "steroid_taper" in conds and not any(m.get("taper") for m in meds):
        errs.append("medications: a steroid_taper plan needs a medication with taper stages")
    sched = plan.get("schedule") or {}
    if sched.get("lunch_time") and not TIME_RE.match(sched["lunch_time"]):
        errs.append("schedule.lunch_time must be HH:MM")
    return errs


# --------------------------------------------------------------------------
# Taper (F3): look up, never compute
# --------------------------------------------------------------------------
def taper_stage(med: dict, on: date) -> dict:
    """Return today's prescribed taper stage, or a 'no stage' result."""
    taper = med["taper"]
    start = date.fromisoformat(taper["start_date"])
    if on < start:
        return {"found": False, "reason": "before_start", "rule_ids": ["TAPER-NOSTAGE-01"]}
    cursor = start
    for idx, s in enumerate(taper["stages"]):
        end = cursor + timedelta(days=s["days"] - 1)
        if cursor <= on <= end:
            return {"found": True, "stage_number": idx + 1, "stage_count": len(taper["stages"]),
                    "dose": s["dose"], "unit": s["unit"], "stage_start": cursor.isoformat(), "stage_end": end.isoformat(),
                    "day_in_stage": (on - cursor).days + 1, "is_first_day": on == cursor,
                    "rule_ids": ["TAPER-STAGE-01"]}
        cursor = end + timedelta(days=1)
    return {"found": False, "reason": "after_end", "rule_ids": ["TAPER-NOSTAGE-01"]}


def dose_for(med: dict, on: date) -> dict:
    """Dose to announce for a medication on a date, with provenance."""
    if med.get("taper"):
        st = taper_stage(med, on)
        if not st["found"]:
            return {"known": False, **st}
        return {"known": True, "dose": st["dose"], "unit": st["unit"], "taper": st, "rule_ids": st["rule_ids"]}
    return {"known": True, "dose": med["dose"], "unit": med["unit"], "rule_ids": []}


# --------------------------------------------------------------------------
# Injection rotation (F4)
# --------------------------------------------------------------------------
def next_injection_site(sites: list[str], last_site: str | None) -> dict:
    if not sites:
        return {"next": None, "rule_ids": ["INJ-ROT-01"]}
    if last_site is None or last_site not in sites:
        return {"next": sites[0], "rule_ids": ["INJ-ROT-01"]}
    i = sites.index(last_site)
    return {"next": sites[(i + 1) % len(sites)], "rule_ids": ["INJ-ROT-01"]}


def match_site(text: str, sites: list[str]) -> str | None:
    n = normalize(text)
    for s in sites:
        if normalize(s) in n:
            return s
    # loose keyword match on first distinctive word ("left belly" -> "abdomen left")
    synonyms = {
        "abdomen": ["belly", "stomach", "tummy", "ventre", "abdomen", "kerch", "كرش", "الكرش", "بطن", "البطن"],
        "thigh": ["thigh", "leg", "cuisse", "jambe", "fakhdh", "فخذ", "الفخذ", "ساق", "الساق", "كراع"],
        "arm": ["arm", "bras", "dhra3", "ذراع", "الذراع", "يد"],
        "left": ["left", "gauche", "isar", "lisar", "يسار", "اليسار", "ليسار", "شمال", "الشمال"],
        "right": ["right", "droite", "droit", "imin", "limin", "يمين", "اليمين", "ليمين"],
    }
    def tokens(s: str) -> set[str]:
        found = set()
        for key, words in synonyms.items():
            if any(re.search(rf"\b{re.escape(w)}\b", s) for w in words):
                found.add(key)
        return found
    said = tokens(n)
    best, best_score = None, 0
    for s in sites:
        want = tokens(normalize(s))
        if want and want <= said and len(want) > best_score:
            best, best_score = s, len(want)
    return best


# --------------------------------------------------------------------------
# Glucose readings (F7)
# --------------------------------------------------------------------------
GLU_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(mg ?/ ?dl|mg|g ?/ ?l|grammes?|mmol(?: ?/ ?l)?)?", re.I)


AR_UNITS = [("ميليمول", "mmol"), ("ملمول", "mmol"), ("ميليغرام", "mg"), ("ملغ", "mg"), ("غرام", "g/l")]


def mask_arabizi(n: str, keep: str | None = None) -> str:
    """Blank out words like "ma3malt" or "3la", where digits stand for Arabic letters, so they are not read as numbers."""
    def blank(m):
        w = m.group(0)
        return w if keep and re.fullmatch(keep, w) else " "
    return re.sub(r"\b(?=\w*[a-z])(?=\w*\d)\w+\b", blank, n)


def parse_glucose(text: str) -> dict:
    """Find a glucose reading and its unit. Values are converted to mg/dL."""
    n = normalize(text).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789."))
    for ar, lat in AR_UNITS:  # Derja unit words, millis first since they contain the shorter ones
        n = n.replace(ar, lat)
    n = mask_arabizi(n, keep=r"\d+(?:[.,]\d+)?(?:mg|mmol|g|gr|gramme)\w*")
    m = GLU_RE.search(n)
    if not m:
        return {"found": False}
    value = float(m.group(1).replace(",", "."))
    unit_raw = (m.group(2) or "").replace(" ", "")
    if not unit_raw:
        return {"found": True, "value": value, "unit": None, "needs_unit": True, "rule_ids": ["GLU-UNIT-01"]}
    if unit_raw.startswith("mmol"):
        mg = round(value * 18.0)
        unit = "mmol/L"
    elif unit_raw.startswith("g") or unit_raw.startswith("gramme"):
        mg = round(value * 100)
        unit = "g/L"
    else:
        mg = round(value)
        unit = "mg/dL"
    context = None
    if re.search(r"\b(fasting|a jeun|before breakfast|morning|reveil|ri9)\b", n):
        context = "fasting"
    elif re.search(r"\b(after (lunch|dinner|meal|eating)|apres (le )?(repas|dejeuner|diner)|ba3d)\b", n):
        context = "after_meal"
    elif re.search(r"\b(before (lunch|dinner|meal)|avant (le )?(repas|dejeuner|diner))\b", n):
        context = "before_meal"
    return {"found": True, "value": value, "unit": unit, "mg_dl": mg, "context": context, "needs_unit": False}


def evaluate_glucose(mg_dl: float, plan: dict) -> dict:
    high = (plan.get("glucose") or {}).get("high_alert_mg_dl")
    if mg_dl < 54:
        return {"level": "hypo_l2", "flag": True, "rule_ids": ["GLU-HYPO-L2"]}
    if mg_dl < 70:
        return {"level": "hypo_l1", "flag": True, "rule_ids": ["GLU-HYPO-L1"]}
    if high and mg_dl > high:
        return {"level": "high", "flag": True, "rule_ids": ["GLU-HIGH-ALERT"]}
    return {"level": "in_range_or_unflagged", "flag": False, "rule_ids": []}


# --------------------------------------------------------------------------
# Meal check (F6): compare with the patient's own prescribed targets
# --------------------------------------------------------------------------
def meal_totals(items: list[dict]) -> tuple[dict, list[dict]]:
    table = foods()["foods"]
    tot = {"carbs_g": 0.0, "protein_g": 0.0, "sodium_mg": 0.0}
    resolved = []
    for it in items:
        f = table.get(it.get("food_id"))
        grams = float(it.get("grams") or (f or {}).get("typical_g") or 0)
        if not f:
            resolved.append({**it, "grams": grams, "known": False})
            continue
        c = f["carbs_g"] * grams / 100
        p = f["protein_g"] * grams / 100
        na = f["sodium_mg"] * grams / 100
        tot["carbs_g"] += c
        tot["protein_g"] += p
        tot["sodium_mg"] += na
        resolved.append({**it, "grams": grams, "known": True, "name": f["name"], "category": f["category"],
                         "carbs_g": round(c, 1), "protein_g": round(p, 1), "sodium_mg": round(na),
                         "provenance": f["provenance"]})
    return {k: round(v, 1) for k, v in tot.items()}, resolved


# Meal findings in Derja (Arabic script), same values and rule IDs as the English ones.
AR_MEAL = {
    ("MEAL-CARB-01", "over"): "تقريب {c:.0f} غرام نشويات، أكثر من {t} غرام في الماكلة اللي كتبهولك الطبيب.",
    ("MEAL-CARB-01", "ok"): "تقريب {c:.0f} غرام نشويات، في حدود {t} غرام في الماكلة اللي كتبهولك الطبيب.",
    ("MEAL-SODIUM-01", "over"): "تقريب {s:.0f} ميليغرام ملح (صوديوم)، يعني {pct:.0f}% من الحدّ اليومي اللي كتبهولك الطبيب ({t} ميليغرام).",
    ("MEAL-SODIUM-01", "ok"): "تقريب {s:.0f} ميليغرام ملح (صوديوم)، يعني {pct:.0f}% من الحدّ اليومي اللي كتبهولك الطبيب ({t} ميليغرام).",
    ("MEAL-PROTEIN-01", "under"): "تقريب {p:.0f} غرام بروتين؛ البرنامج متاعك يحبّ تقريب {s:.0f} غرام في الماكلة ({t} غرام في النهار).",
    ("MEAL-PROTEIN-01", "ok"): "تقريب {p:.0f} غرام بروتين؛ البرنامج متاعك يحبّ تقريب {s:.0f} غرام في الماكلة ({t} غرام في النهار).",
    ("MEAL-QUAL-SUGARDRINK", "over"): "فما مشروب فيه السكر؛ الماء ولا مشروب بلا سكر يجي خير مع البرنامج متاعك.",
    ("MEAL-QUAL-VEG", "suggest"): "ما لقيتش خضرة؛ كي تزيد سلاطة ولا خضرة طايبة عادة باهية.",
    ("MEAL-QUAL-REFINED", "over"): "زوز ماكلات فيهم نشا مع بعضهم (كيما الكسكسي والخبز) يطلّعو النشويات بالفيسع.",
    ("MEAL-CONF-01", "check"): "ثبّت في الماكلات اللي عليهم «ثبّت» قبل ما تعتمد على النتيجة هاذي.",
}


def evaluate_meal(items: list[dict], plan: dict, lang: str = "en") -> dict:
    diet = plan.get("diet") or {}
    totals, resolved = meal_totals(items)
    findings = []

    def add(rule_id, level, en, fr, **vals):
        tpl = AR_MEAL.get((rule_id, level), en) if lang == "ar" else fr if lang == "fr" else en
        findings.append({"rule_id": rule_id, "level": level, "message": tpl.format(**vals)})

    carb_t = diet.get("carbs_g_per_meal")
    if carb_t:
        if totals["carbs_g"] > carb_t * 1.1:
            add("MEAL-CARB-01", "over", "About {c:.0f} g of carbohydrates, above your prescribed {t} g per meal.",
                "Environ {c:.0f} g de glucides, au-dessus de vos {t} g prescrits par repas.", c=totals["carbs_g"], t=carb_t)
        else:
            add("MEAL-CARB-01", "ok", "About {c:.0f} g of carbohydrates, within your prescribed {t} g per meal.",
                "Environ {c:.0f} g de glucides, dans vos {t} g prescrits par repas.", c=totals["carbs_g"], t=carb_t)
    na_t = diet.get("sodium_mg_per_day")
    if na_t:
        share = na_t / 3
        lvl = "over" if totals["sodium_mg"] > share * 1.1 else "ok"
        add("MEAL-SODIUM-01", lvl,
            "About {s:.0f} mg of sodium, {pct:.0f}% of your prescribed daily limit of {t} mg.",
            "Environ {s:.0f} mg de sodium, {pct:.0f}% de votre limite prescrite de {t} mg par jour.",
            s=totals["sodium_mg"], pct=100 * totals["sodium_mg"] / na_t, t=na_t)
    pr_t = diet.get("protein_g_per_day")
    if pr_t:
        share = pr_t / 3
        lvl = "under" if totals["protein_g"] < share * 0.7 else "ok"
        add("MEAL-PROTEIN-01", lvl,
            "About {p:.0f} g of protein; your plan aims for about {s:.0f} g per meal ({t} g a day).",
            "Environ {p:.0f} g de protéines ; votre plan vise environ {s:.0f} g par repas ({t} g par jour).",
            p=totals["protein_g"], s=share, t=pr_t)
    cats = [r.get("category") for r in resolved if r.get("known")]
    if "sugary_drink" in cats:
        add("MEAL-QUAL-SUGARDRINK", "over", "There is a sweetened drink; water or an unsweetened drink would fit your plan better.",
            "Il y a une boisson sucrée ; de l'eau ou une boisson non sucrée conviendrait mieux à votre plan.")
    if cats and "vegetable" not in cats:
        add("MEAL-QUAL-VEG", "suggest", "No vegetables detected; adding a salad or cooked vegetables is a good habit.",
            "Pas de légumes détectés ; ajouter une salade ou des légumes cuits est une bonne habitude.")
    if cats.count("refined_starch") >= 2:
        add("MEAL-QUAL-REFINED", "over", "Two starchy foods together (for example couscous and bread) add up quickly in carbohydrates.",
            "Deux féculents ensemble (par exemple couscous et pain) font vite monter les glucides.")
    check = [r for r in resolved if float(r.get("confidence", 1)) < 0.6 or not r.get("known")]
    if check:
        add("MEAL-CONF-01", "check", "Please check the items marked 'please check' before relying on this.",
            "Vérifiez les aliments marqués « à vérifier » avant de vous fier à ce résultat.")
    return {"totals": totals, "items": resolved, "findings": findings,
            "rule_ids": sorted({f["rule_id"] for f in findings} | {"MEAL-NOT-CAL"}),
            "targets": {"carbs_g_per_meal": carb_t, "sodium_mg_per_day": na_t, "protein_g_per_day": pr_t},
            "rules_version": rules()["version"], "foods_version": foods()["version"]}


def match_foods_in_text(text: str) -> list[dict]:
    """Offline fallback: find foods named in what the patient said."""
    n = normalize(text)
    keywords = {
        "couscous_dish": ["couscous", "kousksi", "kosksi"], "bread_baguette": ["bread", "pain", "baguette", "khobz", "tabouna"],
        "rice_white": ["rice", "riz", "rouz"], "pasta_sauce_dish": ["pasta", "pates", "makarouna", "macaroni"],
        "lablabi": ["lablabi"], "brik": ["brik"], "ojja": ["ojja"], "lamb": ["lamb", "agneau", "allouch", "meat", "viande", "lham"],
        "chicken": ["chicken", "poulet", "djej"], "fish": ["fish", "poisson", "hout"], "salad_mechouia": ["mechouia", "mechwia"],
        "salad_fresh": ["salad", "salade", "slata"], "vegetables_cooked": ["vegetables", "legumes", "khodhra"],
        "soda": ["soda", "coca", "cola", "fanta", "boga"], "juice": ["juice", "jus"], "dates": ["dates", "dattes", "tmar"],
        "orange": ["orange"], "apple": ["apple", "pomme"], "yogurt_plain": ["yogurt", "yaourt"], "egg": ["egg", "oeuf"],
        "lentils": ["lentils", "lentilles", "3dess"], "chickpeas": ["chickpeas", "pois chiches", "hommos"],
        "olives": ["olives", "zitoun"], "harissa": ["harissa"], "makroud": ["makroud"], "water": ["water", "eau"],
    }
    for fid, words in {  # Derja in Arabic letters
        "couscous_dish": ["كسكسي", "كسكس"], "bread_baguette": ["خبز", "طابونة", "باڨات", "باقات"], "rice_white": ["روز", "رز"],
        "pasta_sauce_dish": ["مقرونة", "معكرونة"], "lablabi": ["لبلابي"], "brik": ["بريك"], "ojja": ["عجة"],
        "lamb": ["علوش", "لحم"], "chicken": ["دجاج", "جاج"], "fish": ["حوت"], "salad_mechouia": ["مشوية"],
        "salad_fresh": ["سلاطة"], "vegetables_cooked": ["خضرة", "خضرة طايبة"], "soda": ["قازوز", "كوكا", "بوقا"],
        "juice": ["عصير", "جوس"], "dates": ["تمر", "دڨلة"], "orange": ["برتقال", "تشينة"], "apple": ["تفاح"],
        "yogurt_plain": ["ياغورت", "ياورت"], "egg": ["عظم", "بيض"], "lentils": ["عدس"], "chickpeas": ["حمص"],
        "olives": ["زيتون"], "harissa": ["هريسة"], "makroud": ["مقروض"], "water": ["ماء"],
    }.items():
        keywords[fid] = keywords[fid] + words
    def said(w):  # Arabic words take prefixes: و ف ب ل ك + ال
        if re.search(r"[\u0600-\u06FF]", w):
            return re.search(rf"(?<!\w)[وفبلك]?(?:ال)?{re.escape(w)}(?!\w)", n)
        return re.search(rf"\b{re.escape(w)}\b", n)
    found = []
    for fid, words in keywords.items():
        if fid == "salad_fresh" and ("mechouia" in n or "مشوية" in n):
            continue
        if any(said(w) for w in words):
            found.append({"food_id": fid, "label": foods()["foods"][fid]["name"], "confidence": 0.7,
                          "grams": foods()["foods"][fid]["typical_g"]})
    return found
