import React, { useState } from 'react';
import { GitCompare, Loader2 } from 'lucide-react';
import type { ApiProblem, ComparisonResponse } from '../types';
import { fetchContextComparison, toProblem } from '../services/api';
import { contextColor, fmtPct } from '../lib/scope';

export const ComparisonPage: React.FC = () => {
  const [command, setCommand] = useState('');
  const [busy, setBusy] = useState(false);
  const [data, setData] = useState<ComparisonResponse | null>(null);
  const [problem, setProblem] = useState<ApiProblem | null>(null);

  const run = async () => {
    if (!command.trim()) return;
    setBusy(true); setProblem(null);
    try { setData(await fetchContextComparison(command.trim())); } catch (e) { setData(null); setProblem(toProblem(e)); } finally { setBusy(false); }
  };

  return (
    <div>
      <h2 className="panel-title"><GitCompare size={20} aria-hidden="true" /> Same command, every context</h2>
      <p className="muted" style={{ marginBottom: 'var(--space-4)' }}>
        Runs one command separately in each context. Each run reads only its own context, so the recipient's role, the tone and the evidence can differ.
      </p>
      <div className="row" style={{ marginBottom: 'var(--space-5)' }}>
        <label htmlFor="cmp" className="sr-only">Command</label>
        <input id="cmp" className="saas-input" value={command} onChange={(e) => setCommand(e.target.value)} placeholder="e.g. Mail Rahul and ask him to follow up on testing by today"
          onKeyDown={(e) => { if (e.key === 'Enter') void run(); }} />
        <button className="btn-primary" onClick={() => void run()} disabled={busy || !command.trim()}>{busy ? <Loader2 size={16} className="animate-spin" /> : null} Compare</button>
      </div>
      {problem && <div className="alert alert-bad" role="alert">{problem.message}</div>}
      {!data && !problem && !busy && <p className="muted">No comparison run yet.</p>}
      <div className="grid-3">
        {data?.comparisons.map((c) => (
          <section key={c.context_id} className="saas-card" style={{ borderTop: `4px solid ${contextColor(c.context_id)}` }}>
            <h3 style={{ fontWeight: 700 }}>{c.context_label}</h3>
            {c.status === 'skipped' ? (
              <p className="muted" style={{ marginTop: '.5rem' }}>
                Skipped: {typeof c.reason === 'string' ? c.reason : c.reason?.message ?? 'could not compose in this context'}
              </p>
            ) : (
              <>
                <p className="muted" style={{ fontSize: 'var(--fs-sm)' }}>{c.sender_identity?.user_name}, {c.sender_identity?.role} → <strong>{c.recipient_identity?.name}</strong> ({c.recipient_identity?.role_in_context || 'role unknown'}; formality {c.recipient_identity?.formality})</p>
                <p className="dim" style={{ fontSize: 'var(--fs-xs)', margin: '.4rem 0' }}>{c.selected_template} · {c.retrieved_evidence_count} evidence · {c.generation_meta?.source}</p>
                {c.generated_drafts?.slice(0, 1).map((d) => (
                  <div key={d.variant} className="panel" style={{ marginTop: '.5rem' }}>
                    <div className="kicker">{d.variant}</div>
                    <strong>{d.subject}</strong>
                    <div className="draft-body" style={{ marginTop: '.5rem', fontSize: 'var(--fs-sm)' }}>{d.body}</div>
                    <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginTop: '.4rem' }}>Support rate {fmtPct(d.verification.overall_verification_score)}</p>
                  </div>
                ))}
              </>
            )}
          </section>
        ))}
      </div>
    </div>
  );
};
