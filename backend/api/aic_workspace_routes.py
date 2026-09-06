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

**One composer decides submission rows.** The selection layer in
``backend.aic.submission_selection`` produces the preview and the exact rows
captured by Freeze. Pack consumes that frozen snapshot and hands it to the
existing ``/api/aic/export`` route, which still owns coverage, provenance, both
validators and ``upload_ready``.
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

from backend.aic import candidate_identity, official, query_intake, workspace_manifest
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
from backend.aic.trake_validation import temporal_decrease_index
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
    FramePolicyRequest,
    FreezeRequest,
    GlobalSubmissionPolicyRequest,
    ImportRequest,
    ImportResponse,
    ImportVerdict,
    LedgerResponse,
    LockRequest,
    ManifestBindingRequest,
    ManualFrameImportRequest,
    PackRequest,
    PackSubmissionRequest,
    QueryCreateRequest,
    QueryReviewNotesRequest,
    QuerySubmissionPolicyRequest,
    QueryUpdateRequest,
    QueryView,
    ReviewSaveRequest,
    SearchQueryRequest,
    SubmissionSelectionRequest,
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
        "default_submission_frame_policy": ws.DEFAULT_SUBMISSION_FRAME_POLICY,
        "validated_intermediate_kis_qa_available": True,
        "intermediate_trake": False,
        "intermediate_kis_qa_final_authority": ws.INTERMEDIATE_KIS_QA_FINAL_AUTHORITY,
        "experimental_frame_serialization_rule": "DECODER_ORDINAL_N",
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


def _workspace_policy_flag(workspace: ws.Workspace) -> tuple[bool, bool]:
    """Persisted workspace policy; old workspaces default safe in ``from_dict``."""
    return workspace.submission_frame_policy == ws.SAFE_MAPPED_ONLY, True


def _selection_issues(composition: Any) -> list[dict[str, Any]]:
    """Fail closed on selection errors and surface skipped duplicate candidates.

    The composer skips a repeated machine identity while continuing its
    deterministic fallback scan.  That keeps the effective list unique, but a
    collision in the reviewed pool is still operator-visible and remains a
    gate, matching the pre-selection review contract.
    """

    return list(composition.blocking_issues)


def _query_view(
    workspace: ws.Workspace,
    query: ws.RoundQuery,
    *,
    mapped_only: bool | None,
    duplicate_of: str = "",
) -> QueryView:
    composition = ws.compose_query_submission(workspace, query) if query.locked else None
    submission_rows = composition.slots if composition is not None else None
    status, message = ws.qa_status(query, submission_rows=submission_rows)
    selection_blockers = [
        BlockerModel(
            code=(
                "collision"
                if error.get("code") == "DUPLICATE_CANDIDATE"
                else str(error["code"]).lower()
            ),
            message=str(error["message"]),
        )
        for error in (_selection_issues(composition) if composition is not None else [])
    ]
    blockers = selection_blockers + [
        BlockerModel(code=b.code, message=b.message)
        for b in ws.query_blockers(query, mapped_only=mapped_only, submission_rows=submission_rows)
    ]
    state = ws.query_state(query, mapped_only=mapped_only, submission_rows=submission_rows)
    if selection_blockers and query.locked:
        state = ws.NEEDS_REVIEW
    return QueryView(
        query_id=query.query_id,
        query_type=query.query_type,
        btc_source_text=query.btc_source_text,
        btc_source_sha256=query.btc_source_sha256,
        search_text_vi=query.search_text_vi,
        search_text_en=query.search_text_en,
        source_note=query.source_note,
        ambiguity_flag=query.ambiguity_flag,
        interpretation_note=query.interpretation_note,
        events=list(query.events),
        events_en=list(query.events_en),
        n_events=query.n_events,
        normalized_query_sha256=ws.normalized_query_sha256(query),
        duplicate_of=duplicate_of,
        source_filename=query.source_filename,
        created_at=query.created_at,
        updated_at=query.updated_at,
        state=state,
        badges=ws.query_badges(query) + ([f"TRÙNG {duplicate_of}"] if duplicate_of else []),
        blockers=blockers,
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
        qa_visual_sha256=ws.qa_visual_digest(submission_rows or []),
        qa_status=status,
        qa_message=message,
        trake_problems=ws.trake_problems(query, submission_rows=submission_rows),
        duplicate_slots=(
            ws.duplicate_slot_count(submission_rows or [], query.query_type)
            + sum(
                issue.get("code") == "DUPLICATE_CANDIDATE"
                for issue in (_selection_issues(composition) if composition is not None else [])
            )
        ),
        in_pack=query.in_pack,
        selected_for_submission=list(query.selected_for_submission),
        submission_policy_override=query.submission_policy_override,
        submission_selection_explicit=query.submission_selection_explicit,
        submission_policy_source=(
            "query_override" if query.submission_policy_override is not None else "global"
        ),
        submission_preview=(composition.preview() if composition is not None else {}),
    )


def _view(workspace: ws.Workspace) -> WorkspaceView:
    mapped_only, readable = _workspace_policy_flag(workspace)
    peers = ws.duplicate_peers(workspace)
    try:
        policy = round_policy()
    except Exception:  # pragma: no cover - defensive only
        logger.exception("round policy unreadable")
        policy = {}
        readable = False
    policy.update(
        mapped_only=mapped_only,
        submission_frame_policy=workspace.submission_frame_policy,
    )
    return WorkspaceView(
        schema_version=ws.SCHEMA_VERSION,
        workspace_id=workspace.workspace_id,
        name=workspace.name,
        created_at=workspace.created_at,
        updated_at=workspace.updated_at,
        revision=workspace.revision,
        operator=workspace.operator,
        config_snapshot=workspace.config_snapshot,
        manifest_status=workspace_manifest.status(workspace),
        queries=[
            _query_view(
                workspace,
                q,
                mapped_only=mapped_only,
                duplicate_of=peers.get(q.query_id, ""),
            )
            for q in workspace.queries.values()
        ],
        counts=ws.round_counts(workspace, mapped_only=mapped_only),
        freeze=workspace.freeze,
        submission=workspace.submission,
        submission_frame_policy=workspace.submission_frame_policy,
        submission_policy=workspace.submission_policy,
        submission_attempts=list(workspace.submission_attempts),
        round_policy=policy if readable else {},
        policy_readable=readable,
    )


