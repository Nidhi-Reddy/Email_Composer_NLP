"""Small, deterministic text utilities (tokenisation, light stemming)."""
from __future__ import annotations

import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

_TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = frozenset(ENGLISH_STOP_WORDS)


def stem(tok: str) -> str:
    """Very light suffix stripping. Consistent on both sides of a comparison,
    which is all the lexical matchers need."""
    if len(tok) > 5 and tok.endswith("ing"):
        return tok[:-3]
    if len(tok) > 4 and tok.endswith("ed"):
        return tok[:-2]
    if len(tok) > 3 and tok.endswith("s") and not tok.endswith(("ss", "us", "is")):
        return tok[:-1]
    return tok


def tokenize(text: str, *, drop_stopwords: bool = True) -> list:
    toks = _TOKEN_RE.findall((text or "").lower())
    if drop_stopwords:
        toks = [t for t in toks if t not in STOPWORDS]
    return [stem(t) for t in toks]
