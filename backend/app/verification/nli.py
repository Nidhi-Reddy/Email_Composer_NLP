"""Optional NLI backend (entailment / neutral / contradiction).

`NLIBackend` is a tiny interface so the verifier logic can be tested with a
stub. `HFNLIBackend` wraps a Hugging Face sequence-classification NLI model and
needs `transformers` + `torch`; it is created only when NLI_MODEL is set, and a
missing dependency raises at start-up rather than silently disabling checks."""
from __future__ import annotations

from typing import Protocol


class NLIBackend(Protocol):
    name: str

    def predict(self, premise: str, hypothesis: str) -> dict:
        """Return probabilities {'entailment': p, 'neutral': p, 'contradiction': p}."""
        ...


class HFNLIBackend:  # pragma: no cover - needs optional heavy dependencies
    def __init__(self, model_name: str):
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
        except ImportError as err:
            raise RuntimeError("NLI_MODEL is set but 'transformers'/'torch' are not installed") from err
        self.name = model_name
        self._torch = torch
        self._tok = AutoTokenizer.from_pretrained(model_name)
        self._model = AutoModelForSequenceClassification.from_pretrained(model_name).eval()
        labels = {int(i): l.lower() for i, l in self._model.config.id2label.items()}
        self._labels = labels
        missing = {"entailment", "neutral", "contradiction"} - set(labels.values())
        if missing:
            raise RuntimeError(f"NLI model labels {sorted(labels.values())} lack {sorted(missing)}")

    def predict(self, premise: str, hypothesis: str) -> dict:
        enc = self._tok(premise, hypothesis, truncation=True, max_length=512, return_tensors="pt")
        with self._torch.no_grad():
            probs = self._torch.softmax(self._model(**enc).logits[0], dim=-1).tolist()
        return {self._labels[i]: float(p) for i, p in enumerate(probs)}
