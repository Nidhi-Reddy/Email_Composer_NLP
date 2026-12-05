"""LLM-based command analysis with strict schema validation.

Dates are NOT computed by the model: it returns the deadline *expression* and
the deterministic parser resolves it against the reference time. Failures raise
AnalyzerError - there is no silent fall-back to the rule-based analyser."""
from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Optional, Sequence

from app.core.records import ContactRecord
from app.generation.providers import LLMProvider, ProviderError
from app.nlp.analyzer import INTENTS, analyze_user_command
from app.nlp.date_parser import parse_deadline

URGENCY = ("Low", "Medium", "High")
TONES = ("Professional", "Friendly", "Firm")


class AnalyzerError(RuntimeError):
    pass


def build_prompt(command: str, contacts: Sequence[ContactRecord]) -> str:
    names = ", ".join(sorted({c.name for c in contacts})) or "(none)"
    return f"""Extract the structure of this email-writing command. Respond with JSON only.

Command: {json.dumps(command)}
Known contacts in the active context: {names}

Schema:
{{"intent": one of {json.dumps(INTENTS)},
  "recipient": "the person to email, exactly as written or the matching contact name; \\"\\" if none or only a pronoun",
  "action": "short verb phrase for what the email asks the recipient to do",
  "topic": "short noun phrase",
  "deadline_expression": "the deadline phrase copied from the command, or \\"\\" if there is none",
  "urgency": one of {json.dumps(URGENCY)},
  "tone": one of {json.dumps(TONES)}}}"""


def validate(obj: dict) -> dict:
    if not isinstance(obj, dict):
        raise ValueError("not an object")
    out = {}
    for key, allowed in (("intent", INTENTS), ("urgency", URGENCY), ("tone", TONES)):
        if obj.get(key) not in allowed:
            raise ValueError(f"'{key}' must be one of {list(allowed)}, got {obj.get(key)!r}")
        out[key] = obj[key]
    for key in ("recipient", "action", "topic", "deadline_expression"):
        if not isinstance(obj.get(key), str):
            raise ValueError(f"'{key}' must be a string")
        out[key] = obj[key].strip()
    if not out["topic"] or not out["action"]:
        raise ValueError("'topic' and 'action' must be non-empty")
    return out


def analyze_with_llm(command: str, contacts: Sequence[ContactRecord], provider: LLMProvider, *,
                     now: Optional[datetime] = None, tz: Optional[str] = None,
                     temperature: float = 0.0, seed: Optional[int] = 42, timeout: float = 20.0) -> dict:
    try:
        raw = provider.complete_json(build_prompt(command, contacts), temperature=temperature, seed=seed, timeout=timeout)
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
        fields = validate(json.loads(raw))
    except (ProviderError, ValueError) as err:
        raise AnalyzerError(f"LLM analysis failed: {err}") from err
    # reuse the rule analyser for everything the model does not own (keywords, constraints, ...)
    base = analyze_user_command(command, contacts, now=now, tz=tz)
    expr = fields["deadline_expression"]
    date_info = parse_deadline(expr or "", now=now, tz=tz)
    base.update({
        "analyzer": f"llm:{provider.name}/{provider.model}",
        "intent": fields["intent"], "action": fields["action"], "topic": fields["topic"],
        "recipient": fields["recipient"] or "Unknown Recipient", "recipient_query": fields["recipient"],
        "urgency": fields["urgency"], "requested_tone": fields["tone"],
        "deadline_expression": date_info["raw_expression"], "resolved_deadline": date_info["resolved_datetime"],
        "deadline_iso": date_info["resolved_date"], "deadline_time": date_info["time_of_day"],
    })
    return base
