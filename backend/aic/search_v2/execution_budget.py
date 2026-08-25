"""Pure deterministic Search V2 Phase 2A execution-budget planner.

The planner authorizes bounded supplemental work.  It validates and binds the
exact Phase 1B source plan, Phase 1C capability-intent sidecar, and an immutable
budget profile.  It never dispatches retrieval, loads artifacts, starts timers,
or changes the legacy raw-baseline runtime.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any

from backend.aic.search_v2.capability_intents import (
    COMPLETE as INTENT_COMPLETE,
)
from backend.aic.search_v2.capability_intents import (
    DETECTOR_FAILED,
    SOURCE_FAILED,
    CapabilityIntentEnvelopeV1,
    CapabilityIntentValidationError,
)
from backend.aic.search_v2.capability_intents import (
    PARTIAL as INTENT_PARTIAL,
)
from backend.aic.search_v2.capability_intents import (
    RAW_ONLY as INTENT_RAW_ONLY,
)
from backend.aic.search_v2.query_plan import (
    QueryPlanEnvelopeV2,
    QueryPlanValidationError,
    canonical_json_bytes,
    canonical_payload_sha256,
)

SCHEMA_VERSION = 1
BUDGET_SCHEMA_VERSION = "execution-budget-schema-v1"
EXECUTION_PLAN_SCHEMA_VERSION = "execution-plan-schema-v1"
PLANNER_VERSION = "execution-planner-v1"
CAPABILITY_MAPPING_VERSION = "capability-execution-map-v1"
BUDGET_SCOPE = "SEARCH_V2_SUPPLEMENTAL_BUDGET_V1"

LOCKED_PROFILE_ID = "P2A-PROFILE-SAFE-CANDIDATE-V1"
LOCKED_PROFILE_DIGEST = "035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756"

PLAN_STATUS_ORDER = ("complete", "partial", "raw_only", "refused")
CLUE_STATUS_ORDER = ("authorized", "partial", "omitted_optional", "refused")
WORK_ITEM_STATE_ORDER = ("authorized", "omitted_optional", "requested_unavailable")

COMPLETE = "complete"
PARTIAL = "partial"
RAW_ONLY = "raw_only"
REFUSED = "refused"

AUTHORIZED = "authorized"
OMITTED_OPTIONAL = "omitted_optional"
REQUESTED_UNAVAILABLE = "requested_unavailable"

VISUAL_ARM_ORDER = ("arm1", "arm2", "arm3")
OPTIONAL_CHANNEL_ORDER = ("ocr_b",)
WORK_ITEM_CHANNEL_ORDER = ("arm1", "arm2", "arm3", "ocr_b", "asr")
WORK_ITEM_CAPABILITIES = frozenset({"visual", "ocr", "asr"})
WORK_ITEM_CHANNELS = frozenset(WORK_ITEM_CHANNEL_ORDER)

SOURCE_PLAN_RAW_ONLY = "SOURCE_PLAN_RAW_ONLY"
SOURCE_PLAN_FAILED = "SOURCE_PLAN_FAILED"
INTENT_DETECTOR_FAILED = "INTENT_DETECTOR_FAILED"
REQUIRED_CLUES_EXCEED_CAP = "REQUIRED_CLUES_EXCEED_CAP"
OPTIONAL_CLUES_OMITTED = "OPTIONAL_CLUES_OMITTED"
VISUAL_ARM_CAP_INSUFFICIENT = "VISUAL_ARM_CAP_INSUFFICIENT"
OCR_OPTIONAL_OMITTED = "OCR_OPTIONAL_OMITTED"
TOTAL_CALL_CAP_EXCEEDED = "TOTAL_CALL_CAP_EXCEEDED"
RETURNED_ROW_CAP_EXCEEDED = "RETURNED_ROW_CAP_EXCEEDED"
UNIQUE_CANDIDATE_CAP_EXCEEDED = "UNIQUE_CANDIDATE_CAP_EXCEEDED"
EVIDENCE_RECORD_CAP_EXCEEDED = "EVIDENCE_RECORD_CAP_EXCEEDED"
ASR_EXECUTION_UNAVAILABLE = "ASR_EXECUTION_UNAVAILABLE"

STOP_REASON_ORDER = (
    SOURCE_PLAN_RAW_ONLY,
    SOURCE_PLAN_FAILED,
    INTENT_DETECTOR_FAILED,
    REQUIRED_CLUES_EXCEED_CAP,
    OPTIONAL_CLUES_OMITTED,
    VISUAL_ARM_CAP_INSUFFICIENT,
    OCR_OPTIONAL_OMITTED,
    TOTAL_CALL_CAP_EXCEEDED,
    RETURNED_ROW_CAP_EXCEEDED,
    UNIQUE_CANDIDATE_CAP_EXCEEDED,
    EVIDENCE_RECORD_CAP_EXCEEDED,
    ASR_EXECUTION_UNAVAILABLE,
)
STOP_REASONS = frozenset(STOP_REASON_ORDER)
_STOP_REASON_INDEX = {reason: index for index, reason in enumerate(STOP_REASON_ORDER)}

SOURCE_PLAN_PARTIAL_COVERAGE = "SOURCE_PLAN_PARTIAL_COVERAGE"
WARNING_ORDER = (SOURCE_PLAN_PARTIAL_COVERAGE,)
WARNINGS = frozenset(WARNING_ORDER)

RAW_BASELINE_RECORD = {
    "execution_count_in_phase2a": 0,
    "future_runtime_invocation_count": 1,
    "owner": "legacy_raw_baseline_runtime",
    "per_clue_call_budget_included": False,
    "unchanged": True,
}

_LOWER_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

_PROFILE_FIELDS = {
    "schema_version",
    "budget_schema_version",
    "profile_id",
    "budget_scope",
    "visual_arm_order",
    "optional_channel_order",
    "max_clues",
    "max_visual_arms_per_clue",
    "max_optional_channels_per_clue",
    "top_k_per_channel",
    "max_total_retrieval_calls",
    "max_total_returned_rows",
    "max_unique_candidates",
    "max_evidence_records",
    "max_evidence_bytes",
    "max_videos_for_refinement",
    "max_clues_per_video",
    "max_rows_scored",
    "per_channel_timeout_ms",
    "total_deadline_ms",
    "canonical_digest",
}
_WORK_ITEM_FIELDS = {
    "capability",
    "channel_id",
    "required",
    "state",
    "call_count",
    "top_k",
    "timeout_ms",
    "returned_row_upper_bound",
    "evidence_record_upper_bound",
    "stop_reasons",
}
_CLUE_PLAN_FIELDS = {
    "clue_id",
    "required",
    "requested_intents",
    "status",
    "execution_work_items",
    "planned_call_count",
    "returned_row_upper_bound",
    "evidence_record_upper_bound",
    "stop_reasons",
}
_DOWNSTREAM_CAP_FIELDS = {
    "max_unique_candidates",
    "max_evidence_records",
    "max_evidence_bytes",
    "max_videos_for_refinement",
    "max_clues_per_video",
    "max_rows_scored",
}
_USAGE_FIELDS = {
    "planned_clue_count",
    "planned_visual_calls",
    "planned_optional_calls",
    "planned_retrieval_calls",
    "returned_row_upper_bound",
    "evidence_record_upper_bound",
    "asr_requested_unavailable_count",
}
_RAW_BASELINE_FIELDS = set(RAW_BASELINE_RECORD)
_PLAN_FIELDS = {
    "schema_version",
    "execution_plan_schema_version",
    "source_plan_digest",
    "source_plan_status",
    "capability_intent_digest",
    "capability_intent_status",
    "budget_profile_id",
    "budget_profile_digest",
    "planner_version",
    "capability_mapping_version",
    "budget_scope",
    "status",
    "requested_plan_intents",
    "clue_plans",
    "downstream_caps",
    "usage_upper_bounds",
    "raw_baseline",
    "stop_reasons",
    "warnings",
    "canonical_digest",
}


class ExecutionBudgetValidationError(ValueError):
    """An execution-budget profile violates the closed v1 contract."""


class ExecutionPlanValidationError(ValueError):
    """An externally supplied execution plan violates the closed v1 contract."""


class Phase2AInputError(ValueError):
    """One of the three planner inputs is invalid or detached."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _fields_mismatch(name: str, expected: set[str], record: Mapping[str, Any]) -> str:
    actual = set(record)
    missing = sorted(expected - actual, key=repr)
    extra = sorted(actual - expected, key=repr)
    return f"{name} fields mismatch: missing={missing!r}, extra={extra!r}"


