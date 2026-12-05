from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
import json
from app.database.database import get_db
from app.database.models import TemplateModel

router = APIRouter(prefix="/templates", tags=["Templates"])

@router.get("")
def list_templates(db: Session = Depends(get_db)):
    tpls = db.query(TemplateModel).all()
    out = []
    for t in tpls:
        out.append({
            "id": t.id,
            "name": t.name,
            "scenario": t.scenario,
            "intent": t.intent,
            "required_slots": json.loads(t.required_slots) if t.required_slots else [],
            "optional_slots": json.loads(t.optional_slots) if t.optional_slots else [],
            "supported_tones": json.loads(t.supported_tones) if t.supported_tones else [],
            "context_compatibility": json.loads(t.context_compatibility) if t.context_compatibility else [],
            "structure": t.structure
        })
    return out
