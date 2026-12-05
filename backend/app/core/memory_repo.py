"""In-memory store used by the evaluation harness and the test-suite. It
exposes the same scoped interface as the SQL repository: rows for one context
only, obtained through `scoped(context_id)`."""
from __future__ import annotations

from app.core.records import ContextProfile, ScopedData


class InMemoryStore:
    def __init__(self):
        self.profiles: dict = {}
        self.emails: dict = {}
        self.contacts: dict = {}
        self.relationships: dict = {}

    def add_context(self, profile: ContextProfile):
        self.profiles[profile.id] = profile
        self.emails.setdefault(profile.id, [])
        self.contacts.setdefault(profile.id, [])
        self.relationships.setdefault(profile.id, [])

    def scoped(self, context_id: str) -> ScopedData:
        if context_id not in self.profiles:
            raise KeyError(f"unknown context {context_id!r}")
        return ScopedData(self.profiles[context_id], list(self.emails[context_id]),
                          list(self.contacts[context_id]), list(self.relationships[context_id]))

    def all_emails(self) -> list:
        """Deliberately unscoped - only the 'no isolation' baselines use this."""
        return [e for es in self.emails.values() for e in es]
