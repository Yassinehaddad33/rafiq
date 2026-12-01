"""Make text sound right when Rafik says it out loud.

Two deterministic, tested steps:

- clean_reply(): tidies a model-written reply before it is shown and spoken. Rafik talks, he does not
  write documents, so markdown, list bullets, emojis, brackets and "RAFIK:" prefixes are removed.
  Every word is kept (brackets become commas), so the safety filter still sees all of it.
- for_voice(): rewrites times, dates, units, symbols and abbreviations into words the speech engine
  reads correctly ("08:00" -> "8 AM" / "8 heures", "126 mg/dL" -> "126 milligrams per deciliter").
  It is used for audio only: the text on screen keeps what was written (CLAUDE.md, section 6), and
  quantities are never rounded or converted, only said in words around the same digits.

Derja ("ar") keeps its own table in rules/pronunciation.yaml, which needs a native speaker's ear;
here it only gets the markup clean-up.
"""
from __future__ import annotations

import re

from .boards import TAG_RE

# ---------------------------------------------------------------------------
# 1) Clean a model-written reply
# ---------------------------------------------------------------------------
_EMOJI = re.compile("[\U0001F000-\U0001FAFF\U0001F1E6-\U0001F1FF☀-➿⬀-⯿️‍⃣]")
_HEADER = re.compile(r"^[ \t]*#{1,6}[ \t]*", re.M)
_BULLET = re.compile(r"^[ \t]*(?:[-*•·]|\d{1,2}[.)])[ \t]+", re.M)
_EMPH = re.compile(r"\*\*|__|\*|`+|~~")
_SPEAKER = re.compile(r"^\s*(?:RAFIK|Rafik|Rafiq|RAFIQ|رفيق)\s*:\s*")
_BRACKET = re.compile(r"\s*[(\[]\s*([^()\[\]]*?)\s*[)\]]")
# a spaced dash between words is a pause; between numbers ("80 - 130") it is a range, said later as "80 to 130"
_DASH = re.compile(r"(?<!\d)\s+[-–—]\s+|\s+[-–—]\s+(?!\d)|(?<=[^\W\d_])—(?=[^\W\d_])")
_ENDS = ".!?…؟:;"
_QUOTES = "\"“”«»„ "


def _unbracket(m: re.Match) -> str:
    inner = m.group(1).strip()
    return f", {inner}," if inner else ""


def clean_reply(text: str | None) -> str:
    """Spoken-style text: no markup, no emojis, no brackets; one paragraph. Never drops a word."""
    if not text:
        return ""
    s = TAG_RE.sub(" ", text)          # an answer-board tag is never shown or spoken (app/boards.py)
    s = _EMOJI.sub("", s)
    s = _HEADER.sub("", s)
    s = _BULLET.sub("", s)
    s = _EMPH.sub("", s)
    # one line per sentence: give each line its full stop so the voice pauses between them
    lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
    s = " ".join(ln if i == len(lines) - 1 or ln[-1] in _ENDS + "," else ln + "."
                 for i, ln in enumerate(lines))
    s = _SPEAKER.sub("", s)
    s = _BRACKET.sub(_unbracket, s)
    s = _DASH.sub(", ", s)
    s = re.sub(r"!{2,}", "!", s)
    s = re.sub(r"\?{2,}", "?", s)
    s = re.sub(r",\s*([,.!?;:…؟،])", r"\1", s)       # commas left next to other punctuation by the steps above
    s = re.sub(r"[ \t]{2,}", " ", s).strip()
    s = re.sub(r"^[,،]\s*|\s*[,،]$", "", s)
    if len(s) > 1 and s[0] in _QUOTES and s[-1] in _QUOTES:
        s = s.strip(_QUOTES)
    return s.strip()


# ---------------------------------------------------------------------------
# 2) Words for the voice (English and French)
# ---------------------------------------------------------------------------
NUM = r"(\d+(?:[.,]\d+)?)"

