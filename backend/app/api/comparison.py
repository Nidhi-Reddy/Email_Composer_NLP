"""Run one command across every context to show how the recipient's role, tone and
evidence change with the active context. Contexts are read from the database; nothing
about roles or contexts is hard-coded."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.compose import run_pipeline
from app.database.database import get_db
from app.database.models import ContextModel

router = APIRouter(prefix="/comparison", tags=["Comparison"])


@router.get("/compare")
def compare_across_contexts(command: str, db: Session = Depends(get_db)):
    if not command.strip():
        raise HTTPException(status_code=400, detail="command is required")
    results = []
    for ctx in db.query(ContextModel).order_by(ContextModel.id).all():
        try:
            out = run_pipeline(db, command, ctx.id)
        except HTTPException as err:
            results.append({"context_id": ctx.id, "context_label": ctx.name, "status": "skipped",
                            "reason": err.detail})
            continue
        rel = out["context_info"]["recipient_relationship"]
        results.append({
            "context_id": ctx.id, "context_label": ctx.name, "status": "ok",
            "sender_identity": {"user_name": ctx.user_name, "role": ctx.designation,
                                "organization": ctx.organization, "email": ctx.sender_email},
            "recipient_identity": {"name": rel["recipient_name"], "role_in_context": rel["role"],
                                   "formality": rel["formality_level"]},
            "selected_template": out["template_info"]["name"],
            "retrieved_evidence_count": len(out["context_info"]["retrieved_evidence"]),
            "generation_meta": out["generation_meta"],
            "generated_drafts": out["draft_variants"],
        })
    return {"input_command": command, "comparisons": results}
