"""HTTP surface for the Round Workspace.

The shape of the contract, and why it is this shape:

**The server runs the search.** ``POST .../query/{id}/search`` calls the same
``aic_search`` handler ``/api/aic/search`` exposes and stores the results in the
workspace. This is not a second retrieval path — it is the same function with
persistence attached — and it buys two things a client-side call cannot: a
``MACHINE_RESULT`` that survives a backend restart, and a lock the server can
verify instead of believe.

**The lock is verified, not trusted.** ``loadMachineSlots`` in the browser is
still the one writer of ``machine``, exactly as the cleanup left it. But the
server kept the results it produced, so ``POST .../lock`` re-derives what those
records must be and refuses the lock if a single one differs. The seam is wired
*and* forgery is impossible; neither property required giving up the other.

**Review mutations are computed in the browser and validated here.** Reordering
and approving are pure functions over an array (``reviewFrame.ts``,
``collision.ts``) and belong beside the renderer. What the browser cannot be
trusted to assert about itself is whether the result is still the same ranking,
so :func:`backend.aic.workspace.save_review` re-checks every machine record on
every save.

**Nothing here decides a submission.** Freeze re-runs the review gates
server-side and writes an immutable reviewed CSV with its sha; pack hands that
sha and those rows to the existing ``/api/aic/export`` route, which owns
coverage, provenance, both validators and ``upload_ready``. There is exactly one
implementation of each of those and it is not in this file.
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Query

from backend.aic import official, query_intake
from backend.aic import workspace as ws
from backend.aic.keyframes import (
    VIDEO_ID_RE,
    btc_keyframe_path,
    keyframe_url,
    keyframes_root,
)
from backend.aic.ocr_provenance import (
    OcrProvenanceError,
    canonical_ocr_evidence,
    ocr_evidence_fingerprint,
    ocr_provenance_digest,
)
from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer
from backend.aic.service import TranslationUnavailable
from backend.aic.snapshot import snapshot_id
from backend.aic.submission import MAX_ANSWER_CHARS, export_answers_aic_ranked_csv
from backend.api.aic_models import (
    AicExportRequest,
    AicResultItem,
    AicSearchRequest,
    AicSearchResponse,
    AicSearchV2Phase3,
    AicWithinVideoItem,
    AicWithinVideoRequest,
    AicWithinVideoResponse,
)
from backend.api.aic_workspace_models import (
    MAX_SLOTS,
    AnswerRequest,
    BlockerModel,
    ConfirmReviewRequest,
    FreezeRequest,
    ImportRequest,
    ImportResponse,
    ImportVerdict,
    LedgerResponse,
    LockRequest,
    ManualFrameImportRequest,
    PackRequest,
    PackSubmissionRequest,
    QueryCreateRequest,
    QueryUpdateRequest,
    QueryView,
    ReviewSaveRequest,
    SearchQueryRequest,
    WorkspaceCreateRequest,
    WorkspaceSummary,
    WorkspaceView,
)

logger = logging.getLogger("aic.workspace")

router = APIRouter(tags=["aic-workspace"])


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _operator_machine_results(
    response: AicSearchResponse, *, experimental_search_v2: bool
) -> tuple[list[dict[str, Any]], str, str]:
    """Choose the workspace's initial machine ranking without recomputing it.

    The legacy response remains authoritative while the flag is off. With the
    flag on, a valid 100-slot X3 output is projected into the existing operator
    row shape in its received order. The projection copies X3 rank, official
    identity, score, and sources exactly; it never resolves ``n`` from
    ``frame_idx``. Existing legacy decoration is reused only when that exact
    official identity was already present in the same response.
    """

    legacy = [item.model_dump() for item in response.results]
    if not experimental_search_v2:
        return legacy, "legacy", ""

    raw_phase3 = response.search_v2_phase3
    try:
        phase3 = AicSearchV2Phase3.model_validate(
            raw_phase3.model_dump() if hasattr(raw_phase3, "model_dump") else raw_phase3
        )
    except Exception:  # noqa: BLE001 - malformed optional output must fall back safely
        return (
            legacy,
            "legacy_search_v2_fallback",
            "Search V2 X3 output was invalid; using legacy slots",
        )

    slots = phase3.final_slots
    usable = (
        phase3.status in {"complete", "partial"}
        and not phase3.fallback_used
        and len(slots) == MAX_SLOTS
        and phase3.usage.final_slot_count == MAX_SLOTS
        and all(
            slot.rank == index
            and bool(VIDEO_ID_RE.fullmatch(slot.video_id))
            and slot.frame_idx >= 0
            and math.isfinite(slot.score)
            for index, slot in enumerate(slots, start=1)
        )
    )
    if not usable:
        return (
            legacy,
            "legacy_search_v2_fallback",
            "Search V2 X3 output was missing a usable 100-slot final ranking; using legacy slots",
        )

    decorated = {(item["video_id"], item["frame_id"]): item for item in legacy}
    projected: list[dict[str, Any]] = []
    for slot in slots:
        item = deepcopy(decorated.get((slot.video_id, slot.frame_idx), {}))
        item.update(
            {
                "rank": slot.rank,
                "video_id": slot.video_id,
                "frame_id": slot.frame_idx,
                "frame_ids": [slot.frame_idx],
                "score": slot.score,
                "arms": list(slot.sources),
                "arm_ranks": {},
            }
        )
        projected.append(AicResultItem.model_validate(item).model_dump())
    return projected, "search_v2_x3_final_slots", ""


# --------------------------------------------------------------------------
# round policy — the one place the frontend learns what this round allows
# --------------------------------------------------------------------------


def round_policy() -> dict[str, Any]:
    """What this round permits, read from the server's own configuration.

    ``mapped_only`` defaults to true because that is the domain default the
    engine already runs under while BTC's Q-05 (does an unmapped frame id
    score?) is unresolved — see ``backend/aic/densify.py``. It is a value, not
    a constant baked into a component, so a round that answers Q-05 differently
    is one environment variable away rather than a rebuild.
    """
    import os

    raw = os.environ.get("AIC_MAPPED_ONLY", "1").strip().lower()
    # ``btc_query_files`` is published for one reason: when it is set, the export
    # cross-checks BTC's own file list against the queries being packed and
    # refuses any file with no answer. That is right on submission night and it
    # also means a *partial* pack cannot be built at all in this configuration —
    # so the screen that offers a rehearsal pack has to be able to say so before
    # the operator ticks the box, instead of after a 422.
    return {
        "mapped_only": raw not in ("0", "false", "no", "off"),
        "btc_query_files": os.environ.get("AIC_BTC_QUERY_FILES", "").strip(),
    }


def retrieval_profile() -> dict[str, Any]:
    """The round's retrieval baseline, read off the values retrieval really uses.

    ``arms`` comes from the **running service's** configured arms, not from
    ``service.DEFAULT_ARMS``. Those are the same list in production, and taking
    the constant would have been simpler — but they are not the same list on a
    machine deployed with a different arm set, and a profile that names an arm
    this process cannot run is not a profile, it is a 422 waiting for the
    operator's first Search. Reading ``.arms`` touches no model: the specs are
    populated at construction and the towers load lazily behind the service's
    own lock.

    ``k`` and ``top`` are the ``AicSearchRequest`` defaults, quoted from the
    model rather than retyped so the two cannot drift.
    """
    from backend.api.aic_models import AicSearchRequest

    defaults = AicSearchRequest(query_en="x")
    try:
        from backend.api.aic_routes import get_service

        arms = list(get_service().arms)
    except Exception:  # pragma: no cover - a service that cannot even be built
        from backend.aic.service import DEFAULT_ARMS

        arms = [arm.name for arm in DEFAULT_ARMS]
    from backend.api.aic_routes import center_max_rank, diversify_enabled

    return {
        "name": "Round 1 Baseline",
        "arms": arms,
        "k": defaults.k,
        "top": defaults.top,
        "allow_nmt": defaults.allow_nmt,
        "max_slots_per_video": defaults.max_slots_per_video,
        # Published, not hidden: these two change the bytes of every ranking the
        # round produces, and an operator comparing tonight's list against a
        # rehearsal has to be able to see which configuration made it.
        "diversify": diversify_enabled(),
        "center_max_rank": center_max_rank(),
    }


# --------------------------------------------------------------------------
# view assembly
# --------------------------------------------------------------------------


def _policy_flag() -> tuple[bool | None, bool]:
    """``(mapped_only, readable)``. ``None`` means the policy could not be read."""
    try:
        return bool(round_policy()["mapped_only"]), True
    except Exception:  # pragma: no cover - defensive; env read cannot normally fail
        logger.exception("round policy unreadable")
        return None, False


def _query_view(
    query: ws.RoundQuery, *, mapped_only: bool | None, duplicate_of: str = ""
) -> QueryView:
    status, message = ws.qa_status(query)
    return QueryView(
        query_id=query.query_id,
        query_type=query.query_type,
        btc_source_text=query.btc_source_text,
        btc_source_sha256=query.btc_source_sha256,
        search_text_vi=query.search_text_vi,
        search_text_en=query.search_text_en,
        events=list(query.events),
        events_en=list(query.events_en),
        n_events=query.n_events,
        normalized_query_sha256=ws.normalized_query_sha256(query),
        duplicate_of=duplicate_of,
        source_filename=query.source_filename,
        created_at=query.created_at,
        updated_at=query.updated_at,
        state=ws.query_state(query, mapped_only=mapped_only),
        badges=ws.query_badges(query) + ([f"TRÙNG {duplicate_of}"] if duplicate_of else []),
        blockers=[
            BlockerModel(code=b.code, message=b.message)
            for b in ws.query_blockers(query, mapped_only=mapped_only)
        ],
        search_state=query.search_state,
        search_error=query.search_error,
        # The raw results are the biggest thing in the record. They travel while
        # the query is unlocked, because that is when the UI needs them — the
        # machine-only table on the MACHINE_RESULT screen renders them, and
        # ``loadMachineSlots`` turns them into review slots at LOCK. Once a lock
        # exists the slots carry everything, so they are dropped: sending a
        # second copy of every ranking on every poll is how a 24-query round
        # turns into a multi-megabyte response.
        search_meta=(
            {k: v for k, v in query.search_meta.items() if k != "results"}
            if query.locked
            else dict(query.search_meta)
        ),
        locked=query.locked,
        lock=query.lock,
        slots=query.slots,
        human_touched=query.human_touched,
        human_review_confirmed=query.human_review_confirmed,
        review_confirmed_at=query.review_confirmed_at,
        review_confirmed_by=query.review_confirmed_by,
        answer=query.answer,
        answer_confirmation=query.answer_confirmation,
        qa_status=status,
        qa_message=message,
        trake_problems=ws.trake_problems(query),
        duplicate_slots=ws.duplicate_slot_count(query.slots, query.query_type),
        in_pack=query.in_pack,
    )


def _view(workspace: ws.Workspace) -> WorkspaceView:
    mapped_only, readable = _policy_flag()
    peers = ws.duplicate_peers(workspace)
    return WorkspaceView(
        schema_version=ws.SCHEMA_VERSION,
        workspace_id=workspace.workspace_id,
        name=workspace.name,
        created_at=workspace.created_at,
        updated_at=workspace.updated_at,
        revision=workspace.revision,
        operator=workspace.operator,
        config_snapshot=workspace.config_snapshot,
        queries=[
            _query_view(q, mapped_only=mapped_only, duplicate_of=peers.get(q.query_id, ""))
            for q in workspace.queries.values()
        ],
        counts=ws.round_counts(workspace, mapped_only=mapped_only),
        freeze=workspace.freeze,
        submission=workspace.submission,
        round_policy=round_policy() if readable else {},
        policy_readable=readable,
    )


def _load(workspace_id: str) -> ws.Workspace:
    try:
        return ws.load(workspace_id)
    except ws.WorkspaceCorrupt as exc:
        # 409, not 500: the request was well-formed and the server is healthy —
        # the *state* is unreadable, and the operator's next move is to restore
        # it or start a new workspace, not to retry.
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except ws.WorkspaceError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from None


def _query(workspace: ws.Workspace, query_id: str) -> ws.RoundQuery:
    query = workspace.queries.get(query_id)
    if query is None:
        raise HTTPException(
            status_code=404, detail=f"{query_id!r} is not in workspace {workspace.workspace_id}"
        )
    return query


def _save(workspace: ws.Workspace, *, expected_revision: int | None = None) -> ws.Workspace:
    try:
        return ws.save(workspace, expected_revision=expected_revision)
    except ws.WorkspaceConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except ws.WorkspaceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None


# --------------------------------------------------------------------------
# workspace lifecycle
# --------------------------------------------------------------------------


@router.get("/workspaces", response_model=list[WorkspaceSummary])
def list_workspaces() -> list[WorkspaceSummary]:
    return [WorkspaceSummary(**row) for row in ws.listing()]


@router.post("/workspaces", response_model=WorkspaceView)
def create_workspace(request: WorkspaceCreateRequest) -> WorkspaceView:
    from backend.api.aic_routes import (
        EXPECTED_QUERY_COUNT,
        OFFICIAL_MANIFEST,
        OFFICIAL_MANIFEST_SHA256_PIN,
    )

    snapshot = {
        "official_manifest": OFFICIAL_MANIFEST.as_posix(),
        "expected_queries": EXPECTED_QUERY_COUNT,
        "official_manifest_sha256_pin": OFFICIAL_MANIFEST_SHA256_PIN or "",
        "round_policy": round_policy(),
        "retrieval_profile": retrieval_profile(),
        "captured_at": _now(),
    }
    workspace = ws.create(name=request.name, operator=request.operator, config_snapshot=snapshot)
    ws.append_ledger(
        workspace.workspace_id,
        {
            "kind": "workspace_created",
            "query_id": "",
            "to": workspace.workspace_id,
            "operator": request.operator,
            "reason": request.name,
        },
    )
    return _view(workspace)


@router.get("/workspace/{workspace_id}", response_model=WorkspaceView)
def get_workspace(workspace_id: str) -> WorkspaceView:
    return _view(_load(workspace_id))


# --------------------------------------------------------------------------
# query intake
# --------------------------------------------------------------------------


def _apply_intake_conflict(workspace: ws.Workspace, query_id: str, *, replace: bool) -> str:
    """``""`` when the id is free, otherwise the refusal reason.

    A locked or reviewed query cannot be replaced directly at all. Overwriting
    it would silently discard a machine ranking and every decision made about
    it; ``Discard lock`` is the explicit way to do that, and it says so.
    """
    existing = workspace.queries.get(query_id)
    if existing is None:
        return ""
    if existing.locked:
        return (
            f"{query_id} is already locked — replacing it would discard the machine "
            f"ranking and every decision made about it. Discard the lock first if that "
            f"is really what you want."
        )
    if not replace:
        return f"{query_id} already exists in this workspace"
    return ""


@router.post("/workspace/{workspace_id}/query", response_model=WorkspaceView)
def create_query(workspace_id: str, request: QueryCreateRequest) -> WorkspaceView:
    """Copy/Paste intake. Needs no file, and is the path that must always work."""
    workspace = _load(workspace_id)
    query_id = request.query_id.strip()
    refusal = _apply_intake_conflict(workspace, query_id, replace=request.on_conflict == "replace")
    if refusal:
        raise HTTPException(status_code=409, detail=refusal)
    if request.query_type == "trake" and not request.events:
        raise HTTPException(
            status_code=422,
            detail="a TRAKE query needs at least one event — n_events is the tuple width "
            "every answer row must carry",
        )
    if request.events_en and len(request.events_en) != len(request.events):
        raise HTTPException(
            status_code=422, detail="events_en must have the same event count as events"
        )
    source = request.btc_source_text or request.search_text_vi
    replaced = query_id in workspace.queries
    query = ws.RoundQuery(
        query_id=query_id,
        query_type=request.query_type,
        btc_source_text=source,
        btc_source_sha256=hashlib.sha256(source.encode("utf-8")).hexdigest(),
        search_text_vi=request.search_text_vi or source,
        search_text_en=request.search_text_en,
        events=list(request.events),
        events_en=list(request.events_en),
        n_events=len(request.events) if request.query_type == "trake" else None,
    )
    workspace.queries[query_id] = query
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "query_replaced" if replaced else "query_created",
            "query_id": query_id,
            "to": request.query_type,
            "source": "paste",
            "operator": workspace.operator,
        },
    )
    return _view(workspace)


@router.patch("/workspace/{workspace_id}/query/{query_id}", response_model=WorkspaceView)
def update_query(workspace_id: str, query_id: str, request: QueryUpdateRequest) -> WorkspaceView:
    """Edit search text before LOCK. BTC source is never editable here."""
    workspace = _load(workspace_id)
    query = _query(workspace, query_id)
    if query.locked:
        raise HTTPException(
            status_code=409,
            detail=f"{query_id} is locked — the text that produced this ranking cannot "
            f"change under it. Discard the lock to search again.",
        )
    changed: list[str] = []
    if request.search_text_vi is not None and request.search_text_vi != query.search_text_vi:
        changed.append("search_text_vi")
        query.search_text_vi = request.search_text_vi
    if request.search_text_en is not None and request.search_text_en != query.search_text_en:
        changed.append("search_text_en")
        query.search_text_en = request.search_text_en
    if request.events is not None:
        if query.query_type != "trake":
            raise HTTPException(
                status_code=422, detail=f"{query_id} is {query.query_type}, not TRAKE"
            )
        if not request.events:
            raise HTTPException(status_code=422, detail="a TRAKE query needs at least one event")
        if list(request.events) != list(query.events):
            changed.append(f"events (n_events {query.n_events} → {len(request.events)})")
            if request.events_en is None and query.events_en:
                query.events_en = []
                changed.append("events_en cleared because the Vietnamese events changed")
        query.events = list(request.events)
        query.n_events = len(request.events)
    if request.events_en is not None:
        if query.query_type != "trake":
            raise HTTPException(
                status_code=422, detail=f"{query_id} is {query.query_type}, not TRAKE"
            )
        expected = len(request.events) if request.events is not None else len(query.events)
        if request.events_en and len(request.events_en) != expected:
            raise HTTPException(
                status_code=422, detail="events_en must have the same event count as events"
            )
        if list(request.events_en) != list(query.events_en):
            changed.append("events_en")
            query.events_en = list(request.events_en)
    query.updated_at = _now()
    _save(workspace)
    if changed:
        # Recorded because it answers a question the ranking cannot: *why did
        # this query search that text?* An English translation typed by the
        # operator is the difference between a three-arm fusion and a
        # one-arm DEGRADED run, and it left no trace at all before this.
        ws.append_ledger(
            workspace_id,
            {
                "kind": "query_updated",
                "query_id": query_id,
                "to": ", ".join(changed),
                "source": "human",
                "reason": (query.search_text_en or query.search_text_vi)[:120],
            },
        )
    return _view(workspace)


@router.post(
    "/workspace/{workspace_id}/query/{query_id}/copy-review/{source_query_id}",
    response_model=WorkspaceView,
)
def copy_duplicate_review(workspace_id: str, query_id: str, source_query_id: str) -> WorkspaceView:
    """Reuse an explicitly reviewed ranking for a whitespace-identical query."""
    workspace = _load(workspace_id)
    target = _query(workspace, query_id)
    source = _query(workspace, source_query_id)
    if query_id == source_query_id:
        raise HTTPException(status_code=422, detail="source and target must be different queries")
    if target.query_type != source.query_type or not ws.normalized_query_sha256(target):
        raise HTTPException(status_code=422, detail="queries do not have the same typed prompt")
    if ws.normalized_query_sha256(target) != ws.normalized_query_sha256(source):
        raise HTTPException(
            status_code=422, detail="queries are not whitespace-normalized duplicates"
        )
    if not source.locked or not source.human_review_confirmed or not source.slots:
        raise HTTPException(
            status_code=409,
            detail=f"{source_query_id} has no completed human-reviewed ranking to copy",
        )
    if target.human_touched or target.human_review_confirmed or target.in_pack:
        raise HTTPException(
            status_code=409,
            detail=f"{query_id} already has human work — refusing to overwrite it",
        )

    source_meta = deepcopy(source.search_meta)
    profile = dict((source.lock or {}).get("profile") or source_meta.get("profile_used") or {})
    arms = list(profile.get("arms") or [arm.get("name", "") for arm in source_meta.get("arms", [])])
    query_vi = "\n".join(target.events) if target.query_type == "trake" else target.search_text_vi
    query_en = (
        "\n".join(target.events_en) if target.query_type == "trake" else target.search_text_en
    )
    copied_snapshot = snapshot_id(
        query_id=target.query_id,
        query_type=target.query_type,
        query_vi=query_vi,
        query_en=query_en,
        arms=arms,
        k=int(profile.get("k") or source_meta.get("k") or 0),
        top=int(profile.get("top") or source_meta.get("top") or len(source.slots)),
        chunking="duplicate-review-copy",
    )
    source_meta.update(
        {
            "snapshot_id": copied_snapshot,
            "query_vi": query_vi,
            "query_en": query_en,
            "copied_from_duplicate": source_query_id,
            "copied_at": _now(),
        }
    )
    source_meta.pop("results", None)
    target.search_meta = source_meta
    target.search_state = source.search_state
    target.search_error = ""
    target.locked = True
    target.lock = deepcopy(source.lock) or {}
    target.lock.update(
        {
            "locked_at": _now(),
            "snapshot_id": copied_snapshot,
            "operator": workspace.operator,
            "slots": len(source.slots),
            "copied_from_duplicate": source_query_id,
        }
    )
    target.slots = deepcopy(source.slots)
    target.human_touched = True
    # Copying saves the ordering work, but the target still needs one explicit
    # REVIEWED click so the operator sees which query is being submitted.
    target.human_review_confirmed = False
    target.review_confirmed_at = ""
    target.review_confirmed_by = ""
    target.answer = ""
    target.answer_confirmation = None
    target.in_pack = False
    target.packed_at = ""
    target.updated_at = _now()
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "duplicate_review_copy",
            "query_id": query_id,
            "from": source_query_id,
            "to": query_id,
            "source": "human",
            "reason": "whitespace-normalized SHA256 matched",
            "snapshot_id": copied_snapshot,
            "slots": len(source.slots),
        },
    )
    return _view(workspace)


@router.delete("/workspace/{workspace_id}/query/{query_id}", response_model=WorkspaceView)
def delete_query(workspace_id: str, query_id: str) -> WorkspaceView:
    workspace = _load(workspace_id)
    query = _query(workspace, query_id)
    if query.locked:
        raise HTTPException(
            status_code=409,
            detail=f"{query_id} is locked — discard the lock before removing it, so the "
            f"decision to throw away a reviewed ranking is one somebody made on purpose",
        )
    del workspace.queries[query_id]
    _save(workspace)
    ws.append_ledger(
        workspace_id, {"kind": "query_deleted", "query_id": query_id, "from": query.query_type}
    )
    return _view(workspace)


@router.post("/workspace/{workspace_id}/import", response_model=ImportResponse)
def import_queries(workspace_id: str, request: ImportRequest) -> ImportResponse:
    """Parse a drop of BTC ``.txt`` files. Preview first, commit second.

    Every file gets a verdict. A drop of eight files where one is malformed
    imports seven and *names* the eighth — it never silently imports seven and
    lets the operator believe they have eight.
    """
    workspace = _load(workspace_id)
    files = [(f.filename, f.content.encode("utf-8")) for f in request.files]
    parsed, rejected = query_intake.parse_many(files)
    from backend.api.aic_routes import _official_manifest_path
    from scripts.validate_submission import load_query_manifest

    try:
        official_manifest = load_query_manifest(_official_manifest_path(), allow_unresolved=True)
        parsed = [
            query_intake.apply_manifest_event_policy(query, official_manifest.get(query.query_id))
            for query in parsed
        ]
    except (OSError, ValueError) as exc:
        raise HTTPException(status_code=422, detail=f"official manifest policy: {exc}") from None

    replace = set(request.replace)
    verdicts: list[ImportVerdict] = []
    conflicts: list[str] = []
    importable: list[query_intake.ParsedQuery] = []

    for bad in rejected:
        verdicts.append(
            ImportVerdict(
                filename=bad.filename,
                ok=False,
                code=bad.code,
                message=bad.message,
                query_id=bad.query_id,
                query_type=bad.query_type,
            )
        )
    for query in parsed:
        existing = workspace.queries.get(query.query_id)
        conflict = ""
        ok = True
        code = ""
        message = ""
        if existing is not None:
            if existing.locked:
                conflict, ok, code = "locked", False, "DUPLICATE_QUERY"
                message = (
                    f"{query.query_id} is already locked here — discard its lock before "
                    f"replacing it"
                )
                conflicts.append(query.query_id)
            elif query.query_id in replace:
                conflict = "will_replace"
            else:
                conflict, ok, code = "exists", False, "DUPLICATE_QUERY"
                message = (
                    f"{query.query_id} already exists in this workspace — choose Replace "
                    f"to overwrite it, or leave it alone"
                )
                conflicts.append(query.query_id)
        preview = (query.events[0] if query.events else query.search_text_vi)[:120]
        verdicts.append(
            ImportVerdict(
                filename=query.filename,
                ok=ok,
                code=code,
                message=message,
                query_id=query.query_id,
                query_type=query.query_type,
                n_events=query.n_events,
                preview=preview,
                conflict=conflict,
            )
        )
        if ok:
            importable.append(query)

    verdicts.sort(key=lambda v: v.filename)
    if not request.commit:
        return ImportResponse(
            committed=False,
            verdicts=verdicts,
            rejected=sum(1 for v in verdicts if not v.ok),
            conflicts=conflicts,
        )

    imported: list[str] = []
    replaced: list[str] = []
    for query in importable:
        was_there = query.query_id in workspace.queries
        workspace.queries[query.query_id] = ws.RoundQuery(
            query_id=query.query_id,
            query_type=query.query_type,
            btc_source_text=query.btc_source_text,
            btc_source_sha256=query.btc_source_sha256,
            search_text_vi=query.search_text_vi,
            events=list(query.events),
            n_events=query.n_events if query.query_type == "trake" else None,
            source_filename=query.filename,
        )
        (replaced if was_there else imported).append(query.query_id)
    if imported or replaced:
        _save(workspace)
    for query_id in imported + replaced:
        ws.append_ledger(
            workspace_id,
            {
                "kind": "query_imported",
                "query_id": query_id,
                "to": workspace.queries[query_id].query_type,
                "source": "import_txt",
                "reason": workspace.queries[query_id].source_filename,
            },
        )
    return ImportResponse(
        committed=True,
        verdicts=verdicts,
        imported=imported,
        replaced=replaced,
        rejected=sum(1 for v in verdicts if not v.ok),
        conflicts=conflicts,
    )


# --------------------------------------------------------------------------
# search and lock
# --------------------------------------------------------------------------


@router.post("/search-in-video", response_model=AicWithinVideoResponse)
def search_in_video(request: AicWithinVideoRequest) -> AicWithinVideoResponse:
    """Rerank every official mapped keyframe of one selected video.

    Text comes from the named workspace query.  This prevents a client from
    searching one sentence and later recording the choice against a different
    query identity.  The response is read-only; the explicit human choice goes
    through the ordinary review-save route as ``within_video_search`` and is
    therefore subject to the same mapped-provenance and review invalidation
    gates as every other approval.
    """
    from backend.api.aic_routes import _result_item, get_service

    if not VIDEO_ID_RE.match(request.video_id):
        raise HTTPException(
            status_code=422, detail=f"video_id {request.video_id!r} is not a video id"
        )
    workspace = _load(request.workspace_id)
    query = _query(workspace, request.query_id)
    if query.query_type == "trake":
        raise HTTPException(
            status_code=422,
            detail=(
                f"{query.query_id} is TRAKE: within-video semantic search currently accepts "
                "one KIS/Q&A search text, not an event sequence"
            ),
        )

    service = get_service()
    try:
        outcome = service.search_within_video(
            video_id=request.video_id,
            query_vi=query.search_text_vi,
            query_en=query.search_text_en,
            arm_name=request.arm or None,
            query_id=query.query_id,
            chunking_override=request.chunking,
            allow_nmt=request.allow_nmt,
        )
    except (ValueError, TranslationUnavailable) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    media = service.media()
    results: list[AicWithinVideoItem] = []
    for rank, candidate in enumerate(outcome.candidates, start=1):
        item = _result_item(
            service,
            outcome.corpus_dir,
            media,
            rank=rank,
            video_id=candidate.row.video_id,
            frame_ids=[candidate.row.frame_idx],
            score=candidate.score,
            arms=[outcome.arm],
            arm_ranks={outcome.arm: rank - 1},
        )
        results.append(
            AicWithinVideoItem(
                **item.model_dump(),
                image_identity=f"{candidate.row.video_id}:{candidate.row.n}",
            )
        )

    return AicWithinVideoResponse(
        workspace_id=workspace.workspace_id,
        query_id=query.query_id,
        query_type=query.query_type,
        video_id=outcome.video_id,
        query_vi=outcome.query_vi,
        query_en=outcome.query_en,
        vector_text=outcome.vector_text,
        vector_lang=outcome.vector_lang,
        translation_source=outcome.translation_source,
        arm=outcome.arm,
        corpus_dir=outcome.corpus_dir,
        candidate_count=len(results),
        elapsed_ms=int(outcome.elapsed_s * 1000),
        results=results,
        warnings=outcome.warnings,
    )


def _official_frame_row(row: Any, *, center_time: float | None = None) -> dict[str, Any]:
    image_url = keyframe_url(row.video_id, row.n)
    return {
        "video_id": row.video_id,
        "n": row.n,
        "frame_idx": row.frame_idx,
        "pts_time": round(float(row.pts_time), 3),
        "relative_seconds": (
            round(float(row.pts_time) - center_time, 3) if center_time is not None else None
        ),
        "shot_id": row.shot_id,
        "keyframe_path": btc_keyframe_path(row.video_id, row.n),
        "keyframe_url": image_url,
        "keyframe_available": bool(image_url),
        "official_mapped": True,
        "inspect_only": False,
        "provenance": "official_corpus_keyframe",
    }


@router.get("/temporal-neighbors/{video_id}")
def temporal_neighbors(
    video_id: str,
    center_frame_idx: int = Query(..., ge=0),
    radius: float = Query(2.0, ge=0.1, le=15.0),
    limit: int = Query(41, ge=3, le=81),
) -> dict[str, Any]:
    """Official keyframes in a true time window around one selected result."""

    if not VIDEO_ID_RE.fullmatch(video_id):
        raise HTTPException(status_code=422, detail=f"video_id {video_id!r} is not a video id")
    from backend.api.aic_routes import get_service

    service = get_service()
    corpus_dir = service.default_corpus_dir()
    rows = service.video_rows(corpus_dir).get(video_id)
    if not rows:
        raise HTTPException(status_code=404, detail=f"video {video_id!r} is not in the corpus")
    center = next((row for row in rows if row.frame_idx == center_frame_idx), None)
    if center is None:
        raise HTTPException(
            status_code=404,
            detail=f"{video_id}:{center_frame_idx} is not an official mapped frame",
        )
    selected = [row for row in rows if abs(float(row.pts_time) - float(center.pts_time)) <= radius]
    # Corpus identity is (video_id, n). Keep the closest copy if a malformed
    # artifact ever repeats it, then order earlier -> center -> later.
    unique: dict[tuple[str, int], Any] = {}
    for row in selected:
        unique.setdefault((row.video_id, row.n), row)
    nearest = sorted(
        unique.values(),
        key=lambda row: (abs(float(row.pts_time) - float(center.pts_time)), row.n),
    )[:limit]
    ordered = sorted(nearest, key=lambda row: (row.pts_time, row.n, row.frame_idx))
    return {
        "source": "official_corpus_keyframes",
        "corpus_dir": corpus_dir,
        "video_id": video_id,
        "radius_seconds": radius,
        "center": _official_frame_row(center, center_time=float(center.pts_time)),
        "items": [_official_frame_row(row, center_time=float(center.pts_time)) for row in ordered],
    }


@router.get("/keyframes")
def browse_authorized_keyframes(
    video_id: str = Query("", max_length=64),
    video_query: str = Query("", max_length=64),
    keyframe_n: int | None = Query(None, ge=1),
    frame_idx: int | None = Query(None, ge=0),
    pts_from: float | None = Query(None, ge=0, allow_inf_nan=False),
    pts_to: float | None = Query(None, ge=0, allow_inf_nan=False),
    page: int = Query(1, ge=1),
    page_size: int = Query(24, ge=1, le=60),
    path: str | None = Query(None, max_length=512),
) -> dict[str, Any]:
    """Paginate the configured official keyframe authority, never the disk."""

    if path is not None:
        raise HTTPException(
            status_code=422,
            detail="arbitrary filesystem paths are not accepted; browse canonical video/frame ids",
        )
    if video_id and not VIDEO_ID_RE.fullmatch(video_id):
        raise HTTPException(status_code=422, detail=f"video_id {video_id!r} is not a video id")
    if video_query and not VIDEO_ID_RE.fullmatch(video_query):
        raise HTTPException(status_code=422, detail="video_query contains unsupported characters")
    if pts_from is not None and pts_to is not None and pts_from > pts_to:
        raise HTTPException(status_code=422, detail="timestamp range must have pts_from <= pts_to")
    from backend.api.aic_routes import get_service

    service = get_service()
    corpus_dir = service.default_corpus_dir()
    by_video = service.video_rows(corpus_dir)
    if video_id and video_id not in by_video:
        raise HTTPException(status_code=404, detail=f"unknown video {video_id!r}")
    needle = video_query.casefold()
    candidates: list[Any] = []
    video_ids = [video_id] if video_id else sorted(by_video)
    for candidate_video in video_ids:
        if needle and needle not in candidate_video.casefold():
            continue
        for row in by_video[candidate_video]:
            if keyframe_n is not None and row.n != keyframe_n:
                continue
            if frame_idx is not None and row.frame_idx != frame_idx:
                continue
            if pts_from is not None and row.pts_time < pts_from:
                continue
            if pts_to is not None and row.pts_time > pts_to:
                continue
            candidates.append(row)
    candidates.sort(key=lambda row: (row.video_id, row.pts_time, row.n))
    total = len(candidates)
    start = (page - 1) * page_size
    window = candidates[start : start + page_size]
    root = keyframes_root().resolve()
    return {
        "authorized_root": str(root),
        "root_present": root.is_dir(),
        "arbitrary_filesystem_access": False,
        "corpus_dir": corpus_dir,
        "video_id": video_id,
        "video_query": video_query,
        "page": page,
        "page_size": page_size,
        "total": total,
        "items": [_official_frame_row(row) for row in window],
    }


@router.post("/workspace/{workspace_id}/query/{query_id}/search", response_model=WorkspaceView)
def search_query(workspace_id: str, query_id: str, request: SearchQueryRequest) -> WorkspaceView:
    """Run the round's retrieval profile for one query and store what came back.

    Synchronous, like ``/api/aic/search`` itself and for the same reason:
    retrieval is seconds of NumPy and torch behind the service's own lock.
    ``SEARCHING`` is a state the *browser* shows while this call is in flight;
    it is not persisted, because a process that died mid-search would otherwise
    leave a query stuck in it forever.
    """
    from backend.api.aic_routes import aic_search

    workspace = _load(workspace_id)
    query = _query(workspace, query_id)
    if query.locked:
        raise HTTPException(
            status_code=409,
            detail=f"{query_id} is locked — searching again would replace a ranking "
            f"somebody may already have reviewed. Discard the lock first.",
        )

    profile = retrieval_profile()
    non_standard = False
    arms = list(profile["arms"])
    k = int(profile["k"])
    top = int(profile["top"])
    allow_nmt = bool(profile["allow_nmt"])
    trake_prior_weight = 0.0
    trake_fusion = "additive"
    max_slots_per_video = None
    if request.advanced:
        # Every departure from the baseline is recorded on the query itself, so
        # a ranking produced this way carries the mark for the rest of its life
        # rather than looking identical to a baseline run an hour later.
        if request.arms:
            arms = list(request.arms)
        if request.k is not None:
            k = request.k
        if request.top is not None:
            top = request.top
        allow_nmt = request.allow_nmt
        trake_prior_weight = request.trake_prior_weight
        trake_fusion = request.trake_fusion
        max_slots_per_video = request.max_slots_per_video
        non_standard = (
            arms != list(profile["arms"])
            or k != int(profile["k"])
            or top != int(profile["top"])
            or allow_nmt != bool(profile["allow_nmt"])
            or trake_prior_weight != 0.0
            or trake_fusion != "additive"
            or max_slots_per_video is not None
        )
    if query.query_type == "trake" and max_slots_per_video is not None:
        raise HTTPException(
            status_code=422,
            detail="max_slots_per_video is a KIS/Q&A experiment, not a TRAKE setting",
        )

    payload = AicSearchRequest(
        query_vi=query.search_text_vi,
        query_en=query.search_text_en,
        query_id=query.query_id,
        semantic_source=(
            {
                "query_id": query.query_id,
                "text": query.btc_source_text,
                "text_sha256": hashlib.sha256(query.btc_source_text.encode("utf-8")).hexdigest(),
            }
            if query.btc_source_text
            else None
        ),
        query_type=query.query_type,
        arms=arms,
        k=k,
        top=top,
        allow_nmt=allow_nmt,
        events_vi=list(query.events) if query.query_type == "trake" else [],
        events_en=list(query.events_en) if query.query_type == "trake" else [],
        n_events=query.n_events if query.query_type == "trake" else None,
        trake_prior_weight=trake_prior_weight,
        trake_fusion=trake_fusion,
        max_slots_per_video=max_slots_per_video,
        experimental_search_v2=request.experimental_search_v2,
    )
    try:
        response = aic_search(payload)
    except HTTPException as exc:
        query.search_state = ws.SEARCH_FAILED
        query.search_error = str(exc.detail)
        query.search_meta = {"failed_at": _now(), "profile": profile}
        query.updated_at = _now()
        _save(workspace)
        ws.append_ledger(
            workspace_id,
            {
                "kind": "search",
                "query_id": query_id,
                "to": "search_failed",
                "reason": str(exc.detail),
            },
        )
        return _view(workspace)
    except Exception as exc:  # pragma: no cover - engine faults are reported, not swallowed
        logger.exception("workspace search failed for %s", query_id)
        query.search_state = ws.SEARCH_FAILED
        query.search_error = f"{type(exc).__name__}: {exc}"
        query.updated_at = _now()
        _save(workspace)
        return _view(workspace)

    results, machine_result_source, search_v2_fallback_warning = _operator_machine_results(
        response,
        experimental_search_v2=request.experimental_search_v2,
    )
    ok_arms = [arm for arm in response.arms if arm.ok]
    if not results or not ok_arms:
        # Three ways to have no usable answer, and they are one state: the
        # request errored, no arm came back, or the fusion produced nothing.
        query.search_state = ws.SEARCH_FAILED
        query.search_error = (
            "no arm returned results"
            if not ok_arms
            else "retrieval returned an empty ranking for this query"
        )
    elif response.degraded:
        query.search_state = ws.MACHINE_RESULT_DEGRADED
        query.search_error = ""
    else:
        query.search_state = ws.MACHINE_RESULT
        query.search_error = ""

    query.search_meta = {
        "snapshot_id": response.snapshot_id,
        "query_vi": response.query_vi,
        "query_en": response.query_en,
        "translation_source": response.translation_source,
        "k": response.k,
        "top": response.top,
        "degraded": response.degraded,
        "elapsed_ms": response.elapsed_ms,
        "arms": [arm.model_dump() for arm in response.arms],
        "warnings": list(response.warnings)
        + ([search_v2_fallback_warning] if search_v2_fallback_warning else []),
        "searched_at": _now(),
        "profile": profile,
        "profile_used": {
            "arms": arms,
            "k": k,
            "top": top,
            "allow_nmt": allow_nmt,
            "trake_prior_weight": trake_prior_weight,
            "trake_fusion": trake_fusion,
            "max_slots_per_video": max_slots_per_video,
            "experimental_search_v2": request.experimental_search_v2,
        },
        "non_standard": non_standard,
        "experimental_search_v2": request.experimental_search_v2,
        "machine_result_source": machine_result_source,
        "search_v2_final_slot_count": (
            len(results) if machine_result_source == "search_v2_x3_final_slots" else 0
        ),
        "results": results,
    }
    if response.ocr_provenance is not None:
        query.search_meta["ocr_provenance"] = response.ocr_provenance.model_dump()
    query.updated_at = _now()
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "search",
            "query_id": query_id,
            "to": query.search_state,
            "source": "advanced" if request.advanced else "profile",
            "reason": f"{len(results)} slot(s), {len(ok_arms)}/{len(response.arms)} arm(s) ok",
            "snapshot_id": response.snapshot_id,
        },
    )
    if not request.auto_lock or query.search_state == ws.SEARCH_FAILED:
        return _view(workspace)

    # Search has already been persisted. Auto-LOCK is deliberately a call to
    # the same route function and validator as the Machine LOCK button, not a
    # second interpretation of what a lock means.
    try:
        return lock_query(
            workspace_id,
            query_id,
            LockRequest(
                use_stored_results=True,
                reason="automatic after successful Search",
            ),
        )
    except HTTPException as exc:
        failed = _load(workspace_id)
        failed_query = _query(failed, query_id)
        failed_query.search_meta["auto_lock_error"] = {
            "at": _now(),
            "stage": "lock",
            "category": "LOCK_REFUSED",
            "message": str(exc.detail),
        }
        failed_query.updated_at = _now()
        _save(failed)
        ws.append_ledger(
            workspace_id,
            {
                "kind": "auto_lock_failed",
                "query_id": query_id,
                "to": "SEARCHED_LOCK_FAILED",
                "source": "machine",
                "reason": str(exc.detail),
            },
        )
        return _view(failed)
    except Exception as exc:  # pragma: no cover - defensive boundary
        logger.exception("workspace auto-lock failed for %s", query_id)
        failed = _load(workspace_id)
        failed_query = _query(failed, query_id)
        failed_query.search_meta["auto_lock_error"] = {
            "at": _now(),
            "stage": "lock",
            "category": type(exc).__name__,
            "message": "Auto-LOCK failed; retry LOCK without rerunning Search.",
        }
        failed_query.updated_at = _now()
        _save(failed)
        return _view(failed)


def _machine_slots_from_results(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The server-authored twin of ``loadMachineSlots`` for auto-LOCK.

    This projection decides no ranking and approves no frame. It only carries
    every stored result field into the review shape that the existing lock
    validator checks rank-by-rank. A parity test holds it byte-for-byte against
    the manual Machine LOCK shape.
    """

    slots: list[dict[str, Any]] = []
    for result in results:
        slot = deepcopy(result)
        slot.update(
            {
                "originalRank": result.get("rank"),
                "removed": False,
                "machine": {
                    "videoId": result.get("video_id", ""),
                    "frameId": result.get("frame_id"),
                    "frameIds": list(result.get("frame_ids") or []),
                    "n": result.get("n"),
                    "ptsTime": result.get("pts_time"),
                    "keyframeUrl": result.get("keyframe_url", ""),
                    "keyframePath": result.get("keyframe_path", ""),
                    "keyframeAvailable": bool(result.get("keyframe_available")),
                    "ocrEvidence": result.get("ocr_evidence"),
                },
                "centerSuggestedFrameId": result.get("center_suggested_frame_id"),
                "centerSuggestedMeta": (
                    {
                        "n": result.get("center_suggested_n"),
                        "ptsTime": result.get("center_suggested_pts_time"),
                        "keyframeUrl": result.get("center_suggested_keyframe_url", ""),
                        "keyframePath": result.get("center_suggested_keyframe_path", ""),
                    }
                    if result.get("center_suggested_frame_id") is not None
                    else None
                ),
                "approvedFrameId": None,
                "approvedVideoId": None,
                "approvalSource": None,
                "collisionGroupId": None,
            }
        )
        slots.append(slot)
    return slots


