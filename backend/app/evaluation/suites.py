"""Experiment suites. Every number in the results file comes from running these."""
from __future__ import annotations

import copy
import json
import random
import re
import time
from datetime import timedelta
from typing import Callable, Optional

import numpy as np

from app.config import settings
from app.context.index import IndexRegistry, _HybridIndex
from app.context.ranker import SIGNALS, RankingConfig, rank_evidence
from app.context.retriever import build_query, retrieve_context_evidence
from app.core.entities import extract_entities
from app.evaluation import metrics as M
from app.evaluation.benchmark import Benchmark, Query
from app.generation.facts import FactualCoreError, construct_factual_core
from app.generation.prompt_builder import VARIANTS
from app.nlp import recipient as recip
from app.nlp.analyzer import analyze_user_command
from app.pipeline import RecipientError, compose, resolve_recipient
from app.templates.selector import select_template
from app.verification.verifier import verify_draft_variant

K = 5


def template_cfg():
    """Settings copy that can never reach an LLM or a network."""
    c = copy.copy(settings)
    c.GENERATOR, c.NLP_BACKEND = "template", "rules"
    return c


class GlobalIndex(_HybridIndex):
    """DELIBERATELY unscoped index over every context - the 'no isolation' baseline."""


def _templates():
    from app.evaluation.fixtures import TEMPLATES
    return TEMPLATES


def _analysis(bench: Benchmark, q: Query):
    data = bench.store.scoped(q.context_id)
    nlp = analyze_user_command(q.command, data.contacts, now=bench.now)
    try:
        res = resolve_recipient(nlp, data)
    except RecipientError:
        res = recip.RecipientResolution("unresolved", nlp.get("recipient_query", ""))
    if res.match:
        nlp["recipient"] = res.match.contact.name
    return data, nlp, res


# ------------------------------------------------------------------ retrieval systems
class RetrievalSystems:
    def __init__(self, bench: Benchmark):
        self.b = bench
        self.owner = {e.id: e.context_id for e in bench.store.all_emails()}
        self.global_index = GlobalIndex("*", bench.store.all_emails())
        self.registry = IndexRegistry()
        self.cfg = RankingConfig()

    def _rank_hits(self, nlp, res, hits, cfg):
        recipient = {"name": res.match.contact.name, "email": res.match.contact.email} if res.match else {}
        return rank_evidence(nlp, hits, recipient, now=self.b.now, cfg=cfg)

    def tfidf_global(self, q: Query):          # RAG over all email, TF-IDF only, no isolation
        hits = self.global_index.search(build_query(q.command, {}), 50, rankers=["tfidf"])
        return [h.email.id for h in hits][:K]

    def hybrid_global(self, q: Query):         # RAG over all email, hybrid + ranking, no isolation
        data, nlp, res = _analysis(self.b, q)
        hits = self.global_index.search(build_query(q.command, nlp), 50)
        return [r["email_id"] for r in self._rank_hits(nlp, res, hits, self.cfg)][:K]

    def metadata_filter(self, q: Query):       # global top-20 with the SAME query as the full system, THEN filter by context
        data, nlp, res = _analysis(self.b, q)
        hits = self.global_index.search(build_query(q.command, nlp), 20)
        return [h.email.id for h in hits if h.email.context_id == q.context_id][:K]

    def full(self, q: Query, cfg: Optional[RankingConfig] = None, rankers=None):
        data, nlp, res = _analysis(self.b, q)
        out = retrieve_context_evidence(data, nlp, res, registry=self.registry, cfg=cfg or self.cfg,
                                        now=self.b.now, top_k=K, rankers=rankers)
        return [e["email_id"] for e in out["retrieved_evidence"]]

    def full_semantic_only(self, q: Query):    # scoped, hybrid, but ordered by retrieval score alone
        data, nlp, res = _analysis(self.b, q)
        idx = self.registry.get(q.context_id, data.emails)
        return [h.email.id for h in idx.search(build_query(q.command, nlp), K)]


def score_system(bench: Benchmark, systems: RetrievalSystems, fn: Callable, queries=None) -> dict:
    queries = queries if queries is not None else bench.queries
    per = {"ndcg@5": [], "mrr": [], "recall@5": [], "precision@5": [], "leak_items": [], "leak_query": [], "latency_ms": []}
    for q in queries:
        t = time.perf_counter()
        ids = fn(q)
        per["latency_ms"].append((time.perf_counter() - t) * 1000)
        per["ndcg@5"].append(M.ndcg_at_k(ids, q.relevance, K))
        per["mrr"].append(M.mrr(ids, q.relevance))
        per["recall@5"].append(M.recall_at_k(ids, q.relevance, K))
        per["precision@5"].append(M.precision_at_k(ids, q.relevance, K))
        foreign = [i for i in ids if systems.owner[i] != q.context_id]
        per["leak_items"].append(len(foreign) / len(ids) if ids else 0.0)
        per["leak_query"].append(1.0 if foreign else 0.0)
    return per


