import json
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.config import settings
from app.database.database import get_db
from app.database.models import CompositionHistoryModel

router = APIRouter(prefix="/history", tags=["History"])


def purge_expired(db: Session, days: int = None) -> int:
    """Delete history older than the retention window (RETENTION_DAYS; 0 disables)."""
    days = settings.RETENTION_DAYS if days is None else days
    if days <= 0:
        return 0
    cutoff = datetime.utcnow() - timedelta(days=days)
    n = db.query(CompositionHistoryModel).filter(CompositionHistoryModel.created_at < cutoff).delete()
    db.commit()
    return n


@router.get("")
def get_composition_history(context_id: str = None, db: Session = Depends(get_db)):
    q = db.query(CompositionHistoryModel)
    if context_id:
        q = q.filter(CompositionHistoryModel.context_id == context_id)
    out = []
    for r in q.order_by(CompositionHistoryModel.created_at.desc()).limit(20).all():
        out.append({
            "id": r.id, "context_id": r.context_id, "command": r.command, "recipient": r.recipient,
            "intent": r.intent, "selected_template_name": r.selected_template_name,
            "created_at": r.created_at.isoformat() if r.created_at else "",
            "drafts": json.loads(r.drafts_json) if r.drafts_json else [],
            "verification": json.loads(r.verification_json) if r.verification_json else [],
            "generation": json.loads(r.generation_json) if r.generation_json else {},
        })
    return out


@router.delete("/{record_id}")
def delete_record(record_id: str, db: Session = Depends(get_db)):
    n = db.query(CompositionHistoryModel).filter(CompositionHistoryModel.id == record_id).delete()
    db.commit()
    if not n:
        raise HTTPException(status_code=404, detail="Record not found")
    return {"deleted": record_id}


@router.delete("")
def delete_all(db: Session = Depends(get_db)):
    n = db.query(CompositionHistoryModel).delete()
    db.commit()
    return {"deleted": n}
