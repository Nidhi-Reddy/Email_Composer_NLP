// Part A: front matter, introduction, related work, problem formulation
const lib = require('./lib.js');
const { LineRuleType } = require('docx');
const { Paragraph, TextRun, Table, TableRow, TableCell, AlignmentType, WidthType, FONT, runs, body, h1, h2, para, hang, table, figure, equation, algorithm, NONE, COL } = lib;
const D = require('./data.js');
const { f, pct, ci, sys, KEYS, L } = D;
const BS = JSON.parse(require('fs').readFileSync('/home/claude/paper/bench_stats.json'));

const TITLE = 'Isolated by Construction, Verified Against Facts: Context-Scoped Retrieval and Claim Verification for Email Drafting';

function titleBlock() {
  const author = (n) => {
    const line = (t, o = {}) => new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 0 }, children: [new TextRun({ text: t, font: FONT, size: o.size || 18, italics: o.italics, bold: o.bold })] });
    return new TableCell({ width: { size: 3292, type: WidthType.DXA }, borders: { top: NONE, bottom: NONE, left: NONE, right: NONE }, margins: { top: 40, bottom: 40, left: 40, right: 40 },
      children: [line(`[Author ${n} Full Name]`, { size: 22 }), line('Department of [Department]', { italics: true }), line('[Institution]', { italics: true }), line('[City, Country]'), line('[email address or ORCID]')] });
  };
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 0, after: 160, line: 264, lineRule: LineRuleType.AUTO }, children: [new TextRun({ text: TITLE, font: FONT, size: 44 })] }),
    new Table({ width: { size: 9876, type: WidthType.DXA }, columnWidths: [3292, 3292, 3292], alignment: AlignmentType.CENTER,
      rows: [new TableRow({ children: [author(1), author(2), author(3)] })] }),
    new Paragraph({ spacing: { after: 120 }, children: [] }),
  ];
}

function abstractBlock() {
  const v = D.pooledVerif();
  const fullN = sys(KEYS.full, 'ndcg@5').mean, allN = sys(KEYS.allhyb, 'ndcg@5').mean, leak = sys(KEYS.allhyb, 'leak_query').mean;
  const abs = `Email drafting assistants that retrieve from a mailbox risk two failures: facts from one life context, such as an employer, surfacing in a message written in another, and fluent drafts that state dates, amounts or commitments that no source supports. This paper presents a drafting pipeline that addresses both and evaluates it with an open, seeded harness. Retrieval is isolated by construction: every read passes through a repository bound to one context, indexes are built per context, and mixed-context data raises an error. Recipient roles are resolved inside the active context, with ambiguity reported rather than guessed. The command, the sender profile, the resolved deadline and facts extracted from retrieved evidence form a typed fact set with provenance, and each generated sentence is checked against it with structured value checks, an unknown-name check and an assertion-coverage check. On a synthetic benchmark of three seeded runs (${BS.reduce((a, b) => a + b.emails, 0).toLocaleString('en-US')} emails and ${BS.reduce((a, b) => a + b.queries, 0).toLocaleString('en-US')} labelled commands) the full system reaches an nDCG score of ${f(fullN)} at rank five, against ${f(allN)} for the same ranking without isolation, which exposes another context\u2019s facts for ${pct(leak)} percent of queries; no leak was observed for the full system in evidence, prompts or drafts. On drafts with one injected error the verifier detects ${pct(v.newv.r)} percent of errors with no false positives on clean drafts, against ${pct(v.leg.r)} percent for the rule it replaces. We also report ablations, learned ranking weights and scaling, and the limits: the data are synthetic, no language model was evaluated, and there was no user study.`;
  const kw = 'email drafting, retrieval-augmented generation, context isolation, data leakage, factual consistency, claim verification, hallucination detection, recipient role resolution';
  return [
    new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 100, line: 216 }, indent: { firstLine: 0 }, children: [new TextRun({ text: 'Abstract\u2014', font: FONT, size: 18, bold: true, italics: true }), ...runs(abs, { size: 18, bold: true })] }),
    new Paragraph({ alignment: AlignmentType.JUSTIFIED, spacing: { after: 120, line: 216 }, children: [new TextRun({ text: 'Keywords\u2014', font: FONT, size: 18, bold: true, italics: true }), ...runs(kw, { size: 18, bold: true, italics: true })] }),
  ];
}

