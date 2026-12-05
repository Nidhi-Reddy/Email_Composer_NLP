import axios from 'axios';
import type {
  ApiProblem, ComparisonResponse, CompositionResponse, ContextProfile, DraftVariant, EvaluationResults,
  FactualCore, HistoryRecord, TemplateInfo,
} from '../types';

/** Same-origin `/api` by default (Vite proxies it to the backend in development). Override with VITE_API_BASE_URL. */
export const API_BASE_URL: string = import.meta.env.VITE_API_BASE_URL || '/api';

const api = axios.create({ baseURL: API_BASE_URL, headers: { 'Content-Type': 'application/json' } });

/** The API token comes from the environment or, if the user has pasted one, from localStorage. */
export const getToken = (): string => {
  try {
    return localStorage.getItem('api_token') || import.meta.env.VITE_API_TOKEN || '';
  } catch {
    return import.meta.env.VITE_API_TOKEN || '';
  }
};
export const setToken = (t: string) => {
  try {
    if (t) localStorage.setItem('api_token', t);
    else localStorage.removeItem('api_token');
  } catch {
    /* storage unavailable: token only lives for this session via env */
  }
};

api.interceptors.request.use((config) => {
  const t = getToken();
  if (t) config.headers.Authorization = `Bearer ${t}`;
  return config;
});

/** Turn any axios error into a displayable problem (code, message, candidate recipients). */
export const toProblem = (err: unknown): ApiProblem => {
  if (axios.isAxiosError(err)) {
    const status = err.response?.status ?? 0;
    const d = err.response?.data?.detail;
    if (status === 0) return { status, code: 'network', message: 'Cannot reach the backend. Is it running, and is the API URL correct?', candidates: [] };
    if (status === 401) return { status, code: 'unauthorized', message: 'The API rejected the request: a valid API token is required.', candidates: [] };
    if (d && typeof d === 'object' && !Array.isArray(d)) {
      return { status, code: d.code ?? 'error', message: d.message ?? 'Request failed.', candidates: d.candidates ?? [] };
    }
    if (Array.isArray(d)) return { status, code: 'validation', message: d.map((x: { msg?: string }) => x.msg).filter(Boolean).join('; ') || 'Invalid request.', candidates: [] };
    return { status, code: 'error', message: typeof d === 'string' ? d : `Request failed (HTTP ${status}).`, candidates: [] };
  }
  return { status: 0, code: 'error', message: err instanceof Error ? err.message : 'Unexpected error.', candidates: [] };
};

export const fetchContexts = async (): Promise<ContextProfile[]> => (await api.get('/contexts')).data;
export const fetchContextDetail = async (contextId: string) => (await api.get(`/contexts/${contextId}`)).data;
export const createContext = async (payload: Partial<ContextProfile>): Promise<ContextProfile> => (await api.post('/contexts', payload)).data;
export const updateContext = async (contextId: string, payload: Partial<ContextProfile>): Promise<ContextProfile> =>
  (await api.put(`/contexts/${contextId}`, payload)).data;
export const addContact = async (contextId: string, payload: { name: string; email?: string; designation?: string; notes?: string }) =>
  (await api.post(`/contexts/${contextId}/contacts`, payload)).data;
export const addRelationship = async (
  contextId: string,
  payload: { contact_name: string; role_or_relationship: string; formality_level?: string; notes?: string },
) => (await api.post(`/contexts/${contextId}/relationships`, payload)).data;
export const fetchTemplates = async () => (await api.get('/templates')).data;

export interface ComposePayload {
  command: string;
  active_context_id: string;
  recipient_override?: string;
  recipient_email?: string;
  tone_override?: string;
  template_override_id?: string;
}
export const composeEmail = async (payload: ComposePayload): Promise<CompositionResponse> => (await api.post('/compose', payload)).data;

export const repairDraft = async (payload: {
  draft: { variant: string; subject: string; body: string };
  factual_core: FactualCore;
  template_info: TemplateInfo;
  sentence?: string;
}): Promise<DraftVariant> => (await api.post('/compose/repair', payload)).data;

export const fetchHistory = async (contextId?: string): Promise<HistoryRecord[]> =>
  (await api.get('/history', { params: contextId ? { context_id: contextId } : {} })).data;
export const deleteHistoryRecord = async (id: string) => (await api.delete(`/history/${id}`)).data;
export const deleteAllHistory = async () => (await api.delete('/history')).data;

export const fetchEvaluationResults = async (): Promise<EvaluationResults> => (await api.get('/evaluation/results')).data;
/** Synchronous; takes about a minute per seed. */
export const runEvaluation = async (seeds = 1): Promise<EvaluationResults> =>
  (await api.post('/evaluation/run', null, { params: { seeds }, timeout: 15 * 60 * 1000 })).data;

export const fetchContextComparison = async (command: string): Promise<ComparisonResponse> =>
  (await api.get('/comparison/compare', { params: { command } })).data;
