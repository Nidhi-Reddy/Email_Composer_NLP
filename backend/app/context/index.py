"""Per-context hybrid retrieval index.

Design points (see the review, section B2):
  * An index belongs to exactly ONE context. Building it from rows of another
    context raises ScopeViolation, so cross-context reads are impossible by
    construction rather than filtered after similarities are computed.
  * Indexes are immutable once built and cached by context id in an
    IndexRegistry that is safe for concurrent requests.
  * Candidates are produced by BM25 + TF-IDF cosine (+ an optional dense
    sentence-embedding ranker) and fused with reciprocal rank fusion.
  * Documents with no evidence of relevance (zero lexical score, and below the
    dense threshold) are never returned. There is no padding with constant
    similarity values.
"""
from __future__ import annotations

import hashlib
import logging
import math
import threading
from dataclasses import dataclass, field
from typing import Optional, Protocol, Sequence

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.records import EmailRecord, ScopeViolation
from app.core.text import tokenize

log = logging.getLogger(__name__)

RRF_K = 60


class DenseEncoder(Protocol):
    def encode(self, texts: Sequence[str]) -> np.ndarray:  # L2-normalised rows
        ...


class SentenceTransformerEncoder:
    """Optional dense ranker. Requires `sentence-transformers`; if it is
    configured but not installed we fail loudly instead of silently degrading."""

    def __init__(self, model_name: str):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as err:  # pragma: no cover - depends on environment
            raise RuntimeError(
                "EMBEDDING_MODEL is set but the 'sentence-transformers' package is not installed") from err
        self.model_name = model_name
        self._model = SentenceTransformer(model_name)

    def encode(self, texts):  # pragma: no cover - depends on environment
        return np.asarray(self._model.encode(list(texts), normalize_embeddings=True))