def _machine_key(slot: dict[str, Any]) -> tuple:
    machine = slot.get("machine") or {}
    return (
        slot.get("originalRank"),
        str(machine.get("videoId") or slot.get("video_id", "")),
        machine.get("frameId"),
        tuple(machine.get("frameIds") or []),
        ocr_evidence_fingerprint(machine.get("ocrEvidence")),
        ocr_evidence_fingerprint(slot.get("ocr_evidence")),
    )


def _expected_machine_key(result: dict[str, Any]) -> tuple:
    return (
        result.get("rank"),
        str(result.get("video_id", "")),
        result.get("frame_id"),
        tuple(result.get("frame_ids") or []),
        ocr_evidence_fingerprint(result.get("ocr_evidence")),
        ocr_evidence_fingerprint(result.get("ocr_evidence")),
    )


_MAPPED_HUMAN_SOURCES = {
    "manual_injection",
    "manual_keyframe_import",
    "within_video_search",
}


def _validate_mapped_human_slots(slots: list[dict[str, Any]]) -> None:
    """Refuse client-authored mapped approvals that are not in the corpus."""
    candidates = [
        slot for slot in slots if str(slot.get("approvalSource", "")) in _MAPPED_HUMAN_SOURCES
    ]
    if not candidates:
        return
    from backend.api.aic_routes import get_service

    service = get_service()
    corpus_dir = service.default_corpus_dir()
    for slot in candidates:
        video_id = ws.export_video_id(slot)
        frame_id = ws.export_frame_id(slot)
        if service.frame_row(corpus_dir, video_id, frame_id) is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{slot.get('approvalSource')}: {video_id}:{frame_id} is not an "
                    "official mapped frame in the configured corpus"
                ),
            )
        if slot.get("pickedFrame") or slot.get("pickedFrameIds"):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{slot.get('approvalSource')}: mapped approval must not carry "
                    "decoded-frame provenance"
                ),
            )