def _sequence(value: object, name: str, error_type: type[ValueError]) -> Sequence[Any]:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)):
        raise error_type(f"{name} must be a sequence")
    return value


def _plain_int(
    value: object,
    name: str,
    *,
    minimum: int,
    error_type: type[ValueError],
) -> int:
    if type(value) is not int or value < minimum:
        qualifier = "positive" if minimum == 1 else "nonnegative"
        raise error_type(f"{name} must be a {qualifier} plain integer")
    return value


def _canonical_codes(codes: set[str] | frozenset[str], order: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(code for code in order if code in codes)


def _validate_codes(
    codes: tuple[str, ...],
    *,
    registry: frozenset[str],
    order: tuple[str, ...],
    name: str,
) -> None:
    if not isinstance(codes, tuple):
        raise ExecutionPlanValidationError(f"{name} must be stored as a tuple")
    if any(not isinstance(code, str) or code not in registry for code in codes):
        raise ExecutionPlanValidationError(f"{name} contains an unknown code")
    if len(set(codes)) != len(codes):
        raise ExecutionPlanValidationError(f"{name} must contain unique codes")
    if codes != tuple(code for code in order if code in codes):
        raise ExecutionPlanValidationError(f"{name} is not in canonical order")


@dataclass(frozen=True)
class ExecutionBudgetProfileV1:
    schema_version: int
    budget_schema_version: str
    profile_id: str
    budget_scope: str
    visual_arm_order: tuple[str, ...]
    optional_channel_order: tuple[str, ...]
    max_clues: int
    max_visual_arms_per_clue: int
    max_optional_channels_per_clue: int
    top_k_per_channel: Mapping[str, int]
    max_total_retrieval_calls: int
    max_total_returned_rows: int
    max_unique_candidates: int
    max_evidence_records: int
    max_evidence_bytes: int
    max_videos_for_refinement: int
    max_clues_per_video: int
    max_rows_scored: int
    per_channel_timeout_ms: int
    total_deadline_ms: int
    canonical_digest: str

    def to_record(self, *, include_digest: bool = True) -> dict[str, Any]:
        record = {
            "schema_version": self.schema_version,
            "budget_schema_version": self.budget_schema_version,
            "profile_id": self.profile_id,
            "budget_scope": self.budget_scope,
            "visual_arm_order": list(self.visual_arm_order),
            "optional_channel_order": list(self.optional_channel_order),
            "max_clues": self.max_clues,
            "max_visual_arms_per_clue": self.max_visual_arms_per_clue,
            "max_optional_channels_per_clue": self.max_optional_channels_per_clue,
            "top_k_per_channel": dict(self.top_k_per_channel),
            "max_total_retrieval_calls": self.max_total_retrieval_calls,
            "max_total_returned_rows": self.max_total_returned_rows,
            "max_unique_candidates": self.max_unique_candidates,
            "max_evidence_records": self.max_evidence_records,
            "max_evidence_bytes": self.max_evidence_bytes,
            "max_videos_for_refinement": self.max_videos_for_refinement,
            "max_clues_per_video": self.max_clues_per_video,
            "max_rows_scored": self.max_rows_scored,
            "per_channel_timeout_ms": self.per_channel_timeout_ms,
            "total_deadline_ms": self.total_deadline_ms,
        }
        if include_digest:
            record["canonical_digest"] = self.canonical_digest
        return record

    def canonical_bytes(self, *, include_digest: bool = True) -> bytes:
        return canonical_json_bytes(self.to_record(include_digest=include_digest))

    def validate(self) -> None:
        validate_execution_budget_profile_v1(self)

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ExecutionBudgetProfileV1:
        if not isinstance(record, Mapping):
            raise ExecutionBudgetValidationError("profile must be an object")
        if set(record) != _PROFILE_FIELDS:
            raise ExecutionBudgetValidationError(
                _fields_mismatch("profile", _PROFILE_FIELDS, record)
            )
        visual_order = _sequence(
            record["visual_arm_order"],
            "visual_arm_order",
            ExecutionBudgetValidationError,
        )
        optional_order = _sequence(
            record["optional_channel_order"],
            "optional_channel_order",
            ExecutionBudgetValidationError,
        )
        top_k = record["top_k_per_channel"]
        if not isinstance(top_k, Mapping):
            raise ExecutionBudgetValidationError("top_k_per_channel must be an object")
        profile = cls(
            schema_version=record["schema_version"],
            budget_schema_version=record["budget_schema_version"],
            profile_id=record["profile_id"],
            budget_scope=record["budget_scope"],
            visual_arm_order=tuple(visual_order),
            optional_channel_order=tuple(optional_order),
            max_clues=record["max_clues"],
            max_visual_arms_per_clue=record["max_visual_arms_per_clue"],
            max_optional_channels_per_clue=record["max_optional_channels_per_clue"],
            top_k_per_channel=MappingProxyType(dict(top_k)),
            max_total_retrieval_calls=record["max_total_retrieval_calls"],
            max_total_returned_rows=record["max_total_returned_rows"],
            max_unique_candidates=record["max_unique_candidates"],
            max_evidence_records=record["max_evidence_records"],
            max_evidence_bytes=record["max_evidence_bytes"],
            max_videos_for_refinement=record["max_videos_for_refinement"],
            max_clues_per_video=record["max_clues_per_video"],
            max_rows_scored=record["max_rows_scored"],
            per_channel_timeout_ms=record["per_channel_timeout_ms"],
            total_deadline_ms=record["total_deadline_ms"],
            canonical_digest=record["canonical_digest"],
        )
        profile.validate()
        return profile


def validate_execution_budget_profile_v1(
    profile_or_record: ExecutionBudgetProfileV1 | Mapping[str, Any],
) -> None:
    if isinstance(profile_or_record, Mapping) and not isinstance(
        profile_or_record, ExecutionBudgetProfileV1
    ):
        ExecutionBudgetProfileV1.from_record(profile_or_record)
        return
    if not isinstance(profile_or_record, ExecutionBudgetProfileV1):
        raise ExecutionBudgetValidationError("profile must be ExecutionBudgetProfileV1")
    profile = profile_or_record

    _plain_int(
        profile.schema_version,
        "schema_version",
        minimum=1,
        error_type=ExecutionBudgetValidationError,
    )
    if profile.schema_version != SCHEMA_VERSION:
        raise ExecutionBudgetValidationError("schema_version must be exact integer 1")
    if profile.budget_schema_version != BUDGET_SCHEMA_VERSION:
        raise ExecutionBudgetValidationError("budget_schema_version mismatch")
    if not isinstance(profile.profile_id, str) or not profile.profile_id:
        raise ExecutionBudgetValidationError("profile_id must be a non-empty string")
    if profile.budget_scope != BUDGET_SCOPE:
        raise ExecutionBudgetValidationError("budget_scope mismatch")
    if profile.visual_arm_order != VISUAL_ARM_ORDER:
        raise ExecutionBudgetValidationError("visual_arm_order must be exact canonical arms")
    if profile.optional_channel_order != OPTIONAL_CHANNEL_ORDER:
        raise ExecutionBudgetValidationError(
            "optional_channel_order must be exact canonical channels"
        )
    if len(set(profile.visual_arm_order)) != len(profile.visual_arm_order):
        raise ExecutionBudgetValidationError("visual_arm_order must contain unique IDs")
    if len(set(profile.optional_channel_order)) != len(profile.optional_channel_order):
        raise ExecutionBudgetValidationError("optional_channel_order must contain unique IDs")
    if not isinstance(profile.top_k_per_channel, Mapping):
        raise ExecutionBudgetValidationError("top_k_per_channel must be an object")
    expected_channels = set(VISUAL_ARM_ORDER + OPTIONAL_CHANNEL_ORDER)
    if set(profile.top_k_per_channel) != expected_channels:
        raise ExecutionBudgetValidationError(
            "top_k_per_channel keys must exactly equal visual and optional channel IDs"
        )
    for channel, top_k in profile.top_k_per_channel.items():
        if not isinstance(channel, str):
            raise ExecutionBudgetValidationError("top_k_per_channel keys must be strings")
        _plain_int(
            top_k,
            f"top_k_per_channel[{channel!r}]",
            minimum=1,
            error_type=ExecutionBudgetValidationError,
        )

    positive_fields = (
        "max_clues",
        "max_visual_arms_per_clue",
        "max_total_retrieval_calls",
        "max_total_returned_rows",
        "max_unique_candidates",
        "max_evidence_records",
        "max_evidence_bytes",
        "per_channel_timeout_ms",
        "total_deadline_ms",
    )
    nonnegative_fields = (
        "max_optional_channels_per_clue",
        "max_videos_for_refinement",
        "max_clues_per_video",
        "max_rows_scored",
    )
    for name in positive_fields:
        _plain_int(
            getattr(profile, name),
            name,
            minimum=1,
            error_type=ExecutionBudgetValidationError,
        )
    for name in nonnegative_fields:
        _plain_int(
            getattr(profile, name),
            name,
            minimum=0,
            error_type=ExecutionBudgetValidationError,
        )
    if profile.total_deadline_ms < profile.per_channel_timeout_ms:
        raise ExecutionBudgetValidationError(
            "total_deadline_ms must be greater than or equal to per_channel_timeout_ms"
        )
    if (
        not isinstance(profile.canonical_digest, str)
        or _LOWER_SHA256_RE.fullmatch(profile.canonical_digest) is None
    ):
        raise ExecutionBudgetValidationError("canonical_digest must be lowercase 64-hex")
    if profile.canonical_digest != canonical_payload_sha256(profile.to_record()):
        raise ExecutionBudgetValidationError("canonical_digest does not match profile")


def locked_execution_budget_profile_v1() -> ExecutionBudgetProfileV1:
    """Return the exact human-locked experimental Phase 2A profile."""

    return ExecutionBudgetProfileV1.from_record(
        {
            "schema_version": 1,
            "budget_schema_version": BUDGET_SCHEMA_VERSION,
            "profile_id": LOCKED_PROFILE_ID,
            "budget_scope": BUDGET_SCOPE,
            "visual_arm_order": list(VISUAL_ARM_ORDER),
            "optional_channel_order": list(OPTIONAL_CHANNEL_ORDER),
            "max_clues": 3,
            "max_visual_arms_per_clue": 3,
            "max_optional_channels_per_clue": 1,
            "top_k_per_channel": {"arm1": 100, "arm2": 100, "arm3": 100, "ocr_b": 300},
            "max_total_retrieval_calls": 12,
            "max_total_returned_rows": 1800,
            "max_unique_candidates": 1800,
            "max_evidence_records": 1800,
            "max_evidence_bytes": 4194304,
            "max_videos_for_refinement": 5,
            "max_clues_per_video": 3,
            "max_rows_scored": 9480,
            "per_channel_timeout_ms": 10000,
            "total_deadline_ms": 120000,
            "canonical_digest": LOCKED_PROFILE_DIGEST,
        }
    )


@dataclass(frozen=True)
class ExecutionWorkItemV1:
    capability: str
    channel_id: str
    required: bool
    state: str
    call_count: int
    top_k: int | None
    timeout_ms: int | None
    returned_row_upper_bound: int
    evidence_record_upper_bound: int
    stop_reasons: tuple[str, ...]

    def to_record(self) -> dict[str, Any]:
        return {
            "capability": self.capability,
            "channel_id": self.channel_id,
            "required": self.required,
            "state": self.state,
            "call_count": self.call_count,
            "top_k": self.top_k,
            "timeout_ms": self.timeout_ms,
            "returned_row_upper_bound": self.returned_row_upper_bound,
            "evidence_record_upper_bound": self.evidence_record_upper_bound,
            "stop_reasons": list(self.stop_reasons),
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ExecutionWorkItemV1:
        if not isinstance(record, Mapping) or set(record) != _WORK_ITEM_FIELDS:
            raise ExecutionPlanValidationError(
                _fields_mismatch("work item", _WORK_ITEM_FIELDS, record)
                if isinstance(record, Mapping)
                else "work item must be an object"
            )
        reasons = _sequence(
            record["stop_reasons"], "work item stop_reasons", ExecutionPlanValidationError
        )
        return cls(
            capability=record["capability"],
            channel_id=record["channel_id"],
            required=record["required"],
            state=record["state"],
            call_count=record["call_count"],
            top_k=record["top_k"],
            timeout_ms=record["timeout_ms"],
            returned_row_upper_bound=record["returned_row_upper_bound"],
            evidence_record_upper_bound=record["evidence_record_upper_bound"],
            stop_reasons=tuple(reasons),
        )


@dataclass(frozen=True)
class ClueExecutionPlanV1:
    clue_id: str
    required: bool
    requested_intents: tuple[str, ...]
    status: str
    execution_work_items: tuple[ExecutionWorkItemV1, ...]
    planned_call_count: int
    returned_row_upper_bound: int
    evidence_record_upper_bound: int
    stop_reasons: tuple[str, ...]

    def to_record(self) -> dict[str, Any]:
        return {
            "clue_id": self.clue_id,
            "required": self.required,
            "requested_intents": list(self.requested_intents),
            "status": self.status,
            "execution_work_items": [item.to_record() for item in self.execution_work_items],
            "planned_call_count": self.planned_call_count,
            "returned_row_upper_bound": self.returned_row_upper_bound,
            "evidence_record_upper_bound": self.evidence_record_upper_bound,
            "stop_reasons": list(self.stop_reasons),
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ClueExecutionPlanV1:
        if not isinstance(record, Mapping) or set(record) != _CLUE_PLAN_FIELDS:
            raise ExecutionPlanValidationError(
                _fields_mismatch("clue plan", _CLUE_PLAN_FIELDS, record)
                if isinstance(record, Mapping)
                else "clue plan must be an object"
            )
        intents = _sequence(
            record["requested_intents"], "requested_intents", ExecutionPlanValidationError
        )
        items = _sequence(
            record["execution_work_items"],
            "execution_work_items",
            ExecutionPlanValidationError,
        )
        reasons = _sequence(
            record["stop_reasons"], "clue stop_reasons", ExecutionPlanValidationError
        )
        return cls(
            clue_id=record["clue_id"],
            required=record["required"],
            requested_intents=tuple(intents),
            status=record["status"],
            execution_work_items=tuple(ExecutionWorkItemV1.from_record(item) for item in items),
            planned_call_count=record["planned_call_count"],
            returned_row_upper_bound=record["returned_row_upper_bound"],
            evidence_record_upper_bound=record["evidence_record_upper_bound"],
            stop_reasons=tuple(reasons),
        )


@dataclass(frozen=True)
class DownstreamCapsV1:
    max_unique_candidates: int
    max_evidence_records: int
    max_evidence_bytes: int
    max_videos_for_refinement: int
    max_clues_per_video: int
    max_rows_scored: int

    def to_record(self) -> dict[str, Any]:
        return {
            "max_unique_candidates": self.max_unique_candidates,
            "max_evidence_records": self.max_evidence_records,
            "max_evidence_bytes": self.max_evidence_bytes,
            "max_videos_for_refinement": self.max_videos_for_refinement,
            "max_clues_per_video": self.max_clues_per_video,
            "max_rows_scored": self.max_rows_scored,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> DownstreamCapsV1:
        if not isinstance(record, Mapping) or set(record) != _DOWNSTREAM_CAP_FIELDS:
            raise ExecutionPlanValidationError(
                _fields_mismatch("downstream caps", _DOWNSTREAM_CAP_FIELDS, record)
                if isinstance(record, Mapping)
                else "downstream caps must be an object"
            )
        return cls(**{name: record[name] for name in _DOWNSTREAM_CAP_FIELDS})


@dataclass(frozen=True)
class UsageUpperBoundsV1:
    planned_clue_count: int
    planned_visual_calls: int
    planned_optional_calls: int
    planned_retrieval_calls: int
    returned_row_upper_bound: int
    evidence_record_upper_bound: int
    asr_requested_unavailable_count: int

    def to_record(self) -> dict[str, Any]:
        return {
            "planned_clue_count": self.planned_clue_count,
            "planned_visual_calls": self.planned_visual_calls,
            "planned_optional_calls": self.planned_optional_calls,
            "planned_retrieval_calls": self.planned_retrieval_calls,
            "returned_row_upper_bound": self.returned_row_upper_bound,
            "evidence_record_upper_bound": self.evidence_record_upper_bound,
            "asr_requested_unavailable_count": self.asr_requested_unavailable_count,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> UsageUpperBoundsV1:
        if not isinstance(record, Mapping) or set(record) != _USAGE_FIELDS:
            raise ExecutionPlanValidationError(
                _fields_mismatch("usage upper bounds", _USAGE_FIELDS, record)
                if isinstance(record, Mapping)
                else "usage upper bounds must be an object"
            )
        return cls(**{name: record[name] for name in _USAGE_FIELDS})


@dataclass(frozen=True)
class RawBaselineInvariantV1:
    execution_count_in_phase2a: int
    future_runtime_invocation_count: int
    owner: str
    per_clue_call_budget_included: bool
    unchanged: bool

    def to_record(self) -> dict[str, Any]:
        return {
            "execution_count_in_phase2a": self.execution_count_in_phase2a,
            "future_runtime_invocation_count": self.future_runtime_invocation_count,
            "owner": self.owner,
            "per_clue_call_budget_included": self.per_clue_call_budget_included,
            "unchanged": self.unchanged,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> RawBaselineInvariantV1:
        if not isinstance(record, Mapping) or set(record) != _RAW_BASELINE_FIELDS:
            raise ExecutionPlanValidationError(
                _fields_mismatch("raw baseline", _RAW_BASELINE_FIELDS, record)
                if isinstance(record, Mapping)
                else "raw baseline must be an object"
            )
        return cls(**{name: record[name] for name in _RAW_BASELINE_FIELDS})


@dataclass(frozen=True)
class ExecutionPlanEnvelopeV1:
    schema_version: int
    execution_plan_schema_version: str
    source_plan_digest: str
    source_plan_status: str
    capability_intent_digest: str
    capability_intent_status: str
    budget_profile_id: str
    budget_profile_digest: str
    planner_version: str
    capability_mapping_version: str
    budget_scope: str
    status: str
    requested_plan_intents: tuple[str, ...]
    clue_plans: tuple[ClueExecutionPlanV1, ...]
    downstream_caps: DownstreamCapsV1
    usage_upper_bounds: UsageUpperBoundsV1
    raw_baseline: RawBaselineInvariantV1
    stop_reasons: tuple[str, ...]
    warnings: tuple[str, ...]
    canonical_digest: str

    def to_record(self, *, include_digest: bool = True) -> dict[str, Any]:
        record = {
            "schema_version": self.schema_version,
            "execution_plan_schema_version": self.execution_plan_schema_version,
            "source_plan_digest": self.source_plan_digest,
            "source_plan_status": self.source_plan_status,
            "capability_intent_digest": self.capability_intent_digest,
            "capability_intent_status": self.capability_intent_status,
            "budget_profile_id": self.budget_profile_id,
            "budget_profile_digest": self.budget_profile_digest,
            "planner_version": self.planner_version,
            "capability_mapping_version": self.capability_mapping_version,
            "budget_scope": self.budget_scope,
            "status": self.status,
            "requested_plan_intents": list(self.requested_plan_intents),
            "clue_plans": [clue.to_record() for clue in self.clue_plans],
            "downstream_caps": self.downstream_caps.to_record(),
            "usage_upper_bounds": self.usage_upper_bounds.to_record(),
            "raw_baseline": self.raw_baseline.to_record(),
            "stop_reasons": list(self.stop_reasons),
            "warnings": list(self.warnings),
        }
        if include_digest:
            record["canonical_digest"] = self.canonical_digest
        return record

    def canonical_bytes(self, *, include_digest: bool = True) -> bytes:
        return canonical_json_bytes(self.to_record(include_digest=include_digest))

    def validate(
        self,
        *,
        source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any],
        capability_intents: CapabilityIntentEnvelopeV1 | Mapping[str, Any],
        budget_profile: ExecutionBudgetProfileV1 | Mapping[str, Any],
    ) -> None:
        validate_execution_plan_envelope_v1(
            self,
            source_plan=source_plan,
            capability_intents=capability_intents,
            budget_profile=budget_profile,
        )

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, Any],
        *,
        source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any],
        capability_intents: CapabilityIntentEnvelopeV1 | Mapping[str, Any],
        budget_profile: ExecutionBudgetProfileV1 | Mapping[str, Any],
    ) -> ExecutionPlanEnvelopeV1:
        if not isinstance(record, Mapping) or set(record) != _PLAN_FIELDS:
            raise ExecutionPlanValidationError(
                _fields_mismatch("execution plan", _PLAN_FIELDS, record)
                if isinstance(record, Mapping)
                else "execution plan must be an object"
            )
        plan_intents = _sequence(
            record["requested_plan_intents"],
            "requested_plan_intents",
            ExecutionPlanValidationError,
        )
        raw_clues = _sequence(record["clue_plans"], "clue_plans", ExecutionPlanValidationError)
        stop_reasons = _sequence(
            record["stop_reasons"], "stop_reasons", ExecutionPlanValidationError
        )
        warnings = _sequence(record["warnings"], "warnings", ExecutionPlanValidationError)
        plan = cls(
            schema_version=record["schema_version"],
            execution_plan_schema_version=record["execution_plan_schema_version"],
            source_plan_digest=record["source_plan_digest"],
            source_plan_status=record["source_plan_status"],
            capability_intent_digest=record["capability_intent_digest"],
            capability_intent_status=record["capability_intent_status"],
            budget_profile_id=record["budget_profile_id"],
            budget_profile_digest=record["budget_profile_digest"],
            planner_version=record["planner_version"],
            capability_mapping_version=record["capability_mapping_version"],
            budget_scope=record["budget_scope"],
            status=record["status"],
            requested_plan_intents=tuple(plan_intents),
            clue_plans=tuple(ClueExecutionPlanV1.from_record(clue) for clue in raw_clues),
            downstream_caps=DownstreamCapsV1.from_record(record["downstream_caps"]),
            usage_upper_bounds=UsageUpperBoundsV1.from_record(record["usage_upper_bounds"]),
            raw_baseline=RawBaselineInvariantV1.from_record(record["raw_baseline"]),
            stop_reasons=tuple(stop_reasons),
            warnings=tuple(warnings),
            canonical_digest=record["canonical_digest"],
        )
        plan.validate(
            source_plan=source_plan,
            capability_intents=capability_intents,
            budget_profile=budget_profile,
        )
        return plan


@dataclass(frozen=True)
class _ClueDemandV1:
    clue_id: str
    required: bool
    requested_intents: tuple[str, ...]


def _authorized_item(
    *, capability: str, channel_id: str, required: bool, profile: ExecutionBudgetProfileV1
) -> ExecutionWorkItemV1:
    top_k = profile.top_k_per_channel[channel_id]
    return ExecutionWorkItemV1(
        capability=capability,
        channel_id=channel_id,
        required=required,
        state=AUTHORIZED,
        call_count=1,
        top_k=top_k,
        timeout_ms=profile.per_channel_timeout_ms,
        returned_row_upper_bound=top_k,
        evidence_record_upper_bound=top_k,
        stop_reasons=(),
    )


def _zero_item(
    *,
    capability: str,
    channel_id: str,
    required: bool,
    state: str,
    reasons: tuple[str, ...],
) -> ExecutionWorkItemV1:
    return ExecutionWorkItemV1(
        capability=capability,
        channel_id=channel_id,
        required=required,
        state=state,
        call_count=0,
        top_k=None,
        timeout_ms=None,
        returned_row_upper_bound=0,
        evidence_record_upper_bound=0,
        stop_reasons=reasons,
    )


def _cap_reasons(
    *, calls: int, rows: int, evidence: int, profile: ExecutionBudgetProfileV1
) -> tuple[str, ...]:
    reasons: set[str] = set()
    if calls > profile.max_total_retrieval_calls:
        reasons.add(TOTAL_CALL_CAP_EXCEEDED)
    if rows > profile.max_total_returned_rows:
        reasons.add(RETURNED_ROW_CAP_EXCEEDED)
    if rows > profile.max_unique_candidates:
        reasons.add(UNIQUE_CANDIDATE_CAP_EXCEEDED)
    if evidence > profile.max_evidence_records:
        reasons.add(EVIDENCE_RECORD_CAP_EXCEEDED)
    return _canonical_codes(reasons, STOP_REASON_ORDER)


def _clue_plan(
    demand: _ClueDemandV1,
    *,
    status: str,
    items: tuple[ExecutionWorkItemV1, ...] = (),
    reasons: tuple[str, ...] = (),
) -> ClueExecutionPlanV1:
    return ClueExecutionPlanV1(
        clue_id=demand.clue_id,
        required=demand.required,
        requested_intents=demand.requested_intents,
        status=status,
        execution_work_items=items,
        planned_call_count=sum(item.call_count for item in items),
        returned_row_upper_bound=sum(item.returned_row_upper_bound for item in items),
        evidence_record_upper_bound=sum(item.evidence_record_upper_bound for item in items),
        stop_reasons=reasons,
    )


def _usage(clue_plans: tuple[ClueExecutionPlanV1, ...]) -> UsageUpperBoundsV1:
    items = tuple(item for clue in clue_plans for item in clue.execution_work_items)
    return UsageUpperBoundsV1(
        planned_clue_count=sum(clue.status in {AUTHORIZED, PARTIAL} for clue in clue_plans),
        planned_visual_calls=sum(item.call_count for item in items if item.capability == "visual"),
        planned_optional_calls=sum(item.call_count for item in items if item.capability == "ocr"),
        planned_retrieval_calls=sum(item.call_count for item in items),
        returned_row_upper_bound=sum(item.returned_row_upper_bound for item in items),
        evidence_record_upper_bound=sum(item.evidence_record_upper_bound for item in items),
        asr_requested_unavailable_count=sum(item.state == REQUESTED_UNAVAILABLE for item in items),
    )


def _downstream_caps(profile: ExecutionBudgetProfileV1) -> DownstreamCapsV1:
    return DownstreamCapsV1(
        max_unique_candidates=profile.max_unique_candidates,
        max_evidence_records=profile.max_evidence_records,
        max_evidence_bytes=profile.max_evidence_bytes,
        max_videos_for_refinement=profile.max_videos_for_refinement,
        max_clues_per_video=profile.max_clues_per_video,
        max_rows_scored=profile.max_rows_scored,
    )


def _raw_baseline() -> RawBaselineInvariantV1:
    return RawBaselineInvariantV1(**RAW_BASELINE_RECORD)


def _make_plan(
    *,
    source_plan_digest: str,
    source_plan_status: str,
    capability_intent_digest: str,
    capability_intent_status: str,
    requested_plan_intents: tuple[str, ...],
    clue_plans: tuple[ClueExecutionPlanV1, ...],
    status: str,
    stop_reasons: tuple[str, ...],
    warnings: tuple[str, ...],
    profile: ExecutionBudgetProfileV1,
) -> ExecutionPlanEnvelopeV1:
    plan = ExecutionPlanEnvelopeV1(
        schema_version=SCHEMA_VERSION,
        execution_plan_schema_version=EXECUTION_PLAN_SCHEMA_VERSION,
        source_plan_digest=source_plan_digest,
        source_plan_status=source_plan_status,
        capability_intent_digest=capability_intent_digest,
        capability_intent_status=capability_intent_status,
        budget_profile_id=profile.profile_id,
        budget_profile_digest=profile.canonical_digest,
        planner_version=PLANNER_VERSION,
        capability_mapping_version=CAPABILITY_MAPPING_VERSION,
        budget_scope=BUDGET_SCOPE,
        status=status,
        requested_plan_intents=requested_plan_intents,
        clue_plans=clue_plans,
        downstream_caps=_downstream_caps(profile),
        usage_upper_bounds=_usage(clue_plans),
        raw_baseline=_raw_baseline(),
        stop_reasons=stop_reasons,
        warnings=warnings,
        canonical_digest="",
    )
    return replace(plan, canonical_digest=canonical_payload_sha256(plan.to_record()))


def _plan_demands_v1(
    *,
    source_plan_digest: str,
    source_plan_status: str,
    capability_intent_digest: str,
    capability_intent_status: str,
    requested_plan_intents: tuple[str, ...],
    demands: tuple[_ClueDemandV1, ...],
    profile: ExecutionBudgetProfileV1,
) -> ExecutionPlanEnvelopeV1:
    """Allocate validated demands; kept separate for future optional-clue policy tests."""

    warnings = (SOURCE_PLAN_PARTIAL_COVERAGE,) if capability_intent_status == INTENT_PARTIAL else ()
    raw_reason = {
        INTENT_RAW_ONLY: SOURCE_PLAN_RAW_ONLY,
        SOURCE_FAILED: SOURCE_PLAN_FAILED,
        DETECTOR_FAILED: INTENT_DETECTOR_FAILED,
    }.get(capability_intent_status)
    if raw_reason is not None:
        return _make_plan(
            source_plan_digest=source_plan_digest,
            source_plan_status=source_plan_status,
            capability_intent_digest=capability_intent_digest,
            capability_intent_status=capability_intent_status,
            requested_plan_intents=requested_plan_intents,
            clue_plans=(),
            status=RAW_ONLY,
            stop_reasons=(raw_reason,),
            warnings=(),
            profile=profile,
        )

    required = tuple(demand for demand in demands if demand.required)
    if len(required) > profile.max_clues:
        reasons = (REQUIRED_CLUES_EXCEED_CAP,)
        refused_clues = tuple(
            _clue_plan(demand, status=REFUSED, reasons=reasons) for demand in demands
        )
        return _make_plan(
            source_plan_digest=source_plan_digest,
            source_plan_status=source_plan_status,
            capability_intent_digest=capability_intent_digest,
            capability_intent_status=capability_intent_status,
            requested_plan_intents=requested_plan_intents,
            clue_plans=refused_clues,
            status=REFUSED,
            stop_reasons=reasons,
            warnings=warnings,
            profile=profile,
        )

    required_ids = {demand.clue_id for demand in required}
    remaining_slots = profile.max_clues - len(required)
    selected_optional = tuple(demand for demand in demands if not demand.required)[:remaining_slots]
    selected_ids = required_ids | {demand.clue_id for demand in selected_optional}

    required_visual = sum("visual" in demand.requested_intents for demand in required)
    refusal_reasons: set[str] = set()
    if required_visual and profile.max_visual_arms_per_clue < len(VISUAL_ARM_ORDER):
        refusal_reasons.add(VISUAL_ARM_CAP_INSUFFICIENT)
    visual_rows_per_clue = sum(profile.top_k_per_channel[arm] for arm in VISUAL_ARM_ORDER)
    refusal_reasons.update(
        _cap_reasons(
            calls=required_visual * len(VISUAL_ARM_ORDER),
            rows=required_visual * visual_rows_per_clue,
            evidence=required_visual * visual_rows_per_clue,
            profile=profile,
        )
    )
    if refusal_reasons:
        reasons = _canonical_codes(refusal_reasons, STOP_REASON_ORDER)
        refused_clues = tuple(
            _clue_plan(demand, status=REFUSED, reasons=reasons) for demand in demands
        )
        return _make_plan(
            source_plan_digest=source_plan_digest,
            source_plan_status=source_plan_status,
            capability_intent_digest=capability_intent_digest,
            capability_intent_status=capability_intent_status,
            requested_plan_intents=requested_plan_intents,
            clue_plans=refused_clues,
            status=REFUSED,
            stop_reasons=reasons,
            warnings=warnings,
            profile=profile,
        )

    items_by_clue: dict[str, list[ExecutionWorkItemV1]] = {demand.clue_id: [] for demand in demands}
    reasons_by_clue: dict[str, set[str]] = {demand.clue_id: set() for demand in demands}
    omitted_ids: set[str] = set()
    total_calls = 0
    total_rows = 0
    total_evidence = 0

    for demand in demands:
        if demand.clue_id not in selected_ids:
            omitted_ids.add(demand.clue_id)
            reasons_by_clue[demand.clue_id].add(OPTIONAL_CLUES_OMITTED)
            continue
        if "visual" not in demand.requested_intents:
            continue
        candidate_calls = total_calls + len(VISUAL_ARM_ORDER)
        candidate_rows = total_rows + visual_rows_per_clue
        candidate_evidence = total_evidence + visual_rows_per_clue
        visual_cap_reasons = _cap_reasons(
            calls=candidate_calls,
            rows=candidate_rows,
            evidence=candidate_evidence,
            profile=profile,
        )
        if profile.max_visual_arms_per_clue < len(VISUAL_ARM_ORDER) or visual_cap_reasons:
            # Required visual feasibility was reserved above, so only optional clues reach here.
            omitted_ids.add(demand.clue_id)
            reasons_by_clue[demand.clue_id].add(OPTIONAL_CLUES_OMITTED)
            reasons_by_clue[demand.clue_id].update(visual_cap_reasons)
            continue
        for arm in VISUAL_ARM_ORDER:
            items_by_clue[demand.clue_id].append(
                _authorized_item(
                    capability="visual", channel_id=arm, required=demand.required, profile=profile
                )
            )
        total_calls = candidate_calls
        total_rows = candidate_rows
        total_evidence = candidate_evidence

    # OCR is optional executable work: required clues first, then optional clues.
    for demand in tuple(d for d in demands if d.required) + tuple(
        d for d in demands if not d.required
    ):
        if demand.clue_id in omitted_ids or "ocr" not in demand.requested_intents:
            continue
        ocr_top_k = profile.top_k_per_channel["ocr_b"]
        ocr_cap_reasons = _cap_reasons(
            calls=total_calls + 1,
            rows=total_rows + ocr_top_k,
            evidence=total_evidence + ocr_top_k,
            profile=profile,
        )
        if profile.max_optional_channels_per_clue < 1 or ocr_cap_reasons:
            reasons = _canonical_codes({OCR_OPTIONAL_OMITTED, *ocr_cap_reasons}, STOP_REASON_ORDER)
            items_by_clue[demand.clue_id].append(
                _zero_item(
                    capability="ocr",
                    channel_id="ocr_b",
                    required=demand.required,
                    state=OMITTED_OPTIONAL,
                    reasons=reasons,
                )
            )
            reasons_by_clue[demand.clue_id].update(reasons)
            continue
        items_by_clue[demand.clue_id].append(
            _authorized_item(
                capability="ocr", channel_id="ocr_b", required=demand.required, profile=profile
            )
        )
        total_calls += 1
        total_rows += ocr_top_k
        total_evidence += ocr_top_k

    for demand in demands:
        if demand.clue_id in omitted_ids or "asr" not in demand.requested_intents:
            continue
        reasons = (ASR_EXECUTION_UNAVAILABLE,)
        items_by_clue[demand.clue_id].append(
            _zero_item(
                capability="asr",
                channel_id="asr",
                required=demand.required,
                state=REQUESTED_UNAVAILABLE,
                reasons=reasons,
            )
        )
        reasons_by_clue[demand.clue_id].update(reasons)

    clue_plans: list[ClueExecutionPlanV1] = []
    for demand in demands:
        reasons = _canonical_codes(reasons_by_clue[demand.clue_id], STOP_REASON_ORDER)
        if demand.clue_id in omitted_ids:
            clue_plans.append(_clue_plan(demand, status=OMITTED_OPTIONAL, reasons=reasons))
            continue
        items = tuple(items_by_clue[demand.clue_id])
        clue_plans.append(
            _clue_plan(
                demand,
                status=PARTIAL if reasons else AUTHORIZED,
                items=items,
                reasons=reasons,
            )
        )

    plan_reasons = _canonical_codes(
        {reason for reasons in reasons_by_clue.values() for reason in reasons},
        STOP_REASON_ORDER,
    )
    status = PARTIAL if plan_reasons else COMPLETE
    return _make_plan(
        source_plan_digest=source_plan_digest,
        source_plan_status=source_plan_status,
        capability_intent_digest=capability_intent_digest,
        capability_intent_status=capability_intent_status,
        requested_plan_intents=requested_plan_intents,
        clue_plans=tuple(clue_plans),
        status=status,
        stop_reasons=plan_reasons,
        warnings=warnings,
        profile=profile,
    )


def _validated_source(
    source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any],
) -> QueryPlanEnvelopeV2:
    try:
        if isinstance(source_plan, QueryPlanEnvelopeV2):
            source_plan.validate()
            return source_plan
        if isinstance(source_plan, Mapping):
            return QueryPlanEnvelopeV2.from_record(source_plan)
    except QueryPlanValidationError as exc:
        raise Phase2AInputError("INVALID_SOURCE_PLAN") from exc
    raise Phase2AInputError("INVALID_SOURCE_PLAN")


def _validated_intents(
    capability_intents: CapabilityIntentEnvelopeV1 | Mapping[str, Any],
    *,
    source_plan: QueryPlanEnvelopeV2,
) -> CapabilityIntentEnvelopeV1:
    try:
        if isinstance(capability_intents, CapabilityIntentEnvelopeV1):
            capability_intents.validate(source_plan)
            validated = capability_intents
        elif isinstance(capability_intents, Mapping):
            validated = CapabilityIntentEnvelopeV1.from_record(
                capability_intents, source_plan=source_plan
            )
        else:
            raise Phase2AInputError("INVALID_CAPABILITY_INTENT")
    except CapabilityIntentValidationError as exc:
        raise Phase2AInputError("INVALID_CAPABILITY_INTENT") from exc
    if validated.status in {INTENT_COMPLETE, INTENT_PARTIAL} and any(
        source_clue.required
        and not next(record.enabled for record in intent_set.intents if record.intent == "visual")
        for source_clue, intent_set in zip(
            source_plan.semantic_clues, validated.clue_intents, strict=True
        )
    ):
        raise Phase2AInputError("INVALID_CAPABILITY_INTENT")
    return validated


def _validated_profile(
    profile: ExecutionBudgetProfileV1 | Mapping[str, Any],
) -> ExecutionBudgetProfileV1:
    try:
        if isinstance(profile, ExecutionBudgetProfileV1):
            profile.validate()
            return profile
        if isinstance(profile, Mapping):
            return ExecutionBudgetProfileV1.from_record(profile)
    except ExecutionBudgetValidationError as exc:
        raise Phase2AInputError("INVALID_BUDGET_PROFILE") from exc
    raise Phase2AInputError("INVALID_BUDGET_PROFILE")


def _requested_intents(records: Sequence[Any]) -> tuple[str, ...]:
    return tuple(record.intent for record in records if record.enabled)


def _demands_from_upstream(
    source: QueryPlanEnvelopeV2, intents: CapabilityIntentEnvelopeV1
) -> tuple[_ClueDemandV1, ...]:
    if intents.status not in {INTENT_COMPLETE, INTENT_PARTIAL}:
        return ()
    return tuple(
        _ClueDemandV1(
            clue_id=source_clue.clue_id,
            required=source_clue.required,
            requested_intents=_requested_intents(intent_set.intents),
        )
        for source_clue, intent_set in zip(source.semantic_clues, intents.clue_intents, strict=True)
    )


def plan_execution_v1(
    source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any],
    capability_intents: CapabilityIntentEnvelopeV1 | Mapping[str, Any],
    budget_profile: ExecutionBudgetProfileV1 | Mapping[str, Any],
) -> ExecutionPlanEnvelopeV1:
    """Authorize one canonical bounded supplemental work plan without executing it."""

    source = _validated_source(source_plan)
    intents = _validated_intents(capability_intents, source_plan=source)
    profile = _validated_profile(budget_profile)
    plan = _plan_demands_v1(
        source_plan_digest=source.canonical_digest,
        source_plan_status=source.status,
        capability_intent_digest=intents.canonical_digest,
        capability_intent_status=intents.status,
        requested_plan_intents=_requested_intents(intents.plan_intents),
        demands=_demands_from_upstream(source, intents),
        profile=profile,
    )
    plan.validate(
        source_plan=source,
        capability_intents=intents,
        budget_profile=profile,
    )
    return plan


