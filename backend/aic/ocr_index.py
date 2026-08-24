"""Validated keyframe-level OCR index for the opt-in T3.2 query channel.

The immutable OCR artifact is keyed by ``(video_id, n)``.  It never supplies
the final frame identity: every row is resolved through the authoritative
corpus and the artifact's redundant ``frame_idx`` is checked only as an
integrity assertion. Search uses accent-folded BM25 and returns bounded,
deterministically ordered final-frame hits. Max aggregation chooses the score
applied to the candidate while every source occurrence remains attached.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass
from pathlib import Path

from backend.aic.corpus import CorpusRow
from backend.aic.frame_identity import AuthoritativeFrameResolver, FrameIdentityError
from backend.aic.lexical import (
    OCR_LEXICAL_NORMALIZATION_VERSION,
    BM25Index,
    normalize_ocr_text,
    tokenize_ocr,
)
from backend.aic.ocr_gate import OCR_QUERY_EXTRACTION_VERSION

DEFAULT_OCR_ARTIFACT = Path("runs/ocr/ocr_keyframes.jsonl")
DEFAULT_OCR_META = Path("runs/ocr/ocr_meta.json")
OCR_ARTIFACT_SCHEMA_VERSION = 1
OCR_AGGREGATION = "max_by_final_frame_v1"
DEFAULT_OCR_MAX_CANDIDATES = 3300  # 3000 visual + room for all default OCR top-K
CANONICAL_OCR_ARTIFACT_SHA256 = "afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24"

_ROW_FIELDS = {"video_id", "n", "frame_idx", "text", "conf", "n_boxes"}


class OcrIndexError(ValueError):
    """The OCR artifact is absent, incomplete, corrupt, or not authoritative."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _plain_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True)
class OcrRecord:
    video_id: str
    n: int
    text: str
    conf: float | None
    n_boxes: int
    row: CorpusRow

    @property
    def source_identity(self) -> tuple[str, int]:
        return (self.video_id, self.n)

    @property
    def final_identity(self) -> tuple[str, int]:
        return (self.row.video_id, self.row.frame_idx)


@dataclass(frozen=True)
class OcrSourceOccurrence:
    """One ranked lexical source hit before final-frame aggregation."""

    record: OcrRecord
    score: float
    rank: int

    @property
    def source_identity(self) -> tuple[str, int]:
        return self.record.source_identity

    @property
    def final_identity(self) -> tuple[str, int]:
        return self.record.final_identity


@dataclass(frozen=True)
class OcrHit:
    """One final candidate plus every OCR source that resolved to it."""

    record: OcrRecord
    score: float
    rank: int = 1
    occurrences: tuple[OcrSourceOccurrence, ...] = ()

    @property
    def row(self) -> CorpusRow:
        return self.record.row

    @property
    def final_identity(self) -> tuple[str, int]:
        return self.record.final_identity

    @property
    def source_occurrences(self) -> tuple[OcrSourceOccurrence, ...]:
        """Canonical occurrences; synthesize one for direct legacy callers."""
        if self.occurrences:
            return self.occurrences
        return (OcrSourceOccurrence(record=self.record, score=self.score, rank=self.rank),)