def _revalidate_workspace_attestations(workspace: ws.Workspace) -> None:
    """Best-effort rebuild of trusted decode evidence after process restart."""

    from backend.aic.frames import revalidate_persisted_attestation

    for query in workspace.queries.values():
        if query.query_type not in {"kis", "qa"}:
            continue
        for slot in query.slots:
            if slot.get("approvalSource") != "decoded_manual":
                continue
            video_id = ws.export_video_id(slot)
            frame_id = ws.export_frame_id(slot)
            persisted = slot.get("videoBackedProvenance") or {}
            try:
                _, problem = revalidate_persisted_attestation(
                    video_id,
                    frame_id,
                    dict(persisted),
                )
            except Exception as exc:  # pragma: no cover - decoder-specific failures
                # Loading the workspace remains available for repair, while
                # the absent ledger entry makes READY/Freeze/Pack fail closed.
                problem = f"unexpected attestation revalidation failure: {exc}"
            if problem:
                logger.warning(
                    "workspace %s cannot revalidate %s %s:%s: %s",
                    workspace.workspace_id,
                    query.query_id,
                    video_id,
                    frame_id,
                    problem,
                )


def _load(workspace_id: str) -> ws.Workspace:
    try:
        workspace = ws.load(workspace_id)
        _revalidate_workspace_attestations(workspace)
        return workspace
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
    for query in workspace.queries.values():
        if query.query_type == "qa" and query.answer_confirmation:
            rows = ws.compose_query_submission(workspace, query).slots
            if ws.qa_status(query, submission_rows=rows)[
                0
            ] == "stale" or query.answer_confirmation.get(
                "visual_selection_sha256"
            ) != ws.qa_visual_digest(rows):
                query.answer_confirmation.setdefault("invalidated_at", _now())
                ws.invalidate_review_confirmation(
                    query, reason="QA review stale — visual selection changed"
                )
    try:
        revision = workspace.revision if expected_revision is None else expected_revision
        return ws.save(workspace, expected_revision=revision)
    except ws.WorkspaceConflict as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except ws.WorkspaceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None


def _check_revision(workspace: ws.Workspace, revision: int | None, action: str) -> None:
    if revision is not None and revision != workspace.revision:
        raise HTTPException(
            status_code=409,
            detail=(
                f"this workspace has moved on (revision {workspace.revision}, you have "
                f"{revision}) — reload before {action}"
            ),
        )


def _invalidate_mutable_package(workspace: ws.Workspace) -> None:
    """A mutation makes an existing freeze stale and removes any derived ZIP.

    Keep the frozen snapshot as immutable evidence so the UI can compare its
    recorded revision with the live workspace and say *stale*.  The dedicated
    frame-policy transition deliberately clears Freeze because that older
    contract requires a fresh policy acknowledgement.
    """

    workspace.submission = None


# --------------------------------------------------------------------------
# workspace lifecycle
# --------------------------------------------------------------------------


@router.get("/workspaces", response_model=list[WorkspaceSummary])
def list_workspaces() -> list[WorkspaceSummary]:
    return [WorkspaceSummary(**row) for row in ws.listing()]


@router.post("/workspaces", response_model=WorkspaceView)
def create_workspace(request: WorkspaceCreateRequest) -> WorkspaceView:
    from backend.aic.deployment import workspace_deployment_identity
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
        **workspace_deployment_identity(),
    }
    workspace = ws.create(name=request.name, operator=request.operator, config_snapshot=snapshot)
    # Only an explicitly pinned startup authority may seed a new binding.
    if OFFICIAL_MANIFEST_SHA256_PIN:
        from backend.api.aic_routes import _resolve_manifest

        try:
            workspace.config_snapshot["manifest_binding"] = workspace_manifest.bind(
                workspace_id=workspace.workspace_id,
                round_id=request.name or workspace.workspace_id,
                path=_resolve_manifest(str(OFFICIAL_MANIFEST)),
                digest=OFFICIAL_MANIFEST_SHA256_PIN,
                expected=EXPECTED_QUERY_COUNT,
                operator="startup_config",
                bound_at=_now(),
            )
            _save(workspace)
        except (ValueError, OSError, HTTPException):
            logger.warning("workspace created without trusted manifest: invalid startup authority")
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


@router.post("/workspace/{workspace_id}/manifest-binding", response_model=WorkspaceView)
def bind_workspace_manifest(workspace_id: str, request: ManifestBindingRequest) -> WorkspaceView:
    from backend.api.aic_routes import _resolve_manifest

    workspace = _load(workspace_id)
    _check_revision(workspace, request.revision, "binding manifest authority")
    try:
        binding = workspace_manifest.bind(
            workspace_id=workspace_id,
            round_id=request.round_id,
            path=_resolve_manifest(request.manifest_path),
            digest=request.manifest_sha256,
            expected=request.expected_query_count,
            operator=workspace.operator,
            bound_at=_now(),
        )
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    before = workspace.config_snapshot.get("manifest_binding")
    workspace.config_snapshot["manifest_binding"] = binding
    _invalidate_mutable_package(workspace)
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "manifest_binding",
            "from": before,
            "to": binding,
            "source": "human",
            "reason": "explicit authority confirmation",
        },
    )
    return _view(workspace)


@router.put("/workspace/{workspace_id}/query/{query_id}/review-notes", response_model=WorkspaceView)
def set_query_review_notes(
    workspace_id: str, query_id: str, request: QueryReviewNotesRequest
) -> WorkspaceView:
    workspace = _load(workspace_id)
    _check_revision(workspace, request.revision, "saving source notes")
    query = _query(workspace, query_id)
    fields = ("source_note", "ambiguity_flag", "interpretation_note")
    before = {key: getattr(query, key) for key in fields}
    for key in fields:
        setattr(query, key, getattr(request, key))
    query.updated_at = _now()
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "query_review_notes",
            "query_id": query_id,
            "from": before,
            "to": {key: getattr(query, key) for key in fields},
            "source": "human",
            "reason": "source interpretation; no search mutation",
        },
    )
    return _view(workspace)


@router.get("/workspace/{workspace_id}", response_model=WorkspaceView)
def get_workspace(workspace_id: str) -> WorkspaceView:
    return _view(_load(workspace_id))


@router.post("/workspace/{workspace_id}/frame-policy", response_model=WorkspaceView)
def set_frame_policy(workspace_id: str, request: FramePolicyRequest) -> WorkspaceView:
    """Persist an explicit policy choice and invalidate mutable freeze state."""
    workspace = _load(workspace_id)
    if request.revision is not None and request.revision != workspace.revision:
        raise HTTPException(
            status_code=409,
            detail=(
                f"this workspace has moved on (revision {workspace.revision}, you have "
                f"{request.revision}) — reload before changing frame policy"
            ),
        )
    before = workspace.submission_frame_policy
    if request.policy == before:
        return _view(workspace)
    workspace.submission_frame_policy = request.policy
    # A freeze records decisions under one policy.  Numbered attempts remain
    # immutable evidence and are intentionally not touched.
    workspace.freeze = None
    workspace.submission = None
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "frame_policy",
            "query_id": "",
            "from": before,
            "to": request.policy,
            "source": "human",
            "reason": request.reason,
        },
    )
    return _view(workspace)


