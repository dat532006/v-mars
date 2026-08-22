"""AIC retrieval service — the shared core behind the CLI *and* the operator API.

Before T1.1 the whole KIS pipeline (encode → retrieve → slot-fill) lived inside
``scripts/aic_search.py``, so nothing but the CLI could call it: ``grep -rn "aic"
backend/api/`` returned nothing, and the 0.5240 configuration was unreachable
from the UI. This module holds that logic now; ``scripts/aic_search.py`` is a
thin CLI over it and ``backend/api/aic_routes.py`` is a thin HTTP layer over it.
There is exactly one implementation of the retrieval path.

Two layers live here:

* **Pure functions** (``run_query``, ``build_encoder``, ``encode_chunked_query``,
  ``build_answers``, ``build_review_rows``) — moved verbatim from the CLI so its
  default behaviour is bit-for-bit unchanged. Everything stateless.
* **:class:`AicSearchService`** — the long-lived, hot layer. One process loads
  the CLIP tower, the SigLIP2-so400m tower, both corpora, the object index and
  the media-info store *once* and serves many queries. A cold so400m load costs
  ~29.7 s (docs/Reports/_archive/tongketfinaltest.md §4); reloading that per HTTP request
  would make the operator UI unusable.
"""

from __future__ import annotations

import csv
import os
import threading
import time
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from backend.aic.atomic_io import atomic_write_text
from backend.aic.corpus import DEFAULT_CORPUS_DIR, Corpus, load_corpus, load_shot_map
from backend.aic.densify import (
    MAPPED_ONLY_DENSITY_PLAN,
    NeighborSpans,
    SlotFrame,
    fill_slots_dense,
)
from backend.aic.encoder import (
    ClipTextEncoder,
    MultilingualClipTextEncoder,
    SiglipTextEncoder,
    make_text_encoder,
)
from backend.aic.fusion import DEFAULT_RRF_K, DEFAULT_TOP, FusedItem, rrf_detailed
from backend.aic.keyframes import KEYFRAMES_ROOT, btc_keyframe_path, keyframe_url
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR, MediaInfoStore
from backend.aic.objects import DEFAULT_OBJECTS_INDEX_PATH, ObjectIndex
from backend.aic.query_chunk import split_for_context
from backend.aic.retrieval import (
    DEFAULT_LEXICAL_MODE,
    METADATA_BOOST_WEIGHT,
    OBJECT_BOOST_WEIGHT,
    retrieve_candidates,
)
from backend.aic.scoring import KISAnswer, QAAnswer

CANDIDATE_POOL_SIZE = 3000  # generous recall pool fed into the slot builder (H4)
DEFAULT_REVIEW_TOP = 30

# CLIP tokenizes to a 77-token context (SigLIP: 64) and truncates the overflow
# *silently* — a long AIC description loses its tail with no error. ~1.3 tokens
# per word, minus 2 special tokens, so ~55 words is the CLIP danger line. Warn so
# a truncated query is visible rather than a mystery low score (encoder trap #2).
LONG_QUERY_WORD_WARN = 55

# --query-chunking: opt-in fix for the truncation warn_long_query only warns
# about. Measured on the 100 BTC KIS queries with the real tokenizers: 80/100
# exceed CLIP's 77-token context, 97/100 exceed SigLIP's 64, and the raw-VI arm
# overflows 100/100 (docs/Reports/_archive/tongketfinaltest.md §11.2).
#   "off"  (default) - encode whole text, let the tower truncate.
#   "mean" - split into chunks, mean-pool their vectors into one query vector.
#   "max"  - split into chunks, search each and max-pool the per-row cosine
#            score across chunks (backend/aic/retrieval._search_hits).
# The module default stays "off" so the CLI is unchanged; the measured best
# configuration sets "mean" per-arm on the raw-VI arm only (see DEFAULT_ARMS).
QUERY_CHUNKING_MODES = ("off", "mean", "max")
DEFAULT_QUERY_CHUNKING = "off"

REVIEW_FIELDNAMES = [
    "query_id",
    "rank",
    "video_id",
    "frame_id",
    "n",
    "pts_time",
    "keyframe_path",
    "youtube_url",
    "title",
    "answer",
]


# --------------------------------------------------------------------------- #
# Pure pipeline functions (moved verbatim from scripts/aic_search.py)
# --------------------------------------------------------------------------- #
def encode_chunked_query(
    encoder, vector_text: str, mode: str = DEFAULT_QUERY_CHUNKING
) -> np.ndarray | list[np.ndarray]:
    """Encode ``vector_text``, splitting it first when ``mode`` requests chunking.

    ``mode="off"`` is a plain ``encoder.encode_one`` call — unchanged behavior.
    ``"mean"``/``"max"`` require the encoder to expose ``max_content_tokens``/
    ``count_tokens`` (``ClipTextEncoder``, ``SiglipTextEncoder``); a query that
    already fits under budget still returns a single vector either way, so
    chunking mode is a no-op for the ~20% of BTC queries short enough not to
    need it.
    """
    if mode == "off":
        return encoder.encode_one(vector_text)
    if mode not in QUERY_CHUNKING_MODES:
        raise ValueError(
            f"unknown query_chunking mode: {mode!r} (use one of {QUERY_CHUNKING_MODES})"
        )

    max_tokens = getattr(encoder, "max_content_tokens", None)
    count_tokens = getattr(encoder, "count_tokens", None)
    if max_tokens is None or count_tokens is None:
        raise ValueError(
            f"{type(encoder).__name__} does not support --query-chunking "
            "(no max_content_tokens/count_tokens) -- use --query-chunking off"
        )

    chunks = split_for_context(vector_text, max_tokens, count_tokens)
    if len(chunks) == 1:
        return encoder.encode_one(chunks[0])

    vecs = encoder.encode(chunks)
    if mode == "mean":
        pooled = vecs.mean(axis=0)
        norm = np.linalg.norm(pooled)
        return (pooled / norm if norm else pooled).astype(np.float32)
    return list(vecs)  # mode == "max": per-chunk vectors, pooled in retrieve_candidates


