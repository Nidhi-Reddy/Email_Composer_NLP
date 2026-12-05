# Glossary — One-Line Technical Definitions

- **Communication Context**: An isolated environment (e.g. Company, Business, Personal) that defines sender identity, recipient roles, signature, and historical communications.
- **Context Isolation**: A security and architectural constraint ensuring data, emails, and relationships in one context do not leak into another context.
- **Recipient Relationship Resolution**: Determining a person's role based on both their identity AND the active context (e.g., Rahul is an Intern in Company, a Client in Business, and a Friend in Personal).
- **Natural-Language User Command**: A short, unstructured user instruction (e.g., *"Mail Rahul and ask him to follow up on testing by today"*).
- **NLP Semantics Extraction**: Parsing intent, recipient, primary action, topic, urgency, requested tone, and relative deadlines from user text.
- **Dynamic Relative Date Parsing**: Resolving terms like "today" or "next Monday" using actual backend system time (`datetime.now()`) rather than hardcoding dates.
- **Context-Scoped Retrieval**: Querying historical email threads filtered strictly by the active `context_id`.
- **Multi-Signal Evidence Ranking**: Scoring retrieved emails using 7 weighted signals (Semantic, Intent, Entity, Temporal, Thread, Recipient, Action) instead of plain similarity.
- **Semantic Similarity**: Measuring textual meaning overlap between the user query and historical email text using vector embeddings.
- **Adaptive Template Selection**: Automatically selecting a structured template matching detected intent, recipient relationship, urgency, and context preferences.
- **Evidence-Linked Factual Core**: A pre-generation structured object locking sender role, recipient role, action, deadline, and verified evidence to prevent LLM hallucinations.
- **Controlled Generation**: Prompting an LLM (Gemini API or safe Mock Generator) under strict factual core constraints to generate professional drafts.
- **Draft Variants**: Three distinct tone variations (*Professional*, *Friendly*, *Firm*) generated from the exact same factual core.
- **Post-Generation Claim Verification**: Extracting atomic claims from draft text and cross-referencing them against the Factual Core and evidence to compute a verification score.
- **Unsupported Claim Detection**: Identifying sentences containing facts, dates, or commitments not backed by retrieved evidence or user input.
- **Gmail Extension Layer**: A Manifest V3 Chrome browser extension that injects a Smart Composer side panel into Gmail and inserts generated drafts into Gmail Compose.