@router.post("/workspace/{workspace_id}/submission-policy", response_model=WorkspaceView)
def set_submission_policy(
    workspace_id: str, request: GlobalSubmissionPolicyRequest
) -> WorkspaceView:
    """Set the global default without rewriting any query's machine ranking."""

    workspace = _load(workspace_id)
    _check_revision(workspace, request.revision, "changing submission policy")
    before = dict(workspace.submission_policy)
    after = request.policy.model_dump()
    if after == before:
        return _view(workspace)
    workspace.submission_policy = after
    _invalidate_mutable_package(workspace)
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "submission_policy",
            "query_id": "",
            "from": before,
            "to": after,
            "source": "human",
            "reason": request.reason,
        },
    )
    return _view(workspace)


@router.post(
    "/workspace/{workspace_id}/query/{query_id}/submission-policy",
    response_model=WorkspaceView,
)
def set_query_submission_policy(
    workspace_id: str,
    query_id: str,
    request: QuerySubmissionPolicyRequest,
) -> WorkspaceView:
    """Set or clear one clearly visible per-query override."""

    workspace = _load(workspace_id)
    _check_revision(workspace, request.revision, "changing query submission policy")
    query = _query(workspace, query_id)
    before = deepcopy(query.submission_policy_override)
    after = request.policy.model_dump() if request.policy is not None else None
    if after == before:
        return _view(workspace)
    query.submission_policy_override = after
    query.submission_selection_explicit = True
    query.updated_at = _now()
    _invalidate_mutable_package(workspace)
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "submission_policy",
            "query_id": query_id,
            "from": before,
            "to": after or "INHERIT_GLOBAL",
            "source": "human",
            "reason": request.reason,
        },
    )
    return _view(workspace)


@router.post(
    "/workspace/{workspace_id}/query/{query_id}/submission-selection",
    response_model=WorkspaceView,
)
def mutate_submission_selection(
    workspace_id: str,
    query_id: str,
    request: SubmissionSelectionRequest,
) -> WorkspaceView:
    """Edit explicit membership/order while leaving review slots untouched."""

    workspace = _load(workspace_id)
    _check_revision(workspace, request.revision, "changing submission selection")
    query = _query(workspace, query_id)
    if not query.locked:
        raise HTTPException(status_code=409, detail="submission selection requires Machine LOCK")
    before = list(query.selected_for_submission)
    selected = list(before)
    rank = request.original_rank
    action = request.action
    if action in {"add", "remove", "move_up", "move_down", "move_first"} and rank is None:
        raise HTTPException(status_code=422, detail=f"{action} requires original_rank")
    if action == "add":
        available = {
            int(slot.get("originalRank", slot.get("rank", 0)))
            for slot in query.slots
            if not slot.get("removed")
        }
        if rank not in available:
            raise HTTPException(
                status_code=409,
                detail=f"machine rank {rank} is missing or excluded from the candidate pool",
            )
        if rank not in selected:
            selected.append(int(rank))
    elif action == "remove":
        selected = [value for value in selected if value != rank]
    elif action in {"move_up", "move_down", "move_first"}:
        if rank not in selected:
            raise HTTPException(status_code=409, detail=f"machine rank {rank} is not selected")
        index = selected.index(int(rank))
        if action == "move_first":
            selected.insert(0, selected.pop(index))
        else:
            target = index - 1 if action == "move_up" else index + 1
            target = max(0, min(len(selected) - 1, target))
            selected[index], selected[target] = selected[target], selected[index]
    elif action == "restore_machine":
        selected.sort()
    elif action == "reorder":
        ordered = list(request.ordered_original_ranks)
        if len(ordered) != len(set(ordered)) or set(ordered) != set(selected):
            raise HTTPException(
                status_code=422,
                detail="reorder must name every currently selected machine rank exactly once",
            )
        selected = ordered

    if selected == before and query.submission_selection_explicit:
        return _view(workspace)
    query.selected_for_submission = selected
    query.submission_selection_explicit = True
    query.updated_at = _now()
    _invalidate_mutable_package(workspace)
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "submission_selection",
            "query_id": query_id,
            "from": before,
            "to": selected,
            "source": "human",
            "reason": request.reason or action,
        },
    )
    return _view(workspace)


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
        binding = workspace.config_snapshot.get("manifest_binding")
        manifest_path = Path(binding["manifest_path"]) if binding else _official_manifest_path()
        if binding:
            workspace_manifest.read_manifest(
                manifest_path, binding["manifest_sha256"], binding["expected_query_count"]
            )
        official_manifest = load_query_manifest(manifest_path, allow_unresolved=True)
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


