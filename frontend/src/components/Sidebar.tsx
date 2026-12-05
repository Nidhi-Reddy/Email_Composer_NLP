import React from 'react';
import { BarChart3, FileCode, GitCompare, History, Layers, PenTool } from 'lucide-react';

interface SidebarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

const NAV = [
  { id: 'composer', label: 'Compose', icon: PenTool },
  { id: 'comparison', label: 'Compare contexts', icon: GitCompare },
  { id: 'contexts', label: 'Contexts', icon: Layers },
  { id: 'templates', label: 'Templates', icon: FileCode },
  { id: 'evaluation', label: 'Evaluation', icon: BarChart3 },
  { id: 'history', label: 'History', icon: History },
];

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, setActiveTab }) => (
  <aside className="sidebar">
    <div style={{ padding: '.25rem .5rem 1.25rem' }}>
      <div style={{ fontWeight: 700, color: 'var(--c-text)' }}>Smart Composer</div>
      <div className="kicker">Research prototype</div>
    </div>
    <nav aria-label="Main" style={{ display: 'flex', flexDirection: 'column', gap: '.35rem', flex: 1 }}>
      {NAV.map(({ id, label, icon: Icon }) => (
        <button key={id} className="nav-btn" aria-current={activeTab === id ? 'page' : undefined} onClick={() => setActiveTab(id)}>
          <Icon size={18} aria-hidden="true" /> <span>{label}</span>
        </button>
      ))}
    </nav>
  </aside>
);
