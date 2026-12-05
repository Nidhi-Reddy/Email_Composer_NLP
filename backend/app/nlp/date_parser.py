"""Deadline expression parser.

Resolves against an explicit reference time (`now`) in an explicit timezone, so
results are reproducible and testable. Supported:
  today / tonight / eod / cob / end of day, tomorrow, day after tomorrow,
  [this|next|on|by] <weekday>, next week, end of week / eow, end of month / eom,
  in N hours|days|weeks, ISO dates, "Oct 30", "30th October", "10/30[/2026]",
  and an optional time of day ("at 5pm", "17:30").

Semantics (documented because they are choices):
  * bare "<weekday>" or "next <weekday>"  -> next occurrence strictly after today
  * "this <weekday>"                      -> that weekday this week, today included
  * "next week"                           -> Monday of the following week
  * "end of week" / "eow"                 -> this Friday (next Friday if past Friday)
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], 1)}
MONTH_ABBR = {k[:3]: v for k, v in MONTHS.items()}
MONTH_ABBR["sept"] = 9
WEEKDAYS = {d: i for i, d in enumerate(
    ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])}
WEEKDAY_ABBR = {"mon": 0, "tue": 1, "tues": 1, "wed": 2, "thu": 3, "thur": 3, "thurs": 3,
                "fri": 4, "sat": 5, "sun": 6}

_MONTH_NAMES = "|".join(sorted(list(MONTHS) + list(MONTH_ABBR), key=len, reverse=True))
_WD_NAMES = "|".join(sorted(list(WEEKDAYS) + list(WEEKDAY_ABBR), key=len, reverse=True))

_TIME_RE = re.compile(r"\b(?:at\s+)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b|\b(?:at\s+)?([01]?\d|2[0-3]):([0-5]\d)\b", re.I)


def _now(now: Optional[datetime], tz: Optional[str]) -> datetime:
    zone = ZoneInfo(tz) if tz else None
    if now is None:
        return datetime.now(zone) if zone else datetime.now().astimezone()
    if now.tzinfo is None and zone:
        return now.replace(tzinfo=zone)
    return now


def _label(d: date, today: date) -> str:
    delta = (d - today).days
    rel = {0: "Today", 1: "Tomorrow"}.get(delta)
    if rel is None:
        rel = d.strftime("%A") if 0 < delta < 7 else (f"In {delta} days" if delta > 0 else "Past")
    return f"{d.isoformat()} ({rel})"


def _parse_time(text: str):
    m = _TIME_RE.search(text)
    if not m:
        return None
    if m.group(3):
        h, mi, ap = int(m.group(1)), int(m.group(2) or 0), m.group(3).lower()
        if not 1 <= h <= 12 or mi > 59:
            return None
        h = h % 12 + (12 if ap == "pm" else 0)
        return h, mi
    return int(m.group(4)), int(m.group(5))


def _next_weekday(today: date, wd: int, *, include_today: bool) -> date:
    ahead = (wd - today.weekday()) % 7
    if ahead == 0 and not include_today:
        ahead = 7
    return today + timedelta(days=ahead)


def find_dates(text: str, now: Optional[datetime] = None, tz: Optional[str] = None) -> list:
    """Return every absolute date written in `text` as (date, matched_text).
    Relative expressions are NOT resolved here (used by the verifier to compare
    dates written in drafts/evidence)."""
    ref = _now(now, tz)
    today = ref.date()
    out = []
    for m in re.finditer(r"\b(\d{4})-(\d{2})-(\d{2})\b", text):
        try:
            out.append((date(int(m.group(1)), int(m.group(2)), int(m.group(3))), m.group(0)))
        except ValueError:
            pass
    for m in re.finditer(rf"\b({_MONTH_NAMES})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(\d{{4}}))?\b", text, re.I):
        mon = MONTHS.get(m.group(1).lower()) or MONTH_ABBR.get(m.group(1).lower()[:4]) or MONTH_ABBR.get(m.group(1).lower()[:3])
        out.append(_mk(mon, int(m.group(2)), m.group(3), today, m.group(0)))
    for m in re.finditer(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTH_NAMES})\.?(?:,?\s+(\d{{4}}))?\b", text, re.I):
        mon = MONTHS.get(m.group(2).lower()) or MONTH_ABBR.get(m.group(2).lower()[:4]) or MONTH_ABBR.get(m.group(2).lower()[:3])
        out.append(_mk(mon, int(m.group(1)), m.group(3), today, m.group(0)))
    for m in re.finditer(r"(?<![\d./-])(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?![\d/])(?!\s*(?:of\b|hours?\b|days?\b|weeks?\b|%|done\b|way\b))", text):
        mon, day = int(m.group(1)), int(m.group(2))   # month/day (US) order
        yr = m.group(3)
        if yr and len(yr) == 2:
            yr = "20" + yr
        out.append(_mk(mon, day, yr, today, m.group(0)))
    return [x for x in out if x]


def _mk(mon, day, yr, today: date, matched: str):
    if not mon:
        return None
    try:
        if yr:
            return date(int(yr), mon, day), matched
        d = date(today.year, mon, day)
        if d < today - timedelta(days=1):       # bare "Mar 3" written in October means next year
            d = date(today.year + 1, mon, day)
        return d, matched
    except ValueError:
        return None


def parse_deadline(text: str, now: Optional[datetime] = None, tz: Optional[str] = None) -> dict:
    ref = _now(now, tz)
    today = ref.date()
    low = text.lower()
    expr, resolved = None, None

    abs_dates = find_dates(text, ref)
    if abs_dates:
        resolved, expr = abs_dates[0][0], abs_dates[0][1]
    elif re.search(r"\bday after tomorrow\b", low):
        resolved, expr = today + timedelta(days=2), "day after tomorrow"
    elif re.search(r"\btomorrow\b", low):
        resolved, expr = today + timedelta(days=1), "tomorrow"
    elif re.search(r"\b(today|tonight|eod|cob|end of (?:the )?day|close of business)\b", low):
        expr = re.search(r"\b(today|tonight|eod|cob|end of (?:the )?day|close of business)\b", low).group(1)
        resolved = today
    elif re.search(r"\b(?:end of (?:the )?week|eow)\b", low):
        expr = "end of week"
        resolved = _next_weekday(today, 4, include_today=True)
    elif re.search(r"\b(?:end of (?:the )?month|eom)\b", low):
        expr = "end of month"
        nxt = date(today.year + (today.month == 12), today.month % 12 + 1, 1)
        resolved = nxt - timedelta(days=1)
    elif re.search(r"\bnext week\b", low):
        expr = "next week"
        resolved = today + timedelta(days=7 - today.weekday())
    else:
        m = re.search(rf"\b(this|next)\s+({_WD_NAMES})\b", low)
        if m:
            wd = WEEKDAYS.get(m.group(2)) if m.group(2) in WEEKDAYS else WEEKDAY_ABBR[m.group(2)]
            resolved = _next_weekday(today, wd, include_today=(m.group(1) == "this"))
            expr = m.group(0)
        else:
            m = re.search(rf"\b(?:on|by|before|until|till|due)?\s*({_WD_NAMES})\b", low)
            if m and (m.group(1) in WEEKDAYS or m.group(1) in WEEKDAY_ABBR) and re.search(
                    rf"\b(?:on|by|before|until|till|due|for)\s+(?:this\s+|next\s+)?{m.group(1)}\b", low):
                wd = WEEKDAYS.get(m.group(1)) if m.group(1) in WEEKDAYS else WEEKDAY_ABBR[m.group(1)]
                resolved = _next_weekday(today, wd, include_today=False)
                expr = m.group(1)
            else:
                m = re.search(r"\bin\s+(\d+)\s+(hour|day|week)s?\b", low)
                if m:
                    n, unit = int(m.group(1)), m.group(2)
                    if unit == "hour":
                        resolved = (ref + timedelta(hours=n)).date()
                    else:
                        resolved = today + timedelta(days=n * (7 if unit == "week" else 1))
                    expr = m.group(0)

    t = _parse_time(text)
    result = {
        "raw_expression": expr or "Not specified",
        "resolved_date": resolved.isoformat() if resolved else None,
        "resolved_datetime": _label(resolved, today) if resolved else "Immediate / Not specified",
        "time_of_day": f"{t[0]:02d}:{t[1]:02d}" if t and resolved else None,
        "reference_time": ref.isoformat(),
        "timezone": str(ref.tzinfo) if ref.tzinfo else "",
        # kept for API compatibility with the previous version
        "system_timestamp": ref.isoformat(),
    }
    return result


# backwards-compatible alias
parse_relative_date = parse_deadline
