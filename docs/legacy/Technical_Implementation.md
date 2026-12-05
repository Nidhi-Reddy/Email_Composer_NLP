# Technical Implementation & Database Schema

## 1. Technology Stack

| Layer | Component | Technology | Purpose |
|---|---|---|---|
| **Backend API** | App Server | **FastAPI (Python 3.10+)** | High-performance async REST API, CORS middleware, Pydantic schemas |
| **Database** | Relational DB | **SQLite 3 + SQLAlchemy** | Persistent storage for contexts, contacts, relationships, templates, history |
| **Retrieval Engine** | Vector Search | **Scikit-Learn (TF-IDF Vectorizer + Cosine Similarity)** | Lightweight, deterministic vector search without external vector DB overhead |
| **LLM Synthesizer** | Generative AI | **Google Gemini API (`gemini-1.5-flash`)** | Controlled synthesis under strict factual core constraints |
| **Fallback Generator**| Mock Engine | **Rule-Based Mock Generator** | Safe, instant offline draft synthesis when API key is unconfigured |
| **Frontend UI** | Web Dashboard | **React 18 + TypeScript + Vite + Vanilla CSS** | Premium dark SaaS interface, interactive pipeline visualizer, context drawer |
| **Browser Extension**| Chrome Plugin | **Chrome Extensions Manifest V3** | Gmail DOM injection, side panel drawer, one-click draft insertion into Gmail |

---

## 2. Database Schema

The system uses a SQLite relational database (`backend/app/db/database.py`).

### Tables Overview
1. **`contexts`**: `id`, `name`, `type`, `organization`, `user_name`, `designation`, `sender_email`, `signature`, `formality_pref`, `default_tone`, `created_at`.
2. **`contacts`**: `id`, `context_id`, `name`, `email`, `designation`, `organization`, `notes`, `created_at`.
3. **`relationships`**: `id`, `context_id`, `contact_name`, `role_or_relationship`, `formality_level`, `created_at`.
4. **`emails`**: `id`, `context_id`, `sender`, `recipient`, `subject`, `body`, `sent_at`, `thread_id`, `labels`.
5. **`templates`**: `id`, `name`, `category`, `structure`, `placeholders`, `formality_level`, `intent_keywords`, `is_custom`.
6. **`compositions`**: `id`, `context_id`, `user_command`, `nlp_analysis`, `retrieved_evidence`, `selected_template`, `factual_core`, `draft_variants`, `created_at`.

---

## 3. Directory Map

```
c:\Users\cheem\Desktop\NLP\
├── backend/
│   └── app/
│       ├── api/               # API endpoints (compose, contexts, templates, evaluation)
│       ├── nlp/               # Pipeline modules (interpreter, ranker, template_engine, factual_core, generator, verifier)
│       ├── context/           # Retriever & Vector store engine
│       ├── db/                # SQLite database models & initial seed dataset
│       └── main.py            # FastAPI application entry point
├── frontend/
│   ├── src/
│   │   ├── components/        # UI components (Sidebar, Header, PipelineVisualizer, Modals)
│   │   ├── pages/             # App pages (Composer, ContextManager, EvaluationDashboard, etc.)
│   │   ├── services/          # Axios/Fetch API client methods
│   │   └── types/             # TypeScript interface definitions
│   └── vite.config.ts         # Vite server proxy mapping /api -> http://127.0.0.1:8000
├── extension/
│   ├── manifest.json          # Chrome Manifest V3 extension configuration
│   ├── content.js             # Gmail DOM injection & compose editor insertion
│   ├── styles/content.css     # Injected Gmail dark SaaS drawer styles
│   └── popup/                 # Toolbar extension status popup
└── docs/                      # Project documentation suite
```

---

## 4. Multi-Signal Evidence Ranking Algorithm

The ranking engine (`backend/app/nlp/ranker.py`) computes a final score $S_{total} \in [0, 1]$ for each historical email candidate using 7 weighted sub-scores:

$$S_{total} = w_1 S_{sem} + w_2 S_{int} + w_3 S_{ent} + w_4 S_{temp} + w_5 S_{thr} + w_6 S_{rec} + w_7 S_{act}$$

| Weight | Signal ($S_i$) | Description |
|---|---|---|
| **0.35** | **Semantic Similarity ($S_{sem}$)** | Cosine similarity of TF-IDF vectors between user command and email body |
| **0.15** | **Intent Match ($S_{int}$)** | Overlap between command intent (*e.g., follow_up*) and email intent tag |
| **0.15** | **Entity Match ($S_{ent}$)** | Match between extracted command entities and email recipient/sender |
| **0.10** | **Temporal Recency ($S_{temp}$)** | Exponential decay score based on email timestamp age |
| **0.10** | **Thread Relevance ($S_{thr}$)** | Boost score for emails belonging to the active thread |
| **0.10** | **Recipient Match ($S_{rec}$)** | Direct string match score for specified recipient name |
| **0.05** | **Action Relevance ($S_{act}$)** | Match score between extracted primary action verb and email content |
