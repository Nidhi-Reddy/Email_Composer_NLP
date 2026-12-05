"""Template selection.

score = 0.50 * intent_match + 0.30 * context_compatibility + 0.20 * slot_fit
All three terms are computed from the template and the analysis; the
confidence reported is that score (0-100), not a clamped number."""
from __future__ import annotations

import json
from typing import Sequence

W_INTENT, W_CONTEXT, W_SLOTS = 0.50, 0.30, 0.20


class NoTemplateError(RuntimeError):
    pass


def _loads(s, default):
    try:
        v = json.loads(s) if isinstance(s, str) else s
        return v if v is not None else default
    except (TypeError, ValueError):
        return default


def score_template(tpl: dict, nlp: dict, ctx_type: str) -> tuple:
    reasons = []
    ti, qi = tpl["intent"].lower(), (nlp.get("intent") or "").lower()
    if ti == qi:
        intent = 1.0
        reasons.append(f"exact intent match: {tpl['intent']}")
    elif ("follow" in ti or "status" in ti) and ("follow" in qi or "status" in qi):
        intent = 0.6
        reasons.append("compatible follow-up / status intent")
    else:
        intent = 0.0
    compat = _loads(tpl.get("context_compatibility"), [])
    ctx = 1.0 if ctx_type in compat else 0.0
    if ctx:
        reasons.append(f"compatible with {ctx_type} contexts")

    fillable = {"recipient": nlp.get("recipient") not in (None, "", "Unknown Recipient"),
                "action": bool(nlp.get("action")), "topic": bool(nlp.get("topic")),
                "deadline": bool(nlp.get("deadline_iso"))}
    required = _loads(tpl.get("required_slots"), [])
    optional = _loads(tpl.get("optional_slots"), [])
    needed = required or []
    slots = (sum(1 for s in needed if fillable.get(s, False)) / len(needed)) if needed else 1.0
    if nlp.get("deadline_iso") and "deadline" in optional + required:
        slots = min(1.0, slots + 0.1)
        reasons.append("template has a slot for the detected deadline")
    if needed:
        reasons.append(f"fills {sum(1 for s in needed if fillable.get(s, False))}/{len(needed)} required slots")
    return W_INTENT * intent + W_CONTEXT * ctx + W_SLOTS * slots, reasons


def select_template(templates: Sequence[dict], nlp: dict, context_info: dict) -> dict:
    if not templates:
        raise NoTemplateError("no templates are available")
    ctx_type = (context_info.get("active_context") or {}).get("type", "")
    scored = []
    for t in templates:
        s, r = score_template(t, nlp, ctx_type)
        scored.append((s, t["id"], t, r))
    scored.sort(key=lambda x: (-x[0], x[1]))
    best_score, _, best, reasons = scored[0]
    return {
        "template_id": best["id"], "name": best["name"], "scenario": best["scenario"], "intent": best["intent"],
        "confidence": round(best_score * 100, 1), "reasoning": reasons, "structure": best["structure"],
        "supported_tones": _loads(best.get("supported_tones"), []),
        "runner_up": ({"template_id": scored[1][2]["id"], "confidence": round(scored[1][0] * 100, 1)}
                      if len(scored) > 1 else None),
    }


def select_adaptive_template(db, nlp_analysis: dict, context_info: dict, evidence_list=None) -> dict:
    from app.database.models import TemplateModel
    rows = [{"id": t.id, "name": t.name, "scenario": t.scenario, "intent": t.intent,
             "required_slots": t.required_slots, "optional_slots": t.optional_slots,
             "supported_tones": t.supported_tones, "context_compatibility": t.context_compatibility,
             "structure": t.structure} for t in db.query(TemplateModel).all()]
    return select_template(rows, nlp_analysis, context_info)