@dataclass(frozen=True)
class OcrSearchConfig:
    """One benchmarkable OCR-channel configuration; never a production default."""

    top_k: int = 300
    weight: float = 0.10
    max_per_video: int | None = 20
    max_per_shot: int | None = 2
    max_candidates: int = DEFAULT_OCR_MAX_CANDIDATES
    target_arm: str = "arm2"
    aggregation: str = OCR_AGGREGATION
    expected_artifact_sha256: str = CANONICAL_OCR_ARTIFACT_SHA256

    def __post_init__(self) -> None:
        if self.top_k < 1 or self.max_candidates < 1:
            raise ValueError("OCR top_k and max_candidates must be positive")
        if not math.isfinite(self.weight) or self.weight < 0.0:
            raise ValueError("OCR weight must be finite and non-negative")
        for field_name in ("max_per_video", "max_per_shot"):
            value = getattr(self, field_name)
            if value is not None and value < 1:
                raise ValueError(f"OCR {field_name} must be positive or None")
        if not self.target_arm.strip():
            raise ValueError("OCR target_arm must be non-empty")
        if self.aggregation != OCR_AGGREGATION:
            raise ValueError(f"unsupported OCR aggregation: {self.aggregation!r}")
        if len(self.expected_artifact_sha256) != 64 or any(
            char not in "0123456789abcdef" for char in self.expected_artifact_sha256
        ):
            raise ValueError("OCR expected_artifact_sha256 must be 64 lowercase hex characters")

    @property
    def score_config(self) -> str:
        video = "none" if self.max_per_video is None else str(self.max_per_video)
        shot = "none" if self.max_per_shot is None else str(self.max_per_shot)
        return (
            f"bm25-v1:{OCR_LEXICAL_NORMALIZATION_VERSION}:{OCR_QUERY_EXTRACTION_VERSION}:"
            f"top{self.top_k}:"
            f"weight{self.weight:.6g}:video{video}:shot{shot}:"
            f"{self.aggregation}:target={self.target_arm}"
        )


@dataclass(frozen=True)
class OcrArtifactIdentity:
    artifact_sha256: str
    detector_version: str
    schema_version: int
    rows: int
    nonempty: int


