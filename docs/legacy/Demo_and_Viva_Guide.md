# Demo & Viva Presentation Guide

This guide provides spoken explanations and concise, natural answers for viva examinations and project demonstrations.

---

## 1. Spoken Project Summaries

### 30-Second Explanation (Elevator Pitch)
> "Our project is a **Smart Email Composer with Context-Aware Analysis**. Standard AI email tools use a simple *Prompt-to-LLM* approach that invents facts and ignores relationships. Our system introduces an intermediate intelligence pipeline that isolates communication contexts (like Company vs Business vs Personal), ranks past emails using multi-signal evidence, locks verified facts in a Factual Core, generates 3 tone variants, and line-by-line verifies the generated claims. It works as a full Web SaaS app and integrates into Gmail via a Chrome extension."

---

### 1-Minute Explanation (Standard Technical Pitch)
> "Most AI email generators treat every prompt the same way. But when you say **'Mail Rahul and ask him to follow up on testing by today'**, your relationship with Rahul completely changes the email. 
> 
> In a **Company** context, Rahul is an Intern, so the tone is managerial. In a **Business** context, Rahul is a VIP Client, so the tone is executive. In a **Personal** context, Rahul is a friend. 
> 
> Our system implements an 8-stage architecture: NLP command analysis, context-isolated retrieval, multi-signal evidence ranking, adaptive template selection, an evidence-linked factual core, controlled Gemini draft generation, post-generation verification, and optional insertion into Gmail. The extension only inserts the draft—the user always manually reviews and clicks Send."

---

### 2-Minute Explanation (Detailed Viva Overview)
> "In traditional AI email generation, passing raw user prompts directly to an LLM leads to two major problems: lack of context awareness and factual hallucinations.
> 
> We solved this by creating a novel 8-stage architecture:
> 
> First, **NLP Interpretation** extracts intent, action, topic, urgency, and resolves relative dates like 'today' from backend system time. 
> Second, **Context Isolation** locks the search scope to the active identity—such as Company, Business, or Personal.
> Third, **Context-Scoped Retrieval** fetches historical email threads exclusively within that context.
> Fourth, **Multi-Signal Evidence Ranking** scores emails using 7 weighted signals including semantic similarity, intent match, temporal recency, and recipient match.
> Fifth, **Adaptive Template Selection** chooses a structured template with a rationale checklist.
> Sixth, **Factual Core Construction** creates a locked boundary of verified facts before generation.
> Seventh, **Controlled Generation** produces 3 draft variants—Professional, Friendly, and Firm.
> Eighth, **Post-Generation Claim Verification** parses atomic claims from the text, checks them against the factual core, and highlights any unsupported statements with a verification score.
> 
> We built this using FastAPI, SQLite, Vector Embeddings, React TypeScript Vite, and a Chrome Manifest V3 extension. The extension acts purely as a UI layer inside Gmail and never automatically sends emails."

---

## 2. Answers to Likely Viva & Examiner Questions

### Q1: What is your project?
**Answer:** "It is a context-aware email composition and verification system that generates factually verified, multi-sentence professional emails from short natural language commands."

### Q2: What problem does it solve?
**Answer:** "It solves two problems: generic, single-sentence LLM outputs that ignore recipient relationships, and AI hallucinations where LLMs invent fake facts or commitments."

### Q3: What is a Communication Context?
**Answer:** "An isolated identity scope—like Company, Business, Personal, or University—that defines who the sender is, their designation, signature, contacts, and relationship rules."

### Q4: Why is context isolation necessary?
**Answer:** "To prevent data leaks between personal and professional lives. Company internal history should never leak into a personal or client email."

### Q5: What is Multi-Signal Evidence Ranking?
**Answer:** "Instead of relying only on vector similarity, we score emails using 7 signals: semantic similarity, intent match, entity match, temporal recency, thread relevance, recipient match, and action relevance."

### Q6: Why not use semantic similarity alone?
**Answer:** "Vector similarity often retrieves text that sounds similar but has the wrong intent, wrong recipient, or outdated information. Multi-signal ranking ensures total relevance."

### Q7: What is the Factual Core?
**Answer:** "A structured data boundary created before LLM generation. It locks the sender role, recipient role, action, deadline, and verified evidence so the LLM cannot invent details."

### Q8: Why generate three draft variants?
**Answer:** "To give the user choice. All three variants preserve the exact same facts, but differ in style: Professional (formal), Friendly (warm), and Firm (direct)."

### Q9: How do you prevent hallucinations?
**Answer:** "Through two layers: pre-generation constraints via the Factual Core, and post-generation claim verification that checks every sentence against the factual core."

### Q10: What is Claim Verification?
**Answer:** "An engine that extracts individual claims from generated drafts, checks them against allowed facts, flags unsupported claims, and outputs an Evidence Support Rate score."

### Q11: What role does Google Gemini play?
**Answer:** "Gemini acts as the controlled text synthesizer. It receives the Factual Core and template constraints to produce polished email copy. If Gemini is offline, a safe Mock Generator takes over."

### Q12: What is the Chrome Extension?
**Answer:** "It is an interface layer built with Manifest V3 that injects a Smart Composer side panel into Gmail, allowing users to generate and insert drafts directly into Gmail Compose."

### Q13: Does the system send emails automatically?
**Answer:** "No, absolutely not. The system only generates and inserts drafts into Gmail Compose. The user must review the draft and manually click Send."

### Q14: Why do you use a synthetic dataset?
**Answer:** "For safe prototype demonstration and benchmark evaluation without exposing real personal or corporate email data."

### Q15: What is your main technical contribution?
**Answer:** "The 8-stage intermediate architecture combining context isolation, multi-signal evidence ranking, factual core boundaries, and claim verification."

### Q16: What is the patent idea?
**Answer:** "The combination of context-scoped identity resolution, multi-signal evidence ranking, factual core locking, and post-generation claim verification."
