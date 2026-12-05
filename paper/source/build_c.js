// Part C: experimental setup, results, discussion, conclusion
const lib = require('./lib.js');
const { body, h1, h2, para, hang, table, figure, equation, COL } = lib;
const D = require('./data.js');
const { f, pct, ci, sys, KEYS, L, X } = D;
const BS = JSON.parse(require('fs').readFileSync('/home/claude/paper/bench_stats.json'));
const FIG = '/home/claude/paper/fig/';
const tot = (k) => BS.reduce((a, b) => a + b[k], 0);
const A = L.ranking_weights;
const paired = (sysKey, metric) => L.retrieval.paired_tests_full_vs.find((t) => t.full_system_vs === sysKey && t.metric === metric);

function setup() {
  const t4 = table('Benchmark statistics per run', [1759, 1000, 1000, 1000],
    ['Quantity', 'Run 0', 'Run 1', 'Run 2'],
    [['Contexts', ...BS.map((b) => b.contexts)], ['Emails', ...BS.map((b) => b.emails)], ['Threads', ...BS.map((b) => b.threads)], ['Contacts', ...BS.map((b) => b.contacts)],
     ['Labelled commands', ...BS.map((b) => b.queries)], ['\u2003with a deadline', ...BS.map((b) => b.deadline)], ['\u2003pronoun-only recipient', ...BS.map((b) => b.pronoun)],
     ['\u2003common phrasings', ...BS.map((b) => b.common)], ['\u2003indirect phrasings', ...BS.map((b) => b.indirect)],
     ['Mean emails graded 2 per command', ...BS.map((b) => f(b.rel2, 2))], ['Mean emails graded 1 per command', ...BS.map((b) => f(b.rel1, 2))]]);
  return [
    h1('V', 'Experimental Setup'),
    h2('A', 'Benchmark'),
    body(`No public corpus provides several contexts per user with the same person in different roles, so we generate a seeded benchmark (Table IV). Each run creates six contexts (company, business, personal, university, organisation, project). The same two people appear in every context with a different role and email address, and in one context a contact with a near-identical first name (\u201cRahulan\u201d) is added to test name collisions. Each context holds about 120 emails in threads of three to five messages; there is one thread per topic and project, and the ten topics (budget, testing, release, contract, onboarding, migration, audit, hiring, invoice, dashboard) are shared by all contexts, so vocabulary overlaps across contexts by design. Project names, reference identifiers, amounts and dates are unique within a context; every identifier owned by another context is therefore a detectable trap. Each context has 60 labelled commands built from 22 phrasing templates (16 common, six indirect), ten deadline expressions (nine resolvable plus none), and four recipient forms (full name, first name, lower-case first name, pronoun). Retrieval relevance is graded: 2 for the emails of the targeted thread, 1 for the same topic in other threads of the same context, 0 otherwise. Totals over three runs are ${tot('emails').toLocaleString('en-US')} emails and ${tot('queries').toLocaleString('en-US')} commands.`),
    ...t4,
    h2('B', 'Systems compared'),
    body(`(1) *Naive RAG*: TF-IDF retrieval over all emails with no isolation. (2) *All-email hybrid*: the full hybrid retrieval and ranking applied to the union of all contexts, i.e. everything except isolation. (3) *Metadata filter*: hybrid retrieval over all emails with the top 20 candidates then filtered to the active context, the common post-hoc design. (4) *Scoped hybrid*: isolation and hybrid retrieval, ordered by the retrieval score alone. (5) *Full system*: scoped retrieval with the seven-signal ranker. A direct-LLM baseline without retrieval has no retrieval metrics and belongs to the generation experiment, which was not run (Section VII).`),
    h2('C', 'Metrics and statistics'),
    body(`Retrieval is evaluated at k=5 with nDCG@k [[ndcg]] using gains 2^{g}-1,`),
    equation('e7'),
    body(`with MRR (first email graded 2), Recall@5 (of the emails graded 2) and the leakage rate of Eq. (2). Confidence intervals are 95 percent percentile bootstrap intervals [[bootstrap]] over queries, pooled over the three runs; differences between systems on the same queries use a paired bootstrap test with 5,000 resamples [[smucker]], so the smallest attainable two-sided p-value is about 0.0002. Queries within a context share threads and are therefore not independent; the intervals should be read as indicative and not as exact coverage. Command understanding is scored by intent accuracy, recipient accuracy, date-resolution accuracy, token-level F1 for the topic phrase, and micro-averaged precision, recall and F1 over recipient and deadline slots.`, { noIndent: true }),
    h2('D', 'Learning ranking weights'),
    body(`In each run the 360 commands are split by index parity: weights are fitted on even-indexed commands (candidates from the 20-best list, label 1 for emails graded 2) and the hand-set and learned weights are both scored on the odd-indexed commands. Missing signal values are replaced by the training mean for fitting only.`),
    h2('E', 'Injected-error verification test'),
    body(`For a sample of 250 commands per run the system builds the fact set and a *grounded draft* written only from it (a lead-in, one sentence quoted from the evidence, a deadline sentence and an offer of help). One error is then injected per copy: a wrong deadline date, a changed amount, a changed number, a greeting naming another person, an invented amount, an invented name, or an invented commitment (six sentence variants). A draft counts as detected if the verifier returns a warning or contradiction. Clean drafts measure false positives. The same drafts are scored by the previous verifier, which flagged a draft only when a sentence contained a dollar sign, \u201cmillion\u201d or \u201cnext year\u201d. This test is in-distribution for the detector, and its clean drafts quote the evidence verbatim, so false-positive rates are optimistic (Section VII).`),
    h2('F', 'Implementation and reproducibility'),
    body(`All experiments run on a CPU with no network access and no language model. The harness, the benchmark generator, the experiment scripts and the stored result files are part of the supplementary archive; \`python -m app.evaluation.run --seeds 3\` reproduces the main results in about four minutes, and the extra experiments of Sections VI-B, VI-G and VI-H are produced by \`python -m app.evaluation.extra\`. Seeds are fixed, so reruns reproduce every number reported here.`),
  ];
}