function intro() {
  return [
    h1('I', 'Introduction'),
    body(`People rarely write email from a single position. The same mailbox may hold messages sent as an employee, as a founder, as a student and as a family member, and the same person can appear in several of these roles: a colleague who is also a friend, or a client who is also an investor. Assistants that draft replies from a short instruction, from the early suggestion systems [[smartreply,smartcompose]] to current retrieval-augmented language models [[rag]], make this structure matter in two ways. First, retrieval over the whole mailbox can place information from one context into a message written in another. Information flows are appropriate only relative to the norms of the context in which they occur [[ctxint]], so a figure from a confidential client thread appearing in a message to a friend is a failure even when it is accurate. Second, generated text can state things that no source supports [[halluc]]. In email, an invented date, amount or commitment is not a stylistic flaw: it is a statement made in the sender\u2019s name.`),
    body(`The usual mitigations are partial. A metadata filter applied after retrieval removes foreign rows but only after they have competed for the top positions, so it costs recall; it also depends on every code path remembering to filter. Attributed generation [[alce]] and factual-consistency metrics [[factscore,true,selfcheck]] were developed mostly for long-form question answering over a fixed knowledge source and are not specialised to the short, value-dense statements of business email, where a single wrong number matters more than overall fluency. Studies of retrieval-augmented systems report that private retrieval data can be exposed through the model [[ragprivacy]], but evaluations of drafting assistants rarely measure, as an outcome, how often one context\u2019s facts reach another.`),
    body(`This paper takes the position that both properties should be enforced structurally and then measured, rather than requested in a prompt. We make four contributions.`),
    hang('C1.', `**Isolation by construction with a measured leakage rate.** Context-owned data is reachable only through a repository bound to one context. Each context has its own immutable index, and presenting a row from another context to a repository result or an index raises an error. A test suite plants unique facts in each context and asserts that they never reach another context\u2019s evidence, prompt or draft, even when the generator is a worst-case model that copies all evidence into its output.`),
    hang('C2.', `**Context-dependent recipient roles with explicit ambiguity handling.** The recipient is resolved against the active context\u2019s contact book with a confidence score, and the role, formality and tone follow from that context. Near ties are returned to the user as candidates instead of being resolved silently.`),
    hang('C3.', `**A typed, provenance-linked fact set and a verifier that checks drafts against it.** Facts carry their source and text span, include facts extracted from the retrieved evidence, and are the only premises a draft may rely on. The verifier labels each sentence supported, unsupported or contradicted, reports an unclamped score, and can remove flagged sentences and re-verify.`),
    hang('C4.', `**An open, seeded evaluation harness with negative results.** It generates a multi-context benchmark with planted cross-context traps, compares four system families, runs ablations, learns ranking weights on held-out queries and measures verification on injected errors. Several findings run against the design\u2019s initial assumptions, for example that a hand-set ranking signal reduces quality and that two verifier components are redundant on the injected-error test, and we report them.`),
    body(`We are explicit about scope. The benchmark is synthetic and relevance labels come from its generator; no language model was run in the experiments, so hallucination rates of real models are not measured; and no user study was conducted. The contribution is a design with enforced properties, a reproducible way to measure them, and evidence about which components matter on that benchmark. Section II reviews related work, Section III formalises the problem and threat model, Section IV describes the system, Section V the experimental setup, Section VI the results, and Sections VII and VIII discuss limitations and conclude.`),
  ];
}

