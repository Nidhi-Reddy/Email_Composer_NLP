import React from 'react';
import { ListChecks } from 'lucide-react';
import type { FactualCore } from '../types';

/** The typed fact set the verifier checks drafts against, with provenance for every fact. */
export const FactsPanel: React.FC<{ core: FactualCore }> = ({ core }) => (
  <section className="saas-card" aria-label="Fact set" style={{ height: '100%' }}>
    <h2 className="panel-title"><ListChecks size={20} aria-hidden="true" /> Fact set <span className="badge badge-blue" style={{ marginLeft: 'auto' }}>{core.facts.length} facts</span></h2>
    <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginBottom: 'var(--space-3)' }}>
      A draft may only state values that appear here. Every fact shows where it came from.
    </p>
    <div className="table-wrap">
      <table className="data">
        <thead><tr><th>ID</th><th>Fact</th><th>Source</th></tr></thead>
        <tbody>
          {core.facts.map((f) => (
            <tr key={f.id}>
              <td><code>{f.id}</code></td>
              <td>{f.subject} {f.relation} {f.value}</td>
              <td className="muted">{f.source_type}{f.source_id && f.source_type === 'evidence' ? ` · ${f.source_id}` : ''}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  </section>
);
