import React, { useCallback, useEffect, useState } from 'react';
import { AlertCircle, Pencil, RefreshCw, ShieldCheck, Sparkles, UserCheck } from 'lucide-react';
import type { ApiProblem, CompositionResponse, ContextProfile } from '../types';
import { composeEmail, toProblem } from '../services/api';
import { PipelineVisualizer } from '../components/PipelineVisualizer';
import { NLPPanel } from '../components/NLPPanel';
import { EvidencePanel } from '../components/EvidencePanel';
import { FactsPanel } from '../components/FactsPanel';
import { TemplatePanel } from '../components/TemplatePanel';
import { DraftVariants } from '../components/DraftVariants';

interface Props {
  contexts: ContextProfile[];
  activeContextId: string;
  resetTrigger?: number;
  onEditContexts: () => void;
}

export const Composer: React.FC<Props> = ({ contexts, activeContextId, resetTrigger, onEditContexts }) => {
  const [command, setCommand] = useState('');
  const [recipient, setRecipient] = useState('');
  const [tone, setTone] = useState('Auto');
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<CompositionResponse | null>(null);
  const [problem, setProblem] = useState<ApiProblem | null>(null);

  const ctx = contexts.find((c) => c.id === activeContextId) ?? null;

  // Switching context or starting a new composition clears everything shown, so results never straddle two contexts.
  useEffect(() => { setResult(null); setProblem(null); }, [activeContextId]);
  useEffect(() => {
    if (resetTrigger) { setCommand(''); setRecipient(''); setTone('Auto'); setResult(null); setProblem(null); }
  }, [resetTrigger]);

  const generate = useCallback(async (recipientEmail?: string) => {
    if (!command.trim() || !activeContextId) return;
    setBusy(true);
    setProblem(null);
    try {
      setResult(await composeEmail({
        command: command.trim(), active_context_id: activeContextId,
        recipient_override: recipient.trim() || undefined, recipient_email: recipientEmail,
        tone_override: tone !== 'Auto' ? tone : undefined,
      }));
    } catch (e) {
      setResult(null);
      setProblem(toProblem(e));
    } finally {
      setBusy(false);
    }
  }, [command, activeContextId, recipient, tone]);

  const rel = result?.context_info.recipient_relationship;

  return (
    <div>
      <section className="saas-card" style={{ marginBottom: 'var(--space-5)' }} aria-label="Compose">
        <h2 className="panel-title">Compose in {ctx ? ctx.name : '…'}</h2>
        {ctx && (
          <dl className="grid-4 panel" style={{ marginBottom: 'var(--space-4)', fontSize: 'var(--fs-sm)' }}>
            <div><dt className="kicker">Type</dt><dd>{ctx.type}</dd></div>
            <div><dt className="kicker">Organisation</dt><dd>{ctx.organization || '—'}</dd></div>
            <div><dt className="kicker">Sender</dt><dd>{ctx.user_name}{ctx.designation ? ` (${ctx.designation})` : ''}</dd></div>
            <div><dt className="kicker">Default formality</dt><dd>{ctx.formality_pref}</dd></div>
          </dl>
        )}

        <div className="compose-form">
          <div>
            <label className="field-label" htmlFor="cmd">What do you want to say?</label>
            <input id="cmd" className="saas-input" value={command} onChange={(e) => setCommand(e.target.value)}
              onKeyDown={(e) => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey || !e.shiftKey)) { e.preventDefault(); void generate(); } }}
              placeholder="e.g. Ask Priya for the sprint status report by Friday" aria-describedby="cmd-hint" />
            <span id="cmd-hint" className="dim" style={{ fontSize: 'var(--fs-xs)' }}>Press Enter to generate.</span>
          </div>
          <div>
            <label className="field-label" htmlFor="rcp">Recipient (optional)</label>
            <input id="rcp" className="saas-input" value={recipient} onChange={(e) => setRecipient(e.target.value)} placeholder="Only if not in the command" />
          </div>
          <div>
            <label className="field-label" htmlFor="tone">Preferred tone</label>
            <select id="tone" className="saas-input" value={tone} onChange={(e) => setTone(e.target.value)}>
              <option value="Auto">Auto (inferred)</option>
              <option>Professional</option><option>Friendly</option><option>Firm</option>
            </select>
          </div>
          <button className="btn-primary" onClick={() => void generate()} disabled={busy || !command.trim() || !ctx} style={{ height: 42 }}>
            {busy ? <RefreshCw size={18} className="animate-spin" aria-hidden="true" /> : <Sparkles size={18} aria-hidden="true" />}
            {busy ? 'Working…' : 'Generate'}
          </button>
        </div>

        {problem && problem.code === 'ambiguous_recipient' && (
          <div className="alert alert-warn" role="alert" style={{ marginTop: 'var(--space-4)', display: 'block' }}>
            <div className="row"><UserCheck size={16} aria-hidden="true" /><strong>{problem.message}</strong></div>
            <div className="row" style={{ marginTop: '.5rem', flexWrap: 'wrap' }}>
              {problem.candidates.map((c) => (
                <button key={c.email || c.name} className="btn-secondary" onClick={() => void generate(c.email)}>
                  {c.name}{c.email ? ` <${c.email}>` : ''} · {Math.round(c.confidence * 100)}%
                </button>
              ))}
            </div>
          </div>
        )}
        {problem && problem.code !== 'ambiguous_recipient' && (
          <div className="alert alert-bad" role="alert" style={{ marginTop: 'var(--space-4)' }}>
            <AlertCircle size={16} aria-hidden="true" />
            <div>
              {problem.message}
              {problem.code === 'incomplete_context' && <> <button className="btn-secondary" onClick={onEditContexts} style={{ marginLeft: '.5rem' }}>Open contexts</button></>}
            </div>
          </div>
        )}
        {!problem && !result && !busy && <p className="muted" style={{ marginTop: 'var(--space-4)', fontSize: 'var(--fs-sm)' }}>Nothing generated yet. Type an instruction above.</p>}
      </section>

      <PipelineVisualizer steps={result?.pipeline_steps ?? []} isGenerating={busy} />

      {result && rel && (
        <>
          <div className="row" style={{ marginBottom: 'var(--space-4)', flexWrap: 'wrap' }}>
            <span className="chip" title={`How the role was found: ${rel.role_source || 'not found'}`}>
              <ShieldCheck size={12} aria-hidden="true" /> {rel.recipient_name} · {rel.role || 'role unknown in this context'}
              {rel.role && rel.role_source === 'contact designation' ? ' (from contact card)' : ''}
            </span>
            <button className="btn-secondary" onClick={onEditContexts} aria-label="Edit this contact's role in the Contexts page"><Pencil size={12} /> Edit role</button>
            {!rel.role && <span className="muted" style={{ fontSize: 'var(--fs-xs)' }}>Not in this context's contact book — tone follows the context default.</span>}
            <span className="chip">Evidence from this context only · {result.context_info.total_historical_messages} emails searched</span>
          </div>

          <DraftVariants drafts={result.draft_variants} factualCore={result.factual_core} templateInfo={result.template_info}
            generation={result.generation_meta} consistency={result.variant_consistency} />

          <div className="grid-3" style={{ marginTop: 'var(--space-5)' }}>
            <EvidencePanel evidenceList={result.context_info.retrieved_evidence} weightsSource={result.context_info.retrieval.ranking_weights_source} />
            <FactsPanel core={result.factual_core} />
            <div className="stack">
              <NLPPanel analysis={result.nlp_analysis} />
              <TemplatePanel templateInfo={result.template_info} />
            </div>
          </div>
        </>
      )}
    </div>
  );
};