function related() {
  return [
    h1('II', 'Related Work'),
    h2('A', 'Email assistance'),
    body(`Smart Reply [[smartreply]] suggests short replies to incoming messages at large scale, and Smart Compose [[smartcompose]] completes text as the user types. Both address latency-bound suggestion from the message or the typing prefix; neither is designed to compose a new message from an instruction using evidence retrieved from several separate contexts, or to check the generated statements against sources. The Enron corpus [[enron]] is the most widely used public email collection, but it consists of the mailboxes of employees of a single company, so it lacks the multi-context, same-person-different-role structure that this work targets.`),
    h2('B', 'Retrieval and ranking'),
    body(`Retrieval-augmented generation conditions a generator on passages retrieved from an external collection [[rag]]. Sparse retrieval with TF-IDF weighting [[tfidf]] and BM25 [[bm25]] remains a strong baseline, dense bi-encoder retrieval [[dpr]] and sentence embeddings [[sbert]] capture semantic similarity, and reciprocal rank fusion (RRF) [[rrf]] combines rankings without score calibration. Learning-to-rank methods such as LambdaMART [[lambdamart]] fit combinations of signals to relevance labels. Because language models use information in long contexts unevenly [[lostmiddle]], the number of evidence passages placed in a prompt should be small and well ranked. We use BM25, TF-IDF and optional dense retrieval fused with RRF, and a seven-signal ranker whose weights can be learned; the novelty lies in where retrieval is allowed to look, not in the ranking functions.`),
    h2('C', 'Hallucination and factual consistency'),
    body(`Hallucination in text generation is surveyed in [[halluc]]. Reference-free detection includes sampling-based consistency checks [[selfcheck]]; atomic-fact scoring decomposes long text into claims and measures the fraction supported by a knowledge source [[factscore]]; and TRUE [[true]] meta-evaluates factual-consistency metrics across tasks, finding that entailment-based approaches are strong. Entailment models are typically trained on corpora such as MultiNLI [[mnli]], and claim verification against evidence was formalised in FEVER [[fever]]. For retrieval-augmented systems, RAGAs [[ragas]] proposes reference-free measures of faithfulness and relevance, and ALCE [[alce]] evaluates generation with citations. These methods are designed for open-ended text. Business email differs in that the checkable content is mostly structured values (dates, amounts, quantities, identifiers, names) for which a deterministic comparison against a typed fact set is possible and auditable. We therefore use structured checks as the primary mechanism, a lexical coverage heuristic for assertions, and an optional entailment backend.`),
    h2('D', 'Privacy and security of retrieval pipelines'),
    body(`Zeng et al. [[ragprivacy]] study how retrieval-augmented generation can expose private data held in the retrieval store. Language models can also reproduce memorised training data [[carlini]], a distinct threat that this work does not address. Retrieved content can carry instructions that hijack an application, known as indirect prompt injection [[indirect]]; we therefore present retrieved email to the generator explicitly as data and never as instructions. Our threat model is narrower than adversarial extraction: it concerns structural cross-context exposure through shared state, post-hoc filtering and model copying, which we can both prevent by design and measure.`),
    h2('E', 'Temporal expressions'),
    body(`Rule-based normalisation of temporal expressions is a mature topic, with HeidelTime [[heideltime]] and SUTime [[sutime]] as widely used taggers. Commands such as \u201cby Friday\u201d must be resolved against an explicit reference time to a calendar date that the verifier can compare; we implement a compact rule-based resolver with documented conventions rather than a full tagger.`),
  ];
}

function problem() {
  return [
    h1('III', 'Problem Formulation and Threat Model'),
    h2('A', 'Setting'),
    body(`Let C be a set of contexts. For each context c the system holds a set of emails E_{c}, a contact book K_{c}, a set of role relationships R_{c} and a sender profile P_{c}. Write E for the union of all E_{c}. A request q consists of a short natural-language command and the active context c(q). The system returns three tone variants of a draft and a verification report. A request may read only the data of its own context:`),
    equation('e1'),
    body(`Here Read(q) is the set of stored rows accessed while serving q. Equation (1) is an invariant of the design, not a statistical property of a model: it is established by how data is reached.`, { noIndent: true }),
    h2('B', 'Leakage and quality metrics'),
    body(`For evidence retrieved with depth k, let top_{k}(q) be the k emails returned for q. The leakage rate over a query set Q is the fraction of queries whose evidence contains at least one email owned by another context:`),
    equation('e2'),
    body(`This is a conservative, query-level measure: one foreign email in the top k counts as a leak. Retrieval quality is measured with graded relevance labels using nDCG@k [[ndcg]], MRR and Recall@k (Section V).`, { noIndent: true }),
    h2('C', 'Verification objective'),
    body(`Let F(c, q) be the fact set of Section IV-F. A sentence of a draft is *checkable* if it contains a structured value or makes an assertion about a past or committed event. A checkable sentence is *supported* if every structured value in it matches a fact and every assertion is covered by the facts; *contradicted* if it contains a value of the same kind as a fact that disagrees with it (for example a different date near a stated deadline); and *unsupported* if it contains a value or assertion with no source. Sentences that only request, ask or offer assistance are *non-factual* and are excluded from scoring.`),
    h2('D', 'Threat model'),
    body(`We consider failures caused by software defects and by model behaviour: a shared mutable index that is refitted for a different context, a filter that is applied after ranking or not applied on some path, a default context substituted for an unknown one, retrieved content that a model copies into its output, and generated statements that no source supports. We do not consider a malicious operator, a compromised host, memorisation of training data [[carlini]], or adversarial email content beyond treating it as data [[indirect]]. Authentication in the prototype is a single bearer token; per-user authorisation is outside scope.`),
  ];
}
module.exports = { titleBlock, abstractBlock, intro, related, problem, TITLE };