# symbol: (French singular, French plural, English singular, English plural)
UNITS = {
    "mg/dL": ("milligramme par décilitre", "milligrammes par décilitre", "milligram per deciliter", "milligrams per deciliter"),
    "mg/dl": ("milligramme par décilitre", "milligrammes par décilitre", "milligram per deciliter", "milligrams per deciliter"),
    "mmol/L": ("millimole par litre", "millimoles par litre", "millimole per liter", "millimoles per liter"),
    "mmol/l": ("millimole par litre", "millimoles par litre", "millimole per liter", "millimoles per liter"),
    "g/L": ("gramme par litre", "grammes par litre", "gram per liter", "grams per liter"),
    "g/l": ("gramme par litre", "grammes par litre", "gram per liter", "grams per liter"),
    "mmHg": ("millimètre de mercure", "millimètres de mercure", "millimeter of mercury", "millimeters of mercury"),
    "kcal": ("kilocalorie", "kilocalories", "kilocalorie", "kilocalories"),
    "mcg": ("microgramme", "microgrammes", "microgram", "micrograms"),
    "µg": ("microgramme", "microgrammes", "microgram", "micrograms"),
    "μg": ("microgramme", "microgrammes", "microgram", "micrograms"),
    "mg": ("milligramme", "milligrammes", "milligram", "milligrams"),
    "kg": ("kilo", "kilos", "kilogram", "kilograms"),
    "g": ("gramme", "grammes", "gram", "grams"),
    "ml": ("millilitre", "millilitres", "milliliter", "milliliters"),
    "mL": ("millilitre", "millilitres", "milliliter", "milliliters"),
    "cl": ("centilitre", "centilitres", "centiliter", "centiliters"),
    "l": ("litre", "litres", "liter", "liters"),
    "L": ("litre", "litres", "liter", "liters"),
    "km": ("kilomètre", "kilomètres", "kilometer", "kilometers"),
    "cm": ("centimètre", "centimètres", "centimeter", "centimeters"),
    "mm": ("millimètre", "millimètres", "millimeter", "millimeters"),
    "UI": ("unité internationale", "unités internationales", "international unit", "international units"),
    "IU": ("unité internationale", "unités internationales", "international unit", "international units"),
    "bpm": ("battement par minute", "battements par minute", "beat per minute", "beats per minute"),
    "min": ("minute", "minutes", "minute", "minutes"),
    "cp": ("comprimé", "comprimés", "tablet", "tablets"),
    "cps": ("comprimé", "comprimés", "tablet", "tablets"),
    "°C": ("degré", "degrés", "degree", "degrees"),
    "%": ("pour cent", "pour cent", "percent", "percent"),
}
# Units written as English words in the medication plan ("10 units", "1 tablet"): French needs French words.
FR_WORD_UNITS = {"unit": ("unité", "unités"), "units": ("unité", "unités"),
                 "tablet": ("comprimé", "comprimés"), "tablets": ("comprimé", "comprimés")}
# Units that are unambiguous even without a number in front ("the unit is mg/dL").
BARE_UNITS = ("mg/dL", "mg/dl", "mmol/L", "mmol/l", "g/L", "g/l", "mmHg", "mg", "mcg", "kcal", "bpm")

_UNIT_RE = re.compile(
    r"(?<![\w.,])" + NUM + r"\s?(" + "|".join(re.escape(u) for u in sorted(UNITS, key=len, reverse=True)) + r")(?![\w/])")
_BARE_RE = re.compile(r"(?<![\w/])(" + "|".join(re.escape(u) for u in sorted(BARE_UNITS, key=len, reverse=True)) + r")(?![\w/])")
_FR_WORD_UNIT_RE = re.compile(r"(?<![\w.,])" + NUM + r"\s(units?|tablets?)\b")

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December"]
FRACTIONS = {"1/2": ("un demi", "one half"), "1/4": ("un quart", "one quarter"), "3/4": ("trois quarts", "three quarters"),
             "½": ("un demi", "one half"), "¼": ("un quart", "one quarter"), "¾": ("trois quarts", "three quarters")}
SIGNS = {"<": ("moins de", "less than"), ">": ("plus de", "more than"), "≤": ("au plus", "at most"),
         "≥": ("au moins", "at least"), "~": ("environ", "about"), "≈": ("environ", "about")}


def _value(num: str) -> float:
    if re.fullmatch(r"\d+[.,]\d{3}", num):   # "1.000" / "1,000": maybe a thousand, so plural
        return 1000.0
    try:
        return float(num.replace(",", "."))
    except ValueError:
        return 2.0


def _unit_words(unit: str, num: str | None, lang: str) -> str:
    fr_one, fr_many, en_one, en_many = UNITS[unit]
    if lang == "fr":
        return fr_one if num is not None and _value(num) < 2 else fr_many   # French: "1,5 kilo", "2 kilos"
    return en_one if num == "1" else en_many


def _iso_date(m: re.Match, lang: str) -> str:
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return m.group(0)
    if lang == "fr":
        return f"{'1er' if d == 1 else d} {MOIS[mo - 1]} {y}"
    return f"{MONTHS[mo - 1]} {d}, {y}"