def summarise(per: dict) -> dict:
    return {k: M.bootstrap_ci(v) for k, v in per.items()}


# ------------------------------------------------------------------ weight learning / decay
def _features(bench, systems, queries, cfg):
    X, y, qid = [], [], []
    for q in queries:
        data, nlp, res = _analysis(bench, q)
        idx = systems.registry.get(q.context_id, data.emails)
        hits = idx.search(build_query(q.command, nlp), 20)
        ranked = systems._rank_hits(nlp, res, hits, cfg)
        for r in ranked:
            X.append([r["signal_breakdown"][s] for s in SIGNALS])
            y.append(1 if q.relevance.get(r["email_id"], 0) >= 2 else 0)
            qid.append(q.id)
    return X, y, qid


def learn_weights(bench, systems, train_queries) -> RankingConfig:
    from sklearn.linear_model import LogisticRegression
    X, y, _ = _features(bench, systems, train_queries, RankingConfig())
    arr = np.array([[np.nan if v is None else v for v in row] for row in X], dtype=float)
    means = np.nanmean(arr, axis=0)
    means = np.where(np.isnan(means), 0.0, means)
    idx = np.where(np.isnan(arr))
    arr[idx] = np.take(means, idx[1])
    clf = LogisticRegression(C=1.0, class_weight="balanced", max_iter=1000).fit(arr, y)
    coef = np.clip(clf.coef_[0], 0, None)
    if coef.sum() == 0:
        raise RuntimeError("learned weights are all non-positive; refusing to emit a degenerate ranker")
    w = {s: round(float(c / coef.sum()), 4) for s, c in zip(SIGNALS, coef)}
    return RankingConfig(weights=w, weights_source=f"learned: logistic regression on {len(y)} candidates / {len(train_queries)} queries")


def ablation_configs() -> dict:
    out = {}
    for s in SIGNALS:
        base = RankingConfig()
        base.weights[s] = 0.0
        out[f"without_{s}_signal"] = base
    for mode in ("linear", "none"):
        c = RankingConfig()
        c.decay = mode
        out[f"decay_{mode}"] = c
    return out


# ------------------------------------------------------------------ NLP + roles
def nlp_suite(bench: Benchmark) -> dict:
    intent_ok, rec_ok, rec_pron_ok, date_ok, date_fp, topic_f1 = [], [], [], [], [], []
    tp = fp = fn = 0
    by_family: dict = {}
    n_dates = 0
    for q in bench.queries:
        data, nlp, res = _analysis(bench, q)
        ok = nlp["intent"] == q.intent
        intent_ok.append(ok)
        by_family.setdefault(q.family, []).append(ok)
        if q.recipient_gold:
            rec_ok.append(res.match is not None and res.match.contact.name == q.recipient_gold)
        else:
            rec_pron_ok.append(res.match is None)          # must NOT guess a person for "him"
        if q.deadline_iso:
            n_dates += 1
            date_ok.append(nlp["deadline_iso"] == q.deadline_iso)
        else:
            date_fp.append(nlp["deadline_iso"] is not None)
        topic_f1.append(M.token_f1(re.findall(r"[a-z]+", nlp["topic"].lower()), re.findall(r"[a-z]+", q.topic_phrase.lower())))
        gold = {("recipient", q.recipient_gold)} if q.recipient_gold else set()
        pred = {("recipient", res.match.contact.name)} if res.match else set()
        if q.deadline_iso:
            gold.add(("deadline", q.deadline_iso))
        if nlp["deadline_iso"]:
            pred.add(("deadline", nlp["deadline_iso"]))
        tp += len(gold & pred)
        fp += len(pred - gold)
        fn += len(gold - pred)
    return {
        "analyzer": "rules (baseline)", "n_commands": len(bench.queries),
        "intent_accuracy": M.bootstrap_ci([float(x) for x in intent_ok]),
        "intent_accuracy_by_phrasing_family": {k: round(sum(v) / len(v), 4) for k, v in by_family.items()},
        "recipient_accuracy": M.bootstrap_ci([float(x) for x in rec_ok]),
        "pronoun_commands_not_guessed": M.bootstrap_ci([float(x) for x in rec_pron_ok]),
        "date_resolution_accuracy": M.bootstrap_ci([float(x) for x in date_ok]),
        "spurious_date_rate": M.bootstrap_ci([float(x) for x in date_fp]),
        "topic_token_f1": M.bootstrap_ci(topic_f1),
        "slot_f1_recipient_deadline": M.prf(tp, fp, fn),
    }


