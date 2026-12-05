import React from 'react';
import type { NLPAnalysis } from '../types';
import { Brain, Calendar, AlertCircle, Target, User, MessageSquare } from 'lucide-react';

interface NLPPanelProps {
  analysis: NLPAnalysis;
}

export const NLPPanel: React.FC<NLPPanelProps> = ({ analysis }) => {
  return (
    <div className="saas-card" style={{ height: '100%' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '1.25rem' }}>
        <Brain size={20} color="#06b6d4" />
        <h3 style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--c-text)' }}>
          Command analysis
        </h3>
        <span className="badge badge-purple" style={{ marginLeft: 'auto' }}>
          {analysis.analyzer}
        </span>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem' }}>
        <div style={{ background: 'var(--c-bg)', padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--c-border)' }}>
          <div style={{ fontSize: '0.7rem', color: 'var(--c-muted)', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
            <MessageSquare size={12} /> INTENT
          </div>
          <div style={{ fontWeight: 700, color: 'var(--c-accent)', marginTop: '0.2rem', fontSize: '0.95rem' }}>
            {analysis.intent}
          </div>
        </div>

        <div style={{ background: 'var(--c-bg)', padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--c-border)' }}>
          <div style={{ fontSize: '0.7rem', color: 'var(--c-muted)', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
            <User size={12} /> RECIPIENT
          </div>
          <div style={{ fontWeight: 700, color: 'var(--c-text)', marginTop: '0.2rem', fontSize: '0.95rem' }}>
            {analysis.recipient}
          </div>
        </div>

        <div style={{ background: 'var(--c-bg)', padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--c-border)' }}>
          <div style={{ fontSize: '0.7rem', color: 'var(--c-muted)', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
            <Target size={12} /> ACTION
          </div>
          <div style={{ fontWeight: 600, color: 'var(--c-text-2)', marginTop: '0.2rem', fontSize: '0.9rem' }}>
            {analysis.action}
          </div>
        </div>

        <div style={{ background: 'var(--c-bg)', padding: '0.75rem', borderRadius: '8px', border: '1px solid var(--c-border)' }}>
          <div style={{ fontSize: '0.7rem', color: 'var(--c-muted)', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
            <Calendar size={12} /> RESOLVED DEADLINE
          </div>
          <div style={{ fontWeight: 700, color: 'var(--c-warn)', marginTop: '0.2rem', fontSize: '0.9rem' }}>
            {analysis.resolved_deadline}
          </div>
        </div>
      </div>

      <div style={{ marginTop: '1rem', paddingTop: '1rem', borderTop: '1px solid var(--c-border)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.8rem', color: 'var(--c-muted)', marginBottom: '0.4rem' }}>
          <span>Urgency Level: <strong style={{ color: analysis.urgency === 'High' ? 'var(--c-bad)' : 'var(--c-ok)' }}>{analysis.urgency}</strong></span>
          <span>Inferred Tone: <strong style={{ color: 'var(--c-purple)' }}>{analysis.requested_tone}</strong></span>
        </div>

        {analysis.constraints && analysis.constraints.length > 0 && (
          <div style={{ marginTop: '0.5rem' }}>
            <div style={{ fontSize: '0.7rem', color: 'var(--c-dim)', fontWeight: 600, marginBottom: '0.3rem' }}>DETECTED CONSTRAINTS</div>
            {analysis.constraints.map((c, i) => (
              <div key={i} style={{ fontSize: '0.75rem', color: 'var(--c-text-2)', display: 'flex', alignItems: 'center', gap: '0.3rem' }}>
                <AlertCircle size={12} color="#f59e0b" /> {c}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
