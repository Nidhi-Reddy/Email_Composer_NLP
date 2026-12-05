"""Metric and statistics helpers. Everything is computed from data; nothing is typed in."""
from __future__ import annotations

import math
import random
from typing import Optional, Sequence


def dcg(grades: Sequence[float]) -> float:
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(grades))


def ndcg_at_k(ranked_ids: Sequence[str], relevance: dict, k: int) -> float:
    gains = [relevance.get(i, 0) for i in ranked_ids[:k]]
    ideal = sorted(relevance.values(), reverse=True)[:k]
    d = dcg(ideal)
    return dcg(gains) / d if d > 0 else 0.0


def mrr(ranked_ids: Sequence[str], relevance: dict, min_grade: int = 2) -> float:
    for i, e in enumerate(ranked_ids, 1):
        if relevance.get(e, 0) >= min_grade:
            return 1.0 / i
    return 0.0


def recall_at_k(ranked_ids: Sequence[str], relevance: dict, k: int, min_grade: int = 2) -> float:
    rel = {e for e, g in relevance.items() if g >= min_grade}
    if not rel:
        return 0.0
    return len(rel & set(ranked_ids[:k])) / len(rel)


def precision_at_k(ranked_ids: Sequence[str], relevance: dict, k: int, min_grade: int = 2) -> float:
    top = ranked_ids[:k]
    return (sum(1 for e in top if relevance.get(e, 0) >= min_grade) / len(top)) if top else 0.0


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(f, 4), "tp": tp, "fp": fp, "fn": fn}


def bootstrap_ci(values: Sequence[float], n_boot: int = 2000, alpha: float = 0.05, seed: int = 0) -> dict:
    v = list(values)
    if not v:
        return {"mean": None, "lo": None, "hi": None, "n": 0}
    rng = random.Random(seed)
    n = len(v)
    means = sorted(sum(v[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return {"mean": round(sum(v) / n, 4), "lo": round(means[int(alpha / 2 * n_boot)], 4),
            "hi": round(means[int((1 - alpha / 2) * n_boot) - 1], 4), "n": n}


def paired_bootstrap(a: Sequence[float], b: Sequence[float], n_boot: int = 5000, seed: int = 0) -> dict:
    """Paired bootstrap on per-query differences a-b. Two-sided p-value for H0: mean diff = 0."""
    assert len(a) == len(b) and a
    d = [x - y for x, y in zip(a, b)]
    n = len(d)
    obs = sum(d) / n
    rng = random.Random(seed)
    centred = [x - obs for x in d]
    extreme = 0
    for _ in range(n_boot):
        m = sum(centred[rng.randrange(n)] for _ in range(n)) / n
        if abs(m) >= abs(obs):
            extreme += 1
    p = (extreme + 1) / (n_boot + 1)
    ci = bootstrap_ci(d, n_boot=2000, seed=seed + 1)
    return {"mean_diff": round(obs, 4), "ci_lo": ci["lo"], "ci_hi": ci["hi"], "p_value": round(p, 4), "n": n}


def token_f1(pred: Sequence[str], gold: Sequence[str]) -> float:
    ps, gs = list(pred), list(gold)
    if not ps and not gs:
        return 1.0
    common = 0
    pool = list(gs)
    for t in ps:
        if t in pool:
            pool.remove(t)
            common += 1
    if not common:
        return 0.0
    p, r = common / len(ps), common / len(gs)
    return 2 * p * r / (p + r)
