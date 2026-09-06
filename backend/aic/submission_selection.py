"""Canonical composition of operator-selected AIC submission rows.

The locked review slots remain the machine/review candidate pool.  This module
is the only place that turns that pool plus explicit operator membership into
the ordered rows written by Freeze and Pack.  UI preview is serialized from the
same :class:`Composition`, so row identity, order and count cannot drift across
separate browser/server implementations.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Iterable

SELECTED_ONLY = "SELECTED_ONLY"
TOP_N = "TOP_N"
HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL = "HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL"
SUBMISSION_MODES = {
    SELECTED_ONLY,
    TOP_N,
    HUMAN_FIRST_WITH_OPTIONAL_MACHINE_TAIL,
}
MIN_ROWS_PER_QUERY = 1
MAX_ROWS_PER_QUERY = 100
TOP_N_PRESETS = (1, 5, 10, 20, 50, 100)


class SelectionError(ValueError):
    """Stored or requested selection policy cannot be interpreted safely."""


def default_policy() -> dict[str, Any]:
    """Compatibility default: the untouched machine Top-100 remains exportable."""

    return {
        "mode": TOP_N,
        "depth": MAX_ROWS_PER_QUERY,
        "fill_with_machine_fallback": True,
    }


def normalize_policy(raw: dict[str, Any] | None) -> dict[str, Any]:
    value = dict(raw or default_policy())
    mode = str(value.get("mode") or "")
    if mode not in SUBMISSION_MODES:
        raise SelectionError(
            f"unknown submission mode {mode!r}; supported values are {sorted(SUBMISSION_MODES)}"
        )
    depth = value.get("depth", MAX_ROWS_PER_QUERY)
    if isinstance(depth, bool) or not isinstance(depth, int):
        raise SelectionError("submission depth must be an integer")
    if not MIN_ROWS_PER_QUERY <= depth <= MAX_ROWS_PER_QUERY:
        raise SelectionError(
            f"submission depth must be {MIN_ROWS_PER_QUERY}..{MAX_ROWS_PER_QUERY}, got {depth}"
        )
    fallback = value.get("fill_with_machine_fallback", False)
    if not isinstance(fallback, bool):
        raise SelectionError("fill_with_machine_fallback must be true or false")
    return {
        "mode": mode,
        "depth": depth,
        "fill_with_machine_fallback": fallback,
    }


def machine_rank(slot: dict[str, Any]) -> int:
    return int(slot.get("originalRank", slot.get("rank", 0)))


def export_frame_id(slot: dict[str, Any]) -> int:
    approved = slot.get("approvedFrameId")
    if approved is not None:
        return int(approved)
    machine = slot.get("machine")
    if isinstance(machine, dict) and machine.get("frameId") is not None:
        return int(machine["frameId"])
    return int(slot.get("frame_id", 0))


def export_video_id(slot: dict[str, Any]) -> str:
    approved = slot.get("approvedVideoId")
    if approved:
        return str(approved)
    machine = slot.get("machine")
    if isinstance(machine, dict) and machine.get("videoId"):
        return str(machine["videoId"])
    return str(slot.get("video_id", ""))


def candidate_identity(slot: dict[str, Any], query_type: str) -> tuple[str, tuple[int, ...]]:
    if query_type == "trake":
        frames = tuple(int(value) for value in (slot.get("frame_ids") or []))
    else:
        frames = (export_frame_id(slot),)
    return export_video_id(slot), frames


def identity_text(identity: tuple[str, tuple[int, ...]]) -> str:
    return f"{identity[0]}:{','.join(str(value) for value in identity[1])}"


@dataclass(frozen=True)
class ComposedRow:
    submission_rank: int
    machine_rank: int
    selection_source: str
    identity: tuple[str, tuple[int, ...]]
    slot: dict[str, Any]

    def preview(self) -> dict[str, Any]:
        video_id, frames = self.identity
        return {
            "submission_rank": self.submission_rank,
            "machine_rank": self.machine_rank,
            "selection_source": self.selection_source,
            "video_id": video_id,
            "frame_id": frames[0] if len(frames) == 1 else None,
            "frame_ids": list(frames),
            "identity": identity_text(self.identity),
            "frame_kind": (
                "VIDEO_BACKED_INTERMEDIATE"
                if self.slot.get("approvalSource") == "decoded_manual"
                else "MAP_KEYFRAME"
            ),
            "approval_source": str(self.slot.get("approvalSource") or "machine"),
        }

    def frozen(self) -> dict[str, Any]:
        return {**self.preview(), "slot": deepcopy(self.slot)}


@dataclass(frozen=True)
class Composition:
    policy: dict[str, Any]
    selected_original_ranks: tuple[int, ...]
    rows: tuple[ComposedRow, ...]
    errors: tuple[dict[str, Any], ...]
    warnings: tuple[dict[str, Any], ...]

    @property
    def slots(self) -> list[dict[str, Any]]:
        return [row.slot for row in self.rows]

    @property
    def blocking_issues(self) -> tuple[dict[str, Any], ...]:
        """Issues that keep preview/review/freeze from claiming readiness."""

        return self.errors + tuple(
            warning for warning in self.warnings if warning.get("code") == "DUPLICATE_CANDIDATE"
        )

    def preview(self) -> dict[str, Any]:
        final = [row.preview() for row in self.rows]
        mapped = sum(row["frame_kind"] == "MAP_KEYFRAME" for row in final)
        intermediate = len(final) - mapped
        selected = sum(row["selection_source"] == "human" for row in final)
        return {
            "mode": self.policy["mode"],
            "depth": self.policy["depth"],
            "fill_with_machine_fallback": self.policy["fill_with_machine_fallback"],
            "selected_count": len(self.selected_original_ranks),
            "human_selected_rows": selected,
            "machine_fallback_rows": len(final) - selected,
            "final_rows": len(final),
            "mapped_rows": mapped,
            "intermediate_rows": intermediate,
            "final_order": final,
            "errors": [dict(error) for error in self.errors],
            "warnings": [dict(warning) for warning in self.warnings],
            "ready": (
                not self.blocking_issues and MIN_ROWS_PER_QUERY <= len(final) <= MAX_ROWS_PER_QUERY
            ),
        }

    def frozen(self) -> dict[str, Any]:
        return {**self.preview(), "rows": [row.frozen() for row in self.rows]}


def _issue(
    code: str,
    message: str,
    *,
    identity: tuple[str, tuple[int, ...]] | None = None,
    affected_ranks: Iterable[int] = (),
) -> dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "identity": identity_text(identity) if identity else "",
        "affected_ranks": list(affected_ranks),
    }


def compose_submission(
    *,
    query_type: str,
    slots: Iterable[dict[str, Any]],
    selected_original_ranks: Iterable[int],
    policy: dict[str, Any],
) -> Composition:
    """Compose exact final rows without mutating the machine/review pool."""

    normalized = normalize_policy(policy)
    all_slots = list(slots)
    eligible = [slot for slot in all_slots if not slot.get("removed")]
    eligible.sort(key=machine_rank)
    by_rank = {machine_rank(slot): slot for slot in eligible}
    requested = tuple(int(rank) for rank in selected_original_ranks)
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    selected: list[tuple[dict[str, Any], str]] = []
    seen_refs: dict[int, int] = {}
    for position, original_rank in enumerate(requested, start=1):
        if original_rank in seen_refs:
            errors.append(
                _issue(
                    "DUPLICATE_SELECTION_REFERENCE",
                    f"machine rank {original_rank} appears twice in the curated selection",
                    affected_ranks=(seen_refs[original_rank], position),
                )
            )
            continue
        seen_refs[original_rank] = position
        slot = by_rank.get(original_rank)
        if slot is None:
            errors.append(
                _issue(
                    "SELECTED_CANDIDATE_UNAVAILABLE",
                    f"selected machine rank {original_rank} is missing or excluded",
                    affected_ranks=(position,),
                )
            )
            continue
        selected.append((slot, "human"))

    mode = normalized["mode"]
    depth = normalized["depth"]
    fallback = normalized["fill_with_machine_fallback"]
    # A human-selected carrier is already at the front.  Re-scanning that same
    # machine rank as fallback is not a canonical-identity collision; it is the
    # composer inserting one carrier twice.  Remove only those exact references
    # up front.  Distinct carriers that resolve to the same effective identity
    # still reach the collision guard below and remain blocking evidence.
    machine_tail = [slot for slot in eligible if machine_rank(slot) not in seen_refs]
    if mode == SELECTED_ONLY:
        planned = list(selected)
    elif mode == TOP_N:
        if selected:
            planned = list(selected[:depth])
            if fallback:
                planned.extend((slot, "machine") for slot in machine_tail)
        else:
            planned = [(slot, "machine") for slot in eligible]
    else:
        if len(selected) > depth:
            errors.append(
                _issue(
                    "SELECTION_EXCEEDS_DEPTH",
                    f"{len(selected)} selected rows exceed target depth {depth}; increase depth or remove selections",
                    affected_ranks=range(depth + 1, len(selected) + 1),
                )
            )
        planned = list(selected[:depth])
        if fallback:
            planned.extend((slot, "machine") for slot in machine_tail)

    final: list[tuple[dict[str, Any], str, tuple[str, tuple[int, ...]]]] = []
    seen: dict[tuple[str, tuple[int, ...]], int] = {}
    for slot, source in planned:
        if len(final) >= MAX_ROWS_PER_QUERY or (mode != SELECTED_ONLY and len(final) >= depth):
            break
        identity = candidate_identity(slot, query_type)
        if identity in seen:
            issue = _issue(
                "DUPLICATE_CANDIDATE",
                f"duplicate candidate {identity_text(identity)} affects submission ranks {seen[identity]} and {len(final) + 1}",
                identity=identity,
                affected_ranks=(seen[identity], len(final) + 1),
            )
            if source == "human":
                errors.append(issue)
            else:
                warnings.append(issue)
            continue
        seen[identity] = len(final) + 1
        final.append((slot, source, identity))

    if not final:
        errors.append(
            _issue(
                "ZERO_SUBMISSION_ROWS",
                "final submission has 0 rows; every query requires 1..100 rows",
            )
        )
    if len(final) > MAX_ROWS_PER_QUERY:  # defensive; loop above already caps
        errors.append(
            _issue(
                "TOO_MANY_SUBMISSION_ROWS",
                f"final submission has {len(final)} rows; maximum is {MAX_ROWS_PER_QUERY}",
            )
        )

    rows = tuple(
        ComposedRow(
            submission_rank=index,
            machine_rank=machine_rank(slot),
            selection_source=source,
            identity=identity,
            slot=deepcopy(slot),
        )
        for index, (slot, source, identity) in enumerate(final, start=1)
    )
    return Composition(normalized, requested, rows, tuple(errors), tuple(warnings))