@router.post("/workspace/{workspace_id}/query/{query_id}/lock", response_model=WorkspaceView)
def lock_query(workspace_id: str, query_id: str, request: LockRequest) -> WorkspaceView:
    """Freeze the machine ranking into review slots.

    The client sends what ``loadMachineSlots`` produced; this route checks it
    against the results the server itself stored at search time, rank by rank.
    A mismatch refuses the whole lock — there is no partial acceptance, because
    a ranking that is *mostly* what the engine said is not what the engine said.
    """
    workspace = _load(workspace_id)
    query = _query(workspace, query_id)
    if query.locked:
        raise HTTPException(status_code=409, detail=f"{query_id} is already locked")
    stored = query.search_meta.get("results")
    if not stored:
        raise HTTPException(
            status_code=409,
            detail=f"{query_id} has no machine result to lock — run Search first",
        )
    if request.use_stored_results and request.slots:
        raise HTTPException(
            status_code=422,
            detail="use_stored_results and client-provided slots are mutually exclusive",
        )
    slots = (
        _machine_slots_from_results(list(stored)) if request.use_stored_results else request.slots
    )
    degraded = bool(query.search_meta.get("degraded"))
    non_standard = bool(query.search_meta.get("non_standard"))
    if query.search_state == ws.SEARCH_FAILED:
        raise HTTPException(
            status_code=409, detail=f"{query_id}: the last search failed — there is nothing to lock"
        )
    if degraded and not request.debug_lock:
        raise HTTPException(
            status_code=409,
            detail=(
                f"{query_id}: this ranking was fused from a degraded run "
                f"({query.search_meta.get('elapsed_ms', 0)} ms, "
                f"{sum(1 for a in query.search_meta.get('arms', []) if not a.get('ok'))} arm(s) "
                f"failed). An official answer is not built on a retrieval run that did not "
                f"finish — search again. Debug LOCK is available if you need to look at it "
                f"anyway, and marks the query NON-STANDARD for good."
            ),
        )

    if len(slots) != len(stored):
        raise HTTPException(
            status_code=422,
            detail=(
                f"{query_id}: lock carries {len(slots)} slot(s) but the search "
                f"returned {len(stored)}. The machine ranking is locked whole or not at all."
            ),
        )
    run_ocr_provenance = query.search_meta.get("ocr_provenance") or None
    try:
        run_ocr_digest = (
            ocr_provenance_digest(run_ocr_provenance) if run_ocr_provenance is not None else None
        )
    except OcrProvenanceError as exc:
        raise HTTPException(
            status_code=422,
            detail=f"{query_id}: stored OCR provenance is invalid: {exc}",
        ) from exc

    for index, (slot, result) in enumerate(zip(slots, stored)):
        if slot.get("machine") is None:
            raise HTTPException(
                status_code=422,
                detail=f"{query_id}: slot {index + 1} carries no machine record — "
                f"Machine LOCK must go through loadMachineSlots()",
            )
        try:
            claimed_machine = _machine_key(slot)
            expected_machine = _expected_machine_key(result)
        except OcrProvenanceError as exc:
            raise HTTPException(
                status_code=422,
                detail=f"{query_id}: slot {index + 1} has invalid OCR provenance: {exc}",
            ) from exc
        try:
            result_evidence = result.get("ocr_evidence")
            if result_evidence is not None:
                canonical_evidence = canonical_ocr_evidence(result_evidence)
                evidence_run_digest = canonical_evidence.get("ocr_provenance_digest")
                if evidence_run_digest is not None and evidence_run_digest != run_ocr_digest:
                    raise HTTPException(
                        status_code=422,
                        detail=(
                            f"{query_id}: slot {index + 1} OCR evidence is not bound to the "
                            "stored OCR artifact/config provenance"
                        ),
                    )
        except OcrProvenanceError as exc:
            raise HTTPException(
                status_code=422,
                detail=f"{query_id}: stored slot {index + 1} has invalid OCR evidence: {exc}",
            ) from exc
        if claimed_machine != expected_machine:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{query_id}: slot {index + 1} claims machine frame "
                    f"{claimed_machine} but this server's search returned "
                    f"{expected_machine}. Refusing the lock — `machine` is "
                    f"what the engine said, and it is not something a client may author."
                ),
            )
        if slot.get("approvedFrameId") is not None:
            raise HTTPException(
                status_code=422,
                detail=f"{query_id}: slot {index + 1} arrives already approved. A lock "
                f"freezes the engine's answer; human decisions come after it.",
            )

    marked_non_standard = non_standard or (degraded and request.debug_lock)
    query.locked = True
    try:
        machine_evidence_sha256 = ws.machine_evidence_digest(
            slots,
            ocr_provenance=run_ocr_provenance,
        )
    except ws.WorkspaceError as exc:
        raise HTTPException(status_code=422, detail=f"{query_id}: {exc}") from exc

    query.lock = {
        "locked_at": _now(),
        "snapshot_id": str(query.search_meta.get("snapshot_id", "")),
        "degraded": degraded,
        "debug_lock": bool(request.debug_lock),
        "non_standard": marked_non_standard,
        "profile": query.search_meta.get("profile_used", {}),
        "operator": workspace.operator,
        "slots": len(slots),
        "machine_evidence_sha256": machine_evidence_sha256,
    }
    query.slots = list(slots)
    query.search_meta.pop("auto_lock_error", None)
    query.human_touched = False
    query.human_review_confirmed = False
    query.updated_at = _now()
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "lock",
            "query_id": query_id,
            "to": "MACHINE_LOCKED" + (" (DEBUG, NON-STANDARD)" if request.debug_lock else ""),
            "source": "machine",
            "reason": request.reason,
            "snapshot_id": query.lock["snapshot_id"],
            "slots": len(slots),
        },
    )
    return _view(workspace)


