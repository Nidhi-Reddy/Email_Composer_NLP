import React, { useCallback, useEffect, useState } from 'react';
import { FlaskConical, Loader2 } from 'lucide-react';
import type { Ci, EvaluationResults } from '../types';
import { fetchEvaluationResults, runEvaluation, toProblem } from '../services/api';
import { fmt } from '../lib/scope';

const ci = (c?: Ci) => (c && c.mean !== null ? `${c.mean.toFixed(3)} [${c.lo?.toFixed(3)}, ${c.hi?.toFixed(3)}]` : 'n/a');

const Table: React.FC<{ head: string[]; rows: (string | number)[][] }> = ({ head, rows }) => (
  <div className="table-wrap">
    <table className="data">
      <thead><tr>{head.map((h, i) => <th key={h} className={i ? 'num' : ''}>{h}</th>)}</tr></thead>
      <tbody>{rows.map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j} className={j ? 'num' : ''}>{c}</td>)}</tr>)}</tbody>
    </table>
  </div>
);

const Card: React.FC<{ title: string; children: React.ReactNode }> = ({ title, children }) => (
  <section className="saas-card" style={{ marginBottom: 'var(--space-5)' }}><h3 className="panel-title">{title}</h3>{children}</section>
);

type Obj = Record<string, any>; // eslint-disable-line @typescript-eslint/no-explicit-any -- stored result sections are heterogeneous

