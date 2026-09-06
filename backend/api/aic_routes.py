"""HTTP surface for the AIC competition engine — the missing wire (T1).

``grep -rn "aic" backend/api/`` used to return nothing: the pipeline that scores
0.5240 was reachable only from the CLI, so no human could steer it. These routes
close that gap. They are a **thin** layer: every retrieval decision lives in
``backend/aic/service.py`` and every submission byte is produced by the existing
``backend/aic/submission.py`` adapter, so the UI cannot invent a second format
or a second ranking.

Mounted by ``backend/aic_app.py`` under ``/api/aic``. That app deliberately does
*not* start the generic W1–W4 stack — no SQLite, no FAISS, no OpenCLIP W1
model — because the operator machine should hold the two AIC towers and nothing
else.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, Response

from backend.aic import frames as frame_probe
from backend.aic import official, provenance
from backend.aic.deployment import DeploymentAuthorityError, effective_deployment
from backend.aic.fusion import diversify_by_shot
from backend.aic.keyframes import (
    VIDEO_ID_RE,
    btc_keyframe_path,
    keyframe_file,
    keyframe_url,
)
from backend.aic.provenance import DECODE_LEDGER, FRAME_DECODED, FRAME_MAPPED
from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer
from backend.aic.service import (
    AicSearchService,
    TranslationUnavailable,
    configured_default_arms,
    configured_media_info_dir,
    official_corpus_dir,
)
from backend.aic.snapshot import matches_identity, snapshot_id
from backend.aic.submission import (
    export_answers_aic_official,
    export_answers_aic_ranked_csv,
    official_filename,
)
from backend.api.aic_models import (
    AicArmStatus,
    AicConfigResponse,
    AicExportRequest,
    AicExportResponse,
    AicResultItem,
    AicSearchRequest,
    AicSearchResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()

#: Every export lands in a fresh directory under this root. Never client-supplied.
EXPORT_ROOT = Path(os.environ.get("AIC_EXPORT_ROOT", "").strip() or "runs")

#: Re-apply one-frame-per-shot to the fused list. On by default — this is the
#: measured configuration, and the CLI reaches it with ``aic_fuse --diversify``.
#: ``AIC_DIVERSIFY=0`` is the "run last week's bytes" escape hatch.
DIVERSIFY_ENV = "AIC_DIVERSIFY"

#: How deep centring suggestions are offered. 5 by default, from the 20/8
#: measurement: of the 163 rows the CLI's rewrite mode moved, 1 was at rank 1
#: and 13 were in the top 10, while all 19 duplicate-slot collisions it caused
#: had to be resolved by hand. ``AIC_CENTER_MAX_RANK=0`` turns them off.
CENTER_MAX_RANK_ENV = "AIC_CENTER_MAX_RANK"
DEFAULT_CENTER_MAX_RANK = 5

_FALSE = ("0", "false", "no", "off")


def diversify_enabled() -> bool:
    """Whether ``/search`` diversifies across shots. Read per request (R6-08)."""
    return os.environ.get(DIVERSIFY_ENV, "").strip().lower() not in _FALSE


def center_max_rank() -> int:
    """Deepest rank offered a centring suggestion; 0 disables them entirely.

    An unparseable value falls back to the default rather than raising: this is
    read on every search, and a typo in a shell profile must not be able to take
    the operator's search path down mid-round.
    """
    raw = os.environ.get(CENTER_MAX_RANK_ENV, "").strip()
    if not raw:
        return DEFAULT_CENTER_MAX_RANK
    try:
        return max(0, int(raw))
    except ValueError:
        return DEFAULT_CENTER_MAX_RANK


_service: AicSearchService | None = None
#: The heavy routes run in the threadpool (see below), so two first-requests can
#: reach this at once and build two services — two copies of an 817 MB corpus.
_service_lock = threading.Lock()


def get_service() -> AicSearchService:
    """Process-wide service holding the hot towers and corpora."""
    try:
        effective_deployment()
    except (DeploymentAuthorityError, ValueError) as exc:
        raise RuntimeError(f"deployment authority is invalid; Search is disabled: {exc}") from exc
    global _service
    if _service is None:
        with _service_lock:
            if _service is None:
                _service = AicSearchService(
                    arms=configured_default_arms(),
                    media_dir=configured_media_info_dir(),
                    ocr_artifact_path=os.environ.get("AIC_OCR_ARTIFACT", "").strip()
                    or "runs/ocr/ocr_keyframes.jsonl",
                    ocr_meta_path=os.environ.get("AIC_OCR_META", "").strip()
                    or "runs/ocr/ocr_meta.json",
                )
    return _service


def set_service(service: AicSearchService | None) -> None:
    """Install a service instance (startup wiring and tests)."""
    global _service
    _service = service


@router.get("/health")
def aic_health() -> dict:
    """Service plus official-corpus health; not full contest readiness."""
    from backend.aic.corpus_health import official_corpus_health

    corpus = official_corpus_health()
    return {
        "success": corpus["status"] == "READY",
        "service": "aic-operator",
        "version": "1.0",
        "official_corpus": corpus,
        "OFFICIAL_CORPUS": corpus["status"],
    }


@router.get("/preflight")
def aic_preflight() -> dict:
    """Full deployment, asset, tool, storage and offline contest readiness."""

    from backend.aic.preflight import contest_preflight

    return contest_preflight()


@router.get("/status")
async def aic_status() -> dict:
    """What is loaded right now, plus any arm that failed to warm up."""
    return {"success": True, "data": get_service().status()}


@router.get("/config", response_model=AicConfigResponse)
async def aic_config() -> AicConfigResponse:
    """The official-manifest identity ``/export`` currently gates on (R5-02).

    Async and touches nothing but module-level constants set once at import
    (``backend.aic.official.load_official_config``) — no ``get_service()``, no
    file read — so it answers even while a search or an export is mid-flight.

    Before this the frontend's manifest-path border hint duplicated the
    server's value as a compiled-in constant. Pointing ``AIC_OFFICIAL_MANIFEST``
    at a different file on competition day — the documented way to do exactly
    that — changed what the server accepted without changing what the UI
    showed as "correct", which is the one moment an operator most needs the
    two to agree.
    """
    # Imported here rather than at module scope: aic_workspace_routes imports
    # this module for OFFICIAL_MANIFEST, and a top-level import would close the
    # cycle. Both functions read constants only, so the call is still cheap
    # enough to keep this route answerable mid-export.
    from backend.api.aic_workspace_routes import retrieval_profile, round_policy

    return AicConfigResponse(
        official_manifest=OFFICIAL_MANIFEST.as_posix(),
        expected_queries=EXPECTED_QUERY_COUNT,
        official_manifest_sha256_pin=OFFICIAL_MANIFEST_SHA256_PIN or "",
        round_policy=round_policy(),
        retrieval_profile=retrieval_profile(),
    )


@router.post("/warmup")
def aic_warmup(arms: list[str] | None = None) -> dict:
    """Force visual towers/corpora and OCR to load before the first query.

    Plain ``def``, so Starlette runs it in the threadpool. As ``async def`` this
    held the event loop for the whole ~30 s so400m load, during which
    ``/health`` and ``/status`` — the two things a UI polls to find out whether
    the API is alive — could not be answered at all (R3-08).
    """
    started = time.perf_counter()
    errors = get_service().warmup(arms)
    return {
        "success": not errors,
        "data": {
            "errors": errors,
            "elapsed_ms": int((time.perf_counter() - started) * 1000),
            "status": get_service().status(),
        },
    }


def _result_item(
    service: AicSearchService,
    corpus_dir: str | None,
    media,
    *,
    rank: int,
    video_id: str,
    frame_ids: list[int],
    score: float,
    arms: list[str],
    arm_ranks: dict[str, int],
    center_to: int | None = None,
    ocr_evidence: dict | None = None,
) -> AicResultItem:
    """One review row: the slot plus the metadata an operator needs to judge it.

    ``frame_ids`` carries the whole answer — one frame for KIS/Q&A, the event
    tuple for TRAKE — and the row/media lookup anchors on the first of them.
    """
    head = frame_ids[0]
    row = service.frame_row(corpus_dir, video_id, head) if corpus_dir else None
    info = media.get(video_id)
    youtube_url = ""
    if info and info.watch_url and row is not None:
        sep = "&" if "?" in info.watch_url else "?"
        youtube_url = f"{info.watch_url}{sep}t={int(row.pts_time)}s"
    keyframe_path = btc_keyframe_path(video_id, row.n) if row else ""
    center_row = (
        service.frame_row(corpus_dir, video_id, center_to)
        if center_to is not None and corpus_dir
        else None
    )
    # Availability is per *image*, not per video directory. The old check was
    # `(data/keyframes/<video_id>).exists()`, which is true for a partial
    # download and told the panel to promise a picture it could not show.
    image_url = keyframe_url(video_id, row.n if row else None)
    return AicResultItem(
        rank=rank,
        video_id=video_id,
        frame_id=head,
        frame_ids=list(frame_ids),
        score=round(score, 6),
        arms=arms,
        arm_ranks=arm_ranks,
        n=row.n if row else None,
        pts_time=round(row.pts_time, 3) if row else None,
        shot_id=row.shot_id if row else None,
        title=info.title if info else "",
        youtube_url=youtube_url,
        thumbnail_url=info.thumbnail_url if info else "",
        keyframe_path=keyframe_path,
        keyframe_url=image_url,
        keyframe_available=bool(image_url),
        # A suggestion whose frame is not in this corpus is not a suggestion —
        # it is a frame the provenance gate would refuse. Dropped, not shown.
        center_suggested_frame_id=center_to if center_row else None,
        center_suggested_n=center_row.n if center_row else None,
        center_suggested_pts_time=round(center_row.pts_time, 3) if center_row else None,
        center_suggested_keyframe_url=keyframe_url(video_id, center_row.n) if center_row else "",
        center_suggested_keyframe_path=(
            btc_keyframe_path(video_id, center_row.n) if center_row else ""
        ),
        ocr_evidence=ocr_evidence,
    )


def _trake_search(service: AicSearchService, request: AicSearchRequest) -> AicSearchResponse:
    """TRAKE branch of ``/search``: ranked event tuples, same response shape.

    ``request.arms`` carries a **fusion profile** — the three arms a KIS/Q&A
    ranking is fused from. TRAKE has no fusion: it runs exactly one tower, and
    which one is a measured choice (``DEFAULT_TRAKE_ARM`` = arm2, mean Final
    0.0448 → 0.0656 on the 25 real TRAKE queries, no regression on any narrow
    GT variant). Reading ``arms[0]`` out of that list therefore did not select a
    tower — it took whichever happened to be first in insertion order, which is
    arm1, the one the measurement rejected. Every TRAKE query in a round went
    through the losing tower without a word on screen.

    So a list is only an instruction when it names exactly one arm. Anything
    else is a fusion profile that does not apply here, and the measured default
    stands — with a warning, because "the arms you asked for are not the arm
    that ran" must not be silent.
    """
    requested = [name for name in (request.arms or []) if name]
    picked = requested[0] if len(requested) == 1 else None
    try:
        outcome = service.trake_search(
            events=request.events,
            events_vi=request.events_vi,
            events_en=request.events_en,
            arm_name=picked,
            query_id=request.query_id,
            allow_nmt=request.allow_nmt,
            prior_weight=request.trake_prior_weight,
            fusion=request.trake_fusion,
        )
    except (ValueError, TranslationUnavailable) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    profile_note: list[str] = []
    if len(requested) > 1 and outcome.arm not in requested[:1]:
        profile_note.append(
            f"TRAKE runs one tower, not a fusion: ran {outcome.arm} "
            f"(the measured TRAKE arm) rather than the {len(requested)}-arm profile "
            f"{', '.join(requested)}"
        )

    media = service.media()
    results = [
        _result_item(
            service,
            outcome.corpus_dir,
            media,
            rank=rank,
            video_id=answer.video_id,
            frame_ids=list(answer.frame_ids),
            score=0.0,
            arms=[outcome.arm],
            arm_ranks={outcome.arm: rank - 1},
        )
        for rank, answer in enumerate(outcome.answers[: request.top], start=1)
    ]
    arm = service.arms[outcome.arm]
    search_v2 = None
    if request.experimental_search_v2:
        semantic_source = request.semantic_source
        search_v2 = service.search_v2_sidecar(
            query_id=outcome.query_id,
            query_type="trake",
            source_text=(
                semantic_source.text if semantic_source is not None else request.query_vi or ""
            ),
            source_text_sha256=(
                semantic_source.text_sha256 if semantic_source is not None else None
            ),
        )
    return AicSearchResponse(
        query_id=outcome.query_id,
        query_type="trake",
        snapshot_id=snapshot_id(
            query_id=outcome.query_id,
            query_type="trake",
            query_vi="\n".join(outcome.events),
            query_en="\n".join(outcome.vector_events)
            if outcome.vector_lang in ("en", "generic")
            else "",
            arms=[outcome.arm],
            top=request.top,
        ),
        query_vi="\n".join(outcome.events),
        query_en=(
            "\n".join(outcome.vector_events) if outcome.vector_lang in ("en", "generic") else ""
        ),
        translation_source=outcome.translation_source,
        k=request.k,
        top=request.top,
        # TRAKE runs on one arm by design (stage 1 picks a single video); it is
        # not a two-of-three fusion, so it is not "degraded".
        degraded=not results,
        elapsed_ms=int(outcome.elapsed_s * 1000),
        arms=[
            AicArmStatus(
                name=outcome.arm,
                label=arm.label or outcome.arm,
                ok=bool(results),
                slots=len(outcome.answers),
                elapsed_ms=int(outcome.elapsed_s * 1000),
                vector_lang=outcome.vector_lang,
                chunking="off",
            )
        ],
        results=results,
        warnings=profile_note + list(outcome.warnings),
        search_v2=search_v2,
    )


@router.post("/search", response_model=AicSearchResponse)
def aic_search(request: AicSearchRequest) -> AicSearchResponse:
    """Run the requested arms and return the fused top-``top`` with provenance.

    Plain ``def`` on purpose: retrieval is seconds of synchronous NumPy and
    torch, and on the event loop it blocked every other route for its whole
    duration. ``AicSearchService`` is built for this — loads are serialized
    behind its own lock and each tower has one around ``encode``.
    """
    service = get_service()
    if request.query_type == "trake":
        return _trake_search(service, request)
    if not request.query_vi.strip() and not request.query_en.strip():
        raise HTTPException(status_code=422, detail="give query_vi and/or query_en")

    try:
        outcome = service.search(
            query_vi=request.query_vi,
            query_en=request.query_en,
            arm_names=request.arms or None,
            k=request.k,
            top=request.top,
            query_id=request.query_id,
            chunking_override=request.chunking,
            chunking_profile=request.chunking_profile,
            allow_nmt=request.allow_nmt,
            max_slots_per_video=request.max_slots_per_video,
            enable_ocr=request.experimental_ocr,
            query_type=request.query_type,
            enable_search_v2=request.experimental_search_v2,
            semantic_source_text=(
                request.semantic_source.text if request.semantic_source is not None else None
            ),
            semantic_source_sha256=(
                request.semantic_source.text_sha256 if request.semantic_source is not None else None
            ),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    # Decorate each fused slot with the review metadata the operator needs.
    # Arm 1 searches the CLIP corpus and arms 2-3 the so400m corpus, but both
    # are row-aligned to the same BTC keyframe table, so either resolves
    # (video_id, frame_id) identically; prefer whichever arm actually ran.
    corpus_dir = next(
        (service.arms[a].corpus_dir for a in outcome.arms_ok if a in service.arms),
        None,
    )
    media = service.media()

    # H3, re-applied after fusion. Each arm's own 100 slots are already
    # one-frame-per-shot, but RRF merges on (video_id, frame_id) and slices —
    # and that slice carries no such guarantee, so the invariant each arm paid
    # for is dropped at the last step. Measured on runs/r1_final_rehearsal:
    # arm2 and arm3 spend 100 distinct shots on 100 slots with 0 wasted, while
    # their fusion wastes a median of 4 and as many as 31, and puts up to 51 of
    # 100 slots on one video. The CLI buys this back with `aic_fuse --diversify`;
    # without this line the UI was the only path that did not.
    #
    # Off-switch rather than opt-in: this is the measured configuration now, and
    # `AIC_DIVERSIFY=0` is the "run last week's bytes" escape hatch, not the
    # default. The profile published at /api/aic/config says which one is on.
    shot_corpus = official_corpus_dir()
    fused = outcome.fused
    if diversify_enabled():
        try:
            fused = diversify_by_shot(fused, service.shot_map(shot_corpus))
        except (OSError, ValueError) as exc:
            # A missing or stale rows.jsonl must not take the search down; the
            # un-diversified order is still a valid ranking, and saying so is
            # better than a 500 on a submission night.
            outcome.warnings.append(f"shot diversity unavailable ({exc}) — fused order is raw RRF")

    # Centring suggestions for the band where a slot is worth paying for. TRAKE
    # is excluded by construction (it returns above) and Q&A/KIS share the rule.
    centers: dict[tuple[str, int], int] = {}
    max_rank = center_max_rank()
    if max_rank > 0:
        try:
            centers = service.shot_centers(shot_corpus)
        except (OSError, ValueError) as exc:
            outcome.warnings.append(f"centring suggestions unavailable ({exc})")

    results: list[AicResultItem] = []
    for rank, item in enumerate(fused, start=1):
        # Fusion keys on the string frame id; KIS/Q&A always produce a single
        # integer. A comma-joined tuple cannot reach here (TRAKE returns above),
        # and coercing one would mangle it, so refuse instead.
        frames = [part for part in str(item.frame_id).split(",") if part]
        try:
            frame_ids = [int(part) for part in frames]
        except ValueError:
            raise HTTPException(
                status_code=500, detail=f"non-integer frame id {item.frame_id!r}"
            ) from None
        if len(frame_ids) != 1:
            raise HTTPException(
                status_code=500,
                detail=f"{request.query_type} slot has {len(frame_ids)} frames: {item.frame_id!r}",
            )
        results.append(
            _result_item(
                service,
                corpus_dir,
                media,
                rank=rank,
                video_id=item.video_id,
                frame_ids=frame_ids,
                score=item.score,
                arms=list(item.arms),
                arm_ranks={name: rank0 for name, rank0 in item.arm_ranks},
                center_to=(
                    centers.get((item.video_id, frame_ids[0])) if rank <= max_rank else None
                ),
                ocr_evidence=outcome.ocr_evidence.get((item.video_id, frame_ids[0])),
            )
        )

    return AicSearchResponse(
        query_id=outcome.query_id,
        query_type=request.query_type,
        snapshot_id=snapshot_id(
            query_id=outcome.query_id,
            query_type=request.query_type,
            query_vi=outcome.query_vi,
            query_en=outcome.query_en,
            arms=[arm.name for arm in outcome.arms],
            k=outcome.k,
            top=outcome.top,
            chunking=";".join(
                part
                for part in (
                    request.chunking or request.chunking_profile or "",
                    (
                        f"max_slots_per_video={request.max_slots_per_video}"
                        if request.max_slots_per_video is not None
                        else ""
                    ),
                )
                if part
            ),
            ocr_provenance=outcome.ocr_provenance,
        ),
        query_vi=outcome.query_vi,
        query_en=outcome.query_en,
        translation_source=outcome.translation_source,
        k=outcome.k,
        top=outcome.top,
        degraded=outcome.degraded,
        elapsed_ms=int(outcome.elapsed_s * 1000),
        arms=[
            AicArmStatus(
                name=arm.name,
                label=arm.label,
                ok=arm.ok,
                slots=len(arm.slots),
                elapsed_ms=int(arm.elapsed_s * 1000),
                vector_lang=arm.vector_lang,
                chunking=arm.chunking,
                error=arm.error,
                warnings=arm.warnings,
            )
            for arm in outcome.arms
        ],
        results=results,
        warnings=outcome.warnings,
        ocr_provenance=outcome.ocr_provenance,
        search_v2=outcome.search_v2,
        search_v2_phase3=outcome.search_v2_phase3,
    )


@router.get("/frame/{video_id}/{frame_idx}")
def aic_frame(
    video_id: str,
    frame_idx: int,
    neighbors: int = Query(4, ge=0, le=25),
    corpus_dir: str | None = None,
) -> dict:
    """Target frame + its temporal neighbours + the video's review metadata."""
    service = get_service()
    allowed = {arm.corpus_dir for arm in service.arms.values()}
    if corpus_dir is not None and corpus_dir not in allowed:
        # Only corpora this service is configured for. Without this the path is
        # an arbitrary-directory read triggered by a URL parameter.
        raise HTTPException(status_code=422, detail=f"corpus_dir must be one of {sorted(allowed)}")
    try:
        return {
            "success": True,
            "data": service.frame_context(
                video_id, frame_idx, neighbors=neighbors, corpus_dir=corpus_dir
            ),
        }
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/keyframe/{video_id}/{n}")
async def aic_keyframe(video_id: str, n: int) -> FileResponse:
    """The keyframe JPEG itself — the picture the operator actually judges.

    Plan32GB T1 asks for a screen of 100 image cells; until this route existed
    the API returned only the *name* of an image and the UI reviewed on
    metadata and a YouTube link. ``n`` is the map-keyframes ordinal, not the
    frame index, because that is what the filename is built from.

    ``video_id`` is a path segment taken from the URL, so it is checked against
    ``VIDEO_ID_RE`` and the resolved file is confirmed to sit under the keyframe
    root before anything is opened.
    """
    if not VIDEO_ID_RE.match(video_id):
        raise HTTPException(status_code=422, detail=f"video_id {video_id!r} is not a video id")
    if n < 1:
        raise HTTPException(status_code=422, detail="keyframe ordinal n starts at 1")
    path = keyframe_file(video_id, n)
    if path is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"no keyframe image for {video_id} n={n}: expected "
                f"{btc_keyframe_path(video_id, n)} under data/keyframes"
            ),
        )
    return FileResponse(
        path,
        media_type="image/jpeg",
        # A keyframe never changes once extracted, and the review screen fetches
        # a hundred of them per query.
        headers={"Cache-Control": "public, max-age=604800, immutable"},
    )


