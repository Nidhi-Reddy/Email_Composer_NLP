"""Structured entity extraction (money, percentages, dates, times, identifiers,
plain numbers). Used both to build the typed fact set and to check generated
drafts, so the two sides agree on what counts as "the same" value."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from app.core.text import stem
from app.nlp.date_parser import find_dates, WEEKDAYS, WEEKDAY_ABBR

_CURRENCY = {"$": "USD", "usd": "USD", "us$": "USD", "dollars": "USD", "dollar": "USD",
             "€": "EUR", "eur": "EUR", "euros": "EUR", "euro": "EUR",
             "£": "GBP", "gbp": "GBP", "pounds": "GBP",
             "₹": "INR", "rs": "INR", "inr": "INR", "rupees": "INR", "rupee": "INR"}
_MULT = {"k": 1e3, "m": 1e6, "mn": 1e6, "million": 1e6, "b": 1e9, "bn": 1e9, "billion": 1e9,
         "lakh": 1e5, "lakhs": 1e5, "crore": 1e7, "crores": 1e7}

_MONEY_PRE = re.compile(
    r"(?P<cur>US\$|[$€£₹]|\bUSD\b|\bEUR\b|\bGBP\b|\bINR\b|\bRs\.?)\s?(?P<num>\d[\d,]*(?:\.\d+)?)"
    r"(?:\s?(?P<mult>billion|million|crores?|lakhs?|bn|mn|[kKmMbB])\b)?", re.I)
_MONEY_POST = re.compile(
    r"(?P<num>\d[\d,]*(?:\.\d+)?)(?:\s?(?P<mult>billion|million|crores?|lakhs?|bn|mn|[kKmM])\b)?\s?"
    r"(?P<cur>dollars?|euros?|pounds|rupees?|USD|EUR|GBP|INR)\b", re.I)
_PERCENT = re.compile(r"(?P<num>\d+(?:\.\d+)?)\s?(?:%|percent\b)", re.I)
_TIME = re.compile(r"\b(?:(?P<h>\d{1,2})(?::(?P<m>\d{2}))?\s?(?P<ap>am|pm|a\.m\.|p\.m\.)|(?P<h24>[01]?\d|2[0-3]):(?P<m24>[0-5]\d))\b", re.I)
_IDENT_LABELS = r"(?:sprint|ref|reference|ticket|issue|bug|build|release|version|ver|phase|order|invoice|case|task|batch|milestone|iteration|po|pr|rev|project)"
_IDENT = re.compile(
    rf"(?i:\b{_IDENT_LABELS}\b[\s#:_-]*\d+(?:\.\d+)*)|\b[A-Za-z]{{1,6}}-\d+\b|(?i:\bv\d+(?:\.\d+)+\b)|(?i:\bq[1-4]\b)|(?<![\w&])#\d+")
_NUMBER = re.compile(r"(?<![\w.#/-])(?P<num>\d+(?:,\d{3})*(?:\.\d+)?)(?![\w/-])")
_REL_DATE = re.compile(r"\b(today|tonight|tomorrow|yesterday)\b", re.I)
_WD = re.compile(r"\b(" + "|".join(sorted(list(WEEKDAYS) + list(WEEKDAY_ABBR), key=len, reverse=True)) + r")\b", re.I)



@dataclass(frozen=True)
class Entity:
    kind: str           # money | percent | date | weekday | relative_date | time | identifier | number
    text: str
    value: str          # canonical form used for comparison
    extra: str = ""     # unit noun for numbers, currency for money
    start: int = 0
    end: int = 0

    def as_dict(self) -> dict:
        return {"kind": self.kind, "text": self.text, "value": self.value, "extra": self.extra}

    @staticmethod
    def from_dict(d: dict) -> "Entity":
        return Entity(d["kind"], d["text"], d["value"], d.get("extra", ""))


def _num(s: str) -> float:
    return float(s.replace(",", ""))


def _fmt(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".")


def _overlaps(taken, a, b) -> bool:
    return any(not (b <= s or a >= e) for s, e in taken)


def extract_entities(text: str, now: Optional[datetime] = None) -> list:
    taken: list = []
    out: list = []

    def add(kind, m_text, value, extra, a, b):
        if _overlaps(taken, a, b):
            return
        taken.append((a, b))
        out.append(Entity(kind, m_text, value, extra, a, b))

    for rx in (_MONEY_PRE, _MONEY_POST):
        for m in rx.finditer(text):
            cur = _CURRENCY.get(m.group("cur").lower().rstrip("."), m.group("cur").upper())
            v = _num(m.group("num")) * _MULT.get((m.group("mult") or "").lower(), 1.0)
            add("money", m.group(0), _fmt(v), cur, m.start(), m.end())
    for m in _PERCENT.finditer(text):
        add("percent", m.group(0), _fmt(_num(m.group("num"))), "", m.start(), m.end())

    # dates: absolute (ISO / month-name / numeric) located by span
    for d, matched in find_dates(text, now):
        for m in re.finditer(re.escape(matched), text):
            add("date", matched, d.isoformat(), "", m.start(), m.end())
            break

    for m in _TIME.finditer(text):
        if m.group("ap"):
            h = int(m.group("h")) % 12 + (12 if m.group("ap").lower().startswith("p") else 0)
            mi = int(m.group("m") or 0)
        else:
            h, mi = int(m.group("h24")), int(m.group("m24"))
        add("time", m.group(0), f"{h:02d}:{mi:02d}", "", m.start(), m.end())

    for m in _IDENT.finditer(text):
        raw = m.group(0)
        add("identifier", raw, re.sub(r"[\s_#-]+", " ", raw.lower()).strip(), "", m.start(), m.end())

    for m in _REL_DATE.finditer(text):
        add("relative_date", m.group(0), m.group(1).lower(), "", m.start(), m.end())
    for m in _WD.finditer(text):
        name = m.group(1).lower()
        full = next((k for k in WEEKDAYS if k == name), None)
        if full is None:
            idx = WEEKDAY_ABBR[name]
            full = next(k for k, v in WEEKDAYS.items() if v == idx)
        add("weekday", m.group(0), full, "", m.start(), m.end())

    for m in _NUMBER.finditer(text):
        tail = re.match(r"\s+(?:out of\s+\d+\s+)?([A-Za-z]+)", text[m.end():])
        unit = stem(tail.group(1).lower()) if tail else ""
        add("number", m.group(0), _fmt(_num(m.group("num"))), unit, m.start(), m.end())

    out.sort(key=lambda e: e.start)
    return out