export const EvaluationDashboard: React.FC = () => {
  const [res, setRes] = useState<EvaluationResults | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try { setRes(await fetchEvaluationResults()); setError(null); } catch (e) { setError(toProblem(e).message); }
  }, []);
  useEffect(() => { void load(); }, [load]);

  const run = async () => {
    setBusy(true); setError(null);
    try { setRes(await runEvaluation(1)); } catch (e) { setError(toProblem(e).message); } finally { setBusy(false); }
  };

  const m = res?.meta;
  const sys = res?.retrieval?.systems ?? {};
  const verification = res?.verification as Obj | undefined;
  const nlp = res?.nlp as Obj | undefined;
  const roles = res?.role_resolution as Obj | undefined;

  return (
    <div>
      <div className="row-between" style={{ marginBottom: 'var(--space-4)' }}>
        <div>
          <h2 className="panel-title" style={{ marginBottom: 0 }}><FlaskConical size={20} aria-hidden="true" /> Experiment results</h2>
          <p className="muted" style={{ fontSize: 'var(--fs-sm)' }}>Every number below was computed by the evaluation harness and read from the stored results file. Nothing is hard-coded.</p>
        </div>
        <button className="btn-primary" onClick={() => void run()} disabled={busy}>{busy ? <Loader2 size={16} className="animate-spin" /> : <FlaskConical size={16} />} Run experiment (1 seed, ~1 min)</button>
      </div>

      {error && <div className="alert alert-bad" role="alert">{error}</div>}
      {busy && <div className="alert alert-info" role="status">Running the harness on the server… this takes about a minute.</div>}
      {res && !res.available && <div className="alert alert-info">{res.message ?? 'No results yet.'} For multi-seed runs use <code>python -m app.evaluation.run --seeds 5</code>.</div>}

      {res?.available && m && (
        <>
          <div className="alert alert-warn" role="note" style={{ display: 'block', marginBottom: 'var(--space-5)' }}>
            <strong>Read this first.</strong>
            <ul style={{ paddingLeft: '1.1rem', marginTop: '.3rem' }}>{m.caveats.map((c) => <li key={c}>{c}</li>)}</ul>
          </div>
          <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginBottom: 'var(--space-4)' }}>
            Run {new Date(m.created_at).toLocaleString()} · seeds {m.seeds.join(', ')} · {m.n_contexts} contexts · {m.total_emails_across_seeds} emails · {m.total_labelled_commands_across_seeds} labelled commands · {m.benchmark} · {m.ci}
          </p>

          <Card title="Retrieval and context isolation (k = 5)">
            <Table head={['System', 'nDCG@5', 'MRR', 'Recall@5', 'Queries with a leak']}
              rows={Object.entries(sys).map(([name, v]) => [name, ci(v['ndcg@5']), ci(v['mrr']), ci(v['recall@5']), ci(v['leak_query'])])} />
            <h4 style={{ margin: 'var(--space-4) 0 .4rem' }}>Paired tests: full system vs. each baseline</h4>
            <Table head={['Baseline', 'Metric', 'Mean difference', '95% CI', 'p']}
              rows={(res.retrieval?.paired_tests_full_vs ?? []).map((t) => [t.full_system_vs, t.metric, fmt(t.mean_diff), `[${fmt(t.ci_lo)}, ${fmt(t.ci_hi)}]`, t.p_value < 0.001 ? '<0.001' : fmt(t.p_value)])} />
          </Card>

          <Card title="Ablations (change in nDCG@5 relative to the full system)">
            <Table head={['Variant', 'nDCG@5', 'Δ vs full']}
              rows={Object.entries(res.ablations ?? {}).map(([k, v]) => [k, ci(v['ndcg@5']), fmt(v['delta_ndcg@5_vs_full'])])} />
            <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginTop: '.5rem' }}>A positive Δ means removing that part improved the score on this benchmark, i.e. the part is not justified by this data.</p>
          </Card>

          {res.ranking_weights && (
            <Card title="Ranking weights: hand-set vs. learned (held-out queries)">
              <Table head={['Signal', 'Hand-set', 'Learned (mean over seeds)']}
                rows={Object.keys(res.ranking_weights.hand_set.weights).map((s) => [s, fmt(res.ranking_weights!.hand_set.weights[s], 2), fmt(res.ranking_weights!.learned.mean_weights[s], 2)])} />
              <p style={{ marginTop: '.5rem', fontSize: 'var(--fs-sm)' }}>
                Held-out nDCG@5: hand-set {ci(res.ranking_weights.hand_set.held_out_metrics['ndcg@5'])} · learned {ci(res.ranking_weights.learned.held_out_metrics['ndcg@5'])} ·
                difference {fmt(res.ranking_weights['paired_held_out_ndcg@5'].mean_diff)} (p = {fmt(res.ranking_weights['paired_held_out_ndcg@5'].p_value)})
              </p>
            </Card>
          )}

          {res.leakage && (
            <Card title="Leakage tests">
              <Table head={['Retrieval variant', 'Queries whose evidence contains another context’s fact']}
                rows={Object.entries(res.leakage.evidence_level).map(([k, v]) => [k, ci(v)])} />
              <p style={{ marginTop: '.5rem', fontSize: 'var(--fs-sm)' }}>
                Full pipeline, {res.leakage.pipeline_level.queries_run} commands: foreign facts in the prompt: <strong>{res.leakage.pipeline_level.prompts_with_foreign_fact}</strong>;
                in the drafts: <strong>{res.leakage.pipeline_level.drafts_with_foreign_fact}</strong>. <span className="muted">({res.leakage.pipeline_level.method})</span>
              </p>
            </Card>
          )}

          {verification && (
            <Card title="Verification: injected-error detection">
              <p className="muted" style={{ fontSize: 'var(--fs-sm)', marginBottom: '.5rem' }}>{verification.n_clean_drafts} clean drafts, {verification.n_injected_drafts} drafts with one injected error.</p>
              <Table head={['Verifier', 'Precision', 'Recall', 'F1', 'False-positive rate on clean drafts']}
                rows={[
                  ['This version (structured + coverage)', verification.new_verifier.precision, verification.new_verifier.recall, verification.new_verifier.f1, verification.new_verifier.clean_false_positive_rate],
                  ['Previous word-overlap rule', verification.legacy_verifier.precision, verification.legacy_verifier.recall, verification.legacy_verifier.f1, verification.legacy_verifier.clean_false_positive_rate],
                ]} />
              <h4 style={{ margin: 'var(--space-4) 0 .4rem' }}>Recall by error type</h4>
              <Table head={['Error type', 'Cases', 'This version', 'Previous rule']}
                rows={Object.entries(verification.per_error_type as Obj).map(([k, v]) => [k, v.n, v.recall, v.legacy_recall])} />
              <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginTop: '.5rem' }}>{verification.caveat}</p>
            </Card>
          )}

          {nlp && (
            <Card title={`Command understanding (${nlp.analyzer}, ${nlp.n_commands} commands)`}>
              <Table head={['Measure', 'Value [95% CI]']} rows={[
                ['Intent accuracy', ci(nlp.intent_accuracy)],
                ['Intent accuracy, common phrasings', fmt(nlp.intent_accuracy_by_phrasing_family?.common)],
                ['Intent accuracy, indirect phrasings', fmt(nlp.intent_accuracy_by_phrasing_family?.indirect)],
                ['Recipient accuracy', ci(nlp.recipient_accuracy)],
                ['Pronoun-only commands not guessed', ci(nlp.pronoun_commands_not_guessed)],
                ['Date resolution accuracy', ci(nlp.date_resolution_accuracy)],
                ['Topic token F1', ci(nlp.topic_token_f1)],
                ['Slot F1 (recipient + deadline)', fmt(nlp.slot_f1_recipient_deadline?.f1)],
              ]} />
            </Card>
          )}

          {roles && (
            <Card title={`Role resolution (${roles.n} commands)`}>
              <Table head={['Method', 'Role accuracy', 'Wrong', 'Asked user']} rows={[
                ['ILIKE substring (previous)', roles.ilike_substring_baseline.role_accuracy, roles.ilike_substring_baseline.wrong, 0],
                ['Scoped resolver', roles.scoped_resolver.role_accuracy, roles.scoped_resolver.wrong, roles.scoped_resolver.asked_user_to_disambiguate],
              ]} />
              <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginTop: '.5rem' }}>{roles.note}</p>
            </Card>
          )}

          {res.latency && (
            <Card title={`Latency per stage (mean of ${res.latency.n} runs)`}>
              <Table head={['Stage', 'ms']} rows={Object.entries(res.latency.mean_ms_per_stage).map(([k, v]) => [k, v])} />
              <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginTop: '.5rem' }}>{res.latency.note}</p>
            </Card>
          )}

          <Card title="LLM generation experiment">
            {res.generation?.status === 'run'
              ? <pre style={{ fontSize: 'var(--fs-xs)', whiteSpace: 'pre-wrap' }}>{JSON.stringify(res.generation, null, 2)}</pre>
              : <p className="muted">Not run. {res.generation?.reason}</p>}
          </Card>
        </>
      )}
    </div>
  );
};
