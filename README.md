# Context-Scoped Email Composer

A research prototype for composing email drafts from short natural-language commands. Three ideas are
implemented and measured:

1. **Context-scoped retrieval.** Each context (work, business, personal, …) has its own search index. A query in one
   context cannot read another context's emails, contacts or roles. This is enforced in the data-access layer and
   checked by automated leakage tests, rather than filtered after the fact.
2. **Context-dependent recipient roles.** The same person can be an intern in one context and a client in another. Roles are
   resolved per context with explicit confidence, and ambiguity is reported to the user instead of guessed.
3. **A typed, provenance-linked fact set that verification checks against.** Dates, amounts, numbers, identifiers and
   names a draft may state come from a fact set built from the command, the context profile and the retrieved
   evidence. Every sentence of a generated draft is then checked against it; contradictions and unsupported
   claims are shown inline, with a one-click "remove this sentence".

> **Status: research prototype.** All results are on a synthetic benchmark and are reported with their limits
> (`docs/EVALUATION.md`). Nothing is sent automatically; the Gmail extension only fills the compose window.

## Quick start

```bash
# backend (Python 3.11+)
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp ../.env.example ../.env                                  # optional
uvicorn app.main:app --reload --port 8000

# frontend
cd frontend && npm ci && npm run dev                         # http://localhost:5173
```

With no LLM configured the app runs with a **template baseline** and labels it clearly in the UI. To use a model set
`GEMINI_API_KEY`, or `OPENAI_BASE_URL`/`OPENAI_MODEL` for any OpenAI-compatible server (e.g. Ollama or vLLM for an
open-weights model). If a configured model fails, the request fails with an error; it never falls back silently.

## Tests and experiments

```bash
cd backend
python -m pytest -q                                   # or: python -m unittest discover -s tests -t .
python -m app.evaluation.run --seeds 3                # writes eval_results/latest.json (about 3 minutes, no network)
python -m app.evaluation.run --seeds 3 --with-llm     # adds the LLM generation experiment (needs a configured model)
```

The dashboard's *Evaluation* page reads `eval_results/latest.json`; it never shows typed-in numbers.

## Layout

| Path | Contents |
|---|---|
| `backend/app/context/` | per-context hybrid index (BM25 + TF-IDF [+ dense], RRF), ranker, retriever |
| `backend/app/database/repository.py` | the only reader of context-owned tables (guarded by a test) |
| `backend/app/nlp/` | rule-based analyser (baseline), schema-validated LLM analyser, date parser, recipient resolver |
| `backend/app/generation/` | typed facts, prompt builder (evidence + citation ids), providers, generator, template baseline |
| `backend/app/verification/` | claim extraction, structured checks, contradiction detection, optional NLI, repair |
| `backend/app/evaluation/` | benchmark generator, metrics/statistics, experiment suites, runner |
| `backend/tests/` | leakage tests, scope guard, verifier, generator, NLP/ranking/auth |
| `backend/migrations/` | Alembic schema migrations |
| `frontend/` | React + TypeScript UI (design tokens, light/dark, keyboard and screen-reader support) |
| `extension/` | Gmail side panel (selector fallbacks, never sends) |
| `paper/` | research paper (`paper.docx`, `paper.pdf`), figures and generation scripts |
| `docs/` | `ARCHITECTURE.md`, `EVALUATION.md`, `REVIEW_RESPONSE.md`; `legacy/` = archived earlier documents |

## Security and privacy

- Every API route requires a bearer token when `API_TOKEN` is set; `APP_ENV=production` refuses to start without one
  and refuses wildcard CORS. CORS is restricted to configured origins.
- Composition history stores drafts, scores and email *ids*, never copies of email bodies, and is deleted after
  `RETENTION_DAYS` (default 30). `DELETE /api/history` removes it on demand.
- API keys travel in headers or the official SDK client, never in URLs.
- The SQLite file, `node_modules`, `dist` and generated results are git-ignored.
