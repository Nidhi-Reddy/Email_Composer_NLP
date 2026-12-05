import React from 'react';
import type { TemplateInfo } from '../types';
import { FileCode, CheckCircle } from 'lucide-react';

interface TemplatePanelProps {
  templateInfo: TemplateInfo;
}

export const TemplatePanel: React.FC<TemplatePanelProps> = ({ templateInfo }) => {
  return (
    <div className="saas-card" style={{ height: '100%' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.25rem' }}>
        <FileCode size={20} color="#8b5cf6" />
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--c-text)' }}>
          Template selection
        </h3>
        <span className="badge badge-purple" style={{ marginLeft: 'auto' }}>
          match score {templateInfo.confidence}%
        </span>
      </div>

      <div style={{ background: 'var(--c-bg)', border: '1px solid var(--c-border)', borderRadius: '8px', padding: '1rem', marginBottom: '1rem' }}>
        <div style={{ fontSize: '0.75rem', color: 'var(--c-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Recommended Template</div>
        <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--c-purple)', marginTop: '0.2rem' }}>
          {templateInfo.name}
        </div>
        <p style={{ fontSize: '0.8rem', color: 'var(--c-text-2)', marginTop: '0.35rem' }}>
          {templateInfo.scenario}
        </p>
      </div>

      <div style={{ marginBottom: '1rem' }}>
        <div style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--c-muted)', marginBottom: '0.5rem' }}>SELECTION REASONING</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.35rem' }}>
          {templateInfo.reasoning && templateInfo.reasoning.map((r, i) => (
            <div key={i} style={{ fontSize: '0.78rem', color: 'var(--c-ok)', display: 'flex', alignItems: 'center', gap: '0.35rem' }}>
              <CheckCircle size={12} color="#10b981" /> {r}
            </div>
          ))}
        </div>
      </div>

      <div style={{ borderTop: '1px solid var(--c-border)', paddingTop: '0.75rem' }}>
        <div style={{ fontSize: '0.7rem', color: 'var(--c-dim)', fontWeight: 600, marginBottom: '0.3rem' }}>REQUIRED STRUCTURE</div>
        <pre style={{ fontSize: '0.72rem', color: 'var(--c-muted)', fontFamily: 'inherit', whiteSpace: 'pre-wrap' }}>
          {templateInfo.structure}
        </pre>
      </div>
    </div>
  );
};
