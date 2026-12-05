"""Context-scoped retrieval.

`retrieve_context_evidence` accepts a ScopedData - the only way to obtain one
is through a repository bound to a single context - so there is no code path
here that can read another context's rows."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, Sequence

from app.config import settings
from app.context.index import IndexRegistry
from app.context.ranker import RankingConfig, rank_evidence
from app.core.records import ScopedData, ScopeViolation
from app.nlp.recipient import RecipientResolution

_DEFAULT_REGISTRY = IndexRegistry()
_default_cfg: Optional[RankingConfig] = None


def default_registry() -> IndexRegistry:
    return _DEFAULT_REGISTRY


def get_default_registry_with_dense() -> IndexRegistry:
    """Lazily attach the dense encoder when EMBEDDING_MODEL is configured."""
    if settings.EMBEDDING_MODEL and _DEFAULT_REGISTRY.dense is None:
        from app.context.index import SentenceTransformerEncoder
        _DEFAULT_REGISTRY.dense = SentenceTransformerEncoder(settings.EMBEDDING_MODEL)
        _DEFAULT_REGISTRY.dense_min = settings.DENSE_MIN_SIM
        _DEFAULT_REGISTRY.invalidate()
    return _DEFAULT_REGISTRY


def ranking_config() -> RankingConfig:
    global _default_cfg
    if _default_cfg is None:
        _default_cfg = RankingConfig.load(settings.RANKING_CONFIG)
    return _default_cfg


def build_query(command: str, nlp: dict) -> str:
    return " ".join(x for x in [command, nlp.get("topic", ""), nlp.get("action", "")] if x)


def retrieve_context_evidence(data: ScopedData, nlp_analysis: dict, resolution: RecipientResolution, *,
                              registry: Optional[IndexRegistry] = None, cfg: Optional[RankingConfig] = None,
                              now: Optional[datetime] = None, top_k: Optional[int] = None,
                              query_thread_id: str = "", rankers: Optional[Sequence[str]] = None) -> dict:
    registry = registry or _DEFAULT_REGISTRY
    cfg = cfg or ranking_config()
    top_k = top_k or settings.EVIDENCE_TOP_K
    cid = data.profile.id
    for e in data.emails:                      # defence in depth; ScopedData already enforces this
        if e.context_id != cid:
            raise ScopeViolation(f"email {e.id} is not in context {cid}")

    index = registry.get(cid, data.emails)
    hits = index.search(build_query(nlp_analysis.get("raw_command", ""), nlp_analysis), top_n=max(20, top_k * 4), rankers=rankers)
    recipient = {}
    if resolution.match:
        recipient = {"name": resolution.match.contact.name, "email": resolution.match.contact.email}
    ranked = rank_evidence(nlp_analysis, hits, recipient, now=now or datetime.now(timezone.utc), cfg=cfg,
                           query_thread_id=query_thread_id)[:top_k]

    rname = resolution.match.contact.name if resolution.match else nlp_analysis.get("recipient", "")
    role = resolution.role
    role_source = "relationship" if role else ""
    if not role and resolution.match and resolution.match.contact.designation:
        role, role_source = resolution.match.contact.designation, "contact designation"
    return {
        "active_context": data.profile.as_dict(),
        "recipient_relationship": {
            "recipient_name": rname, "role": role, "role_source": role_source,
            "formality_level": resolution.formality_level or data.profile.formality_pref,
            "confidence": round(resolution.match.confidence, 3) if resolution.match else 0.0,
            "resolution": resolution.as_dict(),
        },
        "retrieved_evidence": ranked,
        "total_historical_messages": len(data.emails),
        "retrieval": {"method": "BM25 + TF-IDF" + (" + dense" if registry.dense else "") + " fused with RRF",
                      "ranking_weights_source": cfg.weights_source, "decay": cfg.decay,
                      "scope": cid, "candidates_considered": len(hits)},
    }
