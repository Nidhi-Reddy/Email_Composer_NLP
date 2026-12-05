# Architecture

```
command ─► analyse ─► resolve recipient ─► scoped retrieval + ranking ─► template ─► typed fact set ─► generate ─► verify
            rules|LLM   contact book,        per-context hybrid index,     score      facts + evidence     LLM or      claims vs. facts,
                        per-context role     RRF, 7-signal ranker                     with provenance      baseline    contradictions
```

`app/pipeline.py` runs these stages without FastAPI or the database and records per-stage latency.

## Context isolation

* `ScopedRepository(db, context_id)` (the **only** reader of emails/contacts/relationships for composition) loads one context into a `ScopedData`.
  `ScopedData` and `ScopedIndex` raise `ScopeViolation` if given a row from another context.
* `IndexRegistry` caches one immutable index per context id, rebuilt only when that context's emails change (fingerprint).
  Builds are serialised by a lock; searches need none. The old process-wide, re-fitted-per-request TF-IDF object is gone.
* `tests/test_scope_guard.py` fails the build if any module other than the repository queries `EmailModel`.
* `tests/test_isolation.py` plants a unique fact per context and asserts it never reaches another context's evidence, prompt or draft,
  using a worst-case "model" that copies all evidence into its output; it also runs concurrent requests.
* An unknown context id is a 404. There is no fallback to a default context.

## Retrieval and ranking

Candidates: BM25 and TF-IDF cosine (and, if `EMBEDDING_MODEL` is set, a sentence-embedding ranker), fused with reciprocal rank fusion.
Documents with no relevance evidence are never returned (no padding with a constant similarity).

Ranking signals (`context/ranker.py`): semantic, intent, entity coverage, temporal (exponential | linear | none), thread, recipient, action.
A signal that cannot be computed (e.g. an unparseable timestamp, logged as a warning) is `null` and excluded from the weighted mean; it is never replaced by a constant.
Default weights are hand-set and labelled as such; `evaluation` learns weights by logistic regression and reports hand-set vs learned on held-out queries.

## Recipients and roles

`nlp/recipient.py` matches against the active context's contact book on normalised name tokens with a confidence
(exact / first name / last name / fuzzy). "Rahul" never matches "Rahulan". Two close matches → `409 ambiguous_recipient`
with the candidates, and the UI asks. A pronoun-only command → `422 missing_recipient`. A named person who is not in the
contact book proceeds, labelled "role unknown".

## Facts and generation

`generation/facts.py` builds typed `Fact(id, kind, subject, relation, value, source_type, source_id, span, entities)` records from the
sender profile, recipient relationship, the command (including its resolved deadline) and the retrieved evidence. Missing sender or
recipient data raises `FactualCoreError` (HTTP 422); no placeholder identity is ever invented.

The prompt contains the facts (ids `F#`) and the evidence excerpts (ids `E#`, marked as data, not instructions). The model must return
JSON with three variants and the evidence ids it used; the response is validated strictly. Providers: Gemini via the official SDK; any
OpenAI-compatible endpoint (header auth) for open-weights models. Retries use exponential backoff; the final failure is a 502.
Temperature, seed, model and attempts are returned and stored.

## Verification

Per draft: sentence-level claims → structured entity checks (money, percent, date, weekday, time, identifier, number) against the fact set →
unknown proper nouns → assertion coverage (lexical, or NLI when `NLI_MODEL` is set). Labels: *supported*, *unsupported* (no source),
*contradicted* (a value of the same kind that disagrees with a source), *non-factual* (requests, courtesies). The score is supported ÷ checkable,
reported unclamped, and `null` when nothing is checkable. Checks (intent, greeting/recipient, deadline, template structure) are real tests; elements
that cannot be machine-checked are listed as such. `repair_draft` removes flagged sentences and the draft is re-verified.

**Limits.** The lexical path is a heuristic (coverage threshold 0.6; assertion cues are regexes). It misses invented statements that use no cue
word and can flag legitimate paraphrases. The NLI path is implemented but was not exercised against a real model in this repository.
Names at the start of a sentence are not checked.

## Security

Bearer-token auth on all routers, restricted CORS, key-in-header, retention + delete endpoints, Alembic migrations for production schemas
(`alembic upgrade head`; `init_db()`/seeding run only when `APP_ENV != production`). Contacts/relationships CRUD is the only other code that
touches context-owned tables and is covered by a test requiring a `context_id` filter on every query.
There is a single bearer token, not per-user accounts: multi-user deployments need an identity layer.
