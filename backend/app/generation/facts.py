"""Typed, provenance-linked fact set (the "factual representation").

Every fact states WHO said it (source_type + source_id) and WHERE (the exact
span of text it came from). Facts extracted from retrieved evidence are
included, so the verifier can accept a legitimate reference to an earlier date
or commitment and reject an invented one. No defaults are invented: missing
sender/recipient data raises FactualCoreError."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Sequence

from app.core.entities import Entity, extract_entities

PLACEHOLDER_NAMES = {"", "user", "unknown", "unknown recipient", "n/a", "none"}
EXCERPT_CHARS = 600
MAX_EVIDENCE_IN_PROMPT = 3


class FactualCoreError(ValueError):
    """The fact set cannot be built honestly (missing sender, recipient, ...)."""


@dataclass
class Fact:
    id: str
    kind: str                    # sender | recipient | task | deadline | command | evidence
    subject: str
    relation: str
    value: str
    source_type: str             # context_profile | relationship | user_command | evidence
    source_id: str
    span: str = ""
    entities: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"id": self.id, "kind": self.kind, "subject": self.subject, "relation": self.relation,
                "value": self.value, "source_type": self.source_type, "source_id": self.source_id,
                "span": self.span, "entities": [e.as_dict() for e in self.entities]}

    @staticmethod
    def from_dict(d: dict) -> "Fact":
        return Fact(d["id"], d["kind"], d["subject"], d["relation"], d["value"], d["source_type"],
                    d["source_id"], d.get("span", ""), [Entity.from_dict(e) for e in d.get("entities", [])])

    def sentence(self) -> str:
        return f"{self.subject} {self.relation} {self.value}".strip()


def split_sentences(text: str) -> list:
    text = re.sub(r"[ \t]+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip() for p in parts if p and p.strip()]


def _clean_body(body: str) -> str:
    """Drop greetings/sign-offs from evidence bodies before sentence splitting."""
    lines = [ln for ln in body.splitlines()]
    keep = []
    for ln in lines:
        low = ln.strip().lower()
        if re.match(r"^(hi|hello|dear|hey)\b.*,\s*$", low) or re.match(r"^(regards|best|best regards|thanks|cheers|sincerely)\b[,.]?\s*$", low):
            continue
        keep.append(ln)
    return "\n".join(keep)


def build_facts(*, profile: dict, recipient: dict, nlp: dict, evidence: Sequence[dict],
                now: Optional[datetime] = None) -> list:
    sender_name = (profile.get("user_name") or "").strip()
    if sender_name.lower() in PLACEHOLDER_NAMES:
        raise FactualCoreError(
            f"Context '{profile.get('name', profile.get('id'))}' has no sender name configured; set it before composing.")
    recip_name = (recipient.get("name") or "").strip()
    if recip_name.lower() in PLACEHOLDER_NAMES:
        raise FactualCoreError("No recipient could be determined for this command.")
    topic = (nlp.get("topic") or "").strip()
    if not topic:
        raise FactualCoreError("No topic could be determined for this command.")

    facts: list = []

    def add(kind, subject, relation, value, source_type, source_id, span=""):
        f = Fact(f"F{len(facts) + 1}", kind, subject, relation, value, source_type, source_id, span,
                 extract_entities(span or value, now))
        facts.append(f)
        return f

    cid = profile.get("id", "")
    sender_desc = ", ".join(x for x in [profile.get("designation", ""), profile.get("organization", "")] if x)
    add("sender", sender_name, "is", sender_desc or "the sender", "context_profile", cid,
        f"{sender_name} {sender_desc}")
    role = recipient.get("role") or ""
    add("recipient", recip_name, "is addressed as",
        f"{recip_name}" + (f" ({role} in this context)" if role else ""), "relationship", cid,
        f"{recip_name} {role}")
    action, topic_s = nlp.get("action", ""), topic
    add("task", "Requested action", "is", f"{action} regarding {topic_s}", "user_command", "command",
        nlp.get("raw_command", ""))
    deadline_label = nlp.get("resolved_deadline", "")
    if nlp.get("deadline_iso"):
        span = nlp.get("raw_command", "")
        f = add("deadline", "Deadline", "is", f"{nlp['deadline_iso']}" + (f" at {nlp['deadline_time']}" if nlp.get("deadline_time") else ""),
                "user_command", "command", nlp.get("deadline_expression", ""))
        # the resolved ISO date is the canonical allowed value
        f.entities = [Entity("date", nlp["deadline_iso"], nlp["deadline_iso"])] + extract_entities(deadline_label, now)
        if nlp.get("deadline_time"):
            f.entities.append(Entity("time", nlp["deadline_time"], nlp["deadline_time"]))
    # entities written by the user in the command itself are allowed values
    cmd_entities = [e for e in extract_entities(nlp.get("raw_command", ""), now) if e.kind in ("money", "percent", "number", "identifier", "time")]
    if cmd_entities:
        f = add("command", "User command", "mentions", ", ".join(e.text for e in cmd_entities),
                "user_command", "command", nlp.get("raw_command", ""))
        f.entities = cmd_entities

    for n, ev in enumerate(evidence[:MAX_EVIDENCE_IN_PROMPT], 1):
        eid = ev.get("email_id", "")
        ts = (ev.get("timestamp") or "")[:10]
        meta = f"Email {eid} \"{ev.get('subject', '')}\" was sent by {ev.get('sender', '')} to {ev.get('recipient', '')}" + (f" on {ts}" if ts else "")
        f = add("evidence", f"E{n}", "metadata", meta, "evidence", eid, meta)
        f.entities = [Entity("date", ts, ts)] if re.match(r"\d{4}-\d{2}-\d{2}$", ts) else []
        for sent in split_sentences(_clean_body(ev.get("body", ""))):
            ents = extract_entities(sent, now)
            if ents:
                add("evidence", f"E{n}", "states", sent, "evidence", eid, sent)
    return facts


def evidence_excerpts(evidence: Sequence[dict]) -> list:
    out = []
    for n, ev in enumerate(evidence[:MAX_EVIDENCE_IN_PROMPT], 1):
        body = _clean_body(ev.get("body", "")).strip()
        if len(body) > EXCERPT_CHARS:
            body = body[:EXCERPT_CHARS].rsplit(" ", 1)[0] + " …"
        out.append({"citation_id": f"E{n}", "email_id": ev.get("email_id"), "subject": ev.get("subject"),
                    "sender": ev.get("sender"), "recipient": ev.get("recipient"),
                    "timestamp": ev.get("timestamp"), "excerpt": body, "score": ev.get("overall_score")})
    return out


def construct_factual_core(nlp_analysis: dict, context_info: dict, evidence_list: list,
                           template_info: dict, now: Optional[datetime] = None) -> dict:
    profile = context_info.get("active_context") or {}
    rel = context_info.get("recipient_relationship") or {}
    facts = build_facts(profile=profile,
                        recipient={"name": rel.get("recipient_name", ""), "role": rel.get("role", "")},
                        nlp=nlp_analysis, evidence=evidence_list, now=now)
    excerpts = evidence_excerpts(evidence_list)
    return {
        "sender": {"name": profile["user_name"], "role": profile.get("designation", ""),
                   "organization": profile.get("organization", ""), "email": profile.get("sender_email", "")},
        "recipient": {"name": rel["recipient_name"], "role_in_context": rel.get("role") or "",
                      "formality_level": rel.get("formality_level") or profile.get("formality_pref", ""),
                      "role_source": rel.get("role_source", "")},
        "task_details": {"intent": nlp_analysis.get("intent", ""), "action_required": nlp_analysis.get("action", ""),
                         "topic": nlp_analysis.get("topic", ""), "deadline": nlp_analysis.get("resolved_deadline", ""),
                         "deadline_iso": nlp_analysis.get("deadline_iso"), "urgency": nlp_analysis.get("urgency", "")},
        "selected_template": template_info.get("name", ""),
        "evidence_sources": [{"citation_id": x["citation_id"], "email_id": x["email_id"], "subject": x["subject"],
                              "key_fact": x["excerpt"][:160], "score": x["score"]} for x in excerpts],
        "evidence_excerpts": excerpts,
        "facts": [f.as_dict() for f in facts],
        "allowed_facts": [f"[{f.id}] {f.sentence()}" for f in facts],
    }
