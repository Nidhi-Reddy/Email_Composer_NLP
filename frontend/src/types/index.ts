export interface ContextProfile {
  id: string;
  name: string;
  type: string;
  organization: string;
  user_name: string;
  designation: string;
  sender_email: string;
  signature: string;
  formality_pref: string;
  default_tone: string;
}

export interface Contact {
  id: number;
  context_id: string;
  name: string;
  email: string;
  designation: string;
  notes: string;
}

export interface Relationship {
  id: number;
  context_id: string;
  contact_name: string;
  role_or_relationship: string;
  formality_level: string;
  notes: string;
}

export const SIGNALS = ['semantic', 'intent', 'entity', 'temporal', 'thread', 'recipient', 'action'] as const;
export type Signal = (typeof SIGNALS)[number];
/** null = the signal could not be computed for this email (it is excluded from the score, not defaulted). */
export type SignalBreakdown = Record<Signal, number | null>;

export interface EvidenceItem {
  email_id: string;
  subject: string;
  body: string;
  sender: string;
  recipient: string;
  timestamp: string;
  thread_id: string;
  overall_score: number;
  signal_breakdown: SignalBreakdown;
  retrieval_components: Record<string, number>;
  weights_source: string;
}

export interface NLPAnalysis {
  analyzer: string;
  raw_command: string;
  intent: string;
  recipient: string;
  recipient_query: string;
  action: string;
  topic: string;
  deadline_expression: string;
  resolved_deadline: string;
  deadline_iso: string | null;
  urgency: string;
  requested_tone: string;
  constraints: string[];
  keywords: string[];
  expected_outcome: string;
}

export interface TemplateInfo {
  template_id: string;
  name: string;
  scenario: string;
  intent: string;
  confidence: number;
  reasoning: string[];
  structure: string;
  supported_tones: string[];
}

/** true / false, or null when the check does not apply (e.g. no deadline in the command). */
export type Check = boolean | null;

export interface VerificationChecks {
  intent_preserved: Check;
  recipient_correct: Check;
  deadline_preserved: Check;
  template_compliant: Check;
  no_contradictions: Check;
}

export type ClaimLabel = 'supported' | 'unsupported' | 'contradicted' | 'non_factual';

export interface ClaimFinding {
  entity_kind: string;
  text: string;
  label: string;
  reason: string;
  source: string;
}

export interface VerifiedClaim {
  text: string;
  label: ClaimLabel;
  reasons: string[];
  findings: ClaimFinding[];
  where: 'subject' | 'body' | 'greeting';
  assertive: boolean;
}

export interface VerificationResult {
  variant: string;
  verification_status: 'VERIFIED_FACTUAL' | 'WARNING_UNSUPPORTED_CLAIMS' | 'CONTRADICTION_DETECTED' | 'NO_CHECKABLE_CLAIMS';
  /** Real supported/checkable ratio in percent; null when the draft has no checkable claim. Never clamped. */
  overall_verification_score: number | null;
  method: string;
  checks: VerificationChecks;
  template_checks: { results: Record<string, boolean>; unchecked_elements: string[]; compliant: boolean | null };
  metrics: {
    evidence_support_rate_pct: number | null;
    supported_claims_count: number;
    unsupported_claims_count: number;
    contradictions_count: number;
    non_factual_sentences_count: number;
    total_claims_inspected: number;
  };
  claims: VerifiedClaim[];
  unsupported_claims: string[];
  badge: string;
}

export interface DraftVariant {
  variant: string;
  subject: string;
  body: string;
  evidence_ids_used?: string[];
  tone_description?: string;
  verification: VerificationResult;
}

export interface Fact {
  id: string;
  kind: string;
  subject: string;
  relation: string;
  value: string;
  source_type: string;
  source_id: string;
  span: string;
  entities: { kind: string; text: string; value: string }[];
}

export interface FactualCore {
  sender: { name: string; role: string; organization: string; email: string };
  recipient: { name: string; role_in_context: string; formality_level: string; role_source: string };
  task_details: { intent: string; action_required: string; topic: string; deadline: string; deadline_iso: string | null; urgency: string };
  selected_template: string;
  evidence_sources: { citation_id: string; email_id: string; subject: string; key_fact: string; score: number }[];
  evidence_excerpts: { citation_id: string; email_id: string; subject: string; excerpt: string }[];
  facts: Fact[];
  allowed_facts: string[];
}

