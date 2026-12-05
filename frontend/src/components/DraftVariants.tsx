import React, { useEffect, useMemo, useState } from 'react';
import { Check, Copy, Edit3, Loader2, Scissors, Sparkles } from 'lucide-react';
import type { DraftVariant, FactualCore, GenerationMeta, TemplateInfo, VerifiedClaim } from '../types';
import { repairDraft, toProblem } from '../services/api';
import { fmtPct } from '../lib/scope';
import { VerificationPanel } from './VerificationPanel';

interface Props {
  drafts: DraftVariant[];
  factualCore: FactualCore;
  templateInfo: TemplateInfo;
  generation: GenerationMeta;
  consistency: { consistent: boolean; differences: { variant: string; values_not_in_all_variants: string[] }[] };
}

const VARIANTS = ['Professional', 'Friendly', 'Firm'];

interface Segment { text: string; claim?: VerifiedClaim }

/** Split the body into plain text and flagged sentences, in reading order. */
const segmentBody = (body: string, claims: VerifiedClaim[]): Segment[] => {
  const flagged = claims
    .filter((c) => c.where === 'body' && (c.label === 'unsupported' || c.label === 'contradicted'))
    .map((c) => ({ c, at: body.indexOf(c.text) }))
    .filter((x) => x.at >= 0)
    .sort((a, b) => a.at - b.at);
  const out: Segment[] = [];
  let pos = 0;
  for (const { c, at } of flagged) {
    if (at < pos) continue;
    if (at > pos) out.push({ text: body.slice(pos, at) });
    out.push({ text: c.text, claim: c });
    pos = at + c.text.length;
  }
  if (pos < body.length) out.push({ text: body.slice(pos) });
  return out;
};

