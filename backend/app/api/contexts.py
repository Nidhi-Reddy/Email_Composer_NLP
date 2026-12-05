from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from app.database.database import get_db
from app.database.models import ContextModel, ContactModel, RelationshipModel

router = APIRouter(prefix="/contexts", tags=["Contexts"])

class ContextSchema(BaseModel):
    id: str
    name: str
    type: str
    organization: str
    user_name: str
    designation: str
    sender_email: str
    signature: str
    formality_pref: str
    default_tone: str

class ContextCreateSchema(BaseModel):
    id: Optional[str] = None
    name: str
    type: str
    organization: Optional[str] = ""
    user_name: Optional[str] = "User"
    designation: Optional[str] = ""
    sender_email: Optional[str] = ""
    signature: Optional[str] = ""
    formality_pref: Optional[str] = "Professional"
    default_tone: Optional[str] = "Professional"

class ContextUpdateSchema(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    organization: Optional[str] = None
    user_name: Optional[str] = None
    designation: Optional[str] = None
    sender_email: Optional[str] = None
    signature: Optional[str] = None
    formality_pref: Optional[str] = None
    default_tone: Optional[str] = None

class ContactCreateSchema(BaseModel):
    name: str
    email: Optional[str] = ""
    designation: Optional[str] = ""
    notes: Optional[str] = ""

class RelationshipCreateSchema(BaseModel):
    contact_name: str
    role_or_relationship: str
    formality_level: Optional[str] = "Medium"
    notes: Optional[str] = ""

@router.get("", response_model=List[ContextSchema])
def get_all_contexts(db: Session = Depends(get_db)):
    contexts = db.query(ContextModel).all()
    return contexts

@router.get("/{context_id}")
def get_context_detail(context_id: str, db: Session = Depends(get_db)):
    ctx = db.query(ContextModel).filter(ContextModel.id == context_id).first()
    if not ctx:
        raise HTTPException(status_code=404, detail="Context not found")
    
    contacts = db.query(ContactModel).filter(ContactModel.context_id == context_id).all()
    relationships = db.query(RelationshipModel).filter(RelationshipModel.context_id == context_id).all()
    
    return {
        "context": ctx,
        "contacts": contacts,
        "relationships": relationships
    }

@router.post("", response_model=ContextSchema)
def create_context(payload: ContextCreateSchema, db: Session = Depends(get_db)):
    import uuid
    ctx_id = payload.id if payload.id else f"ctx_{uuid.uuid4().hex[:8]}"
    existing = db.query(ContextModel).filter(ContextModel.id == ctx_id).first()
    if existing:
        ctx_id = f"ctx_{uuid.uuid4().hex[:8]}"

    new_ctx = ContextModel(
        id=ctx_id,
        name=payload.name,
        type=payload.type,
        organization=payload.organization or "",
        user_name=payload.user_name or "User",
        designation=payload.designation or "",
        sender_email=payload.sender_email or "",
        signature=payload.signature or "",
        formality_pref=payload.formality_pref or "Professional",
        default_tone=payload.default_tone or "Professional"
    )
    db.add(new_ctx)
    db.commit()
    db.refresh(new_ctx)
    return new_ctx

@router.put("/{context_id}", response_model=ContextSchema)
def update_context(context_id: str, payload: ContextUpdateSchema, db: Session = Depends(get_db)):
    ctx = db.query(ContextModel).filter(ContextModel.id == context_id).first()
    if not ctx:
        raise HTTPException(status_code=404, detail="Context not found")

    if payload.name is not None:
        ctx.name = payload.name
    if payload.type is not None:
        ctx.type = payload.type
    if payload.organization is not None:
        ctx.organization = payload.organization
    if payload.user_name is not None:
        ctx.user_name = payload.user_name
    if payload.designation is not None:
        ctx.designation = payload.designation
    if payload.sender_email is not None:
        ctx.sender_email = payload.sender_email
    if payload.signature is not None:
        ctx.signature = payload.signature
    if payload.formality_pref is not None:
        ctx.formality_pref = payload.formality_pref
    if payload.default_tone is not None:
        ctx.default_tone = payload.default_tone

    db.commit()
    db.refresh(ctx)
    return ctx

@router.post("/{context_id}/contacts")
def add_contact(context_id: str, payload: ContactCreateSchema, db: Session = Depends(get_db)):
    ctx = db.query(ContextModel).filter(ContextModel.id == context_id).first()
    if not ctx:
        raise HTTPException(status_code=404, detail="Context not found")

    contact = ContactModel(
        context_id=context_id,
        name=payload.name,
        email=payload.email or "",
        designation=payload.designation or "",
        notes=payload.notes or ""
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact

@router.post("/{context_id}/relationships")
def add_relationship(context_id: str, payload: RelationshipCreateSchema, db: Session = Depends(get_db)):
    ctx = db.query(ContextModel).filter(ContextModel.id == context_id).first()
    if not ctx:
        raise HTTPException(status_code=404, detail="Context not found")

    rel = RelationshipModel(
        context_id=context_id,
        contact_name=payload.contact_name,
        role_or_relationship=payload.role_or_relationship,
        formality_level=payload.formality_level or "Medium",
        notes=payload.notes or ""
    )
    db.add(rel)
    db.commit()
    db.refresh(rel)
    return rel
