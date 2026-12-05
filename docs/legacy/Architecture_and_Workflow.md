# Architecture and System Workflow

## 1. High-Level Architecture Overview

The **Smart Email Composer with Context-Aware Analysis** replaces naive `Prompt -> LLM -> Email` generation with an **8-stage intermediate intelligence architecture**:

```
User Command ("Mail Rahul and ask him to follow up on testing by today.")
       │
       ▼
┌──────────────────────────────────────┐
│ 1. NLP Semantics Extraction          │  Intent, Recipient, Action, Topic, System-Time Date
└──────────────────┬───────────────────┘
                   │
                   ▼
┌──────────────────────────────────────┐
│ 2. Context Isolation Scope           │  Scope search to Active Context (Company / Business / Personal)
└──────────────────┬───────────────────┘
                   │
                   ▼
┌──────────────────────────────────────┐
│ 3. Context-Scoped Retrieval          │  Filter SQLite & Vector Index by active_context_id
└──────────────────┬───────────────────┘
                   │
                   ▼
┌──────────────────────────────────────┐
│ 4. Multi-Signal Evidence Ranking     │  Score = 0.35*Sem + 0.15*Int + 0.15*Ent + 0.10*Temp + 0.10*Thr + 0.10*Rec + 0.05*Act
└──────────────────┬───────────────────┘
                   │
                   ▼
┌──────────────────────────────────────┐
│ 5. Adaptive Template Selection       │  Match template (e.g. Follow-up Request, 93% confidence)
└──────────────────┬───────────────────┘
                   │
                   ▼
┌──────────────────────────────────────┐
│ 6. Evidence-Linked Factual Core      │  Lock verifiable facts & boundaries (Sender/Recipient Roles)
└──────────────────┬───────────────────┘
                   │
                   ▼
┌──────────────────────────────────────┐
│ 7. Controlled Generation             │  Produce 3 Draft Variants (Professional, Friendly, Firm)
└──────────────────┬───────────────────┘
                   │
                   ▼
┌──────────────────────────────────────┐
│ 8. Post-Generation Verification      │  Extract claims, check Factual Core, output support % badge
└──────────────────────────────────────┘
```

---

## 2. Pipeline Stage Breakdown

| Stage | Name | Input | Processing | Output |
|---|---|---|---|---|
| **1** | **NLP Semantics Extraction** | Natural language user text | Regex + entity parsing + dynamic date parsing (`datetime.now()`) | Extracted intent, recipient, action, topic, resolved date, urgency |
| **2** | **Context Isolation Scope** | Selected `context_id` | Enforces database query boundary; resolves recipient role per context | Active context profile + context-specific recipient role |
| **3** | **Context-Scoped Retrieval** | Query text + active `context_id` | Vector store embeddings + SQLite candidate query filtered by `context_id` | Context-scoped historical email candidates |
| **4** | **Multi-Signal Evidence Ranking** | Candidates + NLP semantics | Evaluates 7 weighted relevance signals | Ranked evidence list with individual signal score breakdowns |
| **5** | **Adaptive Template Selection** | Intent + context + urgency | Evaluates slot availability, intent match, and context rules | Recommended template, confidence %, reasoning checklist |
| **6** | **Evidence-Linked Factual Core** | Context + NLP + Evidence + Template | Formats verifiable boundary object | Locked pre-generation factual core structure |
| **7** | **Controlled Generation** | Factual Core + Prompts | Gemini API call with safe Mock Generator fallback | 3 Draft Variants (*Professional*, *Friendly*, *Firm*) |
| **8** | **Post-Generation Verification** | Draft variants + Factual Core | Sentence claim extraction & claim support verification | Verification score %, claim checklist, status badge |

---

## 3. The Rahul Benchmark Example Across Contexts

Instruction: **"Mail Rahul and ask him to follow up on testing by today."**

### Scenario A: Company Context
- **Sender**: Alex Mercer (*Project Manager | Acme Technologies*)
- **Rahul's Role in Context**: *Software Engineering Intern*
- **Formality**: Professional
- **Template Selected**: Follow-up / Status Request
- **Generated Draft (Professional)**:
  > *"Hi Rahul,\n\nPlease follow up on the pending testing activities and check the current status with the relevant team members. Kindly share the latest status and any blockers by today so that we can keep the project timeline on track.\n\nPlease let me know if you need any support.\n\nRegards,\nAlex Mercer\nProject Manager"*

---

### Scenario B: Business Context
- **Sender**: Alex Mercer (*Founder & CEO | Nova Venture Labs*)
- **Rahul's Role in Context**: *Enterprise Client / Investor*
- **Formality**: Executive / High Respect
- **Template Selected**: Executive Client Communication
- **Generated Draft (Professional)**:
  > *"Dear Rahul,\n\nI hope this email finds you well. Following up on our recent business discussions, I would appreciate an update regarding the testing milestone. Having your confirmation by today will ensure our strategic alignment moving forward.\n\nThank you for your partnership.\n\nSincerely,\nAlex Mercer\nFounder & CEO"*

---

### Scenario C: Personal Context
- **Sender**: Alex (*Individual*)
- **Rahul's Role in Context**: *Close Friend*
- **Formality**: Casual
- **Template Selected**: Casual Personal Message
- **Generated Draft (Friendly)**:
  > *"Hey Rahul,\n\nHope all is good! Just wanted to ask if you had a chance to look at testing? Let me know by today whenever you get a minute.\n\nCheers,\nAlex"*