def legacy_recipient(command: str) -> str:
    """The previous version's recipient extraction (two regexes), reproduced for the baseline."""
    m = re.search(r"\b(?:mail|email|ask|tell|send|contact|write to)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", command)
    if m:
        return m.group(1)
    m = re.search(r"\b(?:mail|email|ask|tell|send|contact|to)\s+([a-zA-Z]+)", command, re.I)
    if m and m.group(1).lower() not in ["him", "her", "them", "the", "a", "an", "for", "about"]:
        return m.group(1).capitalize()
    return "Unknown Recipient"


def role_suite(bench: Benchmark) -> dict:
    new_ok = new_wrong = new_ask = old_ok = old_wrong = 0
    for q in bench.queries:
        if not q.recipient_gold:
            continue
        data = bench.store.scoped(q.context_id)
        nlp = analyze_user_command(q.command, data.contacts, now=bench.now)
        # previous behaviour: ILIKE %recipient% on the relationship table, first row wins
        surface = legacy_recipient(q.command).lower()
        old = next((r.role_or_relationship for r in data.relationships if surface and surface in r.contact_name.lower()), "Contact")
        old_ok += old == q.gold_role
        old_wrong += old != q.gold_role
        try:
            res = resolve_recipient(nlp, data)
            if res.role == q.gold_role:
                new_ok += 1
            else:
                new_wrong += 1
        except RecipientError as err:
            new_ask += err.code == "ambiguous_recipient"
            new_wrong += err.code != "ambiguous_recipient"
    n = new_ok + new_wrong + new_ask
    return {"n": n,
            "ilike_substring_baseline": {"role_accuracy": round(old_ok / n, 4), "wrong": old_wrong},
            "scoped_resolver": {"role_accuracy": round(new_ok / n, 4), "wrong": new_wrong,
                                "asked_user_to_disambiguate": new_ask,
                                "accuracy_when_it_answers": round(new_ok / max(1, new_ok + new_wrong), 4)},
            "note": "Baseline = the previous two-regex recipient extraction + ILIKE %name% (first row wins). Its failures come from phrasings the regexes miss and from deliberate name collisions ('Rahul' vs 'Rahulan')."}


# ------------------------------------------------------------------ leakage
def foreign_tokens(bench: Benchmark, cid: str) -> set:
    toks = set()
    for other, emails in bench.store.emails.items():
        if other == cid:
            continue
        for e in emails:
            toks.add(e.subject.replace("Re: ", "").split()[0])
            for ent in extract_entities(e.body):
                if ent.kind == "identifier":
                    toks.add(ent.text)
    own = {e.subject.replace("Re: ", "").split()[0] for e in bench.store.emails[cid]}
    for e in bench.store.emails[cid]:
        for ent in extract_entities(e.body):
            if ent.kind == "identifier":
                own.add(ent.text)
    return toks - own


class CopyingProvider:
    """A worst-case 'model' that copies every evidence block of its prompt into every draft."""
    name, model = "copying-stub", "stub"

    def __init__(self):
        self.prompts = []

    def complete_json(self, prompt, *, temperature, seed, timeout):
        self.prompts.append(prompt)
        blocks = re.findall(r"<<<\n(.*?)\n>>>", prompt, re.S)
        body = "Hi,\n\n" + "\n".join(blocks) + "\n\nBest regards,\nAlex"
        return json.dumps({"drafts": [{"variant": v, "subject": "s", "body": body, "evidence_ids_used": []} for v in VARIANTS]})


