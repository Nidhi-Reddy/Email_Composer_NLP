import React, { useState } from 'react';
import type { ContextProfile } from '../types';
import { Plus, Building, User, Mail, ShieldCheck, Edit3 } from 'lucide-react';
import { EditContextModal } from '../components/EditContextModal';

interface ContextManagerProps {
  contexts: ContextProfile[];
  onContextCreated: () => void;
  onOpenCreateModal: () => void;
}

export const ContextManager: React.FC<ContextManagerProps> = ({
  contexts,
  onContextCreated,
  onOpenCreateModal
}) => {
  const [selectedContextForEdit, setSelectedContextForEdit] = useState<ContextProfile | null>(null);

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 800, color: 'var(--c-text)' }}>
            Context & Identity Manager
          </h2>
          <p style={{ fontSize: '0.85rem', color: 'var(--c-muted)' }}>
            Fully editable isolated communication environments. Cross-context retrieval is strictly prohibited by default.
          </p>
        </div>

        <button className="btn-primary" onClick={onOpenCreateModal}>
          <Plus size={18} /> Add Custom Context
        </button>
      </div>

      {/* Grid of Context Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1.25rem' }}>
        {contexts.map((ctx) => (
          <div key={ctx.id} className="saas-card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'space-between' }}>
            <div>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.75rem' }}>
                <span className="badge badge-blue">{ctx.type}</span>
                <span style={{ fontSize: '0.75rem', color: '#10b981', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '0.2rem' }}>
                  <ShieldCheck size={14} /> Isolated Scope
                </span>
              </div>

              <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--c-text)', marginBottom: '0.25rem' }}>
                {ctx.name}
              </h3>
              <p style={{ fontSize: '0.85rem', color: 'var(--c-accent)', marginBottom: '1rem', fontWeight: 500 }}>
                {ctx.organization || 'Independent Context Scope'}
              </p>

              <div style={{ background: 'var(--c-bg)', padding: '0.85rem', borderRadius: '8px', fontSize: '0.8rem', display: 'flex', flexDirection: 'column', gap: '0.45rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--c-text-2)' }}>
                  <User size={14} color="var(--c-muted)" />
                  <span>Sender: <strong>{ctx.user_name}</strong></span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--c-text-2)' }}>
                  <Building size={14} color="var(--c-muted)" />
                  <span>Role: <strong>{ctx.designation || 'Member'}</strong></span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--c-text-2)' }}>
                  <Mail size={14} color="var(--c-muted)" />
                  <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{ctx.sender_email}</span>
                </div>
              </div>
            </div>

            <div style={{ marginTop: '1rem', paddingTop: '0.85rem', borderTop: '1px solid var(--c-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--c-dim)' }}>
                Formality: <strong style={{ color: 'var(--c-text-2)' }}>{ctx.formality_pref}</strong>
              </div>
              
              <button
                className="btn-secondary"
                style={{ padding: '0.4rem 0.75rem', fontSize: '0.78rem' }}
                onClick={() => setSelectedContextForEdit(ctx)}
              >
                <Edit3 size={14} /> Edit Context
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Edit Modal */}
      {selectedContextForEdit && (
        <EditContextModal
          context={selectedContextForEdit}
          isOpen={Boolean(selectedContextForEdit)}
          onClose={() => setSelectedContextForEdit(null)}
          onSuccess={() => {
            onContextCreated();
            setSelectedContextForEdit(null);
          }}
        />
      )}
    </div>
  );
};