@router.post(
    "/workspace/{workspace_id}/query/{query_id}/discard-lock", response_model=WorkspaceView
)
def discard_lock(workspace_id: str, query_id: str) -> WorkspaceView:
    workspace = _load(workspace_id)
    query = _query(workspace, query_id)
    if not query.locked:
        raise HTTPException(status_code=409, detail=f"{query_id} is not locked")
    ws.discard_lock(query)
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "lock",
            "query_id": query_id,
            "from": "MACHINE_LOCKED",
            "to": "discarded",
            "source": "human",
            "reason": "every decision about this ranking was dropped with it",
        },
    )
    return _view(workspace)


# --------------------------------------------------------------------------
# review
# --------------------------------------------------------------------------


@router.put("/workspace/{workspace_id}/query/{query_id}/review", response_model=WorkspaceView)
def save_review(workspace_id: str, query_id: str, request: ReviewSaveRequest) -> WorkspaceView:
    workspace = _load(workspace_id)
    if request.revision is not None and request.revision != workspace.revision:
        raise HTTPException(
            status_code=409,
            detail=(
                f"this workspace has moved on (revision {workspace.revision}, you have "
                f"{request.revision}) — reload before saving"
            ),
        )
    query = _query(workspace, query_id)
    mapped_only, _ = _policy_flag()
    before = ws.query_state(query, mapped_only=mapped_only)
    _validate_mapped_human_slots(list(request.slots))
    try:
        ws.save_review(query, list(request.slots), touched=request.kind != "reset")
    except ws.WorkspaceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    after_blockers = ws.query_blockers(query, mapped_only=mapped_only)
    if request.kind != "suggestion":
        ws.invalidate_review_confirmation(
            query, reason=f"{request.kind}: the reviewed ranking changed"
        )
    elif after_blockers:
        ws.invalidate_review_confirmation(
            query, reason=f"{after_blockers[0].code}: {after_blockers[0].message}"
        )
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": request.kind,
            "query_id": query_id,
            "rank": request.rank,
            "from": request.from_value,
            "to": request.to_value,
            "source": request.source or "human",
            "reason": request.reason,
            "state_before": before,
            "state_after": ws.query_state(query, mapped_only=mapped_only),
        },
    )
    return _view(workspace)


