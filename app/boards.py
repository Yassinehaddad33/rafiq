"""Answer boards: big tappable answers shown on screen while Rafik asks a choice question,
so the patient can tap instead of speaking or typing. The tap sends the option's `value` through the
same /say path as a spoken answer, so the call logic, the parsers and the safety checks are unchanged.

Two sources, both decided by the application, never by free text on screen:
- the call's own step (qualitative check-in answers, "have you taken it?", glucose unit, injection site);
- a short tag the model may add after a chat question ("[board:change]"), checked here against a fixed
  list and against the question itself, and stripped before the reply is shown or spoken.
No board ever appears during a safety question or an escalation script.

Derja labels need a native speaker's review before real use (CLAUDE.md, section 7).
"""
from __future__ import annotations

import re

LANGS = ("en", "fr", "ar")

# Simple choices for check-in answers; they are stored as the patient's words, not converted into scores.
CHECKIN_CHOICES = {
    "fatigue": {"en": ("Your energy today", ["Good", "A little tired", "Very tired"]),
                "fr": ("Votre énergie aujourd'hui", ["Bonne", "Un peu de fatigue", "Beaucoup de fatigue"]),
                "ar": ("الجهد اليوم", ["لاباس", "شوية تعب", "تعب برشا"])},
    "pain": {"en": ("Pain or stiffness", ["None", "A little", "A lot"]),
             "fr": ("Douleur ou raideur", ["Aucune", "Un peu", "Beaucoup"]),
             "ar": ("الوجيعة ولا التيبّس", ["ما فماش", "شوية", "برشا"])},
    "mood": {"en": ("Your mood today", ["Good", "So-so", "Low"]),
             "fr": ("Votre moral aujourd'hui", ["Bien", "Comme ci comme ça", "Bas"]),
             "ar": ("المورال اليوم", ["باهي", "بين بين", "هابط"])},
    "sleep": {"en": ("Last night's sleep", ["Well", "So-so", "Poorly"]),
              "fr": ("Votre sommeil cette nuit", ["Bien", "Moyen", "Mal"]),
              "ar": ("الرقاد البارح", ["مليح", "بين بين", "خايب"])},
}

# Scripted choices: the values are the words the call's parsers already understand in every language.
TAKEN = {"en": ("Have you taken it?", ["Yes, I took it", "Not yet", "Later"]),
         "fr": ("L'avez-vous pris ?", ["Oui, je l'ai pris", "Pas encore", "Plus tard"]),
         "ar": ("خذيتو؟", ["إيه، خذيتو", "مازلت", "من بعد"])}
TAKEN_VALUES = ["yes", "not yet", "later"]
UNIT_TITLE = {"en": "Which unit?", "fr": "Quelle unité ?", "ar": "آما وحدة؟"}
SITE_TITLE = {"en": "Injection site", "fr": "Endroit de l'injection", "ar": "بلاصة الإبرة"}

# Boards the model may ask for after a chat question. The value sent back is the label itself, in the
# call's language, so the model reads a natural answer.
MODEL_CHOICES = {
    "yesno": {"en": ["Yes", "No", "Not sure"], "fr": ["Oui", "Non", "Je ne sais pas"], "ar": ["إيه", "لا", "ما نعرفش"]},
    "often": {"en": ["Never", "Sometimes", "Often", "All the time"], "fr": ["Jamais", "Parfois", "Souvent", "Tout le temps"],
              "ar": ["حتى مرة", "ساعات", "برشا مرات", "ديما"]},
    "change": {"en": ["Better", "The same", "Worse"], "fr": ["Mieux", "Pareil", "Moins bien"], "ar": ["خير", "كيف كيف", "أخيب"]},
    "since": {"en": ["Since today", "A few days", "A week or more"],
              "fr": ["Depuis aujourd'hui", "Quelques jours", "Une semaine ou plus"],
              "ar": ["من اليوم", "بعض أيام", "جمعة ولا أكثر"]},
}
MODEL_SCALE = {"en": ("From 0 to 10", "Not at all", "Very much", "{n} out of 10"),
               "fr": ("De 0 à 10", "Pas du tout", "Énormément", "{n} sur 10"),
               "ar": ("من 0 لـ 10", "حتى شي", "برشا برشا", "{n} من 10")}
