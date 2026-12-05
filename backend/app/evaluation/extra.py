"""Additional experiments used in the paper:

  1. scaling:   retrieval quality and leakage as the number of emails per context grows
  2. verifier:  component ablation and coverage-threshold sensitivity on the injected-error test

    python -m app.evaluation.extra --part scaling|verifier_ablation|verifier_sweep|suites_raw|diagnose [--seeds N]

Writes eval_results/extra_<part>.json."""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone

from app.config import settings
from app.evaluation import metrics as M
from app.evaluation import suites as S
from app.evaluation.benchmark import generate_benchmark
from app.verification import verifier as V


def scaling(seeds: int, sizes=(40, 120, 300)) -> dict:
    out = {}
    for n in sizes:
        pooled: dict = {}
        total = 0
        for seed in range(seeds):
            b = generate_benchmark(seed, 6, n, 60)
            total += b.n_emails
            sysm = S.RetrievalSystems(b)
            for name, fn in [("rag_all_tfidf", sysm.tfidf_global), ("rag_all_hybrid_ranked", sysm.hybrid_global),
                             ("metadata_filter", sysm.metadata_filter), ("full", sysm.full)]:
                per = S.score_system(b, sysm, fn)
                d = pooled.setdefault(name, {})
                for k in ("ndcg@5", "leak_query"):
                    d.setdefault(k, []).extend(per[k])
        out[str(n)] = {"emails_per_context": n, "total_emails": total,
                       "systems": {name: {k: M.bootstrap_ci(v) for k, v in d.items()} for name, d in pooled.items()}}
    return out


def _run_verif(seed: int, **patches) -> dict:
    b = generate_benchmark(seed, 6, 120, 60)
    sysm = S.RetrievalSystems(b)
    saved = {}
    try:
        if patches.get("no_names"):
            saved["unk"] = V.unknown_proper_nouns
            V.unknown_proper_nouns = lambda sentence, P: []
        if patches.get("no_assertions"):
            saved["cues"] = V._ASSERTION_CUES
            V._ASSERTION_CUES = re.compile(r"(?!x)x")
        if "threshold" in patches:
            saved["thr"] = V.COVERAGE_THRESHOLD
            V.COVERAGE_THRESHOLD = patches["threshold"]
        return S.verification_suite(b, sysm, seed=seed)
    finally:
        if "unk" in saved:
            V.unknown_proper_nouns = saved["unk"]
        if "cues" in saved:
            V._ASSERTION_CUES = saved["cues"]
        if "thr" in saved:
            V.COVERAGE_THRESHOLD = saved["thr"]


def _agg(runs: list) -> dict:
    tp = sum(r["new_verifier"]["tp"] for r in runs)
    fp = sum(r["new_verifier"]["fp"] for r in runs)
    fn = sum(r["new_verifier"]["fn"] for r in runs)
    kinds = {}
    for k in runs[0]["per_error_type"]:
        n = sum(r["per_error_type"][k]["n"] for r in runs)
        d = sum(r["per_error_type"][k]["detected"] for r in runs)
        kinds[k] = {"n": n, "recall": round(d / max(1, n), 4)}
    clean = sum(r["n_clean_drafts"] for r in runs)
    return {**M.prf(tp, fp, fn), "per_error_type": kinds, "n_clean": clean,
            "clean_fp_rate": round(fp / max(1, clean), 4)}


def verifier_ablation(seeds: int) -> dict:
    cfgs = {"full": {}, "without_proper_noun_check": {"no_names": True},
            "without_assertion_coverage": {"no_assertions": True},
            "entities_only": {"no_names": True, "no_assertions": True}}
    return {name: _agg([_run_verif(s, **p) for s in range(seeds)]) for name, p in cfgs.items()}


def verifier_sweep(seeds: int) -> dict:
    return {str(t): _agg([_run_verif(s, threshold=t) for s in range(seeds)]) for t in (0.3, 0.45, 0.6, 0.75, 0.9)}


def suites_raw(seeds: int) -> dict:
    """Raw per-seed outputs of the NLP, role, leakage, verification and latency suites, for pooling across seeds."""
    out = {}
    for seed in range(seeds):
        b = generate_benchmark(seed, 6, 120, 60)
        sysm = S.RetrievalSystems(b)
        out[str(seed)] = {"nlp": S.nlp_suite(b), "role": S.role_suite(b), "leakage": S.leakage_suite(b, sysm),
                          "verification": S.verification_suite(b, sysm, seed=seed), "latency": S.latency_suite(b, sysm, seed=seed)}
    return out


def diagnose(seeds: int) -> dict:
    """Why does the verifier miss injected errors? Counts misses by cause."""
    import random
    from app.evaluation.suites import _inject, grounded_draft, template_cfg, _templates
    from app.generation.facts import FactualCoreError
    from app.pipeline import RecipientError, compose
    out = {"wrong_date": {"n": 0, "missed": 0, "missed_date_in_evidence": 0},
           "invented_commitment": {"n": 0, "missed": 0, "missed_sentences": {}}}
    for seed in range(seeds):
        b = generate_benchmark(seed, 6, 120, 60)
        sysm = S.RetrievalSystems(b)
        rng = random.Random(seed)
        for q in rng.sample(b.queries, 250):
            try:
                r = compose(q.command, b.store.scoped(q.context_id), _templates(), registry=sysm.registry, now=b.now,
                            cfg=template_cfg(), recipient_override=q.recipient_gold)
            except (RecipientError, FactualCoreError):
                continue
            core = r["factual_core"]
            d = grounded_draft(core)
            if d is None:
                continue
            for kind in ("wrong_date", "invented_commitment"):
                res = _inject(d, kind, rng, core)
                if not res:
                    continue
                out[kind]["n"] += 1
                v = V.verify_draft_variant({**d, "body": res[0]}, core, [], r["template_info"], now=b.now)
                if v["verification_status"] in ("WARNING_UNSUPPORTED_CLAIMS", "CONTRADICTION_DETECTED"):
                    continue
                out[kind]["missed"] += 1
                if kind == "wrong_date":
                    m = re.search(r"\d{4}-\d\d-\d\d", res[1] or "")
                    allowed = V.Premises(core, b.now).allowed_values.get("date", set())
                    out[kind]["missed_date_in_evidence"] += bool(m and m.group(0) in allowed)
                else:
                    out[kind]["missed_sentences"][res[1]] = out[kind]["missed_sentences"].get(res[1], 0) + 1
    return out


PARTS = {"diagnose": diagnose, "suites_raw": suites_raw, "scaling": scaling, "verifier_ablation": verifier_ablation, "verifier_sweep": verifier_sweep}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", choices=sorted(PARTS), required=True)
    ap.add_argument("--seeds", type=int, default=2)
    a = ap.parse_args()
    res = {"created_at": datetime.now(timezone.utc).isoformat(), "seeds": a.seeds, "part": a.part, a.part: PARTS[a.part](a.seeds)}
    settings.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (settings.RESULTS_DIR / f"extra_{a.part}.json").write_text(json.dumps(res, indent=2))
    print("written", settings.RESULTS_DIR / f"extra_{a.part}.json")


if __name__ == "__main__":
    main()
