"""The ONLY module allowed to read context-owned tables (emails, contacts,
relationships) for the composition pipeline. A repository is bound to exactly one
context id at construction, and every query it issues filters on it.
tests/test_scope_guard.py fails if other modules query these models directly."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.records import (ContactRecord, ContextProfile, EmailRecord, RelationshipRecord,
                              ScopedData)
from app.database.models import ContactModel, ContextModel, EmailModel, RelationshipModel


class ContextNotFound(LookupError):
    pass


class ScopedRepository:
    def __init__(self, db: Session, context_id: str):
        if not context_id or not isinstance(context_id, str):
            raise ValueError("a ScopedRepository requires an explicit context id")
        self._db = db
        self.context_id = context_id

    def load(self) -> ScopedData:
        c = self._db.query(ContextModel).filter(ContextModel.id == self.context_id).first()
        if c is None:
            raise ContextNotFound(self.context_id)
        profile = ContextProfile(
            id=c.id, name=c.name, type=c.type, organization=c.organization or "", user_name=c.user_name or "",
            designation=c.designation or "", sender_email=c.sender_email or "", signature=c.signature or "",
            formality_pref=c.formality_pref or "Professional", default_tone=c.default_tone or "Professional")
        emails = [EmailRecord(e.id, e.context_id, e.sender, e.recipient, e.subject, e.body, e.timestamp,
                              e.intent or "", e.thread_id or "")
                  for e in self._db.query(EmailModel).filter(EmailModel.context_id == self.context_id)
                  .order_by(EmailModel.timestamp).all()]
        contacts = [ContactRecord(k.context_id, k.name, k.email or "", k.designation or "", k.notes or "", k.id)
                    for k in self._db.query(ContactModel).filter(ContactModel.context_id == self.context_id).all()]
        rels = [RelationshipRecord(r.context_id, r.contact_name, r.role_or_relationship,
                                   r.formality_level or "Medium", r.notes or "")
                for r in self._db.query(RelationshipModel).filter(RelationshipModel.context_id == self.context_id).all()]
        return ScopedData(profile, emails, contacts, rels)