def _commit_search_update(
    workspace_id: str,
    query_id: str,
    *,
    source_query: dict[str, Any],
    source_revision: int,
    search_state: str,
    search_error: str,
    search_meta: dict[str, Any],
    ledger_entry: dict[str, Any],
) -> ws.Workspace:
    """Patch one completed Search onto the latest compatible workspace.

    The expensive retrieval call never holds the workspace lock.  Its commit is
    a short serialized transaction: reload the newest revision, prove that the
    exact source query has not changed, update only Search-owned fields, then
    persist with CAS and append the matching ledger record.
    """

    with ws.workspace_write_lock(workspace_id):
        latest = _load(workspace_id)
        target = _query(latest, query_id)
        if target.to_dict() != source_query:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"{query_id} changed while Search was running (started at workspace "
                    f"revision {source_revision}, current revision {latest.revision}) — "
                    "the Search result was not committed; reload and retry"
                ),
            )
        target.search_state = search_state
        target.search_error = search_error
        target.search_meta = deepcopy(search_meta)
        target.updated_at = _now()
        try:
            ws.save(latest, expected_revision=latest.revision)
        except ws.WorkspaceConflict as exc:  # defensive: lock makes this process deterministic
            raise HTTPException(status_code=409, detail=str(exc)) from None
        except ws.WorkspaceError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from None
        ws.append_ledger(
            workspace_id,
            {**ledger_entry, "revision": latest.revision},
        )
        return latest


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
    source_query = deepcopy(query.to_dict())
    source_revision = workspace.revision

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
        committed = _commit_search_update(
            workspace_id,
            query_id,
            source_query=source_query,
            source_revision=source_revision,
            search_state=ws.SEARCH_FAILED,
            search_error=str(exc.detail),
            search_meta={"failed_at": _now(), "profile": profile},
            ledger_entry={
                "kind": "search",
                "query_id": query_id,
                "to": "search_failed",
                "reason": str(exc.detail),
            },
        )
        return _view(committed)
    except Exception as exc:  # pragma: no cover - engine faults are reported, not swallowed
        logger.exception("workspace search failed for %s", query_id)
        message = f"{type(exc).__name__}: {exc}"
        committed = _commit_search_update(
            workspace_id,
            query_id,
            source_query=source_query,
            source_revision=source_revision,
            search_state=ws.SEARCH_FAILED,
            search_error=message,
            search_meta={"failed_at": _now(), "profile": profile},
            ledger_entry={
                "kind": "search",
                "query_id": query_id,
                "to": "search_failed",
                "reason": message,
            },
        )
        return _view(committed)

    results, machine_result_source, search_v2_fallback_warning = _operator_machine_results(
        response,
        experimental_search_v2=request.experimental_search_v2,
    )
    ok_arms = [arm for arm in response.arms if arm.ok]
    if not results or not ok_arms:
        # Three ways to have no usable answer, and they are one state: the
        # request errored, no arm came back, or the fusion produced nothing.
        search_state = ws.SEARCH_FAILED
        search_error = (
            "no arm returned results"
            if not ok_arms
            else "retrieval returned an empty ranking for this query"
        )
    elif response.degraded:
        search_state = ws.MACHINE_RESULT_DEGRADED
        search_error = ""
    else:
        search_state = ws.MACHINE_RESULT
        search_error = ""

    search_meta = {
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
        search_meta["ocr_provenance"] = response.ocr_provenance.model_dump()
    committed = _commit_search_update(
        workspace_id,
        query_id,
        source_query=source_query,
        source_revision=source_revision,
        search_state=search_state,
        search_error=search_error,
        search_meta=search_meta,
        ledger_entry={
            "kind": "search",
            "query_id": query_id,
            "to": search_state,
            "source": "advanced" if request.advanced else "profile",
            "reason": f"{len(results)} slot(s), {len(ok_arms)}/{len(response.arms)} arm(s) ok",
            "snapshot_id": response.snapshot_id,
        },
    )
    if not request.auto_lock or search_state == ws.SEARCH_FAILED:
        return _view(committed)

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


def _bind_video_backed_provenance(
    workspace: ws.Workspace, query: ws.RoundQuery, slots: list[dict[str, Any]]
) -> None:
    """Replace client provenance with the server's exact decode attestation."""
    from backend.aic.provenance import DECODE_LEDGER

    for slot in slots:
        slot.pop("videoBackedProvenance", None)
        claimed = [int(value) for value in (slot.get("pickedFrameIds") or [])]
        if slot.get("pickedFrame") and not claimed:
            claimed = [ws.export_frame_id(slot)]
        if not claimed:
            continue
        if query.query_type == "trake":
            raise HTTPException(
                status_code=422,
                detail="TRAKE decoded-frame selection is not authorized; TRAKE remains mapped-only",
            )
        video_id = ws.export_video_id(slot)
        active_frame = ws.export_frame_id(slot)
        if claimed != [active_frame]:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{query.query_id}: KIS/QA decoded provenance must name exactly the "
                    f"submitted frame {active_frame}; got {claimed}"
                ),
            )
        previous = next(
            (old for old in query.slots if old.get("originalRank") == slot.get("originalRank")),
            None,
        )
        persisted = (previous or {}).get("videoBackedProvenance") or {}
        record = DECODE_LEDGER.metadata(video_id, active_frame)
        if previous is not None and previous.get("approvalSource") == "decoded_manual":
            from backend.aic.provenance import attestation_problem

            problem = attestation_problem(persisted, record, video_id, active_frame)
            if problem:
                raise HTTPException(
                    status_code=422,
                    detail=f"{query.query_id}: {video_id}:{active_frame} attestation invalid — {problem}",
                )
        if record is None:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{query.query_id}: {video_id}:{active_frame} is not in this "
                    "server's decode ledger — reopen the bounded filmstrip and pick it again"
                ),
            )
        anchor = (previous or {}).get("videoBackedProvenance", {}).get("parent_mapped_anchor")
        if anchor is None and previous is not None:
            anchor_slot = previous
            if previous.get("approvalSource") == "decoded_manual":
                machine = previous.get("machine") or {}
                anchor_slot = {
                    "video_id": machine.get("videoId"),
                    "frame_id": machine.get("frameId"),
                }
            anchor = {
                "video_id": ws.export_video_id(anchor_slot),
                "frame_id": ws.export_frame_id(anchor_slot),
                "rank": int(previous.get("originalRank") or previous.get("rank") or 0),
            }
        if not anchor or anchor["video_id"] != video_id:
            raise HTTPException(
                status_code=422, detail="decoded frame must retain its reviewed mapped anchor video"
            )
        record.update(
            parent_mapped_anchor=deepcopy(anchor),
            operator_action="Dùng frame này",
            selected_at=_now(),
            selected_by=workspace.operator,
        )
        slot["videoBackedProvenance"] = record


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
    query.selected_for_submission = []
    query.submission_policy_override = None
    query.submission_selection_explicit = True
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
    mapped_only, _ = _workspace_policy_flag(workspace)
    before_composition = ws.compose_query_submission(workspace, query)
    before = ws.query_state(
        query, mapped_only=mapped_only, submission_rows=before_composition.slots
    )
    slots = list(request.slots)
    _validate_mapped_human_slots(slots)
    _bind_video_backed_provenance(workspace, query, slots)
    if query.query_type != "trake":
        from backend.api.aic_routes import get_service

        for slot in slots:
            if slot.get("approvedFrameId") is not None or slot.get("candidate_provenance"):
                try:
                    candidate_identity.materialize(slot, get_service())
                except ValueError as exc:
                    raise HTTPException(status_code=422, detail=str(exc)) from exc
    try:
        ws.save_review(query, slots, touched=request.kind != "reset")
    except ws.WorkspaceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    after_composition = ws.compose_query_submission(workspace, query)
    after_blockers = ws.query_blockers(
        query, mapped_only=mapped_only, submission_rows=after_composition.slots
    )
    if request.kind != "suggestion":
        ws.invalidate_review_confirmation(
            query, reason=f"{request.kind}: the reviewed ranking changed"
        )
    elif after_blockers:
        ws.invalidate_review_confirmation(
            query, reason=f"{after_blockers[0].code}: {after_blockers[0].message}"
        )
    if _json_digest(before_composition.frozen()) != _json_digest(after_composition.frozen()):
        _invalidate_mutable_package(workspace)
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
            "state_after": ws.query_state(
                query, mapped_only=mapped_only, submission_rows=after_composition.slots
            ),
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
    carrier.pop("videoBackedProvenance", None)
    candidate_identity.materialize(carrier, service)
    updated = list(query.slots[:-1])
    updated.insert(request.destination_rank - 1, carrier)
    _validate_mapped_human_slots(updated)
    before_rows = ws.compose_query_submission(workspace, query).slots
    before = ws.query_state(
        query,
        mapped_only=_workspace_policy_flag(workspace)[0],
        submission_rows=before_rows,
    )
    try:
        ws.save_review(query, updated, touched=True)
    except ws.WorkspaceError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    ws.invalidate_review_confirmation(query, reason="manual keyframe import changed the ranking")
    _invalidate_mutable_package(workspace)
    after_rows = ws.compose_query_submission(workspace, query).slots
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
            "state_after": ws.query_state(
                query,
                mapped_only=_workspace_policy_flag(workspace)[0],
                submission_rows=after_rows,
            ),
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
    mapped_only, readable = _workspace_policy_flag(workspace)
    if request.confirmed:
        if not query.locked:
            raise HTTPException(
                status_code=409,
                detail=f"{query_id} has no machine lock — there is nothing to have reviewed",
            )
        composition = ws.compose_query_submission(workspace, query)
        blockers = [
            ws.Blocker(str(error["code"]).lower(), str(error["message"]))
            for error in _selection_issues(composition)
        ] + ws.query_blockers(query, mapped_only=mapped_only, submission_rows=composition.slots)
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
    mapped_only, _ = _workspace_policy_flag(workspace)
    _check_revision(workspace, request.revision, "confirming the Q&A answer")
    composition = ws.compose_query_submission(workspace, query)
    visual_digest = ws.qa_visual_digest(composition.slots)
    if (
        request.confirm
        and request.expect_visual_sha256
        and request.expect_visual_sha256 != visual_digest
    ):
        raise HTTPException(
            status_code=409,
            detail="QA review stale — visual selection changed; reload before confirming",
        )
    before = ws.qa_status(query, submission_rows=composition.slots)[0]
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
        rows = composition.slots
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
            "visual_selection_sha256": visual_digest,
            "confirmed_at": _now(),
        }
        query.human_touched = True
    composition = ws.compose_query_submission(workspace, query)
    if ws.query_blockers(query, mapped_only=mapped_only, submission_rows=composition.slots):
        ws.invalidate_review_confirmation(query, reason="the Q&A answer changed")
    query.updated_at = _now()
    _invalidate_mutable_package(workspace)
    _save(workspace)
    ws.append_ledger(
        workspace_id,
        {
            "kind": "answer",
            "query_id": query_id,
            "from": before,
            "to": ws.qa_status(query, submission_rows=composition.slots)[0],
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
    mapped_only, _ = _workspace_policy_flag(workspace)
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
        composition = ws.compose_query_submission(workspace, query)
        blockers = [
            ws.Blocker(str(error["code"]).lower(), str(error["message"]))
            for error in _selection_issues(composition)
        ] + ws.query_blockers(query, mapped_only=mapped_only, submission_rows=composition.slots)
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
    _invalidate_mutable_package(workspace)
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


_ATTEMPT_FILENAMES = {
    1: "submission_01_MAP_BASELINE.zip",
    2: "submission_02_INTERMEDIATE_PROBE.zip",
    3: "submission_03_BEST_MIXED.zip",
}


def _assert_attempt_is_new(attempts: list[dict[str, Any]], attempt: int | None) -> None:
    if attempt is not None and any(int(row.get("attempt", 0)) == attempt for row in attempts):
        raise HTTPException(
            status_code=409,
            detail=f"attempt {attempt} already exists and is immutable",
        )


def _assert_final_frame_authority(policy: str, mode: str) -> None:
    if (
        mode == "final"
        and policy == ws.VALIDATED_INTERMEDIATE_KIS_QA
        and not ws.INTERMEDIATE_KIS_QA_FINAL_ALLOWED
    ):
        raise HTTPException(
            status_code=409,
            detail="intermediate KIS/QA does not currently have Final authority",
        )


def _candidate_snapshot(selection_snapshot: dict[str, Any]) -> dict[str, Any]:
    """Canonical frozen selection used by attempt hashes and structural diffs."""

    snapshot: dict[str, Any] = {}
    for query_id, frozen_query in selection_snapshot.items():
        rows = []
        query_type = str(frozen_query["type"])
        for frozen_row in frozen_query.get("rows") or []:
            slot = dict(frozen_row["slot"])
            frames = [int(value) for value in frozen_row["frame_ids"]]
            rows.append(
                {
                    "rank": int(frozen_row["submission_rank"]),
                    "machine_rank": int(frozen_row["machine_rank"]),
                    "selection_source": str(frozen_row["selection_source"]),
                    "video_id": str(frozen_row["video_id"]),
                    "frame_ids": frames,
                    "answer_text": str(frozen_query.get("answer") or "")
                    if query_type == "qa"
                    else "",
                    "frame_kind": str(frozen_row["frame_kind"]),
                    "has_intermediate_attestation": bool(slot.get("videoBackedProvenance")),
                }
            )
        snapshot[query_id] = {
            "type": query_type,
            "selection": {
                "mode": frozen_query["mode"],
                "depth": frozen_query["depth"],
                "fill_with_machine_fallback": frozen_query["fill_with_machine_fallback"],
                "selected_for_submission": list(frozen_query.get("selected_for_submission") or []),
            },
            "rows": rows,
        }
    return snapshot


def _json_digest(value: Any) -> str:
    material = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )
    return hashlib.sha256(material).hexdigest()


def _attempt_diff(baseline: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
    """Allow only KIS/QA frame replacement; preserve video, answer and ranks."""
    if list(baseline) != list(current):
        raise HTTPException(
            status_code=409,
            detail="attempt 2/3 must keep the attempt-1 query set and query order",
        )
    changed: list[dict[str, Any]] = []
    for query_id in baseline:
        before = baseline[query_id]
        after = current[query_id]
        if before.get("type") != after.get("type"):
            raise HTTPException(status_code=409, detail=f"{query_id}: query type changed")
        before_rows = before.get("rows") or []
        after_rows = after.get("rows") or []
        if before.get("selection") != after.get("selection"):
            raise HTTPException(
                status_code=409,
                detail=(
                    f"{query_id}: selection mode, depth, fallback or membership changed "
                    "from attempt 1"
                ),
            )
        if len(before_rows) != len(after_rows):
            raise HTTPException(
                status_code=409, detail=f"{query_id}: rank structure changed from attempt 1"
            )
        for left, right in zip(before_rows, after_rows, strict=True):
            if left == right:
                continue
            if before.get("type") not in {"kis", "qa"}:
                raise HTTPException(
                    status_code=409,
                    detail=f"{query_id}: TRAKE must remain byte-equivalent to attempt 1",
                )
            stable_left = {
                k: v
                for k, v in left.items()
                if k not in {"frame_ids", "frame_kind", "has_intermediate_attestation"}
            }
            stable_right = {
                k: v
                for k, v in right.items()
                if k not in {"frame_ids", "frame_kind", "has_intermediate_attestation"}
            }
            if stable_left != stable_right:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"{query_id} rank {left.get('rank')}: only frame_id may differ "
                        "from attempt 1; video, answer and rank must stay fixed"
                    ),
                )
            changed.append(
                {
                    "query_id": query_id,
                    "query_type": before.get("type"),
                    "rank": left.get("rank"),
                    "video_id": left.get("video_id"),
                    "from_frame_id": (left.get("frame_ids") or [None])[0],
                    "to_frame_id": (right.get("frame_ids") or [None])[0],
                }
            )
    return changed


