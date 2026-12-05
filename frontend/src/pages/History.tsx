import React, { useCallback, useEffect, useState } from 'react';
import { Clock, Trash2 } from 'lucide-react';
import type { HistoryRecord } from '../types';
import { deleteAllHistory, deleteHistoryRecord, fetchHistory, toProblem } from '../services/api';

export const HistoryPage: React.FC<{ activeContextId: string }> = ({ activeContextId }) => {
  const [records, setRecords] = useState<HistoryRecord[]>([]);
  const [scopeOnly, setScopeOnly] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try { setRecords(await fetchHistory(scopeOnly ? activeContextId : undefined)); setError(null); }
    catch (e) { setError(toProblem(e).message); }
    finally { setLoading(false); }
  }, [scopeOnly, activeContextId]);
  useEffect(() => { void load(); }, [load]);

  const remove = async (id: string) => { try { await deleteHistoryRecord(id); await load(); } catch (e) { setError(toProblem(e).message); } };
  const removeAll = async () => {
    if (!window.confirm('Delete the entire composition history? This cannot be undone.')) return;
    try { await deleteAllHistory(); await load(); } catch (e) { setError(toProblem(e).message); }
  };

  return (
    <div>
      <div className="row-between" style={{ marginBottom: 'var(--space-4)' }}>
        <div>
          <h2 className="panel-title" style={{ marginBottom: 0 }}>Composition history</h2>
          <p className="muted" style={{ fontSize: 'var(--fs-sm)' }}>Drafts and scores are kept for a limited retention period. Email bodies from your history are never copied here.</p>
        </div>
        <div className="row">
          <label className="row"><input type="checkbox" checked={scopeOnly} onChange={(e) => setScopeOnly(e.target.checked)} /> Active context only</label>
          <button className="btn-secondary" onClick={() => void removeAll()}><Trash2 size={14} /> Delete all</button>
        </div>
      </div>
      {error && <div className="alert alert-bad" role="alert">{error}</div>}
      {loading && <p role="status" className="muted">Loading…</p>}
      {!loading && !error && records.length === 0 && <div className="saas-card muted">No composition history.</div>}
      <div className="stack">
        {records.map((r) => (
          <article key={r.id} className="saas-card">
            <div className="row-between">
              <span className="badge badge-blue">{r.context_id}</span>
              <span className="dim row" style={{ fontSize: 'var(--fs-xs)' }}><Clock size={12} aria-hidden="true" /> {r.created_at ? new Date(r.created_at).toLocaleString() : ''}</span>
            </div>
            <p style={{ fontWeight: 700, margin: '.4rem 0' }}>“{r.command}”</p>
            <p className="muted" style={{ fontSize: 'var(--fs-sm)' }}>
              To {r.recipient} · {r.intent} · {r.selected_template_name} · {r.generation?.is_mock ? 'template baseline' : `${r.generation?.provider ?? ''} ${r.generation?.model ?? ''}`}
            </p>
            <p className="dim" style={{ fontSize: 'var(--fs-xs)' }}>
              {r.verification.map((v) => `${v.variant}: ${v.score === null ? 'n/a' : `${v.score}%`}`).join(' · ')}
            </p>
            <button className="btn-secondary" style={{ marginTop: '.5rem' }} onClick={() => void remove(r.id)} aria-label={`Delete record ${r.id}`}><Trash2 size={14} /> Delete</button>
          </article>
        ))}
      </div>
    </div>
  );
};
