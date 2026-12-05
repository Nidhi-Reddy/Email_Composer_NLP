// Part B: system design
const lib = require('./lib.js');
const { body, h1, h2, para, hang, table, figure, equation, algorithm, COL } = lib;
const D = require('./data.js');
const { f, L } = D;

const W = L.ranking_weights.hand_set.weights;

function design() {
  return [
    h1('IV', 'System Design'),
    h2('A', 'Overview'),
    body(`Fig. 1 shows the seven stages. A command is analysed into an intent, recipient string, action, topic, deadline expression, urgency and tone (rule-based baseline, or an LLM analyser whose output is validated against a strict schema). The recipient is resolved in the active context. Evidence is retrieved and ranked from that context only. A template is selected, a typed fact set is built, drafts are generated, and each draft is verified. The pipeline is a function of a single-context data object and a template list, with no dependence on a web framework or database, which makes every stage unit-testable and lets the evaluation harness run the same code as the service.`),
  ];
}
function design2() {
  const sigTable = table('Ranking signals', [900, 2559, 1300],
    ['Signal', 'Definition', 'Hand-set weight'],
    [['semantic', 'Mean of per-ranker normalised scores (BM25 divided by its maximum; TF-IDF cosine; dense cosine if enabled)', f(W.semantic, 2)],
     ['intent', '1 if the email intent equals the command intent, 0.5 within a follow-up/status group, else 0', f(W.intent, 2)],
     ['entity', 'Share of the command\u2019s keywords and topic terms present in the email', f(W.entity, 2)],
     ['temporal', 'Exponential recency, Eq. (5); omitted if the timestamp cannot be parsed', f(W.temporal, 2)],
     ['thread', '1 if the email is in the query thread; otherwise the best semantic score within its own thread', f(W.thread, 2)],
     ['recipient', '1 if the resolved recipient is a party of the email, else 0', f(W.recipient, 2)],
     ['action', 'Share of the parsed action\u2019s content terms present in the email', f(W.action, 2)]],
    { align: ['left', 'left', 'center'], note: 'A signal that cannot be computed is excluded from Eq. (4) rather than replaced by a constant.' });

  const recTable = table('Recipient match types and confidence', [1500, 2259, 1000],
    ['Match type', 'Condition on normalised name tokens', 'Confidence'],
    [['Exact', 'Query tokens equal the contact\u2019s tokens', '1.00'],
     ['Partial full name', 'One token set contains the other', '0.92'],
     ['First name', 'Single query token equals the first token', '0.90'],
     ['Last name', 'Single query token equals the last token', '0.80'],
     ['Fuzzy', 'Sequence-match ratio \u2265 0.85 (one token) or 0.88 (full name)', '0.60 \u00d7 ratio']],
    { align: ['left', 'left', 'center'], note: 'A match is accepted if its confidence is at least 0.85 and the runner-up is more than 0.10 lower; otherwise the candidates are returned to the user.' });

  const lblTable = table('Verification labels', [1050, 3709],
    ['Label', 'Meaning'],
    [['Supported', 'Every structured value matches the fact set; every assertion is covered'],
     ['Contradicted', 'A value of the same kind as a fact disagrees with it (amount, percentage, time or date near a deadline cue, number with the same unit, greeting that does not name the recipient)'],
     ['Unsupported', 'A value, unknown name or assertion that no fact or evidence states'],
     ['Non-factual', 'Request, question or courtesy with no checkable content; excluded from the score']],
    { align: ['left', 'left'] });

  return [
    h2('B', 'Isolation by construction'),
    body(`Three mechanisms establish Eq. (1). First, a repository object is constructed with an explicit context identifier and is the only code that queries the email, contact and relationship tables for composition; it returns a *scoped data* object. A static test fails the build if any other module references the email model, and a second test requires every contact or relationship query in the management interface to filter on a context identifier. Second, scoped data and per-context indexes verify the owner of every row they receive and raise a scope-violation error on mismatch, so a programming error that mixes rows fails loudly. Third, an unknown context identifier is rejected with a not-found error; there is no default context. Indexes are immutable once built and cached per context in a registry that rebuilds an index only when a fingerprint of its emails changes, with builds serialised by a lock. This replaces a design in which one process-wide TF-IDF vectoriser was refitted on every request, so that concurrent requests for different contexts could overwrite each other\u2019s index.`),
    h2('C', 'Hybrid retrieval'),
    body(`Within a context, each email is indexed under BM25 [[bm25]] (k_{1}=1.5, b=0.75) and TF-IDF cosine similarity [[tfidf]]; a sentence-embedding ranker [[sbert]] can be added. Only documents with a positive score (above a similarity floor for the dense ranker) enter a ranking, and rankings are fused by RRF [[rrf]]:`),
    equation('e3'),
    body(`where R is the set of active rankers, R_{d} those that rank d, and k_{0}=60. The factor (k_{0}+1)/|R| scales the score to (0, 1]. Documents that no ranker scores are never returned: the earlier design padded short result lists with a constant similarity, which injected fake relevance, and that behaviour was removed. The 20 best candidates are re-ranked and the top k=5 are used.`, { noIndent: true }),
    h2('D', 'Multi-signal ranking'),
    body(`The ranker combines the seven signals of Table I. With I(d) the set of signals that can be computed for d,`),
    equation('e4'),
    ...sigTable,
    body(`so a missing signal changes the denominator instead of contributing an invented value. Recency decays exponentially,`, { noIndent: true }),
    equation('e5'),
    body(`with age a(d) in days and half-life h=30 days; linear and no decay are also implemented. Unparseable timestamps are logged and the signal is omitted. The default weights are hand-set and are labelled as such wherever they are reported. Weights can instead be learned: a logistic regression (class-balanced, L2 with C=1) is fitted to label top candidates as relevant or not, and its non-negative coefficients are normalised,`, { noIndent: true }),
    equation('e8'),
    body(`where \u03b2_{i} are the coefficients. Learned weights are written to a configuration file that the service loads. Section VI evaluates both choices on held-out queries; this is a weight-fitting step in the spirit of learning to rank [[lambdamart]], not a replacement for it.`, { noIndent: true }),
    h2('E', 'Recipient and role resolution'),
    body(`The recipient string is matched against the active context\u2019s contact book on normalised name tokens (Table II). Matching is on whole tokens, so \u201cRahul\u201d does not match \u201cRahulan\u201d, which a substring (SQL ILIKE) lookup would. A single confident match is accepted; two close matches produce an ambiguity response listing the candidates, and a pronoun-only command is reported as lacking a recipient. The role and formality are then read from the relationship table of the same context. If the person is not in the contact book the draft is still produced, labelled as having an unknown role, and the contact designation is used only when present and then marked as such.`),
    ...recTable,
    h2('F', 'Typed fact set'),
    body(`The fact set F(c, q) is a list of records (id, kind, subject, relation, value, source type, source identifier, text span, entities). Facts come from four sources: the context profile (sender name, role, organisation), the relationship (recipient name and role in this context), the command (task, resolved deadline and any values the user typed), and the retrieved evidence (the email metadata and each evidence sentence that contains a structured value). Missing sender or recipient data raises an error; the system never substitutes a placeholder identity. Because evidence facts are included, a draft may legitimately refer to an earlier date or quantity, and the verifier can distinguish that from an invented one. The same records drive the interface, which shows the provenance of every fact.`),
    h2('G', 'Controlled generation'),
    body(`The prompt contains the instruction, sender and recipient role, task, the fact list with identifiers F1, F2, \u2026, and up to three evidence excerpts (600 characters each) with identifiers E1, E2, \u2026, each delimited and described as data to draw on rather than instructions to follow [[indirect]]. The model must return JSON with three variants (professional, friendly, firm) that carry the same facts and list the evidence identifiers used; the response is validated strictly (exactly three variants, non-empty strings, cited identifiers a subset of those supplied). Providers are the Gemini API through its official SDK and any OpenAI-compatible endpoint, which allows an open-weights model; credentials are sent in headers, never in URLs. Failed or malformed responses are retried with exponential backoff, and after the last attempt the request fails with an error. There is no silent fallback to a different generator. A hand-written template generator exists for offline operation and as an experimental baseline; its output is labelled as a template baseline in the API and interface and must not be used to support claims about language-model generation. Temperature, seed, model, provider and attempts are returned with every result.`),
    h2('H', 'Claim verification'),
    body(`Algorithm 1 summarises verification. The greeting and sign-off are removed and the body is split into sentences; the subject is checked as one more claim. Structured values are extracted (money with currency and magnitude, percentages, ISO and written dates, weekdays, relative dates, times, labelled identifiers, and plain numbers with the following unit word) and compared with the fact set by kind (Table III). A value equal to a fact of its kind passes. A value that differs from a fact of its kind is a contradiction: an amount against a sourced amount in the same currency, a number against a sourced number with the same unit, or a date, weekday or time in a sentence with a deadline cue (by, before, due, until) when a deadline fact exists. Otherwise the value is unsupported. Capitalised words that appear in no source are reported as unknown names, except at the start of a sentence. Sentences that match assertion cues (for example \u201chas been approved\u201d, \u201cas we agreed\u201d, \u201cearlier\u201d, \u201cI will send\u201d) must be covered by the premises: at least 60 percent of their content stems must occur in the facts and evidence, or, if an entailment model is configured, the entailment probability must be at least 0.5, and a contradiction probability of 0.5 or more labels the sentence contradicted. A greeting that does not name the recipient is a contradiction. The draft score is`),
    equation('e6'),
    body(`where the counts are of supported, unsupported and contradicted sentences. It is not clamped, and it is undefined (reported as not available) when no sentence is checkable. Further checks are real tests rather than constants: the deadline must appear in a form that resolves to the deadline date, the greeting must name the recipient, the template\u2019s structural elements (greeting, sign-off naming the sender, deadline, offer of help) must be present, and elements that cannot be machine-checked are listed as unchecked. Flagged sentences can be removed and the draft re-verified. Finally, the three variants are compared for agreement on their structured values.`, { noIndent: true }),
    ...lblTable,
    ...algorithm('Algorithm 1.  Verification of one draft', [
      ['**Input:** draft (subject, body), fact set F, evidence excerpts', 0],
      ['1  parts \u2190 split(body) into greeting, content, closing', 0],
      ['2  claims \u2190 sentences(content) \u222a {subject}', 0],
      ['3  **for each** claim s **do**', 0],
      ['4  **for each** structured value v in s **do**', 1],
      ['5  compare v with the values of the same kind in F', 2],
      ['6  match \u2192 pass; same-kind mismatch \u2192 contradicted; none \u2192 unsupported', 2],
      ['7  flag capitalised words not found in any source', 1],
      ['8  **if** s matches an assertion cue **then**', 1],
      ['9  require coverage \u2265 0.60 (or NLI entailment \u2265 0.5)', 2],
      ['10  label s: contradicted > unsupported > supported;', 1],
      ['11  non-factual if nothing is checkable', 2],
      ['12  greeting must name the recipient, else contradicted', 0],
      ['13  **return** labels, reasons, V = n_{sup} / (n_{sup} + n_{uns} + n_{con})', 0],
    ]),
    body(`The method has known limits. Assertion cues are regular expressions and miss invented statements phrased without them; the coverage threshold is a heuristic; paraphrases with low lexical overlap can be flagged; names at the start of a sentence are not checked; and the entailment backend, though implemented and tested with a stub, was not run against a real model in this work.`, { noIndent: true }),
  ];
}
module.exports = { design, design2 };