def long_query_warning(qid: str, text: str, encoder=None) -> str | None:
    """Return a truncation warning for an over-long query, or ``None``.

    The token budget named in the message comes from the *encoder actually in
    use* when one is given. The previous hard-coded "CLIP truncates at 77
    tokens" text was printed even on so400m runs, where the real context is 64
    — an operator reading the log would calibrate against the wrong number
    (docs/Reports/_archive/tongketfinaltest.md §6.2).
    """
    words = len(text.split())
    if words <= LONG_QUERY_WORD_WARN:
        return None
    budget = getattr(encoder, "max_content_tokens", None)
    tower = type(encoder).__name__ if encoder is not None else "CLIP"
    limit = f"{budget + 2} tokens" if budget is not None else "77 tokens"
    return (
        f"[aic_search] WARNING: {qid} query is {words} words (~>{LONG_QUERY_WORD_WARN}); "
        f"{tower} truncates at {limit} silently — the tail may be dropped. Consider "
        "shortening, splitting, or --query-chunking mean."
    )


def warn_long_query(qid: str, text: str, encoder=None) -> None:
    """Print a warning when a query is long enough that the tower truncates it."""
    message = long_query_warning(qid, text, encoder)
    if message:
        print(message)


def parse_density_plan(raw: str) -> tuple[int, ...]:
    """Parse a comma-separated ``--density-plan`` string, e.g. "1,1,1,2,3"."""
    return tuple(int(x) for x in raw.split(","))


def run_query(
    query_id: str,
    vector_text: str,
    encoder: ClipTextEncoder,
    corpus,
    media: MediaInfoStore,
    spans: NeighborSpans,
    density_plan: tuple[int, ...] = MAPPED_ONLY_DENSITY_PLAN,
    objects: ObjectIndex | None = None,
    lexical_text: str | None = None,
    lexical_mode: str = DEFAULT_LEXICAL_MODE,
    query_chunking: str = DEFAULT_QUERY_CHUNKING,
    boost_weight: float = METADATA_BOOST_WEIGHT,
    object_boost_weight: float = OBJECT_BOOST_WEIGHT,
) -> list[SlotFrame]:
    """Encode ``vector_text`` for CLIP search; boost with ``lexical_text``.

    ``lexical_text`` defaults to ``vector_text`` (ad hoc single-string queries),
    but batch entries pass the Vietnamese side so the metadata boost matches
    BTC's Vietnamese metadata (P1-06/NEW-3). ``query_chunking`` controls how a
    query over the tower's token budget is handled — see
    ``encode_chunked_query``; default "off" preserves today's silent-truncation
    behavior exactly.

    ``boost_weight``/``object_boost_weight`` default to the module constants in
    ``retrieval.py``; they are exposed so the un-ablated weights (P2-05) can be
    swept from the CLI without editing source.
    """
    query_vec = encode_chunked_query(encoder, vector_text, mode=query_chunking)
    candidates = retrieve_candidates(
        query_vec,
        corpus,
        top_k=CANDIDATE_POOL_SIZE,
        query_text=lexical_text if lexical_text is not None else vector_text,
        media=media,
        boost_weight=boost_weight,
        objects=objects,
        object_boost_weight=object_boost_weight,
        lexical_mode=lexical_mode,
    )
    return fill_slots_dense(candidates, spans, density_plan=density_plan)


def run_query_from_vector(
    query_vec: np.ndarray,
    corpus,
    media: MediaInfoStore,
    spans: NeighborSpans,
    density_plan: tuple[int, ...] = MAPPED_ONLY_DENSITY_PLAN,
    objects: ObjectIndex | None = None,
    lexical_text: str | None = None,
    lexical_mode: str = DEFAULT_LEXICAL_MODE,
    boost_weight: float = METADATA_BOOST_WEIGHT,
    object_boost_weight: float = OBJECT_BOOST_WEIGHT,
) -> list[SlotFrame]:
    """Same pipeline as :func:`run_query`, minus the text-encode step (Plan4GB U6).

    ``query_vec`` is already an L2-normalized vector from a precomputed
    :class:`~backend.aic.query_embeddings.QueryEmbeddings` artifact -- no text
    tower is loaded to produce it, which is the whole point on a machine that
    cannot hold SigLIP2-so400m. Skips ``encode_chunked_query`` entirely rather
    than routing through a fake encoder: the cached vector was already pooled
    however the producer chose (its ``query_chunking`` is recorded on the
    artifact), so re-chunking here would be a no-op at best and silently wrong
    at worst.
    """
    candidates = retrieve_candidates(
        query_vec,
        corpus,
        top_k=CANDIDATE_POOL_SIZE,
        query_text=lexical_text or "",
        media=media,
        boost_weight=boost_weight,
        objects=objects,
        object_boost_weight=object_boost_weight,
        lexical_mode=lexical_mode,
    )
    return fill_slots_dense(candidates, spans, density_plan=density_plan)


def build_encoder(kind: str, corpus):
    """Build the query text encoder and reject a corpus/tower space mismatch.

    Searching a corpus with a tower that encodes into a *different* space
    produces plausible-looking but meaningless scores with no crash — the exact
    trap documented in backend/aic/encoder.py, here enforced at the corpus
    boundary. ``kind='auto'`` selects the tower matching ``corpus.embed_space``.
    """
    if kind == "auto":
        encoder = make_text_encoder(corpus.embed_space)
    elif kind == "clip":
        encoder = ClipTextEncoder()
    elif kind == "multilingual":
        encoder = MultilingualClipTextEncoder()
    elif kind == "siglip":
        model_name = corpus.model_name or f"google/{corpus.embed_space}"
        encoder = SiglipTextEncoder(model_name=model_name)
    else:
        raise ValueError(f"unknown encoder kind: {kind!r}")

    if encoder.embed_space != corpus.embed_space:
        raise SystemExit(
            f"[aic_search] FATAL: encoder space {encoder.embed_space!r} != corpus space "
            f"{corpus.embed_space!r}. Searching a corpus with a mismatched text tower yields "
            f"meaningless scores. Use --encoder auto, or re-embed/rebuild so the spaces agree."
        )
    return encoder


