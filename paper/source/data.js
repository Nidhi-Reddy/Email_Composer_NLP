// Loads stored experiment results and exposes pooled, formatted values. Nothing in the paper is typed by hand.
const fs = require('fs');
const dir = '/home/claude/work/proj/backend/eval_results/';
const L = JSON.parse(fs.readFileSync(dir + 'latest.json'));
const ex = (n) => { const p = dir + n; return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p)) : null; };
const X = { scaling: ex('extra_scaling.json'), abl: ex('extra_verifier_ablation.json'), sweep: ex('extra_verifier_sweep.json'), raw: ex('extra_suites_raw.json'), diag: ex('extra_diagnose.json') };

const f = (x, d = 3) => (x === null || x === undefined ? 'n/a' : Number(x).toFixed(d));
const pct = (x, d = 1) => (x === null || x === undefined ? 'n/a' : (100 * Number(x)).toFixed(d));
const ci = (c, d = 3) => `${f(c.mean, d)} (${f(c.lo, d)}\u2013${f(c.hi, d)})`;
const sys = (k, m) => L.retrieval.systems[k][m];
const KEYS = { naive: '2_rag_all_tfidf (no isolation)', allhyb: '2b_rag_all_hybrid+ranking (no isolation)', filt: '3_rag_metadata_filter_only',
  scoped: '4b_scoped_hybrid (retrieval order, no multi-signal ranker)', full: '4_full_system' };

// ---- pooled suites over seeds
const seeds = X.raw ? Object.keys(X.raw.suites_raw).sort() : [];
const R = (fn) => seeds.map((s) => fn(X.raw.suites_raw[s]));
const sum = (a) => a.reduce((x, y) => x + y, 0);
const mean = (a) => sum(a) / a.length;

function pooledVerif() {
  const v = R((r) => r.verification);
  const tp = sum(v.map((x) => x.new_verifier.tp)), fp = sum(v.map((x) => x.new_verifier.fp)), fn = sum(v.map((x) => x.new_verifier.fn));
  const ltp = sum(v.map((x) => x.legacy_verifier.tp)), lfp = sum(v.map((x) => x.legacy_verifier.fp)), lfn = sum(v.map((x) => x.legacy_verifier.fn));
  const nClean = sum(v.map((x) => x.n_clean_drafts)), nInj = sum(v.map((x) => x.n_injected_drafts));
  const prf = (tp, fp, fn) => { const p = tp / (tp + fp || 1), r = tp / (tp + fn || 1); return { p, r, f1: 2 * p * r / (p + r || 1) }; };
  const kinds = {};
  for (const k of Object.keys(v[0].per_error_type)) {
    const n = sum(v.map((x) => x.per_error_type[k].n));
    kinds[k] = { n, rec: sum(v.map((x) => x.per_error_type[k].detected)) / n, leg: sum(v.map((x) => x.per_error_type[k].legacy_detected)) / n,
      loc: sum(v.map((x) => x.per_error_type[k].localised)), locn: sum(v.map((x) => x.per_error_type[k].localisable)) };
  }
  return { nClean, nInj, newv: { ...prf(tp, fp, fn), fpr: fp / nClean, tp, fp, fn }, leg: { ...prf(ltp, lfp, lfn), fpr: lfp / nClean, tp: ltp, fp: lfp, fn: lfn }, kinds };
}
function pooledRoles() {
  const r = R((x) => x.role);
  const n = sum(r.map((x) => x.n));
  return { n, old: sum(r.map((x) => x.ilike_substring_baseline.role_accuracy * x.n)) / n, oldWrong: sum(r.map((x) => x.ilike_substring_baseline.wrong)),
    neu: sum(r.map((x) => x.scoped_resolver.role_accuracy * x.n)) / n, newWrong: sum(r.map((x) => x.scoped_resolver.wrong)),
    asked: sum(r.map((x) => x.scoped_resolver.asked_user_to_disambiguate)) };
}
function pooledLeak() {
  const r = R((x) => x.leakage.pipeline_level);
  return { n: sum(r.map((x) => x.queries_run)), skipped: sum(r.map((x) => x.skipped)), prompts: sum(r.map((x) => x.prompts_with_foreign_fact)), drafts: sum(r.map((x) => x.drafts_with_foreign_fact)) };
}
function pooledNlp() {
  const r = R((x) => x.nlp);
  const g = (k) => mean(r.map((x) => x[k].mean));
  return { intent: g('intent_accuracy'), intentRange: [Math.min(...r.map((x) => x.intent_accuracy.mean)), Math.max(...r.map((x) => x.intent_accuracy.mean))],
    common: mean(r.map((x) => x.intent_accuracy_by_phrasing_family.common)), indirect: mean(r.map((x) => x.intent_accuracy_by_phrasing_family.indirect)),
    recipient: g('recipient_accuracy'), pron: g('pronoun_commands_not_guessed'), date: g('date_resolution_accuracy'), spurious: g('spurious_date_rate'),
    topic: g('topic_token_f1'), slotF1: mean(r.map((x) => x.slot_f1_recipient_deadline.f1)), nCmd: sum(r.map((x) => x.n_commands)) };
}
function pooledLatency() {
  const r = R((x) => x.latency);
  const stages = Object.keys(r[0].mean_ms_per_stage);
  const out = {};
  stages.forEach((s) => { out[s] = mean(r.map((x) => x.mean_ms_per_stage[s])); });
  return out;
}
module.exports = { L, X, f, pct, ci, sys, KEYS, seeds, sum, mean, pooledVerif, pooledRoles, pooledLeak, pooledNlp, pooledLatency };
