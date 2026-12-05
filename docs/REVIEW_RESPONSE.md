# Response to the review

Status key: **Done** (implemented and covered by a test or a measured run) · **Partial** (implemented with a stated gap) · **Not done** (needs data, models or people not available here).

## A. Blocking problems
| Item | Status | Notes |
|---|---|---|
| Typed-in evaluation numbers, fake timestamp, "100% contradictions" claim | **Done** | `evaluator.py` deleted. `app/evaluation/` computes everything; the API serves stored results; `docs/legacy/NOTICE.md` flags old documents that quote the old numbers. |
| Verification score clamped to 85–98; `contradictions_count = 0`; weak "supported" rule; unused `evidence_list` | **Done** | New verifier (`verification/verifier.py`): unclamped score, real contradiction detection, facts built from evidence. Tests assert the score falls below 85 and contradictions are counted. |
| Ranking signals hard-coded to the demo query; default recipient "Rahul" | **Done** | General signals; a test fails if demo strings reappear in `ranker.py`. No default recipient: missing recipient is HTTP 422. |
| Mock generator presented as generation; silent fall-back | **Done** | Template generator renamed and labelled `template_baseline`; shown in the UI and API (`is_mock`). A configured LLM that fails raises 502. Provider, model, temperature and seed are returned and stored. |

## B. Components
| Item | Status | Notes |
|---|---|---|
| B1 LLM analyser with schema validation; labelled set; dateparser-like parsing; recipient NER | **Partial** | Schema-validated LLM analyser implemented (not run). Date parser rewritten (weekdays, next week, EOW/EOM, N days/weeks, ISO/month names, time, timezone). 360-command synthetic labelled set per seed; recipient matching by contact book, not NER. No human-written set. |
| B2 Global index bug; per-context index; enforcement in data layer; padding; hybrid retrieval; leakage tests | **Done** | See `ARCHITECTURE.md`. Hybrid BM25 + TF-IDF with RRF; dense ranker optional (not run). |
| B3 Ranking: learned weights; general thread/action signals; decay comparison; log bad timestamps | **Done** | Learned vs hand-set measured on held-out queries; decay modes compared; unparseable timestamps are `null` + logged. Default weights remain hand-set (see `EVALUATION.md`). LambdaMART not implemented. |
| B4 Verification: claim extraction, NLI, structured checks, contradictions, repair, injected-error evaluation, real checks | **Done / Partial** | All implemented and measured. NLI backend implemented but not run against a model; lexical fallback is a heuristic (limits in `ARCHITECTURE.md`). Atomic LLM claim decomposition not implemented (sentence level). |
| B5 Typed facts with provenance; evidence in the whitelist; no placeholder defaults | **Done** | `generation/facts.py`; UI "Fact set" panel shows provenance. |
| B6 Key out of the URL; SDK; retry/backoff/timeouts; validation; evidence in the prompt with citation ids; two LLMs; tone distinctness | **Partial** | All done except: no real LLM was run here, and tone distinctness is checked only as "same facts across variants" (`variant_consistency`); no tone classifier or ratings. |
| B7 Role lookup; ambiguity; auto context detection | **Partial** | Exact/fuzzy matching with confidence and a disambiguation flow, measured. Role inference from history and automatic context selection are **not** implemented. |
| B8 Auth, CORS, migrations, repo hygiene, tests, runner, pinned deps, CI, retention, selector fallbacks | **Done / Partial** | Token auth; CORS restricted; Alembic migration (hand-written, not executed here); `.db`, `dist`, `node_modules` removed; pytest/unittest suite; one-command runner; CI workflow; retention + delete. Dependencies are version-*bounded*, not exactly pinned (no lock could be generated offline). Single shared token, no user accounts. Extension has selector fallbacks and a copy fallback; not tested in a live Gmail session. |

## C. Evaluation harness
Benchmark generator, four systems, ablations, metrics (nDCG, MRR, Recall, leakage, injected-error P/R/F1, intent/slot/date accuracy, role accuracy, latency), confidence intervals and
paired significance tests: **Done** (synthetic data). Public corpus (Enron) loader: **Partial** (emails only). Human evaluation, SUS, LLM hallucination rate, tone separation, cost: **Not done**.

## D. UI
| Item | Status |
|---|---|
| Rename away from "Patent" | **Done** (code, UI, API title; old documents archived under `docs/legacy`) |
| Honest UI: mock label, real score, no clamp, no fabricated defaults | **Done** (the old badge showed fixed "Yes (100%)", "Correct Identity", a `96` fallback and `0.85` signal fallbacks; all removed) |
| Evidence panel with per-signal bars and source email | **Done** |
| Inline unsupported-sentence highlighting with reasons; one-click fix | **Done** (`/api/compose/repair`) |
| Context switcher with colour per context and restriction banner; role chip with edit shortcut | **Done** (the shortcut opens the Contexts page) |
| Evaluation dashboard from stored results with CIs | **Done** |
| Loading/empty/error states, keyboard, light/dark, accessibility, responsive, design tokens, env-based API URL | **Done / Partial** — the main flow uses tokens; legacy modals and manager pages were mechanically mapped onto the same colour tokens but still contain inline layout styles. Contrast and screen-reader behaviour were not audited with tools. |
| Extension shows evidence + verification | **Done** (not tested in live Gmail) |

## E–F
Priorities 1–6 are done in the order given, within the limits above; the user study (7) is not. The three claimed contributions (scoped retrieval with measured leakage, context-dependent roles,
typed facts + verification) each have an experiment in `EVALUATION.md`.

## References
The list in the review was given from memory and has **not** been verified here; check each before citing.

## Not verified in this environment
FastAPI, SQLAlchemy, pytest, Vite and a browser were unavailable. The API layer was exercised with stand-in modules (all routes' logic paths ran, including error mapping); the real FastAPI/SQLAlchemy
stack, the Alembic migration, `vite build`, the linter and the extension in Gmail have not been run. Please run `pytest`, `alembic upgrade head`, `npm run build` and `npm run lint` once on your machine.
