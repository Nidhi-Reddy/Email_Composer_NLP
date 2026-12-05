"""LLM generation experiment (run with --with-llm and a configured provider).

Compares four systems on the same commands, each verified against the FULL system's
fact set (the ground-truth premises for that context):
  direct_llm       no evidence, profile facts only
  rag_all          evidence from a global index (no isolation)
  rag_filter       evidence from a global index filtered to the context after retrieval
  full             scoped retrieval + ranking + typed facts
Metrics: unsupported / contradicted claims per draft, foreign-context fact leakage, tone-variant
consistency, latency, prompt size. Hallucination here means "flagged by the verifier"; confirm
with human judgement on a sample before reporting it as a hallucination rate."""
from __future__ import annotations

import copy
import random
import time

from app.config import settings
from app.evaluation import metrics as M
from app.evaluation import suites as S
from app.generation.facts import FactualCoreError, construct_factual_core
from app.generation.generator import GenerationError, build_provider, generate_email_drafts
from app.pipeline import RecipientError
from app.templates.selector import select_template
from app.verification.verifier import variant_consistency, verify_draft_variant


def run_generation_suite(bench, systems, n: int = 30, provider=None, seed: int = 0) -> dict:
    provider = provider or build_provider(settings)
    if provider is None:
        return {"status": "not_run", "reason": "no LLM provider configured (GENERATOR=template)"}
    rng = random.Random(seed)
    ftok = {cid: S.foreign_tokens(bench, cid) for cid in bench.store.profiles}
    out = {k: {"unsupported": [], "contradicted": [], "leak": [], "consistent": [], "latency_ms": [], "prompt_chars": [], "failures": 0}
           for k in ("direct_llm", "rag_all", "rag_filter", "full")}
    cfg = copy.copy(settings)
    for q in rng.sample(bench.queries, min(n, len(bench.queries))):
        data, nlp, res = S._analysis(bench, q)
        if not res.match:
            continue
        from app.context.retriever import retrieve_context_evidence
        ctx = retrieve_context_evidence(data, nlp, res, registry=systems.registry, now=bench.now)
        tmpl = select_template(S._templates(), nlp, ctx)
        try:
            gold_core = construct_factual_core(nlp, ctx, ctx["retrieved_evidence"], tmpl, now=bench.now)
        except FactualCoreError:
            continue
        by_id = {e.id: e for e in bench.store.all_emails()}

        def ev_from(ids):
            rows = []
            for i in ids:
                e = by_id[i]
                rows.append({"email_id": e.id, "subject": e.subject, "body": e.body, "sender": e.sender, "recipient": e.recipient,
                             "timestamp": e.timestamp, "overall_score": None})
            return rows
        variants = {"direct_llm": [], "rag_all": ev_from(systems.hybrid_global(q)),
                    "rag_filter": ev_from(systems.metadata_filter(q)), "full": ctx["retrieved_evidence"]}
        for name, evidence in variants.items():
            core = construct_factual_core(nlp, ctx, evidence, tmpl, now=bench.now)
            t = time.perf_counter()
            try:
                gen = generate_email_drafts(q.command, nlp, ctx, core, tmpl, provider=provider, cfg=cfg)
            except GenerationError:
                out[name]["failures"] += 1
                continue
            out[name]["latency_ms"].append((time.perf_counter() - t) * 1000)
            from app.generation.prompt_builder import build_controlled_prompt
            out[name]["prompt_chars"].append(len(build_controlled_prompt(q.command, nlp, ctx, core, tmpl)))
            for d in gen.drafts:
                v = verify_draft_variant(d, gold_core, [], tmpl, now=bench.now)
                out[name]["unsupported"].append(v["metrics"]["unsupported_claims_count"])
                out[name]["contradicted"].append(v["metrics"]["contradictions_count"])
                out[name]["leak"].append(float(any(t_ in d["subject"] + d["body"] for t_ in ftok[q.context_id])))
            out[name]["consistent"].append(float(variant_consistency(gen.drafts, bench.now)["consistent"]))
    return {"status": "run", "provider": f"{provider.name}/{provider.model}", "temperature": settings.GEN_TEMPERATURE,
            "seed": settings.GEN_SEED, "n_commands": n,
            "systems": {k: {m: (M.bootstrap_ci(v) if isinstance(v, list) and v else v) for m, v in d.items()} for k, d in out.items()},
            "note": "claims flagged by the verifier, not human-confirmed hallucinations; no cost figures (token usage is provider-specific)."}
