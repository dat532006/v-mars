"""Option-B OCR candidate union and score contribution.

OCR is supplemental evidence, not a fourth RRF arm.  Resolved OCR rows widen
one visual arm's recall pool, final identity is deduplicated before scoring,
supplemental-only rows receive a real visual score, and the existing slot
filler remains the sole downstream selector.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from backend.aic.candidate_pool import union_ranked_candidate_rows
from backend.aic.corpus import Corpus
from backend.aic.media_info import MediaInfoStore
from backend.aic.objects import ObjectIndex
from backend.aic.ocr_index import OcrHit, OcrSearchConfig
from backend.aic.ocr_provenance import canonical_ocr_evidence
from backend.aic.retrieval import (
    DEFAULT_LEXICAL_MODE,
    METADATA_BOOST_WEIGHT,
    OBJECT_BOOST_WEIGHT,
    Candidate,
    score_candidate_rows,
)


def merge_ocr_candidates(
    query_vec: np.ndarray | Sequence[np.ndarray],
    corpus: Corpus,
    visual_candidates: list[Candidate],
    ocr_hits: list[OcrHit],
    config: OcrSearchConfig,
    *,
    query_text: str = "",
    media: MediaInfoStore | None = None,
    boost_weight: float = METADATA_BOOST_WEIGHT,
    objects: ObjectIndex | None = None,
    object_boost_weight: float = OBJECT_BOOST_WEIGHT,
    lexical_mode: str = DEFAULT_LEXICAL_MODE,
) -> tuple[list[Candidate], dict[tuple[str, int], dict]]:
    """Return the widened ranked pool and result evidence by final identity."""
    if not ocr_hits:
        # The exact visual objects/order survive an enabled-but-OOV query.  This
        # mirrors the gate-off invariant and avoids a covert dedupe cleanup.
        return list(visual_candidates), {}

    visual_rows = [candidate.row for candidate in visual_candidates]
    merged_rows = union_ranked_candidate_rows(
        visual_rows,
        [hit.row for hit in ocr_hits],
        max_candidates=config.max_candidates,
    )
    visual_by_identity: dict[tuple[str, int], Candidate] = {}
    for candidate in visual_candidates:
        visual_by_identity.setdefault((candidate.video_id, candidate.frame_id), candidate)
    hit_by_identity = {hit.final_identity: hit for hit in ocr_hits}
    supplemental_rows = [
        row for row in merged_rows if (row.video_id, row.frame_idx) not in visual_by_identity
    ]
    scored_supplemental = score_candidate_rows(
        query_vec,
        corpus,
        supplemental_rows,
        query_text=query_text,
        media=media,
        boost_weight=boost_weight,
        objects=objects,
        object_boost_weight=object_boost_weight,
        lexical_mode=lexical_mode,
    )
    supplemental_by_identity = {
        (candidate.video_id, candidate.frame_id): candidate for candidate in scored_supplemental
    }

    ranked: list[tuple[int, Candidate]] = []
    evidence: dict[tuple[str, int], dict] = {}
    for position, row in enumerate(merged_rows):
        identity = (row.video_id, row.frame_idx)
        base = visual_by_identity.get(identity) or supplemental_by_identity[identity]
        hit = hit_by_identity.get(identity)
        contribution = config.weight * hit.score if hit is not None else 0.0
        ranked.append((position, Candidate(row=base.row, score=base.score + contribution)))
        if hit is not None:
            evidence[identity] = canonical_ocr_evidence(
                {
                    "ocr_score": hit.score,
                    "ocr_score_contribution": contribution,
                    "ocr_text": hit.record.text,
                    "ocr_conf": hit.record.conf,
                    "ocr_n_boxes": hit.record.n_boxes,
                }
            )

    # Position is the deterministic final tie-break.  It preserves the visual
    # order and then OCR rank order when combined scores are exactly equal.
    ranked.sort(key=lambda item: (-item[1].score, item[0]))
    return [candidate for _, candidate in ranked], evidence