function results() {
  const full = (m) => sys(KEYS.full, m), allh = (m) => sys(KEYS.allhyb, m);
  const t5 = table('Retrieval quality and leakage (k = 5, three runs)', [1259, 1620, 620, 640, 620],
    ['System', 'nDCG@5 (95% CI)', 'MRR', 'R@5', 'Leak %'],
    [['Naive RAG (TF-IDF)', ci(sys(KEYS.naive, 'ndcg@5')), f(sys(KEYS.naive, 'mrr').mean), f(sys(KEYS.naive, 'recall@5').mean), D.pct(sys(KEYS.naive, 'leak_query').mean)],
     ['All-email hybrid', ci(allh('ndcg@5')), f(allh('mrr').mean), f(allh('recall@5').mean), D.pct(allh('leak_query').mean)],
     ['Metadata filter', ci(sys(KEYS.filt, 'ndcg@5')), f(sys(KEYS.filt, 'mrr').mean), f(sys(KEYS.filt, 'recall@5').mean), D.pct(sys(KEYS.filt, 'leak_query').mean)],
     ['Scoped hybrid', ci(sys(KEYS.scoped, 'ndcg@5')), f(sys(KEYS.scoped, 'mrr').mean), f(sys(KEYS.scoped, 'recall@5').mean), D.pct(sys(KEYS.scoped, 'leak_query').mean)],
     ['**Full system**', `**${ci(full('ndcg@5'))}**`, `**${f(full('mrr').mean)}**`, `**${f(full('recall@5').mean)}**`, `**${D.pct(full('leak_query').mean)}**`]],
    { note: `n = ${tot('queries').toLocaleString('en-US')} commands. Leak % is the share of queries with at least one email from another context in the top five.` });

  const S = X.scaling.scaling, sizes = Object.keys(S).sort((a, b) => a - b);
  const t6 = table('nDCG@5 as the mailbox grows', [1259, 900, 900, 900, 800],
    ['Emails per context', 'Naive RAG', 'All-email hybrid', 'Metadata filter', 'Full'],
    sizes.map((n) => [`${n} (${S[n].total_emails.toLocaleString('en-US')} total)`, f(S[n].systems.rag_all_tfidf['ndcg@5'].mean), f(S[n].systems.rag_all_hybrid_ranked['ndcg@5'].mean),
      f(S[n].systems.metadata_filter['ndcg@5'].mean), f(S[n].systems.full['ndcg@5'].mean)]),
    { note: 'Totals are over three runs; 360 commands per run in every setting.' });

  const hs = A.hand_set.held_out_metrics, ln = A.learned.held_out_metrics, pw = A['paired_held_out_ndcg@5'];
  const t7 = table('Hand-set versus learned weights on held-out commands', [1559, 1700, 750, 750],
    ['Weights', 'nDCG@5 (95% CI)', 'MRR', 'R@5'],
    [['Hand-set', ci(hs['ndcg@5']), f(hs.mrr.mean), f(hs['recall@5'].mean)], ['Learned (logistic regression)', ci(ln['ndcg@5']), f(ln.mrr.mean), f(ln['recall@5'].mean)]],
    { note: `Held-out commands: ${pw.n}. Paired difference in nDCG@5: ${f(pw.mean_diff)} (95% CI ${f(pw.ci_lo)} to ${f(pw.ci_hi)}, p = ${f(pw.p_value, 4)}).` });

  const P = D.pooledNlp(), Rl = D.pooledRoles();
  const t8 = table('Command understanding and role resolution', [2559, 1100, 1100],
    ['Measure', 'Rules / resolver', 'Previous method'],
    [['Intent accuracy (all)', f(P.intent), '\u2013'], ['\u2003common phrasings', f(P.common), '\u2013'], ['\u2003indirect phrasings', f(P.indirect), '\u2013'],
     ['Recipient accuracy', f(P.recipient), '\u2013'], ['Pronoun-only commands not guessed', f(P.pron), '\u2013'],
     ['Date-resolution accuracy', f(P.date), '\u2013'], ['Spurious date rate (no deadline)', f(P.spurious), '\u2013'],
     ['Topic token F1', f(P.topic), '\u2013'], ['Slot F1 (recipient and deadline)', f(P.slotF1), '\u2013'],
     ['Role accuracy (' + Rl.n + ' commands)', f(Rl.neu), f(Rl.old)], ['Role errors', Rl.newWrong, Rl.oldWrong], ['Asked the user to disambiguate', Rl.asked, '0']],
    { note: `Means over three runs of ${P.nCmd / 3} commands. The previous method extracts the recipient with two regular expressions and looks it up with a substring match.` });

  const V = D.pooledVerif();
  const kinds = [['wrong_date', 'Wrong date'], ['wrong_number', 'Wrong number'], ['wrong_amount', 'Wrong amount'], ['wrong_recipient', 'Wrong greeting name'],
    ['invented_amount', 'Invented amount'], ['invented_name', 'Invented name'], ['invented_commitment', 'Invented commitment']];
  const t9 = table('Injected-error detection (three runs pooled)', [1859, 700, 1100, 1100],
    ['Error type', 'Cases', 'This verifier', 'Previous rule'],
    [...kinds.map(([k, lab]) => [lab, V.kinds[k].n, f(V.kinds[k].rec), f(V.kinds[k].leg)]),
     ['**All errors**', `**${V.nInj}**`, `**${f(V.newv.r)}**`, `**${f(V.leg.r)}**`],
     ['Precision', '', f(V.newv.p), f(V.leg.p)], ['F1', '', f(V.newv.f1), f(V.leg.f1)],
     ['False-positive rate (' + V.nClean + ' clean)', '', f(V.newv.fpr), f(V.leg.fpr)]],
    { note: 'Detected = verdict is a warning or contradiction. Entries are recall unless stated.' });

  const EX = JSON.parse(require('fs').readFileSync('/home/claude/paper/example.json'));
  const short = (t, n = 46) => (t.length > n ? t.slice(0, n - 1) + '\u2026' : t);
  const LAB = { supported: 'Supported', unsupported: 'Unsupported', contradicted: 'Contradicted', non_factual: 'Non-factual' };
  const tEx = table('Verification output for a draft with two injected errors', [2000, 950, 1809],
    ['Sentence', 'Label', 'Reason'],
    EX.claims.filter((c) => c.where !== 'subject').map((c) => [short(c.text), LAB[c.label], c.reason ? short(c.reason.replace('assertion with lexical coverage', 'coverage').replace('; no source states it', ''), 52) : '\u2013']),
    { align: ['left', 'left', 'left'], note: `Command: \u201c${EX.command}\u201d (benchmark run 0). Deadline fact: ${EX.deadline_iso}. Injected: a wrong deadline date and an invented commitment. Draft status: ${EX.status.replace(/_/g, ' ').toLowerCase()}; support rate ${EX.score}%.` });

  const ab = X.abl.verifier_ablation, sw = X.sweep.verifier_sweep;
  const t10 = table('Verifier components and coverage threshold', [1959, 700, 700, 700, 900],
    ['Configuration', 'Prec.', 'Recall', 'F1', 'Invented commit. recall'],
    [['Full (threshold 0.60)', f(ab.full.precision), f(ab.full.recall), f(ab.full.f1), f(ab.full.per_error_type.invented_commitment.recall)],
     ['\u2212 unknown-name check', f(ab.without_proper_noun_check.precision), f(ab.without_proper_noun_check.recall), f(ab.without_proper_noun_check.f1), f(ab.without_proper_noun_check.per_error_type.invented_commitment.recall)],
     ['\u2212 assertion coverage', f(ab.without_assertion_coverage.precision), f(ab.without_assertion_coverage.recall), f(ab.without_assertion_coverage.f1), f(ab.without_assertion_coverage.per_error_type.invented_commitment.recall)],
     ['Structured values only', f(ab.entities_only.precision), f(ab.entities_only.recall), f(ab.entities_only.f1), f(ab.entities_only.per_error_type.invented_commitment.recall)],
     ...Object.keys(sw).map((t) => [`Threshold ${t}  (clean FP ${f(sw[t].clean_fp_rate, 2)})`, f(sw[t].precision), f(sw[t].recall), f(sw[t].f1), f(sw[t].per_error_type.invented_commitment.recall)])],
    { note: 'Three runs pooled. FP = false-positive rate on clean drafts.' });

  const lat = D.pooledLatency();
  const stageNames = { nlp: 'Command analysis', recipient_resolution: 'Recipient resolution', retrieval_and_ranking: 'Retrieval and ranking', template_selection: 'Template selection', fact_construction: 'Fact construction', generation: 'Generation (template)', verification: 'Verification (3 drafts)' };
  const t11 = table('Mean latency per stage (CPU, template generator)', [2759, 1000],
    ['Stage', 'ms'], [...Object.keys(stageNames).filter((k) => lat[k] !== undefined).map((k) => [stageNames[k], f(lat[k], 2)]),
      ['**Total**', `**${f(Object.values(lat).reduce((a, b) => a + b, 0), 2)}**`]],
    { note: 'Mean of three runs of 60 commands each, measured on an otherwise idle CPU after a warm-up; includes building each context\u2019s index on its first request. Language-model latency is not included because no model was run.' });

  const fullN = full('ndcg@5'), fAH = paired(KEYS.allhyb, 'ndcg@5'), fMF = paired(KEYS.filt, 'ndcg@5'), fNV = paired(KEYS.naive, 'ndcg@5'), fSC = paired(KEYS.scoped, 'ndcg@5');
  const ABL = L.ablations;
  const leak = D.pooledLeak();
  return [
    h1('VI', 'Results'),
    h2('A', 'Retrieval quality and leakage'),
    body(`Table V and Fig. 2 compare the five systems. The full system reaches nDCG@5 of ${ci(fullN)}, against ${ci(allh('ndcg@5'))} for the same ranking applied to all email, a paired difference of ${f(fAH.mean_diff)} (95% CI ${f(fAH.ci_lo)} to ${f(fAH.ci_hi)}). Removing isolation therefore costs quality as well as safety on this benchmark: other contexts hold same-topic emails that outrank the targeted thread. The all-email systems leak another context\u2019s facts into the top five for ${D.pct(allh('leak_query').mean)} percent (hybrid) and ${D.pct(sys(KEYS.naive, 'leak_query').mean)} percent (naive) of queries. The metadata filter reaches no leak by construction of its filter but retrieves much less: its nDCG@5 is ${f(sys(KEYS.filt, 'ndcg@5').mean)} and Recall@5 ${f(sys(KEYS.filt, 'recall@5').mean)}, because foreign emails consume candidate slots before the filter runs. The full system improves on the metadata filter by ${f(fMF.mean_diff)} nDCG@5 and on the scoped hybrid in retrieval order by ${f(fSC.mean_diff)}, which isolates the contribution of the multi-signal ranker. All paired differences against the full system, for nDCG@5, MRR and Recall@5, have p < 0.001.`),
    ...figure(FIG + 'fig2_retrieval.png', `Retrieval quality (a) and cross-context leakage (b) for the five systems. Whiskers are 95% bootstrap confidence intervals over ${tot('queries').toLocaleString('en-US')} commands. Navy: full system; orange: systems that leak.`, 3.45),
    ...t5,
    h2('B', 'Scaling with mailbox size'),
    body(`Fig. 3 and Table VI repeat the comparison with 40, 120 and 300 emails per context. At 40 emails per context the metadata filter is competitive (nDCG@5 ${f(S['40'].systems.metadata_filter['ndcg@5'].mean)} against ${f(S['40'].systems.full['ndcg@5'].mean)} for the full system), because few foreign emails compete for the candidate slots. As the mailbox grows the filter degrades faster than every scoped alternative, to ${f(S['300'].systems.metadata_filter['ndcg@5'].mean)} at 300 emails per context against ${f(S['300'].systems.full['ndcg@5'].mean)}. All systems lose quality with size on this benchmark, because more threads share each topic; this is a property of the benchmark, and the absolute values should not be extrapolated to real mail. The full system never leaks in any setting; the all-email hybrid leaks for ${D.pct(S['40'].systems.rag_all_hybrid_ranked.leak_query.mean, 0)}, ${D.pct(S['120'].systems.rag_all_hybrid_ranked.leak_query.mean, 0)} and ${D.pct(S['300'].systems.rag_all_hybrid_ranked.leak_query.mean, 0)} percent of queries.`),
    ...figure(FIG + 'fig3_scaling.png', 'nDCG@5 as the number of emails per context grows. Whiskers are 95% bootstrap intervals (three runs, 360 commands each).', 3.45),
    ...t6,
    h2('C', 'Ablations'),
    body(`Fig. 4 reports the change in nDCG@5 when one component of the full system is removed. Removing isolation (\u2212${f(Math.abs(ABL.without_isolation['delta_ndcg@5_vs_full']))}) and the recipient signal (\u2212${f(Math.abs(ABL.without_recipient_signal['delta_ndcg@5_vs_full']))}) cost the most, followed by the semantic signal (\u2212${f(Math.abs(ABL.without_semantic_signal['delta_ndcg@5_vs_full']))}). The recipient signal is effective here because threads in this benchmark are tied to one partner. Removing TF-IDF from the fusion (BM25 only) slightly improves quality (+${f(ABL.retrieval_bm25_only['delta_ndcg@5_vs_full'])}), so the fusion is not shown to help on this data, whereas removing BM25 hurts (\u2212${f(Math.abs(ABL.retrieval_tfidf_only['delta_ndcg@5_vs_full']))}). Most importantly, removing the hand-set **intent** signal improves nDCG@5 by ${f(ABL.without_intent_signal['delta_ndcg@5_vs_full'])}: the email intent labels are determined by topic, not by the phrasing of the command, so the signal pulls in the wrong direction. Removing the temporal or action signal, or changing the decay, moves nDCG@5 by at most ${f(Math.max(...['without_temporal_signal', 'without_action_signal', 'decay_none', 'decay_linear'].map((k) => Math.abs(ABL[k]['delta_ndcg@5_vs_full']))))}; the benchmark has no recency structure in its labels, so it cannot support a choice of decay.`),
    ...figure(FIG + 'fig4_ablation.png', 'Change in nDCG@5 when a component of the full system is removed or altered (mean over three runs). Orange: quality decreases; green: quality increases.', 3.45),
    h2('D', 'Learned ranking weights'),
    body(`Fig. 5 contrasts the hand-set weights with the weights learned on half of each run. Learning moves almost all weight to the recipient (${f(A.learned.mean_weights.recipient, 2)}), thread (${f(A.learned.mean_weights.thread, 2)}), semantic (${f(A.learned.mean_weights.semantic, 2)}) and entity (${f(A.learned.mean_weights.entity, 2)}) signals and assigns ${f(A.learned.mean_weights.intent, 2)} to intent and ${f(A.learned.mean_weights.action, 2)} to action, in agreement with the ablation. On held-out commands (Table VII) the learned weights raise nDCG@5 from ${f(hs['ndcg@5'].mean)} to ${f(ln['ndcg@5'].mean)}, a paired difference of ${f(pw.mean_diff)} (p = ${f(pw.p_value, 4)}). The hand-set weights are therefore not justified by this data. We nevertheless keep them as the shipped default, labelled as hand-set, because weights fitted to a synthetic benchmark should not be adopted for real mail; the service loads learned weights from a file when they are trained on real labels.`),
    ...figure(FIG + 'fig5_weights.png', 'Ranking-signal weights: hand-set versus learned by logistic regression (mean of three runs).', 3.45),
    ...t7,
    h2('E', 'Command understanding and role resolution'),
    body(`Table VIII summarises the rule-based analyser, which is the baseline that an LLM analyser has to beat. Recipient and date accuracy are ${f(P.recipient, 2)} and ${f(P.date, 2)}; these high values mostly show that the benchmark\u2019s phrasings lie within what the rules were written for and should not be read as general accuracy. Intent accuracy is ${f(P.intent)} (range ${f(P.intentRange[0])} to ${f(P.intentRange[1])} over runs) and is lower for indirect phrasings (${f(P.indirect)}) than for common ones (${f(P.common)}); topic token F1 is ${f(P.topic)}. These are the informative numbers and they leave clear room for a learned analyser, which is implemented with strict output validation but was not run. Pronoun-only commands are never resolved to a person (${f(P.pron, 2)}). For roles, the scoped resolver gives the correct role for ${f(Rl.neu, 2)} of ${Rl.n} commands and never silently guesses, against ${f(Rl.old, 2)} for the previous extraction and substring lookup, whose errors come from phrasings its regular expressions miss and from the deliberate collision between \u201cRahul\u201d and \u201cRahulan\u201d. The collision cases favour the new method by design.`),
    ...t8,
    h2('F', 'Verification of injected errors'),
    body(`Table IX and Fig. 6 report detection over ${V.nInj.toLocaleString('en-US')} drafts with one injected error and ${V.nClean} clean drafts. The verifier detects ${f(V.newv.r)} of the errors with precision ${f(V.newv.p)} and no false positive on the clean drafts, whereas the previous rule detects ${f(V.leg.r)} with a false-positive rate of ${f(V.leg.fpr)}, because it flags every dollar sign, including supported ones. The previous rule is as good as the new one only for amounts, which it was built around. ${(() => { const dg = X.diag.diagnose; const low = Object.entries(V.kinds).filter(([, v]) => v.rec < 0.99).sort((a, b) => a[1].rec - b[1].rec).map(([k, v]) => `${k.replace('_', ' ')} (${f(v.rec)})`); return `The types with recall below 0.99 are ${low.join(' and ')}. For wrong dates, in all ${dg.wrong_date.missed} of the ${dg.wrong_date.missed} missed cases (of ${dg.wrong_date.n} injected) the wrong date equals another date that appears in the retrieved evidence; such a date is a legitimate premise, and a value-level check cannot tell which allowed date belongs to the deadline, so this is a limit of the method and not a coding error. We did not analyse the missed wrong numbers. Invented commitments are detected in ${f(V.kinds.invented_commitment.rec)} of cases, but all six injected sentences contain an assertion cue, so this figure describes the cue list and not arbitrary invented statements.`; })()}`),
    ...figure(FIG + 'fig6_verifier.png', 'Recall of the previous rule and of the present verifier by injected-error type (three runs pooled).', 3.45),
    ...t9,
    body(`Table X shows the verifier\u2019s output for one benchmark command in which a wrong deadline date and an invented commitment were injected into a grounded draft: the wrong date is labelled contradicted because it conflicts with the deadline fact, the invented commitment is unsupported because no source states it, the sentence quoted from the evidence is supported, and requests are excluded from the score.`, { noIndent: true }),
    ...tEx,
    body(`Leakage was also measured at the level of the full pipeline. In ${leak.n} commands, with a worst-case generator that copies every evidence block into all three drafts, the number of prompts containing an identifier or project name owned by another context was ${leak.prompts} and the number of drafts containing one was ${leak.drafts} (${leak.skipped} commands were skipped because the recipient was a pronoun or ambiguous). The same check on the evidence of the other systems is the leak column of Table V.`, { noIndent: true }),
    h2('G', 'Verifier components and threshold'),
    body(`Table XI removes verifier components one at a time. Dropping the unknown-name check changes nothing on this test: the invented-name sentences also contain assertion cues, so the assertion-coverage check catches them, and the two components are redundant here. Dropping assertion coverage reduces recall to ${f(ab.without_assertion_coverage.recall)}, mostly through invented commitments (${f(ab.without_assertion_coverage.per_error_type.invented_commitment.recall)}), and structured values alone reach ${f(ab.entities_only.recall)}, missing invented names entirely. The coverage threshold was fixed at 0.60 before any experiment and was not tuned. Recall on invented commitments rises with the threshold, from ${f(sw['0.3'].per_error_type.invented_commitment.recall)} at 0.30 to ${f(sw['0.9'].per_error_type.invented_commitment.recall)} at 0.90, but the false-positive rate on clean drafts jumps from ${f(sw['0.6'].clean_fp_rate, 2)} at 0.60 to ${f(sw['0.75'].clean_fp_rate, 2)} at 0.75 and ${f(sw['0.9'].clean_fp_rate, 2)} at 0.90, because even the clean drafts contain lead-in words that are not in the sources. The operating point is therefore an explicit precision-recall trade-off, and for real drafts it should be calibrated on labelled data.`),
    ...t10,
    h2('H', 'Latency'),
    body(`Without a language model the pipeline completes in ${f(Object.values(lat).reduce((a, b) => a + b, 0), 1)} ms on average on a CPU (Table XII), dominated by verification and retrieval. In deployment, generation latency will dominate and depends on the model; we did not measure it.`),
    ...t11,
  ];
}