MODEL_KINDS = ("scale",) + tuple(MODEL_CHOICES)

TAG_RE = re.compile(r"\s*\[\[?\s*board\s*:\s*([a-z_]*)\s*\]?\]\s*", re.I)
_TEN = re.compile(r"\b10\b|١٠|\bten\b|\bdix\b|عشرة|عشره", re.I)
_QUESTION = re.compile(r"[^.!?؟]*[?؟]")


def split_tag(text: str | None) -> tuple[str, str | None]:
    """Remove every board tag from a model reply; return (text, the last tag's kind if it is a known one)."""
    if not text:
        return text or "", None
    kinds = [m.group(1).lower() for m in TAG_RE.finditer(text)]
    clean = TAG_RE.sub(" ", text).strip()
    kind = kinds[-1] if kinds and kinds[-1] in MODEL_KINDS else None
    return clean, kind


def _lang(lang: str) -> str:
    return lang if lang in LANGS else "en"


def _scale(bid: str, title: str, low: str, high: str, value_fmt: str = "{n}") -> dict:
    return {"id": bid, "kind": "scale", "title": title, "low": low, "high": high,
            "options": [{"label": str(n), "value": value_fmt.format(n=n)} for n in range(11)]}


def _choice(bid: str, title: str, labels: list[str], values: list[str] | None = None) -> dict:
    values = values or labels
    return {"id": bid, "kind": "choice", "title": title,
            "options": [{"label": lab, "value": val} for lab, val in zip(labels, values)]}


def for_step(step: str | None, lang: str, med: dict | None = None) -> dict | None:
    """The board for a question the call itself is asking, or None."""
    lang = _lang(lang)
    step = step or ""
    if step.startswith("score:"):
        field = step.split(":", 1)[1]
        if field in CHECKIN_CHOICES:
            title, labels = CHECKIN_CHOICES[field][lang]
            return _choice(step, title, labels)
    if step == "ask_taken":
        title, labels = TAKEN[lang]
        return _choice(step, title, labels, TAKEN_VALUES)
    if step == "glucose_unit":
        return _choice(step, UNIT_TITLE[lang], ["mg/dL", "g/L", "mmol/L"])
    if step == "ask_site" and med and med.get("injection_sites"):
        return _choice(step, SITE_TITLE[lang], [str(s) for s in med["injection_sites"]])
    return None


def from_model(kind: str | None, said: str, lang: str) -> dict | None:
    """The board the model asked for, only if its reply really ends on that kind of question."""
    if kind not in MODEL_KINDS or not said:
        return None
    questions = _QUESTION.findall(said)
    if not questions:
        return None                       # no question asked: no board
    question = questions[-1].strip()
    lang = _lang(lang)
    if kind == "scale":
        if not _TEN.search(said):
            return None                   # "from 0 to 10" was not actually said
        title, low, high, fmt = MODEL_SCALE[lang]
        return _scale("model:scale", question or title, f"0 · {low}", f"10 · {high}", fmt)
    return _choice(f"model:{kind}", question, MODEL_CHOICES[kind][lang])


def for_turn(call: dict, patient: dict, said: list[str], escalation: dict | None) -> dict | None:
    """The board to show with this answer of Rafik's, or None."""
    st = call.get("state") or {}
    if escalation or st.get("step") in (None, "ended", "safety_ask") or st.get("step", "").startswith("support"):
        return None
    lang = (call.get("context") or {}).get("lang", "en")
    med = None
    if st.get("step") == "ask_site" and st.get("queue"):
        med = next((m for m in (patient.get("plan") or {}).get("medications", []) if m.get("id") == st["queue"][0]), None)
    board = for_step(st.get("step"), lang, med)
    if board:
        return board
    if st.get("llm_board") and said:
        return from_model(st["llm_board"], said[-1], lang)
    return None