@router.get("/mapped-preview/{video_id}")
def aic_mapped_preview(
    video_id: str,
    timestamp: float | None = Query(None, ge=0),
    keyframe_n: int | None = Query(None, ge=1),
    frame_idx: int | None = Query(None, ge=0),
    neighbors: int = Query(2, ge=0, le=25),
) -> dict:
    """Preview and snap one human locator to an official mapped keyframe."""
    if not VIDEO_ID_RE.match(video_id):
        raise HTTPException(status_code=422, detail=f"video_id {video_id!r} is not a video id")
    try:
        data = get_service().mapped_frame_preview(
            video_id,
            timestamp=timestamp,
            keyframe_n=keyframe_n,
            frame_idx=frame_idx,
            neighbors=neighbors,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"success": True, "data": data}


@router.get("/filmstrip/{video_id}")
def aic_filmstrip(
    video_id: str,
    center: int = Query(..., ge=0, description="original-video frame index to centre on"),
    radius: float = Query(2.0, ge=0.0, le=15.0, description="seconds either side"),
    stride: int = Query(1, ge=1, le=50, description="frames between samples"),
    limit: int = Query(25, ge=1, le=80, description="max thumbnails, nearest-first"),
) -> dict:
    """Real frames decoded from the source video around ``center`` (A4).

    The panel above this one reviews *keyframes* — BTC's pre-extracted grid, a
    median 2.16 s apart. TRAKE's answer window is under 10 frames (0.40 s at
    25 fps), so on that grid the right moment is usually **between** two
    pictures and there is no way for a human to point at it. This route opens
    the video and hands back the frames themselves, each labelled with the
    ``frame_idx`` that would be submitted.

    Plain ``def``: decoding is seconds of blocking IO and CPU, and on the event
    loop it would freeze ``/status`` for the whole strip (the R3-08 lesson).

    Never raises for a missing video — ``available: false`` plus ``reason`` — so
    the operator sees *why* there are no frames instead of a red box that could
    equally mean the video was checked and had nothing.
    """
    if not VIDEO_ID_RE.match(video_id):
        raise HTTPException(status_code=422, detail=f"video_id {video_id!r} is not a video id")
    return {
        "success": True,
        "data": frame_probe.filmstrip(
            video_id, center_frame=center, radius_seconds=radius, stride=stride, limit=limit
        ),
    }


