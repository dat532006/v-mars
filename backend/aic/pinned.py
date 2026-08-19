"""Load a ranking that came from the CLI into the review layer, unchanged.

The operator screen's list used to have exactly one source: ``/api/aic/search``.
That is a problem the moment the ranking with the evidence behind it is a *file*
— which is the situation the Round 1 rehearsal left us in. The scored lineage is
produced by ``scripts/aic_search.py`` x3 + ``aic_fuse``, over query files in
**standalone** layout (arm1/arm2 read an EN-only file, arm3 a VI-only one). Hand
the same three arms a merged EN+VI file and the lexical channel silently routes
to Vietnamese on every arm: 6460 of 8100 rows differ and not one of the 81
queries keeps its order. Reviewing that list means reviewing a configuration
nobody ever scored.

So the ranking is pinned rather than re-derived:

    ranked CSV  ->  build_pinned()  ->  the same AicResultItem rows /search emits

Three properties this module exists to guarantee, each of them a refusal rather
than a warning:

* **No retrieval runs.** Nothing here calls ``service.search``; nothing builds
  an encoder. The corpus rows are read for keyframe/timestamp metadata, which
  is the same lookup ``/search`` does *after* it has its results.
* **The layout is declared and checked.** ``query_layout`` must be
  ``"standalone"``. ``"merged"`` is refused with the lineage as the reason,
  because that is the exact mistake that has already happened once.
* **The source is identified by its bytes.** ``source_sha256`` is computed here,
  server-side, and it is what the snapshot's context half is bound to — so a
  ranking pinned from one file cannot be exported after that file changes.

The rank/type checks are not defensive programming for its own sake: a CSV is a
file anyone can edit, and a missing rank silently renumbers a submission.
"""

from __future__ import annotations

import csv
import hashlib
import threading
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from backend.aic.snapshot import pinned_snapshot_id

#: What the arm list of a pinned ranking says. Deliberately not a real arm name:
#: the fused list is not attributable to one arm, and calling it "arm2" would
#: make its snapshot context collide with a real search for the same query.
PINNED_ARM = "cli_pinned"

#: The only query layout whose ranking has ever been scored. See the module
#: docstring; ``merged`` is a different configuration, not a variant of this one.
STANDALONE_LAYOUT = "standalone"

#: Ceiling on rows per query, mirroring ``AIC_RANKED_CSV_MAX_SLOTS``.
MAX_SLOTS = 100

#: Corpus consulted for keyframe ordinals and timestamps when a request
#: names none. The same one the packer validates provenance against, so a
#: pinned row and the packed row resolve to the same picture.
DEFAULT_PINNED_CORPUS = "data/aic_corpus_so400m_reshot"


class PinnedSourceError(ValueError):
    """The source cannot be pinned. Carries the operator-facing reason."""


@dataclass(frozen=True)
class PinnedQuery:
    """One query's pinned ranking, shaped like an ``/api/aic/search`` response."""

    query_id: str
    query_type: str
    snapshot_id: str
    source: str
    source_sha256: str
    results: list[Any] = field(default_factory=list)


