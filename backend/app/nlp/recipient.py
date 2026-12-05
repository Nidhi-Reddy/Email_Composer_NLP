"""Recipient resolution against the active context's contact book.

Replaces `ILIKE %name%` lookups. Matching is on normalised tokens with an
explicit confidence, and ambiguity is surfaced instead of silently picking the
first row ("Rahul" must not match "Rahulan")."""
from __future__ import annotations

import difflib
import re
from dataclasses import dataclass, field
from typing import Optional, Sequence

from app.core.records import ContactRecord, RelationshipRecord

_HONORIFICS = {"mr", "mrs", "ms", "dr", "prof", "professor", "sir", "madam"}
PRONOUNS = {"him", "her", "them", "he", "she", "they", "it", "me", "us"}
AUTO_ACCEPT = 0.85       # confidence needed to accept a single match
AMBIGUITY_MARGIN = 0.10  # runner-up closer than this => ambiguous


def norm_name(name: str) -> list:
    toks = re.findall(r"[a-z]+", (name or "").lower())
    return [t for t in toks if t not in _HONORIFICS]


@dataclass
class RecipientMatch:
    contact: ContactRecord
    confidence: float
    reason: str


@dataclass
class RecipientResolution:
    status: str                      # resolved | ambiguous | unresolved
    query: str = ""
    match: Optional[RecipientMatch] = None
    candidates: list = field(default_factory=list)
    role: str = ""
    formality_level: str = ""
    role_confidence: float = 0.0

    def as_dict(self) -> dict:
        return {
            "status": self.status, "query": self.query,
            "contact": None if not self.match else {
                "name": self.match.contact.name, "email": self.match.contact.email,
                "designation": self.match.contact.designation},
            "confidence": 0.0 if not self.match else round(self.match.confidence, 3),
            "candidates": [{"name": c.contact.name, "email": c.contact.email,
                            "confidence": round(c.confidence, 3), "reason": c.reason}
                           for c in self.candidates],
            "role": self.role, "formality_level": self.formality_level,
            "role_confidence": round(self.role_confidence, 3),
        }


def score_contact(query: str, contact: ContactRecord) -> Optional[RecipientMatch]:
    q = norm_name(query)
    c = norm_name(contact.name)
    if not q or not c:
        return None
    if q == c:
        return RecipientMatch(contact, 1.0, "exact full-name match")
    if len(q) == 1:
        if q[0] == c[0]:
            return RecipientMatch(contact, 0.90, "first-name match")
        if q[0] == c[-1]:
            return RecipientMatch(contact, 0.80, "last-name match")
        ratio = difflib.SequenceMatcher(None, q[0], c[0]).ratio()
        if ratio >= 0.85 and abs(len(q[0]) - len(c[0])) <= 1:
            return RecipientMatch(contact, 0.60 * ratio, f"fuzzy first-name match ({ratio:.2f})")
        return None
    if set(q) <= set(c) or set(c) <= set(q):
        return RecipientMatch(contact, 0.92, "partial full-name match")
    ratio = difflib.SequenceMatcher(None, " ".join(q), " ".join(c)).ratio()
    if ratio >= 0.88:
        return RecipientMatch(contact, 0.60 * ratio, f"fuzzy full-name match ({ratio:.2f})")
    return None


def find_in_text(text: str, contacts: Sequence[ContactRecord]) -> list:
    """Find contacts mentioned anywhere in free text, case-insensitively, by
    full name, first name or last name as whole tokens."""
    toks = re.findall(r"[a-zA-Z]+", text)
    low = [t.lower() for t in toks]
    found: dict = {}
    for contact in contacts:
        parts = norm_name(contact.name)
        if not parts:
            continue
        full = " ".join(parts)
        joined = " ".join(low)
        if re.search(rf"\b{re.escape(full)}\b", joined):
            found[contact.name, contact.email] = RecipientMatch(contact, 1.0, "full name in command")
            continue
        for p in (parts[0], parts[-1]):
            if len(p) > 2 and p in low:
                conf = 0.90 if p == parts[0] else 0.80
                prev = found.get((contact.name, contact.email))
                if not prev or prev.confidence < conf:
                    found[contact.name, contact.email] = RecipientMatch(
                        contact, conf, "first-name in command" if p == parts[0] else "last-name in command")
    return sorted(found.values(), key=lambda m: -m.confidence)


def resolve(query: str, contacts: Sequence[ContactRecord],
            relationships: Sequence[RelationshipRecord], *, from_text: Optional[str] = None) -> RecipientResolution:
    """Resolve `query` (a recipient string) — or, if `from_text` is given and
    `query` is empty, search the command text for known contacts."""
    q = (query or "").strip()
    if q.lower() in PRONOUNS:
        return RecipientResolution("unresolved", q)
    if q:
        scored = [m for m in (score_contact(q, c) for c in contacts) if m]
        scored.sort(key=lambda m: -m.confidence)
    elif from_text:
        scored = find_in_text(from_text, contacts)
    else:
        return RecipientResolution("unresolved", q)

    # merge exact duplicates (same person row repeated)
    seen, uniq = set(), []
    for m in scored:
        key = (m.contact.name.lower(), m.contact.email.lower())
        if key not in seen:
            seen.add(key)
            uniq.append(m)
    scored = uniq

    if not scored:
        return RecipientResolution("unresolved", q)
    top = scored[0]
    if top.confidence < AUTO_ACCEPT:
        return RecipientResolution("ambiguous", q, candidates=scored[:5])
    if len(scored) > 1 and scored[1].confidence >= top.confidence - AMBIGUITY_MARGIN:
        return RecipientResolution("ambiguous", q, candidates=scored[:5])

    role, formality, rconf = "", "", 0.0
    top_norm = norm_name(top.contact.name)
    for r in relationships:
        if norm_name(r.contact_name) == top_norm:
            role, formality, rconf = r.role_or_relationship, r.formality_level, top.confidence
            break
    return RecipientResolution("resolved", q, match=top, candidates=scored[:5],
                               role=role, formality_level=formality, role_confidence=rconf)