def plan_execution(
    source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any],
    capability_intents: CapabilityIntentEnvelopeV1 | Mapping[str, Any],
    budget_profile: ExecutionBudgetProfileV1 | Mapping[str, Any],
) -> ExecutionPlanEnvelopeV1:
    """Concise public alias for execution-planner-v1."""

    return plan_execution_v1(source_plan, capability_intents, budget_profile)


def _validate_work_item(
    item: ExecutionWorkItemV1,
    *,
    clue: ClueExecutionPlanV1,
    profile: ExecutionBudgetProfileV1,
) -> None:
    if not isinstance(item.capability, str) or item.capability not in WORK_ITEM_CAPABILITIES:
        raise ExecutionPlanValidationError("unknown work-item capability")
    if not isinstance(item.channel_id, str) or item.channel_id not in WORK_ITEM_CHANNELS:
        raise ExecutionPlanValidationError("unknown work-item channel")
    expected_capability = {
        "arm1": "visual",
        "arm2": "visual",
        "arm3": "visual",
        "ocr_b": "ocr",
        "asr": "asr",
    }[item.channel_id]
    if item.capability != expected_capability:
        raise ExecutionPlanValidationError("capability/channel mapping mismatch")
    if item.capability not in clue.requested_intents:
        raise ExecutionPlanValidationError("work item was not requested by the clue")
    if item.required is not clue.required:
        raise ExecutionPlanValidationError("work-item required flag mismatch")
    if not isinstance(item.state, str) or item.state not in WORK_ITEM_STATE_ORDER:
        raise ExecutionPlanValidationError("unknown work-item state")
    _validate_codes(
        item.stop_reasons,
        registry=STOP_REASONS,
        order=STOP_REASON_ORDER,
        name="work-item stop_reasons",
    )
    for name in ("call_count", "returned_row_upper_bound", "evidence_record_upper_bound"):
        _plain_int(getattr(item, name), name, minimum=0, error_type=ExecutionPlanValidationError)
    if item.state == AUTHORIZED:
        if item.channel_id == "asr":
            raise ExecutionPlanValidationError("ASR execution is not authorized")
        if item.call_count != 1:
            raise ExecutionPlanValidationError("authorized work must have one call")
        expected_top_k = profile.top_k_per_channel[item.channel_id]
        if type(item.top_k) is not int or item.top_k != expected_top_k:
            raise ExecutionPlanValidationError("authorized work has wrong top_k")
        if type(item.timeout_ms) is not int or item.timeout_ms != profile.per_channel_timeout_ms:
            raise ExecutionPlanValidationError("authorized work has wrong timeout")
        if (
            item.returned_row_upper_bound != expected_top_k
            or item.evidence_record_upper_bound != expected_top_k
        ):
            raise ExecutionPlanValidationError("authorized work has wrong row/evidence bounds")
        if item.stop_reasons:
            raise ExecutionPlanValidationError("authorized work cannot have stop reasons")
    else:
        if item.call_count != 0 or item.top_k is not None or item.timeout_ms is not None:
            raise ExecutionPlanValidationError("non-authorized work must use canonical zero shape")
        if item.returned_row_upper_bound != 0 or item.evidence_record_upper_bound != 0:
            raise ExecutionPlanValidationError("non-authorized work must have zero bounds")
        if item.state == OMITTED_OPTIONAL:
            if item.capability != "ocr" or OCR_OPTIONAL_OMITTED not in item.stop_reasons:
                raise ExecutionPlanValidationError("omitted_optional is reserved for OCR work")
        elif item.capability != "asr" or item.stop_reasons != (ASR_EXECUTION_UNAVAILABLE,):
            raise ExecutionPlanValidationError("requested_unavailable is reserved for ASR")


