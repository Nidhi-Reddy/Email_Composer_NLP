import React from 'react';
import { CheckCircle2, Loader2 } from 'lucide-react';
import type { PipelineStep } from '../types';

interface Props {
  steps: PipelineStep[];
  isGenerating: boolean;
}

const NAMES = [
  'NLP interpretation', 'Recipient & role', 'Scoped retrieval + ranking', 'Template selection',
  'Typed fact set', 'Draft generation', 'Claim verification',
];

export const PipelineVisualizer: React.FC<Props> = ({ steps, isGenerating }) => {
  const done = !isGenerating && steps.length > 0;
  return (
    <section className="panel" aria-label="Pipeline stages" style={{ marginBottom: 'var(--space-5)' }}>
      <div className="row-between" style={{ marginBottom: '.65rem' }}>
        <span className="kicker">Pipeline</span>
        {isGenerating && <span className="badge badge-amber" role="status"><Loader2 size={12} className="animate-spin" /> Running…</span>}
        {done && <span className="badge badge-emerald">Stages completed — latency per stage shown</span>}
      </div>
      <ol className="pipeline-bar" style={{ listStyle: 'none' }}>
        {NAMES.map((name, i) => {
          const s = steps.find((x) => x.step === i + 1);
          return (
            <li key={name} className={`pipeline-chip ${s ? 'completed' : isGenerating ? 'active' : ''}`}>
              {s ? <CheckCircle2 size={14} color="var(--c-ok)" aria-hidden="true" /> : <span aria-hidden="true">•</span>}
              <span>{i + 1}. {name}{s?.latency_ms != null ? ` · ${s.latency_ms.toFixed(1)} ms` : ''}</span>
            </li>
          );
        })}
      </ol>
    </section>
  );
};