def require_vietnamese_capable(encoder, vi_query_ids: list[str]) -> None:
    """Fail loudly if raw-Vietnamese queries are routed to an English-only tower.

    This is the guard that should have stopped the 0.0000 Vietnamese run: an
    English-only CLIP tower silently encodes Vietnamese into the wrong place. If
    any query stayed ``vector_lang=='vi'`` and the tower can't handle it, stop
    rather than submit a zero-scoring run.
    """
    if vi_query_ids and not getattr(encoder, "handles_vietnamese", False):
        raise SystemExit(
            f"[aic_search] FATAL: {len(vi_query_ids)} query(ies) are raw Vietnamese but the "
            f"selected encoder ({type(encoder).__name__}) is English-only. This is the 0.0000 "
            f"failure. Use --encoder auto (multilingual/SigLIP) or --translate. "
            f"First offenders: {', '.join(vi_query_ids[:10])}"
        )


def build_answers(query_type: str, slots: list[SlotFrame]) -> list:
    """Convert generic density-aware slots into the typed Answer for export."""
    if query_type == "qa":
        return [QAAnswer(s.video_id, s.frame_id, "") for s in slots]
    return [KISAnswer(s.video_id, s.frame_id) for s in slots]


def build_review_rows(
    query_id: str,
    slots: list[SlotFrame],
    corpus: Corpus,
    media: MediaInfoStore,
    review_top: int = DEFAULT_REVIEW_TOP,
) -> list[dict]:
    """Build human-review rows for the reviewable slots of one query.

    Only ``offset == 0`` slots (real keyframes, not densify.py interpolated
    frames) have an actual image on disk to look at, so those are the only
    ones offered for review -- everything else gets its answer via fallback
    propagation in ``aic_apply_answers.py``. Rows are drawn from the actual
    submitted slot order, so an (video_id, frame_id) here is always an exact
    match against a row of the real submission CSV.
    """
    rows: list[dict] = []
    for rank, s in enumerate(slots, start=1):
        if len(rows) >= review_top:
            break
        if s.is_interpolated:
            continue
        anchor = corpus.rows[s.anchor_row]
        info = media.get(s.video_id)
        title = info.title if info else ""
        watch_url = info.watch_url if info else ""
        youtube_url = ""
        if watch_url:
            sep = "&" if "?" in watch_url else "?"
            youtube_url = f"{watch_url}{sep}t={int(anchor.pts_time)}s"
        rows.append(
            {
                "query_id": query_id,
                "rank": str(rank),
                "video_id": s.video_id,
                "frame_id": str(s.frame_id),
                "n": str(anchor.n),
                "pts_time": f"{anchor.pts_time:.3f}",
                "keyframe_path": f"Keyframes/{s.video_id}/{anchor.n:03d}.jpg",
                "youtube_url": youtube_url,
                "title": title,
                "answer": "",
            }
        )
    return rows


def write_review_csv(rows: list[dict], out_path: Path | str) -> Path:
    out_path = Path(out_path)
    with atomic_write_text(out_path) as handle:
        writer = csv.DictWriter(handle, fieldnames=REVIEW_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)
    return out_path


# --------------------------------------------------------------------------- #
# Hot service layer
# --------------------------------------------------------------------------- #
DEFAULT_SO400M_CORPUS_DIR = "data/aic_corpus_so400m_reshot"

#: Corpus whose shot grouping the operator path diversifies and centres against.
#: The same one the pack is validated against, and the same one the CLI passes
#: to ``--corpus-dir``: a frame proposed from some *other* corpus's shots can be
#: a frame the provenance gate then refuses as unmapped.
OFFICIAL_CORPUS_ENV = "AIC_OFFICIAL_CORPUS"

#: Never move a frame further than this when centring. Mirrors
#: ``scripts/aic_center_in_shot.DEFAULT_MAX_SHIFT_S``; BTC's shortest KIS/Q&A
#: window is ~4 s, so it has to stay well under one.
DEFAULT_CENTER_MAX_SHIFT_S = 2.0


def official_corpus_dir() -> str:
    """Corpus for shot grouping: ``AIC_OFFICIAL_CORPUS`` if set, else so400m.

    Read per call rather than bound at import, for the reason R6-08 gives about
    the packer: a variable left over in a shell profile must be visible in the
    answer this run gives, not in the answer the process gave when it started.
    """
    return os.environ.get(OFFICIAL_CORPUS_ENV, "").strip() or DEFAULT_SO400M_CORPUS_DIR


#: Where an arm's vector text comes from.
#:   "en" — the English side (operator-typed, or a precomputed VinAI column).
#:          Skipped when no English text is available and NMT is off.
#:   "vi" — the raw Vietnamese, encoded by a Vietnamese-capable tower.
QUERY_SOURCES = ("en", "vi")

#: Where an arm's *lexical* (BM25 metadata) text comes from. This is not a
#: cosmetic knob — it is worth a measurable 0.0020 on arm2.
#:
#: The runs that produced 0.5040/0.5240 fed arm1 and arm2 from the **standalone**
#: ``queries_btc_vi2en_vinai.jsonl``, which contains no ``query_vi`` at all, so
#: ``query_lang.query_texts`` fell back to English for the lexical channel too.
#: Feeding those arms Vietnamese instead (the ``queries_btc_vinai_lexvi.jsonl``
#: merged file) scores 0.4240 rather than 0.4260 on so400m
#: (docs/Reports/_archive/tongketfinaltest.md §5.3), because the metadata boost only
#: really fires when the query tokens are in the same language as BTC's
#: Vietnamese media-info — and the P2-05 ablation showed that boost is worth
#: ~0.004 either way.
#:
#:   "vector" — same text as the vector channel (reproduces the measured runs)
#:   "vi"     — always the raw Vietnamese
#:   "en"     — always the English side
#:   "auto"   — Vietnamese if present, else English (the merged-file behaviour)
LEXICAL_SOURCES = ("vector", "vi", "en", "auto")