def _validate_clue_plan(
    clue: ClueExecutionPlanV1,
    *,
    expected_demand: _ClueDemandV1,
    profile: ExecutionBudgetProfileV1,
) -> None:
    if not isinstance(clue.clue_id, str) or clue.clue_id != expected_demand.clue_id:
        raise ExecutionPlanValidationError("clue ID/order mismatch")
    if type(clue.required) is not bool or clue.required is not expected_demand.required:
        raise ExecutionPlanValidationError("clue required flag mismatch")
    if clue.requested_intents != expected_demand.requested_intents:
        raise ExecutionPlanValidationError("wrong requested intents")
    if not isinstance(clue.status, str) or clue.status not in CLUE_STATUS_ORDER:
        raise ExecutionPlanValidationError("unknown clue status")
    if not isinstance(clue.execution_work_items, tuple):
        raise ExecutionPlanValidationError("execution_work_items must be stored as a tuple")
    _validate_codes(
        clue.stop_reasons,
        registry=STOP_REASONS,
        order=STOP_REASON_ORDER,
        name="clue stop_reasons",
    )
    channel_ids = tuple(item.channel_id for item in clue.execution_work_items)
    if len(set(channel_ids)) != len(channel_ids):
        raise ExecutionPlanValidationError("duplicate work item")
    if channel_ids != tuple(
        channel for channel in WORK_ITEM_CHANNEL_ORDER if channel in channel_ids
    ):
        raise ExecutionPlanValidationError("work-item order mismatch")
    for item in clue.execution_work_items:
        if not isinstance(item, ExecutionWorkItemV1):
            raise ExecutionPlanValidationError("invalid work item object")
        _validate_work_item(item, clue=clue, profile=profile)
    for name in (
        "planned_call_count",
        "returned_row_upper_bound",
        "evidence_record_upper_bound",
    ):
        _plain_int(getattr(clue, name), name, minimum=0, error_type=ExecutionPlanValidationError)
    if clue.status in {OMITTED_OPTIONAL, REFUSED} and clue.execution_work_items:
        raise ExecutionPlanValidationError("omitted/refused clue cannot carry work items")
    if clue.status == OMITTED_OPTIONAL and clue.required:
        raise ExecutionPlanValidationError("required clue cannot be omitted")

    calls = sum(item.call_count for item in clue.execution_work_items)
    rows = sum(item.returned_row_upper_bound for item in clue.execution_work_items)
    evidence = sum(item.evidence_record_upper_bound for item in clue.execution_work_items)
    if clue.planned_call_count != calls:
        raise ExecutionPlanValidationError("clue planned_call_count mismatch")
    if clue.returned_row_upper_bound != rows:
        raise ExecutionPlanValidationError("clue returned-row total mismatch")
    if clue.evidence_record_upper_bound != evidence:
        raise ExecutionPlanValidationError("clue evidence total mismatch")
    expected_reasons = _canonical_codes(
        {reason for item in clue.execution_work_items for reason in item.stop_reasons}
        | ({OPTIONAL_CLUES_OMITTED} if clue.status == OMITTED_OPTIONAL else set())
        | (set(clue.stop_reasons) if clue.status == REFUSED else set()),
        STOP_REASON_ORDER,
    )
    if clue.status == OMITTED_OPTIONAL:
        if OPTIONAL_CLUES_OMITTED not in clue.stop_reasons:
            raise ExecutionPlanValidationError("omitted optional clue requires its stable reason")
    elif clue.status != REFUSED and clue.stop_reasons != expected_reasons:
        raise ExecutionPlanValidationError("clue stop reasons do not match work items")
    if clue.status == AUTHORIZED and clue.stop_reasons:
        raise ExecutionPlanValidationError("authorized clue cannot have stop reasons")
    if clue.status == PARTIAL and not clue.stop_reasons:
        raise ExecutionPlanValidationError("partial clue requires a stop reason")

    visual_channels = tuple(
        item.channel_id
        for item in clue.execution_work_items
        if item.capability == "visual" and item.state == AUTHORIZED
    )
    if clue.status in {AUTHORIZED, PARTIAL} and "visual" in clue.requested_intents:
        if visual_channels != VISUAL_ARM_ORDER:
            raise ExecutionPlanValidationError("selected visual clue must have all three arms")
    elif visual_channels:
        raise ExecutionPlanValidationError("unselected clue cannot carry visual work")
    if len(visual_channels) > profile.max_visual_arms_per_clue:
        raise ExecutionPlanValidationError("visual arm cap exceeded")
    authorized_optional = sum(
        item.state == AUTHORIZED and item.capability == "ocr" for item in clue.execution_work_items
    )
    if authorized_optional > profile.max_optional_channels_per_clue:
        raise ExecutionPlanValidationError("optional channel cap exceeded")


