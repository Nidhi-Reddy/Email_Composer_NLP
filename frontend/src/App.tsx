import React, { useCallback, useEffect, useState } from 'react';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { Composer } from './pages/Composer';
import { ComparisonPage } from './pages/ComparisonPage';
import { ContextManager } from './pages/ContextManager';
import { TemplateManager } from './pages/TemplateManager';
import { EvaluationDashboard } from './pages/EvaluationDashboard';
import { HistoryPage } from './pages/History';
import { CreateContextModal } from './components/CreateContextModal';
import { fetchContexts, toProblem } from './services/api';
import { contextColor } from './lib/scope';
import type { ContextProfile } from './types';

type Theme = 'light' | 'dark';

const initialTheme = (): Theme => {
  try {
    const saved = localStorage.getItem('theme');
    if (saved === 'light' || saved === 'dark') return saved;
  } catch { /* storage unavailable */ }
  return window.matchMedia?.('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
};

export const App: React.FC = () => {
  const [tab, setTab] = useState('composer');
  const [contexts, setContexts] = useState<ContextProfile[]>([]);
  const [activeContextId, setActiveContextId] = useState('');
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [createOpen, setCreateOpen] = useState(false);
  const [resetTrigger, setResetTrigger] = useState(0);
  const [theme, setTheme] = useState<Theme>(initialTheme);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('theme', theme); } catch { /* ignore */ }
  }, [theme]);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await fetchContexts();
      setContexts(data);
      setLoadError(null);
      setActiveContextId((cur) => (data.some((c) => c.id === cur) ? cur : data[0]?.id ?? ''));
    } catch (e) {
      setLoadError(toProblem(e).message);
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => { void load(); }, [load]);

  const active = contexts.find((c) => c.id === activeContextId) ?? null;

  return (
    <div className="app-container" style={{ ['--scope' as string]: contextColor(activeContextId) }}>
      <a className="skip-link" href="#main">Skip to content</a>
      <Sidebar activeTab={tab} setActiveTab={setTab} />
      <div className="main-content">
        <Header contexts={contexts} activeContextId={activeContextId} setActiveContextId={setActiveContextId}
          onOpenCreateContext={() => setCreateOpen(true)} theme={theme}
          onToggleTheme={() => setTheme((t) => (t === 'dark' ? 'light' : 'dark'))}
          onNewCompose={() => { setTab('composer'); setResetTrigger((n) => n + 1); }} />
        {active && (
          <div className="scope-bar" role="status">
            <span className="ctx-dot" aria-hidden="true" />
            <span>Retrieval is restricted to <strong>{active.name}</strong>. Emails, contacts and roles from other contexts cannot be read.</span>
          </div>
        )}
        <main id="main" className="page-body" tabIndex={-1}>
          {loading && <p role="status" className="muted">Loading contexts…</p>}
          {loadError && (
            <div className="alert alert-bad" role="alert">
              <div>{loadError} <button className="btn-secondary" onClick={() => void load()}>Retry</button></div>
            </div>
          )}
          {!loading && !loadError && contexts.length === 0 && (
            <div className="alert alert-info">No contexts exist yet. <button className="btn-primary" onClick={() => setCreateOpen(true)}>Create one</button></div>
          )}
          {!loading && !loadError && contexts.length > 0 && (
            <>
              {tab === 'composer' && <Composer contexts={contexts} activeContextId={activeContextId} resetTrigger={resetTrigger} onEditContexts={() => setTab('contexts')} />}
              {tab === 'comparison' && <ComparisonPage />}
              {tab === 'contexts' && <ContextManager contexts={contexts} onContextCreated={() => void load()} onOpenCreateModal={() => setCreateOpen(true)} />}
              {tab === 'templates' && <TemplateManager />}
              {tab === 'evaluation' && <EvaluationDashboard />}
              {tab === 'history' && <HistoryPage activeContextId={activeContextId} />}
            </>
          )}
        </main>
      </div>
      <CreateContextModal isOpen={createOpen} onClose={() => setCreateOpen(false)}
        onSuccess={(c) => { void load().then(() => setActiveContextId(c.id)); }} />
    </div>
  );
};

export default App;
