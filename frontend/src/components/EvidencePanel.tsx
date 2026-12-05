import React, { useState } from 'react';
import { Database, FileText, X } from 'lucide-react';
import { SIGNALS } from '../types';
import type { EvidenceItem } from '../types';
import { fmt } from '../lib/scope';

const SignalBars: React.FC<{ item: EvidenceItem }> = ({ item }) => (
  <div className="stack" style={{ gap: '.25rem' }}>
    {SIGNALS.map((s) => {
      const v = item.signal_breakdown[s];
      return (
        <div key={s} className="signal-row">
          <span>{s}</span>
          <div className="signal-track" role="img" aria-label={v === null ? `${s}: not computed` : `${s}: ${v.toFixed(2)}`}>
            {v !== null && <div className="signal-fill" style={{ width: `${Math.round(Math.min(1, Math.max(0, v)) * 100)}%` }} />}
          </div>
          <span style={{ textAlign: 'right' }}>{v === null ? 'n/a' : v.toFixed(2)}</span>
        </div>
      );
    })}
  </div>
);

export const EvidencePanel: React.FC<{ evidenceList: EvidenceItem[]; weightsSource?: string }> = ({ evidenceList, weightsSource }) => {
  const [selected, setSelected] = useState<EvidenceItem | null>(null);
  return (
    <section className="saas-card" aria-label="Retrieved evidence" style={{ height: '100%' }}>
      <h2 className="panel-title"><Database size={20} aria-hidden="true" /> Evidence <span className="badge badge-blue" style={{ marginLeft: 'auto' }}>{evidenceList.length} retrieved</span></h2>
      {weightsSource && <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginBottom: 'var(--space-3)' }}>Signal weights: {weightsSource}. “n/a” = signal not computable, excluded from the score.</p>}
      {evidenceList.length === 0 && <p className="muted">No earlier email in this context matched the command. The draft is written without evidence.</p>}
      <div className="stack">
        {evidenceList.map((item, idx) => (
          <article key={item.email_id} className="panel">
            <div className="row-between">
              <button onClick={() => setSelected(item)} className="btn-secondary" style={{ textAlign: 'left' }} aria-label={`Open evidence ${idx + 1}: ${item.subject}`}>
                <FileText size={14} aria-hidden="true" /> E{idx + 1} · {item.subject}
              </button>
              <span className="badge badge-emerald">score {fmt(item.overall_score, 2)}</span>
            </div>
            <p className="muted" style={{ fontSize: 'var(--fs-xs)', margin: '.5rem 0' }}>
              {item.sender} → {item.recipient} · {item.timestamp.slice(0, 10)} · <code>{item.email_id}</code>
            </p>
            <SignalBars item={item} />
          </article>
        ))}
      </div>

      {selected && (
        <div role="dialog" aria-modal="true" aria-label="Evidence email" style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,.6)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 100, padding: '1.5rem' }}
          onKeyDown={(e) => { if (e.key === 'Escape') setSelected(null); }}>
          <div className="saas-card" style={{ maxWidth: 650, width: '100%', position: 'relative' }}>
            <button onClick={() => setSelected(null)} className="btn-secondary" style={{ position: 'absolute', top: '1rem', right: '1rem' }} aria-label="Close" autoFocus><X size={16} /></button>
            <h3 className="panel-title"><FileText size={18} aria-hidden="true" /> Source email</h3>
            <div className="panel" style={{ fontSize: 'var(--fs-sm)' }}>
              <div><strong>From:</strong> {selected.sender}</div>
              <div><strong>To:</strong> {selected.recipient}</div>
              <div><strong>Subject:</strong> {selected.subject}</div>
              <div style={{ marginTop: '.75rem', whiteSpace: 'pre-wrap', color: 'var(--c-text-2)' }}>{selected.body}</div>
            </div>
            <div style={{ marginTop: 'var(--space-4)' }}><SignalBars item={selected} /></div>
          </div>
        </div>
      )}
    </section>
  );
};