class BM25:
    def __init__(self, docs_tokens: list, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.n = len(docs_tokens)
        self.doc_len = np.array([len(d) for d in docs_tokens], dtype=float)
        self.avgdl = float(self.doc_len.mean()) if self.n and self.doc_len.sum() else 1.0
        self.tf = []
        df: dict = {}
        for d in docs_tokens:
            counts: dict = {}
            for t in d:
                counts[t] = counts.get(t, 0) + 1
            self.tf.append(counts)
            for t in counts:
                df[t] = df.get(t, 0) + 1
        self.idf = {t: math.log(1.0 + (self.n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query_tokens: list) -> np.ndarray:
        out = np.zeros(self.n)
        for t in set(query_tokens):
            idf = self.idf.get(t)
            if idf is None:
                continue
            for i, counts in enumerate(self.tf):
                f = counts.get(t)
                if f:
                    denom = f + self.k1 * (1 - self.b + self.b * self.doc_len[i] / self.avgdl)
                    out[i] += idf * f * (self.k1 + 1) / denom
        return out


@dataclass
class Hit:
    email: EmailRecord
    rrf: float                      # normalised to (0, 1]
    semantic: float                 # mean of per-ranker normalised scores, in [0, 1]
    components: dict = field(default_factory=dict)


class _HybridIndex:
    """Index construction and search. Not scope-checked: use ScopedIndex in the
    product. The unscoped subclass exists only for evaluation baselines."""

    def __init__(self, context_id: str, emails: Sequence[EmailRecord],
                 dense: Optional[DenseEncoder] = None, dense_min: float = 0.30):
        self.context_id = context_id
        self.emails = list(emails)
        self.dense = dense
        self.dense_min = dense_min
        self._doc_tokens = [tokenize(e.text + " " + e.intent) for e in self.emails]
        self._bm25 = BM25(self._doc_tokens) if self.emails else None
        self._tfidf = None
        self._matrix = None
        if self.emails:
            try:
                self._tfidf = TfidfVectorizer(tokenizer=tokenize, lowercase=False, token_pattern=None)
                self._matrix = self._tfidf.fit_transform([e.text + " " + e.intent for e in self.emails])
            except ValueError:
                # Every document tokenised to nothing (e.g. only stop words)
                self._tfidf, self._matrix = None, None
        self._dense_matrix = dense.encode([e.text for e in self.emails]) if (dense and self.emails) else None
        self.fingerprint = fingerprint(self.emails)

    def __len__(self):
        return len(self.emails)

    def search(self, query: str, top_n: int = 20, rankers: Optional[Sequence[str]] = None) -> list:
        if not self.emails:
            return []
        q_tokens = tokenize(query)
        n = len(self.emails)
        rankings: dict = {}
        raw: dict = {}

        if self._bm25 is not None and q_tokens:
            s = self._bm25.scores(q_tokens)
            raw["bm25"] = s
        if self._tfidf is not None and q_tokens:
            qv = self._tfidf.transform([query])
            raw["tfidf"] = np.asarray((self._matrix @ qv.T).todense()).ravel()
        if self.dense is not None and self._dense_matrix is not None:
            qd = self.dense.encode([query])[0]
            raw["dense"] = self._dense_matrix @ qd

        if rankers is not None:
            raw = {k: v for k, v in raw.items() if k in rankers}
        for name, s in raw.items():
            floor = self.dense_min if name == "dense" else 0.0
            idx = [i for i in np.argsort(-s) if s[i] > floor]
            if idx:
                rankings[name] = {int(i): r + 1 for r, i in enumerate(idx)}

        if not rankings:
            return []

        n_rankers = len(rankings)
        max_rrf = n_rankers / (RRF_K + 1)
        fused: dict = {}
        for name, ranks in rankings.items():
            for i, r in ranks.items():
                fused[i] = fused.get(i, 0.0) + 1.0 / (RRF_K + r)

        norm_max = {name: float(raw[name].max()) for name in rankings}
        hits = []
        for i, score in fused.items():
            comps = {}
            sem_parts = []
            for name in rankings:
                v = float(raw[name][i])
                comps[name] = v
                if name == "bm25":
                    sem_parts.append(v / norm_max[name] if norm_max[name] > 0 else 0.0)
                else:
                    sem_parts.append(min(1.0, max(0.0, v)))
            hits.append(Hit(self.emails[i], rrf=score / max_rrf,
                            semantic=float(np.mean(sem_parts)), components=comps))
        hits.sort(key=lambda h: (-h.rrf, h.email.id))
        return hits[:top_n]


class ScopedIndex(_HybridIndex):
    """An index that belongs to exactly one context."""

    def __init__(self, context_id: str, emails: Sequence[EmailRecord],
                 dense: Optional[DenseEncoder] = None, dense_min: float = 0.30):
        for e in emails:
            if e.context_id != context_id:
                raise ScopeViolation(
                    f"email {e.id!r} belongs to context {e.context_id!r}, cannot index under {context_id!r}")
        super().__init__(context_id, emails, dense, dense_min)


def fingerprint(emails: Sequence[EmailRecord]) -> str:
    h = hashlib.sha1()
    for e in sorted(emails, key=lambda x: x.id):
        h.update(f"{e.id}|{e.timestamp}|{len(e.body)}|{len(e.subject)}|{e.intent}\n".encode())
    return h.hexdigest()


class IndexRegistry:
    """Thread-safe cache of ScopedIndex objects keyed by context id.

    The cached index is rebuilt only when the context's emails change
    (detected by fingerprint). Because indexes are immutable after
    construction, concurrent searches need no lock; only build/replace is
    serialised, per registry.
    """

    def __init__(self, dense: Optional[DenseEncoder] = None, dense_min: float = 0.30):
        self._indexes: dict = {}
        self._lock = threading.RLock()
        self.dense = dense
        self.dense_min = dense_min
        self.builds = 0

    def get(self, context_id: str, emails: Sequence[EmailRecord]) -> ScopedIndex:
        fp = fingerprint(emails)
        with self._lock:
            idx = self._indexes.get(context_id)
            if idx is not None and idx.fingerprint == fp:
                return idx
            idx = ScopedIndex(context_id, emails, dense=self.dense, dense_min=self.dense_min)
            self._indexes[context_id] = idx
            self.builds += 1
            return idx

    def invalidate(self, context_id: Optional[str] = None):
        with self._lock:
            if context_id is None:
                self._indexes.clear()
            else:
                self._indexes.pop(context_id, None)
