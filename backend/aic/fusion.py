"""Late RRF fusion of several ranked AIC answer lists — the package-level core.

Extracted from ``scripts/aic_fuse.py`` (T1.1) so the CLI and the operator API
call the *same* implementation instead of two copies. ``scripts/aic_fuse.py``
is now a thin wrapper over :func:`fuse`.

Retrievers that live in *different* embedding spaces cannot be score-averaged —
a CLIP cosine and a SigLIP2 cosine are not comparable numbers. Reciprocal Rank
Fusion only needs the rank, so it merges them without any calibration.

Measured on the 100-query BTC set: fusing vinai→CLIP+objects, vinai→so400m and
raw-VI→so400m gives 0.5040 at k=3, and 0.5240 once the raw-VI arm uses
``--query-chunking mean`` (docs/Reports/_archive/tongketfinaltest.md §11.2).

:func:`rrf_detailed` is the primitive. It returns, for every fused item, which
arms contributed it and at what rank — the provenance the operator UI shows so
a human can tell a three-arm consensus hit from a single-arm outlier.
:func:`rrf` is the plain ``(video_id, frame_id)`` view of the same ordering, so
CLI output cannot drift from what the UI displays.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from backend.aic.atomic_io import atomic_write_text

FIELDNAMES = ["query_id", "rank", "video_id", "frame_id", "answer_text"]

#: RRF damping used for every reported score in the reports. Smaller trusts the
#: very top of each input list more; the measured plateau is k ∈ {1, 2, 3} with
#: the peak at 3 (docs/Reports/_archive/tongketfinaltest.md §2.3).
DEFAULT_RRF_K = 3

#: Official ceiling on submitted answers per query.
DEFAULT_TOP = 100

#: ``frame_id`` is carried as **text** all the way through fusion. A TRAKE row
#: packs several frames into one comma-joined cell, so parsing it to ``int``
#: here would corrupt that shape; identity is exact string equality on
#: ``(video_id, frame_id)``.
RankedItem = tuple[str, str]


@dataclass(frozen=True)
class FusedItem:
    """One fused answer plus the per-arm evidence behind it.

    ``arm_ranks`` is ordered by the arm order given to :func:`rrf_detailed`, and
    holds the **0-based** rank the item had in each arm that returned it. An arm
    that never returned the item simply does not appear.
    """

    video_id: str
    frame_id: str
    score: float
    first_seen_rank0: int
    arm_ranks: tuple[tuple[str, int], ...]

    @property
    def item(self) -> RankedItem:
        return (self.video_id, self.frame_id)

    @property
    def arms(self) -> tuple[str, ...]:
        """Names of the arms that returned this item, in arm order."""
        return tuple(name for name, _ in self.arm_ranks)


def rrf_detailed(
    ranked_lists: list[list[RankedItem]],
    k: int = DEFAULT_RRF_K,
    top: int = DEFAULT_TOP,
    names: list[str] | None = None,
) -> list[FusedItem]:
    """Reciprocal Rank Fusion with per-arm provenance.

    ``score = Σ_arm 1 / (k + rank0)``. Ties break by the best rank the item
    reached in any input list, so fusion never reorders equally-scored
    candidates arbitrarily between runs.

    The accumulation order, the tie-break key and the final slice are exactly
    those of the original ``scripts/aic_fuse.rrf``; :func:`rrf` is defined in
    terms of this function so the two orderings cannot diverge.
    """
    if names is None:
        names = [f"arm{i + 1}" for i in range(len(ranked_lists))]
    if len(names) != len(ranked_lists):
        raise ValueError(f"got {len(names)} arm name(s) for {len(ranked_lists)} ranked list(s)")

    score: dict[RankedItem, float] = defaultdict(float)
    first_seen: dict[RankedItem, int] = {}
    hits: dict[RankedItem, list[tuple[str, int]]] = {}
    for name, ranked in zip(names, ranked_lists):
        for rank0, item in enumerate(ranked):
            score[item] += 1.0 / (k + rank0)
            first_seen.setdefault(item, rank0)
            hits.setdefault(item, []).append((name, rank0))

    ordered = sorted(score, key=lambda item: (-score[item], first_seen[item]))[:top]
    return [
        FusedItem(
            video_id=item[0],
            frame_id=item[1],
            score=score[item],
            first_seen_rank0=first_seen[item],
            arm_ranks=tuple(hits[item]),
        )
        for item in ordered
    ]


def rrf(
    ranked_lists: list[list[RankedItem]],
    k: int = DEFAULT_RRF_K,
    top: int = DEFAULT_TOP,
) -> list[RankedItem]:
    """Reciprocal Rank Fusion: score = sum(1 / (k + rank0)) over the input lists."""
    return [fused.item for fused in rrf_detailed(ranked_lists, k=k, top=top)]


def load_ranked(path: str | Path) -> dict[str, list[RankedItem]]:
    """Read a submission into ``{query_id: [(video_id, frame_id), ...]}`` by rank."""
    per_query: dict[str, list[RankedItem]] = defaultdict(list)
    with open(path, encoding="utf-8", newline="") as handle:
        rows = sorted(csv.DictReader(handle), key=lambda r: (r["query_id"], int(r["rank"])))
        for row in rows:
            per_query[row["query_id"]].append((row["video_id"], row["frame_id"]))
    return per_query


def fuse_loaded(
    loaded: list[dict[str, list[RankedItem]]],
    *,
    k: int = DEFAULT_RRF_K,
    top: int = DEFAULT_TOP,
    names: list[str] | None = None,
) -> dict[str, list[FusedItem]]:
    """Fuse already-loaded per-arm rankings into ``{query_id: [FusedItem, ...]}``.

    Query ids are the sorted union across arms, matching :func:`fuse`'s output
    order. An arm missing a query contributes an empty list rather than
    dropping the query — a partial arm degrades the fusion, it does not silently
    shrink the submission.
    """
    query_ids = sorted({qid for per_query in loaded for qid in per_query})
    return {
        query_id: rrf_detailed(
            [per_query.get(query_id, []) for per_query in loaded], k=k, top=top, names=names
        )
        for query_id in query_ids
    }


def fuse(
    sources: list[str],
    out_path: str | Path,
    *,
    k: int = DEFAULT_RRF_K,
    top: int = DEFAULT_TOP,
) -> int:
    """Fuse ``sources`` (aic_ranked_csv paths) into one aic_ranked_csv at ``out_path``.

    Written atomically: the previous implementation opened the destination
    directly, so a crash mid-write left a truncated CSV that still parses and
    still validates as a short submission.
    """
    fused_by_query = fuse_loaded([load_ranked(path) for path in sources], k=k, top=top)
    with atomic_write_text(out_path) as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDNAMES)
        for query_id, fused in fused_by_query.items():
            for rank, item in enumerate(fused, start=1):
                writer.writerow([query_id, rank, item.video_id, item.frame_id, ""])
    return len(fused_by_query)