def _assert_attempt_two_policy(
    baseline: dict[str, Any], current: dict[str, Any]
) -> list[dict[str, Any]]:
    """Allow every individually valid operator-approved KIS/QA frame change."""

    changed = _attempt_diff(baseline, current)
    if not changed:
        raise HTTPException(
            status_code=409,
            detail="attempt 2 must contain at least one reviewed KIS/QA frame improvement",
        )
    for query_id in {str(row["query_id"]) for row in changed}:
        for row in current[query_id].get("rows") or []:
            kind = str(row.get("frame_kind") or "")
            attested = bool(row.get("has_intermediate_attestation"))
            if kind not in {"MAP_KEYFRAME", "VIDEO_BACKED_INTERMEDIATE"}:
                raise HTTPException(
                    status_code=409,
                    detail=f"{query_id}: attempt 2 row has invalid frame authority {kind!r}",
                )
            if kind == "VIDEO_BACKED_INTERMEDIATE" and not attested:
                raise HTTPException(
                    status_code=409,
                    detail=f"{query_id}: attempt 2 intermediate row has no attestation",
                )
            if kind == "MAP_KEYFRAME" and attested:
                raise HTTPException(
                    status_code=409,
                    detail=f"{query_id}: mapped row unexpectedly carries intermediate attestation",
                )
    return changed