@dataclass(frozen=True)
class ArmSpec:
    """One retrieval arm: a corpus, a tower and the knobs measured for it.

    Frozen because an arm's identity is its configuration — the service caches
    corpora/encoders keyed off these fields, and a mutable spec would let a
    cached tower drift away from the corpus it was validated against.
    """

    name: str
    corpus_dir: str
    encoder: str = "auto"
    query_source: str = "en"
    lexical_source: str = "vector"
    use_objects: bool = False
    objects_index: str = str(DEFAULT_OBJECTS_INDEX_PATH)
    query_chunking: str = DEFAULT_QUERY_CHUNKING
    density_plan: tuple[int, ...] = MAPPED_ONLY_DENSITY_PLAN
    lexical_mode: str = DEFAULT_LEXICAL_MODE
    boost_weight: float = METADATA_BOOST_WEIGHT
    object_boost_weight: float = OBJECT_BOOST_WEIGHT
    label: str = ""

    def __post_init__(self) -> None:
        if self.query_source not in QUERY_SOURCES:
            raise ValueError(f"{self.name}: query_source must be one of {QUERY_SOURCES}")
        if self.lexical_source not in LEXICAL_SOURCES:
            raise ValueError(f"{self.name}: lexical_source must be one of {LEXICAL_SOURCES}")
        if self.query_chunking not in QUERY_CHUNKING_MODES:
            raise ValueError(f"{self.name}: query_chunking must be one of {QUERY_CHUNKING_MODES}")


#: The measured best defensible configuration: arm1 `off` + arm2 `off` +
#: arm3 `mean`, cos 0.883, gap 8 s, RRF k=3 → 0.5240 on the canonical GT and a
#: win on all six anti-bias GT variants (docs/Reports/_archive/tongketfinaltest.md §11.2).
DEFAULT_ARMS: tuple[ArmSpec, ...] = (
    ArmSpec(
        name="arm1",
        label="VinAI EN → CLIP + objects",
        corpus_dir=str(DEFAULT_CORPUS_DIR),
        encoder="clip",
        query_source="en",
        lexical_source="vector",
        use_objects=True,
    ),
    ArmSpec(
        name="arm2",
        label="VinAI EN → SigLIP2-so400m",
        corpus_dir=DEFAULT_SO400M_CORPUS_DIR,
        encoder="auto",
        query_source="en",
        lexical_source="vector",
    ),
    ArmSpec(
        name="arm3",
        label="raw VI → SigLIP2-so400m (chunked)",
        corpus_dir=DEFAULT_SO400M_CORPUS_DIR,
        encoder="auto",
        query_source="vi",
        lexical_source="vi",
        query_chunking="mean",
    ),
)


#: Arm that ``trake_search`` runs when the caller names none.
#:
#: TRAKE runs exactly one arm by design (no fusion), so this constant *is* the
#: TRAKE tower. It used to be whichever arm came first — arm1, the English-only
#: OpenAI CLIP tower — purely because ``next(iter(self.arms))`` returns insertion
#: order. Measured on the 25 real TRAKE queries (Plan32 §1.3), moving to the
#: SigLIP2-so400m corpus lifts mean Final 0.0448 -> 0.0656 with **no regression
#: on any narrow-window GT variant**, which is the accept rule
#: ``scripts/aic_eval_matrix.py`` enforces:
#:
#:     run       canonical   kf f4   mid f4   rnd f4
#:     arm1         0.0448  0.0448   0.0000   0.0352
#:     arm2         0.0656  0.0656   0.0000   0.0352   ACCEPT (wins narrow)
#:
#: Falls back to the first configured arm if this name is absent.
DEFAULT_TRAKE_ARM = "arm2"


@dataclass
class ArmResult:
    """Outcome of running one arm — success or a named, non-fatal failure."""

    name: str
    label: str
    ok: bool
    slots: list[SlotFrame] = field(default_factory=list)
    elapsed_s: float = 0.0
    vector_text: str = ""
    vector_lang: str = ""
    lexical_text: str = ""
    chunking: str = DEFAULT_QUERY_CHUNKING
    warnings: list[str] = field(default_factory=list)
    error: str = ""
    skipped_reason: str = ""

    @property
    def ranked(self) -> list[tuple[str, str]]:
        """The arm's answer list in the exact identity fusion keys on."""
        return [(s.video_id, str(s.frame_id)) for s in self.slots]


@dataclass
class SearchOutcome:
    """A fused operator search: the ranked list plus everything needed to trust it."""

    query_id: str
    query_vi: str
    query_en: str
    fused: list[FusedItem]
    arms: list[ArmResult]
    k: int
    top: int
    elapsed_s: float
    translation_source: str = "none"
    warnings: list[str] = field(default_factory=list)

    @property
    def arms_ok(self) -> list[str]:
        return [a.name for a in self.arms if a.ok]

    @property
    def arms_failed(self) -> list[str]:
        return [a.name for a in self.arms if not a.ok]

    @property
    def degraded(self) -> bool:
        """True when any requested arm did not contribute.

        A fused list built from 2 of 3 arms is **not** the 0.5240 configuration.
        The operator has to see that, or a quiet model-load failure at 2 a.m.
        looks exactly like a good run.
        """
        return bool(self.arms_failed)


@dataclass
class TrakeOutcome:
    """One TRAKE search: the ranked event tuples plus how they were produced.

    Deliberately not a :class:`SearchOutcome`: TRAKE is a two-stage pipeline
    over one video's alignment path, not a fusion of ranked frame lists, and
    pretending otherwise would put an empty ``fused`` list in front of the
    operator alongside a ``degraded`` flag that means nothing here.
    """

    query_id: str
    events: list[str]
    answers: list = field(default_factory=list)  # list[TrakeAnswer]
    arm: str = ""
    corpus_dir: str = ""
    elapsed_s: float = 0.0
    warnings: list[str] = field(default_factory=list)


