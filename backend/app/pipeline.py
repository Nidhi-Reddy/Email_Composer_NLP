"""The composition pipeline, independent of FastAPI and of the database.

    analyse -> resolve recipient -> scoped retrieval + ranking -> template ->
    typed fact set -> generation -> verification

`compose` receives a ScopedData (one context only) and the template list, so it
cannot read any other context. Each stage's latency is recorded."""
from __future__ import annotations

import time
from datetime import datetime
from typing import Optional, Sequence

from app.config import settings
from app.context.index import IndexRegistry
from app.context.ranker import RankingConfig
from app.context.retriever import retrieve_context_evidence
from app.core.records import ScopedData
from app.generation.facts import FactualCoreError, construct_factual_core
from app.generation.generator import GenerationError, generate_email_drafts
from app.generation.providers import LLMProvider
from app.nlp import recipient as recip
from app.nlp.analyzer import analyze_user_command
from app.templates.selector import select_template
from app.verification.verifier import variant_consistency, verify_all_drafts


class RecipientError(ValueError):
    def __init__(self, code: str, message: str, candidates: Optional[list] = None):
        super().__init__(message)
        self.code, self.message, self.candidates = code, message, candidates or []


class _Timer:
    def __init__(self):
        self.ms: dict = {}

    def stage(self, name):
        timer = self

        class _Ctx:
            def __enter__(self_inner):
                self_inner.t = time.perf_counter()

            def __exit__(self_inner, *a):
                timer.ms[name] = round((time.perf_counter() - self_inner.t) * 1000, 2)
        return _Ctx()


def resolve_recipient(nlp: dict, data: ScopedData, *, override_name: Optional[str] = None,
                      override_email: Optional[str] = None) -> recip.RecipientResolution:
    contacts, rels = data.contacts, data.relationships
    if override_email:
        match = [c for c in contacts if c.email.lower() == override_email.lower()]
        if not match:
            raise RecipientError("unknown_contact", f"No contact with email {override_email!r} in this context.")
        res = recip.resolve(match[0].name, [c for c in contacts if c.email.lower() == override_email.lower()], rels)
        if res.status != "resolved":
            raise RecipientError("unknown_contact", "Could not resolve the selected contact.")
        return res
    query = (override_name or nlp.get("recipient_query") or "").strip()
    if not query and nlp.get("recipient") not in (None, "", "Unknown Recipient"):
        query = nlp["recipient"]
    res = recip.resolve(query, contacts, rels, from_text=None if query else nlp.get("raw_command"))
    if res.status == "ambiguous":
        raise RecipientError("ambiguous_recipient",
                             f"'{query}' matches more than one contact in this context; please choose.",
                             res.as_dict()["candidates"])
    if res.status == "unresolved":
        if not query or query.lower() in recip.PRONOUNS or query == "Unknown Recipient":
            raise RecipientError("missing_recipient", "The command does not say who to email. Name the recipient.")
        # a named person who is not in this context's contact book: proceed, flagged as unverified
    return res


def compose(command: str, data: ScopedData, templates: Sequence[dict], *, recipient_override: Optional[str] = None,
            recipient_email: Optional[str] = None, tone_override: Optional[str] = None,
            template_override_id: Optional[str] = None, provider: Optional[LLMProvider] = None,
            registry: Optional[IndexRegistry] = None, ranking_cfg: Optional[RankingConfig] = None,
            nli=None, analyzer_provider: Optional[LLMProvider] = None, now: Optional[datetime] = None,
            cfg=settings, sleep=time.sleep) -> dict:
    timer = _Timer()
    with timer.stage("nlp"):
        if cfg.NLP_BACKEND == "llm":
            from app.nlp.llm_analyzer import analyze_with_llm
            from app.generation.generator import build_provider
            ap = analyzer_provider or build_provider(cfg)
            if ap is None:
                raise GenerationError("NLP_BACKEND=llm needs a configured LLM provider")
            nlp = analyze_with_llm(command, data.contacts, ap, now=now, tz=cfg.TIMEZONE or None)
        else:
            nlp = analyze_user_command(command, data.contacts, now=now, tz=cfg.TIMEZONE or None)
        if tone_override and tone_override != "Auto":
            nlp["requested_tone"] = tone_override

    with timer.stage("recipient_resolution"):
        resolution = resolve_recipient(nlp, data, override_name=recipient_override, override_email=recipient_email)
        if resolution.match:
            nlp["recipient"] = resolution.match.contact.name
        elif recipient_override:
            nlp["recipient"] = recipient_override

    with timer.stage("retrieval_and_ranking"):
        context_res = retrieve_context_evidence(data, nlp, resolution, registry=registry, cfg=ranking_cfg, now=now)
        evidence = context_res["retrieved_evidence"]

    with timer.stage("template_selection"):
        if template_override_id:
            chosen = [t for t in templates if t["id"] == template_override_id]
            if not chosen:
                raise ValueError(f"Unknown template {template_override_id!r}")
            template = select_template(chosen, nlp, context_res)
        else:
            template = select_template(templates, nlp, context_res)

    with timer.stage("fact_construction"):
        core = construct_factual_core(nlp, context_res, evidence, template, now=now)

    with timer.stage("generation"):
        gen = generate_email_drafts(command, nlp, context_res, core, template, provider=provider, cfg=cfg, sleep=sleep)

    with timer.stage("verification"):
        verified = verify_all_drafts(gen.drafts, core, evidence, template, nli=nli, now=now)
        consistency = variant_consistency(gen.drafts, now)

    return {
        "nlp_analysis": nlp, "context_info": context_res, "template_info": template, "factual_core": core,
        "draft_variants": verified, "variant_consistency": consistency, "generation_meta": gen.meta(),
        "stage_latency_ms": timer.ms,
    }
