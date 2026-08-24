"""Pure Search V2 Query Plan Envelope v1.

Phase 1A deliberately stops at an exact raw-source envelope.  This module has
no caller in the production search path and uses only the Python standard
library.  Semantic clues, capability intents, retrieval, evidence and temporal
reasoning belong to later, independently approved phases.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

SCHEMA_VERSION = 1
SPAN_UNIT = "unicode_codepoint_v1"
STRUCTURER_VERSION = "raw-envelope-v1"
RAW_CLUE_ID = "raw-1"
RAW_CLUE_ORIGIN = "raw_source"

SEMANTIC_SCHEMA_VERSION = 2
SEMANTIC_STRUCTURE_VERSION = "lossless-semantic-v1"

COMPLETE = "complete"
FAILED = "failed"
PARTIAL = "partial"
RAW_ONLY = "raw_only"
QUERY_TYPES = frozenset({"kis", "qa", "trake"})

EMPTY_SOURCE = "EMPTY_SOURCE"
INVALID_QUERY_ID = "INVALID_QUERY_ID"
INVALID_QUERY_TYPE = "INVALID_QUERY_TYPE"
INVALID_SOURCE_SHA256 = "INVALID_SOURCE_SHA256"

INVALID_BASE_PLAN = "INVALID_BASE_PLAN"
EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED = "EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED"
AMBIGUOUS_TEMPORAL_LINK = "AMBIGUOUS_TEMPORAL_LINK"
UNSUPPORTED_NEGATION_SCOPE = "UNSUPPORTED_NEGATION_SCOPE"
UNRESOLVED_COREFERENCE = "UNRESOLVED_COREFERENCE"
UNSUPPORTED_SYMBOLIC_STRUCTURE = "UNSUPPORTED_SYMBOLIC_STRUCTURE"
HISTORICAL_PATTERN_NOT_AUTHORIZED = "HISTORICAL_PATTERN_NOT_AUTHORIZED"
NO_AUTHORIZED_SEGMENTATION = "NO_AUTHORIZED_SEGMENTATION"
UNSTRUCTURED_SUFFIX = "UNSTRUCTURED_SUFFIX"

V2_WARNING_ORDER = (
    INVALID_BASE_PLAN,
    EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED,
    AMBIGUOUS_TEMPORAL_LINK,
    UNSUPPORTED_NEGATION_SCOPE,
    UNRESOLVED_COREFERENCE,
    UNSUPPORTED_SYMBOLIC_STRUCTURE,
    HISTORICAL_PATTERN_NOT_AUTHORIZED,
    NO_AUTHORIZED_SEGMENTATION,
    UNSTRUCTURED_SUFFIX,
)
V2_WARNING_CODES = frozenset(V2_WARNING_ORDER)
ACTIVE_RUNTIME_WARNING_CODES = frozenset(
    {
        EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED,
        AMBIGUOUS_TEMPORAL_LINK,
        UNSUPPORTED_NEGATION_SCOPE,
        UNRESOLVED_COREFERENCE,
        UNSTRUCTURED_SUFFIX,
    }
)

_FAILURE_CODE_ORDER = (
    INVALID_QUERY_ID,
    INVALID_QUERY_TYPE,
    INVALID_SOURCE_SHA256,
    EMPTY_SOURCE,
)
_LOWER_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_WARNING_CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")

_CLUE_FIELDS = {
    "clue_id",
    "clue_text",
    "source_span",
    "excerpt_sha256",
    "required",
    "origin",
}
_PLAN_FIELDS = {
    "schema_version",
    "query_id",
    "query_type",
    "source_sha256",
    "source_text",
    "span_unit",
    "structurer_version",
    "status",
    "raw_only",
    "clues",
    "warnings",
    "canonical_digest",
}
_SEMANTIC_CONSTRAINT_FIELDS = {
    "constraint_id",
    "kind",
    "operator",
    "value_text",
    "source_span",
    "excerpt_sha256",
}
_SEMANTIC_CLUE_FIELDS = {
    "clue_id",
    "clue_text",
    "source_span",
    "excerpt_sha256",
    "required",
    "temporal_role",
    "constraints",
    "parser_confidence",
    "warnings",
}
_V2_PLAN_FIELDS = {
    "schema_version",
    "base_plan",
    "semantic_structure_version",
    "status",
    "raw_only",
    "semantic_clues",
    "warnings",
    "canonical_digest",
}

_TEMPORAL_OPERATORS = frozenset(
    {"start_marker", "end_marker", "after_marker", "next_marker", "last_marker"}
)
_CONSTRAINT_OPERATORS = {
    "temporal_marker": _TEMPORAL_OPERATORS,
    "quantity_marker": frozenset({"literal"}),
}
_TEMPORAL_ROLES = frozenset({"none", "context", "event"})


class QueryPlanValidationError(ValueError):
    """A manually constructed Query Plan Envelope violates the v1 contract."""


def _sha256_utf8(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_json_bytes(payload: Mapping[str, Any]) -> bytes:
    """Return deterministic compact UTF-8 JSON without ASCII escaping."""

    try:
        encoded = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise QueryPlanValidationError(f"payload is not canonical-JSON compatible: {exc}") from exc
    return encoded.encode("utf-8")


def canonical_payload_sha256(record: Mapping[str, Any]) -> str:
    """Hash every top-level field except ``canonical_digest``.

    The input mapping is copied; callers never lose or mutate the digest field.
    Unknown fields are intentionally retained in the hash and are rejected by
    the schema validator rather than being silently omitted.
    """

    payload = dict(record)
    payload.pop("canonical_digest", None)
    return hashlib.sha256(canonical_json_bytes(payload)).hexdigest()


@dataclass(frozen=True)
class QueryPlanClueV1:
    """The sole raw-source clue allowed by Phase 1A."""

    clue_id: str
    clue_text: str
    source_span: tuple[int, int]
    excerpt_sha256: str
    required: bool
    origin: str

    def to_record(self) -> dict[str, Any]:
        return {
            "clue_id": self.clue_id,
            "clue_text": self.clue_text,
            "source_span": list(self.source_span),
            "excerpt_sha256": self.excerpt_sha256,
            "required": self.required,
            "origin": self.origin,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> QueryPlanClueV1:
        fields = set(record)
        if fields != _CLUE_FIELDS:
            raise QueryPlanValidationError(
                f"clue fields mismatch: missing={sorted(_CLUE_FIELDS - fields)}, "
                f"extra={sorted(fields - _CLUE_FIELDS)}"
            )
        span = record["source_span"]
        if not isinstance(span, Sequence) or isinstance(span, (str, bytes)):
            raise QueryPlanValidationError("source_span must be a two-item sequence")
        return cls(
            clue_id=record["clue_id"],
            clue_text=record["clue_text"],
            source_span=tuple(span),  # type: ignore[arg-type]
            excerpt_sha256=record["excerpt_sha256"],
            required=record["required"],
            origin=record["origin"],
        )


@dataclass(frozen=True)
class QueryPlanEnvelopeV1:
    """Canonical raw-only Query Plan Envelope v1."""

    schema_version: int
    query_id: str
    query_type: str
    source_sha256: str
    source_text: str
    span_unit: str
    structurer_version: str
    status: str
    raw_only: bool
    clues: tuple[QueryPlanClueV1, ...]
    warnings: tuple[str, ...]
    canonical_digest: str

    def to_record(self, *, include_digest: bool = True) -> dict[str, Any]:
        record = {
            "schema_version": self.schema_version,
            "query_id": self.query_id,
            "query_type": self.query_type,
            "source_sha256": self.source_sha256,
            "source_text": self.source_text,
            "span_unit": self.span_unit,
            "structurer_version": self.structurer_version,
            "status": self.status,
            "raw_only": self.raw_only,
            "clues": [clue.to_record() for clue in self.clues],
            "warnings": list(self.warnings),
        }
        if include_digest:
            record["canonical_digest"] = self.canonical_digest
        return record

    def canonical_bytes(self, *, include_digest: bool = True) -> bytes:
        """Serialize the full record, or its digest input, canonically."""

        return canonical_json_bytes(self.to_record(include_digest=include_digest))

    def validate(self) -> None:
        validate_query_plan_envelope_v1(self)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> QueryPlanEnvelopeV1:
        """Load and validate an exact v1 record without normalizing it."""

        fields = set(record)
        if fields != _PLAN_FIELDS:
            raise QueryPlanValidationError(
                f"plan fields mismatch: missing={sorted(_PLAN_FIELDS - fields)}, "
                f"extra={sorted(fields - _PLAN_FIELDS)}"
            )
        raw_clues = record["clues"]
        if not isinstance(raw_clues, Sequence) or isinstance(raw_clues, (str, bytes)):
            raise QueryPlanValidationError("clues must be a sequence")
        clues: list[QueryPlanClueV1] = []
        for raw_clue in raw_clues:
            if isinstance(raw_clue, QueryPlanClueV1):
                clues.append(raw_clue)
            elif isinstance(raw_clue, Mapping):
                clues.append(QueryPlanClueV1.from_record(raw_clue))
            else:
                raise QueryPlanValidationError("each clue must be an object")
        raw_warnings = record["warnings"]
        if not isinstance(raw_warnings, Sequence) or isinstance(raw_warnings, (str, bytes)):
            raise QueryPlanValidationError("warnings must be a sequence")
        plan = cls(
            schema_version=record["schema_version"],
            query_id=record["query_id"],
            query_type=record["query_type"],
            source_sha256=record["source_sha256"],
            source_text=record["source_text"],
            span_unit=record["span_unit"],
            structurer_version=record["structurer_version"],
            status=record["status"],
            raw_only=record["raw_only"],
            clues=tuple(clues),
            warnings=tuple(raw_warnings),
            canonical_digest=record["canonical_digest"],
        )
        plan.validate()
        return plan


def _safe_string(value: object) -> str:
    """Keep valid strings exact and give non-strings a stable failed shape."""

    return value if isinstance(value, str) else ""


def _input_failure_codes(
    *, query_id: object, query_type: object, source_text: object, source_sha256: object
) -> tuple[str, ...]:
    failed: set[str] = set()
    if not isinstance(query_id, str) or not query_id.strip():
        failed.add(INVALID_QUERY_ID)
    if not isinstance(query_type, str) or query_type not in QUERY_TYPES:
        failed.add(INVALID_QUERY_TYPE)
    if not isinstance(source_sha256, str) or _LOWER_SHA256_RE.fullmatch(source_sha256) is None:
        failed.add(INVALID_SOURCE_SHA256)
    if not isinstance(source_text, str) or not source_text.strip():
        failed.add(EMPTY_SOURCE)
    return tuple(code for code in _FAILURE_CODE_ORDER if code in failed)


def build_query_plan_envelope_v1(
    *, query_id: object, query_type: object, source_text: object, source_sha256: object
) -> QueryPlanEnvelopeV1:
    """Build a complete raw envelope or an explicit failed/raw-only plan.

    Ordinary invalid values do not escape as exceptions.  The returned failed
    record carries stable codes and no clue; structural tampering is handled by
    the separate fail-loud validator.
    """

    warning_codes = _input_failure_codes(
        query_id=query_id,
        query_type=query_type,
        source_text=source_text,
        source_sha256=source_sha256,
    )
    exact_query_id = _safe_string(query_id)
    exact_query_type = _safe_string(query_type)
    exact_source_text = _safe_string(source_text)
    exact_source_sha256 = _safe_string(source_sha256)

    clues: tuple[QueryPlanClueV1, ...] = ()
    status = FAILED
    if not warning_codes:
        clues = (
            QueryPlanClueV1(
                clue_id=RAW_CLUE_ID,
                clue_text=exact_source_text,
                source_span=(0, len(exact_source_text)),
                excerpt_sha256=_sha256_utf8(exact_source_text),
                required=True,
                origin=RAW_CLUE_ORIGIN,
            ),
        )
        status = COMPLETE

    plan = QueryPlanEnvelopeV1(
        schema_version=SCHEMA_VERSION,
        query_id=exact_query_id,
        query_type=exact_query_type,
        source_sha256=exact_source_sha256,
        source_text=exact_source_text,
        span_unit=SPAN_UNIT,
        structurer_version=STRUCTURER_VERSION,
        status=status,
        raw_only=True,
        clues=clues,
        warnings=warning_codes,
        canonical_digest="",
    )
    digest = canonical_payload_sha256(plan.to_record())
    plan = replace(plan, canonical_digest=digest)
    plan.validate()
    return plan


def build_query_plan(
    *, query_id: object, query_type: object, source_text: object, source_sha256: object
) -> QueryPlanEnvelopeV1:
    """Concise public alias for the Phase 1A builder."""

    return build_query_plan_envelope_v1(
        query_id=query_id,
        query_type=query_type,
        source_text=source_text,
        source_sha256=source_sha256,
    )


def _validate_top_level_types(plan: QueryPlanEnvelopeV1) -> None:
    if type(plan.schema_version) is not int:
        raise QueryPlanValidationError("schema_version must be an integer")
    for name in (
        "query_id",
        "query_type",
        "source_sha256",
        "source_text",
        "span_unit",
        "structurer_version",
        "status",
        "canonical_digest",
    ):
        if not isinstance(getattr(plan, name), str):
            raise QueryPlanValidationError(f"{name} must be a string")
    if type(plan.raw_only) is not bool:
        raise QueryPlanValidationError("raw_only must be a boolean")
    if not isinstance(plan.clues, tuple):
        raise QueryPlanValidationError("clues must be stored as a tuple")
    if not isinstance(plan.warnings, tuple):
        raise QueryPlanValidationError("warnings must be stored as a tuple")


def _validate_clue(clue: QueryPlanClueV1, source_text: str) -> None:
    if not isinstance(clue.clue_id, str) or not clue.clue_id:
        raise QueryPlanValidationError("clue_id must be a non-empty string")
    if not isinstance(clue.clue_text, str):
        raise QueryPlanValidationError("clue_text must be a string")
    if not isinstance(clue.source_span, tuple) or len(clue.source_span) != 2:
        raise QueryPlanValidationError("source_span must contain exactly start and end")
    start, end = clue.source_span
    if type(start) is not int or type(end) is not int:
        raise QueryPlanValidationError("source_span offsets must be integers")
    if start < 0 or end < start or end > len(source_text):
        raise QueryPlanValidationError(
            f"source_span [{start},{end}) is outside source length {len(source_text)}"
        )
    if source_text[start:end] != clue.clue_text:
        raise QueryPlanValidationError("source span does not reproduce clue_text exactly")
    if (
        not isinstance(clue.excerpt_sha256, str)
        or _LOWER_SHA256_RE.fullmatch(clue.excerpt_sha256) is None
    ):
        raise QueryPlanValidationError("excerpt_sha256 must be lowercase 64-hex")
    if clue.excerpt_sha256 != _sha256_utf8(clue.clue_text):
        raise QueryPlanValidationError("excerpt_sha256 does not match UTF-8 clue_text")
    if clue.required is not True:
        raise QueryPlanValidationError("Phase 1A raw clue must be required=true")
    if clue.origin != RAW_CLUE_ORIGIN:
        raise QueryPlanValidationError(f"unsupported clue origin: {clue.origin!r}")


def validate_query_plan_envelope_v1(
    plan_or_record: QueryPlanEnvelopeV1 | Mapping[str, Any],
) -> None:
    """Fail loudly when a constructed plan violates the exact v1 contract."""

    if isinstance(plan_or_record, Mapping):
        QueryPlanEnvelopeV1.from_record(plan_or_record)
        return
    if not isinstance(plan_or_record, QueryPlanEnvelopeV1):
        raise QueryPlanValidationError("plan must be QueryPlanEnvelopeV1 or a mapping")
    plan = plan_or_record
    _validate_top_level_types(plan)

    if plan.schema_version != SCHEMA_VERSION:
        raise QueryPlanValidationError(f"unsupported schema_version: {plan.schema_version!r}")
    if plan.span_unit != SPAN_UNIT:
        raise QueryPlanValidationError(f"unsupported span_unit: {plan.span_unit!r}")
    if plan.structurer_version != STRUCTURER_VERSION:
        raise QueryPlanValidationError(
            f"unsupported structurer_version: {plan.structurer_version!r}"
        )
    if plan.status not in {COMPLETE, FAILED}:
        raise QueryPlanValidationError(f"unsupported status: {plan.status!r}")
    if plan.raw_only is not True:
        raise QueryPlanValidationError("Phase 1A plans must have raw_only=true")

    if any(
        not isinstance(code, str) or _WARNING_CODE_RE.fullmatch(code) is None
        for code in plan.warnings
    ):
        raise QueryPlanValidationError("warnings must contain uppercase stable codes")
    if len(set(plan.warnings)) != len(plan.warnings):
        raise QueryPlanValidationError("warning codes must be unique")

    clue_ids: set[str] = set()
    for clue in plan.clues:
        if not isinstance(clue, QueryPlanClueV1):
            raise QueryPlanValidationError("clues must contain QueryPlanClueV1 values")
        _validate_clue(clue, plan.source_text)
        if clue.clue_id in clue_ids:
            raise QueryPlanValidationError(f"duplicate clue_id: {clue.clue_id!r}")
        clue_ids.add(clue.clue_id)

    detected_failures = _input_failure_codes(
        query_id=plan.query_id,
        query_type=plan.query_type,
        source_text=plan.source_text,
        source_sha256=plan.source_sha256,
    )
    if plan.status == COMPLETE:
        if detected_failures:
            raise QueryPlanValidationError(
                f"complete plan has invalid input fields: {', '.join(detected_failures)}"
            )
        if plan.warnings:
            raise QueryPlanValidationError("complete Phase 1A plan cannot carry warnings")
        if len(plan.clues) != 1:
            raise QueryPlanValidationError("complete Phase 1A plan must contain exactly one clue")
        clue = plan.clues[0]
        if clue.clue_id != RAW_CLUE_ID:
            raise QueryPlanValidationError(f"Phase 1A clue_id must be {RAW_CLUE_ID!r}")
        if clue.source_span != (0, len(plan.source_text)):
            raise QueryPlanValidationError("Phase 1A clue must span the entire exact source_text")
        if clue.clue_text != plan.source_text:
            raise QueryPlanValidationError("Phase 1A clue_text must equal the exact source_text")
    else:
        if plan.clues:
            raise QueryPlanValidationError("failed plan must not carry clues")
        if not detected_failures:
            raise QueryPlanValidationError("failed plan must describe at least one invalid input")
        if plan.warnings != detected_failures:
            raise QueryPlanValidationError(
                "failed plan warning codes must exactly describe its invalid inputs"
            )

    if _LOWER_SHA256_RE.fullmatch(plan.canonical_digest) is None:
        raise QueryPlanValidationError("canonical_digest must be lowercase 64-hex")
    expected_digest = canonical_payload_sha256(plan.to_record())
    if plan.canonical_digest != expected_digest:
        raise QueryPlanValidationError("canonical_digest does not match the canonical payload")


@dataclass(frozen=True)
class SemanticConstraintV1:
    """One exact, source-bound literal constraint in a semantic clue."""

    constraint_id: str
    kind: str
    operator: str
    value_text: str
    source_span: tuple[int, int]
    excerpt_sha256: str

    def to_record(self) -> dict[str, Any]:
        return {
            "constraint_id": self.constraint_id,
            "kind": self.kind,
            "operator": self.operator,
            "value_text": self.value_text,
            "source_span": list(self.source_span),
            "excerpt_sha256": self.excerpt_sha256,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> SemanticConstraintV1:
        fields = set(record)
        if fields != _SEMANTIC_CONSTRAINT_FIELDS:
            raise QueryPlanValidationError(
                "constraint fields mismatch: "
                f"missing={sorted(_SEMANTIC_CONSTRAINT_FIELDS - fields)}, "
                f"extra={sorted(fields - _SEMANTIC_CONSTRAINT_FIELDS)}"
            )
        span = record["source_span"]
        if not isinstance(span, Sequence) or isinstance(span, (str, bytes)):
            raise QueryPlanValidationError("constraint source_span must be a two-item sequence")
        return cls(
            constraint_id=record["constraint_id"],
            kind=record["kind"],
            operator=record["operator"],
            value_text=record["value_text"],
            source_span=tuple(span),  # type: ignore[arg-type]
            excerpt_sha256=record["excerpt_sha256"],
        )


@dataclass(frozen=True)
class SemanticClueV1:
    """One exact semantic source slice emitted by lossless-semantic-v1."""

    clue_id: str
    clue_text: str
    source_span: tuple[int, int]
    excerpt_sha256: str
    required: bool
    temporal_role: str
    constraints: tuple[SemanticConstraintV1, ...]
    parser_confidence: str
    warnings: tuple[str, ...]

    def to_record(self) -> dict[str, Any]:
        return {
            "clue_id": self.clue_id,
            "clue_text": self.clue_text,
            "source_span": list(self.source_span),
            "excerpt_sha256": self.excerpt_sha256,
            "required": self.required,
            "temporal_role": self.temporal_role,
            "constraints": [constraint.to_record() for constraint in self.constraints],
            "parser_confidence": self.parser_confidence,
            "warnings": list(self.warnings),
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> SemanticClueV1:
        fields = set(record)
        if fields != _SEMANTIC_CLUE_FIELDS:
            raise QueryPlanValidationError(
                f"semantic clue fields mismatch: missing={sorted(_SEMANTIC_CLUE_FIELDS - fields)}, "
                f"extra={sorted(fields - _SEMANTIC_CLUE_FIELDS)}"
            )
        span = record["source_span"]
        if not isinstance(span, Sequence) or isinstance(span, (str, bytes)):
            raise QueryPlanValidationError("semantic clue source_span must be a two-item sequence")
        raw_constraints = record["constraints"]
        if not isinstance(raw_constraints, Sequence) or isinstance(raw_constraints, (str, bytes)):
            raise QueryPlanValidationError("constraints must be a sequence")
        constraints: list[SemanticConstraintV1] = []
        for raw_constraint in raw_constraints:
            if isinstance(raw_constraint, SemanticConstraintV1):
                constraints.append(raw_constraint)
            elif isinstance(raw_constraint, Mapping):
                constraints.append(SemanticConstraintV1.from_record(raw_constraint))
            else:
                raise QueryPlanValidationError("each constraint must be an object")
        raw_warnings = record["warnings"]
        if not isinstance(raw_warnings, Sequence) or isinstance(raw_warnings, (str, bytes)):
            raise QueryPlanValidationError("semantic clue warnings must be a sequence")
        return cls(
            clue_id=record["clue_id"],
            clue_text=record["clue_text"],
            source_span=tuple(span),  # type: ignore[arg-type]
            excerpt_sha256=record["excerpt_sha256"],
            required=record["required"],
            temporal_role=record["temporal_role"],
            constraints=tuple(constraints),
            parser_confidence=record["parser_confidence"],
            warnings=tuple(raw_warnings),
        )


@dataclass(frozen=True)
class QueryPlanEnvelopeV2:
    """Canonical wrapper for the lossless Phase 1B semantic structure."""

    schema_version: int
    base_plan: QueryPlanEnvelopeV1
    semantic_structure_version: str
    status: str
    raw_only: bool
    semantic_clues: tuple[SemanticClueV1, ...]
    warnings: tuple[str, ...]
    canonical_digest: str

    def to_record(self, *, include_digest: bool = True) -> dict[str, Any]:
        record = {
            "schema_version": self.schema_version,
            "base_plan": self.base_plan.to_record(),
            "semantic_structure_version": self.semantic_structure_version,
            "status": self.status,
            "raw_only": self.raw_only,
            "semantic_clues": [clue.to_record() for clue in self.semantic_clues],
            "warnings": list(self.warnings),
        }
        if include_digest:
            record["canonical_digest"] = self.canonical_digest
        return record

    def canonical_bytes(self, *, include_digest: bool = True) -> bytes:
        return canonical_json_bytes(self.to_record(include_digest=include_digest))

    def validate(self) -> None:
        validate_query_plan_envelope_v2(self)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> QueryPlanEnvelopeV2:
        fields = set(record)
        if fields != _V2_PLAN_FIELDS:
            raise QueryPlanValidationError(
                f"V2 plan fields mismatch: missing={sorted(_V2_PLAN_FIELDS - fields)}, "
                f"extra={sorted(fields - _V2_PLAN_FIELDS)}"
            )
        raw_base = record["base_plan"]
        if isinstance(raw_base, QueryPlanEnvelopeV1):
            base_plan = raw_base
            base_plan.validate()
        elif isinstance(raw_base, Mapping):
            base_plan = QueryPlanEnvelopeV1.from_record(raw_base)
        else:
            raise QueryPlanValidationError("base_plan must be a Phase 1A plan object")
        raw_clues = record["semantic_clues"]
        if not isinstance(raw_clues, Sequence) or isinstance(raw_clues, (str, bytes)):
            raise QueryPlanValidationError("semantic_clues must be a sequence")
        semantic_clues: list[SemanticClueV1] = []
        for raw_clue in raw_clues:
            if isinstance(raw_clue, SemanticClueV1):
                semantic_clues.append(raw_clue)
            elif isinstance(raw_clue, Mapping):
                semantic_clues.append(SemanticClueV1.from_record(raw_clue))
            else:
                raise QueryPlanValidationError("each semantic clue must be an object")
        raw_warnings = record["warnings"]
        if not isinstance(raw_warnings, Sequence) or isinstance(raw_warnings, (str, bytes)):
            raise QueryPlanValidationError("V2 warnings must be a sequence")
        plan = cls(
            schema_version=record["schema_version"],
            base_plan=base_plan,
            semantic_structure_version=record["semantic_structure_version"],
            status=record["status"],
            raw_only=record["raw_only"],
            semantic_clues=tuple(semantic_clues),
            warnings=tuple(raw_warnings),
            canonical_digest=record["canonical_digest"],
        )
        plan.validate()
        return plan


def _validate_semantic_constraint(
    constraint: SemanticConstraintV1,
    *,
    source_text: str,
    parent_span: tuple[int, int],
) -> None:
    for name in ("constraint_id", "kind", "operator", "value_text", "excerpt_sha256"):
        if not isinstance(getattr(constraint, name), str):
            raise QueryPlanValidationError(f"constraint {name} must be a string")
    if not constraint.constraint_id:
        raise QueryPlanValidationError("constraint_id must be non-empty")
    if not isinstance(constraint.source_span, tuple) or len(constraint.source_span) != 2:
        raise QueryPlanValidationError("constraint source_span must contain start and end")
    start, end = constraint.source_span
    if type(start) is not int or type(end) is not int:
        raise QueryPlanValidationError("constraint source_span offsets must be integers")
    parent_start, parent_end = parent_span
    if start < parent_start or end <= start or end > parent_end:
        raise QueryPlanValidationError("constraint source_span must be non-empty and inside clue")
    if source_text[start:end] != constraint.value_text:
        raise QueryPlanValidationError("constraint source span does not reproduce value_text")
    if _LOWER_SHA256_RE.fullmatch(constraint.excerpt_sha256) is None:
        raise QueryPlanValidationError("constraint excerpt_sha256 must be lowercase 64-hex")
    if constraint.excerpt_sha256 != _sha256_utf8(constraint.value_text):
        raise QueryPlanValidationError("constraint excerpt_sha256 does not match value_text")
    allowed_operators = _CONSTRAINT_OPERATORS.get(constraint.kind)
    if allowed_operators is None:
        raise QueryPlanValidationError(f"unsupported constraint kind: {constraint.kind!r}")
    if constraint.operator not in allowed_operators:
        raise QueryPlanValidationError(
            f"unsupported operator {constraint.operator!r} for {constraint.kind!r}"
        )


def _validate_semantic_clue(clue: SemanticClueV1, source_text: str) -> None:
    for name in (
        "clue_id",
        "clue_text",
        "excerpt_sha256",
        "temporal_role",
        "parser_confidence",
    ):
        if not isinstance(getattr(clue, name), str):
            raise QueryPlanValidationError(f"semantic clue {name} must be a string")
    if not clue.clue_id:
        raise QueryPlanValidationError("semantic clue_id must be non-empty")
    if not isinstance(clue.source_span, tuple) or len(clue.source_span) != 2:
        raise QueryPlanValidationError("semantic clue source_span must contain start and end")
    start, end = clue.source_span
    if type(start) is not int or type(end) is not int:
        raise QueryPlanValidationError("semantic clue source_span offsets must be integers")
    if start < 0 or end <= start or end > len(source_text):
        raise QueryPlanValidationError("semantic clue source_span must be non-empty and in source")
    if source_text[start:end] != clue.clue_text:
        raise QueryPlanValidationError("semantic clue source span does not reproduce clue_text")
    if _LOWER_SHA256_RE.fullmatch(clue.excerpt_sha256) is None:
        raise QueryPlanValidationError("semantic clue excerpt_sha256 must be lowercase 64-hex")
    if clue.excerpt_sha256 != _sha256_utf8(clue.clue_text):
        raise QueryPlanValidationError("semantic clue excerpt_sha256 does not match clue_text")
    if clue.required is not True:
        raise QueryPlanValidationError("semantic clues must have required=true")
    if clue.temporal_role not in _TEMPORAL_ROLES:
        raise QueryPlanValidationError(f"unsupported temporal_role: {clue.temporal_role!r}")
    if clue.parser_confidence != "rule_exact":
        raise QueryPlanValidationError("parser_confidence must be 'rule_exact'")
    if clue.warnings != ():
        raise QueryPlanValidationError("semantic clue warnings must be empty and plan-level")
    if not isinstance(clue.constraints, tuple):
        raise QueryPlanValidationError("constraints must be stored as a tuple")

    expected_order = tuple(
        sorted(
            clue.constraints,
            key=lambda value: (value.source_span[0], value.source_span[1], value.constraint_id),
        )
    )
    if clue.constraints != expected_order:
        raise QueryPlanValidationError("constraints must be in canonical source order")
    previous_end = start
    for index, constraint in enumerate(clue.constraints, start=1):
        if not isinstance(constraint, SemanticConstraintV1):
            raise QueryPlanValidationError("constraints must contain SemanticConstraintV1 values")
        _validate_semantic_constraint(
            constraint,
            source_text=source_text,
            parent_span=clue.source_span,
        )
        expected_id = f"{clue.clue_id}-k{index:03d}"
        if constraint.constraint_id != expected_id:
            raise QueryPlanValidationError(
                f"constraint IDs must be contiguous after collision resolution: {expected_id!r}"
            )
        constraint_start, constraint_end = constraint.source_span
        if constraint_start < previous_end:
            raise QueryPlanValidationError("serialized constraints must not overlap")
        previous_end = constraint_end


def validate_query_plan_envelope_v2(
    plan_or_record: QueryPlanEnvelopeV2 | Mapping[str, Any],
) -> None:
    """Fail loudly when a V2 semantic structure violates the locked contract."""

    if isinstance(plan_or_record, Mapping):
        QueryPlanEnvelopeV2.from_record(plan_or_record)
        return
    if not isinstance(plan_or_record, QueryPlanEnvelopeV2):
        raise QueryPlanValidationError("plan must be QueryPlanEnvelopeV2 or a mapping")
    plan = plan_or_record

    if type(plan.schema_version) is not int or plan.schema_version != SEMANTIC_SCHEMA_VERSION:
        raise QueryPlanValidationError(f"unsupported V2 schema_version: {plan.schema_version!r}")
    if not isinstance(plan.base_plan, QueryPlanEnvelopeV1):
        raise QueryPlanValidationError("base_plan must be QueryPlanEnvelopeV1")
    plan.base_plan.validate()
    if plan.semantic_structure_version != SEMANTIC_STRUCTURE_VERSION:
        raise QueryPlanValidationError(
            f"unsupported semantic_structure_version: {plan.semantic_structure_version!r}"
        )
    if plan.status not in {COMPLETE, PARTIAL, RAW_ONLY, FAILED}:
        raise QueryPlanValidationError(f"unsupported V2 status: {plan.status!r}")
    if type(plan.raw_only) is not bool:
        raise QueryPlanValidationError("V2 raw_only must be a boolean")
    if plan.raw_only is not (plan.status in {RAW_ONLY, FAILED}):
        raise QueryPlanValidationError("V2 raw_only is inconsistent with status")
    if not isinstance(plan.semantic_clues, tuple):
        raise QueryPlanValidationError("semantic_clues must be stored as a tuple")
    if not isinstance(plan.warnings, tuple):
        raise QueryPlanValidationError("V2 warnings must be stored as a tuple")
    if any(not isinstance(code, str) or code not in V2_WARNING_CODES for code in plan.warnings):
        raise QueryPlanValidationError("V2 warnings contain an unknown code")
    if len(set(plan.warnings)) != len(plan.warnings):
        raise QueryPlanValidationError("V2 warning codes must be unique")
    canonical_warnings = tuple(code for code in V2_WARNING_ORDER if code in plan.warnings)
    if plan.warnings != canonical_warnings:
        raise QueryPlanValidationError("V2 warnings must follow the frozen total order")

    if plan.base_plan.status == FAILED:
        if plan.status != FAILED or plan.raw_only is not True:
            raise QueryPlanValidationError("valid failed V1 must map to failed/raw-only V2")
        if plan.semantic_clues:
            raise QueryPlanValidationError("failed V2 must not contain semantic clues")
        if plan.warnings != (INVALID_BASE_PLAN,):
            raise QueryPlanValidationError("failed V2 warnings must be exactly INVALID_BASE_PLAN")
    else:
        if plan.status == FAILED or INVALID_BASE_PLAN in plan.warnings:
            raise QueryPlanValidationError("valid complete V1 cannot map to failed V2")
        if plan.semantic_clues:
            has_active_warning = bool(ACTIVE_RUNTIME_WARNING_CODES.intersection(plan.warnings))
            expected_status = PARTIAL if has_active_warning else COMPLETE
            if plan.status != expected_status:
                raise QueryPlanValidationError("V2 status does not match clue/warning derivation")
        elif plan.status != RAW_ONLY:
            raise QueryPlanValidationError("zero semantic clues require raw_only status")
        if NO_AUTHORIZED_SEGMENTATION in plan.warnings and plan.status != RAW_ONLY:
            raise QueryPlanValidationError("NO_AUTHORIZED_SEGMENTATION requires raw_only")

    source_text = plan.base_plan.source_text
    expected_clue_order = tuple(
        sorted(
            plan.semantic_clues,
            key=lambda value: (value.source_span[0], value.source_span[1], value.clue_id),
        )
    )
    if plan.semantic_clues != expected_clue_order:
        raise QueryPlanValidationError("semantic clues must be in canonical source order")
    previous_end = 0
    for index, clue in enumerate(plan.semantic_clues, start=1):
        if not isinstance(clue, SemanticClueV1):
            raise QueryPlanValidationError("semantic_clues must contain SemanticClueV1 values")
        _validate_semantic_clue(clue, source_text)
        expected_id = f"sem-{index:03d}"
        if clue.clue_id != expected_id:
            raise QueryPlanValidationError(f"semantic clue IDs must be contiguous: {expected_id!r}")
        clue_start, clue_end = clue.source_span
        if clue_start < previous_end:
            raise QueryPlanValidationError("semantic clues must not overlap")
        previous_end = clue_end

    if (
        not isinstance(plan.canonical_digest, str)
        or _LOWER_SHA256_RE.fullmatch(plan.canonical_digest) is None
    ):
        raise QueryPlanValidationError("V2 canonical_digest must be lowercase 64-hex")
    expected_digest = canonical_payload_sha256(plan.to_record())
    if plan.canonical_digest != expected_digest:
        raise QueryPlanValidationError("V2 canonical_digest does not match canonical payload")
