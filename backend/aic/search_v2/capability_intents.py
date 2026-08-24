"""Pure deterministic Search V2 Phase 1C capability-intent sidecar.

The detector consumes an exact validated Phase 1B plan and emits advisory
metadata only.  It never mutates the source plan, performs retrieval, inspects
unstructured source regions, or changes the raw-baseline path.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from backend.aic.search_v2.query_plan import (
    COMPLETE,
    FAILED,
    PARTIAL,
    RAW_ONLY,
    UNSUPPORTED_NEGATION_SCOPE,
    QueryPlanEnvelopeV2,
    QueryPlanValidationError,
    SemanticClueV1,
    canonical_json_bytes,
    canonical_payload_sha256,
)

CAPABILITY_SCHEMA_VERSION = 1
INTENT_SCHEMA_VERSION = "capability-intent-schema-v1"
DETECTOR_VERSION = "capability-intents-v1"

C3_INTENT_ORDER = (
    "visual",
    "multi_shot",
    "temporal",
    "ocr",
    "asr",
    "count",
    "relation",
    "comparison",
    "negation",
    "qa",
    "trake",
    "symbolic",
)
PLAN_INTENT_ORDER = ("multi_shot", "qa", "trake", "symbolic")
CLUE_INTENT_ORDER = (
    "visual",
    "temporal",
    "ocr",
    "asr",
    "count",
    "relation",
    "comparison",
    "negation",
)
CONFIDENCE_ORDER = ("exact", "conservative", "unknown")

REASON_CODE_ORDER = (
    "CONSERVATIVE_VISUAL_DEFAULT",
    "PHASE1B_MULTI_CLUE",
    "LEXICAL_MULTI_SHOT_SEQUENCE",
    "PHASE1B_TEMPORAL_ROLE_EVENT",
    "PHASE1B_TEMPORAL_CONSTRAINT",
    "QUERY_TYPE_TRAKE_EVENT",
    "LEXICAL_TEMPORAL_SEQUENCE",
    "LEXICAL_OCR_INFORMATION_BOARD",
    "LEXICAL_OCR_DISPLAYED_NUMBER",
    "LEXICAL_OCR_SIGN_NUMBER",
    "LEXICAL_OCR_LEGEND",
    "LEXICAL_OCR_ROAD_MARKER",
    "LEXICAL_OCR_SLIDE_STRUCTURE",
    "LEXICAL_OCR_PRICE_TEXT_UNSTRUCTURED",
    "LEXICAL_ASR_INSTRUCTIONAL_SPEECH",
    "PHASE1B_QUANTITY_CONSTRAINT",
    "LEXICAL_COUNT_OBJECT_QUANTITY",
    "LEXICAL_COUNT_OBJECT_QUESTION",
    "LEXICAL_RELATION_SPATIAL",
    "LEXICAL_COMPARISON_THRESHOLD",
    "LEXICAL_COMPARISON_RANK_ORDER",
    "PHASE1B_NEGATION_WARNING",
    "QUERY_TYPE_QA",
    "QUERY_TYPE_TRAKE",
    "NO_AUTHORIZED_SIGNAL",
    "SYNTHETIC_CONTRACT_EXPECTATION",
    "HISTORICAL_ARCHITECTURE_STRESS",
)
REASON_CODES = frozenset(REASON_CODE_ORDER)
REVIEW_ONLY_REASON_CODES = frozenset({"LEXICAL_OCR_PRICE_TEXT_UNSTRUCTURED"})
SYNTHETIC_ONLY_REASON_CODES = frozenset({"SYNTHETIC_CONTRACT_EXPECTATION"})
HISTORICAL_ONLY_REASON_CODES = frozenset({"HISTORICAL_ARCHITECTURE_STRESS"})
NON_RUNTIME_REASON_CODES = (
    REVIEW_ONLY_REASON_CODES | SYNTHETIC_ONLY_REASON_CODES | HISTORICAL_ONLY_REASON_CODES
)
RUNTIME_REASON_CODES = REASON_CODES - NON_RUNTIME_REASON_CODES

SOURCE_PLAN_PARTIAL = "SOURCE_PLAN_PARTIAL"
NO_SEMANTIC_CLUES = "NO_SEMANTIC_CLUES"
SOURCE_PLAN_FAILED = "SOURCE_PLAN_FAILED"
DETECTOR_FAILURE_INTENTS_IGNORED = "DETECTOR_FAILURE_INTENTS_IGNORED"
WARNING_ORDER = (
    SOURCE_PLAN_PARTIAL,
    NO_SEMANTIC_CLUES,
    SOURCE_PLAN_FAILED,
    DETECTOR_FAILURE_INTENTS_IGNORED,
)
WARNING_CODES = frozenset(WARNING_ORDER)

SOURCE_FAILED = "source_failed"
DETECTOR_FAILED = "detector_failed"
SIDECAR_STATUSES = frozenset({COMPLETE, PARTIAL, RAW_ONLY, SOURCE_FAILED, DETECTOR_FAILED})
SOURCE_PLAN_STATUSES = frozenset({COMPLETE, PARTIAL, RAW_ONLY, FAILED})

_ENVELOPE_FIELDS = {
    "schema_version",
    "source_plan_digest",
    "source_plan_status",
    "intent_schema_version",
    "detector_version",
    "status",
    "plan_intents",
    "clue_intents",
    "warnings",
    "canonical_digest",
}
_INTENT_RECORD_FIELDS = {
    "intent",
    "enabled",
    "reason_codes",
    "confidence",
    "detector_version",
}
_CLUE_INTENT_SET_FIELDS = {"clue_id", "intents"}
_LOWER_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SEMANTIC_CLUE_ID_RE = re.compile(r"^sem-[0-9]{3}$")
_REASON_INDEX = {code: index for index, code in enumerate(REASON_CODE_ORDER)}

_REASON_INTENT = {
    "CONSERVATIVE_VISUAL_DEFAULT": "visual",
    "PHASE1B_MULTI_CLUE": "multi_shot",
    "LEXICAL_MULTI_SHOT_SEQUENCE": "multi_shot",
    "PHASE1B_TEMPORAL_ROLE_EVENT": "temporal",
    "PHASE1B_TEMPORAL_CONSTRAINT": "temporal",
    "QUERY_TYPE_TRAKE_EVENT": "temporal",
    "LEXICAL_TEMPORAL_SEQUENCE": "temporal",
    "LEXICAL_OCR_INFORMATION_BOARD": "ocr",
    "LEXICAL_OCR_DISPLAYED_NUMBER": "ocr",
    "LEXICAL_OCR_SIGN_NUMBER": "ocr",
    "LEXICAL_OCR_LEGEND": "ocr",
    "LEXICAL_OCR_ROAD_MARKER": "ocr",
    "LEXICAL_OCR_SLIDE_STRUCTURE": "ocr",
    "LEXICAL_OCR_PRICE_TEXT_UNSTRUCTURED": "ocr",
    "LEXICAL_ASR_INSTRUCTIONAL_SPEECH": "asr",
    "PHASE1B_QUANTITY_CONSTRAINT": "count",
    "LEXICAL_COUNT_OBJECT_QUANTITY": "count",
    "LEXICAL_COUNT_OBJECT_QUESTION": "count",
    "LEXICAL_RELATION_SPATIAL": "relation",
    "LEXICAL_COMPARISON_THRESHOLD": "comparison",
    "LEXICAL_COMPARISON_RANK_ORDER": "comparison",
    "PHASE1B_NEGATION_WARNING": "negation",
    "QUERY_TYPE_QA": "qa",
    "QUERY_TYPE_TRAKE": "trake",
}

_MULTI_SHOT_LITERALS = ("Tiếp theo", "Cảnh quay tiếp theo", "Sau vài giây")
_TEMPORAL_LITERALS = (
    "lần lượt chuẩn bị đi qua cầu",
    "trước khi",
    "khoảnh khắc về đích theo thứ tự",
    "cảnh quay cuối",
)
_OCR_LITERAL_FAMILIES = (
    ("LEXICAL_OCR_INFORMATION_BOARD", ("bảng thông tin",)),
    ("LEXICAL_OCR_DISPLAYED_NUMBER", ("Con số hiển thị",)),
    ("LEXICAL_OCR_SIGN_NUMBER", ("Con số được ghi trên biển báo",)),
    ("LEXICAL_OCR_LEGEND", ("bảng chú giải",)),
    ("LEXICAL_OCR_ROAD_MARKER", ("cột mốc đường bộ",)),
    (
        "LEXICAL_OCR_SLIDE_STRUCTURE",
        ("Slide bài giảng", "thanh tiêu đề", "sơ đồ 3 tầng"),
    ),
)
_ASR_LITERALS = ("giảng giải về",)
_COUNT_OBJECT_LITERALS = (
    "hai nhân viên",
    "hai con rồng",
    "1 chén nước chấm",
    "2 miếng ớt",
    "hai người",
    "hai chiếc cột",
    "Ba người",
    "2 người",
    "3 ổ bánh mì",
    "sơ đồ 3 tầng",
    "2 khối hộp",
    "1 khối hộp",
    "Hai bạn học sinh",
)
_COUNT_QUESTION_LITERALS = ("bao nhiêu vị trí",)
_RELATION_LITERALS = (
    "xếp thành hàng",
    "phía trước",
    "Bên phải",
    "đứng cạnh",
    "trong nồi",
    "trong rổ lưới",
    "bên cạnh",
    "ở giữa",
    "bên phải",
    "xung quanh",
    "vào giữa",
    "bên trái",
    "từ trái sang phải",
    "phía bên trái",
    "trên cùng",
    "đi sau",
    "sau lưng",
    "về hướng",
    "phía sau",
    "trên đỉnh cột",
    "kế bên",
    "phía trên",
    "Bên dưới",
    "trỏ xuống",
    "được bao bởi",
    "chính giữa",
)
_COMPARISON_THRESHOLD_LITERALS = ("hơn 5 người",)
_COMPARISON_RANK_LITERALS = ("thứ tự nhất, nhì, ba",)

_WHITESPACE_V1 = frozenset("\t\n\v\f\r ")
_BOUNDARY_PUNCTUATION = frozenset(",.?!:;)]}")


class CapabilityIntentValidationError(ValueError):
    """A sidecar violates the exact CapabilityIntentEnvelopeV1 contract."""


class Phase1CInputError(ValueError):
    """The supplied Phase 1B source plan is invalid or tampered."""

    def __init__(self, code: str = "INVALID_SOURCE_PLAN") -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class IntentRecordV1:
    intent: str
    enabled: bool
    reason_codes: tuple[str, ...]
    confidence: str
    detector_version: str

    def to_record(self) -> dict[str, Any]:
        return {
            "intent": self.intent,
            "enabled": self.enabled,
            "reason_codes": list(self.reason_codes),
            "confidence": self.confidence,
            "detector_version": self.detector_version,
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> IntentRecordV1:
        fields = set(record)
        if fields != _INTENT_RECORD_FIELDS:
            raise CapabilityIntentValidationError(
                "intent fields mismatch: "
                f"missing={sorted(_INTENT_RECORD_FIELDS - fields)}, "
                f"extra={sorted(fields - _INTENT_RECORD_FIELDS)}"
            )
        reasons = record["reason_codes"]
        if not isinstance(reasons, Sequence) or isinstance(reasons, (str, bytes)):
            raise CapabilityIntentValidationError("reason_codes must be a sequence")
        return cls(
            intent=record["intent"],
            enabled=record["enabled"],
            reason_codes=tuple(reasons),
            confidence=record["confidence"],
            detector_version=record["detector_version"],
        )


@dataclass(frozen=True)
class ClueIntentSetV1:
    clue_id: str
    intents: tuple[IntentRecordV1, ...]

    def to_record(self) -> dict[str, Any]:
        return {
            "clue_id": self.clue_id,
            "intents": [intent.to_record() for intent in self.intents],
        }

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> ClueIntentSetV1:
        fields = set(record)
        if fields != _CLUE_INTENT_SET_FIELDS:
            raise CapabilityIntentValidationError(
                "clue intent fields mismatch: "
                f"missing={sorted(_CLUE_INTENT_SET_FIELDS - fields)}, "
                f"extra={sorted(fields - _CLUE_INTENT_SET_FIELDS)}"
            )
        raw_intents = record["intents"]
        if not isinstance(raw_intents, Sequence) or isinstance(raw_intents, (str, bytes)):
            raise CapabilityIntentValidationError("clue intents must be a sequence")
        intents = []
        for raw_intent in raw_intents:
            if isinstance(raw_intent, IntentRecordV1):
                intents.append(raw_intent)
            elif isinstance(raw_intent, Mapping):
                intents.append(IntentRecordV1.from_record(raw_intent))
            else:
                raise CapabilityIntentValidationError("each clue intent must be an object")
        return cls(clue_id=record["clue_id"], intents=tuple(intents))


@dataclass(frozen=True)
class CapabilityIntentEnvelopeV1:
    schema_version: int
    source_plan_digest: str
    source_plan_status: str
    intent_schema_version: str
    detector_version: str
    status: str
    plan_intents: tuple[IntentRecordV1, ...]
    clue_intents: tuple[ClueIntentSetV1, ...]
    warnings: tuple[str, ...]
    canonical_digest: str

    def to_record(self, *, include_digest: bool = True) -> dict[str, Any]:
        record = {
            "schema_version": self.schema_version,
            "source_plan_digest": self.source_plan_digest,
            "source_plan_status": self.source_plan_status,
            "intent_schema_version": self.intent_schema_version,
            "detector_version": self.detector_version,
            "status": self.status,
            "plan_intents": [intent.to_record() for intent in self.plan_intents],
            "clue_intents": [clue.to_record() for clue in self.clue_intents],
            "warnings": list(self.warnings),
        }
        if include_digest:
            record["canonical_digest"] = self.canonical_digest
        return record

    def canonical_bytes(self, *, include_digest: bool = True) -> bytes:
        return canonical_json_bytes(self.to_record(include_digest=include_digest))

    def validate(self, source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any] | None = None) -> None:
        validate_capability_intent_envelope_v1(self, source_plan=source_plan)

    @classmethod
    def from_record(
        cls,
        record: Mapping[str, Any],
        *,
        source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any] | None = None,
    ) -> CapabilityIntentEnvelopeV1:
        fields = set(record)
        if fields != _ENVELOPE_FIELDS:
            raise CapabilityIntentValidationError(
                f"envelope fields mismatch: missing={sorted(_ENVELOPE_FIELDS - fields)}, "
                f"extra={sorted(fields - _ENVELOPE_FIELDS)}"
            )
        raw_plan_intents = record["plan_intents"]
        raw_clue_intents = record["clue_intents"]
        raw_warnings = record["warnings"]
        if not isinstance(raw_plan_intents, Sequence) or isinstance(raw_plan_intents, (str, bytes)):
            raise CapabilityIntentValidationError("plan_intents must be a sequence")
        if not isinstance(raw_clue_intents, Sequence) or isinstance(raw_clue_intents, (str, bytes)):
            raise CapabilityIntentValidationError("clue_intents must be a sequence")
        if not isinstance(raw_warnings, Sequence) or isinstance(raw_warnings, (str, bytes)):
            raise CapabilityIntentValidationError("warnings must be a sequence")

        plan_intents = []
        for raw_intent in raw_plan_intents:
            if isinstance(raw_intent, IntentRecordV1):
                plan_intents.append(raw_intent)
            elif isinstance(raw_intent, Mapping):
                plan_intents.append(IntentRecordV1.from_record(raw_intent))
            else:
                raise CapabilityIntentValidationError("each plan intent must be an object")
        clue_intents = []
        for raw_clue in raw_clue_intents:
            if isinstance(raw_clue, ClueIntentSetV1):
                clue_intents.append(raw_clue)
            elif isinstance(raw_clue, Mapping):
                clue_intents.append(ClueIntentSetV1.from_record(raw_clue))
            else:
                raise CapabilityIntentValidationError("each clue intent set must be an object")

        envelope = cls(
            schema_version=record["schema_version"],
            source_plan_digest=record["source_plan_digest"],
            source_plan_status=record["source_plan_status"],
            intent_schema_version=record["intent_schema_version"],
            detector_version=record["detector_version"],
            status=record["status"],
            plan_intents=tuple(plan_intents),
            clue_intents=tuple(clue_intents),
            warnings=tuple(raw_warnings),
            canonical_digest=record["canonical_digest"],
        )
        envelope.validate(source_plan)
        return envelope


def _validated_source_plan(
    plan_or_record: QueryPlanEnvelopeV2 | Mapping[str, Any],
) -> QueryPlanEnvelopeV2:
    try:
        if isinstance(plan_or_record, QueryPlanEnvelopeV2):
            plan_or_record.validate()
            return plan_or_record
        if isinstance(plan_or_record, Mapping):
            return QueryPlanEnvelopeV2.from_record(plan_or_record)
        raise QueryPlanValidationError("source plan must be QueryPlanEnvelopeV2 or a mapping")
    except QueryPlanValidationError as exc:
        raise Phase1CInputError() from exc


def _validate_intent_record(record: IntentRecordV1, expected_intent: str) -> None:
    if not isinstance(record.intent, str) or record.intent not in C3_INTENT_ORDER:
        raise CapabilityIntentValidationError(f"unknown intent: {record.intent!r}")
    if record.intent != expected_intent:
        raise CapabilityIntentValidationError(
            f"intent order/scope mismatch: expected {expected_intent!r}, got {record.intent!r}"
        )
    if type(record.enabled) is not bool:
        raise CapabilityIntentValidationError("enabled must be a boolean")
    if not isinstance(record.reason_codes, tuple) or not record.reason_codes:
        raise CapabilityIntentValidationError("reason_codes must be a non-empty tuple")
    if any(not isinstance(code, str) or code not in REASON_CODES for code in record.reason_codes):
        raise CapabilityIntentValidationError("reason_codes contain an unknown code")
    if len(set(record.reason_codes)) != len(record.reason_codes):
        raise CapabilityIntentValidationError("reason_codes must be unique")
    if record.reason_codes != tuple(sorted(record.reason_codes, key=_REASON_INDEX.__getitem__)):
        raise CapabilityIntentValidationError("reason_codes are not in canonical order")
    forbidden = NON_RUNTIME_REASON_CODES.intersection(record.reason_codes)
    if forbidden:
        raise CapabilityIntentValidationError(
            f"non-runtime reason is forbidden in runtime output: {sorted(forbidden)!r}"
        )
    if not isinstance(record.confidence, str) or record.confidence not in CONFIDENCE_ORDER:
        raise CapabilityIntentValidationError(f"unknown confidence: {record.confidence!r}")
    if record.detector_version != DETECTOR_VERSION:
        raise CapabilityIntentValidationError("intent detector_version mismatch")

    if not record.enabled:
        if record.reason_codes != ("NO_AUTHORIZED_SIGNAL",) or record.confidence != "unknown":
            raise CapabilityIntentValidationError("disabled representation is not canonical")
        return
    if record.confidence == "unknown":
        raise CapabilityIntentValidationError("enabled intent cannot have unknown confidence")
    if "NO_AUTHORIZED_SIGNAL" in record.reason_codes:
        raise CapabilityIntentValidationError("positive intent cannot use NO_AUTHORIZED_SIGNAL")
    if any(_REASON_INTENT.get(code) != record.intent for code in record.reason_codes):
        raise CapabilityIntentValidationError("reason code is bound to a different intent")
    expected_confidence = "conservative" if record.intent == "visual" else "exact"
    if record.confidence != expected_confidence:
        raise CapabilityIntentValidationError("positive confidence is inconsistent with intent")
    if record.intent == "visual" and record.reason_codes != ("CONSERVATIVE_VISUAL_DEFAULT",):
        raise CapabilityIntentValidationError("visual positive representation is not canonical")


def _validate_fixed_records(
    records: tuple[IntentRecordV1, ...], expected_order: tuple[str, ...]
) -> None:
    if not isinstance(records, tuple):
        raise CapabilityIntentValidationError("intent records must be stored as a tuple")
    if len(records) != len(expected_order):
        raise CapabilityIntentValidationError("fixed intent record count mismatch")
    for record, expected_intent in zip(records, expected_order, strict=True):
        if not isinstance(record, IntentRecordV1):
            raise CapabilityIntentValidationError("intent arrays must contain IntentRecordV1")
        _validate_intent_record(record, expected_intent)


def validate_capability_intent_envelope_v1(
    envelope_or_record: CapabilityIntentEnvelopeV1 | Mapping[str, Any],
    *,
    source_plan: QueryPlanEnvelopeV2 | Mapping[str, Any] | None = None,
) -> None:
    """Reject any noncanonical or source-detached Phase 1C envelope."""

    if isinstance(envelope_or_record, Mapping):
        CapabilityIntentEnvelopeV1.from_record(envelope_or_record, source_plan=source_plan)
        return
    if not isinstance(envelope_or_record, CapabilityIntentEnvelopeV1):
        raise CapabilityIntentValidationError("envelope must be an object or mapping")
    envelope = envelope_or_record

    if (
        type(envelope.schema_version) is not int
        or envelope.schema_version != CAPABILITY_SCHEMA_VERSION
    ):
        raise CapabilityIntentValidationError("schema_version must be exact integer 1")
    for name in (
        "source_plan_digest",
        "source_plan_status",
        "intent_schema_version",
        "detector_version",
        "status",
        "canonical_digest",
    ):
        if not isinstance(getattr(envelope, name), str):
            raise CapabilityIntentValidationError(f"{name} must be a string")
    if _LOWER_SHA256_RE.fullmatch(envelope.source_plan_digest) is None:
        raise CapabilityIntentValidationError("source_plan_digest must be lowercase 64-hex")
    if envelope.source_plan_status not in SOURCE_PLAN_STATUSES:
        raise CapabilityIntentValidationError("unknown source_plan_status")
    if envelope.intent_schema_version != INTENT_SCHEMA_VERSION:
        raise CapabilityIntentValidationError("intent_schema_version mismatch")
    if envelope.detector_version != DETECTOR_VERSION:
        raise CapabilityIntentValidationError("detector_version mismatch")
    if envelope.status not in SIDECAR_STATUSES:
        raise CapabilityIntentValidationError("unknown sidecar status")
    if not isinstance(envelope.plan_intents, tuple):
        raise CapabilityIntentValidationError("plan_intents must be stored as a tuple")
    if not isinstance(envelope.clue_intents, tuple):
        raise CapabilityIntentValidationError("clue_intents must be stored as a tuple")
    if not isinstance(envelope.warnings, tuple):
        raise CapabilityIntentValidationError("warnings must be stored as a tuple")
    if any(not isinstance(code, str) or code not in WARNING_CODES for code in envelope.warnings):
        raise CapabilityIntentValidationError("warnings contain an unknown code")
    if len(set(envelope.warnings)) != len(envelope.warnings):
        raise CapabilityIntentValidationError("warnings must be unique")
    if envelope.warnings != tuple(sorted(envelope.warnings, key=WARNING_ORDER.index)):
        raise CapabilityIntentValidationError("warnings are not in canonical order")

    status_contract = {
        COMPLETE: (COMPLETE, (), True),
        PARTIAL: (PARTIAL, (SOURCE_PLAN_PARTIAL,), True),
        RAW_ONLY: (RAW_ONLY, (NO_SEMANTIC_CLUES,), True),
        SOURCE_FAILED: (FAILED, (SOURCE_PLAN_FAILED,), False),
    }
    if envelope.status == DETECTOR_FAILED:
        if envelope.source_plan_status == FAILED:
            raise CapabilityIntentValidationError(
                "failed source must take source_failed precedence"
            )
        if envelope.warnings != (DETECTOR_FAILURE_INTENTS_IGNORED,):
            raise CapabilityIntentValidationError("detector_failed warnings mismatch")
        successful_records = False
    else:
        expected_source_status, expected_warnings, successful_records = status_contract[
            envelope.status
        ]
        if envelope.source_plan_status != expected_source_status:
            raise CapabilityIntentValidationError("source and sidecar statuses are inconsistent")
        if envelope.warnings != expected_warnings:
            raise CapabilityIntentValidationError("warning/status combination is invalid")

    if successful_records:
        _validate_fixed_records(envelope.plan_intents, PLAN_INTENT_ORDER)
        if envelope.status == RAW_ONLY:
            if envelope.clue_intents:
                raise CapabilityIntentValidationError("raw_only must not contain clue intents")
        else:
            for clue_set in envelope.clue_intents:
                if not isinstance(clue_set, ClueIntentSetV1):
                    raise CapabilityIntentValidationError(
                        "clue_intents must contain ClueIntentSetV1 values"
                    )
                if (
                    not isinstance(clue_set.clue_id, str)
                    or _SEMANTIC_CLUE_ID_RE.fullmatch(clue_set.clue_id) is None
                ):
                    raise CapabilityIntentValidationError("invalid semantic clue_id")
                _validate_fixed_records(clue_set.intents, CLUE_INTENT_ORDER)
            clue_ids = tuple(clue.clue_id for clue in envelope.clue_intents)
            if len(set(clue_ids)) != len(clue_ids):
                raise CapabilityIntentValidationError("duplicate clue intent set")
    elif envelope.plan_intents or envelope.clue_intents:
        raise CapabilityIntentValidationError("failure sidecars must have empty intent arrays")

    if source_plan is not None:
        try:
            source = _validated_source_plan(source_plan)
        except Phase1CInputError as exc:
            raise CapabilityIntentValidationError("source plan is invalid") from exc
        if envelope.source_plan_digest != source.canonical_digest:
            raise CapabilityIntentValidationError("source_plan_digest does not match source plan")
        if envelope.source_plan_status != source.status:
            raise CapabilityIntentValidationError("source_plan_status does not match source plan")
        expected_clue_ids = (
            tuple(clue.clue_id for clue in source.semantic_clues)
            if envelope.status in {COMPLETE, PARTIAL}
            else ()
        )
        actual_clue_ids = tuple(clue.clue_id for clue in envelope.clue_intents)
        if actual_clue_ids != expected_clue_ids:
            raise CapabilityIntentValidationError(
                "clue intent sets must match exact Phase 1B clue order"
            )

    if _LOWER_SHA256_RE.fullmatch(envelope.canonical_digest) is None:
        raise CapabilityIntentValidationError("canonical_digest must be lowercase 64-hex")
    if envelope.canonical_digest != canonical_payload_sha256(envelope.to_record()):
        raise CapabilityIntentValidationError("canonical_digest does not match canonical payload")


def _is_boundary_character(character: str) -> bool:
    return character in _WHITESPACE_V1 or character in _BOUNDARY_PUNCTUATION


def _contains_boundary_literal(text: str, literal: str) -> bool:
    cursor = 0
    while cursor < len(text):
        start = text.find(literal, cursor)
        if start < 0:
            return False
        end = start + len(literal)
        left_ok = start == 0 or _is_boundary_character(text[start - 1])
        right_ok = end == len(text) or _is_boundary_character(text[end])
        if left_ok and right_ok:
            return True
        cursor = start + 1
    return False


def _contains_any(text: str, literals: tuple[str, ...]) -> bool:
    return any(_contains_boundary_literal(text, literal) for literal in literals)


def _starts_with_boundary_literal(text: str, literal: str) -> bool:
    end = len(literal)
    return text.startswith(literal) and (end == len(text) or _is_boundary_character(text[end]))


def _canonical_reasons(reasons: set[str]) -> tuple[str, ...]:
    return tuple(code for code in REASON_CODE_ORDER if code in reasons)


def _intent_record(intent: str, reasons: set[str]) -> IntentRecordV1:
    if not reasons:
        return IntentRecordV1(
            intent=intent,
            enabled=False,
            reason_codes=("NO_AUTHORIZED_SIGNAL",),
            confidence="unknown",
            detector_version=DETECTOR_VERSION,
        )
    return IntentRecordV1(
        intent=intent,
        enabled=True,
        reason_codes=_canonical_reasons(reasons),
        confidence="conservative" if intent == "visual" else "exact",
        detector_version=DETECTOR_VERSION,
    )


def _plan_intents(source: QueryPlanEnvelopeV2) -> tuple[IntentRecordV1, ...]:
    reasons: dict[str, set[str]] = {intent: set() for intent in PLAN_INTENT_ORDER}
    if len(source.semantic_clues) >= 2:
        reasons["multi_shot"].add("PHASE1B_MULTI_CLUE")
    if any(_contains_any(clue.clue_text, _MULTI_SHOT_LITERALS) for clue in source.semantic_clues):
        reasons["multi_shot"].add("LEXICAL_MULTI_SHOT_SEQUENCE")
    if source.base_plan.query_type == "qa":
        reasons["qa"].add("QUERY_TYPE_QA")
    if source.base_plan.query_type == "trake":
        reasons["trake"].add("QUERY_TYPE_TRAKE")
    return tuple(_intent_record(intent, reasons[intent]) for intent in PLAN_INTENT_ORDER)


def _clue_intents(source: QueryPlanEnvelopeV2, clue: SemanticClueV1) -> tuple[IntentRecordV1, ...]:
    text = clue.clue_text
    reasons: dict[str, set[str]] = {intent: set() for intent in CLUE_INTENT_ORDER}
    reasons["visual"].add("CONSERVATIVE_VISUAL_DEFAULT")

    if clue.temporal_role == "event":
        reasons["temporal"].add("PHASE1B_TEMPORAL_ROLE_EVENT")
    if any(constraint.kind == "temporal_marker" for constraint in clue.constraints):
        reasons["temporal"].add("PHASE1B_TEMPORAL_CONSTRAINT")
    if source.base_plan.query_type == "trake" and clue.temporal_role == "event":
        reasons["temporal"].add("QUERY_TYPE_TRAKE_EVENT")
    if _contains_any(text, _TEMPORAL_LITERALS):
        reasons["temporal"].add("LEXICAL_TEMPORAL_SEQUENCE")

    for reason, literals in _OCR_LITERAL_FAMILIES:
        if _contains_any(text, literals):
            reasons["ocr"].add(reason)
    if _contains_any(text, _ASR_LITERALS):
        reasons["asr"].add("LEXICAL_ASR_INSTRUCTIONAL_SPEECH")
    if any(constraint.kind == "quantity_marker" for constraint in clue.constraints):
        reasons["count"].add("PHASE1B_QUANTITY_CONSTRAINT")
    if _contains_any(text, _COUNT_OBJECT_LITERALS):
        reasons["count"].add("LEXICAL_COUNT_OBJECT_QUANTITY")
    if _contains_any(text, _COUNT_QUESTION_LITERALS):
        reasons["count"].add("LEXICAL_COUNT_OBJECT_QUESTION")
    if _contains_any(text, _RELATION_LITERALS):
        reasons["relation"].add("LEXICAL_RELATION_SPATIAL")
    if _contains_any(text, _COMPARISON_THRESHOLD_LITERALS):
        reasons["comparison"].add("LEXICAL_COMPARISON_THRESHOLD")
    if _contains_any(text, _COMPARISON_RANK_LITERALS):
        reasons["comparison"].add("LEXICAL_COMPARISON_RANK_ORDER")
    if UNSUPPORTED_NEGATION_SCOPE in source.warnings and _starts_with_boundary_literal(
        text, "Không tính"
    ):
        reasons["negation"].add("PHASE1B_NEGATION_WARNING")

    return tuple(_intent_record(intent, reasons[intent]) for intent in CLUE_INTENT_ORDER)


def _classify_valid_source(
    source: QueryPlanEnvelopeV2,
) -> tuple[tuple[IntentRecordV1, ...], tuple[ClueIntentSetV1, ...]]:
    plan_intents = _plan_intents(source)
    clue_intents = tuple(
        ClueIntentSetV1(clue_id=clue.clue_id, intents=_clue_intents(source, clue))
        for clue in source.semantic_clues
    )
    return plan_intents, clue_intents


def _make_envelope(
    source: QueryPlanEnvelopeV2,
    *,
    status: str,
    plan_intents: tuple[IntentRecordV1, ...],
    clue_intents: tuple[ClueIntentSetV1, ...],
    warnings: tuple[str, ...],
) -> CapabilityIntentEnvelopeV1:
    envelope = CapabilityIntentEnvelopeV1(
        schema_version=CAPABILITY_SCHEMA_VERSION,
        source_plan_digest=source.canonical_digest,
        source_plan_status=source.status,
        intent_schema_version=INTENT_SCHEMA_VERSION,
        detector_version=DETECTOR_VERSION,
        status=status,
        plan_intents=plan_intents,
        clue_intents=clue_intents,
        warnings=warnings,
        canonical_digest="",
    )
    envelope = replace(envelope, canonical_digest=canonical_payload_sha256(envelope.to_record()))
    envelope.validate(source)
    return envelope


def detect_capability_intents_v1(
    plan_or_record: QueryPlanEnvelopeV2 | Mapping[str, Any],
) -> CapabilityIntentEnvelopeV1:
    """Classify one exact Phase 1B plan into a canonical advisory sidecar."""

    source = _validated_source_plan(plan_or_record)
    if source.status == FAILED:
        return _make_envelope(
            source,
            status=SOURCE_FAILED,
            plan_intents=(),
            clue_intents=(),
            warnings=(SOURCE_PLAN_FAILED,),
        )

    try:
        plan_intents, clue_intents = _classify_valid_source(source)
        status_warnings = {
            COMPLETE: (),
            PARTIAL: (SOURCE_PLAN_PARTIAL,),
            RAW_ONLY: (NO_SEMANTIC_CLUES,),
        }
        return _make_envelope(
            source,
            status=source.status,
            plan_intents=plan_intents,
            clue_intents=clue_intents,
            warnings=status_warnings[source.status],
        )
    except Exception:
        return _make_envelope(
            source,
            status=DETECTOR_FAILED,
            plan_intents=(),
            clue_intents=(),
            warnings=(DETECTOR_FAILURE_INTENTS_IGNORED,),
        )


def detect_capability_intents(
    plan_or_record: QueryPlanEnvelopeV2 | Mapping[str, Any],
) -> CapabilityIntentEnvelopeV1:
    """Concise public alias for the locked capability-intents-v1 detector."""

    return detect_capability_intents_v1(plan_or_record)