@router.post(
    "/workspace/{workspace_id}/query/{query_id}/import-frame",
    response_model=WorkspaceView,
)
def import_manual_frame(
    workspace_id: str,
    query_id: str,
    request: ManualFrameImportRequest,
) -> WorkspaceView:
    """Replace the tail carrier with one canonical keyframe at an explicit rank."""

    workspace = _load(workspace_id)
    if request.revision is not None and request.revision != workspace.revision:
        raise HTTPException(
            status_code=409,
            detail=(
                f"this workspace has moved on (revision {workspace.revision}, you have "
                f"{request.revision}) — reload before importing"
            ),
        )
    query = _query(workspace, query_id)
    if not query.locked or not query.slots:
        raise HTTPException(status_code=409, detail="Import frame requires a Machine LOCK")
    if query.query_type == "trake":
        raise HTTPException(
            status_code=409,
            detail="TRAKE tuples use per-event frame editing; candidate insertion is KIS/Q&A only",
        )
    if request.destination_rank > len(query.slots):
        raise HTTPException(
            status_code=422,
            detail=f"destination rank must be between 1 and {len(query.slots)}",
        )
    if not VIDEO_ID_RE.fullmatch(request.video_id):
        raise HTTPException(status_code=422, detail="invalid canonical video_id")

    for rank, slot in enumerate(query.slots, start=1):
        if (
            ws.export_video_id(slot) == request.video_id
            and ws.export_frame_id(slot) == request.frame_idx
        ):
            raise HTTPException(
                status_code=409,
                detail=f"Already in candidate list — rank {rank}",
            )

    from backend.api.aic_routes import get_service

    service = get_service()
    corpus_dir = service.default_corpus_dir()
    row = service.frame_row(corpus_dir, request.video_id, request.frame_idx)
    if row is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"unknown official frame {request.video_id}:{request.frame_idx}; "
                "the configured corpus is authoritative"
            ),
        )

    carrier = deepcopy(query.slots[-1])
    image_url = keyframe_url(row.video_id, row.n)
    carrier.update(
        {
            "approvedFrameId": row.frame_idx,
            "approvedVideoId": row.video_id,
            "approvalSource": "manual_keyframe_import",
            "removed": False,
            "frame_id": row.frame_idx,
            "frame_ids": [row.frame_idx],
            "n": row.n,
            "pts_time": round(float(row.pts_time), 3),
            "shot_id": row.shot_id,
            "keyframe_url": image_url,
            "keyframe_path": btc_keyframe_path(row.video_id, row.n),
            "keyframe_available": bool(image_url),
        }
    )
    carrier.pop("pickedFrame", None)
    carrier.pop("pickedFrameIds", None)
    updated = list(query.slots[:-1])
    updated.insert(request.destination_rank - 1, carrier)
    _validate_mapped_human_slots(updated)
    before = ws.query_state(query, mapped_only=_policy_flag()[0])
    try:
        ws.save_review(query, updated, touched=True)
    except ws.WorkspaceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    ws.invalidate_review_confirmation(query, reason="manual keyframe import changed the ranking")
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "manual_injection",
            "query_id": query_id,
            "rank": request.destination_rank,
            "from": "tail candidate",
            "to": f"{row.video_id}:{row.frame_idx}",
            "source": "manual_keyframe_import",
            "reason": "explicit import from authorized keyframe browser",
            "state_before": before,
            "state_after": ws.query_state(query, mapped_only=_policy_flag()[0]),
        },
    )
    return _view(workspace)


