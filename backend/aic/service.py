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
  ~29.7 s (docs/Reports/Round1/_archive/tongketfinaltest.md §4); reloading that per HTTP request
  would make the operator UI unusable.
"""

from __future__ import annotations

import csv
import logging
import os
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from backend.aic.atomic_io import atomic_write_text
from backend.aic.corpus import (
    DEFAULT_CORPUS_DIR,
    LEGACY_EMBED_SPACE,
    Corpus,
    CorpusRow,
    load_corpus,
    load_shot_map,
)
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
from backend.aic.frame_identity import AuthoritativeFrameResolver
from backend.aic.fusion import DEFAULT_RRF_K, DEFAULT_TOP, FusedItem, rrf_detailed
from backend.aic.keyframes import btc_keyframe_path, keyframe_url, keyframes_root
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR, MediaInfoStore
from backend.aic.objects import DEFAULT_OBJECTS_INDEX_PATH, ObjectIndex
from backend.aic.ocr_channel import merge_ocr_candidates
from backend.aic.ocr_gate import (
    is_text_bearing_query,
    load_ocr_text_gate_contract,
    ocr_query_text,
)
from backend.aic.ocr_index import (
    DEFAULT_OCR_ARTIFACT,
    DEFAULT_OCR_META,
    OcrArtifactIdentity,
    OcrHit,
    OcrIndex,
    OcrIndexError,
    OcrSearchConfig,
)
from backend.aic.ocr_provenance import canonical_ocr_provenance
from backend.aic.query_chunk import split_for_context
from backend.aic.query_lang import event_texts
from backend.aic.request_embeddings import RequestEmbeddingCache
from backend.aic.retrieval import (
    DEFAULT_LEXICAL_MODE,
    METADATA_BOOST_WEIGHT,
    OBJECT_BOOST_WEIGHT,
    retrieve_candidates,
)
from backend.aic.scoring import KISAnswer, QAAnswer
from backend.aic.search_v2.interfaces import (
    RAW_AUTHORITATIVE_STATUSES,
    InterfaceLockError,
    RetrievalBundleV1,
    build_retrieval_bundle_v1,
)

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
# overflows 100/100 (docs/Reports/Round1/_archive/tongketfinaltest.md §11.2).
#   "off"  (default) - encode whole text, let the tower truncate.
#   "mean" - split into chunks, mean-pool their vectors into one query vector.
#   "max"  - split into chunks, search each and max-pool the per-row cosine
#            score across chunks (backend/aic/retrieval._search_hits).
# The module default stays "off" so the CLI is unchanged; the measured best
# configuration sets "mean" per-arm on the raw-VI arm only (see DEFAULT_ARMS).
QUERY_CHUNKING_MODES = ("off", "mean", "max")
DEFAULT_QUERY_CHUNKING = "off"
QUERY_CHUNKING_PROFILES: dict[str, dict[str, str]] = {
    "baseline": {"arm1": "off", "arm2": "off", "arm3": "mean"},
    "all_mean": {"arm1": "mean", "arm2": "mean", "arm3": "mean"},
    "max_max_mean": {"arm1": "max", "arm2": "max", "arm3": "mean"},
    "mean_off_mean": {"arm1": "mean", "arm2": "off", "arm3": "mean"},
}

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
    (docs/Reports/Round1/_archive/tongketfinaltest.md §6.2).
    """
    budget = getattr(encoder, "max_content_tokens", None)
    tower = type(encoder).__name__ if encoder is not None else "CLIP"
    count_tokens = getattr(encoder, "count_tokens", None)
    if budget is not None and callable(count_tokens):
        token_count = int(count_tokens(text))
        if token_count <= budget:
            return None
        return (
            f"[aic_search] WARNING: {qid} query is {token_count} content tokens; "
            f"{tower} budget is {budget} and truncates overflow silently — the tail may "
            "be dropped. Use an explicit query-chunking profile or shorten the query."
        )

    words = len(text.split())
    if words <= LONG_QUERY_WORD_WARN:
        return None
    return (
        f"[aic_search] WARNING: {qid} query is {words} words (~>{LONG_QUERY_WORD_WARN}); "
        "tokenizer unavailable, so this is a word-count fallback; CLIP-like towers may "
        "truncate the tail. Consider shortening or explicit query chunking."
    )


def arms_for_chunking_profile(arms: list[ArmSpec], profile: str) -> list[ArmSpec]:
    """Return experimental per-arm chunking variants without changing defaults."""
    try:
        modes = QUERY_CHUNKING_PROFILES[profile]
    except KeyError:
        raise ValueError(
            f"unknown query chunking profile {profile!r}; "
            f"use one of {tuple(QUERY_CHUNKING_PROFILES)}"
        ) from None
    missing = [arm.name for arm in arms if arm.name not in modes]
    if missing:
        raise ValueError(f"chunking profile {profile!r} has no mode for arm(s): {missing}")
    return [replace(arm, query_chunking=modes[arm.name]) for arm in arms]


