import React, { useState, useEffect } from 'react';
import { X, Edit3 } from 'lucide-react';
import { updateContext, fetchContextDetail, addContact, addRelationship } from '../services/api';
import type { ContextProfile, Contact, Relationship } from '../types';

interface EditContextModalProps {
  context: ContextProfile | null;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export const EditContextModal: React.FC<EditContextModalProps> = ({
  context,
  isOpen,
  onClose,
  onSuccess
}) => {
  if (!isOpen || !context) return null;

  const [name, setName] = useState<string>(context.name);
  const [type, setType] = useState<string>(context.type);
  const [organization, setOrganization] = useState<string>(context.organization);
  const [userName, setUserName] = useState<string>(context.user_name);
  const [designation, setDesignation] = useState<string>(context.designation);
  const [senderEmail, setSenderEmail] = useState<string>(context.sender_email);
  const [signature, setSignature] = useState<string>(context.signature);
  const [formalityPref, setFormalityPref] = useState<string>(context.formality_pref);
  const [defaultTone, setDefaultTone] = useState<string>(context.default_tone);

  // Contacts & Relationships lists
  const [contacts, setContacts] = useState<Contact[]>([]);
  const [relationships, setRelationships] = useState<Relationship[]>([]);
  
  // New Contact input
  const [newCName, setNewCName] = useState<string>('');
  const [newCEmail, setNewCEmail] = useState<string>('');
  const [newCDesig, setNewCDesig] = useState<string>('');

  // New Relationship input
  const [newRContact, setNewRContact] = useState<string>('');
  const [newRRole, setNewRRole] = useState<string>('');

  const [activeTab, setActiveTab] = useState<'profile' | 'contacts' | 'relationships'>('profile');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  const loadDetails = async () => {
    try {
      const data = await fetchContextDetail(context.id);
      setContacts(data.contacts || []);
      setRelationships(data.relationships || []);
    } catch (err) {
      console.error('Error fetching context detail:', err);
    }
  };

  useEffect(() => {
    setName(context.name);
    setType(context.type);
    setOrganization(context.organization);
    setUserName(context.user_name);
    setDesignation(context.designation);
    setSenderEmail(context.sender_email);
    setSignature(context.signature);
    setFormalityPref(context.formality_pref);
    setDefaultTone(context.default_tone);
    loadDetails();
  }, [context]);

  const handleSaveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      await updateContext(context.id, {
        name,
        type,
        organization,
        user_name: userName,
        designation,
        sender_email: senderEmail,
        signature,
        formality_pref: formalityPref,
        default_tone: defaultTone
      });
      setIsSubmitting(false);
      onSuccess();
      onClose();
    } catch (err) {
      console.error('Failed to update context:', err);
      setIsSubmitting(false);
    }
  };

  const handleAddContact = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCName.trim()) return;
    try {
      await addContact(context.id, {
        name: newCName.trim(),
        email: newCEmail.trim(),
        designation: newCDesig.trim()
      });
      setNewCName('');
      setNewCEmail('');
      setNewCDesig('');
      loadDetails();
    } catch (err) {
      console.error('Failed to add contact:', err);
    }
  };

  const handleAddRelationship = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newRContact.trim() || !newRRole.trim()) return;
    try {
      await addRelationship(context.id, {
        contact_name: newRContact.trim(),
        role_or_relationship: newRRole.trim(),
        formality_level: formalityPref
      });
      setNewRContact('');
      setNewRRole('');
      loadDetails();
    } catch (err) {
      console.error('Failed to add relationship:', err);
    }
  };

  return (
    <div style={{
      position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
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
        maxWidth: '680px',
        width: '100%',
        maxHeight: '90vh',
        overflowY: 'auto',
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

        <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem', marginBottom: '1rem' }}>
          <div style={{ padding: '0.5rem', background: 'rgba(59, 130, 246, 0.15)', borderRadius: '8px' }}>
            <Edit3 size={22} color="#3b82f6" />
          </div>
          <div>
            <h3 style={{ fontSize: '1.25rem', fontWeight: 700, color: 'var(--c-text)' }}>
              Edit Context Profile & Isolation Identity
            </h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--c-muted)' }}>
              Editing: <strong style={{ color: 'var(--c-accent)' }}>{context.name}</strong> ({context.type})
            </p>
          </div>
        </div>

        {/* Tab Selection */}
        <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1.25rem', borderBottom: '1px solid var(--c-border)', paddingBottom: '0.5rem' }}>
          <button
            onClick={() => setActiveTab('profile')}
            style={{
              padding: '0.45rem 1rem', borderRadius: '6px', border: 'none',
              background: activeTab === 'profile' ? '#2563eb' : 'transparent',
              color: activeTab === 'profile' ? 'white' : 'var(--c-muted)',
              fontWeight: 600, fontSize: '0.85rem', cursor: 'pointer'
            }}
          >
            Profile & Identity
          </button>
          <button
            onClick={() => setActiveTab('contacts')}
            style={{
              padding: '0.45rem 1rem', borderRadius: '6px', border: 'none',
              background: activeTab === 'contacts' ? '#2563eb' : 'transparent',
              color: activeTab === 'contacts' ? 'white' : 'var(--c-muted)',
              fontWeight: 600, fontSize: '0.85rem', cursor: 'pointer'
            }}
          >
            Contacts ({contacts.length})
          </button>
          <button
            onClick={() => setActiveTab('relationships')}
            style={{
              padding: '0.45rem 1rem', borderRadius: '6px', border: 'none',
              background: activeTab === 'relationships' ? '#2563eb' : 'transparent',
              color: activeTab === 'relationships' ? 'white' : 'var(--c-muted)',
              fontWeight: 600, fontSize: '0.85rem', cursor: 'pointer'
            }}
          >
            Relationships ({relationships.length})
          </button>
        </div>

        {activeTab === 'profile' && (
          <form onSubmit={handleSaveProfile}>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
              <div>
                <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>Context Name</label>
                <input className="saas-input" value={name} onChange={(e) => setName(e.target.value)} required />
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>Context Type</label>
                <input className="saas-input" value={type} onChange={(e) => setType(e.target.value)} required />
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
              <div>
                <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>Organization / Business Name</label>
                <input className="saas-input" value={organization} onChange={(e) => setOrganization(e.target.value)} placeholder="e.g. Apex Dynamics" />
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>User / Sender Name</label>
                <input className="saas-input" value={userName} onChange={(e) => setUserName(e.target.value)} required />
              </div>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1rem' }}>
              <div>
                <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>Designation / Role</label>
                <input className="saas-input" value={designation} onChange={(e) => setDesignation(e.target.value)} placeholder="e.g. Senior VP of Product" />
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>Sender Email</label>
                <input className="saas-input" value={senderEmail} onChange={(e) => setSenderEmail(e.target.value)} placeholder="e.g. alex@example.com" />
              </div>
            </div>

            <div style={{ marginBottom: '1rem' }}>
              <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>Email Signature</label>
              <textarea className="saas-input saas-textarea" style={{ minHeight: '70px' }} value={signature} onChange={(e) => setSignature(e.target.value)} />
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1rem', marginBottom: '1.25rem' }}>
              <div>
                <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>Formality Preference</label>
                <select className="saas-input" value={formalityPref} onChange={(e) => setFormalityPref(e.target.value)}>
                  <option value="Professional">Professional</option>
                  <option value="Formal">Formal</option>
                  <option value="Semi-Formal">Semi-Formal</option>
                  <option value="Casual">Casual</option>
                </select>
              </div>
              <div>
                <label style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--c-text-2)', marginBottom: '0.35rem', display: 'block' }}>Default Tone</label>
                <select className="saas-input" value={defaultTone} onChange={(e) => setDefaultTone(e.target.value)}>
                  <option value="Professional">Professional</option>
                  <option value="Friendly">Friendly</option>
                  <option value="Firm">Firm</option>
                  <option value="Formal">Formal</option>
                  <option value="Casual">Casual</option>
                </select>
              </div>
            </div>

            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '0.75rem' }}>
              <button type="button" className="btn-secondary" onClick={onClose}>Cancel</button>
              <button type="submit" className="btn-primary" disabled={isSubmitting}>
                {isSubmitting ? 'Saving...' : 'Save Context Changes'}
              </button>
            </div>
          </form>
        )}

        {activeTab === 'contacts' && (
          <div>
            <form onSubmit={handleAddContact} style={{ background: 'var(--c-bg)', padding: '1rem', borderRadius: '8px', marginBottom: '1rem' }}>
              <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--c-accent)', marginBottom: '0.5rem' }}>Add Contact to {context.name}</div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr auto', gap: '0.5rem', alignItems: 'end' }}>
                <input className="saas-input" placeholder="Contact Name *" value={newCName} onChange={(e) => setNewCName(e.target.value)} required />
                <input className="saas-input" placeholder="Email" value={newCEmail} onChange={(e) => setNewCEmail(e.target.value)} />
                <input className="saas-input" placeholder="Designation" value={newCDesig} onChange={(e) => setNewCDesig(e.target.value)} />
                <button type="submit" className="btn-primary" style={{ padding: '0.6rem 1rem' }}>Add</button>
              </div>
            </form>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '250px', overflowY: 'auto' }}>
              {contacts.map((c) => (
                <div key={c.id} style={{ background: 'var(--c-bg)', padding: '0.75rem', borderRadius: '6px', border: '1px solid var(--c-border)', display: 'flex', justifyContent: 'space-between' }}>
                  <div>
                    <strong style={{ color: 'var(--c-text)' }}>{c.name}</strong> <span style={{ color: 'var(--c-muted)', fontSize: '0.8rem' }}>({c.designation || 'Contact'})</span>
                    <div style={{ fontSize: '0.75rem', color: 'var(--c-accent)' }}>{c.email}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'relationships' && (
          <div>
            <form onSubmit={handleAddRelationship} style={{ background: 'var(--c-bg)', padding: '1rem', borderRadius: '8px', marginBottom: '1rem' }}>
              <div style={{ fontSize: '0.8rem', fontWeight: 700, color: 'var(--c-purple)', marginBottom: '0.5rem' }}>Add Context-Specific Relationship</div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr auto', gap: '0.5rem', alignItems: 'end' }}>
                <input className="saas-input" placeholder="Contact Name (e.g. Rahul Sharma) *" value={newRContact} onChange={(e) => setNewRContact(e.target.value)} required />
                <input className="saas-input" placeholder="Role in this context (e.g. Intern, Client, Friend) *" value={newRRole} onChange={(e) => setNewRRole(e.target.value)} required />
                <button type="submit" className="btn-primary" style={{ padding: '0.6rem 1rem' }}>Save Role</button>
              </div>
            </form>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', maxHeight: '250px', overflowY: 'auto' }}>
              {relationships.map((r) => (
                <div key={r.id} style={{ background: 'var(--c-bg)', padding: '0.75rem', borderRadius: '6px', border: '1px solid var(--c-border)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <strong style={{ color: 'var(--c-text)' }}>{r.contact_name}</strong>
                    <div style={{ fontSize: '0.8rem', color: 'var(--c-warn)' }}>Role in this Context: <strong>{r.role_or_relationship}</strong></div>
                  </div>
                  <span className="badge badge-purple">{r.formality_level} Formality</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
