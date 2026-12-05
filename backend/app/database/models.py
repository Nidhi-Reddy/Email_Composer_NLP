from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship
from datetime import datetime

Base = declarative_base()

class ContextModel(Base):
    __tablename__ = "contexts"

    id = Column(String, primary_key=True)  # e.g., "ctx_company", "ctx_business"
    name = Column(String, nullable=False)
    type = Column(String, nullable=False)   # Company, Business, Personal, University, Organization, Custom
    organization = Column(String, default="")
    user_name = Column(String, default="User")
    designation = Column(String, default="")
    sender_email = Column(String, default="")
    signature = Column(Text, default="")
    formality_pref = Column(String, default="Professional")
    default_tone = Column(String, default="Professional")
    created_at = Column(DateTime, default=datetime.utcnow)

    contacts = relationship("ContactModel", back_populates="context", cascade="all, delete-orphan")
    relationships = relationship("RelationshipModel", back_populates="context", cascade="all, delete-orphan")
    emails = relationship("EmailModel", back_populates="context", cascade="all, delete-orphan")

class ContactModel(Base):
    __tablename__ = "contacts"

    id = Column(Integer, primary_key=True, autoincrement=True)
    context_id = Column(String, ForeignKey("contexts.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    email = Column(String, default="")
    designation = Column(String, default="")
    notes = Column(Text, default="")

    context = relationship("ContextModel", back_populates="contacts")

class RelationshipModel(Base):
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True, autoincrement=True)
    context_id = Column(String, ForeignKey("contexts.id"), nullable=False, index=True)
    contact_name = Column(String, nullable=False)
    role_or_relationship = Column(String, nullable=False) # e.g. "Intern", "Client", "Friend", "Professor"
    formality_level = Column(String, default="Medium")
    notes = Column(Text, default="")

    context = relationship("ContextModel", back_populates="relationships")

class EmailModel(Base):
    __tablename__ = "emails"

    id = Column(String, primary_key=True)
    context_id = Column(String, ForeignKey("contexts.id"), nullable=False, index=True)
    sender = Column(String, nullable=False)
    recipient = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    body = Column(Text, nullable=False)
    timestamp = Column(String, nullable=False)
    intent = Column(String, default="")
    entities_json = Column(Text, default="[]")
    thread_id = Column(String, default="")

    context = relationship("ContextModel", back_populates="emails")

class TemplateModel(Base):
    __tablename__ = "templates"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    scenario = Column(String, nullable=False)
    intent = Column(String, nullable=False)
    required_slots = Column(Text, default="[]")
    optional_slots = Column(Text, default="[]")
    supported_tones = Column(Text, default="[]")
    context_compatibility = Column(Text, default="[]")
    structure = Column(Text, nullable=False)

class CompositionHistoryModel(Base):
    __tablename__ = "composition_history"

    id = Column(String, primary_key=True)
    context_id = Column(String, nullable=False, index=True)
    command = Column(Text, nullable=False)
    recipient = Column(String, nullable=False)
    intent = Column(String, nullable=False)
    selected_template_id = Column(String, default="")
    selected_template_name = Column(String, default="")
    factual_core_json = Column(Text, default="{}")
    drafts_json = Column(Text, default="[]")
    verification_json = Column(Text, default="{}")
    evidence_json = Column(Text, default="[]")     # ids + scores only; email bodies are never copied here
    generation_json = Column(Text, default="{}")   # generator kind/model/temperature/seed for reproducibility
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