@router.get("/videoframe/{video_id}/{frame_idx}")
def aic_videoframe(video_id: str, frame_idx: int) -> Response:
    """The decoded JPEG for one exact ``frame_idx`` — the filmstrip's ``<img>``.

    Served from the cache the filmstrip filled; a miss decodes that one frame.
    Unlike ``/keyframe``, the bytes are produced on the fly, so this returns a
    ``Response`` rather than a ``FileResponse`` — there is no file. The
    ``immutable`` cache header still holds: frame N of a given video never
    changes.
    """
    if not VIDEO_ID_RE.match(video_id):
        raise HTTPException(status_code=422, detail=f"video_id {video_id!r} is not a video id")
    if frame_idx < 0:
        raise HTTPException(status_code=422, detail="frame_idx starts at 0")
    try:
        payload = frame_probe.frame_jpeg(video_id, frame_idx)
    except frame_probe.FrameProbeError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return Response(
        content=payload,
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=604800, immutable"},
    )


#: Manifests must live inside the repo. ``manifest_path`` arrives from the
#: client, and without this the endpoint is an arbitrary-file read: any JSONL on
#: the machine could be parsed and its contents reflected back through the
#: error/`missing_queries` fields. The operator UI only ever needs repo-relative
#: manifests, so the restriction costs nothing.
REPO_ROOT = Path(__file__).resolve().parents[2]

