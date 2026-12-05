"""Serves STORED experiment results only. Nothing here is computed from constants."""
import json

from fastapi import APIRouter, HTTPException

from app.config import settings

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])


def _latest_path():
    return settings.RESULTS_DIR / "latest.json"


@router.get("/results")
def get_results():
    p = _latest_path()
    if not p.exists():
        return {"available": False,
                "message": "No experiment has been run yet. Run `python -m app.evaluation.run` in backend/."}
    return {"available": True, **json.loads(p.read_text())}


@router.post("/run")
def run_experiments(seeds: int = 1, n_contexts: int = 6, emails_per_context: int = 120):
    if not 1 <= seeds <= 10 or not 2 <= n_contexts <= 12 or not 20 <= emails_per_context <= 500:
        raise HTTPException(status_code=400, detail="parameters out of range")
    from app.evaluation.run import run_all
    return {"available": True, **run_all(seeds=seeds, n_contexts=n_contexts, emails_per_context=emails_per_context)}