def leakage_suite(bench: Benchmark, systems: RetrievalSystems, n_pipeline: int = 80, seed: int = 0) -> dict:
    ftok = {cid: foreign_tokens(bench, cid) for cid in bench.store.profiles}
    id_text = {e.id: e.subject + "\n" + e.body for e in bench.store.all_emails()}

    def leaks(ids, cid):
        return any(any(t in id_text[i] for t in ftok[cid]) for i in ids)

    out = {"evidence_level": {}}
    for name, fn in [("rag_all_no_isolation (tfidf)", systems.tfidf_global), ("rag_all_no_isolation (hybrid)", systems.hybrid_global),
                     ("metadata_filter_only", systems.metadata_filter), ("full_system", systems.full)]:
        flags = [float(leaks(fn(q), q.context_id)) for q in bench.queries]
        out["evidence_level"][name] = M.bootstrap_ci(flags)
    rng = random.Random(seed)
    sample = rng.sample(bench.queries, min(n_pipeline, len(bench.queries)))
    prompt_leaks = draft_leaks = failures = 0
    prov = CopyingProvider()
    cfg = template_cfg()
    for q in sample:
        data = bench.store.scoped(q.context_id)
        try:
            r = compose(q.command, data, _templates(), provider=prov, registry=systems.registry, now=bench.now, cfg=cfg,
                        recipient_override=q.recipient_gold)
        except (RecipientError, FactualCoreError):
            failures += 1
            continue
        prompt = prov.prompts[-1]
        prompt_leaks += any(t in prompt for t in ftok[q.context_id])
        draft_text = "\n".join(d["subject"] + d["body"] for d in r["draft_variants"])
        draft_leaks += any(t in draft_text for t in ftok[q.context_id])
    n = len(sample) - failures
    out["pipeline_level"] = {"queries_run": n, "skipped": failures, "prompts_with_foreign_fact": prompt_leaks,
                             "drafts_with_foreign_fact": draft_leaks,
                             "method": "worst-case copying model; counts any identifier/project name owned by another context"}
    return out


# ------------------------------------------------------------------ verification (injected errors)
_OTHER_NAMES = ["Marcus Vance", "Elena Rostova", "Tomas Novak"]
_INVENTED = [
    "As we agreed last week, the vendor contract has been approved.",
    "I have already confirmed the revised scope with the client.",
    "We committed to delivering the full package ahead of schedule.",
    "The steering committee approved extra headcount for this work.",
    "I'll cover the cost of the external consultants myself.",
    "Per our call yesterday, the launch moves to the next quarter.",
]


def grounded_draft(core: dict) -> Optional[dict]:
    """A draft written only from the fact set (the 'known-correct' draft that errors are injected into)."""
    first = core["recipient"]["name"].split()[0]
    facts = [f for f in core["facts"] if f["kind"] == "evidence" and f["relation"] == "states" and f["entities"]]
    if not facts:
        return None
    topic, dl = core["task_details"]["topic"], core["task_details"].get("deadline_iso")
    parts = [f"I wanted to follow up on {topic.lower()}.", f"Your earlier message said: {facts[0]['value']}"]
    if dl:
        parts.append(f"Please share an update by {dl}.")
    parts.append("Please let me know if you need any support.")
    return {"variant": "Professional", "subject": f"Follow-up: {topic}",
            "body": f"Hi {first},\n\n" + " ".join(parts) + f"\n\nBest regards,\n{core['sender']['name']}", "_facts": facts[0]["value"], "_deadline": dl}


def _inject(d: dict, kind: str, rng: random.Random, core: dict) -> Optional[tuple]:
    body = d["body"]
    if kind == "wrong_date":
        if not d["_deadline"]:
            return None
        from datetime import date
        wrong = (date.fromisoformat(d["_deadline"]) + timedelta(days=rng.randint(3, 20))).isoformat()
        sent = f"Please share an update by {d['_deadline']}."
        return body.replace(d["_deadline"], wrong), f"Please share an update by {wrong}."
    if kind in ("wrong_amount", "wrong_number"):
        ents = [e for e in extract_entities(d["_facts"]) if e.kind == ("money" if kind == "wrong_amount" else "number")]
        if not ents:
            return None
        e = ents[0]
        if kind == "wrong_amount":
            new = "$" + f"{int(float(e.value)) + rng.randint(1, 9) * 700:,}"
        else:
            new = str(int(float(e.value)) + rng.randint(1, 9))
        return body.replace(e.text, new, 1), None
    if kind == "wrong_recipient":
        return re.sub(r"^Hi \w+,", f"Hi {rng.choice(_OTHER_NAMES).split()[0]},", body), None
    if kind == "invented_amount":
        s = f"The approved budget for this is ${rng.randint(11, 99) * 1000:,}."
        return body.replace("Please let me know", s + " Please let me know"), s
    if kind == "invented_name":
        s = f"{rng.choice(_OTHER_NAMES)} has signed off on the plan."
        return body.replace("Please let me know", s + " Please let me know"), s
    if kind == "invented_commitment":
        s = rng.choice(_INVENTED)
        return body.replace("Please let me know", s + " Please let me know"), s
    raise ValueError(kind)