def validate_execution_plan_envelope_v1(
    envelope_or_record: ExecutionPlanEnvelopeV1 | Mapping[str, Any],
    *,
    source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any],
    capability_intents: CapabilityIntentEnvelopeV1 | Mapping[str, Any],
    budget_profile: ExecutionBudgetProfileV1 | Mapping[str, Any],
) -> None:
    """Reject detached, malformed, over-cap, or noncanonical external plans."""

    if isinstance(envelope_or_record, Mapping) and not isinstance(
        envelope_or_record, ExecutionPlanEnvelopeV1
    ):
        ExecutionPlanEnvelopeV1.from_record(
            envelope_or_record,
            source_plan=source_plan,
            capability_intents=capability_intents,
            budget_profile=budget_profile,
        )
        return
    if not isinstance(envelope_or_record, ExecutionPlanEnvelopeV1):
        raise ExecutionPlanValidationError("execution plan must be an object or mapping")
    plan = envelope_or_record
    try:
        source = _validated_source(source_plan)
        intents = _validated_intents(capability_intents, source_plan=source)
        profile = _validated_profile(budget_profile)
    except Phase2AInputError as exc:
        raise ExecutionPlanValidationError(exc.code) from exc

    if type(plan.schema_version) is not int or plan.schema_version != SCHEMA_VERSION:
        raise ExecutionPlanValidationError("schema_version must be exact integer 1")
    expected_versions = {
        "execution_plan_schema_version": EXECUTION_PLAN_SCHEMA_VERSION,
        "planner_version": PLANNER_VERSION,
        "capability_mapping_version": CAPABILITY_MAPPING_VERSION,
        "budget_scope": BUDGET_SCOPE,
    }
    for name, expected in expected_versions.items():
        if getattr(plan, name) != expected:
            raise ExecutionPlanValidationError(f"{name} mismatch")
    if not isinstance(plan.status, str) or plan.status not in PLAN_STATUS_ORDER:
        raise ExecutionPlanValidationError("unknown planner status")
    for name in (
        "source_plan_digest",
        "capability_intent_digest",
        "budget_profile_digest",
        "canonical_digest",
    ):
        value = getattr(plan, name)
        if not isinstance(value, str) or _LOWER_SHA256_RE.fullmatch(value) is None:
            raise ExecutionPlanValidationError(f"{name} must be lowercase 64-hex")
    bindings = {
        "source_plan_digest": source.canonical_digest,
        "source_plan_status": source.status,
        "capability_intent_digest": intents.canonical_digest,
        "capability_intent_status": intents.status,
        "budget_profile_id": profile.profile_id,
        "budget_profile_digest": profile.canonical_digest,
    }
    for name, expected in bindings.items():
        if getattr(plan, name) != expected:
            raise ExecutionPlanValidationError(f"{name} binding mismatch")
    if not isinstance(plan.requested_plan_intents, tuple):
        raise ExecutionPlanValidationError("requested_plan_intents must be stored as a tuple")
    expected_plan_intents = _requested_intents(intents.plan_intents)
    if plan.requested_plan_intents != expected_plan_intents:
        raise ExecutionPlanValidationError("wrong requested plan intents")
    if not isinstance(plan.clue_plans, tuple):
        raise ExecutionPlanValidationError("clue_plans must be stored as a tuple")
    _validate_codes(
        plan.stop_reasons,
        registry=STOP_REASONS,
        order=STOP_REASON_ORDER,
        name="stop_reasons",
    )
    _validate_codes(plan.warnings, registry=WARNINGS, order=WARNING_ORDER, name="warnings")
    if plan.raw_baseline.to_record() != RAW_BASELINE_RECORD:
        raise ExecutionPlanValidationError("raw baseline object mutation")
    _plain_int(
        plan.raw_baseline.execution_count_in_phase2a,
        "execution_count_in_phase2a",
        minimum=0,
        error_type=ExecutionPlanValidationError,
    )
    _plain_int(
        plan.raw_baseline.future_runtime_invocation_count,
        "future_runtime_invocation_count",
        minimum=0,
        error_type=ExecutionPlanValidationError,
    )
    if not isinstance(plan.raw_baseline.owner, str):
        raise ExecutionPlanValidationError("raw baseline owner must be a string")
    if type(plan.raw_baseline.per_clue_call_budget_included) is not bool:
        raise ExecutionPlanValidationError("raw baseline budget flag must be a boolean")
    if type(plan.raw_baseline.unchanged) is not bool:
        raise ExecutionPlanValidationError("raw baseline unchanged flag must be a boolean")
    if plan.downstream_caps.to_record() != _downstream_caps(profile).to_record():
        raise ExecutionPlanValidationError("downstream cap mismatch")
    for name, value in plan.downstream_caps.to_record().items():
        _plain_int(value, name, minimum=0, error_type=ExecutionPlanValidationError)

    demands = _demands_from_upstream(source, intents)
    expected_raw_reason = {
        INTENT_RAW_ONLY: SOURCE_PLAN_RAW_ONLY,
        SOURCE_FAILED: SOURCE_PLAN_FAILED,
        DETECTOR_FAILED: INTENT_DETECTOR_FAILED,
    }.get(intents.status)
    if expected_raw_reason is not None:
        if (
            plan.status != RAW_ONLY
            or plan.clue_plans
            or plan.stop_reasons != (expected_raw_reason,)
        ):
            raise ExecutionPlanValidationError("raw_only status mapping mismatch")
        if plan.warnings:
            raise ExecutionPlanValidationError("raw_only plan cannot carry warnings")
    else:
        expected_clue_ids = tuple(demand.clue_id for demand in demands)
        actual_clue_ids = tuple(clue.clue_id for clue in plan.clue_plans)
        if len(set(actual_clue_ids)) != len(actual_clue_ids):
            raise ExecutionPlanValidationError("duplicate clue ID")
        if actual_clue_ids != expected_clue_ids:
            raise ExecutionPlanValidationError("clue order or required clue coverage mismatch")
        for clue, demand in zip(plan.clue_plans, demands, strict=True):
            _validate_clue_plan(clue, expected_demand=demand, profile=profile)
        if plan.status in {COMPLETE, PARTIAL} and any(
            clue.required and clue.status not in {AUTHORIZED, PARTIAL} for clue in plan.clue_plans
        ):
            raise ExecutionPlanValidationError("silent missing required clue")
        expected_warning = (
            (SOURCE_PLAN_PARTIAL_COVERAGE,) if intents.status == INTENT_PARTIAL else ()
        )
        if plan.warnings != expected_warning:
            raise ExecutionPlanValidationError("source-partial warning mismatch")

    expected_usage = _usage(plan.clue_plans)
    if plan.usage_upper_bounds.to_record() != expected_usage.to_record():
        raise ExecutionPlanValidationError("usage totals inconsistent with work items")
    for name, value in plan.usage_upper_bounds.to_record().items():
        _plain_int(value, name, minimum=0, error_type=ExecutionPlanValidationError)
    usage = plan.usage_upper_bounds
    if usage.planned_clue_count > profile.max_clues:
        raise ExecutionPlanValidationError("max_clues exceeded")
    if usage.planned_retrieval_calls > profile.max_total_retrieval_calls:
        raise ExecutionPlanValidationError("total call cap exceeded")
    if usage.returned_row_upper_bound > profile.max_total_returned_rows:
        raise ExecutionPlanValidationError("returned row cap exceeded")
    if usage.returned_row_upper_bound > profile.max_unique_candidates:
        raise ExecutionPlanValidationError("unique candidate cap exceeded")
    if usage.evidence_record_upper_bound > profile.max_evidence_records:
        raise ExecutionPlanValidationError("evidence record cap exceeded")

    expected_plan = _plan_demands_v1(
        source_plan_digest=source.canonical_digest,
        source_plan_status=source.status,
        capability_intent_digest=intents.canonical_digest,
        capability_intent_status=intents.status,
        requested_plan_intents=expected_plan_intents,
        demands=demands,
        profile=profile,
    )
    if plan.to_record() != expected_plan.to_record():
        raise ExecutionPlanValidationError("plan does not match deterministic allocation policy")
    if plan.canonical_digest != canonical_payload_sha256(plan.to_record()):
        raise ExecutionPlanValidationError("canonical_digest does not match canonical payload")
