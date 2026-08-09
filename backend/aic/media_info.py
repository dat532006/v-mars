"""Media-info (YouTube metadata) loader.

Parses ``media-info/<video>.json`` provided by BTC. Metadata is a scoring
weapon: many queries are only solvable with channel/title/description/date
signals (rules section 3 + trainer notes). This module normalizes it into a
searchable form and — critically — tolerates videos with **no** metadata file,
which the rules explicitly warn can happen.

Fields present in batch 1::

    author, channel_id, channel_url, description, keywords[],
    length, publish_date (DD/MM/YYYY), thumbnail_url, title, watch_url
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from backend.aic.lexical import BM25Index

DEFAULT_MEDIA_INFO_DIR = Path("data/media-info-aic25-b1/media-info")


def parse_publish_date(raw: str | None) -> date | None:
    """Parse a ``DD/MM/YYYY`` publish date; return None if absent/unparseable."""
    if not raw:
        return None
    parts = raw.strip().split("/")
    if len(parts) != 3:
        return None
    try:
        day, month, year = (int(p) for p in parts)
        return date(year, month, day)
    except (ValueError, TypeError):
        return None


@dataclass
class MediaInfo:
    """Normalized metadata for one video (all fields optional)."""

    video_id: str
    author: str = ""
    channel_id: str = ""
    channel_url: str = ""
    description: str = ""
    keywords: list[str] = field(default_factory=list)
    length: int | None = None
    publish_date: date | None = None
    publish_date_raw: str = ""
    thumbnail_url: str = ""
    title: str = ""
    watch_url: str = ""

    @property
    def search_text(self) -> str:
        """Concatenated text used for lexical metadata boosting."""
        parts = [self.title, self.author, self.description, " ".join(self.keywords)]
        return " ".join(p for p in parts if p).strip()

    @classmethod
    def from_json(cls, video_id: str, data: dict) -> MediaInfo:
        length_raw = data.get("length")
        try:
            length = int(length_raw) if length_raw is not None else None
        except (ValueError, TypeError):
            length = None
        raw_date = data.get("publish_date", "") or ""
        keywords = data.get("keywords") or []
        if not isinstance(keywords, list):
            keywords = [str(keywords)]
        return cls(
            video_id=video_id,
            author=str(data.get("author", "") or ""),
            channel_id=str(data.get("channel_id", "") or ""),
            channel_url=str(data.get("channel_url", "") or ""),
            description=str(data.get("description", "") or ""),
            keywords=[str(k) for k in keywords],
            length=length,
            publish_date=parse_publish_date(raw_date),
            publish_date_raw=str(raw_date),
            thumbnail_url=str(data.get("thumbnail_url", "") or ""),
            title=str(data.get("title", "") or ""),
            watch_url=str(data.get("watch_url", "") or ""),
        )


class MediaInfoStore:
    """All media-info for the corpus; videos without metadata simply absent."""

    def __init__(self, infos: dict[str, MediaInfo], corrupt_files: list[str] | None = None) -> None:
        self.infos = infos
        # Files that failed to parse — surfaced for reporting instead of a silent
        # skip (P2-04). Empty for a clean load.
        self.corrupt_files: list[str] = corrupt_files or []
        self._bm25: BM25Index | None = None

    @property
    def bm25(self) -> BM25Index:
        """BM25 index over every video's ``search_text``, built once on demand.

        Lazy because building it tokenizes all 873 documents, which is wasted
        work for callers that only ever do ``get(video_id)`` (the review sheet
        builder, the corpus report). Retrieval touches it once per process.
        """
        if self._bm25 is None:
            self._bm25 = BM25Index({vid: info.search_text for vid, info in self.infos.items()})
        return self._bm25

    @classmethod
    def load(
        cls, media_dir: Path | str | Sequence[Path | str] = DEFAULT_MEDIA_INFO_DIR
    ) -> MediaInfoStore:
        """Load media-info from one directory, or several (multi-batch — A7 fix).

        Each directory must exist (a typo'd path fails loudly rather than
        silently yielding an empty/partial store). A ``video_id`` present in more
        than one directory is a **collision error** (P2-04), consistent with
        ``corpus.concat_corpora`` — real AIC video ids are globally unique across
        batches, so a duplicate means two batches shipped the same video and
        silently overriding one would lose provenance. Corrupt files are counted
        in ``corrupt_files`` rather than skipped silently.
        """
        dirs = [media_dir] if isinstance(media_dir, (str, Path)) else list(media_dir)
        infos: dict[str, MediaInfo] = {}
        corrupt: list[str] = []
        for one_dir in dirs:
            one_dir = Path(one_dir)
            if not one_dir.exists():
                raise FileNotFoundError(f"media-info dir not found: {one_dir}")
            for json_path in sorted(one_dir.glob("*.json")):
                video_id = json_path.stem
                try:
                    data = json.loads(json_path.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    corrupt.append(str(json_path))
                    continue
                if video_id in infos:
                    raise ValueError(
                        f"duplicate video_id across media-info dirs: {video_id!r} "
                        f"(second at {json_path})"
                    )
                infos[video_id] = MediaInfo.from_json(video_id, data)
        return cls(infos, corrupt_files=corrupt)

    def __len__(self) -> int:
        return len(self.infos)

    def __contains__(self, video_id: str) -> bool:
        return video_id in self.infos

    def get(self, video_id: str) -> MediaInfo | None:
        return self.infos.get(video_id)
