import React from 'react';
import { AlertTriangle, CheckCircle2, MinusCircle, ShieldAlert, XCircle } from 'lucide-react';
import type { Check, VerificationResult } from '../types';
import { fmtPct } from '../lib/scope';

const CHECK_LABELS: [keyof VerificationResult['checks'], string][] = [
  ['intent_preserved', 'Intent preserved'],
  ['recipient_correct', 'Greeting names the recipient'],
  ['deadline_preserved', 'Deadline stated correctly'],
  ['template_compliant', 'Template structure followed'],
  ['no_contradictions', 'No contradiction with sources'],
];

const CheckIcon: React.FC<{ v: Check }> = ({ v }) =>
  v === true ? <CheckCircle2 size={14} color="var(--c-ok)" aria-label="passed" />
    : v === false ? <XCircle size={14} color="var(--c-bad)" aria-label="failed" />
      : <MinusCircle size={14} color="var(--c-dim)" aria-label="not applicable" />;

export const VerificationPanel: React.FC<{ verification: VerificationResult; stale?: boolean }> = ({ verification: v, stale }) => {
  const ok = v.verification_status === 'VERIFIED_FACTUAL';
  const bad = v.verification_status === 'CONTRADICTION_DETECTED';
  const cls = ok ? 'alert-ok' : bad ? 'alert-bad' : 'alert-warn';
  const Icon = ok ? CheckCircle2 : bad ? ShieldAlert : AlertTriangle;
  return (
    <section className={`alert ${cls}`} style={{ display: 'block', marginTop: 'var(--space-4)' }} aria-label="Verification result">
      <div className="row-between">
        <div className="row"><Icon size={20} aria-hidden="true" /><strong>{v.badge}</strong></div>
        <span>
          Support rate: <strong>{fmtPct(v.overall_verification_score)}</strong>
          {v.overall_verification_score === null && <span className="muted"> (no checkable claims)</span>}
        </span>
      </div>
      {stale && <p style={{ marginTop: '.5rem' }}>The text was edited after verification; these results describe the generated version.</p>}
      <p className="muted" style={{ fontSize: 'var(--fs-xs)', margin: '.35rem 0 .75rem' }}>
        Method: {v.method}. Score = supported ÷ checkable claims ({v.metrics.supported_claims_count} / {v.metrics.supported_claims_count + v.metrics.unsupported_claims_count + v.metrics.contradictions_count});
        {' '}{v.metrics.contradictions_count} contradicted, {v.metrics.unsupported_claims_count} unsupported, {v.metrics.non_factual_sentences_count} sentences make no checkable claim.
      </p>
      <ul className="grid-4" style={{ listStyle: 'none', color: 'var(--c-text-2)' }}>
        {CHECK_LABELS.map(([key, label]) => (
          <li key={key} className="panel row" style={{ padding: '.5rem .7rem', fontSize: 'var(--fs-xs)' }}>
            <CheckIcon v={v.checks[key]} /> <span>{label}</span>
          </li>
        ))}
      </ul>
      {v.template_checks.unchecked_elements.length > 0 && (
        <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginTop: '.5rem' }}>
          Not machine-checkable, so not scored: {v.template_checks.unchecked_elements.join(' · ')}
        </p>
      )}
    </section>
  );
};
