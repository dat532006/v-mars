"""Verifier framework and specialized verifiers for Search V2.

Importing this package must stay pure and offline, exactly as the rest of
``backend.aic.search_v2`` does: no service, API, OCR, torch or numpy import may
appear anywhere beneath it.  A verifier reads the evidence handed to it in a
:class:`VerifierRequestV1` and nothing else, so anything it cannot reach through
that request -- a corpus, a detection store, a model -- is injected by the
caller rather than imported here.
"""

from __future__ import annotations

from backend.aic.search_v2.verifiers.count import (
    COUNT_LABEL_MAP_V1,
    COUNT_LABEL_MAP_VERSION,
    COUNT_VERIFIER_VERSION,
    CountVerifier,
)
from backend.aic.search_v2.verifiers.framework import (
    BONUS_VERIFIER_TYPE_ORDER,
    FRAMEWORK_VERSION,
    REQUEST_SKIP_NO_CLUE_IDENTITY,
    REQUEST_SKIP_REASON_ORDER,
    REQUEST_SKIP_REASONS,
    REQUEST_SKIP_VALIDATION_FAILED,
    RequestBuildOutcome,
    RequestBuildSkip,
    build_verifier_requests,
    build_verifier_requests_with_skips,
    prepare_bonus_verifier_requests,
)
from backend.aic.search_v2.verifiers.relation import (
    RELATION_VERIFIER_VERSION,
    SUPPORTED_RELATIONS,
    RelationVerifier,
    relation_holds,
)

__all__ = [
    "BONUS_VERIFIER_TYPE_ORDER",
    "COUNT_LABEL_MAP_V1",
    "COUNT_LABEL_MAP_VERSION",
    "COUNT_VERIFIER_VERSION",
    "CountVerifier",
    "FRAMEWORK_VERSION",
    "REQUEST_SKIP_NO_CLUE_IDENTITY",
    "REQUEST_SKIP_REASONS",
    "REQUEST_SKIP_REASON_ORDER",
    "REQUEST_SKIP_VALIDATION_FAILED",
    "RELATION_VERIFIER_VERSION",
    "RequestBuildOutcome",
    "RequestBuildSkip",
    "RelationVerifier",
    "SUPPORTED_RELATIONS",
    "build_verifier_requests",
    "build_verifier_requests_with_skips",
    "prepare_bonus_verifier_requests",
    "relation_holds",
]
