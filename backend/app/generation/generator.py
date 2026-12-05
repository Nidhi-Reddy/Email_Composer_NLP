"""Controlled draft generation.

Selection (settings.GENERATOR):
  auto          Gemini if GEMINI_API_KEY, else an OpenAI-compatible endpoint if
                OPENAI_BASE_URL, else the TEMPLATE BASELINE (clearly labelled).
  gemini | openai_compat | template   force one backend.

If an LLM backend is configured and fails after retries, GenerationError is
raised. There is NO silent fall-back to the template generator.
"""
from __future__ import annotations

import json
import logging
import random
import re
import time
from dataclasses import dataclass
from typing import Callable, Optional

from app.config import settings
from app.generation.prompt_builder import VARIANTS, build_controlled_prompt
from app.generation.providers import GeminiProvider, LLMProvider, OpenAICompatProvider, ProviderError
from app.generation.template_baseline import generate_template_drafts

log = logging.getLogger(__name__)


class GenerationError(RuntimeError):
    pass


def parse_and_validate(text: str, allowed_citation_ids: set) -> list:
    """Strictly validate an LLM response; raise ValueError on any deviation."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.I)
    try:
        data = json.loads(t)
    except json.JSONDecodeError as err:
        raise ValueError(f"response is not valid JSON: {err}") from err
    drafts = data.get("drafts") if isinstance(data, dict) else None
    if not isinstance(drafts, list) or len(drafts) != 3:
        raise ValueError("response must contain a 'drafts' list of exactly 3 items")
    by_variant = {}
    for d in drafts:
        if not isinstance(d, dict):
            raise ValueError("draft is not an object")
        variant = d.get("variant")
        if variant not in VARIANTS or variant in by_variant:
            raise ValueError(f"unexpected or duplicate variant {variant!r}")
        for key in ("subject", "body"):
            if not isinstance(d.get(key), str) or not d[key].strip():
                raise ValueError(f"{variant}: '{key}' must be a non-empty string")
        used = d.get("evidence_ids_used", [])
        if not isinstance(used, list) or any(not isinstance(u, str) for u in used):
            raise ValueError(f"{variant}: 'evidence_ids_used' must be a list of strings")
        bad = [u for u in used if u not in allowed_citation_ids]
        if bad:
            raise ValueError(f"{variant}: cites unknown evidence ids {bad}")
        by_variant[variant] = {"variant": variant, "subject": d["subject"].strip(), "body": d["body"].strip(),
                               "evidence_ids_used": used}
    return [by_variant[v] for v in VARIANTS]


@dataclass
class GenerationResult:
    drafts: list
    kind: str                 # llm | template_baseline
    source: str               # human-readable label
    provider: str
    model: str
    temperature: Optional[float]
    seed: Optional[int]
    attempts: int
    latency_ms: int
    is_mock: bool

    def meta(self) -> dict:
        return {"kind": self.kind, "source": self.source, "provider": self.provider, "model": self.model,
                "temperature": self.temperature, "seed": self.seed, "attempts": self.attempts,
                "latency_ms": self.latency_ms, "is_mock": self.is_mock}


def build_provider(cfg=settings) -> Optional[LLMProvider]:
    mode = cfg.GENERATOR
    if mode not in ("auto", "gemini", "openai_compat", "template"):
        raise GenerationError(f"unknown GENERATOR={mode!r}")
    if mode == "template":
        return None
    if mode in ("auto", "gemini") and cfg.has_gemini_key():
        return GeminiProvider(cfg.GEMINI_API_KEY, cfg.GEMINI_MODEL)
    if mode in ("auto", "openai_compat") and cfg.OPENAI_BASE_URL:
        return OpenAICompatProvider(cfg.OPENAI_BASE_URL, cfg.OPENAI_MODEL, cfg.OPENAI_API_KEY)
    if mode != "auto":
        raise GenerationError(f"GENERATOR={mode} is selected but its credentials/endpoint are not configured")
    return None


def generate_email_drafts(command: str, nlp_analysis: dict, context_info: dict, factual_core: dict,
                          template_info: dict, *, provider: Optional[LLMProvider] = None, cfg=settings,
                          sleep: Callable[[float], None] = time.sleep) -> GenerationResult:
    provider = provider if provider is not None else build_provider(cfg)
    t0 = time.perf_counter()

    if provider is None:
        drafts = generate_template_drafts(factual_core, nlp_analysis, context_info)
        return GenerationResult(drafts, "template_baseline", "Template baseline (not an LLM)", "template",
                                "hand-written templates", None, None, 1,
                                int((time.perf_counter() - t0) * 1000), True)

    prompt = build_controlled_prompt(command, nlp_analysis, context_info, factual_core, template_info)
    allowed = {x["citation_id"] for x in factual_core.get("evidence_excerpts", [])}
    last_err: Optional[Exception] = None
    for attempt in range(1, cfg.GEN_MAX_ATTEMPTS + 1):
        try:
            raw = provider.complete_json(prompt, temperature=cfg.GEN_TEMPERATURE, seed=cfg.GEN_SEED,
                                         timeout=cfg.GEN_TIMEOUT_S)
            drafts = parse_and_validate(raw, allowed)
            return GenerationResult(drafts, "llm", f"{provider.name} / {provider.model}", provider.name,
                                    provider.model, cfg.GEN_TEMPERATURE, cfg.GEN_SEED, attempt,
                                    int((time.perf_counter() - t0) * 1000), False)
        except (ProviderError, ValueError) as err:
            last_err = err
            log.warning("generation attempt %d/%d failed: %s", attempt, cfg.GEN_MAX_ATTEMPTS, err)
            if attempt < cfg.GEN_MAX_ATTEMPTS:
                sleep(min(cfg.GEN_BACKOFF_S * (2 ** (attempt - 1)), 30.0) * (0.75 + random.random() * 0.5))
    raise GenerationError(f"{provider.name}/{provider.model} failed after {cfg.GEN_MAX_ATTEMPTS} attempts: {last_err}")
