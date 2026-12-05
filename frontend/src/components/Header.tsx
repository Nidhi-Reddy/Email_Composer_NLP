import React from 'react';
import { Moon, Plus, Sun } from 'lucide-react';
import type { ContextProfile } from '../types';
import { contextColor } from '../lib/scope';

interface HeaderProps {
  contexts: ContextProfile[];
  activeContextId: string;
  setActiveContextId: (id: string) => void;
  onOpenCreateContext: () => void;
  onNewCompose: () => void;
  theme: 'light' | 'dark';
  onToggleTheme: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  contexts, activeContextId, setActiveContextId, onOpenCreateContext, onNewCompose, theme, onToggleTheme,
}) => (
  <header className="glass-header">
    <div>
      <h1 style={{ fontSize: 'var(--fs-lg)', fontWeight: 700, color: 'var(--c-text)' }}>Context-Scoped Email Composer</h1>
      <p className="muted" style={{ fontSize: 'var(--fs-sm)' }}>Evidence-grounded drafts with claim verification</p>
    </div>

    <div className="row">
      <label htmlFor="ctx-switch" className="row" style={{ fontSize: 'var(--fs-sm)' }}>
        <span className="ctx-dot" style={{ ['--scope' as string]: contextColor(activeContextId) }} aria-hidden="true" />
        <span className="muted">Context</span>
      </label>
      <select
        id="ctx-switch"
        className="saas-input"
        style={{ width: 'auto', minWidth: '12rem', fontWeight: 600 }}
        value={activeContextId}
        onChange={(e) => {
          if (e.target.value === '__new') onOpenCreateContext();
          else setActiveContextId(e.target.value);
        }}
      >
        {contexts.map((c) => (
          <option key={c.id} value={c.id}>{c.name} ({c.type})</option>
        ))}
        <option value="__new">+ New context…</option>
      </select>

      <button
        className="btn-secondary"
        onClick={onToggleTheme}
        aria-label={theme === 'dark' ? 'Switch to light theme' : 'Switch to dark theme'}
        title="Toggle theme"
      >
        {theme === 'dark' ? <Sun size={16} /> : <Moon size={16} />}
      </button>
      <button className="btn-primary" onClick={onNewCompose}><Plus size={16} /> New composition</button>
    </div>
  </header>
);
