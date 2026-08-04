"""Official-format ground truth store for the AIC 2026 corpus (D-03 fix).

The BTC scoring contract (rules 2.1.1-2.1.3) defines ground truth as an
inclusive frame **range** ``[s, e]`` per video (KIS/Q&A) or one range per
event moment (TRAKE) — not a set of discrete frames. This module is the
schema + loader/saver for that shape, keyed against the real AIC batch-1
corpus (``L21_Vxxx`` video ids, ``frame_idx`` integer frame ids from
``map-keyframes``).

Important scope note: this module does **not** contain real ground truth for
batch-1 queries. That requires a human to watch footage and mark true
boundaries (strategy doc §"Block 3 — what can't be pre-built") — fabricating
placeholder ranges here would create false confidence, which is exactly the
failure mode the strategy doc's evidence-registry discipline exists to avoid.
What this module provides is the ready-to-annotate-into format, wired end to
end with ``aic_eval.py``, so the moment the team produces real GT it is
immediately usable — no format work left to do under time pressure.

The pre-existing ``data/eval/ground_truth_w2_verified.jsonl`` is a *different*
corpus (V-MARS's own 15 sample videos, discrete keyframe-ordinal ids like
``video_001_f0047``) used by ``scripts/benchmark.py`` for the legacy hybrid-
search KPI. It is not converted into this schema because its frame ids are
not AIC official frame indices — converting it would misrepresent internal
keyframe ordinals as if they were validated frame *ranges* in a space they
don't belong to. Instead, Block 5 teaches ``scripts/benchmark.py`` to reuse
``scoring.final_score()`` directly on its own discrete-membership R-Scores,
which needs no format conversion at all.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from backend.aic.scoring import (
    FrameRange,
    KISGroundTruth,
    QAGroundTruth,
    TrakeGroundTruth,
)

QueryGroundTruth = KISGroundTruth | QAGroundTruth | TrakeGroundTruth

DEFAULT_GT_PATH = Path("data/eval/aic_ground_truth.jsonl")


@dataclass(frozen=True)
class GroundTruthEntry:
    """One query's ground truth, tagged with its query type."""

    query_id: str
    query_type: str  # "kis" | "qa" | "trake"
    gt: QueryGroundTruth


def _ranges_from_json(raw: list[list[int]], *, field: str = "ranges") -> tuple[FrameRange, ...]:
    if not raw:
        raise ValueError(f"{field} must be a non-empty list of [s, e] pairs")
    ranges: list[FrameRange] = []
    for pair in raw:
        if len(pair) != 2:
            raise ValueError(f"{field} entry {pair!r} is not a [s, e] pair")
        s, e = int(pair[0]), int(pair[1])
        if s > e:
            raise ValueError(f"{field} entry [{s}, {e}] is inverted (s > e)")
        ranges.append((s, e))
    return tuple(ranges)


def parse_ground_truth_line(data: dict) -> GroundTruthEntry:
    """Parse one JSONL row into a GroundTruthEntry."""
    query_id = data["query_id"]
    query_type = data["type"]
    video_id = data["video_id"]

    if query_type == "kis":
        gt: QueryGroundTruth = KISGroundTruth(
            video_id=video_id, ranges=_ranges_from_json(data["ranges"])
        )
    elif query_type == "qa":
        answers = tuple(str(a) for a in data["answers"])
        if not answers or all(not a.strip() for a in answers):
            raise ValueError(f"qa query {query_id!r} has no non-empty accepted answers")
        gt = QAGroundTruth(
            video_id=video_id,
            ranges=_ranges_from_json(data["ranges"]),
            accepted_answers=answers,
        )
    elif query_type == "trake":
        gt = TrakeGroundTruth(
            video_id=video_id,
            event_ranges=_ranges_from_json(data["event_ranges"], field="event_ranges"),
        )
    else:
        raise ValueError(f"unknown query type: {query_type!r} (query_id={query_id})")

    return GroundTruthEntry(query_id=query_id, query_type=query_type, gt=gt)


def ground_truth_entry_to_json(entry: GroundTruthEntry) -> dict:
    """Serialize a GroundTruthEntry back to a JSONL row."""
    base = {"query_id": entry.query_id, "type": entry.query_type}
    gt = entry.gt
    if isinstance(gt, KISGroundTruth):
        return {**base, "video_id": gt.video_id, "ranges": [list(r) for r in gt.ranges]}
    if isinstance(gt, QAGroundTruth):
        return {
            **base,
            "video_id": gt.video_id,
            "ranges": [list(r) for r in gt.ranges],
            "answers": list(gt.accepted_answers),
        }
    if isinstance(gt, TrakeGroundTruth):
        return {
            **base,
            "video_id": gt.video_id,
            "event_ranges": [list(r) for r in gt.event_ranges],
        }
    raise TypeError(f"unsupported ground truth type: {type(gt)!r}")


class GroundTruthStore:
    """All ground truth entries, keyed by query_id."""

    def __init__(self, entries: dict[str, GroundTruthEntry]) -> None:
        self.entries = entries

    def __len__(self) -> int:
        return len(self.entries)

    def __contains__(self, query_id: str) -> bool:
        return query_id in self.entries

    def __getitem__(self, query_id: str) -> GroundTruthEntry:
        return self.entries[query_id]

    def get(self, query_id: str) -> GroundTruthEntry | None:
        return self.entries.get(query_id)

    def __iter__(self):
        """Iterate query_ids (so the evaluator can score the full GT set)."""
        return iter(self.entries)

    def items(self):
        """Iterate ``(query_id, GroundTruthEntry)`` pairs."""
        return self.entries.items()

    def by_type(self, query_type: str) -> dict[str, GroundTruthEntry]:
        return {qid: e for qid, e in self.entries.items() if e.query_type == query_type}

    @classmethod
    def load(cls, path: Path | str = DEFAULT_GT_PATH) -> GroundTruthStore:
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(
                f"ground truth file not found: {path}. This is expected until the "
                "team annotates batch-1 queries — see strategy doc Phase C."
            )
        entries: dict[str, GroundTruthEntry] = {}
        with path.open(encoding="utf-8") as handle:
            for line_no, line in enumerate(handle, start=1):
                line = line.strip()
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    entry = parse_ground_truth_line(data)
                except (json.JSONDecodeError, KeyError, ValueError) as exc:
                    raise ValueError(f"{path}:{line_no}: invalid ground truth row: {exc}") from exc
                if entry.query_id in entries:
                    raise ValueError(
                        f"{path}:{line_no}: duplicate query_id {entry.query_id!r} "
                        "(ground truth must be unique per query)"
                    )
                entries[entry.query_id] = entry
        return cls(entries)

    def save(self, path: Path | str) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            for entry in self.entries.values():
                handle.write(json.dumps(ground_truth_entry_to_json(entry), ensure_ascii=False))
                handle.write("\n")