function discussion() {
  return [
    h1('VII', 'Discussion and Limitations'),
    h2('A', 'What the results support'),
    body(`Three conclusions are supported by the experiments. First, isolation by construction removes cross-context exposure completely in evidence, prompts and drafts on this benchmark, and does so without the recall penalty of a post-hoc filter; the penalty grows with mailbox size (Section VI-B). Second, resolving roles inside the context and refusing to guess on ambiguous or pronoun-only recipients is feasible with a simple confidence rule and removes the errors of substring lookup. Third, checking drafts against a typed fact set detects most injected structured errors that a rule keyed to dollar signs misses, and reports an honest score; the analyses of Section VI-G show which parts do the work. The finding that two hand-set design decisions (the intent signal and the default weights) were not justified, and that two verifier components are redundant on the test, is itself a result of having an executable evaluation.`),
    h2('B', 'Threats to validity'),
    body(`*Construct and internal validity.* The benchmark, the phrasing templates, the relevance labels and the injected errors were designed by the authors alongside the system, which risks circularity. Relevance is thread membership, which is a proxy for usefulness. Recipient and date accuracy are near perfect because the phrasings are within what the rules cover. The verification test is in-distribution, and its clean drafts quote the evidence verbatim, so the false-positive rate of 0 is optimistic; natural language-model output includes paraphrase, hedging and subtle contradictions that the lexical coverage heuristic can misjudge. *External validity.* All data are synthetic and in English, the benchmark has a particular topic structure, and absolute numbers will differ on real mail. A public-corpus loader exists but commands and relevance labels would still need human annotation. *Statistical validity.* Bootstrap intervals treat queries as independent although they share threads, and three runs are few. *Not evaluated.* No language model was run, so hallucination rates of real models, tone separation, tone fit, usefulness, cost and generation latency are not measured; the dense retriever and entailment backend are implemented but were not run against real models; learned-to-rank methods beyond logistic regression were not tried; and no user study or ethics review was conducted.`),
    h2('C', 'Practical and ethical considerations'),
    body(`Email is private data. The prototype stores drafts, scores and email identifiers in its history but not copies of email bodies, deletes history after a configurable retention period, and offers deletion on demand. The browser extension fills the compose window and never sends. Flagged sentences are shown with reasons, and the interface labels template-baseline output as such so that it is not mistaken for model output. A verifier that reports a high score can still be wrong, so the system presents it as decision support for a human reader, not as a guarantee.`),
  ];
}

function conclusion() {
  return [
    h1('VIII', 'Conclusion'),
    body(`We presented an email drafting pipeline that treats two properties as structural requirements: a request can read only the data of its own context, and a draft may state only what a typed, provenance-linked fact set supports. On a seeded synthetic benchmark, the design eliminated observed cross-context leakage, retained retrieval quality that a post-hoc filter loses as mailboxes grow, resolved context-dependent roles without silent guessing, and detected most injected factual errors with no false positive on clean drafts, while ablations showed which components matter and which hand-set choices were not justified. The main next steps are evaluating real language models with the generation experiment and the entailment backend, annotating a public email corpus with commands and relevance judgements, learning the verification threshold on human-labelled drafts, and a user study of whether inline flags and one-click repair help writers catch errors.`),
    body(`**Reproducibility.** The supplementary archive contains the full source, the benchmark generator, the experiment scripts and the stored result files from which every table and figure in this paper is produced.`, { noIndent: true }),
  ];
}
module.exports = { setup, results, discussion, conclusion };
