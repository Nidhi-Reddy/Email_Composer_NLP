<div align="center">

# Context-Scoped Email Composer

**Evidence-grounded email drafting with per-context isolation and sentence-level claim verification.**

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-frontend-3178C6?logo=typescript&logoColor=white)
![Status](https://img.shields.io/badge/status-research%20prototype-orange)

</div>

A research prototype that turns a short natural-language command (for example *"reply to Priya about the Q3 invoice and
mention the Friday deadline"*) into an email draft, using only the emails that belong to the **current context**, and then
**verifies every sentence** of the draft against the facts it is allowed to state.

> **Status: research prototype.** All reported results come from a synthetic benchmark and are published together with
> their limitations in [`docs/EVALUATION.md`](docs/EVALUATION.md). Nothing is ever sent automatically; the Gmail extension
> only fills the compose window.

---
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

## Table of contents

- [Why this project](#why-this-project)
- [Key ideas](#key-ideas)
- [How it works](#how-it-works)
- [Results at a glance](#results-at-a-glance)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Tests and experiments](#tests-and-experiments)
- [Gmail extension](#gmail-extension)
- [Project structure](#project-structure)
- [Security and privacy](#security-and-privacy)
- [Documentation](#documentation)
- [Limitations](#limitations)
- [Contributing](#contributing)

## Why this project

LLM email assistants typically search all of a user's mail at once. That mixes work, business and personal
correspondence, so a draft for a client can quietly pull in a fact from a private thread, address someone by the wrong
role, or state a date or amount the evidence does not support. This project treats those as *design* problems:
isolation is enforced in the data-access layer, roles are resolved per context, and every claim in a draft is checked.

## Key ideas

1. **Context-scoped retrieval.** Each context (work, business, personal, ...) has its own search index. A query in one
   context cannot read another context's emails, contacts or roles. This is enforced in the data-access layer and checked
   by automated leakage tests, not filtered after the fact.
2. **Context-dependent recipient roles.** The same person can be an intern in one context and a client in another. Roles are
   resolved per context with an explicit confidence score, and ambiguity is reported to the user instead of guessed.
3. **Typed, provenance-linked facts.** Dates, amounts, numbers, identifiers and names that a draft may state come from a
   fact set built from the command, the context profile and the retrieved evidence. Every generated sentence is checked
   against it; contradictions and unsupported claims are flagged inline with a one-click *remove this sentence*.

## How it works

```mermaid
flowchart LR
    A[Natural-language command] --> B[NLP analysis<br/>intent, recipient, dates]
    B --> C[Role resolution<br/>per context]
    C --> D[Scoped hybrid retrieval<br/>BM25 + TF-IDF + optional dense, RRF]
    D --> E[Typed fact set<br/>with provenance]
    E --> F[Draft generation<br/>LLM or template baseline]
    F --> G[Claim extraction and<br/>verification]
    G --> H[Verified draft variants<br/>+ evidence panel]
```

- **Retrieval:** per-context hybrid index (BM25 + TF-IDF, optional dense embeddings) fused with Reciprocal Rank Fusion
  and a feature ranker.
- **Generation:** pluggable providers: Gemini, any OpenAI-compatible server (Ollama, vLLM, ...) or a clearly labelled
  template baseline. A failing configured model returns an error; it never falls back silently.
- **Verification:** structured checks for dates, amounts, numbers and recipients, contradiction detection, and optional NLI.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the full design.

## Results at a glance

Synthetic benchmark, 3 seeds, 2,184 emails, 1,080 labelled commands. 95% bootstrap confidence intervals and the full tables
are in [`docs/EVALUATION.md`](docs/EVALUATION.md).

| System | nDCG@5 | Recall@5 | Queries exposing another context's facts |
|---|---|---|---|
| Naive RAG over all email (TF-IDF) | 0.101 | 0.068 | 98.1% |
| Hybrid + ranking, no isolation | 0.562 | 0.527 | 73.9% |
| Metadata filter only (post-filter) | 0.361 | 0.215 | 0% |
| **Full system** | **0.830** | **0.794** | **0%** |

- Injected-error detection in drafts: precision 1.00, recall 0.98 (vs. 0.44 for the earlier verifier).
- Full-pipeline leakage test with a worst-case model that copies all evidence: 0 foreign facts in prompts or drafts.

These numbers show relative behaviour on a synthetic benchmark, **not** real-world accuracy.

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

**Prerequisites:** Python 3.11+, Node.js 20+ (CI uses 22), npm.

### 1. Clone

```bash
git clone https://github.com/<your-username>/email-composer.git
cd email-composer
```

### 2. Backend (FastAPI)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate            # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
cp ../.env.example ../.env           # optional; the defaults work for a local demo
uvicorn app.main:app --reload --port 8000
```

API docs are served at <http://localhost:8000/docs>. The database is created and seeded with demo data on first start.

### 3. Frontend (React + Vite)

In a second terminal, from the repository root:

```bash
cd frontend
npm ci
npm run dev                           # http://localhost:5173
```

With no LLM configured the app uses the **template baseline** and labels it clearly in the UI.

## Configuration

Copy `.env.example` to `.env` (git-ignored). Nothing is required for a local demo.

| Variable | Purpose | Default |
|---|---|---|
| `APP_ENV` | `development` or `production` (production requires `API_TOKEN`, forbids wildcard CORS) | `development` |
| `API_TOKEN` | Bearer token required on every `/api` route when set | empty |
| `GENERATOR` | `auto`, `gemini`, `openai_compat` or `template` | `auto` |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Use Gemini for generation | empty / `gemini-2.5-flash` |
| `OPENAI_BASE_URL`, `OPENAI_MODEL` | Any OpenAI-compatible server, e.g. `http://localhost:11434/v1` for Ollama | empty / `llama3.1:8b` |
| `NLP_BACKEND` | `rules` or `llm` command analysis | `rules` |
| `EMBEDDING_MODEL`, `NLI_MODEL` | Enable the dense ranker / NLI verifier (needs `requirements-optional.txt`) | empty |
| `RETENTION_DAYS` | Delete composition history older than this (0 = keep) | `30` |

Never commit your `.env` file or API keys.

## Tests and experiments

```bash
cd backend
python -m pytest -q                                 # leakage, scope guard, verifier, generator, NLP/ranking
python -m app.evaluation.run --seeds 3              # reproduces eval_results/latest.json (~3 min, no network)
python -m app.evaluation.run --seeds 3 --with-llm   # adds the LLM generation experiment (needs a configured model)
```

Frontend checks (also run in CI):

```bash
cd frontend
npx tsc -b && npm run lint && npm run build
```

The dashboard's *Evaluation* page reads `backend/eval_results/latest.json`; it never shows typed-in numbers.
GitHub Actions (`.github/workflows/ci.yml`) runs the backend tests, a small experiment smoke run, and the frontend
type-check, lint and build on every push and pull request.

## Gmail extension

A Chrome (Manifest V3) extension that fills the Gmail compose window with a verified draft. It **never sends** email.

1. Start the backend (`uvicorn app.main:app --port 8000`).
2. Open `chrome://extensions`, enable **Developer mode**, click **Load unpacked** and select the `extension/` folder.
3. Open Gmail and use the extension popup.

## Project structure

| Path | Contents |
|---|---|
| `backend/app/context/` | per-context hybrid index (BM25 + TF-IDF [+ dense], RRF), ranker, retriever |
| `backend/app/database/repository.py` | the only reader of context-owned tables (guarded by a test) |
| `backend/app/nlp/` | rule-based analyser, schema-validated LLM analyser, date parser, recipient resolver |
| `backend/app/generation/` | typed facts, prompt builder, providers, generator, template baseline |
| `backend/app/verification/` | claim extraction, structured checks, contradiction detection, optional NLI, repair |
| `backend/app/evaluation/` | benchmark generator, metrics and statistics, experiment suites, runner |
| `backend/tests/` | leakage tests, scope guard, verifier, generator, NLP, ranking |
| `backend/migrations/` | Alembic schema migrations |
| `frontend/` | React + TypeScript UI (light/dark, keyboard and screen-reader support) |
| `extension/` | Gmail extension (popup + compose-window content script) |
| `paper/` | research paper (`paper.docx`, `paper.pdf`), figures and generation scripts |
| `docs/` | `ARCHITECTURE.md`, `EVALUATION.md`, `REVIEW_RESPONSE.md`; `legacy/` holds archived earlier documents |

## Security and privacy

- Every API route requires a bearer token when `API_TOKEN` is set; `APP_ENV=production` refuses to start without one
  and rejects wildcard CORS. CORS is limited to configured origins.
- Composition history stores drafts, scores and email *ids*, never copies of email bodies, and is deleted after
  `RETENTION_DAYS`. `DELETE /api/history` removes it on demand.
- API keys travel in headers or the official SDK client, never in URLs.
- The SQLite database, `node_modules`, `dist` and `.env` files are git-ignored.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): components, data flow and isolation guarantees
- [Evaluation](docs/EVALUATION.md): methodology, results, ablations and caveats
- [Review response](docs/REVIEW_RESPONSE.md): how reviewer feedback was addressed
- [Paper](paper/README.md): manuscript and reproduction notes
- [`docs/legacy/`](docs/legacy/NOTICE.md): earlier documents kept for the record; **out of date, do not cite their numbers**

## Limitations

- Results are from a synthetic benchmark; relevance labels come from the generator, not human annotators.
- The injected-error verification test is in-distribution for the detector.
- Human evaluation of draft quality (tone, usefulness) has not been run.
- The rule-based analyser reaches about 78% intent accuracy and is weaker on indirectly phrased commands.