def _fr_clock(m: re.Match) -> str:
    h, mins = int(m.group(1)), int(m.group(2))
    if h == 24:
        h = 0
    word = {0: "minuit", 12: "midi"}.get(h) or (f"{h} heure" + ("s" if h > 1 else ""))
    return word + (f" {mins}" if mins else "")


def _fr_hours(m: re.Match) -> str:
    """'8h' / '8h30': a time or a duration, so no 'midi' here ('12h' can be twelve hours)."""
    h, mins = int(m.group(1)), int(m.group(2) or 0)
    return f"{h} heure" + ("s" if h > 1 else "") + (f" {mins}" if mins else "")


def _en_clock(m: re.Match) -> str:
    h, mins = int(m.group(1)), int(m.group(2))
    if mins == 0 and h in (0, 12):
        return "midnight" if h == 0 else "noon"
    suffix = "AM" if h < 12 else "PM"
    h12 = h % 12 or 12
    return f"{h12} {suffix}" if mins == 0 else f"{h12}:{mins:02d} {suffix}"


def _fr_decimal(m: re.Match) -> str:
    whole, frac = m.group(1), m.group(2)
    if len(frac) == 3:   # "1.000" may mean a thousand: leave it as written rather than guess
        return m.group(0)
    # "7,05" is "sept virgule zéro cinq": a leading zero must be heard, so say those digits one by one
    return f"{whole} virgule " + (" ".join(frac) if frac.startswith("0") else frac)


def for_voice(text: str, lang: str = "en") -> str:
    """Text for the speech engine only (never shown). Same values, said the way people say them."""
    s = clean_reply(text)
    if lang not in ("en", "fr") or not s:
        return s
    fr = lang == "fr"
    i = 0 if fr else 1
    s = re.sub(r"\b(\d{4})-(\d{2})-(\d{2})\b", lambda m: _iso_date(m, lang), s)
    if fr:
        s = re.sub(r"(?<![\d:.,])([01]?\d|2[0-4]):([0-5]\d)(?![\d:])", _fr_clock, s)
        s = re.sub(r"(?<![\w:.,])([01]?\d|2[0-4])\s?[hH]\s?([0-5]\d)?(?![\w:])", _fr_hours, s)
        s = re.sub(r"(\d+ heures?)\s?/\s?(\d+)\b", r"\1 sur \2", s)       # 24h/24
    else:
        s = re.sub(r"(?<![\d:.,])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])(?!\s?[AaPp]\.?\s?[Mm]\b)", _en_clock, s)
    for k, words in FRACTIONS.items():
        s = re.sub(rf"(?<![\d/.,]){re.escape(k)}(?![\d/])", words[i], s)
    s = re.sub(r"([<>≤≥~≈])\s?(?=\d)", lambda m: SIGNS[m.group(1)][i] + " ", s)
    between = " à " if fr else " to "
    s = re.sub(r"(?<![\w.,/:-])" + NUM + r"\s?[-–]\s?" + NUM + r"(?![\d/-])", lambda m: m.group(1) + between + m.group(2), s)
    s = _UNIT_RE.sub(lambda m: f"{m.group(1)} {_unit_words(m.group(2), m.group(1), lang)}", s)
    s = _BARE_RE.sub(lambda m: _unit_words(m.group(1), None, lang), s)
    if fr:
        s = _FR_WORD_UNIT_RE.sub(lambda m: f"{m.group(1)} " + FR_WORD_UNITS[m.group(2)][0 if _value(m.group(1)) < 2 else 1], s)
        s = re.sub(r"\s?/\s?(?:j|jour)\b", " par jour", s)
        s = re.sub(r"\s?/\s?(?:sem|semaine)\b", " par semaine", s)
        s = re.sub(r"(?<![\d.,])(\d+)[.,](\d+)(?![\d.,]*\d)", _fr_decimal, s)
        s = re.sub(r"\bet/ou\b", "et ou", s)
    else:
        s = re.sub(r"\s?/\s?day\b", " a day", s)
        s = re.sub(r"\s?/\s?week\b", " a week", s)
        s = re.sub(r"\band/or\b", "and or", s)
    s = re.sub(r"(?<![\w.,])(\d+)\s?x(?=[\s/,.;]|$)", r"\1 " + ("fois" if fr else "times"), s)
    s = re.sub(r"(?<=[^\W\d_])/(?=[^\W\d_])", " ou " if fr else " or ", s)     # matin/soir
    s = re.sub(r"\s*&\s*", " et " if fr else " and ", s)
    return re.sub(r"[ \t]{2,}", " ", s).strip()