class TranslationUnavailable(RuntimeError):
    """Raised when English text is required but no source can provide it."""


class AicSearchService:
    """Long-lived holder of corpora, towers and indexes for the operator API.

    Thread-safety: loads are serialized behind ``_load_lock`` so two concurrent
    first-requests cannot build the same 817 MB corpus twice. Each encoder gets
    its own lock around ``encode`` — the towers lazily materialize torch modules
    on first use, and that initialization is not re-entrant. Corpus search
    itself is a read-only NumPy matmul and needs no lock.
    """

    def __init__(
        self,
        arms: tuple[ArmSpec, ...] = DEFAULT_ARMS,
        *,
        media_dir: str = str(DEFAULT_MEDIA_INFO_DIR),
        verify_hash: bool = True,
        translations: dict[str, str] | None = None,
    ) -> None:
        self.arms = {arm.name: arm for arm in arms}
        self.media_dir = media_dir
        self.verify_hash = verify_hash
        self._load_lock = threading.RLock()
        self._corpora: dict[str, Corpus] = {}
        self._spans: dict[str, NeighborSpans] = {}
        self._video_rows: dict[str, dict[str, list]] = {}
        self._frame_rows: dict[str, dict[tuple[str, int], object]] = {}
        self._objects: dict[str, ObjectIndex] = {}
        # Shot grouping and shot centres, per corpus. Both read `rows.jsonl`
        # only -- never `features.npy` -- so holding them costs a few MB and
        # saves re-reading 177,321 rows on every search of a 24-query round.
        self._shot_maps: dict[str, dict[tuple[str, int], int]] = {}
        self._shot_centers: dict[tuple[str, float], dict[tuple[str, int], int]] = {}
        self._encoders: dict[tuple[str, str], object] = {}
        self._encoder_locks: dict[tuple[str, str], threading.Lock] = {}
        self._media: MediaInfoStore | None = None
        # VI -> EN memo. Seeded from a precomputed column (T2) and extended by
        # operator-typed English, so re-running a tweaked query never re-pays
        # the 11.5 s/query NMT cost for a sentence already translated.
        self._translations: dict[str, str] = dict(translations or {})
        self._nmt = None
        self._nmt_lock = threading.Lock()
        self.load_errors: dict[str, str] = {}

    # -- resource loading --------------------------------------------------- #
    def media(self) -> MediaInfoStore:
        with self._load_lock:
            if self._media is None:
                self._media = MediaInfoStore.load(self.media_dir)
            return self._media

    def corpus(self, corpus_dir: str) -> Corpus:
        with self._load_lock:
            if corpus_dir not in self._corpora:
                corpus = load_corpus(corpus_dir, verify_hash=self.verify_hash)
                self._corpora[corpus_dir] = corpus
                self._spans[corpus_dir] = NeighborSpans.from_corpus(corpus)
                # Two lookup indexes built once per corpus. Without them every
                # result row and every frame-context call re-scans 177,321 rows,
                # which turns a 100-slot response into ~100 linear scans.
                by_video: dict[str, list] = {}
                by_frame: dict[tuple[str, int], object] = {}
                for row in corpus.rows:
                    by_video.setdefault(row.video_id, []).append(row)
                    by_frame[(row.video_id, row.frame_idx)] = row
                for rows in by_video.values():
                    rows.sort(key=lambda r: r.n)
                self._video_rows[corpus_dir] = by_video
                self._frame_rows[corpus_dir] = by_frame
            return self._corpora[corpus_dir]

    def spans(self, corpus_dir: str) -> NeighborSpans:
        self.corpus(corpus_dir)
        return self._spans[corpus_dir]

    def shot_map(self, corpus_dir: str) -> dict[tuple[str, int], int]:
        """``{(video_id, frame_idx): shot_id}`` for one corpus, loaded once.

        Deliberately not routed through :meth:`corpus`: ``load_shot_map`` reads
        ``rows.jsonl`` alone, and asking for shot identity must not drag an
        817 MB feature matrix into memory behind the caller's back.
        """
        with self._load_lock:
            if corpus_dir not in self._shot_maps:
                self._shot_maps[corpus_dir] = load_shot_map(corpus_dir)
            return self._shot_maps[corpus_dir]

    def shot_centers(
        self, corpus_dir: str, *, max_shift_s: float = DEFAULT_CENTER_MAX_SHIFT_S
    ) -> dict[tuple[str, int], int]:
        """``{(video_id, frame_idx): safer frame_idx}`` -- the centring proposal.

        Same map ``scripts/aic_center_in_shot`` writes into a CSV on the CLI
        path. Here it stays a *map*: the UI shows it as a suggestion beside the
        engine's frame and only a human's click can make it the exported frame,
        which is the difference that keeps the 44 duplicate slots of Round 1
        from being reachable at all (F3).
        """
        from scripts.aic_center_in_shot import shot_centers as _centers

        key = (corpus_dir, float(max_shift_s))
        with self._load_lock:
            if key not in self._shot_centers:
                try:
                    self._shot_centers[key] = _centers(corpus_dir, max_shift_s=max_shift_s)
                except SystemExit as exc:
                    # `aic_center_in_shot` is a CLI module and reports a missing
                    # corpus the way a CLI should — by exiting. Inside a request
                    # that is not an error message, it is a `BaseException` that
                    # walks past every `except Exception` between here and the
                    # server loop. Translated at the boundary so a corpus that
                    # is not on this machine costs a warning, not the search
                    # path, on the one night that path matters.
                    raise ValueError(str(exc)) from exc
            return self._shot_centers[key]

    def default_corpus_dir(self) -> str:
        """Corpus used for frame lookups when the caller names none.

        Prefers one that is already resident, so a review click does not load a
        second 817 MB matrix just to read a ``pts_time``; falls back to the
        first configured arm. Never returns a directory outside ``self.arms``.
        """
        for arm in self.arms.values():
            if arm.corpus_dir in self._corpora:
                return arm.corpus_dir
        if not self.arms:
            raise RuntimeError("service has no arms configured")
        return next(iter(self.arms.values())).corpus_dir

    def video_rows(self, corpus_dir: str) -> dict[str, list]:
        self.corpus(corpus_dir)
        return self._video_rows[corpus_dir]

    def frame_row(self, corpus_dir: str, video_id: str, frame_idx: int):
        """The corpus row for an exact ``(video_id, frame_idx)``, or ``None``."""
        self.corpus(corpus_dir)
        return self._frame_rows[corpus_dir].get((video_id, frame_idx))

    def objects(self, index_path: str) -> ObjectIndex:
        with self._load_lock:
            if index_path not in self._objects:
                self._objects[index_path] = ObjectIndex.load(
                    index_path, verify_hash=self.verify_hash
                )
            return self._objects[index_path]

    def encoder(self, arm: ArmSpec):
        key = (arm.encoder, arm.corpus_dir)
        with self._load_lock:
            if key not in self._encoders:
                self._encoders[key] = build_encoder(arm.encoder, self.corpus(arm.corpus_dir))
                self._encoder_locks[key] = threading.Lock()
            return self._encoders[key]

    def _encoder_lock(self, arm: ArmSpec) -> threading.Lock:
        self.encoder(arm)
        return self._encoder_locks[(arm.encoder, arm.corpus_dir)]

    def warmup(self, arm_names: list[str] | None = None) -> dict[str, str]:
        """Eagerly load everything the named arms need; return per-arm errors.

        Called at API startup so the first operator query does not pay the
        ~29.7 s so400m load. Failures are recorded, not raised: one broken arm
        must not stop the other two from serving.
        """
        errors: dict[str, str] = {}
        names = arm_names if arm_names is not None else list(self.arms)
        self.media()
        for name in names:
            arm = self.arms.get(name)
            if arm is None:
                errors[name] = f"unknown arm {name!r}"
                continue
            try:
                self.corpus(arm.corpus_dir)
                if arm.use_objects:
                    self.objects(arm.objects_index)
                encoder = self.encoder(arm)
                # Force the lazy torch/transformers load now, not on the first
                # operator keystroke. A one-token encode is the cheapest way to
                # prove the weights actually resolve offline.
                with self._encoder_lock(arm):
                    encoder.encode_one("warmup")
            except Exception as exc:  # noqa: BLE001 - reported, never swallowed
                errors[name] = f"{type(exc).__name__}: {exc}"
        self.load_errors = errors
        return errors

    def _encoder_weights_loaded(self, arm: ArmSpec) -> bool:
        """Are this arm's text-tower weights actually in RAM? (R6-09)

        This used to be ``(arm.encoder, arm.corpus_dir) in self._encoders`` —
        "has a wrapper object been cached", which is not the same question. All
        three towers construct lazily (``self._model = None`` in ``__init__``,
        weights resolved in ``_ensure_loaded``), and ``self.encoder(arm)`` caches
        the wrapper *before* anything tries to load it. So the flag read ``true``
        from the moment the arm was first touched, whether or not the weights
        existed.

        Round 6 measured both sides on one machine: with the weights missing,
        3/3 arms reported ``encoder_loaded: true`` and 0/3 could serve a query;
        with the weights present, 3/3 true and 3/3 worked. A field with the same
        value in both states carries no information — and it is the field
        runbook §1's go/no-go gate and the UI's "N/3 towers hot" line both read,
        so the light was green on a dead machine.

        A recorded ``load_error`` also forces false: an arm that raised during
        warmup is not ready no matter what the wrapper's internals say.
        """
        if self.load_errors.get(arm.name):
            return False
        encoder = self._encoders.get((arm.encoder, arm.corpus_dir))
        if encoder is None:
            return False
        # Unknown/foreign encoder types (test stubs) have no _model attribute;
        # treat "constructed and no error" as loaded for them rather than
        # reporting a permanent false.
        return getattr(encoder, "_model", "no-such-attr") is not None

    def status(self) -> dict:
        """Snapshot of what is hot right now — surfaced by ``GET /api/aic/status``."""
        return {
            "arms": [
                {
                    "name": arm.name,
                    "label": arm.label,
                    "corpus_dir": arm.corpus_dir,
                    "encoder": arm.encoder,
                    "query_source": arm.query_source,
                    "query_chunking": arm.query_chunking,
                    "use_objects": arm.use_objects,
                    "corpus_loaded": arm.corpus_dir in self._corpora,
                    "encoder_loaded": self._encoder_weights_loaded(arm),
                    "load_error": self.load_errors.get(arm.name, ""),
                }
                for arm in self.arms.values()
            ],
            "corpora": {
                corpus_dir: {
                    "rows": len(corpus.rows),
                    "dim": corpus.dim,
                    "embed_space": corpus.embed_space,
                    "model_name": corpus.model_name,
                    "videos": len({r.video_id for r in corpus.rows}),
                }
                for corpus_dir, corpus in self._corpora.items()
            },
            "objects_loaded": sorted(self._objects),
            "media_videos": len(self._media) if self._media is not None else 0,
            "translations_cached": len(self._translations),
            "nmt_loaded": self._nmt is not None,
            "verify_hash": self.verify_hash,
        }

    # -- translation -------------------------------------------------------- #
    def seed_translations(self, mapping: dict[str, str]) -> int:
        """Add VI→EN pairs to the cache; returns the new cache size."""
        for vi, en in mapping.items():
            vi, en = (vi or "").strip(), (en or "").strip()
            if vi and en:
                self._translations[vi] = en
        return len(self._translations)

    def translate(self, query_vi: str, *, allow_nmt: bool = False) -> tuple[str, str]:
        """Resolve English text for ``query_vi``; returns ``(text, source)``.

        Order is deliberately cheapest-first (Plan32GB §2.4): the cache is free,
        the NMT is 11.5 s/query on this CPU. ``allow_nmt=False`` raises rather
        than quietly paying that cost inside an interactive request.
        """
        key = (query_vi or "").strip()
        if not key:
            return "", "none"
        if key in self._translations:
            return self._translations[key], "cache"
        if not allow_nmt:
            raise TranslationUnavailable(
                "no English text for this query: type it in the query_en box, or "
                "enable NMT for this request (≈11.5 s/query on this CPU)"
            )
        with self._nmt_lock:
            if self._nmt is None:
                from backend.aic.translate import VinaiTranslator

                self._nmt = VinaiTranslator()
            english = self._nmt.translate(key)
        self._translations[key] = english
        return english, "nmt"

    # -- retrieval ---------------------------------------------------------- #
    def run_arm(
        self,
        arm: ArmSpec,
        *,
        query_vi: str,
        query_en: str,
        query_id: str = "q_ui",
    ) -> ArmResult:
        """Run one arm. Never raises: a broken arm comes back ``ok=False``."""
        started = time.perf_counter()
        result = ArmResult(name=arm.name, label=arm.label or arm.name, ok=False)
        result.chunking = arm.query_chunking

        if arm.query_source == "en":
            vector_text, vector_lang = query_en, "en"
        else:
            vector_text, vector_lang = query_vi, "vi"
        # See LEXICAL_SOURCES: the default "vector" reproduces the standalone
        # query files the 0.5240 evidence was produced from. Choosing Vietnamese
        # here instead is a defensible design (BTC metadata is Vietnamese) but it
        # is a *different measured number*, so it has to be an explicit choice.
        if arm.lexical_source == "vi":
            lexical_text = query_vi
        elif arm.lexical_source == "en":
            lexical_text = query_en
        elif arm.lexical_source == "auto":
            lexical_text = query_vi or query_en
        else:
            lexical_text = vector_text
        result.vector_text = vector_text
        result.vector_lang = vector_lang
        result.lexical_text = lexical_text

        if not vector_text:
            result.skipped_reason = (
                "no English text available (type query_en, or enable NMT)"
                if arm.query_source == "en"
                else "no Vietnamese text given"
            )
            result.error = result.skipped_reason
            return result

        try:
            corpus = self.corpus(arm.corpus_dir)
            spans = self.spans(arm.corpus_dir)
            media = self.media()
            objects = self.objects(arm.objects_index) if arm.use_objects else None
            encoder = self.encoder(arm)
            if vector_lang == "vi":
                require_vietnamese_capable(encoder, [query_id])
            warning = long_query_warning(query_id, vector_text, encoder)
            if warning:
                result.warnings.append(warning)
            with self._encoder_lock(arm):
                result.slots = run_query(
                    query_id,
                    vector_text,
                    encoder,
                    corpus,
                    media,
                    spans,
                    arm.density_plan,
                    objects,
                    lexical_text=lexical_text,
                    lexical_mode=arm.lexical_mode,
                    query_chunking=arm.query_chunking,
                    boost_weight=arm.boost_weight,
                    object_boost_weight=arm.object_boost_weight,
                )
            result.ok = True
        except BaseException as exc:  # noqa: BLE001 - build_encoder raises SystemExit
            result.error = f"{type(exc).__name__}: {exc}"
        result.elapsed_s = time.perf_counter() - started
        return result

    def search(
        self,
        *,
        query_vi: str = "",
        query_en: str = "",
        arm_names: list[str] | None = None,
        k: int = DEFAULT_RRF_K,
        top: int = DEFAULT_TOP,
        query_id: str = "q_ui",
        chunking_override: str | None = None,
        allow_nmt: bool = False,
    ) -> SearchOutcome:
        """Run the requested arms and fuse them — the operator's one call."""
        started = time.perf_counter()
        query_vi = (query_vi or "").strip()
        query_en = (query_en or "").strip()
        warnings: list[str] = []

        names = arm_names if arm_names else list(self.arms)
        unknown = [n for n in names if n not in self.arms]
        if unknown:
            raise ValueError(f"unknown arm(s): {', '.join(unknown)}")
        specs = [self.arms[n] for n in names]
        if chunking_override is not None:
            if chunking_override not in QUERY_CHUNKING_MODES:
                raise ValueError(f"query_chunking must be one of {QUERY_CHUNKING_MODES}")
            specs = [replace(spec, query_chunking=chunking_override) for spec in specs]

        translation_source = "typed" if query_en else "none"
        if not query_en and query_vi and any(s.query_source == "en" for s in specs):
            try:
                query_en, translation_source = self.translate(query_vi, allow_nmt=allow_nmt)
            except TranslationUnavailable as exc:
                translation_source = "unavailable"
                warnings.append(str(exc))
        elif query_en:
            # Typed English is ground truth for this query from now on.
            #
            # The server cannot tell a human's English from a machine's, so this
            # trusts the caller to send a pair that actually belongs together.
            # The operator UI used to break that: it wrote NMT output into the
            # same box the operator types in, so editing only the Vietnamese
            # sent (new VI, old EN) and cached it here as if asserted by a
            # human. The UI now drops a machine translation whose Vietnamese has
            # changed (`frontend/src/aic/exportGate.ts:englishToSend`). A later
            # search for the same Vietnamese overwrites the entry, so a bad pair
            # is corrigible rather than sticky.
            self.seed_translations({query_vi: query_en} if query_vi else {})

        results = [
            self.run_arm(spec, query_vi=query_vi, query_en=query_en, query_id=query_id)
            for spec in specs
        ]
        ok_results = [r for r in results if r.ok]
        fused = rrf_detailed(
            [r.ranked for r in ok_results],
            k=k,
            top=top,
            names=[r.name for r in ok_results],
        )
        if not ok_results:
            warnings.append("no arm produced results — the fused list is empty")
        elif len(ok_results) < len(results):
            warnings.append(
                f"DEGRADED: {len(ok_results)}/{len(results)} arms contributed "
                f"({', '.join(r.name for r in results if not r.ok)} unavailable). "
                "This is not the 0.5240 configuration."
            )

        return SearchOutcome(
            query_id=query_id,
            query_vi=query_vi,
            query_en=query_en,
            fused=fused,
            arms=results,
            k=k,
            top=top,
            elapsed_s=time.perf_counter() - started,
            translation_source=translation_source,
            warnings=warnings,
        )

    def trake_search(
        self,
        *,
        events: list[str],
        arm_name: str | None = None,
        query_id: str = "q_ui",
        stage1_videos: int = 50,
        hedge_second_video: bool = True,
        ranking: str = "hamming",
    ) -> TrakeOutcome:
        """Rank event tuples for a TRAKE query, on the hot corpus and tower.

        Wiring only: the pipeline itself is ``scripts/aic_trake.run_trake_query``
        (two-stage video selection + windowed per-event candidates + Hamming
        hedge), unchanged and covered by ``tests/test_aic_trake*.py``. What was
        missing was any way to reach it other than the CLI — one of the three
        official task types had no operator path at all (R03).

        The import is local because ``scripts/aic_trake`` pulls the CLI's
        argparse/encoder imports, which no other route needs.
        """
        from scripts.aic_trake import run_trake_query

        started = time.perf_counter()
        events = [e.strip() for e in events if e.strip()]
        if len(events) < 2:
            raise ValueError("a TRAKE query needs at least 2 event descriptions, in order")

        default_arm = (
            DEFAULT_TRAKE_ARM if DEFAULT_TRAKE_ARM in self.arms else next(iter(self.arms), "")
        )
        name = arm_name or default_arm
        arm = self.arms.get(name)
        if arm is None:
            raise ValueError(f"unknown arm(s): {name}")

        corpus = self.corpus(arm.corpus_dir)
        encoder = self.encoder(arm)
        warnings: list[str] = []
        if arm.query_source == "vi":
            require_vietnamese_capable(encoder, [query_id])
        for index, text in enumerate(events, start=1):
            warning = long_query_warning(f"{query_id}[event {index}]", text, encoder)
            if warning:
                warnings.append(warning)

        with self._encoder_lock(arm):
            answers = run_trake_query(
                events,
                encoder,
                corpus,
                self.video_rows(arm.corpus_dir),
                stage1_videos=stage1_videos,
                hedge_second_video=hedge_second_video,
                ranking=ranking,
                spans=self.spans(arm.corpus_dir),
            )
        if not answers:
            warnings.append("no video aligned to this event sequence — the tuple list is empty")

        return TrakeOutcome(
            query_id=query_id,
            events=events,
            answers=answers,
            arm=arm.name,
            corpus_dir=arm.corpus_dir,
            elapsed_s=time.perf_counter() - started,
            warnings=warnings,
        )

    # -- frame review ------------------------------------------------------- #
    def frame_context(
        self, video_id: str, frame_idx: int, *, neighbors: int = 4, corpus_dir: str | None = None
    ) -> dict:
        """Everything the operator needs to judge one candidate frame.

        BTC keyframe images are **not** present in this checkout
        (``data/keyframes`` is missing), so ``keyframe_available`` is false and
        review runs on the YouTube deep link instead: ``media-info`` carries a
        ``watch_url`` for all 873 videos, and ``pts_time`` turns it into a
        timestamped link to the exact moment.

        ``corpus_dir`` defaults to :meth:`default_corpus_dir` — a corpus this
        service is configured for — not the global ``DEFAULT_CORPUS_DIR``. The
        route allow-lists ``corpus_dir`` against the same arm set, so the two
        cannot disagree about which corpora are reachable.
        """
        corpus_dir = corpus_dir or self.default_corpus_dir()
        media = self.media()

        rows = self.video_rows(corpus_dir).get(video_id)
        if not rows:
            raise KeyError(f"video {video_id!r} is not in corpus {corpus_dir}")
        exact = next((i for i, r in enumerate(rows) if r.frame_idx == frame_idx), None)
        if exact is None:
            # An interpolated frame_id has no row of its own; anchor on the
            # nearest real keyframe so the operator still gets context.
            exact = min(range(len(rows)), key=lambda i: abs(rows[i].frame_idx - frame_idx))
        lo = max(0, exact - neighbors)
        hi = min(len(rows), exact + neighbors + 1)

        info = media.get(video_id)

        def _row(row, is_target: bool) -> dict:
            watch = info.watch_url if info else ""
            youtube_url = ""
            if watch:
                sep = "&" if "?" in watch else "?"
                youtube_url = f"{watch}{sep}t={int(row.pts_time)}s"
            image_url = keyframe_url(row.video_id, row.n)
            return {
                "video_id": row.video_id,
                "frame_id": row.frame_idx,
                "n": row.n,
                "pts_time": round(row.pts_time, 3),
                "shot_id": row.shot_id,
                "is_target": is_target,
                "keyframe_path": btc_keyframe_path(row.video_id, row.n),
                # Same helper the search rows and the /keyframe route use, so
                # the panel can never claim an image the server would 404.
                "keyframe_url": image_url,
                "keyframe_available": bool(image_url),
                "youtube_url": youtube_url,
            }

        return {
            "video_id": video_id,
            "frame_id": frame_idx,
            "exact_match": rows[exact].frame_idx == frame_idx,
            "corpus_dir": corpus_dir,
            "target": _row(rows[exact], True),
            "neighbors": [_row(r, i == exact) for i, r in enumerate(rows[lo:hi], start=lo)],
            "media": {
                "title": info.title if info else "",
                "author": info.author if info else "",
                "publish_date": info.publish_date_raw if info else "",
                "watch_url": info.watch_url if info else "",
                "thumbnail_url": info.thumbnail_url if info else "",
                "length": info.length if info else None,
                "description": (info.description[:600] if info else ""),
            },
            "keyframes_dir_present": KEYFRAMES_ROOT.exists(),
        }
