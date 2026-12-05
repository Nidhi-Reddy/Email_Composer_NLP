"""Command analysis.

`analyze_user_command` is the deterministic rule-based BASELINE analyser. The
LLM analyser in `llm_analyzer.py` returns the same schema and is selected with
NLP_BACKEND=llm. Both are evaluated on the labelled command set (see
app/evaluation), so the rule baseline is the thing the LLM has to beat.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Optional, Sequence

from app.core.records import ContactRecord
from app.nlp import recipient as recip
from app.nlp.date_parser import parse_deadline

INTENTS = [
    "Follow-up Request", "Status Request", "Deadline Reminder", "Meeting Request",
    "Task Assignment", "Information Request", "Review Request", "Client Update", "Appreciation", "General Inquiry",
]

# (intent, patterns) in priority order
_INTENT_RULES = [
    ("Appreciation", [r"\bthank", r"\bcongratulat", r"\bappreciat", r"\bgreat job\b", r"\bwell done\b"]),
    ("Follow-up Request", [r"\bfollow[\s-]?up\b", r"\bcheck (?:in )?(?:on|with)\b", r"\bcircle back\b", r"\bnudge\b", r"\bchase\b"]),
    ("Status Request", [r"\bstatus\b", r"\bupdate (?:on|me)\b", r"\bprogress\b", r"\bhow is\b", r"\bhow's\b", r"\bwhere are we\b"]),
    ("Deadline Reminder", [r"\bremind", r"\bdeadline\b", r"\bdue\b", r"\boverdue\b"]),
    ("Meeting Request", [r"\bmeet(?:ing)?\b", r"\bsync\b", r"\bschedule\b", r"\bcall\b", r"\bcatch up\b", r"\bset up (?:a )?(?:call|time)\b"]),
    ("Review Request", [r"\breview\b", r"\bfeedback\b", r"\blook (?:over|at)\b", r"\bproofread\b"]),
    ("Task Assignment", [r"\bassign\b", r"\bdelegate\b", r"\bplease (?:do|handle|take care)\b", r"\bdo (?:the )?(?:testing|task)\b", r"\bcan you (?:do|handle|take)\b"]),
    ("Information Request", [r"\bask (?:for|about|if|whether)\b", r"\brequest\b", r"\bsend (?:me )?(?:the )?(?:details|info|files?|report)\b", r"\bneed (?:the )?(?:details|info|report)\b", r"\bshare (?:the )?\w+"]),
    ("Client Update", [r"\bclient update\b", r"\breport to\b", r"\bkeep (?:him|her|them) (?:posted|updated)\b"]),
]

_ACTION_RULES = [
    (r"\bfollow[\s-]?up\b|\bcheck (?:in )?(?:on|with)\b|\bchase\b|\bnudge\b", "Follow up"),
    (r"\breview\b|\bfeedback\b|\blook over\b", "Review deliverable"),
    (r"\bschedule\b|\bmeet(?:ing)?\b|\bsync\b|\bcall\b", "Confirm meeting time"),
    (r"\bthank|\bappreciat|\bcongratulat", "Express appreciation"),
    (r"\bremind", "Remind about deadline"),
    (r"\bstatus\b|\bupdate\b|\bprogress\b", "Share latest status update"),
    (r"\bsend\b|\bshare\b|\breport\b", "Send required files/information"),
]

_TOPIC_RULES = [
    (r"\btesting\b|\bqa\b|\btest cases?\b|\bregression\b", "Testing and QA Activities"),
    (r"\bdashboard\b", "Dashboard Development"),
    (r"\bsprint\b", "Sprint Deliverables"),
    (r"\bcontract\b|\bdeal\b|\bagreement\b", "Contract Review"),
    (r"\brelease\b|\blaunch\b|\bdeployment\b", "Release Readiness"),
    (r"\bbudget\b|\binvoice\b|\bpayment\b", "Budget and Payments"),
]

_RECIP_VERBS = r"(?:mail|email|e-mail|message|ask|tell|remind|notify|ping|contact|write to|reach out to|send(?: an? (?:email|mail|message) to)?|thank|congratulate|update|follow up with|check with|check in with|let)"
_NOT_NAMES = {"him", "her", "them", "the", "a", "an", "for", "about", "to", "me", "us", "that", "this", "my", "our", "if", "whether", "on", "in", "know"}


def _intent(low: str) -> str:
    for name, pats in _INTENT_RULES:
        if any(re.search(p, low) for p in pats):
            return name
    return "General Inquiry"


def _action(low: str) -> str:
    for pat, name in _ACTION_RULES:
        if re.search(pat, low):
            return name
    return "Provide update"


def _topic(command: str, low: str) -> str:
    for pat, name in _TOPIC_RULES:
        if re.search(pat, low):
            return name
    m = re.search(r"\b(?:on|about|regarding|for|re)\s+(?:the\s+)?([a-z0-9][a-z0-9\s\-]*?)(?=\s+(?:by|before|until|today|tomorrow|tonight|next|this|in|at|asap|and)\b|[.,;!?]|$)", low)
    if m and m.group(1).strip() and m.group(1).strip() not in _NOT_NAMES:
        return m.group(1).strip().title()
    return "Project Activities"


def _regex_recipient(command: str) -> str:
    m = re.search(rf"\b{_RECIP_VERBS}\s+(?:to\s+)?([A-Z][a-z'’\-]+(?:\s+[A-Z][a-z'’\-]+)?)", command)
    if m:
        return m.group(1)
    m = re.search(rf"\b{_RECIP_VERBS}\s+(?:to\s+)?([a-zA-Z'’\-]+)", command, re.I)
    if m and m.group(1).lower() not in _NOT_NAMES:
        return m.group(1)
    m = re.search(r"\b(?:with|thank|congratulate)\s+([A-Z][a-z'’\-]+(?:\s+[A-Z][a-z'’\-]+)?)", command)
    if m:
        return m.group(1)
    return ""


def analyze_user_command(command: str, contacts: Optional[Sequence[ContactRecord]] = None,
                         *, now: Optional[datetime] = None, tz: Optional[str] = None) -> dict:
    low = command.lower()
    contacts = list(contacts or [])
    intent = _intent(low)
    action = _action(low)
    topic = _topic(command, low)
    date_info = parse_deadline(command, now=now, tz=tz)

    # Recipient: contact-book match anywhere in the text first (handles lower
    # case names, "ask rahul"), then the capitalised-name regex as a fallback.
    recipient_query = ""
    resolution = None
    if contacts:
        in_text = recip.find_in_text(command, contacts)
        if in_text:
            distinct = {(m.contact.name, m.contact.email) for m in in_text if m.confidence >= in_text[0].confidence - recip.AMBIGUITY_MARGIN}
            recipient_query = in_text[0].contact.name if len(distinct) == 1 else _regex_recipient(command)
    if not recipient_query:
        recipient_query = _regex_recipient(command)

    urgency = "Medium"
    if re.search(r"\b(today|urgent|asap|immediately|critical|eod|right away|tonight)\b", low):
        urgency = "High"
    elif re.search(r"\b(whenever|this week|next week|no rush|when you can|low priority)\b", low):
        urgency = "Low"

    tone = "Professional"
    if re.search(r"\bfirm(?:ly)?\b|\bstrict(?:ly)?\b|\bstern\b", low) or (urgency == "High" and intent in ("Deadline Reminder", "Follow-up Request", "Task Assignment")):
        tone = "Firm"
    elif re.search(r"\bfriendl(?:y|ier)\b|\bcasual(?:ly)?\b|\bgentl(?:e|y)\b|\bwarm\b", low):
        tone = "Friendly"

    constraints = []
    if date_info["resolved_date"]:
        constraints.append(f"Deadline: {date_info['resolved_datetime']}")
    if urgency == "High":
        constraints.append("High urgency request")

    stop = {"mail", "email", "ask", "tell", "with", "that", "this", "from", "have", "please", "send", "about", "would", "could", "should"}
    keywords = [w for w in re.findall(r"[a-z0-9]+", low) if len(w) > 3 and w not in stop]

    return {
        "analyzer": "rules",
        "raw_command": command,
        "intent": intent,
        "recipient": recipient_query or "Unknown Recipient",
        "recipient_query": recipient_query,
        "action": action,
        "topic": topic,
        "deadline_expression": date_info["raw_expression"],
        "resolved_deadline": date_info["resolved_datetime"],
        "deadline_iso": date_info["resolved_date"],
        "deadline_time": date_info["time_of_day"],
        "urgency": urgency,
        "requested_tone": tone,
        "constraints": constraints,
        "keywords": keywords,
        "expected_outcome": f"Send {intent.lower()} to {recipient_query or 'recipient'} regarding {topic}"
                            + (f" by {date_info['resolved_datetime']}" if date_info["resolved_date"] else ""),
    }
