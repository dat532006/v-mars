"""Server materialization of effective KIS/QA identity; machine evidence stays frozen."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from backend.aic.keyframes import btc_keyframe_path, keyframe_url
from backend.aic.submission_selection import export_frame_id, export_video_id


def materialize(slot: dict[str, Any], service: Any) -> None:
    video, frame = export_video_id(slot), export_frame_id(slot)
    machine = slot.get("machine") or {}
    provenance = slot.get("videoBackedProvenance")
    corpus = service.default_corpus_dir()
    row = None if provenance else service.frame_row(corpus, video, frame)
    if row is None and not provenance:
        raise ValueError(f"cannot resolve canonical mapped candidate {video}:{frame}")
    # Keep the old rank/score/arms as explicitly named retrieval-carrier evidence.
    # They are never invented or assigned to the human-imported candidate.
    slot.setdefault(
        "machine_evidence",
        {key: deepcopy(slot.get(key)) for key in ("score", "arms", "arm_ranks", "ocr_evidence")},
    )
    media = service.media().get(video)
    slot.update(
        video_id=video,
        frame_id=frame,
        frame_ids=[frame],
        title=media.title if media else "",
        youtube_url=media.watch_url if media else "",
        thumbnail_url=media.thumbnail_url if media else "",
    )
    if slot.get("approvedFrameId") is not None:
        slot["approvedVideoId"] = video
    if provenance:
        slot.update(
            n=None,
            pts_time=provenance["decoded_pts_time"],
            shot_id=None,
            keyframe_path="",
            keyframe_url=f"/api/aic/videoframe/{video}/{frame}",
            keyframe_available=True,
        )
        slot["candidate_provenance"] = {
            "kind": "VIDEO_BACKED_INTERMEDIATE",
            "video_id": video,
            "frame_id": frame,
            "source": "server_decode_ledger",
            "parent_mapped_anchor": deepcopy(provenance["parent_mapped_anchor"]),
        }
    else:
        slot.update(
            n=row.n,
            pts_time=round(float(row.pts_time), 3),
            shot_id=row.shot_id,
            keyframe_path=btc_keyframe_path(video, row.n),
            keyframe_url=keyframe_url(video, row.n),
            keyframe_available=bool(keyframe_url(video, row.n)),
        )
        slot["candidate_provenance"] = {
            "kind": "MAP_KEYFRAME",
            "video_id": video,
            "frame_id": frame,
            "n": row.n,
            "source": "official_corpus_keyframe",
            "corpus_dir": corpus,
        }
    if video != machine.get("videoId", video):
        # These proposals belong to the carrier's machine frame, not this video.
        for key in (
            "centerSuggestedFrameId",
            "centerSuggestedMeta",
            "center_suggested_frame_id",
            "center_suggested_n",
            "center_suggested_pts_time",
        ):
            slot[key] = None
        slot["center_suggested_keyframe_url"] = ""
        slot["center_suggested_keyframe_path"] = ""