def _attempt_state_diff(baseline: dict[str, Any], current: dict[str, Any]) -> list[dict[str, Any]]:
    """Describe every submission-relevant change from attempt 1.

    Attempt 2 still passes through the stricter intermediate-probe validator
    above. Attempt 3 is the reviewed mixed attempt, so its immutable manifest
    needs a structural diff rather than assuming that only a frame can change.
    Each entry names one dimension for straightforward audit/search.
    """

    if list(baseline) != list(current):
        raise HTTPException(
            status_code=409,
            detail="attempt 2/3 must keep the attempt-1 query set and query order",
        )

    changed: list[dict[str, Any]] = []

    def record(
        query_id: str,
        query_type: str,
        change: str,
        before: Any,
        after: Any,
        **detail: Any,
    ) -> None:
        changed.append(
            {
                "query_id": query_id,
                "query_type": query_type,
                "change": change,
                "from": before,
                "to": after,
                **detail,
            }
        )

    for query_id in baseline:
        before = baseline[query_id]
        after = current[query_id]
        query_type = str(before.get("type") or "")
        if query_type != str(after.get("type") or ""):
            raise HTTPException(status_code=409, detail=f"{query_id}: query type changed")

        before_selection = dict(before.get("selection") or {})
        after_selection = dict(after.get("selection") or {})
        for key, change in (
            ("mode", "selection_mode"),
            ("depth", "selection_depth"),
            ("fill_with_machine_fallback", "machine_fallback"),
        ):
            if before_selection.get(key) != after_selection.get(key):
                record(
                    query_id,
                    query_type,
                    change,
                    before_selection.get(key),
                    after_selection.get(key),
                )

        before_selected = list(before_selection.get("selected_for_submission") or [])
        after_selected = list(after_selection.get("selected_for_submission") or [])
        if set(before_selected) != set(after_selected):
            record(
                query_id,
                query_type,
                "selection_membership",
                before_selected,
                after_selected,
            )
        elif before_selected != after_selected:
            record(
                query_id,
                query_type,
                "selection_order",
                before_selected,
                after_selected,
            )

        before_rows = list(before.get("rows") or [])
        after_rows = list(after.get("rows") or [])
        if len(before_rows) != len(after_rows):
            record(
                query_id,
                query_type,
                "row_count",
                len(before_rows),
                len(after_rows),
            )

        def identity(row: dict[str, Any]) -> tuple[str, tuple[int, ...]]:
            return (
                str(row.get("video_id") or ""),
                tuple(int(value) for value in (row.get("frame_ids") or [])),
            )

        before_ranks = {identity(row): int(row.get("rank") or 0) for row in before_rows}
        after_ranks = {identity(row): int(row.get("rank") or 0) for row in after_rows}
        if set(before_ranks) != set(after_ranks):
            record(
                query_id,
                query_type,
                "row_membership",
                [f"{video}:{','.join(map(str, frames))}" for video, frames in before_ranks],
                [f"{video}:{','.join(map(str, frames))}" for video, frames in after_ranks],
            )
        for row_identity in before_ranks.keys() & after_ranks.keys():
            if before_ranks[row_identity] != after_ranks[row_identity]:
                record(
                    query_id,
                    query_type,
                    "rank",
                    before_ranks[row_identity],
                    after_ranks[row_identity],
                    identity=(f"{row_identity[0]}:{','.join(map(str, row_identity[1]))}"),
                )

        for rank in range(1, min(len(before_rows), len(after_rows)) + 1):
            left = before_rows[rank - 1]
            right = after_rows[rank - 1]
            if left.get("video_id") != right.get("video_id"):
                record(
                    query_id,
                    query_type,
                    "video",
                    left.get("video_id"),
                    right.get("video_id"),
                    rank=rank,
                )
            if list(left.get("frame_ids") or []) != list(right.get("frame_ids") or []):
                record(
                    query_id,
                    query_type,
                    "frame_identity",
                    list(left.get("frame_ids") or []),
                    list(right.get("frame_ids") or []),
                    rank=rank,
                )
            if left.get("answer_text") != right.get("answer_text"):
                record(
                    query_id,
                    query_type,
                    "answer",
                    left.get("answer_text"),
                    right.get("answer_text"),
                    rank=rank,
                )
    return changed