#: The *one* manifest a pack may be judged against and still be called
#: upload-ready, the number of queries it must contain, and (optionally) the
#: sha256 its bytes must match.
#:
#: R4-01: `manifest_path` is free text. Checking it is inside the repo, ends in
#: .jsonl and exists says nothing about *which* question set it holds, so
#: `coverage_ok` only ever proved "this pack covers the manifest you typed" — a
#: one-query pack against a one-query debug manifest was upload-ready. Coverage
#: needs a fixed ruler, not whichever ruler the caller brought.
#:
#: R5-05: path + count alone don't see *content* — a manifest overwritten in
#: place with different rows but the same line count would still pass. Setting
#: AIC_OFFICIAL_MANIFEST_SHA256 closes that; it is optional and unset by
#: default, so a deployment that never sets it sees no behaviour change.
#:
#: All three are read from the environment at import (via
#: ``backend.aic.official.load_official_config``, shared with the CLI packer)
#: so a competition day that ships a different file, count or pin is an
#: operator action recorded in the export artifact, not a code edit. None are
#: client-supplied. A malformed value raises ``RuntimeError`` with the
#: variable name and a valid example, rather than a bare traceback out of
#: ``int()`` (R5-03).
_official_config = official.load_official_config()
OFFICIAL_MANIFEST = _official_config.manifest_path
EXPECTED_QUERY_COUNT = _official_config.expected_queries
OFFICIAL_MANIFEST_SHA256_PIN = _official_config.sha256_pin

#: Alias kept for callers/tests that reach for the module's own hashing
#: helper by name (e.g. re-hashing a returned ``zip_path`` to confirm it
#: matches ``zip_sha256``). The implementation lives in ``backend.aic.official``
#: so the CLI packer can share it without importing this HTTP-only module.
_sha256 = official.sha256_file


def _official_manifest_path() -> Path:
    """``OFFICIAL_MANIFEST`` resolved the same way a request's path is."""
    path = OFFICIAL_MANIFEST
    return (path if path.is_absolute() else REPO_ROOT / path).resolve()


def _resolve_manifest(raw: str) -> Path:
    path = Path(raw)
    resolved = (path if path.is_absolute() else REPO_ROOT / path).resolve()
    try:
        resolved.relative_to(REPO_ROOT)
    except ValueError:
        raise HTTPException(
            status_code=422, detail="manifest_path must be inside the repository"
        ) from None
    if resolved.suffix.lower() != ".jsonl":
        raise HTTPException(status_code=422, detail="manifest_path must be a .jsonl file")
    if not resolved.exists():
        raise HTTPException(status_code=422, detail=f"manifest not found: {raw}")
    return resolved


