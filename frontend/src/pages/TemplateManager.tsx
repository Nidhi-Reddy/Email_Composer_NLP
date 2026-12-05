import React, { useState, useEffect } from 'react';
import { fetchTemplates } from '../services/api';

export const TemplateManager: React.FC = () => {
  const [templates, setTemplates] = useState<any[]>([]);
  const [search, setSearch] = useState<string>('');

  useEffect(() => {
    fetchTemplates().then(setTemplates).catch(console.error);
  }, []);

  const filtered = templates.filter(t => 
    t.name.toLowerCase().includes(search.toLowerCase()) || 
    t.intent.toLowerCase().includes(search.toLowerCase()) ||
    t.scenario.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--c-text)' }}>
            Structured Template Library
          </h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--c-muted)' }}>
            Adaptive template selection matches required slots, tones, and context compatibility.
          </p>
        </div>

        <div style={{ width: '300px' }}>
          <input
            type="text"
            className="saas-input"
            placeholder="Search templates..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1.25rem' }}>
        {filtered.map((tpl) => (
          <div key={tpl.id} className="saas-card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.5rem' }}>
                <span className="badge badge-purple">{tpl.intent}</span>
              </div>

              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--c-text)', marginBottom: '0.35rem' }}>
                {tpl.name}
              </h3>
              <p style={{ fontSize: '0.8rem', color: 'var(--c-muted)', marginBottom: '1rem' }}>
                {tpl.scenario}
              </p>

              <div style={{ background: 'var(--c-bg)', padding: '0.75rem', borderRadius: '8px', marginBottom: '0.75rem' }}>
                <div style={{ fontSize: '0.7rem', color: 'var(--c-dim)', fontWeight: 600, marginBottom: '0.2rem' }}>REQUIRED SLOTS</div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.3rem' }}>
                  {tpl.required_slots && tpl.required_slots.map((s: string, i: number) => (
                    <span key={i} style={{ background: 'var(--c-border)', color: 'var(--c-accent)', fontSize: '0.7rem', padding: '0.15rem 0.4rem', borderRadius: '4px' }}>
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <div style={{ borderTop: '1px solid var(--c-border)', paddingTop: '0.75rem' }}>
              <div style={{ fontSize: '0.7rem', color: 'var(--c-dim)', fontWeight: 600, marginBottom: '0.2rem' }}>STRUCTURE</div>
              <pre style={{ fontSize: '0.72rem', color: 'var(--c-text-2)', fontFamily: 'inherit', whiteSpace: 'pre-wrap' }}>
                {tpl.structure}
              </pre>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