class OcrIndex:
    """In-memory accent-folded BM25 over a fully validated OCR artifact."""

    def __init__(
        self,
        *,
        records: dict[tuple[str, int], OcrRecord],
        identity: OcrArtifactIdentity,
    ) -> None:
        self.records = records
        self.identity = identity
        self._doc_ids: dict[str, OcrRecord] = {}
        documents: dict[str, str] = {}
        for record in records.values():
            if not record.text.strip():
                continue
            doc_id = f"{record.video_id}\x1f{record.n:09d}"
            self._doc_ids[doc_id] = record
            documents[doc_id] = normalize_ocr_text(record.text)
        self._bm25 = BM25Index(documents)

    def __len__(self) -> int:
        return len(self.records)

    @classmethod
    def load(
        cls,
        artifact_path: Path | str,
        meta_path: Path | str,
        authoritative_rows: list[CorpusRow],
        *,
        verify_hash: bool = True,
        expected_sha256: str | None = None,
    ) -> OcrIndex:
        artifact = Path(artifact_path)
        meta_file = Path(meta_path)
        if not artifact.is_file():
            raise OcrIndexError(f"OCR artifact missing: {artifact}")
        if not meta_file.is_file():
            raise OcrIndexError(f"OCR metadata missing: {meta_file}")
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise OcrIndexError(f"OCR metadata is unreadable: {exc}") from exc
        if not isinstance(meta, dict):
            raise OcrIndexError("OCR metadata must be a JSON object")
        schema = meta.get("schema")
        if not isinstance(schema, dict) or set(schema) != _ROW_FIELDS:
            fields = sorted(schema) if isinstance(schema, dict) else type(schema).__name__
            raise OcrIndexError(f"OCR metadata schema fields mismatch: {fields}")
        expected = meta.get("total_expected_keyframes")
        got = meta.get("total_got")
        errors = meta.get("total_errors")
        if meta.get("complete") is not True:
            raise OcrIndexError("OCR artifact metadata is not complete")
        if not _plain_int(expected) or not _plain_int(got) or expected < 1 or got != expected:
            raise OcrIndexError(f"OCR expected/got mismatch: expected={expected!r}, got={got!r}")
        if not _plain_int(errors) or errors != 0:
            raise OcrIndexError(f"OCR metadata reports errors={errors!r}")
        available = meta.get("videos_available")
        completed = meta.get("videos_completed")
        if not _plain_int(available) or not _plain_int(completed) or completed != available:
            raise OcrIndexError(
                f"OCR video completion mismatch: available={available!r}, completed={completed!r}"
            )
        hashes = meta.get("sha256")
        if not isinstance(hashes, dict):
            raise OcrIndexError("OCR metadata sha256 must be an object")
        sealed_sha = hashes.get("ocr_keyframes.jsonl")
        if not isinstance(sealed_sha, str) or len(sealed_sha) != 64:
            raise OcrIndexError("OCR metadata does not seal ocr_keyframes.jsonl with SHA256")
        actual_sha = _sha256(artifact) if verify_hash else sealed_sha
        if verify_hash and actual_sha != sealed_sha:
            raise OcrIndexError(
                f"OCR artifact SHA256 mismatch: meta={sealed_sha}, actual={actual_sha}"
            )
        if expected_sha256 is not None and actual_sha != expected_sha256:
            raise OcrIndexError(
                f"OCR artifact does not match the configured authority: "
                f"expected={expected_sha256}, actual={actual_sha}"
            )

        try:
            resolver = AuthoritativeFrameResolver(authoritative_rows)
        except FrameIdentityError as exc:
            raise OcrIndexError(str(exc)) from exc
        authoritative_ids = {(row.video_id, row.n) for row in authoritative_rows}
        records: dict[tuple[str, int], OcrRecord] = {}
        nonempty = 0
        try:
            with artifact.open(encoding="utf-8") as handle:
                for line_no, line in enumerate(handle, start=1):
                    try:
                        raw = json.loads(line)
                    except json.JSONDecodeError as exc:
                        raise OcrIndexError(f"OCR row {line_no} is malformed JSON: {exc}") from exc
                    if not isinstance(raw, dict) or set(raw) != _ROW_FIELDS:
                        fields = sorted(raw) if isinstance(raw, dict) else type(raw).__name__
                        raise OcrIndexError(f"OCR row {line_no} fields mismatch: {fields}")
                    video_id = raw["video_id"]
                    n = raw["n"]
                    frame_idx = raw["frame_idx"]
                    text = raw["text"]
                    conf = raw["conf"]
                    n_boxes = raw["n_boxes"]
                    if not isinstance(video_id, str) or not video_id.strip():
                        raise OcrIndexError(f"OCR row {line_no} has invalid video_id")
                    if not _plain_int(n) or n < 1:
                        raise OcrIndexError(f"OCR row {line_no} has invalid n")
                    if not _plain_int(frame_idx) or frame_idx < 0:
                        raise OcrIndexError(f"OCR row {line_no} has invalid frame_idx")
                    if not isinstance(text, str):
                        raise OcrIndexError(f"OCR row {line_no} has non-string text")
                    if conf is not None and (
                        isinstance(conf, bool)
                        or not isinstance(conf, (int, float))
                        or not math.isfinite(float(conf))
                        or not 0.0 <= float(conf) <= 1.0
                    ):
                        raise OcrIndexError(f"OCR row {line_no} has invalid conf")
                    if not _plain_int(n_boxes) or n_boxes < 0:
                        raise OcrIndexError(f"OCR row {line_no} has invalid n_boxes")
                    source = (video_id, n)
                    if source in records:
                        raise OcrIndexError(
                            f"duplicate OCR primary identity: video_id={video_id!r}, n={n}"
                        )
                    try:
                        row = resolver.resolve_row(video_id, n)
                    except FrameIdentityError as exc:
                        raise OcrIndexError(f"OCR row {line_no}: {exc}") from exc
                    if row.frame_idx != frame_idx:
                        raise OcrIndexError(
                            f"OCR row {line_no} frame mismatch for {video_id} n={n}: "
                            f"artifact={frame_idx}, authoritative={row.frame_idx}"
                        )
                    records[source] = OcrRecord(
                        video_id=video_id,
                        n=n,
                        text=text,
                        conf=None if conf is None else float(conf),
                        n_boxes=n_boxes,
                        row=row,
                    )
                    if text.strip():
                        nonempty += 1
        except (OSError, UnicodeError) as exc:
            raise OcrIndexError(f"OCR artifact is unreadable: {exc}") from exc

        if len(records) != expected:
            raise OcrIndexError(f"OCR row count mismatch: meta={expected}, parsed={len(records)}")
        if set(records) != authoritative_ids:
            missing = sorted(authoritative_ids - set(records))[:3]
            extra = sorted(set(records) - authoritative_ids)[:3]
            raise OcrIndexError(
                f"OCR/corpus identity coverage mismatch: missing={missing}, extra={extra}"
            )
        parsed_videos = len({record.video_id for record in records.values()})
        if parsed_videos != available:
            raise OcrIndexError(
                f"OCR video count mismatch: meta={available}, parsed={parsed_videos}"
            )
        meta_nonempty = meta.get("total_nonempty")
        if not _plain_int(meta_nonempty) or meta_nonempty != nonempty:
            raise OcrIndexError(
                f"OCR nonempty count mismatch: meta={meta_nonempty!r}, parsed={nonempty}"
            )
        detector = str(meta.get("engine") or "").strip()
        strategy = str(meta.get("recognizer_strategy") or "").strip()
        if not detector:
            raise OcrIndexError("OCR metadata has no engine identity")
        if strategy:
            detector = f"{detector}:{strategy}"
        return cls(
            records=records,
            identity=OcrArtifactIdentity(
                artifact_sha256=actual_sha,
                detector_version=detector,
                schema_version=OCR_ARTIFACT_SCHEMA_VERSION,
                rows=len(records),
                nonempty=nonempty,
            ),
        )

    def search(self, query_text: str, config: OcrSearchConfig) -> list[OcrHit]:
        """Search, retain source occurrences, then bound final candidates."""
        raw = self._bm25.search(
            # BM25Index's documents are already accent-folded; feeding a folded
            # string through its ordinary tokenizer preserves the same tokens.
            tokenize_ocr(query_text),
            top_k=config.top_k,
        )
        by_final: dict[tuple[str, int], list[OcrSourceOccurrence]] = {}
        for rank, lexical in enumerate(raw, start=1):
            record = self._doc_ids[lexical.doc_id]
            occurrence = OcrSourceOccurrence(
                record=record,
                score=float(lexical.score),
                rank=rank,
            )
            by_final.setdefault(occurrence.final_identity, []).append(occurrence)
        aggregated: list[OcrHit] = []
        for occurrences in by_final.values():
            canonical_occurrences = tuple(
                sorted(
                    occurrences,
                    key=lambda item: (item.rank, item.record.source_identity),
                )
            )
            winner = min(
                canonical_occurrences,
                key=lambda item: (-item.score, item.record.source_identity),
            )
            aggregated.append(
                OcrHit(
                    record=winner.record,
                    score=winner.score,
                    rank=winner.rank,
                    occurrences=canonical_occurrences,
                )
            )
        ordered = sorted(
            aggregated,
            key=lambda hit: (-hit.score, hit.record.video_id, hit.record.n),
        )
        video_counts: dict[str, int] = {}
        shot_counts: dict[tuple[str, int], int] = {}
        bounded: list[OcrHit] = []
        for hit in ordered:
            video_id = hit.record.video_id
            shot_key = (video_id, hit.row.shot_id)
            if (
                config.max_per_video is not None
                and video_counts.get(video_id, 0) >= config.max_per_video
            ):
                continue
            if (
                config.max_per_shot is not None
                and shot_counts.get(shot_key, 0) >= config.max_per_shot
            ):
                continue
            bounded.append(hit)
            video_counts[video_id] = video_counts.get(video_id, 0) + 1
            shot_counts[shot_key] = shot_counts.get(shot_key, 0) + 1
        return bounded
