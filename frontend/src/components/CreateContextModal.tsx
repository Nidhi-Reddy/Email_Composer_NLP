import React, { useState } from 'react';
import { X, Plus } from 'lucide-react';
import { createContext } from '../services/api';
import type { ContextProfile } from '../types';

interface CreateContextModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (newCtx: ContextProfile) => void;
}

export const CreateContextModal: React.FC<CreateContextModalProps> = ({
  isOpen,
  onClose,
  onSuccess
}) => {
  const [name, setName] = useState<string>('');
  const [type, setType] = useState<string>('Custom');
  const [organization, setOrganization] = useState<string>('');
  const [userName, setUserName] = useState<string>('Alex Mercer');
  const [designation, setDesignation] = useState<string>('');
  const [senderEmail, setSenderEmail] = useState<string>('');
  const [signature, setSignature] = useState<string>('');
  const [formalityPref, setFormalityPref] = useState<string>('Professional');
  const [defaultTone, setDefaultTone] = useState<string>('Professional');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setIsSubmitting(true);

    try {
      const created = await createContext({
        name: name.trim(),
        type: type.trim() || 'Custom',
        organization: organization.trim(),
        user_name: userName.trim() || 'User',
        designation: designation.trim(),
        sender_email: senderEmail.trim(),
        signature: signature.trim() || `${userName.trim()}\n${designation.trim()}`,
        formality_pref: formalityPref,
        default_tone: defaultTone
      });
      setIsSubmitting(false);
      onSuccess(created);
      onClose();
    } catch (err) {
      console.error('Failed to create context:', err);
      setIsSubmitting(false);
    }
  };

  return (
    <div style={{
      position: 'fixed',
      top: 0, left: 0, right: 0, bottom: 0,
      background: 'rgba(0, 0, 0, 0.8)',
      backdropFilter: 'blur(6px)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      zIndex: 1000,
      padding: '1.5rem'
    }}>
      <div style={{
        background: 'var(--c-surface)',
        border: '1px solid var(--c-border-2)',
        borderRadius: '14px',
        maxWidth: '550px',
        width: '100%',
        padding: '1.75rem',
        boxShadow: '0 20px 50px rgba(0, 0, 0, 0.5)',
        position: 'relative'
      }}>
        <button
          onClick={onClose}
          style={{
            position: 'absolute', top: '1.25rem', right: '1.25rem',
            background: 'transparent', border: 'none', color: 'var(--c-muted)', cursor: 'pointer'
          }}
        >
          <X size={20} />
        </button>

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1.25rem' }}>
          <div style={{ padding: '0.5rem', background: 'rgba(59, 130, 246, 0.15)', borderRadius: '8px' }}>
            <Plus size={22} color="#3b82f6" />
          </div>
          <div>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--c-text)' }}>
              Create New Context Scope
            </h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--c-muted)' }}>
              Add a custom context (Freelance, NGO, Research, Client, Team, Project, etc.)
            </p>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
                Context Name *
              </label>
              <input
                type="text"
                className="saas-input"
                placeholder="e.g. Freelance Design Studio"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>

            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
                Context Type
              </label>
              <select
                className="saas-input"
                value={type}
                onChange={(e) => setType(e.target.value)}
              >
                <option value="Company">Company</option>
                <option value="Business">Business</option>
                <option value="Personal">Personal</option>
                <option value="University">University</option>
                <option value="Organization">Organization / NGO</option>
                <option value="Project">Project</option>
                <option value="Freelance">Freelance</option>
                <option value="Research">Research</option>
                <option value="Client">Client</option>
                <option value="Custom">Custom</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
                Organization / Business Name
              </label>
              <input
                type="text"
                className="saas-input"
                placeholder="e.g. Apex Digital Studios"
                value={organization}
                onChange={(e) => setOrganization(e.target.value)}
              />
            </div>

            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
                Sender Name
              </label>
              <input
                type="text"
                className="saas-input"
                placeholder="e.g. Alex Mercer"
                value={userName}
                onChange={(e) => setUserName(e.target.value)}
              />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
                Designation / Role
              </label>
              <input
                type="text"
                className="saas-input"
                placeholder="e.g. Lead Designer"
                value={designation}
                onChange={(e) => setDesignation(e.target.value)}
              />
            </div>

            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
                Sender Email
              </label>
              <input
                type="email"
                className="saas-input"
                placeholder="e.g. alex@apexdesign.example.com"
                value={senderEmail}
                onChange={(e) => setSenderEmail(e.target.value)}
              />
            </div>
          </div>

          <div style={{ marginBottom: '1rem' }}>
            <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
              Custom Signature
            </label>
            <textarea
              className="saas-input saas-textarea"
              style={{ minHeight: '60px' }}
              placeholder="e.g. Alex Mercer &#10;Lead Designer | Apex Studios"
              value={signature}
              onChange={(e) => setSignature(e.target.value)}
            />
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.25rem' }}>
            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
                Formality Preference
              </label>
              <select
                className="saas-input"
                value={formalityPref}
                onChange={(e) => setFormalityPref(e.target.value)}
              >
                <option value="Professional">Professional</option>
                <option value="Formal">Formal</option>
                <option value="Semi-Formal">Semi-Formal</option>
                <option value="Casual">Casual</option>
              </select>
            </div>

            <div>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>
                Default Tone
              </label>
              <select
                className="saas-input"
                value={defaultTone}
                onChange={(e) => setDefaultTone(e.target.value)}
              >
                <option value="Professional">Professional</option>
                <option value="Friendly">Friendly</option>
                <option value="Firm">Firm</option>
                <option value="Formal">Formal</option>
                <option value="Casual">Casual</option>
              </select>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem' }}>
            <button type="button" className="btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn-primary" disabled={isSubmitting}>
              {isSubmitting ? 'Creating...' : 'Create & Select Context'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
