"""Multi-signal evidence ranking.

Signals are general (no query- or demo-specific strings):
  semantic   fused lexical/dense relevance from the scoped index
  intent     candidate email intent vs. parsed command intent
  entity     coverage of the command's content terms by the candidate text
  temporal   recency (decay mode is configurable: exponential | linear | none)
  thread     same thread as the query's thread if one is given; otherwise the
             best semantic score inside the candidate's own thread
  recipient  candidate was sent to / by the resolved recipient contact
  action     overlap between the parsed action's verbs and the candidate text

A signal that cannot be computed is reported as None and EXCLUDED from the
weighted mean (weights renormalised). It is never replaced by a made-up
constant. The default weights are hand-set and flagged as such; use
`learn_weights` (see app.evaluation) to fit them on labelled data.
"""
from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from app.context.index import Hit
from app.core.text import tokenize

log = logging.getLogger(__name__)

SIGNALS = ("semantic", "intent", "entity", "temporal", "thread", "recipient", "action")

# Intents that are close enough to count as a partial match.
_INTENT_GROUPS = [
    {"follow-up request", "status request", "status update", "deadline reminder"},
    {"task assignment", "information request"},
    {"meeting request"},
]


@dataclass
class RankingConfig:
    weights: dict = field(default_factory=lambda: {
        "semantic": 0.35, "intent": 0.15, "entity": 0.15, "temporal": 0.10,
        "thread": 0.10, "recipient": 0.10, "action": 0.05,
    })
    weights_source: str = "hand-set (not learned)"
    decay: str = "exponential"       # exponential | linear | none
    half_life_days: float = 30.0     # exponential decay half-life
    horizon_days: float = 90.0       # linear decay reaches 0 at this age

    def validate(self):
        if self.decay not in ("exponential", "linear", "none"):
            raise ValueError(f"unknown decay mode {self.decay!r}")
        unknown = set(self.weights) - set(SIGNALS)
        if unknown:
            raise ValueError(f"unknown signals in weights: {sorted(unknown)}")
        if any(w < 0 for w in self.weights.values()):
            raise ValueError("weights must be non-negative")
        if not any(self.weights.get(s, 0) > 0 for s in SIGNALS):
            raise ValueError("at least one weight must be positive")

    @classmethod
    def load(cls, path: Optional[Path]) -> "RankingConfig":
        cfg = cls()
        if path and Path(path).exists():
            data = json.loads(Path(path).read_text())
            cfg = cls(weights=data["weights"], weights_source=data.get("source", "loaded from file"),
                      decay=data.get("decay", "exponential"),
                      half_life_days=data.get("half_life_days", 30.0),
                      horizon_days=data.get("horizon_days", 90.0))
        cfg.validate()
        return cfg

    def save(self, path: Path):
        Path(path).write_text(json.dumps({
            "weights": self.weights, "source": self.weights_source, "decay": self.decay,
            "half_life_days": self.half_life_days, "horizon_days": self.horizon_days}, indent=2))


def parse_timestamp(ts: str) -> Optional[datetime]:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(ts)
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _temporal(ts: str, now: datetime, cfg: RankingConfig, email_id: str) -> Optional[float]:
    dt = parse_timestamp(ts)
    if dt is None:
        log.warning("unparseable timestamp %r on email %s; temporal signal omitted", ts, email_id)
        return None
    age = max(0.0, (now - dt).total_seconds() / 86400.0)
    if cfg.decay == "none":
        return 1.0
    if cfg.decay == "linear":
        return max(0.0, 1.0 - age / cfg.horizon_days)
    return math.exp(-math.log(2) * age / cfg.half_life_days)


def _intent(cand: str, wanted: str) -> Optional[float]:
    if not wanted or not cand:
        return None
    c, w = cand.strip().lower(), wanted.strip().lower()
    if c == w:
        return 1.0
    for g in _INTENT_GROUPS:
        if c in g and w in g:
            return 0.5
    return 0.0


def _name_variants(recipient: dict) -> set:
    out = set()
    if recipient.get("email"):
        out.add(recipient["email"].lower())
    return out


def rank_evidence(nlp: dict, hits: Sequence[Hit], recipient: Optional[dict] = None,
                  *, now: Optional[datetime] = None, cfg: Optional[RankingConfig] = None,
                  query_thread_id: str = "") -> list:
    cfg = cfg or RankingConfig()
    cfg.validate()
    now = now or datetime.now(timezone.utc)
    recipient = recipient or {}
    intent = nlp.get("intent", "")
    keywords = {t for t in tokenize(" ".join(nlp.get("keywords", [])))}
    topic_tokens = set(tokenize(nlp.get("topic", "")))
    action_tokens = set(tokenize(nlp.get("action", "")))
    recip_email = (recipient.get("email") or "").lower()
    recip_tokens = set(tokenize(recipient.get("name", ""), drop_stopwords=False))

    # best semantic score per thread among the retrieved hits
    thread_best: dict = {}
    for h in hits:
        t = h.email.thread_id
        if t:
            thread_best[t] = max(thread_best.get(t, 0.0), h.semantic)

    ranked = []
    for h in hits:
        e = h.email
        text_tokens = set(tokenize(e.text))

        if keywords or topic_tokens:
            wanted = keywords | topic_tokens
            entity = len(wanted & text_tokens) / len(wanted)
        else:
            entity = None

        if query_thread_id:
            thread = 1.0 if e.thread_id == query_thread_id else 0.0
        elif e.thread_id:
            thread = thread_best.get(e.thread_id, h.semantic)
        else:
            thread = None

        parties = f"{e.sender} {e.recipient}".lower()
        if recip_email:
            recipient_sig = 1.0 if recip_email in parties else 0.0
        elif recip_tokens:
            party_tokens = set(tokenize(parties, drop_stopwords=False))
            recipient_sig = 1.0 if recip_tokens & party_tokens else 0.0
        else:
            recipient_sig = None

        action = (len(action_tokens & text_tokens) / len(action_tokens)) if action_tokens else None

        signals = {
            "semantic": h.semantic,
            "intent": _intent(e.intent, intent),
            "entity": entity,
            "temporal": _temporal(e.timestamp, now, cfg, e.id),
            "thread": thread,
            "recipient": recipient_sig,
            "action": action,
        }
        num = den = 0.0
        for s, v in signals.items():
            w = cfg.weights.get(s, 0.0)
            if v is not None and w > 0:
                num += w * v
                den += w
        overall = num / den if den else 0.0

        ranked.append({
            "email_id": e.id, "subject": e.subject, "body": e.body, "sender": e.sender,
            "recipient": e.recipient, "timestamp": e.timestamp, "thread_id": e.thread_id,
            "overall_score": round(overall, 4),
            "signal_breakdown": {k: (None if v is None else round(v, 4)) for k, v in signals.items()},
            "retrieval_components": {k: round(v, 4) for k, v in h.components.items()},
            "weights_source": cfg.weights_source,
        })

    ranked.sort(key=lambda r: (-r["overall_score"], r["email_id"]))
    return ranked
