"""Turns the many ways people write a date, an amount, a gender or a relation into one."""

import re
from datetime import date, datetime, timedelta

MONTHS = {
    name: number
    for number, names in enumerate(
        [
            ("jan", "january"),
            ("feb", "february"),
            ("mar", "march"),
            ("apr", "april"),
            ("may",),
            ("jun", "june"),
            ("jul", "july"),
            ("aug", "august"),
            ("sep", "sept", "september"),
            ("oct", "october"),
            ("nov", "november"),
            ("dec", "december"),
        ],
        start=1,
    )
    for name in names
}

RELATIONSHIPS = {
    "Self": ("self", "employee", "emp", "member", "primary", "insured", "proposer", "main member"),
    "Spouse": ("spouse", "wife", "husband", "partner"),
    "Son": ("son",),
    "Daughter": ("daughter",),
    "Child": ("child", "kid"),
    "Father": ("father", "dad"),
    "Mother": ("mother", "mom", "mum"),
    "Father-in-law": ("father in law", "fil"),
    "Mother-in-law": ("mother in law", "mil"),
    "Brother": ("brother",),
    "Sister": ("sister",),
}
_RELATION_LOOKUP = {alias: name for name, aliases in RELATIONSHIPS.items() for alias in aliases}

GENDERS = {
    "Male": ("m", "male", "man", "boy"),
    "Female": ("f", "female", "woman", "girl"),
    "Other": ("o", "other", "transgender", "trans"),
}
_GENDER_LOOKUP = {alias: name for name, aliases in GENDERS.items() for alias in aliases}

# excel counts days from 30 Dec 1899
_EXCEL_EPOCH = date(1899, 12, 30)


def is_blank(value):
    return value is None or str(value).strip() == ""


def clean_text(value):
    if is_blank(value):
        return None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return re.sub(r"\s+", " ", str(value)).strip()


def _key(value):
    return re.sub(r"[^a-z ]", " ", str(value).lower()).split()


def normalize_relationship(value):
    if is_blank(value):
        return None
    return _RELATION_LOOKUP.get(" ".join(_key(value)))


def normalize_gender(value):
    if is_blank(value):
        return None
    return _GENDER_LOOKUP.get(" ".join(_key(value)))


def _year(text):
    year = int(text)
    if len(text) == 2:
        # a two digit year in a date of birth: 88 is 1988, 05 is 2005
        year += 2000 if year <= date.today().year % 100 else 1900
    return year


def _safe_date(year, month, day):
    try:
        return date(year, month, day)
    except ValueError:
        return None


def parse_date(value, order="DMY"):
    """A date cell, an excel serial number or text such as 21/07/1987, 1987-07-21,
    21.07.1987, 14-Feb-1993 or Feb 14, 1993. None when it can't be read."""
    if is_blank(value):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)):
        if 1 < value < 80000:
            return _EXCEL_EPOCH + timedelta(days=int(value))
        return None

    text = str(value).strip().lower()
    text = re.sub(r"[t ]\d{1,2}:\d{2}(:\d{2})?.*$", "", text)

    named = re.fullmatch(r"(\d{1,2})[\s\-/.]*([a-z]{3,9})[\s\-/.,]*(\d{2}|\d{4})", text)
    if named and named.group(2) in MONTHS:
        return _safe_date(_year(named.group(3)), MONTHS[named.group(2)], int(named.group(1)))
    named = re.fullmatch(r"([a-z]{3,9})[\s\-/.]*(\d{1,2})[\s,]+(\d{4})", text)
    if named and named.group(1) in MONTHS:
        return _safe_date(int(named.group(3)), MONTHS[named.group(1)], int(named.group(2)))

    numbers = re.fullmatch(r"(\d{1,4})[\-/.\s](\d{1,2})[\-/.\s](\d{1,4})", text)
    if not numbers:
        if re.fullmatch(r"\d{8}", text):
            return _safe_date(int(text[:4]), int(text[4:6]), int(text[6:]))
        return None
    first, second, third = numbers.groups()
    if len(first) == 4 or order == "YMD":
        return _safe_date(_year(first), int(second), int(third))
    day, month = (int(first), int(second)) if order == "DMY" else (int(second), int(first))
    parsed = _safe_date(_year(third), month, day)
    if parsed is None:
        # 13/05 in a month-first column is still a real date the other way round
        parsed = _safe_date(_year(third), day, month)
    return parsed


def parse_amount(value):
    """300000, "3,00,000", "Rs. 3,00,000", "3L", "5 Lakhs", "1.5 cr", "50k" -> a number."""
    if is_blank(value):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).lower().replace(",", "").replace("₹", "")
    text = re.sub(r"\b(rs|inr|usd)\b\.?", "", text).strip()
    match = re.fullmatch(r"([\d.]+)\s*(l|lac|lacs|lakh|lakhs|cr|crore|crores|k)?", text)
    if not match:
        return None
    try:
        number = float(match.group(1))
    except ValueError:
        return None
    unit = match.group(2) or ""
    if unit.startswith("l"):
        number *= 100_000
    elif unit.startswith("c"):
        number *= 10_000_000
    elif unit == "k":
        number *= 1000
    return number


def age_on(born, today):
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def format_amount(value):
    """Indian grouping for messages: 158700 -> 1,58,700, 17800.5 -> 17,800.50"""
    negative = value < 0
    whole, _, fraction = f"{abs(value):.2f}".partition(".")
    if len(whole) > 3:
        head, tail = whole[:-3], whole[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        groups.insert(0, head)
        whole = ",".join(groups + [tail])
    text = whole if fraction == "00" else f"{whole}.{fraction}"
    return f"-{text}" if negative else text
