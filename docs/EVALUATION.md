# Evaluation

Everything below is produced by `python -m app.evaluation.run` and stored in `backend/eval_results/latest.json`
(a copy from the run quoted here ships with the repository). The harness needs no network, no API key and no GPU.
Seeds are fixed, so a re-run reproduces the numbers.

## What is measured, and on what

**Benchmark** (`app/evaluation/benchmark.py`, seeded, regenerated per seed): 6 contexts per seed; the same two people
(and, in one context, a name-collision contact "Rahulan") appear in every context with different roles and emails; one email
thread per (topic, project) with identifiers, amounts and dates that are unique to its context. This run: **3 seeds, 2,184 emails,
1,080 labelled commands.** Retrieval relevance is graded (2 = the targeted thread, 1 = same topic in another thread of the same context, 0 = rest).

**Systems compared** (retrieval): `rag_all_tfidf` (naive RAG over all email, no isolation), `rag_all_hybrid+ranking` (everything except isolation),
`rag_metadata_filter_only` (global top-20, then filtered to the context), `scoped_hybrid` (isolation + hybrid retrieval, retrieval order), and the **full system**.
A "direct LLM" baseline has no retrieval; it only exists in the generation experiment (`--with-llm`).

**Statistics:** 95% bootstrap confidence intervals over queries pooled across seeds; paired bootstrap tests for full-system-vs-baseline differences.

## Results of the quoted run (k = 5; mean [95% CI] in the JSON)

| System | nDCG@5 | MRR | Recall@5 | Queries whose evidence contains another context's fact |
|---|---|---|---|---|
| Naive RAG, all email, TF-IDF | 0.101 | 0.095 | 0.068 | 98.1% |
| All email, hybrid + ranking (no isolation) | 0.562 | 0.599 | 0.527 | 73.9% |
| Metadata filter only (post-filter) | 0.361 | 0.324 | 0.215 | 0% |
| Scoped hybrid, retrieval order | 0.606 | 0.470 | 0.410 | 0% |
| **Full system** | **0.830** | **0.775** | **0.794** | **0%** |

All paired differences (full vs each baseline, nDCG@5, MRR, Recall@5) have p < 0.001.
Full-pipeline leakage test (73 commands, a worst-case model that copies all evidence into its output): foreign facts in the prompt 0, in the drafts 0.

**Ablations** (change in nDCG@5 when removing a component from the full system): removing isolation −0.268; recipient signal −0.263; semantic −0.132;
entity −0.026; thread −0.022; TF-IDF-only retrieval −0.039. **Removing the intent signal *improves* nDCG by +0.041**, and removing temporal/action or switching decay
changes results by ≤ 0.01. On this benchmark the hand-set weights are therefore not justified for intent, temporal and action.

**Learned vs hand-set weights** (logistic regression trained on half the queries of each seed, scored on the other half): held-out nDCG@5 0.836 → 0.871
(difference +0.035, 95% CI [0.017, 0.054], p = 0.0008). Learned weights put ≈0 on intent and action. The shipped default stays hand-set and labelled as such,
because weights learned on synthetic data should not be adopted for real mail; use `RANKING_CONFIG` to load learned weights trained on your own labels.

**Command understanding** (rule-based baseline, 360 commands per seed): intent accuracy 0.73–0.78 per seed (common phrasings 0.83, indirect phrasings 0.67);
recipient accuracy 1.00, date-resolution accuracy 1.00, topic token-F1 0.54. The perfect recipient/date scores mainly show that the benchmark's phrasings are
within what the rules were written for; the intent and topic scores are the informative ones. The LLM analyser (`NLP_BACKEND=llm`) is implemented but was **not** run here.

**Role resolution** (previous ILIKE + two-regex extraction vs. the scoped resolver): 0.50 vs 1.00 role accuracy (the baseline's errors come from phrasings its regexes missed and
from the deliberate "Rahul"/"Rahulan" collision).

**Verification, injected errors** (three runs pooled: 3,725 drafts with one error each, 678 clean drafts): this verifier precision 1.00, recall 0.980, F1 0.990, false-positive rate 0 on clean drafts;
the previous rule (flag only `$`, "million", "next year") precision 0.89, recall 0.464, false-positive rate 0.305. Recall by type: wrong date 0.922, wrong number 0.945,
wrong amount 1.00, wrong greeting name 0.976, invented amount 0.997, invented name 1.00, invented commitment 1.00. All 30 missed wrong dates coincide with another date present in the retrieved evidence
(a limit of value-level checking). Component ablation and threshold sweep: see the paper (`paper/paper.pdf`, Tables X-XI). An assertion-cue regular expression that never matched the contractions "I'll"/"we'll"
was found by this analysis and fixed (regression test added); all numbers here were re-run after the fix.

**Latency** (template generator, so generation time is not LLM time): ≈ 17 ms per request on an idle CPU (verification ≈ 10 ms, retrieval ≈ 4 ms, fact construction ≈ 2 ms); the paper reports this in Table XII.

## Limits you must state when using these numbers

1. **Synthetic data.** Emails, people and command phrasings are generated from templates; relevance labels come from the generator. These results show how systems compare on this
   benchmark, not real-world accuracy. `benchmark.load_enron` loads a local Enron maildir for contexts, but commands and relevance still need human annotation.
2. **Verification numbers are in-distribution.** Errors are injected by templates the detector was designed against, and clean drafts quote the evidence verbatim, so the false-positive
   rate is optimistic. Natural LLM errors, paraphrases and subtle contradictions will be harder; confirm with a human-labelled sample.
3. **No LLM was run.** Hallucination rate of an LLM, tone separation, tone fit and usefulness are not measured. `--with-llm` runs a four-system generation experiment (direct LLM,
   RAG-all, RAG-filter, full) scored by the verifier plus a foreign-fact leak check; it was exercised only with a stub model here.
4. **Dense retrieval and NLI are optional and untested here** (no model downloads were possible). The integration code paths are unit-tested with stubs.
5. **No human study.** The 15–30 participant evaluation, SUS and ethics approval remain to be done.

Not implemented: a human-labelled command set, Enron-based benchmark, tone classifier, per-signal LambdaMART ranking, cost accounting for LLM calls.