def sha256_file(path: Path) -> str:
    """sha256 of a file's bytes, chunked so a large ranking does not load whole."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_source(raw: str, repo_root: Path) -> Path:
    """The ranked CSV named by a request, or ``PinnedSourceError``.

    Pinning names a path and the server then reads it, so this is the one place
    an HTTP request chooses a file on disk. It is confined to ``.csv`` files
    under the repo root — the ranked artifacts live in ``runs/``, and nothing
    outside the checkout is a ranking this review layer should be opening.
    """
    if not raw or not raw.strip():
        raise PinnedSourceError("give a source: the path of the ranked CSV to pin")
    candidate = Path(raw.strip())
    resolved = (candidate if candidate.is_absolute() else repo_root / candidate).resolve()
    try:
        resolved.relative_to(repo_root.resolve())
    except ValueError:
        raise PinnedSourceError(
            f"source must live under the repo root ({repo_root.as_posix()}); got "
            f"{resolved.as_posix()}"
        ) from None
    if resolved.suffix.lower() != ".csv":
        raise PinnedSourceError(f"source must be an aic_ranked_csv file; got {resolved.name!r}")
    if not resolved.is_file():
        raise PinnedSourceError(f"no such ranked CSV: {resolved.as_posix()}")
    return resolved


def read_ranked_csv(path: Path) -> dict[str, list[dict[str, str]]]:
    """Group an aic_ranked_csv by ``query_id``, keeping file order."""
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [
            column
            for column in ("query_id", "rank", "video_id", "frame_id")
            if column not in (reader.fieldnames or [])
        ]
        if missing:
            raise PinnedSourceError(
                f"{path.name} is not an aic_ranked_csv: no {', '.join(missing)} column"
            )
        for row in reader:
            grouped[(row.get("query_id") or "").strip()].append(row)
    if not grouped:
        raise PinnedSourceError(f"{path.name} has no rows")
    return dict(grouped)


def build_pinned(
    service,
    *,
    ranked_csv: Path,
    query_types: dict[str, str],
    corpus_dir: str,
    layout: str,
    source_sha256: str = "",
) -> list[PinnedQuery]:
    """The ranked CSV as review rows, or ``PinnedSourceError``.

    ``service`` is used only for corpus row lookup and the media table — the two
    things ``/search`` also consults *after* retrieval has finished. Retrieval
    itself is never invoked, which the integration tests assert by making
    ``service.search`` raise.
    """
    if layout != STANDALONE_LAYOUT:
        raise PinnedSourceError(
            f"query_layout must be {STANDALONE_LAYOUT!r}, got {layout!r}. The scored "
            f"lineage runs arm1/arm2 on an EN-only query file and arm3 on a VI-only "
            f"one; a merged EN+VI file routes the lexical channel to Vietnamese on "
            f"every arm, which changed 6460 of 8100 rows and left 0 of 81 queries in "
            f"the same order. Pin the ranking built from standalone query files"
        )

    # Imported here rather than at module import: this module is also useful to
    # a script that never touches the API layer.
    from backend.api.aic_routes import _result_item

    source_sha256 = source_sha256 or sha256_file(ranked_csv)
    grouped = read_ranked_csv(ranked_csv)

    unknown = sorted(set(grouped) - set(query_types))
    if unknown:
        raise PinnedSourceError(
            f"{len(unknown)} query id(s) in {ranked_csv.name} are not in the manifest, so "
            f"their task type is unknown: {', '.join(unknown[:5])}"
            f"{' ...' if len(unknown) > 5 else ''}"
        )

    media = service.media()
    pinned: list[PinnedQuery] = []
    for query_id, rows in grouped.items():
        query_type = str(query_types[query_id]).lower()
        if len(rows) > MAX_SLOTS:
            raise PinnedSourceError(
                f"{query_id}: {len(rows)} rows exceeds the {MAX_SLOTS}-slot ceiling"
            )
        try:
            ranks = [int(row["rank"]) for row in rows]
        except (KeyError, ValueError) as exc:
            raise PinnedSourceError(f"{query_id}: unreadable rank: {exc}") from exc
        if ranks != list(range(1, len(rows) + 1)):
            # Checked, not trusted: a gap renumbers the submission silently, and
            # rank order is what the scoring tiers read.
            raise PinnedSourceError(
                f"{query_id}: ranks are not contiguous 1..{len(rows)} (got "
                f"{ranks[:5]}{' ...' if len(ranks) > 5 else ''})"
            )

        items = []
        for row in rows:
            raw = str(row.get("frame_id") or "").strip()
            try:
                frame_ids = [int(part) for part in raw.split(",") if part.strip()]
            except ValueError as exc:
                raise PinnedSourceError(
                    f"{query_id} rank {row.get('rank')}: unreadable frame_id {raw!r}"
                ) from exc
            if not frame_ids:
                raise PinnedSourceError(f"{query_id} rank {row.get('rank')}: empty frame_id")
            if query_type != "trake" and len(frame_ids) != 1:
                raise PinnedSourceError(
                    f"{query_id} rank {row.get('rank')}: {query_type} row has "
                    f"{len(frame_ids)} frames"
                )
            items.append(
                _result_item(
                    service,
                    corpus_dir,
                    media,
                    rank=int(row["rank"]),
                    video_id=(row.get("video_id") or "").strip(),
                    frame_ids=frame_ids,
                    # A pinned row carries no comparable score: fusion scores are
                    # RRF sums whose scale means nothing outside their own run,
                    # and inventing one here would put a number on screen that
                    # the operator could sort by.
                    score=0.0,
                    arms=[PINNED_ARM],
                    arm_ranks={PINNED_ARM: int(row["rank"]) - 1},
                )
            )

        pinned.append(
            PinnedQuery(
                query_id=query_id,
                query_type=query_type,
                snapshot_id=pinned_snapshot_id(
                    query_id=query_id,
                    query_type=query_type,
                    source_sha256=source_sha256,
                    top=len(items),
                ),
                source=ranked_csv.as_posix(),
                source_sha256=source_sha256,
                results=items,
            )
        )
    return pinned


class PinRegistry:
    """Which pinned snapshots this process issued, and from which bytes.

    Process-local and deliberately not persisted. A pinned snapshot asserts
    something about a file on disk, and the only honest answer after a restart
    is "this server did not issue that, pin again" — re-pinning costs about
    fourteen seconds and runs no retrieval, which is far cheaper than exporting
    a ranking whose source has since been rebuilt.

    ``/search`` snapshots are unaffected: they are stateless by design (see
    ``backend/aic/snapshot.py``) so that a restart never invalidates a list an
    operator has spent ten minutes reviewing.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._entries: dict[str, tuple[str, str]] = {}

    def register(self, snapshot: str, source: str, source_sha256: str) -> None:
        with self._lock:
            self._entries[snapshot] = (source, source_sha256)

    def get(self, snapshot: str) -> tuple[str, str] | None:
        with self._lock:
            return self._entries.get(snapshot)

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    def __len__(self) -> int:
        with self._lock:
            return len(self._entries)


#: The one registry the routes consult. Module-level so a restart empties it.
PIN_REGISTRY = PinRegistry()
