"""Sentence-level claim extraction from a draft email body."""
from __future__ import annotations

import re

from app.generation.facts import split_sentences

GREETING_RE = re.compile(r"^\s*(?:hi|hello|hey|dear|good (?:morning|afternoon|evening))\b[^\n]*?,?\s*$", re.I)
CLOSING_RE = re.compile(
    r"^\s*(?:best regards|kind regards|warm regards|regards|best wishes|best|sincerely|yours sincerely|thanks|thank you|cheers|many thanks|respectfully)\s*[,.!]?\s*$", re.I)


def split_draft(body: str) -> dict:
    """Return {'greeting': str|None, 'content': [lines], 'closing': [lines]}."""
    lines = body.replace("\r\n", "\n").split("\n")
    greeting = None
    i = 0
    while i < len(lines) and not lines[i].strip():
        i += 1
    if i < len(lines) and GREETING_RE.match(lines[i]) and len(lines[i]) < 80:
        greeting = lines[i].strip()
        i += 1
    close_at = None
    for j in range(len(lines) - 1, i - 1, -1):
        if CLOSING_RE.match(lines[j]):
            close_at = j
            break
    content = lines[i:close_at] if close_at is not None else lines[i:]
    closing = lines[close_at:] if close_at is not None else []
    return {"greeting": greeting, "content": content, "closing": closing}


def extract_claims_from_draft(body_text: str) -> list:
    """Sentences of the content section (greeting, closing and signature removed)."""
    parts = split_draft(body_text)
    text = "\n".join(parts["content"])
    return [s for s in split_sentences(text) if len(s) > 3]