def cap_fused_per_video(
    items: list[FusedItem], *, max_slots_per_video: int | None, top: int
) -> list[FusedItem]:
    """Experimental global diversity cap with deterministic backfill.

    ``None`` is the production baseline and returns the same prefix unchanged.
    A positive cap scans the full fused union so skipped slots are backfilled
    rather than merely shrinking a previously sliced top-100.  This helper is
    intentionally not wired into ``DEFAULT_ARMS`` or any default profile; Làn B
    must measure recall/regression before a non-``None`` value can be promoted.
    """
    if max_slots_per_video is None:
        return items[:top]
    if max_slots_per_video < 1:
        raise ValueError("max_slots_per_video must be positive")
    counts: dict[str, int] = {}
    kept: list[FusedItem] = []
    for item in items:
        if counts.get(item.video_id, 0) >= max_slots_per_video:
            continue
        counts[item.video_id] = counts.get(item.video_id, 0) + 1
        kept.append(item)
        if len(kept) >= top:
            break
    return kept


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
    ocr_hits: list[OcrHit] | None = None,
    ocr_config: OcrSearchConfig | None = None,
    ocr_provenance: dict | None = None,
    ocr_evidence_out: dict[tuple[str, int], dict] | None = None,
    embedding_cache: RequestEmbeddingCache | None = None,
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

    ``embedding_cache`` is the one seam Phase 2B's request-local reuse touches:
    when a Search-V2-enabled request has already encoded this exact text through
    this exact tower, the identical vector is reused instead of paying a second
    forward pass. Everything after the encode -- candidate retrieval, OCR union,
    slot filling -- is the same code on the same inputs either way.
    """
    if embedding_cache is None:
        query_vec = encode_chunked_query(encoder, vector_text, mode=query_chunking)
    else:
        query_vec = embedding_cache.encode_chunked_query(
            encoder, vector_text, mode=query_chunking, encode=encode_chunked_query
        )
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
    if ocr_hits:
        if ocr_config is None:
            raise ValueError("ocr_config is required when OCR hits are supplied")
        candidates, evidence = merge_ocr_candidates(
            query_vec,
            corpus,
            candidates,
            ocr_hits,
            ocr_config,
            query_text=lexical_text if lexical_text is not None else vector_text,
            media=media,
            boost_weight=boost_weight,
            objects=objects,
            object_boost_weight=object_boost_weight,
            lexical_mode=lexical_mode,
            ocr_provenance=ocr_provenance,
        )
        if ocr_evidence_out is not None:
            ocr_evidence_out.update(evidence)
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

# Complete allow-list for corpora referenced by DEFAULT_ARMS. Experimental
# parity artifacts are intentionally absent: they cannot become production
# truth merely by existing on one machine.
PRODUCTION_CORPUS_EMBED_SPACES = {
    str(DEFAULT_CORPUS_DIR): LEGACY_EMBED_SPACE,
    DEFAULT_SO400M_CORPUS_DIR: "siglip2-so400m-patch14-384",
}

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
#: (docs/Reports/Round1/_archive/tongketfinaltest.md §5.3), because the metadata boost only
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
#: win on all six anti-bias GT variants (docs/Reports/Round1/_archive/tongketfinaltest.md §11.2).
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

AIC_ARM_CORPUS_ROOT_ENV = {
    "arm1": "AIC_ARM1_CORPUS_ROOT",
    "arm2": "AIC_ARM2_CORPUS_ROOT",
    "arm3": "AIC_ARM3_CORPUS_ROOT",
}
AIC_ARM1_OBJECTS_INDEX_ENV = "AIC_ARM1_OBJECTS_INDEX"
AIC_MEDIA_INFO_ROOT_ENV = "AIC_MEDIA_INFO_ROOT"


def configured_default_arms(environment: Mapping[str, str] | None = None) -> tuple[ArmSpec, ...]:
    """Apply explicit runtime data-root overrides without changing defaults."""

    values = os.environ if environment is None else environment
    configured: list[ArmSpec] = []
    for arm in DEFAULT_ARMS:
        corpus_root = values.get(AIC_ARM_CORPUS_ROOT_ENV[arm.name], "").strip()
        changes = {"corpus_dir": corpus_root} if corpus_root else {}
        if arm.name == "arm1":
            objects_index = values.get(AIC_ARM1_OBJECTS_INDEX_ENV, "").strip()
            if not objects_index and corpus_root:
                objects_index = str(Path(corpus_root) / "objects.jsonl")
            if objects_index:
                changes["objects_index"] = objects_index
        configured.append(replace(arm, **changes) if changes else arm)
    return tuple(configured)


def configured_media_info_dir(environment: Mapping[str, str] | None = None) -> str:
    """Return the explicit media-info root, or the unchanged repository default."""

    values = os.environ if environment is None else environment
    return values.get(AIC_MEDIA_INFO_ROOT_ENV, "").strip() or str(DEFAULT_MEDIA_INFO_DIR)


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
    ocr_evidence: dict[tuple[str, int], dict] = field(default_factory=dict)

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
    ocr_provenance: dict | None = None
    ocr_evidence: dict[tuple[str, int], dict] = field(default_factory=dict)
    supplemental_degraded: bool = False
    search_v2: dict | None = None
    search_v2_phase3: dict | None = None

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
        return bool(self.arms_failed) or self.supplemental_degraded


@dataclass(frozen=True)
class SearchV2SidecarOutcome:
    """Internal Phase 3 seam over one approved Phase 2B sidecar execution."""

    record: dict
    bundle: RetrievalBundleV1 | None
    clue_text_by_id: dict[str, str] = field(default_factory=dict)
    resolver: object | None = None


@dataclass
class TrakeOutcome:
    """One TRAKE search: the ranked event tuples plus how they were produced.

    Deliberately not a :class:`SearchOutcome`: TRAKE is a two-stage pipeline
    over one video's alignment path, not a fusion of ranked frame lists, and
    pretending otherwise would put an empty ``fused`` list in front of the
    operator alongside a ``degraded`` flag that means nothing here.
    """

    query_id: str
    #: Original Vietnamese event text. This is the lexical/metadata channel and
    #: is never replaced by a machine translation.
    events: list[str]
    vector_events: list[str] = field(default_factory=list)
    vector_lang: str = ""
    translation_source: str = "none"
    answers: list = field(default_factory=list)  # list[TrakeAnswer]
    arm: str = ""
    corpus_dir: str = ""
    elapsed_s: float = 0.0
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class WithinVideoCandidate:
    """One official corpus keyframe scored inside a selected video."""

    row: CorpusRow
    score: float


@dataclass
class WithinVideoOutcome:
    """Semantic reranking of every official mapped keyframe in one video.

    This is deliberately separate from :class:`SearchOutcome`: no global
    top-100 pool, density fill, shot pruning, RRF, metadata boost or decoded
    frame participates.  The candidate set is exactly the configured corpus
    rows whose ``video_id`` matches the operator's selected video.
    """

    query_id: str
    video_id: str
    query_vi: str
    query_en: str
    vector_text: str
    vector_lang: str
    translation_source: str
    arm: str
    corpus_dir: str
    candidates: list[WithinVideoCandidate] = field(default_factory=list)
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
        ocr_artifact_path: str = str(DEFAULT_OCR_ARTIFACT),
        ocr_meta_path: str = str(DEFAULT_OCR_META),
        ocr_config: OcrSearchConfig | None = None,
    ) -> None:
        self.arms = {arm.name: arm for arm in arms}
        self.media_dir = media_dir
        self.verify_hash = verify_hash
        self._load_lock = threading.RLock()
        self._corpora: dict[str, Corpus] = {}
        self._spans: dict[str, NeighborSpans] = {}
        self._video_rows: dict[str, dict[str, list]] = {}
        self._frame_rows: dict[str, dict[tuple[str, int], object]] = {}
        self._frame_resolvers: dict[str, AuthoritativeFrameResolver] = {}
        self._objects: dict[str, ObjectIndex] = {}
        # OCR stays opt-in at the request boundary.  The configuration can be
        # swept in tests/benchmarks without changing DEFAULT_ARMS or loading
        # the 35 MB artifact during an ordinary visual search.
        self.ocr_artifact_path = ocr_artifact_path
        self.ocr_meta_path = ocr_meta_path
        self.ocr_config = ocr_config or OcrSearchConfig()
        self._ocr_index: OcrIndex | None = None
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
        self._search_v2_resolver = None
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

    def frame_resolver(self, corpus_dir: str) -> AuthoritativeFrameResolver:
        """Authoritative ``(video_id, n)`` resolver cached with one corpus."""
        with self._load_lock:
            if corpus_dir not in self._frame_resolvers:
                self._frame_resolvers[corpus_dir] = AuthoritativeFrameResolver(
                    self.corpus(corpus_dir).rows
                )
            return self._frame_resolvers[corpus_dir]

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

    def ocr_index(self) -> OcrIndex:
        """Load and validate the immutable OCR artifact exactly once."""
        with self._load_lock:
            if self._ocr_index is None:
                arm = self.arms.get(self.ocr_config.target_arm)
                if arm is None:
                    raise OcrIndexError(
                        f"OCR target arm {self.ocr_config.target_arm!r} is not configured"
                    )
                corpus = self.corpus(arm.corpus_dir)
                self._ocr_index = OcrIndex.load(
                    self.ocr_artifact_path,
                    self.ocr_meta_path,
                    corpus.rows,
                    # ``verify_hash`` is a corpus startup knob. OCR is an
                    # excluded/sealed input and is never allowed to skip its
                    # own bytes check.
                    verify_hash=True,
                    expected_sha256=self.ocr_config.expected_artifact_sha256,
                )
            return self._ocr_index

    def loaded_ocr_identity(self) -> OcrArtifactIdentity | None:
        """Identity of the validated in-memory OCR index, or ``None``."""
        return self._ocr_index.identity if self._ocr_index is not None else None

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
        """Eagerly load visual arms and the OCR index; return resource errors.

        Called at API startup so the first operator query does not pay the
        ~29.7 s so400m load or OCR artifact/index construction. Failures are
        recorded, not raised: one broken resource must not stop the others from
        loading, and readiness callers receive every failure explicitly.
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
        try:
            # The real Search V2 OCR channel calls this same cached loader.
            # OcrIndex.load validates the sealed artifact, resolves official
            # identities, and constructs BM25, so no hidden query is needed.
            self.ocr_index()
        except Exception as exc:  # noqa: BLE001 - reported, never swallowed
            errors["ocr"] = f"{type(exc).__name__}: {exc}"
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
            "ocr": {
                "opt_in": True,
                "loaded": self._ocr_index is not None,
                "load_error": self.load_errors.get("ocr", ""),
                "artifact_path": self.ocr_artifact_path,
                "target_arm": self.ocr_config.target_arm,
                "score_config": self.ocr_config.score_config,
            },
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
        ocr_hits: list[OcrHit] | None = None,
        ocr_provenance: dict | None = None,
        embedding_cache: RequestEmbeddingCache | None = None,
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
                    ocr_hits=ocr_hits,
                    ocr_config=self.ocr_config if ocr_hits else None,
                    ocr_provenance=ocr_provenance if ocr_hits else None,
                    ocr_evidence_out=result.ocr_evidence,
                    embedding_cache=embedding_cache,
                )
            result.ok = True
        except BaseException as exc:  # noqa: BLE001 - build_encoder raises SystemExit
            result.error = f"{type(exc).__name__}: {exc}"
        result.elapsed_s = time.perf_counter() - started
        return result

    def _search_v2_visual_channel(self, request, *, embedding_cache=None):
        """Adapt one authorized Phase 2B visual work item to ``run_arm``."""
        from backend.aic.search_v2.runtime import (
            SearchV2ChannelResult,
            SearchV2ChannelTimeout,
            SearchV2RetrievedRow,
        )

        arm = self.arms.get(request.channel_id)
        if arm is None:
            raise ValueError(f"Search V2 arm {request.channel_id!r} is not configured")
        started = time.perf_counter()
        outcome = self.run_arm(
            arm,
            query_vi=request.query_vi,
            query_en=request.query_en,
            query_id=f"{request.query_id}:{request.clue_id}:{request.channel_id}",
            embedding_cache=embedding_cache,
        )
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        if elapsed_ms > request.timeout_ms:
            raise SearchV2ChannelTimeout(f"{request.channel_id} exceeded {request.timeout_ms} ms")
        if not outcome.ok:
            raise ValueError(outcome.error or f"{request.channel_id} produced no result")
        corpus = self.corpus(arm.corpus_dir)
        rows = []
        for rank, slot in enumerate(outcome.slots[: request.top_k], start=1):
            anchor = corpus.rows[slot.anchor_row]
            rows.append(
                SearchV2RetrievedRow(
                    video_id=slot.video_id,
                    frame_idx=slot.frame_id,
                    official_n=anchor.n if slot.frame_id == anchor.frame_idx else None,
                    rank=rank,
                    score=float(slot.score),
                )
            )
        return SearchV2ChannelResult(rows=tuple(rows), returned_row_count=len(rows))

    def _search_v2_ocr_channel(self, request):
        """Thin authorized OCR-B adapter over the sealed T3.2 index/search."""
        from backend.aic.search_v2.runtime import (
            SearchV2ChannelResult,
            SearchV2ChannelTimeout,
            SearchV2ChannelUnavailable,
            SearchV2RetrievedRow,
        )

        config = replace(self.ocr_config, top_k=request.top_k)
        query_text = ocr_query_text(request.query_vi)
        try:
            index = self.ocr_index()
        except Exception as exc:
            raise SearchV2ChannelUnavailable("OCR index unavailable before search") from exc
        if not request.mark_native_call_started():
            raise SearchV2ChannelTimeout("ocr_b caller abandoned before native search")
        started = time.perf_counter()
        hits = index.search(query_text, config)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        if elapsed_ms > request.timeout_ms:
            raise SearchV2ChannelTimeout(f"ocr_b exceeded {request.timeout_ms} ms")
        rows = []
        for hit in hits:
            for occurrence in hit.source_occurrences:
                rows.append(
                    SearchV2RetrievedRow(
                        video_id=hit.row.video_id,
                        frame_idx=hit.row.frame_idx,
                        official_n=hit.row.n,
                        source_video_id=occurrence.record.video_id,
                        source_n=occurrence.record.n,
                        rank=occurrence.rank,
                        score=float(occurrence.score),
                    )
                )
        return SearchV2ChannelResult(rows=tuple(rows), returned_row_count=len(rows))

    @staticmethod
    def _search_v2_failure_record(pipeline, *, status: str, reason: str) -> dict:
        """Return a bounded fail-closed sidecar while the legacy result survives."""
        from backend.aic.search_v2.english_authority import (
            AUTHORITY_LOCK_SHA,
            FIXTURE_SPEC,
            FREEZE_CANONICAL_DIGEST,
            MANIFEST_CANONICAL_DIGEST,
            MANIFEST_SPEC,
        )
        from backend.aic.search_v2.runtime import RUNTIME_SCHEMA_VERSION, RUNTIME_VERSION

        return {
            "schema_version": RUNTIME_SCHEMA_VERSION,
            "runtime_version": RUNTIME_VERSION,
            "status": status,
            "source_plan_digest": pipeline.source_plan.canonical_digest,
            "execution_plan_digest": pipeline.execution_plan.canonical_digest,
            "budget_profile_id": pipeline.budget_profile.profile_id,
            "budget_profile_digest": pipeline.budget_profile.canonical_digest,
            "authority_lock_sha": AUTHORITY_LOCK_SHA,
            "authority_fixture_sha256": FIXTURE_SPEC.sha256,
            "authority_manifest_sha256": MANIFEST_SPEC.sha256,
            "authority_manifest_digest": MANIFEST_CANONICAL_DIGEST,
            "authority_freeze_digest": FREEZE_CANONICAL_DIGEST,
            "usage": {
                "raw_baseline_invocation_count": 1,
                "supplemental_retrieval_call_count": 0,
                "per_channel_calls": {
                    "arm1": 0,
                    "arm2": 0,
                    "arm3": 0,
                    "ocr_b": 0,
                    "asr": 0,
                },
                "returned_rows": 0,
                "unique_candidates": 0,
                "evidence_records": 0,
                "evidence_bytes": 0,
                "timeouts": 0,
                "unavailable_channels": {
                    "arm1": 0,
                    "arm2": 0,
                    "arm3": 0,
                    "ocr_b": 0,
                    "asr": 0,
                },
            },
            "stop_reasons": [reason],
            "candidates": [],
            "evidence": [],
            "production_order_replaced": False,
            "early_modality_intersection_used": False,
            "phase3_fusion_applied": False,
            "asr_runtime_call_count": 0,
        }

    def search_v2_sidecar(
        self,
        *,
        query_id: str,
        query_type: str,
        source_text: str,
        source_text_sha256: str | None = None,
        embedding_cache: RequestEmbeddingCache | None = None,
    ) -> dict:
        """Keep the approved public sidecar signature and record behavior unchanged."""

        return self._search_v2_sidecar_outcome(
            query_id=query_id,
            query_type=query_type,
            source_text=source_text,
            source_text_sha256=source_text_sha256,
            embedding_cache=embedding_cache,
        ).record

    def _search_v2_sidecar_outcome(
        self,
        *,
        query_id: str,
        query_type: str,
        source_text: str,
        source_text_sha256: str | None = None,
        embedding_cache: RequestEmbeddingCache | None = None,
    ) -> SearchV2SidecarOutcome:
        """Build and execute the experimental sidecar after one legacy baseline.

        ``embedding_cache`` is the caller's request-local cache when the legacy
        baseline ran first in the same request, so a clue whose exact encoder
        input the baseline already encoded reuses that vector. A direct caller
        that supplies none gets a cache scoped to this sidecar call alone --
        never one that outlives the request.
        """
        import hashlib

        if embedding_cache is None:
            embedding_cache = RequestEmbeddingCache()

        from backend.aic.search_v2.english_authority import (
            PerClueEnglishAuthorityError,
            PerClueEnglishResolver,
            PerClueEnglishSourceIdentityMismatch,
            PinnedLocalVinaiFallback,
            load_per_clue_english_authority,
            require_current_year_source_identity,
        )
        from backend.aic.search_v2.runtime import (
            AUTHORITY_BINDING_FAILURE,
            CANONICAL_SOURCE_IDENTITY_MISMATCH,
            CHANNEL_FAILURE,
            STATUS_AUTHORITY_FAILURE,
            STATUS_REFUSED,
            build_search_v2_pipeline,
            execute_search_v2_runtime,
        )

        actual_source_sha256 = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
        if source_text_sha256 is not None and source_text_sha256 != actual_source_sha256:
            raise ValueError("semantic source SHA-256 does not match exact UTF-8 text")
        pipeline = build_search_v2_pipeline(
            query_id=query_id,
            query_type=query_type,
            source_text=source_text,
        )
        clue_text_by_id = {
            clue.clue_id: clue.clue_text for clue in pipeline.source_plan.semantic_clues
        }
        try:
            with self._load_lock:
                if self._search_v2_resolver is None:
                    authority = load_per_clue_english_authority()
                    self._search_v2_resolver = PerClueEnglishResolver(
                        authority,
                        fallback_translator=PinnedLocalVinaiFallback(authority),
                    )
                resolver = self._search_v2_resolver
        except PerClueEnglishAuthorityError:
            return SearchV2SidecarOutcome(
                record=self._search_v2_failure_record(
                    pipeline,
                    status=STATUS_AUTHORITY_FAILURE,
                    reason=AUTHORITY_BINDING_FAILURE,
                ),
                bundle=None,
                clue_text_by_id=clue_text_by_id,
            )
        try:
            require_current_year_source_identity(
                resolver.authority,
                query_id=query_id,
                source_plan_digest=pipeline.source_plan.canonical_digest,
                source_sha256=pipeline.source_plan.base_plan.source_sha256,
            )
        except PerClueEnglishSourceIdentityMismatch:
            return SearchV2SidecarOutcome(
                record=self._search_v2_failure_record(
                    pipeline,
                    status=STATUS_AUTHORITY_FAILURE,
                    reason=CANONICAL_SOURCE_IDENTITY_MISMATCH,
                ),
                bundle=None,
                clue_text_by_id=clue_text_by_id,
                resolver=resolver,
            )
        try:

            def visual_runner(request):
                return self._search_v2_visual_channel(request, embedding_cache=embedding_cache)

            result = execute_search_v2_runtime(
                query_id=query_id,
                pipeline=pipeline,
                resolver=resolver,
                visual_runner=visual_runner,
                ocr_runner=self._search_v2_ocr_channel,
                raw_baseline_invocation_count=1,
            )
            record = result.to_record()
            if result.status in RAW_AUTHORITATIVE_STATUSES:
                return SearchV2SidecarOutcome(
                    record=record,
                    bundle=None,
                    clue_text_by_id=clue_text_by_id,
                    resolver=resolver,
                )
            try:
                bundle = build_retrieval_bundle_v1(pipeline=pipeline, result=result)
            except InterfaceLockError:
                logging.getLogger(__name__).warning(
                    "Search V2 retrieval bundle failed Interface Lock validation",
                    exc_info=True,
                )
                bundle = None
            return SearchV2SidecarOutcome(
                record=record,
                bundle=bundle,
                clue_text_by_id=clue_text_by_id,
                resolver=resolver,
            )
        except Exception:
            return SearchV2SidecarOutcome(
                record=self._search_v2_failure_record(
                    pipeline,
                    status=STATUS_REFUSED,
                    reason=CHANNEL_FAILURE,
                ),
                bundle=None,
                clue_text_by_id=clue_text_by_id,
                resolver=resolver,
            )

    def search(
        self,
        *,
        query_vi: str = "",
        query_en: str = "",
        arm_names: list[str] | None = None,
        k: int = DEFAULT_RRF_K,
        top: int = DEFAULT_TOP,
        query_id: str = "q_ui",
        query_type: str = "kis",
        chunking_override: str | None = None,
        chunking_profile: str | None = None,
        allow_nmt: bool = False,
        max_slots_per_video: int | None = None,
        enable_ocr: bool = False,
        enable_search_v2: bool = False,
        semantic_source_text: str | None = None,
        semantic_source_sha256: str | None = None,
    ) -> SearchOutcome:
        """Run the requested arms and fuse them — the operator's one call."""
        started = time.perf_counter()
        legacy_source_text = query_vi or ""
        query_vi = (query_vi or "").strip()
        query_en = (query_en or "").strip()
        warnings: list[str] = []

        # Request-local only, and only when the sidecar can actually reuse the
        # baseline's work: with Search V2 off nothing constructs a cache and the
        # legacy encode path is literally unchanged.
        embedding_cache = RequestEmbeddingCache() if enable_search_v2 else None

        names = arm_names if arm_names else list(self.arms)
        unknown = [n for n in names if n not in self.arms]
        if unknown:
            raise ValueError(f"unknown arm(s): {', '.join(unknown)}")
        specs = [self.arms[n] for n in names]
        if chunking_override is not None and chunking_profile is not None:
            raise ValueError("chunking_override and chunking_profile are mutually exclusive")
        if chunking_override is not None:
            if chunking_override not in QUERY_CHUNKING_MODES:
                raise ValueError(f"query_chunking must be one of {QUERY_CHUNKING_MODES}")
            specs = [replace(spec, query_chunking=chunking_override) for spec in specs]
        elif chunking_profile is not None:
            specs = arms_for_chunking_profile(specs, chunking_profile)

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

        ocr_hits: list[OcrHit] = []
        ocr_provenance: dict | None = None
        supplemental_degraded = False
        ocr_active = bool(enable_ocr and query_vi and is_text_bearing_query(query_vi))
        if ocr_active:
            target = self.ocr_config.target_arm
            if target not in {spec.name for spec in specs}:
                raise ValueError(f"OCR target arm {target!r} must be among the requested arms")
            contract = load_ocr_text_gate_contract()
            try:
                index = self.ocr_index()
                ocr_hits = index.search(ocr_query_text(query_vi), self.ocr_config)
                ocr_provenance = {
                    "ocr_enabled": True,
                    "ocr_gate_reason": (
                        f"normalized_query_vi activated {contract.detector_version}"
                    ),
                    "ocr_gate_config": contract.detector_version,
                    "ocr_detector_version": index.identity.detector_version,
                    "ocr_artifact_sha256": index.identity.artifact_sha256,
                    "ocr_schema_version": index.identity.schema_version,
                    "ocr_artifact_complete": True,
                    "ocr_score_config": self.ocr_config.score_config,
                }
                canonical_ocr_provenance(ocr_provenance)
                warnings.append(
                    "NON-STANDARD experiment: OCR candidate union enabled; no production promotion"
                )
            except (OcrIndexError, OSError, ValueError) as exc:
                # Explicit degraded mode: keep visual service available, bind
                # the failure into the snapshot, and never claim artifact
                # identity/evidence that was not successfully validated.
                supplemental_degraded = True
                ocr_provenance = {
                    "ocr_enabled": False,
                    "ocr_gate_reason": (
                        f"{contract.detector_version} activated but OCR is unavailable: "
                        f"{type(exc).__name__}: {exc}"
                    ),
                    "ocr_gate_config": contract.detector_version,
                    "ocr_detector_version": "",
                    "ocr_artifact_sha256": "",
                    "ocr_schema_version": None,
                    "ocr_artifact_complete": False,
                    "ocr_score_config": "",
                }
                canonical_ocr_provenance(ocr_provenance)
                warnings.append(
                    "DEGRADED: OCR gate activated but the artifact/index failed validation; "
                    f"effective OCR disabled ({type(exc).__name__}: {exc})"
                )

        results = [
            self.run_arm(
                spec,
                query_vi=query_vi,
                query_en=query_en,
                query_id=query_id,
                ocr_hits=(
                    ocr_hits if ocr_active and spec.name == self.ocr_config.target_arm else None
                ),
                ocr_provenance=(
                    ocr_provenance
                    if ocr_active and spec.name == self.ocr_config.target_arm
                    else None
                ),
                embedding_cache=embedding_cache,
            )
            for spec in specs
        ]
        ok_results = [r for r in results if r.ok]
        # The baseline only asks RRF for ``top`` rows.  A cap experiment needs
        # the deeper union so removed rows can be backfilled without changing
        # the requested submission length merely because one video was capped.
        fused_limit = (
            top if max_slots_per_video is None else sum(len(result.ranked) for result in ok_results)
        )
        fused_all = rrf_detailed(
            [r.ranked for r in ok_results],
            k=k,
            top=fused_limit,
            names=[r.name for r in ok_results],
        )
        fused = cap_fused_per_video(fused_all, max_slots_per_video=max_slots_per_video, top=top)
        if not ok_results:
            warnings.append("no arm produced results — the fused list is empty")
        elif len(ok_results) < len(results):
            warnings.append(
                f"DEGRADED: {len(ok_results)}/{len(results)} arms contributed "
                f"({', '.join(r.name for r in results if not r.ok)} unavailable). "
                "This is not the 0.5240 configuration."
            )
        if max_slots_per_video is not None:
            warnings.append(
                "NON-STANDARD experiment: global fused ranking capped at "
                f"{max_slots_per_video} slot(s) per video; no production promotion"
            )

        ocr_evidence: dict[tuple[str, int], dict] = {}
        for result in results:
            ocr_evidence.update(result.ocr_evidence)

        search_v2 = None
        search_v2_phase3 = None
        if enable_search_v2:
            search_v2_source_text = (
                semantic_source_text if semantic_source_text is not None else legacy_source_text
            )
            sidecar_outcome = self._search_v2_sidecar_outcome(
                query_id=query_id,
                query_type=query_type,
                source_text=search_v2_source_text,
                source_text_sha256=semantic_source_sha256,
                embedding_cache=embedding_cache,
            )
            search_v2 = sidecar_outcome.record
            if sidecar_outcome.bundle is not None and sidecar_outcome.resolver is not None:
                try:
                    from backend.aic.search_v2.localization import (
                        phase3_plus_record,
                        run_phase3_plus_contest_cut,
                    )

                    phase5_arm_name = "arm2" if "arm2" in self.arms else next(iter(self.arms))
                    phase5_arm = self.arms[phase5_arm_name]
                    phase3_plus = run_phase3_plus_contest_cut(
                        self,
                        source=sidecar_outcome.bundle,
                        clue_text_by_id=sidecar_outcome.clue_text_by_id,
                        resolver=sidecar_outcome.resolver,
                        legacy_fused=fused,
                        frame_resolver=self.frame_resolver(phase5_arm.corpus_dir),
                        shot_map=self.shot_map(phase5_arm.corpus_dir),
                        embedding_cache=embedding_cache,
                        arm_name=phase5_arm_name,
                    )
                    search_v2_phase3 = phase3_plus_record(phase3_plus)
                except Exception:
                    logging.getLogger(__name__).warning(
                        "Search V2 Phase 3+ contest cut failed; legacy result remains authoritative",
                        exc_info=True,
                    )
                    warnings.append(
                        "Search V2 Phase 3+ unavailable — legacy result remains authoritative"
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
            ocr_provenance=ocr_provenance,
            ocr_evidence=ocr_evidence,
            supplemental_degraded=supplemental_degraded,
            search_v2=search_v2,
            search_v2_phase3=search_v2_phase3,
        )

    def trake_search(
        self,
        *,
        events: list[str] | None = None,
        events_vi: list[str] | None = None,
        events_en: list[str] | None = None,
        arm_name: str | None = None,
        query_id: str = "q_ui",
        stage1_videos: int = 50,
        hedge_second_video: bool = True,
        ranking: str = "hamming",
        allow_nmt: bool = False,
        prior_weight: float = 0.0,
        fusion: str = "additive",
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
        generic_events = [e.strip() for e in (events or []) if e.strip()]
        original_vi = [e.strip() for e in (events_vi or []) if e.strip()]
        supplied_en = [e.strip() for e in (events_en or []) if e.strip()]

        counts = {len(part) for part in (generic_events, original_vi, supplied_en) if part}
        if len(counts) > 1:
            raise ValueError("events, events_vi and events_en must describe the same event count")
        n_events = next(iter(counts), 0)
        if n_events < 2:
            raise ValueError("a TRAKE query needs at least 2 event descriptions, in order")
        if prior_weight < 0:
            raise ValueError("TRAKE prior_weight must be non-negative")
        if fusion not in ("additive", "rrf"):
            raise ValueError("TRAKE fusion must be additive or rrf")

        default_arm = (
            DEFAULT_TRAKE_ARM if DEFAULT_TRAKE_ARM in self.arms else next(iter(self.arms), "")
        )
        name = arm_name or default_arm
        arm = self.arms.get(name)
        if arm is None:
            raise ValueError(f"unknown arm(s): {name}")

        # ``event_texts`` is the shared EN/generic/VI provenance selector used
        # by the offline TRAKE CLI. The service constructs only the fields that
        # match this arm: an EN arm must never receive raw Vietnamese merely
        # because the HTTP field used to be named ``events``.
        translation_source = "none"
        if arm.query_source == "en":
            selected = event_texts({"events_en": supplied_en, "events": generic_events})
            if selected.vector_texts:
                translation_source = "typed" if supplied_en else "generic"
            elif original_vi:
                translated: list[str] = []
                sources: set[str] = set()
                for event in original_vi:
                    try:
                        english, source = self.translate(event, allow_nmt=allow_nmt)
                    except TranslationUnavailable as exc:
                        raise TranslationUnavailable(
                            f"{query_id}: no English TRAKE events for an English arm; "
                            "provide events_en or enable NMT"
                        ) from exc
                    translated.append(english)
                    sources.add(source)
                selected = event_texts({"events_en": translated})
                translation_source = next(iter(sources)) if len(sources) == 1 else "mixed"
            else:
                raise TranslationUnavailable(
                    f"{query_id}: no English TRAKE events for an English arm"
                )
        else:
            selected = event_texts({"events_vi": original_vi, "events": generic_events})
            translation_source = "original" if original_vi else "generic"

        vector_events = list(selected.vector_texts)
        lexical_events = original_vi or generic_events
        if len(vector_events) != n_events:
            raise ValueError(
                f"TRAKE vector event count {len(vector_events)} does not match n_events={n_events}"
            )
        lexical_text = "\n".join(lexical_events)

        corpus = self.corpus(arm.corpus_dir)
        encoder = self.encoder(arm)
        warnings: list[str] = []
        if arm.query_source == "vi":
            require_vietnamese_capable(encoder, [query_id])
        for index, text in enumerate(vector_events, start=1):
            warning = long_query_warning(f"{query_id}[event {index}]", text, encoder)
            if warning:
                warnings.append(warning)

        with self._encoder_lock(arm):
            answers = run_trake_query(
                vector_events,
                encoder,
                corpus,
                self.video_rows(arm.corpus_dir),
                stage1_videos=stage1_videos,
                hedge_second_video=hedge_second_video,
                ranking=ranking,
                spans=self.spans(arm.corpus_dir),
                media=self.media(),
                lexical_text=lexical_text,
                prior_weight=prior_weight,
                fusion=fusion,
            )
        if not answers:
            warnings.append("no video aligned to this event sequence — the tuple list is empty")

        return TrakeOutcome(
            query_id=query_id,
            events=lexical_events,
            vector_events=vector_events,
            vector_lang=selected.vector_lang,
            translation_source=translation_source,
            answers=answers,
            arm=arm.name,
            corpus_dir=arm.corpus_dir,
            elapsed_s=time.perf_counter() - started,
            warnings=warnings,
        )

    def search_within_video(
        self,
        *,
        video_id: str,
        query_vi: str = "",
        query_en: str = "",
        arm_name: str | None = None,
        query_id: str = "q_ui",
        chunking_override: str | None = None,
        allow_nmt: bool = False,
        embedding_cache: RequestEmbeddingCache | None = None,
    ) -> WithinVideoOutcome:
        """Score **all** official mapped keyframes of ``video_id`` semantically.

        The global result list is intentionally irrelevant here.  Once a human
        identifies a promising video, this method searches the complete set of
        official rows for that video and returns every one of them, ordered by
        cosine similarity.  There is no VLM, decoded-only frame, global
        survivor filter or per-video cap in this path.
        """
        started = time.perf_counter()
        query_vi = (query_vi or "").strip()
        query_en = (query_en or "").strip()
        if not video_id:
            raise ValueError("video_id is required")

        default_arm = (
            DEFAULT_TRAKE_ARM if DEFAULT_TRAKE_ARM in self.arms else next(iter(self.arms), "")
        )
        name = arm_name or default_arm
        arm = self.arms.get(name)
        if arm is None:
            raise ValueError(f"unknown arm(s): {name}")
        mode = chunking_override if chunking_override is not None else arm.query_chunking
        if mode not in QUERY_CHUNKING_MODES:
            raise ValueError(f"query_chunking must be one of {QUERY_CHUNKING_MODES}")

        translation_source = "none"
        if arm.query_source == "en":
            vector_text = query_en
            vector_lang = "en"
            if vector_text:
                translation_source = "typed"
                if query_vi:
                    self.seed_translations({query_vi: query_en})
            elif query_vi:
                vector_text, translation_source = self.translate(query_vi, allow_nmt=allow_nmt)
                query_en = vector_text
            else:
                raise TranslationUnavailable(
                    f"{query_id}: no English text for within-video arm {arm.name}"
                )
        else:
            vector_text = query_vi
            vector_lang = "vi"
            translation_source = "original" if vector_text else "none"
            if not vector_text:
                raise ValueError(f"{query_id}: no Vietnamese text for within-video arm {arm.name}")

        corpus = self.corpus(arm.corpus_dir)
        rows = self.video_rows(arm.corpus_dir).get(video_id)
        if not rows:
            raise KeyError(f"video {video_id!r} is not in corpus {arm.corpus_dir}")
        encoder = self.encoder(arm)
        if vector_lang == "vi":
            require_vietnamese_capable(encoder, [query_id])
        warnings: list[str] = []
        warning = long_query_warning(query_id, vector_text, encoder)
        if warning:
            warnings.append(warning)

        with self._encoder_lock(arm):
            if embedding_cache is None:
                vectors = encode_chunked_query(encoder, vector_text, mode=mode)
            else:
                vectors = embedding_cache.encode_chunked_query(
                    encoder,
                    vector_text,
                    mode=mode,
                    encode=encode_chunked_query,
                )
        row_indexes = np.asarray([row.row for row in rows], dtype=np.int64)
        video_features = corpus.features[row_indexes]
        if isinstance(vectors, np.ndarray):
            scores = video_features @ vectors.astype(np.float32)
        else:
            # ``max`` chunking: the best matching query chunk wins per frame,
            # exactly as it does in the global retrieval helper.
            score_columns = [video_features @ vec.astype(np.float32) for vec in vectors]
            scores = np.max(np.stack(score_columns, axis=1), axis=1)
        candidates = [
            WithinVideoCandidate(row=row, score=float(scores[index]))
            for index, row in enumerate(rows)
        ]
        candidates.sort(key=lambda item: (-item.score, item.row.n, item.row.frame_idx))

        return WithinVideoOutcome(
            query_id=query_id,
            video_id=video_id,
            query_vi=query_vi,
            query_en=query_en,
            vector_text=vector_text,
            vector_lang=vector_lang,
            translation_source=translation_source,
            arm=arm.name,
            corpus_dir=arm.corpus_dir,
            candidates=candidates,
            elapsed_s=time.perf_counter() - started,
            warnings=warnings,
        )

    # -- frame review ------------------------------------------------------- #
    def frame_context(
        self, video_id: str, frame_idx: int, *, neighbors: int = 4, corpus_dir: str | None = None
    ) -> dict:
        """Everything the operator needs to judge one candidate frame.

        BTC keyframe images may live outside this checkout.  Both the per-row
        URL and the directory-presence signal resolve the dynamic
        ``AIC_KEYFRAME_DIR`` configuration on every call.  When an image is
        absent, review falls back to the YouTube deep link instead:
        ``media-info`` carries a ``watch_url`` and ``pts_time`` turns it into a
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
            "keyframes_dir_present": keyframes_root().is_dir(),
        }

    def mapped_frame_preview(
        self,
        video_id: str,
        *,
        timestamp: float | None = None,
        keyframe_n: int | None = None,
        frame_idx: int | None = None,
        neighbors: int = 2,
        corpus_dir: str | None = None,
    ) -> dict:
        """Resolve an operator request to the nearest official mapped frame.

        Exactly one locator is accepted.  The returned target is always a row
        from the configured corpus; a decoded-only frame can never cross this
        boundary and masquerade as an official keyframe.
        """
        locators = [timestamp is not None, keyframe_n is not None, frame_idx is not None]
        if sum(locators) != 1:
            raise ValueError("give exactly one of timestamp, keyframe_n, or frame_idx")
        if timestamp is not None and timestamp < 0:
            raise ValueError("timestamp must be non-negative")
        if keyframe_n is not None and keyframe_n < 1:
            raise ValueError("keyframe_n starts at 1")
        if frame_idx is not None and frame_idx < 0:
            raise ValueError("frame_idx starts at 0")

        corpus_dir = corpus_dir or self.default_corpus_dir()
        rows = self.video_rows(corpus_dir).get(video_id)
        if not rows:
            raise KeyError(f"video {video_id!r} is not in corpus {corpus_dir}")
        if timestamp is not None:
            target = min(rows, key=lambda row: abs(row.pts_time - timestamp))
            requested_time = timestamp
            requested_frame = None
            requested_n = None
        elif keyframe_n is not None:
            target = next((row for row in rows if row.n == keyframe_n), None)
            if target is None:
                raise KeyError(f"video {video_id!r} has no official keyframe n={keyframe_n}")
            requested_time = target.pts_time
            requested_frame = None
            requested_n = keyframe_n
        else:
            assert frame_idx is not None
            target = min(rows, key=lambda row: abs(row.frame_idx - frame_idx))
            # Corpus rows do not carry FPS.  Estimate the requested timestamp
            # from the authoritative frame_idx<->pts_time mapping instead of
            # returning an unhelpful unknown delta for this locator mode.
            by_frame = sorted(rows, key=lambda row: row.frame_idx)
            left = next((row for row in reversed(by_frame) if row.frame_idx <= frame_idx), None)
            right = next((row for row in by_frame if row.frame_idx >= frame_idx), None)
            if left is None:
                left, right = by_frame[0], by_frame[min(1, len(by_frame) - 1)]
            elif right is None:
                left, right = by_frame[max(0, len(by_frame) - 2)], by_frame[-1]
            if left.frame_idx == right.frame_idx:
                requested_time = left.pts_time
            else:
                ratio = (frame_idx - left.frame_idx) / (right.frame_idx - left.frame_idx)
                requested_time = left.pts_time + ratio * (right.pts_time - left.pts_time)
            requested_frame = frame_idx
            requested_n = None

        context = self.frame_context(
            video_id, target.frame_idx, neighbors=neighbors, corpus_dir=corpus_dir
        )
        context.update(
            {
                "requested_timestamp": requested_time,
                "requested_frame_idx": requested_frame,
                "requested_keyframe_n": requested_n,
                "snapped_frame_idx": target.frame_idx,
                "snapped_keyframe_n": target.n,
                "snap_delta_seconds": (
                    round(abs(target.pts_time - requested_time), 3)
                    if requested_time is not None
                    else None
                ),
                "official_mapped": True,
            }
        )
        return context