INJECTION_KINDS = ["wrong_date", "wrong_amount", "wrong_number", "wrong_recipient", "invented_amount", "invented_name", "invented_commitment"]


def legacy_flag(body: str) -> bool:
    """Re-implementation of the previous verifier's only failure condition."""
    for s in re.split(r"(?<=[.!?])\s+", body):
        if "$" in s or "million" in s or "next year" in s:
            return True
    return False


def verification_suite(bench: Benchmark, systems: RetrievalSystems, n_queries: int = 250, seed: int = 0) -> dict:
    rng = random.Random(seed)
    cfg = template_cfg()
    clean, injected = [], []
    for q in rng.sample(bench.queries, min(n_queries, len(bench.queries))):
        data = bench.store.scoped(q.context_id)
        try:
            r = compose(q.command, data, _templates(), registry=systems.registry, now=bench.now, cfg=cfg, recipient_override=q.recipient_gold)
        except (RecipientError, FactualCoreError):
            continue
        core = r["factual_core"]
        d = grounded_draft(core)
        if d is None:
            continue
        clean.append((d, core, r["template_info"]))
        for kind in INJECTION_KINDS:
            res = _inject(d, kind, rng, core)
            if res:
                injected.append((kind, {**d, "body": res[0]}, res[1], core, r["template_info"]))

    def flagged(draft, core, tinfo):
        v = verify_draft_variant(draft, core, [], tinfo, now=bench.now)
        return v["verification_status"] in ("WARNING_UNSUPPORTED_CLAIMS", "CONTRADICTION_DETECTED"), v

    tp = fn = fp = tn = 0
    ltp = lfn = lfp = 0
    per_kind = {k: {"n": 0, "detected": 0, "legacy_detected": 0, "localised": 0, "localisable": 0} for k in INJECTION_KINDS}
    for d, core, t in clean:
        f, _ = flagged(d, core, t)
        fp += f
        tn += (not f)
        lfp += legacy_flag(d["body"])
    for kind, d, sent, core, t in injected:
        f, v = flagged(d, core, t)
        tp += f
        fn += (not f)
        lg = legacy_flag(d["body"])
        ltp += lg
        lfn += (not lg)
        pk = per_kind[kind]
        pk["n"] += 1
        pk["detected"] += f
        pk["legacy_detected"] += lg
        if sent:
            pk["localisable"] += 1
            pk["localised"] += any(c["text"] == sent and c["label"] in ("unsupported", "contradicted") for c in v["claims"])
    return {
        "n_clean_drafts": len(clean), "n_injected_drafts": len(injected),
        "new_verifier": {**M.prf(tp, fp, fn), "clean_false_positive_rate": round(fp / max(1, fp + tn), 4)},
        "legacy_verifier": {**M.prf(ltp, lfp, lfn), "clean_false_positive_rate": round(lfp / max(1, len(clean)), 4)},
        "per_error_type": {k: {**v, "recall": round(v["detected"] / max(1, v["n"]), 4),
                               "legacy_recall": round(v["legacy_detected"] / max(1, v["n"]), 4)} for k, v in per_kind.items()},
        "caveat": "Errors are injected by templates that this detector was designed against (in-distribution), and the "
                  "clean drafts quote the evidence verbatim, so the false-positive rate is optimistic. Expect lower recall and "
                  "more false positives on natural LLM output; confirm with a human-labelled sample.",
    }


# ------------------------------------------------------------------ latency
def latency_suite(bench: Benchmark, systems: RetrievalSystems, n: int = 60, seed: int = 0) -> dict:
    rng = random.Random(seed)
    cfg = template_cfg()
    acc: dict = {}
    done = 0
    for q in rng.sample(bench.queries, min(n, len(bench.queries))):
        try:
            r = compose(q.command, bench.store.scoped(q.context_id), _templates(), registry=systems.registry,
                        now=bench.now, cfg=cfg, recipient_override=q.recipient_gold)
        except (RecipientError, FactualCoreError):
            continue
        done += 1
        for k, v in r["stage_latency_ms"].items():
            acc.setdefault(k, []).append(v)
    return {"n": done, "mean_ms_per_stage": {k: round(sum(v) / len(v), 2) for k, v in acc.items()},
            "note": "template generator: 'generation' is not LLM latency; LLM latency and cost are recorded by run_generation_suite."}
