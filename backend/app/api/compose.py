import json
import logging
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.context.retriever import get_default_registry_with_dense, ranking_config
from app.database.database import get_db
from app.database.models import CompositionHistoryModel, TemplateModel
from app.database.repository import ContextNotFound, ScopedRepository
from app.generation.facts import FactualCoreError
from app.generation.generator import GenerationError
from app.nlp.llm_analyzer import AnalyzerError
from app.pipeline import RecipientError, compose
from app.templates.selector import NoTemplateError
from app.verification.verifier import repair_draft, verify_draft_variant
from app.verification.nli import NLIBackend

log = logging.getLogger(__name__)
router = APIRouter(prefix="/compose", tags=["Compose"])

_nli: Optional[NLIBackend] = None


def get_nli() -> Optional[NLIBackend]:
    global _nli
    if settings.NLI_MODEL and _nli is None:
        from app.verification.nli import HFNLIBackend
        _nli = HFNLIBackend(settings.NLI_MODEL)
    return _nli


class ComposeRequestSchema(BaseModel):
    command: str
    active_context_id: str                       # required: there is no implicit default context
    recipient_override: Optional[str] = None
    recipient_email: Optional[str] = None        # pick an exact contact after an ambiguity prompt
    tone_override: Optional[str] = None
    template_override_id: Optional[str] = None


class RepairRequestSchema(BaseModel):
    draft: dict
    factual_core: dict
    template_info: dict = Field(default_factory=dict)
    sentence: Optional[str] = None               # remove just this sentence; omit to remove all flagged ones


def load_templates(db: Session) -> list:
    return [{"id": t.id, "name": t.name, "scenario": t.scenario, "intent": t.intent,
             "required_slots": t.required_slots, "optional_slots": t.optional_slots,
             "supported_tones": t.supported_tones, "context_compatibility": t.context_compatibility,
             "structure": t.structure} for t in db.query(TemplateModel).all()]


def run_pipeline(db: Session, command: str, context_id: str, **kw) -> dict:
    """Shared by /compose and /comparison. Maps domain errors to HTTP errors."""
    try:
        data = ScopedRepository(db, context_id).load()
    except ContextNotFound:
        raise HTTPException(status_code=404, detail=f"Context '{context_id}' not found")
    try:
        return compose(command, data, load_templates(db), registry=get_default_registry_with_dense(),
                       ranking_cfg=ranking_config(), nli=get_nli(), **kw)
    except RecipientError as err:
        status = 409 if err.code == "ambiguous_recipient" else 422
        raise HTTPException(status_code=status, detail={"code": err.code, "message": err.message,
                                                        "candidates": err.candidates})
    except FactualCoreError as err:
        raise HTTPException(status_code=422, detail={"code": "incomplete_context", "message": str(err)})
    except (GenerationError, AnalyzerError) as err:
        log.error("generation/analysis failure: %s", err)
        raise HTTPException(status_code=502, detail={"code": "llm_failure", "message": str(err)})
    except NoTemplateError as err:
        raise HTTPException(status_code=500, detail={"code": "no_templates", "message": str(err)})
    except ValueError as err:
        raise HTTPException(status_code=400, detail={"code": "bad_request", "message": str(err)})


@router.post("")
def execute_composition_pipeline(payload: ComposeRequestSchema, db: Session = Depends(get_db)):
    if not payload.command or not payload.command.strip():
        raise HTTPException(status_code=400, detail="Command cannot be empty.")

    out = run_pipeline(db, payload.command, payload.active_context_id,
                       recipient_override=payload.recipient_override, recipient_email=payload.recipient_email,
                       tone_override=payload.tone_override, template_override_id=payload.template_override_id)

    comp_id = f"comp_{uuid.uuid4().hex[:8]}"
    core = out["factual_core"]
    stored_core = {k: v for k, v in core.items() if k not in ("evidence_excerpts", "allowed_facts")}
    stored_core["facts"] = [f for f in core["facts"] if f["kind"] != "evidence"]     # no email text kept
    db.add(CompositionHistoryModel(
        id=comp_id, context_id=payload.active_context_id, command=payload.command,
        recipient=out["nlp_analysis"]["recipient"], intent=out["nlp_analysis"]["intent"],
        selected_template_id=out["template_info"]["template_id"], selected_template_name=out["template_info"]["name"],
        factual_core_json=json.dumps(stored_core),
        drafts_json=json.dumps([{k: v for k, v in d.items() if k != "verification"} for d in out["draft_variants"]]),
        verification_json=json.dumps([{"variant": d["variant"], "status": d["verification"]["verification_status"],
                                       "score": d["verification"]["overall_verification_score"]}
                                      for d in out["draft_variants"]]),
        evidence_json=json.dumps([{"email_id": e["email_id"], "subject": e["subject"], "score": e["overall_score"]}
                                  for e in out["context_info"]["retrieved_evidence"]]),
        generation_json=json.dumps(out["generation_meta"]),
        created_at=datetime.utcnow()))
    db.commit()

    lat = out["stage_latency_ms"]
    steps = [("NLP Interpretation", "nlp"), ("Recipient & Role Resolution", "recipient_resolution"),
             ("Scoped Retrieval + Multi-Signal Ranking", "retrieval_and_ranking"),
             ("Template Selection", "template_selection"), ("Typed Fact Set", "fact_construction"),
             ("Draft Generation", "generation"), ("Claim Verification", "verification")]
    return {
        "composition_id": comp_id, **out,
        "pipeline_steps": [{"step": i, "name": n, "status": "COMPLETED", "latency_ms": lat.get(k)}
                           for i, (n, k) in enumerate(steps, 1)],
    }


@router.post("/repair")
def repair_sentence(payload: RepairRequestSchema):
    """Remove flagged (or one chosen) sentence(s) from a draft and re-verify it against the
    fact set that came with the composition."""
    draft = payload.draft
    if not isinstance(draft.get("body"), str):
        raise HTTPException(status_code=400, detail="draft.body is required")
    try:
        before = verify_draft_variant(draft, payload.factual_core, [], payload.template_info, nli=get_nli())
    except (KeyError, ValueError) as err:
        raise HTTPException(status_code=400, detail=f"invalid factual_core: {err}")
    if payload.sentence:
        for c in before["claims"]:
            if c["text"] != payload.sentence:
                c["label"] = "non_factual"           # only the requested sentence is eligible for removal
    repaired = repair_draft(draft, before)
    after = verify_draft_variant(repaired, payload.factual_core, [], payload.template_info, nli=get_nli())
    return {**repaired, "verification": after}