@router.post(
    "/workspace/{workspace_id}/query/{query_id}/confirm-review", response_model=WorkspaceView
)
def confirm_review(
    workspace_id: str, query_id: str, request: ConfirmReviewRequest
) -> WorkspaceView:
    """ "I have looked at this and I stand behind it."

    Deliberately not gated on ``HUMAN_TOUCHED``. A KIS the engine answered
    correctly needs no mutation, and requiring one would mean the operator has
    to approve a row they were happy with just to unlock the button — which
    teaches people to click something at random to make a gate go green.
    """
    workspace = _load(workspace_id)
    query = _query(workspace, query_id)
    mapped_only, readable = _policy_flag()
    if request.confirmed:
        if not query.locked:
            raise HTTPException(
                status_code=409,
                detail=f"{query_id} has no machine lock — there is nothing to have reviewed",
            )
        blockers = ws.query_blockers(query, mapped_only=mapped_only)
        if blockers:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"{query_id} still has {len(blockers)} unresolved issue(s): "
                    + "; ".join(b.message for b in blockers[:3])
                ),
            )
        query.human_review_confirmed = True
        query.review_confirmed_at = _now()
        query.review_confirmed_by = request.operator or workspace.operator
    else:
        query.human_review_confirmed = False
        query.review_confirmed_at = ""
        query.in_pack = False
        query.packed_at = ""
    query.updated_at = _now()
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "review_confirmed",
            "query_id": query_id,
            "to": "REVIEWED" if request.confirmed else "NEEDS_REVIEW",
            "source": "human",
            "operator": query.review_confirmed_by,
            "reason": request.reason,
        },
    )
    return _view(workspace)