def _load_manifest_types(path: Path) -> dict[str, dict]:
    """``query_id -> {"type", "n_events"}``, with the line number on a bad row."""
    from scripts.validate_submission import load_query_manifest

    try:
        return load_query_manifest(path)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


#: R5-04: a debug export's zip is otherwise byte-identical in shape to a real
#: one — same directory layout, same CSVs, same ``submission.zip`` name — and
#: only ``export_manifest.json`` inside it says so. That file does not travel
#: with the zip when someone copies it out of ``runs/`` to upload it, which is
#: the exact failure mode round 4's own reasoning ("a ZIP on disk outlives the
#: JSON that explained it") argues against — just not yet applied to its own
#: debug path. This prefix makes the *directory* say it.
#:
#: The zip's own name is no longer decided here: R6-01..R6-05 showed that
#: deriving it from ``debug_export`` left every other way of failing looking
#: like a valid submission, so it now follows the verdict — see
#: ``official.submission_zip_name`` and the rename in ``aic_export``.
_DEBUG_DIR_PREFIX = "ui_export_DEBUG_"
#: The zip is written under this name and renamed once the verdict exists —
#: see the rename in ``aic_export``. The names it can be renamed *to* live in
#: ``backend/aic/official.py`` so the CLI packer uses the same set.
_PENDING_ZIP_NAME = "submission_PENDING_VERDICT.zip"


def _new_export_dir(label: str, *, debug: bool = False) -> Path:
    """A directory no earlier export is using.

    The name used to be second-resolution with ``exist_ok=True``, so two exports
    in the same second shared a directory: the second overwrote the first's
    ``reviewed_ranked.csv`` and ``submission.zip``, and the ``zip_sha256``
    already returned for the first no longer matched the bytes at its
    ``zip_path`` (R10). Runbook §6 is "hash it, then upload *that* file" — a
    path whose contents can change underneath the hash breaks exactly that.
    """
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    suffix = "".join(c for c in label if c.isalnum() or c in "-_")[:32]
    prefix = _DEBUG_DIR_PREFIX if debug else "ui_export_"
    base = f"{prefix}{stamp}{('_' + suffix) if suffix else ''}"
    for attempt in range(10):
        candidate = EXPORT_ROOT / (base if attempt == 0 else f"{base}_{uuid4().hex[:8]}")
        try:
            candidate.mkdir(parents=True, exist_ok=False)
            return candidate
        except FileExistsError:
            continue
    raise HTTPException(status_code=500, detail=f"could not create a fresh export dir under {base}")


#: The corpus whose keyframes decide "mapped", same idea as OFFICIAL_MANIFEST.
#: Empty means "whichever corpus this service is already holding" — correct for
#: a single-corpus deployment and for tests, pinnable in production where two
#: arms could disagree about which keyframes exist.
OFFICIAL_CORPUS_DIR = os.environ.get("AIC_OFFICIAL_CORPUS", "").strip()

#: Directory of BTC's own ``query-<id>-<type>.txt`` files for tonight's round
#: (SoiMat_24Cau_Dem_21_8_2026.md §0, Lối B). When set, the export writes each
#: CSV under BTC's exact filename instead of guessing ``query-<N>-<type>.csv``
#: from ``query_id`` via ``official_filename`` — the guess cannot parse a
#: phase-prefixed 2026 id (``query-p1-5-kis``) at all and 422s the whole
#: export before a single CSV is written. Empty means "guess", which is still
#: correct for a plain-numbered id (2025's shape, or a debug manifest).
BTC_QUERY_FILES_DIR = os.environ.get("AIC_BTC_QUERY_FILES", "").strip()


def _frame_provenance_verdict(
    service: AicSearchService,
    query_answers: dict[str, list],
    attested: set[tuple[str, int]],
) -> dict:
    """Classify every frame about to be packed: mapped / decoded / synthetic.

    F-PROV-001. ``upload_ready`` used to be the AND of a *format* validator, a
    coverage count and a manifest identity — none of which look at what a
    ``frame_id`` refers to. The official ZIP validator's entire frame check is
    "parses as a non-negative integer", so a 100-query pack carrying an
    interpolated ``--density`` id came back ``upload_ready: true`` while the
    repo's own ``--mapped-only`` gate rejected the very same rows. The gate
    existed; nothing on the path to a green light ran it.

    Runs over ``query_answers`` — the exact typed rows
    ``export_answers_aic_official`` is about to write — rather than re-reading
    the CSV, so the verdict cannot be about a different input than the pack.
    Membership comes from the corpus the service already holds in memory, so
    this costs no disk read.
    """
    corpus_dir = OFFICIAL_CORPUS_DIR or service.default_corpus_dir()
    errors: list[dict] = []
    counts = {"mapped": 0, "decoded": 0, "synthetic": 0}
    try:
        corpus = service.corpus(corpus_dir)
        mapped, ranges = provenance.corpus_membership(corpus)
        videos = {video_id for video_id, _ in mapped}
    except Exception as exc:  # noqa: BLE001 - any corpus failure is fail-closed
        # Not "skip the check": an unverifiable pack is not a verified one.
        return {
            "valid": False,
            "corpus_dir": corpus_dir,
            "counts": counts,
            "errors": [{"field": "corpus", "message": f"provenance corpus unavailable: {exc}"}],
        }

    for query_id, answers in query_answers.items():
        for rank, answer in enumerate(answers, start=1):
            frame_ids = list(getattr(answer, "frame_ids", ()) or [answer.frame_id])
            if answer.video_id not in videos:
                errors.append(
                    {
                        "field": "video_id",
                        "message": f"{query_id} rank {rank}: unknown video_id {answer.video_id}",
                    }
                )
                continue
            for frame_id in frame_ids:
                kind, detail = provenance.classify_frame(
                    answer.video_id,
                    frame_id,
                    mapped=mapped,
                    ranges=ranges,
                    decoded=attested,
                )
                counts[kind] += 1
                if kind in (FRAME_MAPPED, FRAME_DECODED):
                    continue
                errors.append(
                    {
                        "field": "frame_id",
                        "message": (
                            f"{query_id} rank {rank}: {answer.video_id}:{frame_id} is not a "
                            f"mapped keyframe frame_id{detail}"
                        ),
                    }
                )
    return {
        "valid": not errors,
        "corpus_dir": corpus_dir,
        "counts": counts,
        # Bounded: a density pack fails on all 10,000 rows and the operator only
        # needs to see that it failed and on what.
        "errors": errors[:20],
        "error_count": len(errors),
    }


@router.post("/export", response_model=AicExportResponse)
def aic_export(request: AicExportRequest) -> AicExportResponse:
    return export_with_authority(request)


