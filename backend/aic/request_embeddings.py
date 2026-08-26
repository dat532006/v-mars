"""Request-local reuse of exact duplicate text embeddings.

One Search-V2-enabled route request runs the legacy baseline arms *and* the
supplemental Phase 2B sidecar. Profiling of the locked 25-query workload found
that 22 of the sidecar's 93 so400m text encodes, and 3 of its 41 CLIP encodes,
were byte-for-byte repeats of work the legacy route had already done **inside
the same request**. Encoding the same string through the same tower twice is
pure waste, so the second one may consume the vector the first produced.

Scope is the hard part of this optimization, and it is deliberately narrow:

* the cache lives for exactly one route request and is then dropped
  (``CACHE_SCOPE=ONE_ROUTE_REQUEST_ONLY``);
* there is no process-wide cache and no reuse between two operator searches, so
  a repeated benchmark query gets no warm-start advantage a novel contest query
  would not also get;
* only the *physical* embedding is reused. Every logical retrieval still runs
  its own channel invocation, admission, accounting, vector search, top-K
  construction and provenance -- reuse changes how a vector is obtained, never
  how much Search V2 work happens or how it is counted;
* a key matches only when the encoder instance, its recorded identity, the
  chunking mode and the exact input text are all identical. Fuzzy matching,
  normalized-text equality and cross-language equivalence are all excluded, so
  two queries with duplicate text (q8/q14) may share a vector value while
  remaining entirely separate logical query identities.

Failed encodes never populate the cache, and stored vectors are handed out as
fresh writable copies so no two logical retrievals can ever alias one array.
"""

from __future__ import annotations

import hashlib
import threading
from collections import Counter
from typing import Any

import numpy as np

#: Documented, machine-checkable scope of this cache.
CACHE_SCOPE = "ONE_ROUTE_REQUEST_ONLY"


def encoder_identity(encoder: Any) -> tuple[Any, ...]:
    """Value identity of the tower that will produce a vector.

    ``id(encoder)`` alone would be exact but fragile to read; these recorded
    fields say *why* two encodes are the same physical model input. Model
    revision/snapshot identity is not part of the tuple because it cannot change
    inside one request: a live encoder holds one loaded set of weights, and the
    cache never outlives the request that observed it.
    """

    return (
        f"{type(encoder).__module__}.{type(encoder).__qualname__}",
        str(getattr(encoder, "embed_space", "")),
        str(getattr(encoder, "model_name", "")),
        str(getattr(encoder, "pretrained", "")),
        str(getattr(encoder, "device", "")),
        getattr(encoder, "max_content_tokens", None),
        bool(getattr(encoder, "handles_vietnamese", False)),
    )


def _frozen(vector: np.ndarray) -> np.ndarray:
    """Store an immutable master copy so a reused vector can never be mutated."""

    master = np.array(vector, copy=True)
    master.setflags(write=False)
    return master


def _thawed(master: np.ndarray) -> np.ndarray:
    """Hand back a fresh writable array, exactly like a fresh encode would."""

    return np.array(master, copy=True)


class RequestEmbeddingCache:
    """Exact-input text-embedding reuse within a single route request."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: dict[tuple[Any, ...], tuple[Any, Any]] = {}
        self.hits = 0
        self.misses = 0
        self.hits_by_space: Counter[str] = Counter()
        self.misses_by_space: Counter[str] = Counter()

    @staticmethod
    def key(encoder: Any, vector_text: str, *, mode: str) -> tuple[Any, ...]:
        """The minimum complete identity of one physical encoder input.

        ``id(encoder)`` pins the exact loaded instance; the identity tuple states
        which tower, tokenizer budget and embedding space that instance is; the
        chunking mode decides the chunk boundaries the tokenizer will produce;
        and the exact decoded text is carried verbatim rather than as a digest,
        so no two different inputs can ever share a key.
        """

        return (id(encoder), encoder_identity(encoder), str(mode), vector_text)

    @staticmethod
    def text_sha256(vector_text: str) -> str:
        """Exact UTF-8 digest of an encoder input, for diagnostics only."""

        return hashlib.sha256(vector_text.encode("utf-8")).hexdigest()

    def encode_chunked_query(
        self,
        encoder: Any,
        vector_text: str,
        *,
        mode: str,
        encode: Any,
    ) -> Any:
        """Encode ``vector_text``, or reuse the identical vector already produced.

        ``encode`` is the ordinary ``service.encode_chunked_query``, injected so
        this module stays below the service layer and so a test can count actual
        forward passes. Deliberately passive: it runs on the normal encode path
        inside the normal channel invocation, so no model work is hoisted outside
        native admission and the K=4 timeout contract is untouched.
        """

        cache_key = self.key(encoder, vector_text, mode=mode)
        space = str(getattr(encoder, "embed_space", ""))
        with self._lock:
            entry = self._entries.get(cache_key)
        if entry is not None:
            with self._lock:
                self.hits += 1
                self.hits_by_space[space] += 1
            return self._reuse(entry)

        # A failed or partial encode must leave the cache untouched: only a
        # value this call actually produced is ever stored.
        vectors = encode(encoder, vector_text, mode=mode)
        stored = self._freeze(vectors)
        with self._lock:
            self.misses += 1
            self.misses_by_space[space] += 1
            if stored is not None:
                # Keep a strong reference to the encoder alongside the vector so
                # the ``id()`` in the key can never be recycled underneath it.
                self._entries.setdefault(cache_key, (encoder, stored))
        return vectors

    @staticmethod
    def _freeze(vectors: Any) -> Any:
        if isinstance(vectors, np.ndarray):
            return _frozen(vectors)
        if (
            isinstance(vectors, list)
            and vectors
            and all(isinstance(vector, np.ndarray) for vector in vectors)
        ):
            return tuple(_frozen(vector) for vector in vectors)
        # Anything else is not a recognized immutable physical embedding.
        return None

    @staticmethod
    def _reuse(entry: tuple[Any, Any]) -> Any:
        _encoder, stored = entry
        if isinstance(stored, np.ndarray):
            return _thawed(stored)
        return [_thawed(vector) for vector in stored]

    @property
    def entry_count(self) -> int:
        with self._lock:
            return len(self._entries)

    def diagnostics(self) -> dict[str, Any]:
        """Physical-encode accounting, kept strictly separate from logical usage."""

        with self._lock:
            return {
                "cache_scope": CACHE_SCOPE,
                "request_local_embedding_cache_hit_count": self.hits,
                "request_local_embedding_cache_miss_count": self.misses,
                "physical_encoder_forward_count": self.misses,
                "hits_by_embed_space": dict(self.hits_by_space),
                "misses_by_embed_space": dict(self.misses_by_space),
            }