@router.post("/workspace/{workspace_id}/query/{query_id}/answer", response_model=WorkspaceView)
def set_answer(workspace_id: str, query_id: str, request: AnswerRequest) -> WorkspaceView:
    workspace = _load(workspace_id)
    query = _query(workspace, query_id)
    if query.query_type != "qa":
        raise HTTPException(
            status_code=422, detail=f"{query_id} is {query.query_type}, not a Q&A query"
        )
    mapped_only, _ = _policy_flag()
    before = ws.qa_status(query)[0]
    if request.answer is not None:
        if len(request.answer) > MAX_ANSWER_CHARS:
            raise HTTPException(
                status_code=422,
                detail=f"an answer is at most {MAX_ANSWER_CHARS} characters",
            )
        if request.answer != query.answer:
            query.answer = request.answer
            query.human_touched = True
    if request.confirm:
        rows = ws.exportable_slots(query.slots)
        if not query.locked or not rows:
            raise HTTPException(
                status_code=409,
                detail=f"{query_id}: confirm the answer against rank 1's identity — there "
                f"is no locked rank 1 yet",
            )
        if not query.answer.strip():
            raise HTTPException(
                status_code=422,
                detail="an empty answer scores 0 — there is nothing to confirm",
            )
        rank1 = rows[0]
        query.answer_confirmation = {
            "answer": query.answer,
            "video_id": ws.export_video_id(rank1),
            "frame_id": ws.export_frame_id(rank1),
            "snapshot_id": str((query.lock or {}).get("snapshot_id", "")),
            "confirmed_at": _now(),
        }
        query.human_touched = True
    if ws.query_blockers(query, mapped_only=mapped_only):
        ws.invalidate_review_confirmation(query, reason="the Q&A answer changed")
    query.updated_at = _now()
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "answer",
            "query_id": query_id,
            "from": before,
            "to": ws.qa_status(query)[0],
            "source": "human",
            "reason": request.reason,
            "confirmation": query.answer_confirmation,
        },
    )
    return _view(workspace)


@router.post("/workspace/{workspace_id}/query/{query_id}/pack", response_model=WorkspaceView)
def set_pack(workspace_id: str, query_id: str, request: PackRequest) -> WorkspaceView:
    workspace = _load(workspace_id)
    query = _query(workspace, query_id)
    mapped_only, _ = _policy_flag()
    if request.in_pack:
        if not query.human_review_confirmed and not request.allow_unreviewed:
            raise HTTPException(
                status_code=409,
                detail=f"{query_id} has not been marked REVIEWED — a pack is a list of "
                f"answers somebody stands behind. To pack the machine's answer as a "
                f"rehearsal, ask for it: allow_unreviewed, and freeze with "
                f"allow_incomplete — the result can never be upload_ready",
            )
        if not query.locked:
            raise HTTPException(
                status_code=409,
                detail=f"{query_id} has no machine lock — there is no ranking to pack",
            )
        blockers = ws.query_blockers(query, mapped_only=mapped_only)
        if blockers:
            raise HTTPException(
                status_code=409,
                detail=f"{query_id}: " + "; ".join(b.message for b in blockers[:3]),
            )
        query.in_pack = True
        query.packed_at = _now()
    else:
        query.in_pack = False
        query.packed_at = ""
    query.updated_at = _now()
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "pack",
            "query_id": query_id,
            "to": (
                ("in_pack_unreviewed" if not query.human_review_confirmed else "in_pack")
                if request.in_pack
                else "removed"
            ),
            "source": "human",
            "reason": request.reason,
        },
    )
    return _view(workspace)


# --------------------------------------------------------------------------
# ledger
# --------------------------------------------------------------------------


@router.get("/workspace/{workspace_id}/ledger", response_model=LedgerResponse)
def get_ledger(workspace_id: str, limit: int = Query(500, ge=1, le=20000)) -> LedgerResponse:
    _load(workspace_id)
    entries = ws.read_ledger(workspace_id)
    return LedgerResponse(workspace_id=workspace_id, entries=entries[-limit:], total=len(entries))


# --------------------------------------------------------------------------
# freeze / pack / validate
# --------------------------------------------------------------------------


def _pack_queries(workspace: ws.Workspace) -> list[ws.RoundQuery]:
    return [q for q in workspace.queries.values() if q.in_pack]


def _freeze_blockers(workspace: ws.Workspace, *, allow_incomplete: bool = False) -> list[str]:
    """Everything that stops this round being frozen. Re-derived, never trusted.

    This runs the *same* per-query gate the review screen shows, on the state as
    stored — so a client that told us a query had no blockers still cannot get
    an official pack out of it. Coverage is checked here rather than only after
    the export, so a pack that is short of the manifest is refused before a
    single byte is written.
    """
    reasons: list[str] = []
    mapped_only, readable = _policy_flag()
    if not readable:
        reasons.append(
            "MANIFEST AUTHORITY UNKNOWN — the round policy could not be read, so nothing "
            "here can be called official"
        )
    packed = _pack_queries(workspace)
    if not packed:
        reasons.append("the pack is empty — nothing to freeze")
    expected = int(workspace.config_snapshot.get("expected_queries") or 0)
    for query in packed:
        if not query.locked:
            reasons.append(f"{query.query_id}: in the pack but has no machine lock")
            continue
        if not query.human_review_confirmed and not allow_incomplete:
            reasons.append(f"{query.query_id}: has not been marked REVIEWED")
        if (query.lock or {}).get("non_standard"):
            reasons.append(
                f"{query.query_id}: NON-STANDARD (degraded or non-baseline retrieval) — "
                f"it can never enter an official pack"
            )
        for blocker in ws.query_blockers(query, mapped_only=mapped_only):
            reasons.append(f"{query.query_id}: {blocker.message}")
    # Queries that exist in the workspace but never made it into the pack are a
    # different sentence from "the manifest has queries you have not answered",
    # and the operator needs both.
    unpacked = [q.query_id for q in workspace.queries.values() if not q.in_pack]
    if unpacked and not allow_incomplete:
        reasons.append(
            f"{len(unpacked)} query(ies) in this workspace are not in the pack: "
            + ", ".join(sorted(unpacked)[:5])
            + (" …" if len(unpacked) > 5 else "")
        )
    if expected and len(packed) < expected and not allow_incomplete:
        reasons.append(
            f"coverage is {len(packed)}/{expected} — the official manifest has "
            f"{expected} queries and every one of them needs an answer"
        )
    return reasons


def _answers_for(query: ws.RoundQuery) -> list[Any]:
    """The scoring-model answers for one reviewed query, in submission order."""
    rows = ws.exportable_slots(query.slots)
    if query.query_type == "qa":
        return [QAAnswer(ws.export_video_id(s), ws.export_frame_id(s), query.answer) for s in rows]
    if query.query_type == "trake":
        return [
            TrakeAnswer(ws.export_video_id(s), tuple(int(f) for f in s.get("frame_ids") or []))
            for s in rows
        ]
    return [KISAnswer(ws.export_video_id(s), ws.export_frame_id(s)) for s in rows]


