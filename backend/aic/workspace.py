"""The Round Workspace: where a round's review state actually lives.

Everything an operator does between "BTC issued the queries" and "this ZIP is
the submission" is state, and until now that state lived in a browser. The
pinned CLI path kept its registry in a module-level dict, which meant a backend
restart silently invalidated every pinned export; the search path kept the
reviewed order in ``localStorage``, which meant clearing site data lost an
evening. Both are the same bug wearing different clothes: **the authority for
work a human did was somewhere that does not survive**.

So the authority is a file, and this module owns it.

Shape
-----
One workspace is one directory::

    runs/workspaces/<workspace_id>/workspace.json   # the state, replaced atomically
    runs/workspaces/<workspace_id>/ledger.jsonl     # append-only decision log
    runs/workspaces/<workspace_id>/freeze/          # freeze + pack artifacts

JSON rather than SQLite or a database, deliberately. The whole state is a few
megabytes, one process writes it, and the failure mode that matters is a
half-written file after a power cut — which ``atomic_write_text`` already
answers by writing a sibling temp file and calling ``os.replace``. A database
would add a dependency, a migration story and a daemon to the one machine that
must boot on competition night.

What this module refuses to do
------------------------------
* **Auto-migrate an unknown ``schema_version``.** A workspace written by a
  different build is refused with its version named. Guessing at a migration
  for state that decides a submission is how a review evening turns into a
  wrong answer nobody can explain.
* **Let ``machine`` change after a lock.** :func:`save_review` compares every
  incoming slot's machine record against the one frozen at lock time and
  refuses the whole write on any difference. The three-value model is only
  worth something if the engine's answer is genuinely immutable, and "the
  frontend promises not to touch it" is not immutability.
* **Decide a submission.** Coverage, provenance, the validators and
  ``upload_ready`` stay where they already are: ``POST /api/aic/export``. The
  gates here are the *review* gates — the ones that decide whether a query is
  finished — plus a freeze-time re-check so a client that lies about them still
  cannot produce an official pack.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import unicodedata
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from backend.aic import submission_selection as selection
from backend.aic.atomic_io import atomic_write_text
from backend.aic.ocr_provenance import (
    OcrProvenanceError,
    ocr_evidence_fingerprint,
    ocr_provenance_digest,
)
from backend.aic.trake_validation import temporal_decrease_index

#: Bumped whenever a stored workspace's meaning changes. Never auto-migrated.
SCHEMA_VERSION = 1

# Submission-frame policy is workspace state, not a process-wide UI toggle.  A
# stored workspace made before this gate has no field, so ``from_dict`` gives it
# the safe value and remains byte/backward compatible at schema v1.
SAFE_MAPPED_ONLY = "SAFE_MAPPED_ONLY"
VALIDATED_INTERMEDIATE_KIS_QA = "VALIDATED_INTERMEDIATE_KIS_QA"
FRAME_POLICIES = {SAFE_MAPPED_ONLY, VALIDATED_INTERMEDIATE_KIS_QA}
DEFAULT_SUBMISSION_FRAME_POLICY = SAFE_MAPPED_ONLY
INTERMEDIATE_KIS_QA_FINAL_AUTHORITY = "CONFIRMED_PRACTICALLY_SAFE_WITH_TOLERANCE"
INTERMEDIATE_KIS_QA_FINAL_ALLOWED = (
    INTERMEDIATE_KIS_QA_FINAL_AUTHORITY == "CONFIRMED_PRACTICALLY_SAFE_WITH_TOLERANCE"
)

REPO_ROOT = Path(__file__).resolve().parents[2]

#: Where workspaces live. Overridable so tests never touch the real tree, and
#: so an operator can put the round on a different disk.
WORKSPACE_ROOT_ENV = "AIC_WORKSPACE_ROOT"

WORKSPACE_FILE = "workspace.json"
LEDGER_FILE = "ledger.jsonl"

_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")

#: Query lifecycle. ``LOCKED`` is deliberately absent — it is a badge, not a
#: state, because a clean KIS that nobody has looked at is still work to do.
NOT_SEARCHED = "not_searched"
SEARCHING = "searching"
SEARCH_FAILED = "search_failed"
MACHINE_RESULT = "machine_result"
MACHINE_RESULT_DEGRADED = "machine_result_degraded"
NEEDS_REVIEW = "needs_review"
REVIEWED = "reviewed"
READY = "ready"


class WorkspaceError(Exception):
    """A workspace request that cannot be honoured. Carries an operator-facing message."""


class WorkspaceCorrupt(WorkspaceError):
    """The file on disk is not a workspace this build can read. Fail closed."""


class WorkspaceConflict(WorkspaceError):
    """The caller's revision is behind the file's — someone else wrote first."""


_WORKSPACE_LOCKS_GUARD = threading.Lock()
_WORKSPACE_LOCKS: dict[str, threading.RLock] = {}


@contextmanager
def workspace_write_lock(workspace_id: str):
    """Serialize one workspace's compare-and-swap/write/ledger transaction.

    Inference deliberately runs outside this lock.  A short commit phase may
    reload the latest file, verify the query it acted on, patch only that query,
    and atomically advance the revision.  ``RLock`` keeps ``save`` and
    ``append_ledger`` composable inside that transaction.
    """

    safe_id = _safe_id(workspace_id, what="workspace id")
    with _WORKSPACE_LOCKS_GUARD:
        lock = _WORKSPACE_LOCKS.setdefault(safe_id, threading.RLock())
    with lock:
        yield


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def workspace_root() -> Path:
    raw = os.environ.get(WORKSPACE_ROOT_ENV, "").strip()
    root = Path(raw) if raw else REPO_ROOT / "runs" / "workspaces"
    return root if root.is_absolute() else REPO_ROOT / root


def _safe_id(value: str, *, what: str) -> str:
    """A path component that cannot escape its parent, and says so when it can't.

    ``..`` and separators are rejected rather than sanitised: an id that had to
    be repaired is an id that no longer matches whatever the caller thinks it
    stored, and silently renaming someone's workspace is worse than refusing.
    """
    value = unicodedata.normalize("NFC", value).strip()
    if not _ID_RE.match(value):
        raise WorkspaceError(
            f"{what} {value!r} is not a safe identifier "
            f"(letters, digits, dot, dash, underscore; 1-80 chars)"
        )
    return value


# --------------------------------------------------------------------------
# domain
# --------------------------------------------------------------------------


@dataclass
class RoundQuery:
    """One BTC query and everything a human has decided about it."""

    query_id: str
    query_type: str
    btc_source_text: str = ""
    btc_source_sha256: str = ""
    search_text_vi: str = ""
    search_text_en: str = ""
    source_note: str = ""
    ambiguity_flag: bool = False
    interpretation_note: str = ""
    #: TRAKE only, in order. Empty for KIS/Q&A.
    events: list[str] = field(default_factory=list)
    #: Optional English vector variant, positionally aligned with ``events``.
    events_en: list[str] = field(default_factory=list)
    #: TRAKE only. ``None`` elsewhere. Dynamic — never assumed to be 4.
    n_events: int | None = None
    #: The file this query was imported from, "" when it was pasted.
    source_filename: str = ""
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)

    # --- search -----------------------------------------------------------
    search_state: str = NOT_SEARCHED
    search_error: str = ""
    #: Snapshot/arm/profile detail of the last search. Free-form on purpose:
    #: it is display and provenance material, not something gates read.
    search_meta: dict[str, Any] = field(default_factory=dict)

    # --- machine lock -----------------------------------------------------
    locked: bool = False
    lock: dict[str, Any] | None = None

    # --- review -----------------------------------------------------------
    slots: list[dict[str, Any]] = field(default_factory=list)
    #: A real mutation happened (approval, reorder, exclude, answer, event).
    human_touched: bool = False
    #: The operator explicitly said "I have reviewed this". Separate from
    #: ``human_touched`` on purpose: a query the engine got right needs no
    #: mutation, and demanding one teaches people to click something at random.
    human_review_confirmed: bool = False
    review_confirmed_at: str = ""
    review_confirmed_by: str = ""

    # --- Q&A --------------------------------------------------------------
    answer: str = ""
    #: ``{answer, video_id, frame_id, snapshot_id, confirmed_at}`` or None. The
    #: identity is the **pair** — two videos can both hold frame 3010.
    answer_confirmation: dict[str, Any] | None = None

    # --- pack -------------------------------------------------------------
    in_pack: bool = False
    packed_at: str = ""
    #: Explicit submission membership, stored as immutable machine ranks in
    #: operator order.  The referenced reviewed slot supplies the current
    #: mapped/intermediate identity and provenance; the machine record itself
    #: never moves or changes.
    selected_for_submission: list[int] = field(default_factory=list)
    #: ``None`` inherits the workspace global policy.
    submission_policy_override: dict[str, Any] | None = None
    #: False only for a workspace loaded from the pre-selection schema shape.
    #: It is evidence that the safe compatibility rule below supplied the
    #: initial selection rather than an operator click.
    submission_selection_explicit: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "query_id": self.query_id,
            "query_type": self.query_type,
            "btc_source_text": self.btc_source_text,
            "btc_source_sha256": self.btc_source_sha256,
            "search_text_vi": self.search_text_vi,
            "search_text_en": self.search_text_en,
            "source_note": self.source_note,
            "ambiguity_flag": self.ambiguity_flag,
            "interpretation_note": self.interpretation_note,
            "events": list(self.events),
            "events_en": list(self.events_en),
            "n_events": self.n_events,
            "source_filename": self.source_filename,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "search_state": self.search_state,
            "search_error": self.search_error,
            "search_meta": dict(self.search_meta),
            "locked": self.locked,
            "lock": dict(self.lock) if self.lock else None,
            "slots": list(self.slots),
            "human_touched": self.human_touched,
            "human_review_confirmed": self.human_review_confirmed,
            "review_confirmed_at": self.review_confirmed_at,
            "review_confirmed_by": self.review_confirmed_by,
            "answer": self.answer,
            "answer_confirmation": (
                dict(self.answer_confirmation) if self.answer_confirmation else None
            ),
            "in_pack": self.in_pack,
            "packed_at": self.packed_at,
            "selected_for_submission": list(self.selected_for_submission),
            "submission_policy_override": (
                dict(self.submission_policy_override)
                if self.submission_policy_override is not None
                else None
            ),
            "submission_selection_explicit": self.submission_selection_explicit,
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> RoundQuery:
        if not isinstance(raw, dict):
            raise WorkspaceCorrupt("a query entry is not an object")
        try:
            query_id = str(raw["query_id"])
            query_type = str(raw["query_type"])
        except KeyError as exc:
            raise WorkspaceCorrupt(f"a query entry is missing {exc}") from None
        if query_type not in ("kis", "qa", "trake"):
            raise WorkspaceCorrupt(f"{query_id}: unknown query type {query_type!r}")
        slots = list(raw.get("slots") or [])
        human_touched = bool(raw.get("human_touched", False))
        human_review_confirmed = bool(raw.get("human_review_confirmed", False))
        has_selection = "selected_for_submission" in raw
        if has_selection:
            try:
                selected_for_submission = [
                    int(rank) for rank in (raw.get("selected_for_submission") or [])
                ]
            except (TypeError, ValueError):
                raise WorkspaceCorrupt(
                    f"{query_id}: selected_for_submission is not a list of machine ranks"
                ) from None
            if len(selected_for_submission) > selection.MAX_ROWS_PER_QUERY:
                raise WorkspaceCorrupt(
                    f"{query_id}: selected_for_submission exceeds "
                    f"{selection.MAX_ROWS_PER_QUERY} rows"
                )
            override_raw = raw.get("submission_policy_override")
            try:
                submission_policy_override = (
                    selection.normalize_policy(dict(override_raw))
                    if override_raw is not None
                    else None
                )
            except (TypeError, selection.SelectionError) as exc:
                raise WorkspaceCorrupt(f"{query_id}: invalid submission policy: {exc}") from None
            submission_selection_explicit = bool(raw.get("submission_selection_explicit", True))
        else:
            # Safe legacy migration.  A review mutation/confirmation is an
            # explicit operator ordering, so preserve its exact non-removed
            # rows as SELECTED_ONLY.  An untouched machine query retains the
            # historical full output through the workspace Top-100 default.
            selected_for_submission = (
                [
                    int(slot.get("originalRank", slot.get("rank", 0)))
                    for slot in slots
                    if not slot.get("removed")
                ]
                if human_touched or human_review_confirmed
                else []
            )
            submission_policy_override = (
                {
                    "mode": selection.SELECTED_ONLY,
                    "depth": max(
                        1, min(selection.MAX_ROWS_PER_QUERY, len(selected_for_submission))
                    ),
                    "fill_with_machine_fallback": False,
                }
                if selected_for_submission
                else None
            )
            submission_selection_explicit = False

        return cls(
            query_id=query_id,
            query_type=query_type,
            btc_source_text=str(raw.get("btc_source_text", "")),
            btc_source_sha256=str(raw.get("btc_source_sha256", "")),
            search_text_vi=str(raw.get("search_text_vi", "")),
            search_text_en=str(raw.get("search_text_en", "")),
            events=[str(e) for e in raw.get("events", [])],
            events_en=[str(e) for e in raw.get("events_en", [])],
            n_events=raw.get("n_events"),
            source_filename=str(raw.get("source_filename", "")),
            created_at=str(raw.get("created_at", "")),
            updated_at=str(raw.get("updated_at", "")),
            search_state=str(raw.get("search_state", NOT_SEARCHED)),
            search_error=str(raw.get("search_error", "")),
            search_meta=dict(raw.get("search_meta") or {}),
            locked=bool(raw.get("locked", False)),
            lock=dict(raw["lock"]) if raw.get("lock") else None,
            slots=slots,
            human_touched=human_touched,
            human_review_confirmed=human_review_confirmed,
            review_confirmed_at=str(raw.get("review_confirmed_at", "")),
            review_confirmed_by=str(raw.get("review_confirmed_by", "")),
            source_note=str(raw.get("source_note", "")),
            ambiguity_flag=bool(raw.get("ambiguity_flag", False)),
            interpretation_note=str(raw.get("interpretation_note", "")),
            answer=str(raw.get("answer", "")),
            answer_confirmation=(
                dict(raw["answer_confirmation"]) if raw.get("answer_confirmation") else None
            ),
            in_pack=bool(raw.get("in_pack", False)),
            packed_at=str(raw.get("packed_at", "")),
            selected_for_submission=selected_for_submission,
            submission_policy_override=submission_policy_override,
            submission_selection_explicit=submission_selection_explicit,
        )


@dataclass
class Workspace:
    workspace_id: str
    name: str = ""
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)
    #: Monotonic. A caller that saves with a stale revision is refused rather
    #: than allowed to overwrite work it never saw (§41 "stale revision").
    revision: int = 0
    operator: str = ""
    #: ``GET /api/aic/config`` as it stood when the workspace was created —
    #: manifest identity, expected count, round policy, retrieval profile.
    #: Recorded so a mid-round config change is *visible* as drift rather than
    #: silently redefining what the round was.
    config_snapshot: dict[str, Any] = field(default_factory=dict)
    queries: dict[str, RoundQuery] = field(default_factory=dict)
    freeze: dict[str, Any] | None = None
    submission: dict[str, Any] | None = None
    submission_frame_policy: str = DEFAULT_SUBMISSION_FRAME_POLICY
    #: Fast contest default. Individual queries may override it without
    #: mutating candidate membership or machine evidence.
    submission_policy: dict[str, Any] = field(default_factory=selection.default_policy)
    #: Immutable records of numbered competition attempts.  ``submission``
    #: remains the latest result for old clients.
    submission_attempts: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": SCHEMA_VERSION,
            "workspace_id": self.workspace_id,
            "name": self.name,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "revision": self.revision,
            "operator": self.operator,
            "config_snapshot": dict(self.config_snapshot),
            # A list, not an object: JSON object key order is not guaranteed to
            # round-trip meaningfully and the review order of queries matters.
            "queries": [q.to_dict() for q in self.queries.values()],
            "freeze": dict(self.freeze) if self.freeze else None,
            "submission": dict(self.submission) if self.submission else None,
            "submission_frame_policy": self.submission_frame_policy,
            "submission_policy": dict(self.submission_policy),
            "submission_attempts": [dict(row) for row in self.submission_attempts],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Workspace:
        if not isinstance(raw, dict):
            raise WorkspaceCorrupt("workspace file is not a JSON object")
        version = raw.get("schema_version")
        if version != SCHEMA_VERSION:
            raise WorkspaceCorrupt(
                f"workspace schema_version is {version!r}, this build reads "
                f"{SCHEMA_VERSION}. Refusing to migrate automatically — state that "
                f"decides a submission is not something to guess at."
            )
        entries = raw.get("queries")
        if not isinstance(entries, list):
            raise WorkspaceCorrupt("workspace 'queries' is not a list")
        queries: dict[str, RoundQuery] = {}
        for entry in entries:
            query = RoundQuery.from_dict(entry)
            if query.query_id in queries:
                raise WorkspaceCorrupt(f"duplicate query id in workspace: {query.query_id}")
            queries[query.query_id] = query
        frame_policy = str(raw.get("submission_frame_policy") or DEFAULT_SUBMISSION_FRAME_POLICY)
        if frame_policy not in FRAME_POLICIES:
            raise WorkspaceCorrupt(
                f"workspace submission_frame_policy is {frame_policy!r}; supported values "
                f"are {sorted(FRAME_POLICIES)}"
            )
        attempts = raw.get("submission_attempts") or []
        if not isinstance(attempts, list) or not all(isinstance(row, dict) for row in attempts):
            raise WorkspaceCorrupt("workspace 'submission_attempts' is not a list of objects")
        try:
            submission_policy = selection.normalize_policy(raw.get("submission_policy"))
        except (TypeError, selection.SelectionError) as exc:
            raise WorkspaceCorrupt(f"workspace submission_policy is invalid: {exc}") from None
        return cls(
            workspace_id=str(raw.get("workspace_id", "")),
            name=str(raw.get("name", "")),
            created_at=str(raw.get("created_at", "")),
            updated_at=str(raw.get("updated_at", "")),
            revision=int(raw.get("revision", 0)),
            operator=str(raw.get("operator", "")),
            config_snapshot=dict(raw.get("config_snapshot") or {}),
            queries=queries,
            freeze=dict(raw["freeze"]) if raw.get("freeze") else None,
            submission=dict(raw["submission"]) if raw.get("submission") else None,
            submission_frame_policy=frame_policy,
            submission_policy=submission_policy,
            submission_attempts=[dict(row) for row in attempts],
        )


# --------------------------------------------------------------------------
# slot helpers — the same derivation the frontend's reviewFrame.ts performs
# --------------------------------------------------------------------------


def export_frame_id(slot: dict[str, Any]) -> int:
    """``approved ?? machine ?? frame_id`` — the frame this slot would submit.

    Mirrors ``exportFrameId`` in ``frontend/src/aic/reviewFrame.ts``. Written
    twice on purpose: the browser needs it to render, and the server needs it to
    judge, and a server that asked the browser what a slot submits would not be
    an authority at all.
    """
    approved = slot.get("approvedFrameId")
    if approved is not None:
        return int(approved)
    machine = slot.get("machine")
    if isinstance(machine, dict) and machine.get("frameId") is not None:
        return int(machine["frameId"])
    return int(slot.get("frame_id", 0))


def export_video_id(slot: dict[str, Any]) -> str:
    """``approvedVideoId ?? machine.videoId ?? video_id`` for submission."""
    approved = slot.get("approvedVideoId")
    if approved:
        return str(approved)
    machine = slot.get("machine")
    if isinstance(machine, dict) and machine.get("videoId"):
        return str(machine["videoId"])
    return str(slot.get("video_id", ""))


def _machine_of(slot: dict[str, Any]) -> dict[str, Any] | None:
    machine = slot.get("machine")
    return machine if isinstance(machine, dict) else None


def exportable_slots(slots: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    return [s for s in slots if not s.get("removed")]


def effective_submission_policy(workspace: Workspace, query: RoundQuery) -> dict[str, Any]:
    return selection.normalize_policy(
        query.submission_policy_override or workspace.submission_policy
    )


def compose_query_submission(workspace: Workspace, query: RoundQuery) -> selection.Composition:
    """The sole preview/freeze/pack composition entry point."""

    return selection.compose_submission(
        query_type=query.query_type,
        slots=query.slots,
        selected_original_ranks=query.selected_for_submission,
        policy=effective_submission_policy(workspace, query),
    )


def duplicate_slot_count(slots: Iterable[dict[str, Any]], query_type: str) -> int:
    """Wasted slots — ranks spending a guess on an identity already submitted.

    Slots, not groups: three rows on one frame waste two. TRAKE is excluded by
    **query type**, not by ``len(frame_ids) > 1``: a TRAKE answer's identity is
    its whole tuple even when the tuple has one moment, and typing the rule as
    "more than one frame" puts a one-event TRAKE into the KIS domain, where a
    legitimate repeat would be reported as waste.
    """
    if query_type == "trake":
        return 0
    seen: dict[tuple[str, int], int] = {}
    wasted = 0
    for slot in exportable_slots(slots):
        key = (export_video_id(slot), export_frame_id(slot))
        seen[key] = seen.get(key, 0) + 1
        if seen[key] > 1:
            wasted += 1
    return wasted


def decoded_slot_count(slots: Iterable[dict[str, Any]]) -> int:
    """Slots whose submitted frame came from a human decoding the video."""
    return sum(1 for s in exportable_slots(slots) if s.get("approvalSource") == "decoded_manual")


def trake_problems(
    query: RoundQuery, *, submission_rows: Iterable[dict[str, Any]] | None = None
) -> list[str]:
    """Why this TRAKE query's tuples are not submittable yet.

    Two rules, both errors rather than warnings: a row whose frame count is not
    exactly ``n_events`` scores zero for the *whole query*, and a tuple whose
    moments are out of time order is not the sequence that was asked for.
    """
    if query.query_type != "trake":
        return []
    problems: list[str] = []
    width = query.n_events or len(query.events)
    if width <= 0:
        return ["this TRAKE query has no events — n_events is unknown"]
    wrong: list[str] = []
    unordered: list[str] = []
    rows = exportable_slots(query.slots) if submission_rows is None else list(submission_rows)
    for slot in rows:
        frames = slot.get("frame_ids") or []
        rank = slot.get("originalRank", slot.get("rank", "?"))
        if len(frames) != width:
            missing = width - len(frames)
            wrong.append(
                f"rank {rank} has {len(frames)}/{width}" + (f" (−{missing})" if missing > 0 else "")
            )
            continue
        if temporal_decrease_index(frames) is not None:
            unordered.append(f"rank {rank}")
    if wrong:
        problems.append(
            f"{len(wrong)} row(s) do not carry exactly {width} frame(s): "
            + ", ".join(wrong[:5])
            + (" …" if len(wrong) > 5 else "")
        )
    if unordered:
        problems.append(
            f"{len(unordered)} row(s) have moments out of time order: " + ", ".join(unordered[:5])
        )
    return problems


def qa_visual_digest(rows: Iterable[dict[str, Any]]) -> str:
    """Bind the ordered final visuals: one answer is serialized on every QA row.

    Score, carrier rank and decode timestamps are not visual identity. Frame kind,
    video bytes, decoded pixels and PTS are; re-decoding equivalent evidence is safe.
    """
    visuals = []
    for slot in rows:
        provenance = slot.get("videoBackedProvenance") or {}
        visuals.append(
            {
                "video_id": export_video_id(slot),
                "frame_id": export_frame_id(slot),
                "kind": "VIDEO_BACKED_INTERMEDIATE"
                if slot.get("approvalSource") == "decoded_manual"
                else "MAP_KEYFRAME",
                "provenance": {
                    key: provenance.get(key)
                    for key in ("video_stable_identity", "pixel_sha256", "decoded_pts_time")
                },
            }
        )
    return hashlib.sha256(
        json.dumps(visuals, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def qa_status(
    query: RoundQuery, *, submission_rows: Iterable[dict[str, Any]] | None = None
) -> tuple[str, str]:
    """``(status, message)`` where status is ``ok`` / ``missing`` / ``stale``.

    The confirmation binds the ordered final visual digest, rank 1 identity,
    locked ``snapshot_id`` and answer text. Legacy confirmations without the
    digest require reconfirmation. Binding on
    ``frame_id`` alone is the bug this exists to prevent: ``L21_V004/3010`` and
    ``L30_V017/3010`` are different pictures of different videos, and an answer
    confirmed for the first reads as still-valid for the second.
    """
    if query.query_type != "qa":
        return "n/a", ""
    if not query.answer.strip():
        return "missing", "Q&A needs a non-empty answer — an empty answer scores 0"
    confirmation = query.answer_confirmation
    if not confirmation:
        return "missing", "the answer has not been confirmed against rank 1's identity"
    rows = exportable_slots(query.slots) if submission_rows is None else list(submission_rows)
    if not rows:
        return "missing", "there is no rank 1 to bind the answer to"
    rank1 = rows[0]
    current_video = export_video_id(rank1)
    current_frame = export_frame_id(rank1)
    locked_snapshot = str((query.lock or {}).get("snapshot_id", ""))
    reasons: list[str] = []
    if confirmation.get("invalidated_at"):
        reasons.append("visual selection changed; explicit reconfirmation required")
    if confirmation.get("visual_selection_sha256") != qa_visual_digest(rows):
        reasons.append("visual selection changed or legacy review has no visual digest")
    if str(confirmation.get("answer", "")) != query.answer:
        reasons.append("the answer text changed since it was confirmed")
    if str(confirmation.get("video_id", "")) != current_video:
        reasons.append(
            f"rank 1 is now video {current_video} "
            f"(confirmed for {confirmation.get('video_id', '')})"
        )
    if int(confirmation.get("frame_id", -1)) != current_frame:
        reasons.append(
            f"rank 1 is now frame {current_frame} "
            f"(confirmed for {confirmation.get('frame_id', '')})"
        )
    if locked_snapshot and str(confirmation.get("snapshot_id", "")) != locked_snapshot:
        reasons.append("the machine lock was discarded and searched again")
    if reasons:
        return "stale", "QA review stale — visual selection changed (Q&A_STALE): " + "; ".join(
            reasons
        )
    return "ok", ""


@dataclass(frozen=True)
class Blocker:
    code: str
    message: str


def query_blockers(
    query: RoundQuery,
    *,
    mapped_only: bool | None,
    submission_rows: Iterable[dict[str, Any]] | None = None,
) -> list[Blocker]:
    """Everything standing between this query and ``REVIEWED``.

    ``mapped_only=None`` means the server could not tell us the round policy.
    That is not "probably false": it is fail-closed, and a slot holding a
    decoded frame blocks until the policy is readable again.
    """
    out: list[Blocker] = []
    if not query.locked:
        return out
    rows = exportable_slots(query.slots) if submission_rows is None else list(submission_rows)
    if not rows:
        out.append(Blocker("no_slots", "every slot is excluded — there is nothing to submit"))
    if (query.lock or {}).get("non_standard"):
        out.append(
            Blocker(
                "non_standard",
                "this ranking was locked from a degraded or non-baseline retrieval run — "
                "it can be reviewed, but it can never enter an official pack",
            )
        )
    wasted = duplicate_slot_count(rows, query.query_type)
    if wasted:
        out.append(
            Blocker(
                "collision",
                f"{wasted} slot(s) answer with a frame another rank already answers with — "
                f"each one spends a guess on an identity that is already submitted",
            )
        )
    status, message = qa_status(query, submission_rows=rows)
    if status in ("missing", "stale"):
        out.append(Blocker(f"qa_{status}", message))
    for problem in trake_problems(query, submission_rows=rows):
        out.append(Blocker("trake_invalid", problem))
    decoded = decoded_slot_count(rows)
    if decoded:
        if mapped_only is None:
            out.append(
                Blocker(
                    "policy_unknown",
                    f"{decoded} slot(s) hold a decoded frame and the round policy could not "
                    f"be read — blocked until /api/aic/config answers",
                )
            )
        elif mapped_only:
            out.append(
                Blocker(
                    "mapped_only",
                    f"{decoded} slot(s) hold a manually decoded frame, and this round is "
                    f"mapped-only — only BTC keyframes may be submitted",
                )
            )
        elif query.query_type == "trake":
            out.append(
                Blocker(
                    "intermediate_trake",
                    f"{decoded} slot(s) hold a decoded frame, but the validated "
                    "intermediate policy is KIS/QA-only — TRAKE remains mapped-only",
                )
            )
        else:
            from backend.aic.provenance import DECODE_LEDGER, attestation_problem

            invalid: list[str] = []
            for slot in rows:
                if slot.get("approvalSource") != "decoded_manual":
                    continue
                video_id = export_video_id(slot)
                frame_id = export_frame_id(slot)
                problem = attestation_problem(
                    slot.get("videoBackedProvenance") or {},
                    DECODE_LEDGER.metadata(video_id, frame_id),
                    video_id,
                    frame_id,
                )
                if problem:
                    rank = slot.get("originalRank", slot.get("rank", "?"))
                    invalid.append(f"rank {rank} {video_id}:{frame_id}: {problem}")
            if invalid:
                out.append(
                    Blocker(
                        "intermediate_attestation_invalid",
                        f"{len(invalid)} intermediate attestation(s) are not currently "
                        "server-verifiable — " + "; ".join(invalid[:3]),
                    )
                )
    return out


def query_state(
    query: RoundQuery,
    *,
    mapped_only: bool | None,
    submission_rows: Iterable[dict[str, Any]] | None = None,
) -> str:
    """The one function every screen reads. Overview never counts for itself."""
    if not query.locked:
        return query.search_state
    if (
        query_blockers(query, mapped_only=mapped_only, submission_rows=submission_rows)
        or not query.human_review_confirmed
    ):
        return NEEDS_REVIEW
    return READY if query.in_pack else REVIEWED


def query_badges(query: RoundQuery) -> list[str]:
    """Properties, orthogonal to state. ``LOCKED`` lives here, not in the state."""
    badges: list[str] = []
    if query.locked:
        badges.append("LOCKED")
    if query.human_touched:
        badges.append("HUMAN_TOUCHED")
    if query.human_review_confirmed:
        badges.append("HUMAN_REVIEW_CONFIRMED")
    lock = query.lock or {}
    if lock.get("non_standard"):
        badges.append("NON-STANDARD")
    if lock.get("degraded") or query.search_state == MACHINE_RESULT_DEGRADED:
        badges.append("DEGRADED")
    return badges


def normalized_query_sha256(query: RoundQuery) -> str:
    """Whitespace-insensitive identity used only to flag duplicated prompts."""
    text = query.btc_source_text or query.search_text_vi or "\n".join(query.events)
    normalized = " ".join(text.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest() if normalized else ""


def duplicate_peers(workspace: Workspace) -> dict[str, str]:
    """Map each duplicate query to the most natural other id in its group."""
    groups: dict[tuple[str, str], list[str]] = {}
    for query in workspace.queries.values():
        digest = normalized_query_sha256(query)
        if digest:
            groups.setdefault((query.query_type, digest), []).append(query.query_id)

    def key(query_id: str) -> tuple[int, str]:
        match = re.search(r"-(\d+)-(?:kis|qa|trake)$", query_id, re.IGNORECASE)
        return (int(match.group(1)) if match else 10**9, query_id)

    peers: dict[str, str] = {}
    for ids in groups.values():
        if len(ids) < 2:
            continue
        ordered = sorted(ids, key=key)
        for query_id in ordered:
            peers[query_id] = next(candidate for candidate in ordered if candidate != query_id)
    return peers


# --------------------------------------------------------------------------
# persistence
# --------------------------------------------------------------------------


def workspace_dir(workspace_id: str) -> Path:
    return workspace_root() / _safe_id(workspace_id, what="workspace id")


def workspace_path(workspace_id: str) -> Path:
    return workspace_dir(workspace_id) / WORKSPACE_FILE


def ledger_path(workspace_id: str) -> Path:
    return workspace_dir(workspace_id) / LEDGER_FILE


def new_workspace_id() -> str:
    from uuid import uuid4

    return f"ws-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}-{uuid4().hex[:6]}"


def create(
    *, name: str = "", operator: str = "", config_snapshot: dict[str, Any] | None = None
) -> Workspace:
    workspace = Workspace(
        workspace_id=new_workspace_id(),
        name=name.strip(),
        operator=operator.strip(),
        config_snapshot=dict(config_snapshot or {}),
    )
    save(workspace)
    return workspace


def load(workspace_id: str) -> Workspace:
    path = workspace_path(workspace_id)
    if not path.exists():
        raise WorkspaceError(f"no workspace {workspace_id!r} under {workspace_root()}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        raise WorkspaceCorrupt(f"{path} is not UTF-8: {exc}") from None
    except json.JSONDecodeError as exc:
        # Refused, not repaired. A truncated workspace usually means a crash
        # mid-write, and the atomic writer means the *previous* good file is
        # what should be there — so the honest answer is "this is broken",
        # not a best-effort parse that silently drops half a round.
        raise WorkspaceCorrupt(
            f"{path} is not valid JSON ({exc}). The file was not repaired: "
            f"restore it, or start a new workspace."
        ) from None
    workspace = Workspace.from_dict(raw)
    # The directory name is the identity that matters — a copied directory
    # keeps working, and an id inside the file that disagrees with it is the
    # kind of drift that later points a freeze at the wrong round.
    workspace.workspace_id = _safe_id(workspace_id, what="workspace id")
    return workspace


def save(workspace: Workspace, *, expected_revision: int | None = None) -> Workspace:
    """Bump the revision and replace the file atomically.

    ``expected_revision`` is optimistic concurrency: two browser tabs on one
    workspace is a normal accident, and the second write silently clobbering
    the first is exactly the "silent overwrite path" this build must not have.
    """
    with workspace_write_lock(workspace.workspace_id):
        path = workspace_path(workspace.workspace_id)
        if expected_revision is not None and path.exists():
            current = load(workspace.workspace_id).revision
            if current != expected_revision:
                raise WorkspaceConflict(
                    f"this workspace has moved on (revision {current}, you have "
                    f"{expected_revision}) — reload before saving so you do not "
                    f"overwrite work you have not seen"
                )
        workspace.revision += 1
        workspace.updated_at = _now()
        with atomic_write_text(path, newline="\n") as handle:
            json.dump(workspace.to_dict(), handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    return workspace


def listing() -> list[dict[str, Any]]:
    """Every readable workspace, newest first. A corrupt one is listed as such."""
    root = workspace_root()
    if not root.exists():
        return []
    out: list[dict[str, Any]] = []
    for child in sorted(root.iterdir(), reverse=True):
        if not (child / WORKSPACE_FILE).exists():
            continue
        try:
            workspace = load(child.name)
        except WorkspaceError as exc:
            out.append({"workspace_id": child.name, "readable": False, "error": str(exc)})
            continue
        out.append(
            {
                "workspace_id": workspace.workspace_id,
                "readable": True,
                "name": workspace.name,
                "created_at": workspace.created_at,
                "updated_at": workspace.updated_at,
                "revision": workspace.revision,
                "queries": len(workspace.queries),
            }
        )
    return out


# --------------------------------------------------------------------------
# decision ledger
# --------------------------------------------------------------------------

LEDGER_KINDS = (
    "workspace_created",
    "query_created",
    "query_imported",
    "query_replaced",
    "query_deleted",
    "search",
    "lock",
    "approval",
    "group",
    "rank",
    "exclude",
    "answer",
    "trake_event",
    "manual_injection",
    "within_video_search",
    "review_confirmed",
    "pack",
    "submission_policy",
    "submission_selection",
    "freeze",
    "validation",
)


def append_ledger(workspace_id: str, entry: dict[str, Any]) -> dict[str, Any]:
    """One decision, appended. Never rewritten, never deduplicated away.

    Append-only JSONL rather than a field inside ``workspace.json``: the ledger
    is the thing that answers "why does the submission say this", and a log that
    lives inside the document it describes is rewritten every time that document
    is saved. This one is only ever opened with ``"a"``.
    """
    record = {"at": _now(), "workspace_id": workspace_id, **entry}
    with workspace_write_lock(workspace_id):
        path = ledger_path(workspace_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def read_ledger(workspace_id: str, *, limit: int | None = None) -> list[dict[str, Any]]:
    path = ledger_path(workspace_id)
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                # One unreadable line does not invalidate the log; it is
                # reported in place so nobody thinks the record is complete.
                rows.append({"at": "", "kind": "unreadable", "raw": line[:200]})
    if limit is not None and limit >= 0:
        return rows[-limit:]
    return rows


# --------------------------------------------------------------------------
# mutations that carry an invariant
# --------------------------------------------------------------------------


def _machine_fingerprint(slots: Iterable[dict[str, Any]]) -> dict[int, tuple]:
    """Machine rank, identity and full OCR evidence — what must not move."""
    out: dict[int, tuple] = {}
    for slot in slots:
        machine = _machine_of(slot)
        if machine is None:
            continue
        rank = int(slot.get("originalRank", slot.get("rank", 0)))
        if rank in out:
            raise WorkspaceError(f"duplicate machine originalRank {rank}")
        try:
            evidence = ocr_evidence_fingerprint(machine.get("ocrEvidence"))
            slot_evidence = ocr_evidence_fingerprint(slot.get("ocr_evidence"))
        except OcrProvenanceError as exc:
            raise WorkspaceError(f"rank {rank} has invalid machine OCR evidence: {exc}") from exc
        if evidence != slot_evidence:
            raise WorkspaceError(
                f"rank {rank} has inconsistent machine.ocrEvidence and slot ocr_evidence"
            )
        out[rank] = (
            str(machine.get("videoId") or slot.get("video_id", "")),
            machine.get("frameId"),
            tuple(machine.get("frameIds") or []),
            evidence,
            slot_evidence,
        )
    return out


def machine_evidence_digest(
    slots: Iterable[dict[str, Any]], *, ocr_provenance: dict[str, Any] | None = None
) -> str:
    """Canonical digest of locked ranking, identities, evidence and OCR config."""
    fingerprint = _machine_fingerprint(slots)
    payload: dict[str, Any] = {
        "machine": [
            {
                "original_rank": rank,
                "video_id": value[0],
                "frame_id": value[1],
                "frame_ids": list(value[2]),
                "ocr_evidence_sha256": value[3],
                "slot_ocr_evidence_sha256": value[4],
            }
            for rank, value in sorted(fingerprint.items())
        ]
    }
    if ocr_provenance is not None:
        try:
            payload["ocr_provenance_sha256"] = ocr_provenance_digest(ocr_provenance)
        except OcrProvenanceError as exc:
            raise WorkspaceError(f"invalid locked OCR provenance: {exc}") from exc
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def save_review(query: RoundQuery, slots: list[dict[str, Any]], *, touched: bool) -> None:
    """Replace the working order, refusing any write that moved ``machine``.

    This is the server-side half of "the engine's answer is immutable". The
    browser is where reordering and approving happen — those are pure functions
    over an array and belong next to the renderer — but *whether the result is
    still the same ranking* is not something the browser can be trusted to
    assert about itself.
    """
    if not query.locked or query.lock is None:
        raise WorkspaceError(f"{query.query_id}: review state can only be saved after Machine LOCK")
    before = _machine_fingerprint(query.slots)
    after = _machine_fingerprint(slots)
    if set(before) != set(after):
        missing = sorted(set(before) - set(after))
        extra = sorted(set(after) - set(before))
        raise WorkspaceError(
            f"{query.query_id}: the locked ranking has "
            + (f"lost rank(s) {missing[:5]}" if missing else "")
            + (" and " if missing and extra else "")
            + (f"gained rank(s) {extra[:5]}" if extra else "")
            + " — a reviewed list may be reordered, not resized. Discard the lock to "
            "search again."
        )
    changed = [rank for rank, value in before.items() if after.get(rank) != value]
    if changed:
        raise WorkspaceError(
            f"{query.query_id}: rank(s) {changed[:5]} changed the machine frame, ranking, "
            f"or evidence frozen at lock time. `machine` is what the engine said; only "
            f"`approved` may be written by a human. Refusing the whole save."
        )
    locked_digest = str(query.lock.get("machine_evidence_sha256", ""))
    if locked_digest:
        current_digest = machine_evidence_digest(
            slots,
            ocr_provenance=(query.search_meta.get("ocr_provenance") or None),
        )
        if current_digest != locked_digest:
            raise WorkspaceError(
                f"{query.query_id}: machine evidence no longer matches the server-authored "
                "Machine LOCK digest. Discard the lock and search again."
            )
    query.slots = slots
    if touched:
        query.human_touched = True
    query.updated_at = _now()


def invalidate_review_confirmation(query: RoundQuery, *, reason: str) -> bool:
    """Drop ``REVIEWED`` when a mutation reopened a gate. Returns True if it did."""
    if not query.human_review_confirmed:
        return False
    query.human_review_confirmed = False
    query.review_confirmed_at = ""
    query.in_pack = False
    query.packed_at = ""
    query.search_meta["review_reopened"] = reason
    return True


def discard_lock(query: RoundQuery) -> None:
    """Undo the freeze. Destructive by design, and it keeps the BTC source.

    Everything downstream of the machine ranking is invalidated together —
    approvals, suggestions, group ids, the Q&A confirmation, the review
    confirmation and pack membership — because every one of them was a
    statement *about that ranking*. Keeping any of them would leave a decision
    on screen that no longer refers to anything.
    """
    query.locked = False
    query.lock = None
    query.slots = []
    query.search_state = NOT_SEARCHED
    query.search_error = ""
    query.search_meta = {}
    query.human_touched = False
    query.human_review_confirmed = False
    query.review_confirmed_at = ""
    query.review_confirmed_by = ""
    query.answer_confirmation = None
    query.in_pack = False
    query.packed_at = ""
    query.selected_for_submission = []
    query.submission_policy_override = None
    query.submission_selection_explicit = True
    query.updated_at = _now()


def round_counts(workspace: Workspace, *, mapped_only: bool | None) -> dict[str, int]:
    """The Overview's twelve numbers, derived from the same functions Review uses."""
    counts = {
        "total": len(workspace.queries),
        NOT_SEARCHED: 0,
        SEARCHING: 0,
        SEARCH_FAILED: 0,
        MACHINE_RESULT: 0,
        MACHINE_RESULT_DEGRADED: 0,
        NEEDS_REVIEW: 0,
        REVIEWED: 0,
        READY: 0,
        "confirmed_review_count": 0,
        "locked_unreviewed": 0,
        "unresolved_collisions": 0,
        "qa_missing_or_stale": 0,
        "trake_invalid": 0,
        "non_standard": 0,
        "in_pack": 0,
    }
    for query in workspace.queries.values():
        composition = compose_query_submission(workspace, query) if query.locked else None
        rows = composition.slots if composition is not None else None
        state = query_state(query, mapped_only=mapped_only, submission_rows=rows)
        if composition is not None and composition.blocking_issues:
            state = NEEDS_REVIEW
        counts[state] = counts.get(state, 0) + 1
        if query.human_review_confirmed:
            counts["confirmed_review_count"] += 1
        if query.locked and not query.human_review_confirmed:
            counts["locked_unreviewed"] += 1
        counts["unresolved_collisions"] += duplicate_slot_count(rows or [], query.query_type) + sum(
            issue.get("code") == "DUPLICATE_CANDIDATE"
            for issue in (composition.blocking_issues if composition is not None else [])
        )
        # Only locked queries can carry these, because only they have an
        # identity to bind to. Counting an unsearched Q&A as "answer missing"
        # would put work on the Overview that nobody can do yet, and the number
        # would disagree with the query's own (empty) blocker list.
        if (
            query.locked
            and query.query_type == "qa"
            and qa_status(query, submission_rows=rows)[0] in ("missing", "stale")
        ):
            counts["qa_missing_or_stale"] += 1
        if query.locked and trake_problems(query, submission_rows=rows):
            counts["trake_invalid"] += 1
        if (query.lock or {}).get("non_standard"):
            counts["non_standard"] += 1
        if query.in_pack:
            counts["in_pack"] += 1
    return counts