export const DraftVariants: React.FC<Props> = ({ drafts: initial, factualCore, templateInfo, generation, consistency }) => {
  const [drafts, setDrafts] = useState<DraftVariant[]>(initial);
  const [active, setActive] = useState<string>('Professional');
  const [copied, setCopied] = useState(false);
  const [editing, setEditing] = useState(false);
  const [edited, setEdited] = useState('');
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { setDrafts(initial); setEditing(false); setError(null); }, [initial]);

  const current = drafts.find((d) => d.variant === active) ?? drafts[0];
  const segments = useMemo(() => (current ? segmentBody(current.body, current.verification.claims) : []), [current]);
  const flagged = current ? current.verification.claims.filter((c) => c.label === 'unsupported' || c.label === 'contradicted') : [];

  if (!current) return null;

  const copy = async () => {
    await navigator.clipboard.writeText(`Subject: ${current.subject}\n\n${editing ? edited : current.body}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const removeSentence = async (sentence?: string) => {
    setBusy(sentence ?? '*');
    setError(null);
    try {
      const fixed = await repairDraft({
        draft: { variant: current.variant, subject: current.subject, body: current.body },
        factual_core: factualCore, template_info: templateInfo, sentence,
      });
      setDrafts((ds) => ds.map((d) => (d.variant === current.variant ? { ...d, body: fixed.body, verification: fixed.verification } : d)));
    } catch (e) {
      setError(toProblem(e).message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <section className="saas-card" aria-label="Draft variants">
      {generation.is_mock && (
        <div className="alert alert-warn" role="note" style={{ marginBottom: 'var(--space-4)' }}>
          <strong>Template baseline, not an AI model.</strong> These drafts were filled from hand-written templates because no LLM is
          configured. Do not treat them as language-model output.
        </div>
      )}
      <div className="row-between" style={{ borderBottom: '1px solid var(--c-border)', paddingBottom: '1rem', marginBottom: '1.25rem' }}>
        <div>
          <h2 className="panel-title" style={{ marginBottom: 0 }}><Sparkles size={20} aria-hidden="true" /> Draft variants</h2>
          <span className="muted" style={{ fontSize: 'var(--fs-xs)' }}>
            {generation.source}
            {generation.temperature != null && ` · temperature ${generation.temperature}`}
            {generation.seed != null && ` · seed ${generation.seed}`}
            {` · ${generation.latency_ms} ms · ${generation.attempts} attempt${generation.attempts === 1 ? '' : 's'}`}
          </span>
        </div>
        <div className="tabs" role="tablist" aria-label="Tone variant">
          {VARIANTS.map((v) => (
            <button key={v} role="tab" className="tab" aria-selected={active === v} onClick={() => { setActive(v); setEditing(false); }}>{v}</button>
          ))}
        </div>
      </div>

      {!consistency.consistent && (
        <div className="alert alert-warn" role="alert" style={{ marginBottom: 'var(--space-4)' }}>
          The variants do not carry the same facts: {consistency.differences.map((d) => `${d.variant}: ${d.values_not_in_all_variants.join(', ')}`).join(' | ')}
        </div>
      )}

      <div className="panel">
        <div className="kicker">Subject</div>
        <div style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--c-accent)', margin: '.2rem 0 1rem' }}>{current.subject}</div>
        <div className="kicker" style={{ marginBottom: '.4rem' }}>Body</div>
        {editing ? (
          <>
            <label htmlFor="draft-edit" className="sr-only">Edit draft body</label>
            <textarea id="draft-edit" value={edited} onChange={(e) => setEdited(e.target.value)} className="saas-input saas-textarea" style={{ minHeight: 200, lineHeight: 1.6 }} />
          </>
        ) : (
          <div className="draft-body">
            {segments.map((s, i) => s.claim
              ? <mark key={i} className={`claim-flag claim-${s.claim.label}`} title={s.claim.reasons.join('; ')}>{s.text}</mark>
              : <React.Fragment key={i}>{s.text}</React.Fragment>)}
          </div>
        )}

        {!editing && flagged.length > 0 && (
          <div className="stack" style={{ marginTop: 'var(--space-4)' }} role="list" aria-label="Flagged sentences">
            {flagged.map((c, i) => (
              <div key={i} role="listitem" className={`alert ${c.label === 'contradicted' ? 'alert-bad' : 'alert-warn'}`}>
                <div style={{ flex: 1 }}>
                  <strong>{c.label === 'contradicted' ? 'Contradicts the sources' : 'No supporting source'}:</strong> “{c.text}”
                  <ul style={{ marginTop: '.25rem', paddingLeft: '1.1rem' }}>
                    {c.findings.map((f, j) => <li key={j}>{f.reason}{f.source ? ` (source: ${f.source})` : ''}</li>)}
                    {c.findings.length === 0 && c.reasons.map((r, j) => <li key={j}>{r}</li>)}
                  </ul>
                </div>
                {c.where === 'body' && (
                  <button className="btn-secondary" disabled={busy !== null} onClick={() => removeSentence(c.text)} aria-label={`Remove sentence: ${c.text}`}>
                    {busy === c.text ? <Loader2 size={14} className="animate-spin" /> : <Scissors size={14} />} Remove
                  </button>
                )}
              </div>
            ))}
            {flagged.filter((c) => c.where === 'body').length > 1 && (
              <button className="btn-secondary" style={{ alignSelf: 'flex-start' }} disabled={busy !== null} onClick={() => removeSentence()}>
                <Scissors size={14} /> Remove all flagged sentences
              </button>
            )}
          </div>
        )}
        {error && <div className="alert alert-bad" role="alert" style={{ marginTop: 'var(--space-3)' }}>{error}</div>}

        <div className="row-between" style={{ borderTop: '1px solid var(--c-border)', marginTop: 'var(--space-4)', paddingTop: 'var(--space-4)' }}>
          <span className={`badge ${current.verification.verification_status === 'VERIFIED_FACTUAL' ? 'badge-emerald' : 'badge-amber'}`}>
            Support rate {fmtPct(current.verification.overall_verification_score)}
          </span>
          <div className="row">
            <button className="btn-secondary" onClick={() => { if (!editing) setEdited(current.body); setEditing(!editing); }}>
              <Edit3 size={16} /> {editing ? 'Done editing' : 'Edit text'}
            </button>
            <button className="btn-primary" onClick={copy}>{copied ? <Check size={16} /> : <Copy size={16} />} {copied ? 'Copied' : 'Copy draft'}</button>
          </div>
        </div>
      </div>

      <VerificationPanel verification={current.verification} stale={editing && edited !== current.body} />
      <p className="muted" style={{ fontSize: 'var(--fs-xs)', marginTop: 'var(--space-3)' }}>
        Review every draft before sending. This tool never sends email on your behalf.
      </p>
    </section>
  );
};