def _assert_attempt_three_trake_valid(
    baseline: dict[str, Any],
    current: dict[str, Any],
    *,
    workspace: ws.Workspace | None = None,
) -> None:
    """Validate operator-directed Attempt-3 TRAKE tuples semantically."""

    if list(baseline) != list(current):
        raise HTTPException(
            status_code=409,
            detail="attempt 3 must keep the attempt-1 query identities and order",
        )
    service = None
    corpus_dir = None
    for query_id, before in baseline.items():
        after = current.get(query_id) or {}
        if before.get("type") != after.get("type"):
            raise HTTPException(status_code=409, detail=f"{query_id}: query type changed")
        if before.get("type") != "trake":
            continue
        live = workspace.queries.get(query_id) if workspace is not None else None
        if workspace is not None and (
            live is None or not live.locked or not live.human_review_confirmed or not live.in_pack
        ):
            raise HTTPException(
                status_code=409,
                detail=f"{query_id}: Attempt-3 TRAKE tuple must be locked, reviewed and selected",
            )
        before_rows = list(before.get("rows") or [])
        rows = list(after.get("rows") or [])
        if not rows:
            raise HTTPException(status_code=409, detail=f"{query_id}: TRAKE has no selected tuple")
        baseline_widths = {
            len(row.get("frame_ids") or []) for row in before_rows if row.get("frame_ids")
        }
        width = (
            int(live.n_events or len(live.events))
            if live is not None
            else (next(iter(baseline_widths)) if len(baseline_widths) == 1 else 0)
        )
        if width <= 0:
            raise HTTPException(status_code=409, detail=f"{query_id}: TRAKE event count is unknown")
        for row in rows:
            frames = [int(value) for value in (row.get("frame_ids") or [])]
            if len(frames) != width:
                raise HTTPException(
                    status_code=409,
                    detail=f"{query_id}: TRAKE tuple has {len(frames)}/{width} events",
                )
            if temporal_decrease_index(frames) is not None:
                raise HTTPException(
                    status_code=409,
                    detail=f"{query_id}: TRAKE tuple {frames} is out of temporal order",
                )
            if row.get("frame_kind") != "MAP_KEYFRAME" or row.get("has_intermediate_attestation"):
                raise HTTPException(
                    status_code=409,
                    detail=f"{query_id}: Attempt-3 TRAKE remains mapped-only",
                )
            if workspace is not None and service is None:
                from backend.api.aic_routes import get_service

                service = get_service()
                corpus_dir = service.default_corpus_dir()
            if service is not None and any(
                service.frame_row(corpus_dir, str(row.get("video_id") or ""), frame) is None
                for frame in frames
            ):
                raise HTTPException(
                    status_code=409,
                    detail=f"{query_id}: TRAKE tuple is not fully present in mapped authority",
                )


def _freeze_blockers(workspace: ws.Workspace, *, allow_incomplete: bool = False) -> list[str]:
    """Everything that stops this round being frozen. Re-derived, never trusted.

    This runs the *same* per-query gate the review screen shows, on the state as
    stored — so a client that told us a query had no blockers still cannot get
    an official pack out of it. Coverage is checked here rather than only after
    the export, so a pack that is short of the manifest is refused before a
    single byte is written.
    """
    reasons: list[str] = []
    mapped_only, readable = _workspace_policy_flag(workspace)
    if not readable:
        reasons.append(
            "MANIFEST AUTHORITY UNKNOWN — the round policy could not be read, so nothing "
            "here can be called official"
        )
    packed = _pack_queries(workspace)
    if not packed:
        reasons.append("the pack is empty — nothing to freeze")
    authority = workspace_manifest.status(workspace)
    expected = int(authority["expected_query_count"])
    if not allow_incomplete:
        reasons.extend(f"MANIFEST AUTHORITY: {error}" for error in authority["errors"])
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
        composition = ws.compose_query_submission(workspace, query)
        for error in _selection_issues(composition):
            reasons.append(f"{query.query_id}: {error['message']}")
        for blocker in ws.query_blockers(
            query, mapped_only=mapped_only, submission_rows=composition.slots
        ):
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


def _answers_for(query: ws.RoundQuery, rows: list[dict[str, Any]]) -> list[Any]:
    """The scoring-model answers for one reviewed query, in submission order."""
    if query.query_type == "qa":
        return [QAAnswer(ws.export_video_id(s), ws.export_frame_id(s), query.answer) for s in rows]
    if query.query_type == "trake":
        return [
            TrakeAnswer(ws.export_video_id(s), tuple(int(f) for f in s.get("frame_ids") or []))
            for s in rows
        ]
    return [KISAnswer(ws.export_video_id(s), ws.export_frame_id(s)) for s in rows]