export interface PipelineStep {
  step: number;
  name: string;
  status: string;
  latency_ms: number | null;
}

export interface RecipientCandidate {
  name: string;
  email: string;
  confidence: number;
  reason: string;
}

export interface GenerationMeta {
  kind: 'llm' | 'template_baseline';
  source: string;
  provider: string;
  model: string;
  temperature: number | null;
  seed: number | null;
  attempts: number;
  latency_ms: number;
  /** true only for the hand-written template generator; it is not a language model. */
  is_mock: boolean;
}

export interface CompositionResponse {
  composition_id: string;
  nlp_analysis: NLPAnalysis;
  context_info: {
    active_context: ContextProfile;
    recipient_relationship: {
      recipient_name: string;
      role: string;
      role_source: string;
      formality_level: string;
      confidence: number;
      resolution: { status: string; candidates: RecipientCandidate[] };
    };
    retrieved_evidence: EvidenceItem[];
    total_historical_messages: number;
    retrieval: { method: string; ranking_weights_source: string; decay: string; scope: string; candidates_considered: number };
  };
  template_info: TemplateInfo;
  factual_core: FactualCore;
  draft_variants: DraftVariant[];
  variant_consistency: { consistent: boolean; differences: { variant: string; values_not_in_all_variants: string[] }[] };
  generation_meta: GenerationMeta;
  stage_latency_ms: Record<string, number>;
  pipeline_steps: PipelineStep[];
}

export interface ApiProblem {
  status: number;
  code: string;
  message: string;
  candidates: RecipientCandidate[];
}

export interface ComparisonItem {
  context_id: string;
  context_label: string;
  status: 'ok' | 'skipped';
  reason?: { code?: string; message?: string } | string;
  sender_identity?: { user_name: string; role: string; organization: string; email: string };
  recipient_identity?: { name: string; role_in_context: string; formality: string };
  selected_template?: string;
  retrieved_evidence_count?: number;
  generation_meta?: GenerationMeta;
  generated_drafts?: DraftVariant[];
}

export interface ComparisonResponse {
  input_command: string;
  comparisons: ComparisonItem[];
}

export interface Ci {
  mean: number | null;
  lo: number | null;
  hi: number | null;
  n: number;
}

/** Shape of eval_results/latest.json (only the parts the dashboard reads are typed). */
export interface EvaluationResults {
  available: boolean;
  message?: string;
  meta?: {
    created_at: string;
    runtime_s: number;
    seeds: number[];
    n_contexts: number;
    total_emails_across_seeds: number;
    total_labelled_commands_across_seeds: number;
    benchmark: string;
    ci: string;
    caveats: string[];
    environment: Record<string, string>;
  };
  retrieval?: {
    systems: Record<string, Record<string, Ci>>;
    paired_tests_full_vs: { full_system_vs: string; metric: string; mean_diff: number; ci_lo: number; ci_hi: number; p_value: number; n: number }[];
  };
  ablations?: Record<string, Record<string, Ci> & { 'delta_ndcg@5_vs_full': number }>;
  ranking_weights?: {
    hand_set: { weights: Record<string, number>; source: string; held_out_metrics: Record<string, Ci> };
    learned: { mean_weights: Record<string, number>; source: string; held_out_metrics: Record<string, Ci> };
    'paired_held_out_ndcg@5': { mean_diff: number; ci_lo: number; ci_hi: number; p_value: number; n: number };
  };
  nlp?: Record<string, unknown>;
  role_resolution?: Record<string, unknown>;
  leakage?: {
    evidence_level: Record<string, Ci>;
    pipeline_level: { queries_run: number; prompts_with_foreign_fact: number; drafts_with_foreign_fact: number; method: string };
  };
  verification?: Record<string, unknown>;
  latency?: { n: number; mean_ms_per_stage: Record<string, number>; note: string };
  generation?: { status: string; reason?: string; [k: string]: unknown };
}

export interface HistoryRecord {
  id: string;
  context_id: string;
  command: string;
  recipient: string;
  intent: string;
  selected_template_name: string;
  created_at: string;
  drafts: { variant: string; subject: string; body: string }[];
  verification: { variant: string; status: string; score: number | null }[];
  generation: Partial<GenerationMeta>;
}
