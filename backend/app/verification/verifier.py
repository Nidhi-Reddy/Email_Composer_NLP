"""Post-generation verification.

Pipeline per draft:
  1. split into sentence-level claims (greeting / closing removed)
  2. structured checks - every money amount, percentage, date, weekday, time,
     identifier and number in the claim is compared with the typed fact set
     (which includes facts extracted from retrieved evidence). A value that
     disagrees with a fact of the same kind is a CONTRADICTION; a value with no
     source at all is UNSUPPORTED.
  3. unknown proper nouns (names / tools not present in any source) are UNSUPPORTED
  4. assertive sentences ("we agreed", "has been completed", "as discussed") must
     be covered by the premises: lexical coverage by default, or an NLI model
     (entailment / contradiction) when one is configured
  5. requests, questions, offers and courtesies carry no checkable assertion and
     are labelled NON_FACTUAL; they are excluded from the support rate

The reported score is the real supported / checkable ratio. It is never clamped.
If a draft has no checkable claims the score is None, not 100.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Optional, Sequence

from app.core.entities import Entity, extract_entities
from app.core.text import stem, tokenize
from app.generation.facts import Fact
from app.nlp.date_parser import WEEKDAYS, parse_deadline
from app.verification.claim_extractor import extract_claims_from_draft, split_draft
from app.verification.nli import NLIBackend

SUPPORTED, UNSUPPORTED, CONTRADICTED, NON_FACTUAL = "supported", "unsupported", "contradicted", "non_factual"

COVERAGE_THRESHOLD = 0.60      # share of a claim's content stems that must appear in the premises
NLI_THRESHOLD = 0.50

_ASSERTION_CUES = re.compile(
    r"\b(?:have|has|had)\s+(?:been\s+)?(?!been\b)\w+(?:ed|en)\b|\b(?:was|were|is|are)\s+(?:\w+\s+)?(?:completed|done|finished|approved|"
    r"confirmed|delivered|received|sent|fixed|resolved|signed|submitted|failed|passed)\b|\bagreed\b|\bdiscussed\b|"
    r"\bas (?:per|we|discussed|agreed|mentioned|promised)\b|\bearlier\b|\blast (?:week|month|time|call|meeting|friday|monday)\b|"
    r"\bpreviously\b|\balready\b|\bfollowing (?:up )?(?:on )?(?:our|your|the)\b|\bpromised\b|\bcommitted\b|\bapproved\b|"
    r"\bconfirmed\b|\breceived\b|\bcompleted\b|\bfinished\b|\bresolved\b|\bdelivered\b|\bwe(?:'ll|\u2019ll| will)\b|\bi(?:'ll|\u2019ll| will)\s+(?:send|share|provide|cover|handle|pay|arrange|take care)\b", re.I)
_DEADLINE_CUE = re.compile(r"\b(?:by|before|due|deadline|until|no later than|latest|end of)\b", re.I)
_CAP_WORD = re.compile(r"\b[A-Z][a-z]{2,}\b")
_COMMON_CAPS = {
    "january", "february", "march", "april", "june", "july", "august", "september", "october", "november",
    "december", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "today", "tomorrow",
    "urgent", "please", "thanks", "thank", "kindly", "regards", "best", "dear", "sincerely", "cheers", "hello",
}


class Premises:
    """Everything a draft is allowed to rely on, built from a factual core dict."""

    def __init__(self, core: dict, now: Optional[datetime] = None):
        self.now = now or datetime.now().astimezone()
        self.facts = [Fact.from_dict(f) for f in core.get("facts", [])]
        self.core = core
        texts = [f.span or f.value for f in self.facts]
        texts += [x.get("excerpt", "") for x in core.get("evidence_excerpts", [])]
        self.text = "\n".join(t for t in texts if t)
        ents = []
        for f in self.facts:
            ents.extend(f.entities)
        ents.extend(extract_entities(self.text, self.now))
        self.by_kind: dict = {}
        for e in ents:
            self.by_kind.setdefault(e.kind, []).append(e)
        self.stems = set(tokenize(self.text + " " + " ".join(f.sentence() for f in self.facts)))
        self.deadline_iso = (core.get("task_details") or {}).get("deadline_iso")
        self.deadline_weekday = None
        if self.deadline_iso:
            self.deadline_weekday = date.fromisoformat(self.deadline_iso).strftime("%A").lower()
        names = []
        for key in ("sender", "recipient"):
            names.append(str(core.get(key, {}).get("name", "")))
        names.append(str(core.get("sender", {}).get("organization", "")))
        names.append(str(core.get("sender", {}).get("role", "")))
        names.append(str(core.get("recipient", {}).get("role_in_context", "")))
        names.append((core.get("task_details") or {}).get("topic", ""))
        for x in core.get("evidence_excerpts", []):
            names += [str(x.get("sender", "")), str(x.get("recipient", "")), str(x.get("subject", ""))]
        self.name_tokens = {t for n in names for t in re.findall(r"[a-z]+", n.lower())}
        self.all_tokens = set(re.findall(r"[a-z]+", self.text.lower())) | self.name_tokens
        self.allowed_values = {k: {e.value for e in v} for k, v in self.by_kind.items()}
        rel = set()
        if self.deadline_iso:
            d = date.fromisoformat(self.deadline_iso)
            delta = (d - self.now.date()).days
            if delta == 0:
                rel |= {"today", "tonight"}
            elif delta == 1:
                rel.add("tomorrow")
        rel |= {e.value for e in self.by_kind.get("relative_date", [])}
        self.allowed_relative = rel
        self.allowed_weekdays = ({self.deadline_weekday} if self.deadline_weekday else set()) | {
            e.value for e in self.by_kind.get("weekday", [])} | {
            date.fromisoformat(v).strftime("%A").lower() for v in self.allowed_values.get("date", set())}


def _finding(kind, entity: Entity, label, reason, source=""):
    return {"entity_kind": kind, "text": entity.text, "value": entity.value, "label": label,
            "reason": reason, "source": source}


def check_entity(e: Entity, claim: str, P: Premises) -> Optional[dict]:
    """Return None if the entity is supported, else a finding dict."""
    k = e.kind
    has_deadline_cue = bool(_DEADLINE_CUE.search(claim)) and P.deadline_iso is not None

    if k == "money":
        allowed = {(x.value, x.extra) for x in P.by_kind.get("money", [])}
        if (e.value, e.extra) in allowed:
            return None
        same_cur = [x for x in P.by_kind.get("money", []) if x.extra == e.extra]
        if same_cur:
            return _finding(k, e, CONTRADICTED, f"amount {e.text} differs from sourced amount {same_cur[0].text}", same_cur[0].text)
        return _finding(k, e, UNSUPPORTED, f"amount {e.text} appears in no source")
    if k == "percent":
        allowed = P.allowed_values.get("percent", set())
        if e.value in allowed:
            return None
        if allowed:
            return _finding(k, e, CONTRADICTED, f"{e.text} differs from sourced percentage {sorted(allowed)[0]}%")
        return _finding(k, e, UNSUPPORTED, f"percentage {e.text} appears in no source")
    if k in ("date", "weekday", "relative_date"):
        if k == "date" and e.value in P.allowed_values.get("date", set()):
            return None
        if k == "weekday" and e.value in P.allowed_weekdays:
            return None
        if k == "relative_date" and e.value in P.allowed_relative:
            return None
        if has_deadline_cue:
            return _finding(k, e, CONTRADICTED, f"date '{e.text}' conflicts with the deadline {P.deadline_iso}", P.deadline_iso)
        return _finding(k, e, UNSUPPORTED, f"date '{e.text}' appears in no source")
    if k == "time":
        allowed = P.allowed_values.get("time", set())
        if e.value in allowed:
            return None
        if allowed and has_deadline_cue:
            return _finding(k, e, CONTRADICTED, f"time {e.text} differs from sourced time {sorted(allowed)[0]}")
        return _finding(k, e, UNSUPPORTED, f"time {e.text} appears in no source")
    if k == "identifier":
        if e.value in P.allowed_values.get("identifier", set()):
            return None
        return _finding(k, e, UNSUPPORTED, f"identifier '{e.text}' appears in no source")
    if k == "number":
        nums = P.by_kind.get("number", [])
        if any(x.value == e.value for x in nums):
            return None
        same_unit = [x for x in nums if e.extra and x.extra == e.extra]
        if same_unit:
            return _finding(k, e, CONTRADICTED, f"{e.text} {e.extra} differs from sourced {same_unit[0].value} {same_unit[0].extra}", same_unit[0].text)
        return _finding(k, e, UNSUPPORTED, f"number {e.text} appears in no source")
    return None


def unknown_proper_nouns(sentence: str, P: Premises) -> list:
    out = []
    first = re.search(r"[A-Za-z]", sentence)
    first_start = first.start() if first else -1
    for m in _CAP_WORD.finditer(sentence):
        w = m.group(0)
        lw = w.lower()
        if m.start() == first_start:
            continue                            # sentence-initial word: indistinguishable from ordinary capitalisation
        if lw in _COMMON_CAPS or lw in P.all_tokens or stem(lw) in P.stems:
            continue
        out.append(w)
    return out


def _coverage(claim: str, P: Premises) -> float:
    toks = set(tokenize(claim))
    if not toks:
        return 1.0
    return len(toks & P.stems) / len(toks)


def verify_claim(claim: str, P: Premises, nli: Optional[NLIBackend] = None, *, check_names: bool = True) -> dict:
    ents = extract_entities(claim, P.now)
    findings = []
    for e in ents:
        f = check_entity(e, claim, P)
        if f:
            findings.append(f)
    for w in (unknown_proper_nouns(claim, P) if check_names else []):
        findings.append({"entity_kind": "proper_noun", "text": w, "value": w.lower(), "label": UNSUPPORTED,
                         "reason": f"'{w}' appears in no source", "source": ""})

    assertive = bool(_ASSERTION_CUES.search(claim))
    nli_out = None
    if nli is not None and (assertive or ents):
        premise = "\n".join(f.sentence() for f in P.facts)[:4000]
        nli_out = nli.predict(premise, claim)
    label, reasons = NON_FACTUAL, []

    if any(f["label"] == CONTRADICTED for f in findings):
        label = CONTRADICTED
    elif findings:
        label = UNSUPPORTED
    elif nli_out is not None and nli_out.get("contradiction", 0) >= NLI_THRESHOLD:
        label = CONTRADICTED
        reasons.append(f"NLI contradiction p={nli_out['contradiction']:.2f}")
    elif assertive:
        if nli_out is not None:
            if nli_out.get("entailment", 0) >= NLI_THRESHOLD:
                label = SUPPORTED
                reasons.append(f"NLI entailment p={nli_out['entailment']:.2f}")
            else:
                label = UNSUPPORTED
                reasons.append(f"assertion not entailed by sources (NLI entailment p={nli_out.get('entailment', 0):.2f})")
        else:
            cov = _coverage(claim, P)
            if cov >= COVERAGE_THRESHOLD:
                label = SUPPORTED
                reasons.append(f"lexical coverage {cov:.2f} >= {COVERAGE_THRESHOLD}")
            else:
                label = UNSUPPORTED
                reasons.append(f"assertion with lexical coverage {cov:.2f} < {COVERAGE_THRESHOLD}; no source states it")
    elif ents:
        label = SUPPORTED
        reasons.append("all structured values match the fact set")

    reasons = [f["reason"] for f in findings] + reasons
    return {"text": claim, "label": label, "reasons": reasons, "findings": findings,
            "assertive": assertive, "entities": [e.as_dict() for e in ents], "nli": nli_out}


# ---------------------------------------------------------------- draft-level checks

_INTENT_CUES = {
    "follow-up request": r"follow|update|status|progress|check|touch base|circle back|where (?:things|we) stand",
    "status request": r"status|update|progress|where (?:things|we) stand|how (?:is|are)",
    "deadline reminder": r"deadline|due|remind|by ",
    "meeting request": r"meet|schedule|sync|call|availab|catch up|chat",
    "task assignment": r"please|complete|ensure|handle|take care|assign|need you|action",
    "information request": r"send|share|provide|details|information|report|let me know",
    "review request": r"review|feedback|thoughts|look (?:over|at)|comments",
    "client update": r"update|progress|status|inform|report",
    "appreciation": r"thank|appreciat|congratulat|great (?:job|work)",
}


def _greeting_name_ok(greeting: Optional[str], recipient: str) -> Optional[bool]:
    if not greeting:
        return False
    m = re.match(r"^\s*(?:hi|hello|hey|dear|good (?:morning|afternoon|evening))\s+(.*?)[,!:]?\s*$", greeting, re.I)
    if not m:
        return False
    named = {t for t in re.findall(r"[a-z]+", m.group(1).lower()) if t not in {"mr", "ms", "mrs", "dr", "prof"}}
    rec = set(re.findall(r"[a-z]+", recipient.lower()))
    return bool(named) and named <= rec


def _deadline_preserved(text: str, P: Premises) -> Optional[bool]:
    if not P.deadline_iso:
        return None
    for e in extract_entities(text, P.now):
        if e.kind == "date" and e.value == P.deadline_iso:
            return True
        if e.kind == "weekday" and e.value == P.deadline_weekday:
            return True
        if e.kind == "relative_date" and e.value in P.allowed_relative:
            return True
    return False


def _template_checks(structure: str, parts: dict, text: str, core: dict, P: Premises) -> dict:
    results, unchecked = {}, []
    for line in (structure or "").splitlines():
        low = line.lower()
        if "greeting" in low:
            results["greeting present"] = bool(parts["greeting"])
        elif "sign-off" in low or "signoff" in low or "closing" in low:
            name = core["sender"]["name"].split()[0].lower()
            results["sign-off names the sender"] = bool(parts["closing"]) and any(name in l.lower() for l in parts["closing"])
        elif "deadline" in low or "timeframe" in low:
            r = _deadline_preserved(text, P)
            if r is not None:
                results["deadline stated"] = r
        elif "assist" in low or "support" in low or "blocker" in low:
            results["offers help / asks about blockers"] = bool(re.search(r"help|assist|support|blocker|let me know|reach out|questions", text, re.I))
        elif line.strip():
            unchecked.append(line.strip())
    return {"results": results, "unchecked_elements": unchecked,
            "compliant": all(results.values()) if results else None}


def verify_draft_variant(draft: dict, factual_core: dict, evidence_list: Sequence[dict] = (),
                         template_info: Optional[dict] = None, *, nli: Optional[NLIBackend] = None,
                         now: Optional[datetime] = None) -> dict:
    P = Premises(factual_core, now)
    body = draft.get("body", "") or ""
    subject = draft.get("subject", "") or ""
    parts = split_draft(body)
    claims = extract_claims_from_draft(body)
    # the subject is also checked, as a claim, because it can carry wrong dates/amounts
    subj_claims = [subject] if subject.strip() else []
    results = [verify_claim(c, P, nli, check_names=False) | {"where": "subject"} for c in subj_claims]
    results += [verify_claim(c, P, nli) | {"where": "body"} for c in claims]

    recipient_name = factual_core["recipient"]["name"]
    if parts["greeting"] and _greeting_name_ok(parts["greeting"], recipient_name) is False:
        reason = f"greeting '{parts['greeting']}' does not address the recipient '{recipient_name}'"
        results.insert(0, {"text": parts["greeting"], "label": CONTRADICTED, "reasons": [reason], "where": "greeting",
                           "findings": [{"entity_kind": "name", "text": parts["greeting"], "value": "",
                                         "label": CONTRADICTED, "reason": reason, "source": recipient_name}],
                           "assertive": False, "entities": [], "nli": None})
    counts = {SUPPORTED: 0, UNSUPPORTED: 0, CONTRADICTED: 0, NON_FACTUAL: 0}
    for r in results:
        counts[r["label"]] += 1
    checkable = counts[SUPPORTED] + counts[UNSUPPORTED] + counts[CONTRADICTED]
    score = round(100.0 * counts[SUPPORTED] / checkable, 1) if checkable else None

    if counts[CONTRADICTED]:
        status = "CONTRADICTION_DETECTED"
    elif counts[UNSUPPORTED]:
        status = "WARNING_UNSUPPORTED_CLAIMS"
    elif checkable:
        status = "VERIFIED_FACTUAL"
    else:
        status = "NO_CHECKABLE_CLAIMS"

    text_all = subject + "\n" + body
    intent = (factual_core.get("task_details", {}).get("intent") or "").lower()
    cue = _INTENT_CUES.get(intent)
    tmpl = _template_checks((template_info or {}).get("structure", ""), parts, text_all, factual_core, P)
    checks = {
        "intent_preserved": (bool(re.search(cue, text_all, re.I)) if cue else None),
        "recipient_correct": _greeting_name_ok(parts["greeting"], factual_core["recipient"]["name"]),
        "deadline_preserved": _deadline_preserved(text_all, P),
        "template_compliant": tmpl["compliant"],
        "no_contradictions": counts[CONTRADICTED] == 0,
    }
    badge = {"VERIFIED_FACTUAL": "Verified against fact set",
             "WARNING_UNSUPPORTED_CLAIMS": "Unsupported claims found",
             "CONTRADICTION_DETECTED": "Contradiction with sources",
             "NO_CHECKABLE_CLAIMS": "No checkable claims"}[status]
    return {
        "variant": draft.get("variant"),
        "verification_status": status,
        "overall_verification_score": score,
        "method": "structured-entity + " + (f"NLI ({nli.name})" if nli else "lexical-coverage") + " (no score clamping)",
        "checks": checks,
        "template_checks": tmpl,
        "metrics": {
            "evidence_support_rate_pct": score,
            "supported_claims_count": counts[SUPPORTED],
            "unsupported_claims_count": counts[UNSUPPORTED],
            "contradictions_count": counts[CONTRADICTED],
            "non_factual_sentences_count": counts[NON_FACTUAL],
            "total_claims_inspected": len(results),
        },
        "claims": results,
        "unsupported_claims": [r["text"] for r in results if r["label"] in (UNSUPPORTED, CONTRADICTED)],
        "badge": badge,
    }


def verify_all_drafts(drafts: list, factual_core: dict, evidence_list: Sequence[dict] = (),
                      template_info: Optional[dict] = None, *, nli: Optional[NLIBackend] = None,
                      now: Optional[datetime] = None) -> list:
    out = [{**d, "verification": verify_draft_variant(d, factual_core, evidence_list, template_info, nli=nli, now=now)}
           for d in drafts]
    return out


def variant_consistency(drafts: Sequence[dict], now: Optional[datetime] = None) -> dict:
    """Do all tone variants carry the same checkable values (dates, amounts, ...)?"""
    kinds = ("money", "percent", "date", "time", "identifier", "number")
    sets = []
    for d in drafts:
        ents = extract_entities((d.get("subject", "") + "\n" + d.get("body", "")), now)
        sets.append({(e.kind, e.value) for e in ents if e.kind in kinds})
    if not sets:
        return {"consistent": True, "differences": []}
    common = set.intersection(*sets)
    diffs = []
    for d, s in zip(drafts, sets):
        extra = sorted(s - common)
        if extra:
            diffs.append({"variant": d.get("variant"), "values_not_in_all_variants": [f"{k}:{v}" for k, v in extra]})
    return {"consistent": not diffs, "differences": diffs}


def repair_draft(draft: dict, verification: dict) -> dict:
    """Delete the sentences flagged unsupported/contradicted from the body."""
    body = draft.get("body", "")
    removed = []
    for c in verification.get("claims", []):
        if c["where"] == "body" and c["label"] in (UNSUPPORTED, CONTRADICTED) and c["text"] in body:
            body = body.replace(c["text"], "", 1)
            removed.append(c["text"])
    body = re.sub(r"[ \t]+\n", "\n", body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    body = re.sub(r"[ \t]{2,}", " ", body).strip("\n")
    return {**draft, "body": body, "repair": {"removed_sentences": removed}}