@router.post("/workspace/{workspace_id}/freeze", response_model=WorkspaceView)
def freeze_workspace(workspace_id: str, request: FreezeRequest) -> WorkspaceView:
    """Write the reviewed rows to disk, hash them, and record the freeze.

    The sha this produces is the value ``--expect-ranked-sha256`` consumes; it
    is computed **here**, from bytes on this machine, never in the browser.
    ``scripts/aic_freeze.build_freeze`` writes the record so the CLI's
    ``--verify`` reads it without a second format.
    """
    import sys

    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:  # pragma: no cover - import bootstrap
        sys.path.insert(0, str(repo_root))
    from scripts.aic_freeze import build_freeze

    workspace = _load(workspace_id)
    blockers = _freeze_blockers(workspace, allow_incomplete=request.allow_incomplete)
    if blockers:
        raise HTTPException(
            status_code=409,
            detail="freeze refused — " + " | ".join(blockers[:8]),
        )

    packed = _pack_queries(workspace)
    query_answers = {q.query_id: _answers_for(q) for q in packed}
    freeze_dir = ws.workspace_dir(workspace_id) / "freeze"
    freeze_dir.mkdir(parents=True, exist_ok=True)
    ranked_csv = freeze_dir / "reviewed_ranked.csv"
    try:
        export_answers_aic_ranked_csv(query_answers, ranked_csv)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"freeze refused: {exc}") from None
    reviewed_sha = official.sha256_file(ranked_csv)

    record = build_freeze(
        ranked=ranked_csv,
        pinned=[ws.workspace_path(workspace_id)],
        live=[ws.ledger_path(workspace_id)],
        note=request.note or f"workspace {workspace_id} revision {workspace.revision}",
    )
    freeze_path = freeze_dir / "freeze.json"
    import json as _json

    from backend.aic.atomic_io import atomic_write_text

    with atomic_write_text(freeze_path, newline="\n") as handle:
        _json.dump(record, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    workspace.freeze = {
        "frozen_at": _now(),
        # The revision this freeze *will* carry once ``_save`` writes it, not
        # the one before. Recording the pre-save number made every freeze look
        # one revision stale the instant it was written, and the screen refused
        # to pack from a freeze it had produced two seconds earlier.
        "revision": workspace.revision + 1,
        "reviewed_sha256": reviewed_sha,
        "ranked_csv": str(ranked_csv),
        "freeze_json": str(freeze_path),
        "queries": sorted(query_answers),
        "rows": sum(len(v) for v in query_answers.values()),
        "note": request.note,
        # Sticky: a pack built from an incomplete freeze is a rehearsal, and it
        # must say so on the card and in the record rather than only in the
        # memory of whoever ticked the box.
        #
        # Two ways to be a rehearsal, and *either* is enough: short of the
        # manifest, or carrying answers no human has confirmed. The second used
        # to be impossible, so the flag only ever had to count queries; now that
        # a machine-only safety pack is a supported move, a freeze that is
        # 24/24 but unreviewed must still be stamped, or it would come back
        # `upload_ready` and look exactly like the reviewed article.
        "incomplete": bool(request.allow_incomplete)
        and (
            len(query_answers) < int(workspace.config_snapshot.get("expected_queries") or 0)
            or any(not q.human_review_confirmed for q in packed)
        ),
        # Named separately from `incomplete` because the two say different
        # things to whoever reads the record later: one is "some queries are
        # missing", the other is "nobody has looked at these".
        "unreviewed": sorted(q.query_id for q in packed if not q.human_review_confirmed),
        "rehearsal": request.allow_incomplete,
    }
    # A new freeze invalidates whatever the previous one packed: keeping the old
    # submission card on screen beside a newer freeze is how someone uploads the
    # ZIP that belongs to the state before their last three fixes.
    workspace.submission = None
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "freeze",
            "query_id": "",
            "to": reviewed_sha,
            "source": "server",
            "reason": request.note,
            "queries": len(query_answers),
            "rows": workspace.freeze["rows"],
        },
    )
    return _view(workspace)


@router.post("/workspace/{workspace_id}/pack", response_model=WorkspaceView)
def pack_workspace(workspace_id: str, request: PackSubmissionRequest) -> WorkspaceView:
    """Build the official ZIP from the frozen rows, then validate it.

    Delegates the whole submission verdict to ``POST /api/aic/export``: manifest
    identity, coverage, both validators, frame provenance and ``upload_ready``
    all stay in the one place that already implements them. What this adds is
    the promise the CLI makes with ``--expect-ranked-sha256`` — that the bytes
    being packed are the bytes that were frozen, not whatever the workspace has
    drifted to since.
    """
    from backend.api.aic_routes import aic_export

    workspace = _load(workspace_id)
    freeze = workspace.freeze
    if not freeze:
        raise HTTPException(
            status_code=409, detail="nothing has been frozen yet — Freeze before Pack"
        )
    mode = request.package_mode or (
        "test" if request.debug_export or not request.require_complete else "final"
    )
    rehearsal = bool(
        freeze.get("rehearsal") or freeze.get("incomplete") or freeze.get("unreviewed")
    )
    if mode == "final" and rehearsal:
        raise HTTPException(
            status_code=409,
            detail="Final ZIP requires a new fully REVIEWED, complete, non-rehearsal freeze",
        )
    if mode == "final" and (request.debug_export or not request.require_complete):
        raise HTTPException(
            status_code=422, detail="Final ZIP cannot waive coverage or use debug export"
        )
    if freeze.get("revision") != workspace.revision:
        raise HTTPException(
            status_code=409,
            detail="workspace revision changed since the freeze — freeze the current rows again",
        )
    if freeze["reviewed_sha256"] != request.expect_reviewed_sha256:
        raise HTTPException(
            status_code=409,
            detail=(
                f"this pack expects reviewed sha {request.expect_reviewed_sha256[:12]}… but "
                f"the freeze on disk is {freeze['reviewed_sha256'][:12]}… — freeze again "
                f"before packing"
            ),
        )
    ranked_csv = Path(freeze["ranked_csv"])
    if not ranked_csv.exists():
        raise HTTPException(
            status_code=409, detail=f"the frozen rows are gone from disk ({ranked_csv})"
        )
    current_sha = official.sha256_file(ranked_csv)
    if current_sha != freeze["reviewed_sha256"]:
        raise HTTPException(
            status_code=409,
            detail=(
                f"{ranked_csv.name} has changed since it was frozen "
                f"({current_sha[:12]}… vs {freeze['reviewed_sha256'][:12]}…) — refusing to "
                f"pack bytes nobody approved"
            ),
        )
    # Re-run the review gates against the state as it is *now*. The freeze proved
    # the rows; this proves nobody unpicked a query in the meantime.
    #
    # Coverage is re-checked on the same terms the freeze was granted on: a
    # rehearsal freeze that already waived it must not be refused here for the
    # one thing it was allowed to be short of, or the switch does nothing and
    # the rehearsal path stays unreachable.
    blockers = _freeze_blockers(workspace, allow_incomplete=mode == "test")
    if blockers:
        raise HTTPException(
            status_code=409,
            detail="the round has changed since the freeze — " + " | ".join(blockers[:5]),
        )

    packed = _pack_queries(workspace)
    export_request = AicExportRequest(
        queries=[
            {
                "query_id": q.query_id,
                "type": q.query_type,
                "snapshot_id": str((q.lock or {}).get("snapshot_id", "")),
                "source": q.source_filename or "workspace",
                "source_sha256": q.btc_source_sha256,
                "answers": [
                    {
                        "video_id": ws.export_video_id(s),
                        "frame_id": ws.export_frame_id(s),
                        "frame_ids": [int(f) for f in (s.get("frame_ids") or [])],
                        "answer_text": q.answer if q.query_type == "qa" else "",
                        "picked_frame": bool(s.get("pickedFrame")),
                        "picked_frame_ids": [int(f) for f in (s.get("pickedFrameIds") or [])],
                    }
                    for s in ws.exportable_slots(q.slots)
                ],
            }
            for q in packed
        ],
        manifest_path=request.manifest_path
        or str(workspace.config_snapshot.get("official_manifest", "")),
        require_complete=mode == "final",
        debug_export=mode == "test",
        test_package=mode == "test",
        label=f"{mode}_ws_{workspace_id[-8:]}",
    )
    result = aic_export(export_request)

    packed_result = result.model_dump()
    if mode == "test":
        packed_result["upload_ready"] = False
        test_zip = Path(result.zip_path).with_name("submission_TEST_DO_NOT_UPLOAD.zip")
        Path(result.zip_path).rename(test_zip)
        packed_result["zip_path"] = str(test_zip)
        # The filename, server record, and portable sidecar all say TEST.
        from backend.aic.atomic_io import atomic_write_text

        manifest_file = Path(result.out_dir) / "export_manifest.json"
        export_meta = json.loads(manifest_file.read_text(encoding="utf-8"))
        export_meta.update(
            package_mode="test",
            upload_ready=False,
            unreviewed_queries=list(freeze.get("unreviewed") or []),
            zip_path=str(test_zip),
        )
        with atomic_write_text(manifest_file, newline="\n") as handle:
            json.dump(export_meta, handle, ensure_ascii=False, indent=2)
            handle.write("\n")

    workspace.submission = {
        "packed_at": _now(),
        "reviewed_sha256": freeze["reviewed_sha256"],
        "debug_export": mode == "test",
        "package_mode": mode,
        "from_incomplete_freeze": bool(freeze.get("incomplete")),
        **packed_result,
    }
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "validation",
            "query_id": "",
            "to": "UPLOAD_READY" if packed_result["upload_ready"] else "NOT_UPLOAD_READY",
            "source": "server",
            "reason": f"zip {result.zip_sha256[:12]}…, {result.total_rows} rows",
            "upload_ready": packed_result["upload_ready"],
            "package_mode": mode,
            "zip_sha256": result.zip_sha256,
        },
    )
    return _view(workspace)