def export_with_authority(
    request: AicExportRequest,
    *,
    authority: official.OfficialConfig | None = None,
    btc_query_files: str | None = None,
    manifest_filenames: dict[str, str] | None = None,
) -> AicExportResponse:
    """Reviewed UI order → internal ranked CSV → official ZIP → validator.

    The UI never builds submission bytes itself. It hands over an ordered list;
    this route runs the same ``export_answers_aic_official`` + official
    validator the CLI runs, then applies the coverage gate the validator lacks.
    """
    official_manifest = authority.manifest_path if authority else _official_manifest_path()
    expected_query_count = authority.expected_queries if authority else EXPECTED_QUERY_COUNT
    official_sha256_pin = authority.sha256_pin if authority else OFFICIAL_MANIFEST_SHA256_PIN
    query_files_dir = BTC_QUERY_FILES_DIR if btc_query_files is None else btc_query_files
    # Import here: validate_submission lives in scripts/ and pulls the corpus
    # module, which is pointless work for every other route.
    import sys

    repo_root = Path(__file__).resolve().parents[2]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))
    from scripts.validate_submission import (
        load_btc_query_files,
        load_query_manifest,
        validate_aic_ranked_csv,
        validate_official_submission,
    )

    # Everything that can reject the request runs *before* the first mkdir. An
    # export that is going to 422 must leave no directory, no CSV and no zip
    # behind: a half-written runs/ui_export_* is exactly the kind of artifact
    # someone uploads at 2 a.m. because it looked like the newest one.
    manifest_path = _resolve_manifest(request.manifest_path) if request.manifest_path else None
    if request.test_package and (not request.debug_export or request.require_complete):
        raise HTTPException(
            status_code=422,
            detail="test_package requires debug_export=true and require_complete=false",
        )
    if request.require_complete and manifest_path is None:
        # R3-01: the coverage gate is computed against the manifest, so with no
        # manifest `missing` is empty for arithmetic reasons and `coverage_ok`
        # comes out true for a one-query pack. Clearing the manifest box in the
        # UI therefore *silently disabled the gate whose checkbox was still
        # ticked* — a one-of-100 ZIP came back upload_ready. A coverage promise
        # with nothing to check against is not a weaker promise, it is a false
        # one, so it is refused instead.
        raise HTTPException(
            status_code=422,
            detail=(
                "require_complete=true needs a manifest_path: coverage is measured against "
                "the manifest, and without one every pack trivially covers everything. "
                # R6-06: this used to advise debug_export=true, which the guard
                # above does not read — an operator who followed the instruction
                # got the identical 422 back and had no way to tell that the
                # advice, not their input, was wrong. The two remedies below are
                # the ones that actually clear this guard. debug_export is
                # deliberately not made a bypass: require_complete=true is a
                # request to *prove* coverage, and no manifest means no proof is
                # possible, so the honest answer is to give one or stop asking.
                "Give the official manifest, or set require_complete=false (a pack "
                "exported that way can never be upload-ready)."
            ),
        )
    manifest_specs: dict[str, dict] = {}
    manifest_sha = ""
    if manifest_path is not None:
        manifest_specs = _load_manifest_types(manifest_path)
        manifest_sha = official.sha256_file(manifest_path)

    # R4-01: is this the ruler we are supposed to be measured by?
    #
    # `coverage_ok` answers "does the pack cover the manifest", which is a
    # different question from "is that the competition's manifest". Case B of
    # the round-4 review: a one-query pack against a one-query debug manifest
    # satisfied the first question completely and came back upload_ready, and
    # case D showed `require_complete` did not enter into it — the gate only
    # ever asked whether anything was *missing*, and nothing was.
    #
    # Three independent signals via ``official.is_official_manifest`` (R5-05
    # added the third): the file must be the configured official manifest (a
    # copy under another name is not it), it must hold the expected number of
    # queries (a truncated official file is not it either), and — only when
    # AIC_OFFICIAL_MANIFEST_SHA256 is configured — its bytes must match that
    # pin (an official-looking file overwritten in place with the same query
    # count is not it). An absent manifest fails on the first check, which is
    # correct — an unmeasured pack is not an official one.
    manifest_is_official = official.is_official_manifest(
        manifest_path,
        len(manifest_specs),
        official_path=official_manifest.resolve(),
        expected_queries=expected_query_count,
        sha256_pin=official_sha256_pin,
        manifest_sha256=manifest_sha,
    )
    if not manifest_is_official and not request.debug_export:
        # Refused rather than exported-with-a-caveat. A ZIP on disk outlives the
        # JSON that explained it, and "the one in the newest folder" is how a
        # wrong file gets uploaded at 2 a.m.
        raise HTTPException(
            status_code=422,
            detail=(
                f"this pack is not being judged against the official manifest "
                f"({official_manifest.as_posix()}, {expected_query_count} queries): "
                f"got {manifest_path.as_posix() if manifest_path else '<none>'} with "
                f"{len(manifest_specs)} queries. Coverage against a smaller manifest is "
                f"not coverage — a one-query pack covers a one-query manifest completely. "
                f"Point at the official manifest, or set debug_export=true to export a "
                f"deliberate debug pack (which can never be upload-ready)."
            ),
        )

    query_answers: dict[str, list] = {}
    query_types: dict[str, str] = {}
    for entry in request.queries:
        if not entry.answers:
            raise HTTPException(status_code=422, detail=f"{entry.query_id}: no answers to export")
        if entry.query_id in query_answers:
            # Two takes on one query. Keeping the last silently would drop a
            # reviewed list without telling anyone which one survived.
            raise HTTPException(
                status_code=422,
                detail=f"{entry.query_id} appears twice in this export — one entry per query",
            )
        # R01: the ranking must have been produced by a search for *this* query.
        if not matches_identity(entry.snapshot_id, entry.query_id, entry.type):
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{entry.query_id}: snapshot_id {entry.snapshot_id!r} was not issued for "
                    f"({entry.query_id}, {entry.type}) — re-run Search for this query before "
                    f"exporting. Exporting one query's reviewed order under another query's "
                    f"id scores zero on both."
                ),
            )
        spec = manifest_specs.get(entry.query_id)
        declared = spec["type"] if spec else None
        if declared is not None and declared.lower() != entry.type:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{entry.query_id}: manifest says type {declared!r} but the export "
                    f"declares {entry.type!r} — the filename and the scoring task would disagree"
                ),
            )
        query_types[entry.query_id] = entry.type
        if entry.type == "qa":
            query_answers[entry.query_id] = [
                QAAnswer(a.video_id, a.frame_id, a.answer_text) for a in entry.answers
            ]
        elif entry.type == "trake":
            n_events = spec.get("n_events") if spec else None
            widths = {len(a.frames) for a in entry.answers}
            if n_events is not None and widths != {int(n_events)}:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"{entry.query_id}: TRAKE rows have {sorted(widths)} frame(s) but the "
                        f"manifest requires exactly {n_events} — a wrong-cardinality row is "
                        f"scored 0 for the whole query"
                    ),
                )
            query_answers[entry.query_id] = [
                TrakeAnswer(a.video_id, tuple(a.frames)) for a in entry.answers
            ]
        else:
            query_answers[entry.query_id] = [
                KISAnswer(a.video_id, a.frame_id) for a in entry.answers
            ]

        # F3: two ranks answering with the same (video_id, frame_id) spend two of
        # this query's 100 guesses on one identity, and BTC only ever sees the
        # first. Nothing in retrieval produces that — ``aic_center_in_shot``
        # does, by mapping each row to a safer frame independently, and the
        # Round 1 rehearsal packed 44 of them. Refused rather than warned:
        # there is no reading of a duplicate slot under which submitting it
        # beats resolving it, and the operator's only previous signal was
        # counting WARN lines in a validator run that happens after the pack.
        #
        # KIS/Q&A only. A TRAKE answer's identity is its whole event tuple, and
        # centring never touches a TRAKE row, so the collision this gate exists
        # for cannot arise there.
        if entry.type != "trake":
            slots: dict[tuple[str, int], int] = {}
            for position, answer in enumerate(entry.answers, start=1):
                key = (answer.video_id, answer.frame_id)
                if key in slots:
                    raise HTTPException(
                        status_code=422,
                        detail=(
                            f"{entry.query_id}: ranks {slots[key]} and {position} both answer "
                            f"with {answer.video_id}:{answer.frame_id} — two of this query's "
                            f"slots are spent on one frame and only the first can score. "
                            f"Resolve every collision group (scripts/aic_collision_report.py "
                            f"lists them) so each rank carries a distinct frame, then export."
                        ),
                    )
                slots[key] = position

    # A4 provenance, per frame and server-attested (F-PROV-002).
    #
    # The client names frames it says were decode-picked; this route grants
    # provenance only where `provenance.DECODE_LEDGER` — written by
    # backend/aic/frames at the moment it turned video bytes into pixels — agrees
    # that this process really decoded that exact frame. The intersection is the
    # whole mechanism:
    #
    #   * a forged request naming a --density frame intersects to nothing;
    #   * picking event 2 of a 4-event TRAKE tuple claims one frame, not four
    #     (the model refuses an unnamed multi-frame claim outright);
    #   * a frame the operator really did open in the filmstrip is in the ledger
    #     and passes.
    #
    # `refused` is reported back rather than dropped: an operator whose pick
    # silently failed to count would learn about it from a rejected submission.
    all_claimed = {
        (a.video_id, frame_id)
        for entry in request.queries
        for a in entry.answers
        for frame_id in a.claimed_decoded_frames
    }
    claimed = {
        (a.video_id, frame_id)
        for entry in request.queries
        if request.submission_frame_policy == "VALIDATED_INTERMEDIATE_KIS_QA"
        and entry.type in {"kis", "qa"}
        for a in entry.answers
        for frame_id in a.claimed_decoded_frames
    }
    attested = {pair for pair in claimed if DECODE_LEDGER.was_decoded(*pair)}
    # Includes policy refusals (SAFE or TRAKE) as well as forged/stale ledger
    # claims, so none can disappear into an apparently clean manifest.
    refused = sorted(all_claimed - attested)
    decoded_frames = sorted(attested)
    decoded_frame_metadata = [
        DECODE_LEDGER.metadata(video_id, frame_id) or {} for video_id, frame_id in decoded_frames
    ]
    if refused:
        logger.warning(
            "AIC export: %d claimed decoded frame(s) are not in this server's decode "
            "ledger and get no provenance: %s",
            len(refused),
            refused[:5],
        )

    # BTC filenames, if configured (§0 Lối B): resolved before the first mkdir
    # below, same as every other check that can 422 this request, so a bad
    # mapping leaves no directory behind either. `btc_names` feeds the
    # *validator* further down the same shipped set, so it judges the pack
    # against BTC's real names instead of quietly falling back to testing our
    # guessed `query-<N>-<type>` pattern against ids that guess cannot even
    # parse (scripts/aic_pack_submission.py wires the two the same way).
    filenames: dict[str, str] | None = None
    btc_names: dict[str, str] | None = None
    if manifest_filenames:
        filenames = {qid: manifest_filenames[qid] for qid in query_types}
        btc_names = {
            name: name.removesuffix(".csv") + ".txt" for name in manifest_filenames.values()
        }
    elif query_files_dir:
        from scripts.aic_pack_submission import btc_filenames

        try:
            btc_names = load_btc_query_files(query_files_dir)
            filenames = btc_filenames(
                query_files_dir,
                query_types,
                allow_partial=request.debug_export and not request.require_complete,
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail=f"AIC_BTC_QUERY_FILES={query_files_dir!r}: {exc}",
            ) from exc
    elif request.test_package:
        # These are explicitly diagnostic names, not an assertion that BTC
        # accepts them. AicExportQuery already validates safe path components;
        # the unchanged validators still report missing/wrong round authority.
        filenames = {query_id: f"{query_id}.csv" for query_id in query_types}
    else:
        # No BTC-shipped names configured: every id must resolve through the
        # guessed query-<N>-<type> pattern. SAFE_QUERY_ID_RE (the edge check
        # in AicExportQuery) is deliberately looser than that guess — it has
        # to let a 2026 phase-prefixed id through for the branch above — so an
        # id like "alpha" that is a safe filename component but not a
        # parseable official number would otherwise only fail once
        # export_answers_aic_official reaches it, after out_dir already
        # exists on disk.
        for query_id, query_type in query_types.items():
            try:
                official_filename(query_id, query_type)
            except ValueError as exc:
                raise HTTPException(status_code=422, detail=f"export rejected: {exc}") from exc

    out_dir = _new_export_dir(request.label, debug=request.debug_export)

    ranked_csv = out_dir / "reviewed_ranked.csv"
    # R6-01..R6-05: the final name is a *verdict*, and the verdict needs the
    # validators, which need the file. So write under a name nobody would
    # upload, then rename in the same directory once upload_ready is known.
    # Renaming within one directory is atomic on both NTFS and POSIX and does
    # not touch the bytes, so zip_sha256 is unaffected.
    zip_path = out_dir / _PENDING_ZIP_NAME
    try:
        # Official first: it validates the whole payload before writing a byte,
        # so a refusal leaves the fresh directory empty rather than holding a
        # ranked CSV with no submission next to it.
        export_answers_aic_official(
            query_answers, query_types, out_dir, filenames=filenames, zip_path=zip_path
        )
        export_answers_aic_ranked_csv(query_answers, ranked_csv)
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail=f"export rejected: {exc}") from exc

    # Sidecar, not a submission file: export_answers_aic_official builds the zip
    # from the exact list of CSVs it just wrote (backend/aic/submission.py), so
    # this never rides along into the BTC upload regardless of write order.
    # Written unconditionally — an empty list is a legitimate answer ("nobody
    # decoded anything this pack") and its absence should never read as that.
    #
    # Signed (F-PROV-002): the validator that later reads this file must not be
    # trusting a blob anyone can author with a text editor. The signature makes
    # an edit fail verification; the ledger above is what makes the contents true
    # in the first place.
    decoded_frames_log = ranked_csv.with_name(ranked_csv.stem + ".decoded_frames.json")
    decoded_frames_log.write_text(
        json.dumps(provenance.build_signed_log(decoded_frames), indent=2),
        encoding="utf-8",
    )

    manifest = load_query_manifest(str(manifest_path)) if manifest_path is not None else None
    verdict = validate_official_submission(
        str(zip_path),
        manifest=manifest,
        allow_partial=not request.require_complete,
        btc_names=btc_names,
    )

    # The stricter internal profile, over the same reviewed rows. Its manifest is
    # narrowed to the queries actually in this pack so coverage is judged once,
    # by the gate below, and this run reports only content faults (empty Q&A,
    # rank contiguity, per-type frame count). Before this the export path ran
    # only the official profile, which is the weaker of the two the repo owns.
    #
    # It runs unconditionally. Guarding it with `if manifest is not None` left
    # `ranked = {"valid": True}` standing as a *default* whenever the manifest
    # box was empty, so the stricter validator was skipped in exactly the
    # configuration that had already lost the coverage gate (R3-01). Its
    # manifest-free checks — non-empty video_id, frame_id >= 0, contiguous
    # ranks, the 100-row ceiling — are the ones that catch a malformed row.
    subset = (
        {qid: spec for qid, spec in manifest.items() if qid in query_answers}
        if manifest is not None
        else None
    )
    ranked = validate_aic_ranked_csv(str(ranked_csv), manifest=subset or None)

    # F-PROV-001: the gate that asks what the frame ids actually *are*. Kept
    # separate from `ranked` so the response can say "the rows are well-formed
    # but three of them point at frames that do not exist", which is a different
    # sentence and a different fix.
    prov = _frame_provenance_verdict(get_service(), query_answers, attested)
    provenance_ok = bool(prov.get("valid"))

    # Independent coverage gate, kept separate from the validators so the
    # response can name exactly which queries are absent.
    #
    # `coverage_ok` means "coverage was *proven* complete", not "nobody
    # objected". It used to be `not (require_complete and missing)`, which is
    # true whenever the operator unticks the box or supplies no manifest — so a
    # one-query debug pack reported coverage_ok and, with both validators
    # happy, upload_ready. Under Force_Last an upload-ready one-query pack
    # replaces a complete submission (R3-01).
    missing = sorted(set(manifest_specs) - set(query_answers))
    coverage_ok = bool(manifest_specs) and not missing and manifest_is_official

    # `debug_export` is listed separately from `coverage_ok` even though a debug
    # pack cannot currently satisfy the coverage gate: the flag means "nobody
    # intended this to be submitted", and that must stay true if some later
    # change makes the two gates less than perfectly correlated.
    upload_ready = (
        bool(verdict.get("valid"))
        and bool(ranked.get("valid"))
        # F-PROV-001: format-valid + complete is not the same as submittable.
        and provenance_ok
        and coverage_ok
        and manifest_is_official
        and not request.debug_export
    )

    # R6-01..R6-05: name the artifact after the verdict, not after the request
    # flag. Everything above is decided by now, so this is the first moment the
    # name *can* be honest.
    final_zip = out_dir / official.submission_zip_name(
        upload_ready=upload_ready, debug=request.debug_export
    )
    zip_path = zip_path.rename(final_zip)

    if not upload_ready:
        # R6-02/R6-04: written for every non-ready pack, not just the debug one.
        # A person browsing runs/ sees filenames; export_manifest.json does not
        # travel with a zip someone copies out to upload.
        reasons = []
        if request.debug_export:
            reasons.append("debug_export=true — this pack was never meant to be submitted")
        if not manifest_is_official:
            reasons.append(
                f"manifest is not the official one (got {manifest_path or '(none)'} with "
                f"{len(manifest_specs)} queries; expected {official_manifest.as_posix()} "
                f"with {expected_query_count})"
            )
        if missing:
            reasons.append(f"{len(missing)} manifest query(ies) have no answers: {missing[:5]}")
        if not verdict.get("valid"):
            reasons.append(f"official validator rejected the pack: {verdict.get('errors', [])[:3]}")
        if not ranked.get("valid"):
            reasons.append(f"ranked validator rejected the rows: {ranked.get('errors', [])[:3]}")
        if not provenance_ok:
            reasons.append(
                f"{prov.get('error_count', 0)} frame(s) have no provenance (not a BTC "
                f"keyframe and not server-decoded): {prov.get('errors', [])[:3]}"
            )
        (out_dir / official.SENTINEL_NAME).write_text(
            official.sentinel_text(
                reasons,
                official_path=official_manifest,
                expected_queries=expected_query_count,
            ),
            encoding="utf-8",
        )

    zip_sha = official.sha256_file(zip_path)
    (out_dir / "export_manifest.json").write_text(
        json.dumps(
            {
                "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "out_dir": out_dir.name,
                "zip_sha256": zip_sha,
                "queries": {
                    # Same resolution export_answers_aic_official used to name
                    # the CSV on disk: BTC's shipped name when one was
                    # configured and matched, the guessed query-<N>-<type>
                    # otherwise. Calling official_filename() unconditionally
                    # here used to silently disagree with the file that was
                    # actually written whenever `filenames` was in play.
                    qid: {
                        "type": query_types[qid],
                        "rows": len(answers),
                        "filename": (filenames or {}).get(qid)
                        or official_filename(qid, query_types[qid]),
                    }
                    for qid, answers in query_answers.items()
                },
                "manifest_path": str(manifest_path) if manifest_path else "",
                "manifest_sha256": manifest_sha,
                "manifest_queries": len(manifest_specs),
                "manifest_is_official": manifest_is_official,
                "expected_queries": expected_query_count,
                "official_manifest": official_manifest.as_posix(),
                "debug_export": request.debug_export,
                "missing_queries": missing,
                "require_complete": request.require_complete,
                "submission_frame_policy": request.submission_frame_policy,
                "experimental_frame_serialization_rule": "DECODER_ORDINAL_N",
                "validator": verdict,
                "ranked_validator": ranked,
                # A4: pass this to validate_submission.py --decoded-frames-log
                # alongside --allow-decoded-frames when running --prequal on
                # ranked_csv. Named here, not just left as a file next to the
                # CSV, so an operator reading the manifest sees the count
                # rather than having to notice a second file exists.
                "decoded_frames_log": decoded_frames_log.name,
                "decoded_frames_count": len(decoded_frames),
                "decoded_frame_metadata": decoded_frame_metadata,
                # F-PROV-002: claimed-but-not-attested picks. An operator whose
                # pick did not count needs to read that here, not infer it from
                # a rejected submission.
                "decoded_frames_refused": [[vid, fid] for vid, fid in refused],
                "provenance": prov,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    if not upload_ready:
        logger.warning(
            "AIC export %s is NOT upload-ready (official=%s ranked=%s coverage_ok=%s "
            "manifest_is_official=%s debug_export=%s missing=%d)",
            out_dir,
            verdict.get("valid"),
            ranked.get("valid"),
            coverage_ok,
            manifest_is_official,
            request.debug_export,
            len(missing),
        )

    return AicExportResponse(
        out_dir=str(out_dir),
        ranked_csv=str(ranked_csv),
        zip_path=str(zip_path),
        zip_sha256=zip_sha,
        files=int(verdict.get("files", 0)),
        total_rows=int(verdict.get("total_rows", 0)),
        manifest_queries=len(manifest_specs),
        manifest_sha256=manifest_sha,
        manifest_is_official=manifest_is_official,
        expected_queries=expected_query_count,
        debug_export=request.debug_export,
        missing_queries=missing,
        validator_valid=bool(verdict.get("valid")),
        validator_errors=list(verdict.get("errors", [])),
        validator_warnings=list(verdict.get("warnings", [])),
        ranked_valid=bool(ranked.get("valid")),
        ranked_errors=list(ranked.get("errors", [])),
        provenance_valid=provenance_ok,
        provenance_errors=list(prov.get("errors", [])),
        provenance_counts=dict(prov.get("counts", {})),
        decoded_frames_count=len(decoded_frames),
        decoded_frames_refused=[[vid, fid] for vid, fid in refused],
        coverage_ok=coverage_ok,
        upload_ready=upload_ready,
    )
