"""Plain, framework-independent record types shared by the retrieval, fact,
verification and evaluation layers. Nothing in here imports SQLAlchemy or FastAPI,
so every component built on these types can be unit-tested in isolation."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


class ScopeViolation(RuntimeError):
    """Raised when data belonging to one context is presented to another."""


@dataclass(frozen=True)
class EmailRecord:
    id: str
    context_id: str
    sender: str
    recipient: str
    subject: str
    body: str
    timestamp: str = ""
    intent: str = ""
    thread_id: str = ""

    @property
    def text(self) -> str:
        return f"{self.subject}\n{self.body}"


@dataclass(frozen=True)
class ContactRecord:
    context_id: str
    name: str
    email: str = ""
    designation: str = ""
    notes: str = ""
    id: Optional[int] = None


@dataclass(frozen=True)
class RelationshipRecord:
    context_id: str
    contact_name: str
    role_or_relationship: str
    formality_level: str = "Medium"
    notes: str = ""


@dataclass(frozen=True)
class ContextProfile:
    id: str
    name: str
    type: str
    organization: str = ""
    user_name: str = ""
    designation: str = ""
    sender_email: str = ""
    signature: str = ""
    formality_pref: str = "Professional"
    default_tone: str = "Professional"

    def as_dict(self) -> dict:
        return {
            "id": self.id, "name": self.name, "type": self.type,
            "organization": self.organization, "user_name": self.user_name,
            "designation": self.designation, "sender_email": self.sender_email,
            "signature": self.signature, "formality_pref": self.formality_pref,
            "default_tone": self.default_tone,
        }


@dataclass
class ScopedData:
    """Everything the pipeline may read for one context. Built only by a repository."""
    profile: ContextProfile
    emails: list = field(default_factory=list)
    contacts: list = field(default_factory=list)
    relationships: list = field(default_factory=list)

    def __post_init__(self):
        cid = self.profile.id
        for coll_name in ("emails", "contacts", "relationships"):
            for row in getattr(self, coll_name):
                if row.context_id != cid:
                    raise ScopeViolation(
                        f"{coll_name} row from context {row.context_id!r} presented to context {cid!r}")
