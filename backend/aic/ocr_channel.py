"""Option-B OCR candidate union and score contribution.

OCR is supplemental evidence, not a fourth RRF arm.  Resolved OCR rows widen
one visual arm's recall pool, final identity is deduplicated before scoring,
supplemental-only rows receive a real visual score, and the existing slot
filler remains the sole downstream selector.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np

from backend.aic.candidate_pool import union_ranked_candidate_rows
from backend.aic.corpus import Corpus
from backend.aic.media_info import MediaInfoStore
from backend.aic.objects import ObjectIndex
from backend.aic.ocr_index import OcrHit, OcrSearchConfig
from backend.aic.ocr_provenance import (
    OCR_EVIDENCE_SCHEMA_VERSION,
    canonical_ocr_evidence,
    ocr_provenance_digest,
)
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
    ocr_provenance: Mapping[str, Any] | None = None,
) -> tuple[list[Candidate], dict[tuple[str, int], dict]]:
    """Return the widened pool and one-to-many evidence by final identity."""
    if not ocr_hits:
        # The exact visual objects/order survive an enabled-but-OOV query.  This
        # mirrors the gate-off invariant and avoids a covert dedupe cleanup.
        return list(visual_candidates), {}

    if ocr_provenance is None:
        raise ValueError("ocr_provenance is required when OCR hits are supplied")
    provenance_digest = ocr_provenance_digest(ocr_provenance)

    # ``OcrIndex.search`` already aggregates candidates, but accepting repeated
    # final identities here makes the channel boundary safe and directly
    # testable. Exact repeated occurrences coalesce; conflicting copies fail
    # closed instead of making input order decide which forensic record wins.
    occurrences_by_identity: dict[tuple[str, int], dict[tuple[str, int], Any]] = {}
    identity_order: list[tuple[str, int]] = []
    for hit in ocr_hits:
        identity = hit.final_identity
        if identity not in occurrences_by_identity:
            occurrences_by_identity[identity] = {}
            identity_order.append(identity)
        for occurrence in hit.source_occurrences:
            if occurrence.final_identity != identity:
                raise ValueError("an OCR hit contains an occurrence for another final frame")
            source = occurrence.source_identity
            previous = occurrences_by_identity[identity].get(source)
            if previous is not None and previous != occurrence:
                raise ValueError(f"conflicting OCR evidence occurrence for source {source!r}")
            occurrences_by_identity[identity][source] = occurrence

    winners: dict[tuple[str, int], Any] = {}
    for identity, by_source in occurrences_by_identity.items():
        winners[identity] = min(
            by_source.values(),
            key=lambda item: (-item.score, item.source_identity),
        )

    visual_rows = [candidate.row for candidate in visual_candidates]
    merged_rows = union_ranked_candidate_rows(
        visual_rows,
        [winners[identity].record.row for identity in identity_order],
        max_candidates=config.max_candidates,
    )
    visual_by_identity: dict[tuple[str, int], Candidate] = {}
    for candidate in visual_candidates:
        visual_by_identity.setdefault((candidate.video_id, candidate.frame_id), candidate)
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
        winner = winners.get(identity)
        contribution = config.weight * winner.score if winner is not None else 0.0
        ranked.append((position, Candidate(row=base.row, score=base.score + contribution)))
        if winner is not None:
            occurrences = []
            for occurrence in occurrences_by_identity[identity].values():
                selected = occurrence.source_identity == winner.source_identity
                occurrences.append(
                    {
                        "source_video_id": occurrence.record.video_id,
                        "source_n": occurrence.record.n,
                        "resolved_frame_idx": occurrence.record.row.frame_idx,
                        "ocr_rank": occurrence.rank,
                        "ocr_score": occurrence.score,
                        "ocr_score_contribution": contribution if selected else 0.0,
                        "ocr_text": occurrence.record.text,
                        "ocr_conf": occurrence.record.conf,
                        "ocr_n_boxes": occurrence.record.n_boxes,
                        "selected_for_candidate_score": selected,
                    }
                )
            evidence[identity] = canonical_ocr_evidence(
                {
                    "schema_version": OCR_EVIDENCE_SCHEMA_VERSION,
                    "candidate_video_id": identity[0],
                    "candidate_frame_idx": identity[1],
                    "visual_score": base.score,
                    "ocr_score": winner.score,
                    "ocr_score_contribution": contribution,
                    "ocr_text": winner.record.text,
                    "ocr_conf": winner.record.conf,
                    "ocr_n_boxes": winner.record.n_boxes,
                    "ocr_provenance_digest": provenance_digest,
                    "occurrences": occurrences,
                }
            )

    # Position is the deterministic final tie-break.  It preserves the visual
    # order and then OCR rank order when combined scores are exactly equal.
    ranked.sort(key=lambda item: (-item[1].score, item[0]))
    return [candidate for _, candidate in ranked], evidence