def _freeze_selection_snapshot(
    workspace: ws.Workspace, queries: list[ws.RoundQuery]
) -> dict[str, Any]:
    snapshot: dict[str, Any] = {}
    for query in queries:
        composition = ws.compose_query_submission(workspace, query)
        frozen = composition.frozen()
        frozen.update(
            query_id=query.query_id,
            type=query.query_type,
            answer=query.answer,
            snapshot_id=str((query.lock or {}).get("snapshot_id", "")),
            source=query.source_filename or "workspace",
            source_sha256=query.btc_source_sha256,
            selected_for_submission=list(query.selected_for_submission),
            selection_explicit=query.submission_selection_explicit,
            policy_source=(
                "query_override" if query.submission_policy_override is not None else "global"
            ),
            frame_policy=workspace.submission_frame_policy,
        )
        snapshot[query.query_id] = frozen
    return snapshot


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
    selection_snapshot = _freeze_selection_snapshot(workspace, packed)
    query_answers = {
        q.query_id: _answers_for(
            q,
            [dict(row["slot"]) for row in selection_snapshot[q.query_id]["rows"]],
        )
        for q in packed
    }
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
    record["manifest_authority"] = workspace_manifest.status(workspace)
    freeze_path = freeze_dir / "freeze.json"
    import json as _json

    from backend.aic.atomic_io import atomic_write_text

    with atomic_write_text(freeze_path, newline="\n") as handle:
        _json.dump(record, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

    workspace.freeze = {
        "manifest_binding": deepcopy(workspace.config_snapshot.get("manifest_binding")),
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
        "selection_snapshot": selection_snapshot,
        "selection_sha256": _json_digest(selection_snapshot),
        "per_query_selection_sha256": {
            query_id: _json_digest(value) for query_id, value in selection_snapshot.items()
        },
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
            not workspace_manifest.status(workspace)["coverage_ok"]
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
    if request.attempt is not None and mode != "final":
        raise HTTPException(status_code=422, detail="numbered attempts require package_mode=final")
    _assert_attempt_is_new(workspace.submission_attempts, request.attempt)
    if request.attempt == 1 and workspace.submission_frame_policy != ws.SAFE_MAPPED_ONLY:
        raise HTTPException(
            status_code=409,
            detail="attempt 1 is the SAFE_MAPPED_ONLY baseline; switch policy before packing",
        )
    if request.attempt in {2, 3} and (
        workspace.submission_frame_policy != ws.VALIDATED_INTERMEDIATE_KIS_QA
    ):
        raise HTTPException(
            status_code=409,
            detail=f"attempt {request.attempt} requires VALIDATED_INTERMEDIATE_KIS_QA",
        )
    _assert_final_frame_authority(workspace.submission_frame_policy, mode)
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
    if mode == "final" and freeze.get("manifest_binding") != workspace.config_snapshot.get(
        "manifest_binding"
    ):
        raise HTTPException(status_code=409, detail="manifest binding changed since freeze")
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
    frozen_selection = dict(freeze.get("selection_snapshot") or {})
    live_selection = _freeze_selection_snapshot(workspace, packed)
    if frozen_selection:
        frozen_digest = str(freeze.get("selection_sha256") or _json_digest(frozen_selection))
        if _json_digest(live_selection) != frozen_digest:
            raise HTTPException(
                status_code=409,
                detail="submission selection changed since Freeze — freeze the current rows again",
            )
    else:
        # A freeze written by the immediately preceding build did not yet carry
        # the selection snapshot. Revision and ranked SHA still protect it; use
        # live state for this one compatibility pack, then require a new Freeze.
        frozen_selection = live_selection
    candidate_snapshot = _candidate_snapshot(frozen_selection)
    attempt_diff: list[dict[str, Any]] = []
    if request.attempt in {2, 3}:
        baseline = next(
            (row for row in workspace.submission_attempts if int(row.get("attempt", 0)) == 1),
            None,
        )
        if baseline is None:
            raise HTTPException(
                status_code=409, detail="attempt 1 must be frozen before attempt 2/3"
            )
        baseline_snapshot = dict(baseline.get("candidate_snapshot") or {})
        attempt_diff = _attempt_state_diff(baseline_snapshot, candidate_snapshot)
        if request.attempt == 2:
            _assert_attempt_two_policy(baseline_snapshot, candidate_snapshot)
        else:
            _assert_attempt_three_trake_valid(
                baseline_snapshot,
                candidate_snapshot,
                workspace=workspace,
            )
    export_request = AicExportRequest(
        queries=[
            {
                "query_id": query_id,
                "type": frozen_query["type"],
                "snapshot_id": frozen_query["snapshot_id"],
                "source": frozen_query["source"],
                "source_sha256": frozen_query["source_sha256"],
                "answers": [
                    {
                        "video_id": row["video_id"],
                        "frame_id": row["frame_id"] or 0,
                        "frame_ids": [int(value) for value in row["frame_ids"]],
                        "answer_text": frozen_query["answer"]
                        if frozen_query["type"] == "qa"
                        else "",
                        "picked_frame": bool(row["slot"].get("pickedFrame")),
                        "picked_frame_ids": [
                            int(value) for value in (row["slot"].get("pickedFrameIds") or [])
                        ],
                    }
                    for row in frozen_query["rows"]
                ],
            }
            for query_id, frozen_query in frozen_selection.items()
        ],
        manifest_path=request.manifest_path
        or str(workspace.config_snapshot.get("official_manifest", "")),
        require_complete=mode == "final",
        debug_export=mode == "test",
        test_package=mode == "test",
        label=f"{mode}_ws_{workspace_id[-8:]}",
        submission_frame_policy=workspace.submission_frame_policy,
    )
    binding_status = workspace_manifest.status(workspace)
    binding = binding_status["binding"]
    if mode == "final" and not binding_status["coverage_ok"]:
        raise HTTPException(status_code=409, detail="; ".join(binding_status["errors"]))
    if binding_status["authority_valid"]:
        from backend.api.aic_routes import export_with_authority

        if request.manifest_path and Path(request.manifest_path).resolve() != Path(
            binding["manifest_path"]
        ):
            raise HTTPException(
                status_code=422, detail="pack manifest differs from workspace binding"
            )
        export_request.manifest_path = binding["manifest_path"]
        result = export_with_authority(
            export_request,
            authority=official.OfficialConfig(
                Path(binding["manifest_path"]),
                binding["expected_query_count"],
                binding["manifest_sha256"],
            ),
            btc_query_files="",
            manifest_filenames={
                qid: Path(spec["source_filename"]).with_suffix(".csv").name
                for qid, spec in workspace_manifest.read_manifest(
                    Path(binding["manifest_path"]),
                    binding["manifest_sha256"],
                    binding["expected_query_count"],
                ).items()
                if spec.get("source_filename")
            }
            or None,
        )
    else:
        result = aic_export(export_request)

    # Portable local sidecar pins the same authority as this workspace/freeze.
    from backend.aic.atomic_io import atomic_write_text

    manifest_file = Path(result.out_dir) / "export_manifest.json"
    export_meta = json.loads(manifest_file.read_text(encoding="utf-8"))
    export_meta["workspace_manifest_authority"] = binding_status
    with atomic_write_text(manifest_file, newline="\n") as handle:
        json.dump(export_meta, handle, ensure_ascii=False, indent=2)
        handle.write("\n")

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

    if request.attempt is not None and packed_result["upload_ready"]:
        numbered_zip = Path(result.zip_path).with_name(_ATTEMPT_FILENAMES[request.attempt])
        Path(result.zip_path).rename(numbered_zip)
        packed_result["zip_path"] = str(numbered_zip)
        manifest_file = Path(result.out_dir) / "export_manifest.json"
        export_meta = json.loads(manifest_file.read_text(encoding="utf-8"))
        export_meta.update(
            attempt=request.attempt,
            zip_path=str(numbered_zip),
        )
        from backend.aic.atomic_io import atomic_write_text

        with atomic_write_text(manifest_file, newline="\n") as handle:
            json.dump(export_meta, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        per_query_hashes = {
            query_id: _json_digest(value) for query_id, value in candidate_snapshot.items()
        }
        attempt_record = {
            "attempt": request.attempt,
            "created_at": _now(),
            "zip_path": str(numbered_zip),
            "zip_sha256": result.zip_sha256,
            "workspace_revision": freeze["revision"],
            "candidate_digest": _json_digest(candidate_snapshot),
            "frame_policy": workspace.submission_frame_policy,
            "per_query_hashes": per_query_hashes,
            "candidate_snapshot": candidate_snapshot,
            "changed_from_attempt_1": attempt_diff,
        }
        attempt_manifest = (
            Path(result.out_dir) / f"submission_attempt_{request.attempt:02d}_manifest.json"
        )
        with atomic_write_text(attempt_manifest, newline="\n") as handle:
            json.dump(attempt_record, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        attempt_record["attempt_manifest"] = str(attempt_manifest)
        if request.attempt in {2, 3}:
            diff_path = (
                Path(result.out_dir)
                / f"submission_attempt_{request.attempt:02d}_diff_manifest.json"
            )
            with atomic_write_text(diff_path, newline="\n") as handle:
                json.dump(
                    {
                        "against_attempt": 1,
                        "attempt": request.attempt,
                        "changed": attempt_diff,
                    },
                    handle,
                    ensure_ascii=False,
                    indent=2,
                )
                handle.write("\n")
            attempt_record["diff_manifest"] = str(diff_path)
        workspace.submission_attempts.append(attempt_record)

    workspace.submission = {
        "packed_at": _now(),
        "reviewed_sha256": freeze["reviewed_sha256"],
        "debug_export": mode == "test",
        "package_mode": mode,
        "attempt": request.attempt,
        "frame_policy": workspace.submission_frame_policy,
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
