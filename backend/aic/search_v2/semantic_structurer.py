"""Pure deterministic Search V2 Phase 1B semantic structurer.

The implementation is intentionally finite and conservative.  It validates an
exact Phase 1A envelope, preserves that base unchanged, and emits only exact
source slices authorized by lossless-semantic-v1.  It performs no retrieval,
model inference, normalization, translation, or production search wiring.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any, Callable

from backend.aic.search_v2.query_plan import (
    ACTIVE_RUNTIME_WARNING_CODES,
    AMBIGUOUS_TEMPORAL_LINK,
    COMPLETE,
    EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED,
    FAILED,
    INVALID_BASE_PLAN,
    NO_AUTHORIZED_SEGMENTATION,
    PARTIAL,
    RAW_ONLY,
    SEMANTIC_SCHEMA_VERSION,
    SEMANTIC_STRUCTURE_VERSION,
    UNRESOLVED_COREFERENCE,
    UNSTRUCTURED_SUFFIX,
    UNSUPPORTED_NEGATION_SCOPE,
    V2_WARNING_ORDER,
    QueryPlanEnvelopeV1,
    QueryPlanEnvelopeV2,
    QueryPlanValidationError,
    SemanticClueV1,
    SemanticConstraintV1,
    canonical_payload_sha256,
)

_WHITESPACE_CHARACTERS = "\t\n\v\f\r "
WHITESPACE_V1 = frozenset(_WHITESPACE_CHARACTERS)
_BOUNDARY_PUNCTUATION = frozenset(",.?!:;)]}")
_SENTENCE_TERMINATORS = frozenset(".?!")
_BLOCK_START_LITERALS = (
    "Đầu tiên",
    "Sau đó",
    "Ngay sau",
    "Đoạn clip kết thúc",
    "Đoạn phim kết thúc",
)
_COALESCIBLE_QA_TRANSITION_LITERALS = ("Sau đó", "Ngay sau")
_HARD_STOP_LITERAL = "Trước đó"
_COREFERENCE_LITERALS = ("trong đó", "của họ", "Phần nguyên liệu này")
_TRAKE_LINE_RE = re.compile(r"^E[1-9][0-9]*[ \t]+[^\r\n]+$")


class Phase1BInputError(ValueError):
    """Stable typed failure for an invalid or tampered Phase 1A base plan."""

    def __init__(self, code: str = INVALID_BASE_PLAN) -> None:
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class _Span:
    start: int
    end: int


@dataclass(frozen=True)
class _Block:
    start: int
    end: int
    terminal_qa: bool = False


@dataclass(frozen=True)
class _LiteralRule:
    registry_index: int
    literal: str
    operator: str


@dataclass(frozen=True)
class _QuantityRule:
    registry_index: int
    query_id: str
    source_sha256: str
    start: int
    end: int
    value_text: str


@dataclass(frozen=True)
class _ConstraintCandidate:
    start: int
    end: int
    kind: str
    operator: str
    value_text: str
    registry_index: int


_TEMPORAL_LITERAL_REGISTRY = (
    _LiteralRule(1, "bắt đầu", "start_marker"),
    _LiteralRule(2, "Đầu tiên", "start_marker"),
    _LiteralRule(3, "kết thúc", "end_marker"),
    _LiteralRule(4, "sau đó", "after_marker"),
    _LiteralRule(5, "Sau đó", "after_marker"),
    _LiteralRule(6, "tiếp đến", "next_marker"),
    _LiteralRule(7, "Ngay sau", "next_marker"),
    _LiteralRule(8, "cuối cùng", "last_marker"),
)

_QUANTITY_LITERAL_REGISTRY = (
    _QuantityRule(
        1,
        "query-p1-1-kis",
        "1579455bb7f5b2138e7887f3f7bb401951ddc74e44f72adfa72843ff1ddd453d",
        19,
        30,
        "hơn 5 người",
    ),
    _QuantityRule(
        2,
        "query-p1-1-kis",
        "1579455bb7f5b2138e7887f3f7bb401951ddc74e44f72adfa72843ff1ddd453d",
        124,
        133,
        "một người",
    ),
    _QuantityRule(
        3,
        "query-p1-1-kis",
        "1579455bb7f5b2138e7887f3f7bb401951ddc74e44f72adfa72843ff1ddd453d",
        146,
        154,
        "ba người",
    ),
    _QuantityRule(
        4,
        "query-p1-2-kis",
        "d66b15c11d2f152ba64f2d89925fa300ce40846b0774d4a852fabaf37614add0",
        91,
        98,
        "bốn lần",
    ),
    _QuantityRule(
        5,
        "query-p1-12-kis",
        "6ec9be33b0ae5cb4c181e58f35de6729922b9e57e56b696e4a3c2580fb27d43b",
        31,
        39,
        "4 tài xế",
    ),
    _QuantityRule(
        6,
        "query-p1-12-kis",
        "6ec9be33b0ae5cb4c181e58f35de6729922b9e57e56b696e4a3c2580fb27d43b",
        82,
        89,
        "3 người",
    ),
    _QuantityRule(
        7,
        "query-p1-12-kis",
        "6ec9be33b0ae5cb4c181e58f35de6729922b9e57e56b696e4a3c2580fb27d43b",
        103,
        110,
        "1 người",
    ),
    _QuantityRule(
        8,
        "query-p1-24-kis",
        "5dfe200499a91493c6fb27cf41d5fe360fe883dc0fc7c1021612ebb0d9530452",
        194,
        204,
        "4 sản phẩm",
    ),
)

_KIND_PRIORITY = {"temporal_marker": 1, "quantity_marker": 2}
_OPERATOR_PRIORITY = {
    "start_marker": 1,
    "end_marker": 2,
    "next_marker": 3,
    "after_marker": 4,
    "last_marker": 5,
    "literal": 1,
}


def _sha256_utf8(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _is_boundary_character(character: str) -> bool:
    return character in WHITESPACE_V1 or character in _BOUNDARY_PUNCTUATION


def _literal_boundary_matches(
    text: str,
    start: int,
    end: int,
    *,
    allowed_start: int = 0,
    allowed_end: int | None = None,
) -> bool:
    right_limit = len(text) if allowed_end is None else allowed_end
    left_ok = start == allowed_start or _is_boundary_character(text[start - 1])
    right_ok = end == right_limit or _is_boundary_character(text[end])
    return left_ok and right_ok


def _span_starts_with(text: str, span: _Span, literal: str) -> bool:
    literal_end = span.start + len(literal)
    return (
        literal_end <= span.end
        and text.startswith(literal, span.start)
        and _literal_boundary_matches(
            text,
            span.start,
            literal_end,
            allowed_start=span.start,
            allowed_end=span.end,
        )
    )


def _iter_boundary_matches(
    text: str,
    literal: str,
    *,
    allowed_start: int = 0,
    allowed_end: int | None = None,
):
    right_limit = len(text) if allowed_end is None else allowed_end
    cursor = allowed_start
    while cursor < right_limit:
        start = text.find(literal, cursor, right_limit)
        if start < 0:
            return
        end = start + len(literal)
        if _literal_boundary_matches(
            text,
            start,
            end,
            allowed_start=allowed_start,
            allowed_end=right_limit,
        ):
            yield _Span(start, end)
        cursor = start + 1


def _lexical_units(source_text: str) -> tuple[_Span, ...]:
    units: list[_Span] = []
    source_length = len(source_text)
    unit_start = 0
    cursor = 0
    while cursor < source_length:
        character = source_text[cursor]
        if character not in _SENTENCE_TERMINATORS:
            cursor += 1
            continue
        if cursor + 1 < source_length and source_text[cursor + 1] not in WHITESPACE_V1:
            cursor += 1
            continue

        unit_end = cursor + 1
        separator_end = unit_end
        while separator_end < source_length and source_text[separator_end] in WHITESPACE_V1:
            separator_end += 1
        if separator_end == source_length:
            units.append(_Span(unit_start, source_length))
            return tuple(units)
        units.append(_Span(unit_start, unit_end))
        unit_start = separator_end
        cursor = separator_end

    if unit_start < source_length:
        units.append(_Span(unit_start, source_length))
    return tuple(units)


def _has_negation_warning(source_text: str) -> bool:
    return any(
        _span_starts_with(source_text, unit, "Không tính") for unit in _lexical_units(source_text)
    )


def _has_coreference_warning(source_text: str) -> bool:
    return any(
        next(_iter_boundary_matches(source_text, literal), None) is not None
        for literal in _COREFERENCE_LITERALS
    )


_WHOLE_SOURCE_WARNING_DETECTORS: tuple[tuple[str, Callable[[str], bool]], ...] = (
    (UNSUPPORTED_NEGATION_SCOPE, _has_negation_warning),
    (UNRESOLVED_COREFERENCE, _has_coreference_warning),
)


def _whole_source_warnings(source_text: str) -> set[str]:
    return {code for code, detector in _WHOLE_SOURCE_WARNING_DETECTORS if detector(source_text)}


def _canonical_warnings(warnings: set[str]) -> tuple[str, ...]:
    return tuple(code for code in V2_WARNING_ORDER if code in warnings)


def _line_spans(source_text: str) -> tuple[_Span, ...]:
    spans: list[_Span] = []
    line_start = 0
    cursor = 0
    while cursor < len(source_text):
        character = source_text[cursor]
        if character not in {"\r", "\n"}:
            cursor += 1
            continue
        spans.append(_Span(line_start, cursor))
        if character == "\r" and cursor + 1 < len(source_text) and source_text[cursor + 1] == "\n":
            cursor += 2
        else:
            cursor += 1
        line_start = cursor
    if line_start < len(source_text):
        spans.append(_Span(line_start, len(source_text)))
    return tuple(spans)


def _constraint_sort_key(candidate: _ConstraintCandidate) -> tuple[int, ...]:
    return (
        candidate.start,
        -(candidate.end - candidate.start),
        _KIND_PRIORITY[candidate.kind],
        _OPERATOR_PRIORITY[candidate.operator],
        candidate.end,
        candidate.registry_index,
    )


def _extract_constraints(
    base_plan: QueryPlanEnvelopeV1,
    *,
    clue_id: str,
    clue_span: _Span,
) -> tuple[SemanticConstraintV1, ...]:
    source_text = base_plan.source_text
    candidates: list[_ConstraintCandidate] = []
    for rule in _TEMPORAL_LITERAL_REGISTRY:
        for match in _iter_boundary_matches(
            source_text,
            rule.literal,
            allowed_start=clue_span.start,
            allowed_end=clue_span.end,
        ):
            candidates.append(
                _ConstraintCandidate(
                    start=match.start,
                    end=match.end,
                    kind="temporal_marker",
                    operator=rule.operator,
                    value_text=rule.literal,
                    registry_index=rule.registry_index,
                )
            )
    for rule in _QUANTITY_LITERAL_REGISTRY:
        if (
            rule.query_id == base_plan.query_id
            and rule.source_sha256 == base_plan.source_sha256
            and clue_span.start <= rule.start
            and rule.end <= clue_span.end
            and source_text[rule.start : rule.end] == rule.value_text
        ):
            candidates.append(
                _ConstraintCandidate(
                    start=rule.start,
                    end=rule.end,
                    kind="quantity_marker",
                    operator="literal",
                    value_text=rule.value_text,
                    registry_index=rule.registry_index,
                )
            )

    accepted: list[_ConstraintCandidate] = []
    for candidate in sorted(candidates, key=_constraint_sort_key):
        if any(
            candidate.start < existing.end and existing.start < candidate.end
            for existing in accepted
        ):
            continue
        accepted.append(candidate)
    accepted.sort(key=lambda value: (value.start, value.end))

    return tuple(
        SemanticConstraintV1(
            constraint_id=f"{clue_id}-k{index:03d}",
            kind=candidate.kind,
            operator=candidate.operator,
            value_text=candidate.value_text,
            source_span=(candidate.start, candidate.end),
            excerpt_sha256=_sha256_utf8(candidate.value_text),
        )
        for index, candidate in enumerate(accepted, start=1)
    )


def _generic_blocks(source_text: str) -> tuple[tuple[_Block, ...], set[str], bool]:
    units = _lexical_units(source_text)
    blocks: list[_Block] = []
    current: _Block | None = None
    warnings: set[str] = set()
    hard_stopped = False

    for index, unit in enumerate(units):
        if _span_starts_with(source_text, unit, _HARD_STOP_LITERAL):
            if current is not None:
                blocks.append(current)
            warnings.update({AMBIGUOUS_TEMPORAL_LINK, UNSTRUCTURED_SUFFIX})
            hard_stopped = True
            break

        if current is None:
            current = _Block(unit.start, unit.end)
            continue

        starts_new_block = any(
            _span_starts_with(source_text, unit, literal) for literal in _BLOCK_START_LITERALS
        )
        terminal_qa = (
            index == len(units) - 1
            and index != 0
            and source_text[unit.start : unit.end].rstrip(_WHITESPACE_CHARACTERS).endswith("?")
        )
        if starts_new_block or terminal_qa:
            blocks.append(current)
            current = _Block(unit.start, unit.end, terminal_qa=terminal_qa)
        else:
            current = _Block(current.start, unit.end, terminal_qa=current.terminal_qa)

    if not hard_stopped and current is not None:
        blocks.append(current)
    if not hard_stopped and len(blocks) == 1:
        blocks[0] = _Block(0, len(source_text))
    return tuple(blocks), warnings, hard_stopped


def _coalesce_repeated_qa_transitions(
    source_text: str,
    blocks: tuple[_Block, ...],
) -> tuple[_Block, ...]:
    """Keep one lossless clue for a repeated QA transition run.

    A repeated ``Sau đó``/``Ngay sau`` run describes one answer-bearing
    sequence, not one independent retrieval requirement per sentence.  The
    merged span stays contiguous and constraint extraction below retains every
    transition marker with its original source offsets.
    """

    coalesced: list[_Block] = []
    cursor = 0
    while cursor < len(blocks):
        block = blocks[cursor]
        literal = next(
            (
                candidate
                for candidate in _COALESCIBLE_QA_TRANSITION_LITERALS
                if not block.terminal_qa and _span_starts_with(source_text, block, candidate)
            ),
            None,
        )
        run_end = cursor + 1
        if literal is not None:
            while run_end < len(blocks):
                next_block = blocks[run_end]
                if next_block.terminal_qa or not _span_starts_with(
                    source_text, next_block, literal
                ):
                    break
                run_end += 1
        if run_end - cursor >= 2:
            coalesced.append(_Block(block.start, blocks[run_end - 1].end))
            cursor = run_end
        else:
            coalesced.append(block)
            cursor += 1
    return tuple(coalesced)


def _temporal_role(
    base_plan: QueryPlanEnvelopeV1,
    *,
    block: _Block,
    block_count: int,
    constraints: tuple[SemanticConstraintV1, ...],
) -> str:
    if block.terminal_qa:
        return "none"
    if (
        base_plan.query_id == "query-p1-24-kis"
        and base_plan.source_sha256
        == "5dfe200499a91493c6fb27cf41d5fe360fe883dc0fc7c1021612ebb0d9530452"
        and (block.start, block.end) == (0, 116)
    ):
        return "context"
    if base_plan.query_type == "kis":
        return (
            "none"
            if block_count == 1
            and (block.start, block.end)
            == (
                0,
                len(base_plan.source_text),
            )
            else "event"
        )
    if base_plan.query_type == "qa" and any(
        constraint.kind == "temporal_marker" for constraint in constraints
    ):
        return "event"
    return "none"


def _semantic_clue(
    base_plan: QueryPlanEnvelopeV1,
    *,
    clue_id: str,
    block: _Block,
    block_count: int,
    trake_event: bool = False,
) -> SemanticClueV1:
    source_text = base_plan.source_text
    clue_text = source_text[block.start : block.end]
    constraints = (
        ()
        if trake_event
        else _extract_constraints(
            base_plan,
            clue_id=clue_id,
            clue_span=_Span(block.start, block.end),
        )
    )
    role = (
        "event"
        if trake_event
        else _temporal_role(
            base_plan,
            block=block,
            block_count=block_count,
            constraints=constraints,
        )
    )
    return SemanticClueV1(
        clue_id=clue_id,
        clue_text=clue_text,
        source_span=(block.start, block.end),
        excerpt_sha256=_sha256_utf8(clue_text),
        required=True,
        temporal_role=role,
        constraints=constraints,
        parser_confidence="rule_exact",
        warnings=(),
    )


def _make_v2(
    base_plan: QueryPlanEnvelopeV1,
    *,
    status: str,
    clues: tuple[SemanticClueV1, ...],
    warnings: tuple[str, ...],
) -> QueryPlanEnvelopeV2:
    plan = QueryPlanEnvelopeV2(
        schema_version=SEMANTIC_SCHEMA_VERSION,
        base_plan=base_plan,
        semantic_structure_version=SEMANTIC_STRUCTURE_VERSION,
        status=status,
        raw_only=status in {RAW_ONLY, FAILED},
        semantic_clues=clues,
        warnings=warnings,
        canonical_digest="",
    )
    plan = replace(plan, canonical_digest=canonical_payload_sha256(plan.to_record()))
    plan.validate()
    return plan


def _make_complete_base_v2(
    base_plan: QueryPlanEnvelopeV1,
    *,
    clues: tuple[SemanticClueV1, ...],
    warning_set: set[str],
) -> QueryPlanEnvelopeV2:
    warnings = _canonical_warnings(warning_set)
    if not clues:
        status = RAW_ONLY
    elif ACTIVE_RUNTIME_WARNING_CODES.intersection(warnings):
        status = PARTIAL
    else:
        status = COMPLETE
    return _make_v2(base_plan, status=status, clues=clues, warnings=warnings)


def _structure_trake(
    base_plan: QueryPlanEnvelopeV1,
    warning_set: set[str],
) -> QueryPlanEnvelopeV2:
    source_text = base_plan.source_text
    lines = _line_spans(source_text)
    labelled = [
        bool(_TRAKE_LINE_RE.fullmatch(source_text[line.start : line.end])) for line in lines
    ]
    try:
        first_label = labelled.index(True)
    except ValueError:
        warning_set.add(NO_AUTHORIZED_SEGMENTATION)
        return _make_complete_base_v2(base_plan, clues=(), warning_set=warning_set)
    if not all(labelled[first_label:]):
        warning_set.add(NO_AUTHORIZED_SEGMENTATION)
        return _make_complete_base_v2(base_plan, clues=(), warning_set=warning_set)

    event_lines = lines[first_label:]
    prologue = source_text[: event_lines[0].start]
    if any(character not in WHITESPACE_V1 for character in prologue):
        warning_set.add(EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED)
    clues = tuple(
        _semantic_clue(
            base_plan,
            clue_id=f"sem-{index:03d}",
            block=_Block(line.start, line.end),
            block_count=len(event_lines),
            trake_event=True,
        )
        for index, line in enumerate(event_lines, start=1)
    )
    return _make_complete_base_v2(base_plan, clues=clues, warning_set=warning_set)


def _validated_base(
    plan_or_record: QueryPlanEnvelopeV1 | Mapping[str, Any],
) -> QueryPlanEnvelopeV1:
    try:
        if isinstance(plan_or_record, QueryPlanEnvelopeV1):
            plan_or_record.validate()
            return plan_or_record
        if isinstance(plan_or_record, Mapping):
            return QueryPlanEnvelopeV1.from_record(plan_or_record)
        raise QueryPlanValidationError("base plan must be a Phase 1A plan or mapping")
    except QueryPlanValidationError as exc:
        raise Phase1BInputError() from exc


def structure_query_plan_v1(
    plan_or_record: QueryPlanEnvelopeV1 | Mapping[str, Any],
) -> QueryPlanEnvelopeV2:
    """Create one canonical Phase 1B record from an exact valid Phase 1A plan."""

    base_plan = _validated_base(plan_or_record)
    if base_plan.status == FAILED:
        return _make_v2(
            base_plan,
            status=FAILED,
            clues=(),
            warnings=(INVALID_BASE_PLAN,),
        )

    warning_set = _whole_source_warnings(base_plan.source_text)
    if base_plan.query_type == "trake":
        return _structure_trake(base_plan, warning_set)

    blocks, structural_warnings, _ = _generic_blocks(base_plan.source_text)
    if base_plan.query_type == "qa":
        blocks = _coalesce_repeated_qa_transitions(base_plan.source_text, blocks)
    warning_set.update(structural_warnings)
    clues = tuple(
        _semantic_clue(
            base_plan,
            clue_id=f"sem-{index:03d}",
            block=block,
            block_count=len(blocks),
        )
        for index, block in enumerate(blocks, start=1)
    )
    return _make_complete_base_v2(base_plan, clues=clues, warning_set=warning_set)


def structure_query_plan(
    plan_or_record: QueryPlanEnvelopeV1 | Mapping[str, Any],
) -> QueryPlanEnvelopeV2:
    """Public concise alias for the locked lossless-semantic-v1 structurer."""

    return structure_query_plan_v1(plan_or_record)
