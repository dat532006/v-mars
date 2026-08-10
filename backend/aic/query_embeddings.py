"""Precomputed query embeddings — artifact schema, writer and fail-closed loader.

Why this exists: two of the three arms need the SigLIP2-so400m text tower, whose
cold load is ~29.7 s and which a 4 GB machine cannot hold at all. If the query
vectors are computed once on a capable machine and shipped, a weak machine can
run the full three-arm fusion with **no text tower loaded** — the gap
``FinalTest.md §3.4`` asked for and that
``CURRENT_SYSTEM_ARCHITECTURE.md §26`` marked ``INCORRECT/NOT IMPLEMENTED``
because no producer, loader or CLI existed.

The artifact mirrors the corpus contract in ``backend/aic/corpus.py`` on purpose,
because it carries the same danger: a query matrix from the *wrong* embedding
space still multiplies cleanly against the corpus and still returns confident,
meaningless results. So the loader fails closed on every one of:

* schema version mismatch (stale artifact);
* SHA-256 mismatch on the ``.npy`` (corrupt or edited);
* row count / dimension disagreeing with the metadata;
* ``embed_space`` different from the corpus being searched;
* a requested ``query_id`` that the artifact does not contain;
* a source query file whose SHA-256 changed since the vectors were produced
  (the queries were edited but the vectors were not regenerated).

Layout::

    <dir>/query_embeddings.npy    float32 (N, dim), L2-normalized, row i <-> query_ids[i]
    <dir>/query_embeddings.meta.json

Ownership note: this module is the **shared schema**. The producer CLI is
``scripts/aic_precompute_queries.py`` (Plan32GB T2). Wiring a
``--query-embedding-file`` consumer flag into ``scripts/aic_search.py`` is
Plan4GB U6's task and is deliberately not done here.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

#: Bump when the on-disk layout changes so a stale artifact fails loudly.
#: v2 adds ``bundle_sha256`` — v1 hashed only the matrix, leaving the row->query
#: mapping unprotected (R05).
QUERY_EMBED_SCHEMA_VERSION = 2

FEATURES_NAME = "query_embeddings.npy"
META_NAME = "query_embeddings.meta.json"

#: Excluded from the bundle hash because it *is* the bundle hash.
_BUNDLE_HASH_FIELD = "bundle_sha256"

#: Metadata this module computes itself. ``extra`` used to be splatted in
#: **after** these, so a caller could hand over ``{"query_ids": [...]}`` and
#: replace the row->query mapping, or ``{"features_sha256": ...}`` and replace
#: the matrix hash — and because ``bundle_sha256`` is computed over the result,
#: the tampered artifact then passed every gate in the loader (R3-04). ``extra``
#: is for provenance notes; it is not a back door into the schema.
RESERVED_META_KEYS = frozenset(
    {
        "schema_version",
        "n_rows",
        "dim",
        "dtype",
        "embed_space",
        "model_name",
        "text_field",
        "query_chunking",
        "source_file",
        "source_sha256",
        "created_utc",
        "query_ids",
        "features_sha256",
        _BUNDLE_HASH_FIELD,
        "bundle_upgraded_from",
        "bundle_mapping_verified",
    }
)


def sha256_file(path: Path | str) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def bundle_digest(meta: dict) -> str:
    """SHA-256 over the canonicalised metadata, minus the hash field itself.

    ``features_sha256`` protects the matrix; nothing protected the metadata, and
    the metadata is where ``query_ids`` lives — i.e. which row belongs to which
    query. Swapping two ids in the JSON left every existing check passing while
    ``vector_for("q101")`` returned another query's vector: a confident, silent,
    wrong answer of exactly the kind this module exists to prevent (R05).
    """
    payload = {k: v for k, v in meta.items() if k != _BUNDLE_HASH_FIELD}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class QueryEmbeddingError(ValueError):
    """Any integrity violation in a precomputed query-embedding artifact."""


@dataclass
class QueryEmbeddings:
    """A verified query-embedding artifact, ready to search a matching corpus."""

    query_ids: list[str]
    vectors: np.ndarray  # (N, dim) float32, L2-normalized
    embed_space: str
    model_name: str = ""
    text_field: str = ""
    query_chunking: str = "off"
    source_file: str = ""
    source_sha256: str = ""
    created_utc: str = ""
    meta: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.query_ids)

    @property
    def dim(self) -> int:
        return int(self.vectors.shape[1])

    def index_of(self, query_id: str) -> int:
        try:
            return self.query_ids.index(query_id)
        except ValueError as exc:
            raise QueryEmbeddingError(
                f"query_id {query_id!r} is not in this artifact "
                f"({len(self.query_ids)} ids, first: {self.query_ids[:3]})"
            ) from exc

    def vector_for(self, query_id: str) -> np.ndarray:
        return self.vectors[self.index_of(query_id)]

    def require_space(self, embed_space: str) -> None:
        """Reject a corpus in a different embedding space — the silent-wrong-answer guard."""
        if self.embed_space != embed_space:
            raise QueryEmbeddingError(
                f"query embeddings are in space {self.embed_space!r} but the corpus is "
                f"{embed_space!r}. Searching across spaces yields confident nonsense; "
                f"regenerate with scripts/aic_precompute_queries.py against this corpus."
            )

    def require_covers(self, query_ids: list[str]) -> None:
        """Reject a run whose query set is not fully covered by the artifact."""
        missing = [q for q in query_ids if q not in set(self.query_ids)]
        if missing:
            raise QueryEmbeddingError(
                f"{len(missing)} query id(s) have no precomputed embedding: "
                f"{', '.join(missing[:5])}{' ...' if len(missing) > 5 else ''}"
            )

    def require_source(self, queries_file: Path | str) -> None:
        """Reject a query file edited since the vectors were produced."""
        actual = sha256_file(queries_file)
        if self.source_sha256 and actual != self.source_sha256:
            raise QueryEmbeddingError(
                f"{queries_file} sha256 {actual[:12]}… does not match the file these "
                f"embeddings were built from ({self.source_sha256[:12]}…). The queries "
                f"changed but the vectors did not — regenerate them."
            )


def save_query_embeddings(
    out_dir: Path | str,
    query_ids: list[str],
    vectors: np.ndarray,
    *,
    embed_space: str,
    model_name: str = "",
    text_field: str = "",
    query_chunking: str = "off",
    source_file: str = "",
    source_sha256: str = "",
    created_utc: str = "",
    extra: dict | None = None,
) -> dict:
    """Write the artifact and return its metadata dict.

    Refuses to write anything inconsistent — an artifact that fails its own
    loader is worse than no artifact, because it will be discovered on contest
    night rather than now.
    """
    if len(query_ids) != vectors.shape[0]:
        raise QueryEmbeddingError(f"{len(query_ids)} query ids but {vectors.shape[0]} vectors")
    if len(set(query_ids)) != len(query_ids):
        duplicates = sorted({q for q in query_ids if query_ids.count(q) > 1})
        raise QueryEmbeddingError(f"duplicate query id(s): {duplicates[:5]}")
    if vectors.ndim != 2:
        raise QueryEmbeddingError(f"expected a 2-D matrix, got shape {vectors.shape}")
    if not embed_space:
        raise QueryEmbeddingError("embed_space is required — an unlabelled artifact is unusable")
    reserved = sorted(RESERVED_META_KEYS & set(extra or {}))
    if reserved:
        raise QueryEmbeddingError(
            f"extra may not set {reserved}: those fields describe the artifact and are "
            f"computed here. Overriding one produces a file that passes its own hashes "
            f"while meaning something else."
        )

    vectors = np.ascontiguousarray(vectors.astype(np.float32))
    norms = np.linalg.norm(vectors, axis=1)
    if norms.size and not np.allclose(norms, 1.0, atol=1e-3):
        raise QueryEmbeddingError(
            f"vectors are not L2-normalized (norm range {norms.min():.4f}..{norms.max():.4f}); "
            "the corpus stores normalized rows and cosine assumes both sides are unit length"
        )

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Stage both files, then move them into place. Two plain writes left a
    # window where the matrix was new and the metadata was still the old one;
    # the loader caught every such state, but by raising, which on contest night
    # is a dead artifact rather than a recoverable one (R13). Publishing the
    # matrix first and the metadata last also means the metadata is the commit
    # marker: it is the file the loader demands.
    staged_features = out_dir / f".{FEATURES_NAME}.tmp"
    staged_meta = out_dir / f".{META_NAME}.tmp"
    np.save(staged_features, vectors)
    # np.save appends .npy when the name lacks it; ours ends in .tmp, so it did.
    staged_features = staged_features.with_name(staged_features.name + ".npy")

    meta = {
        "schema_version": QUERY_EMBED_SCHEMA_VERSION,
        "n_rows": len(query_ids),
        "dim": int(vectors.shape[1]),
        "dtype": str(vectors.dtype),
        "embed_space": embed_space,
        "model_name": model_name,
        "text_field": text_field,
        "query_chunking": query_chunking,
        "source_file": source_file,
        "source_sha256": source_sha256,
        "created_utc": created_utc,
        "query_ids": list(query_ids),
        "features_sha256": sha256_file(staged_features),
        **(extra or {}),
    }
    meta[_BUNDLE_HASH_FIELD] = bundle_digest(meta)
    staged_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        staged_features.replace(out_dir / FEATURES_NAME)
        staged_meta.replace(out_dir / META_NAME)
    finally:
        staged_features.unlink(missing_ok=True)
        staged_meta.unlink(missing_ok=True)
    return meta


def query_ids_from_source(queries_file: Path | str) -> list[str]:
    """The query ids a JSONL query file defines, in file order.

    This is the order ``scripts/aic_precompute_queries.py`` builds its matrix
    in — row *i* is the *i*-th query in the file — which is what makes the
    row->query mapping re-derivable from the source rather than only assertable
    by the metadata.
    """
    ids: list[str] = []
    for line in Path(queries_file).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        qid = row.get("id") or row.get("query_id")
        if qid:
            ids.append(str(qid))
    return ids


def verify_mapping_against_source(meta: dict, queries_file: Path | str | None = None) -> None:
    """Check ``meta["query_ids"]`` against the query file it was built from.

    ``features_sha256`` proves the matrix is untouched and ``bundle_sha256``
    proves the metadata has not changed *since it was stamped* — neither says
    the mapping was right when it was stamped. This does, by rebuilding it from
    the source file, and it is the only check that can catch a v1 artifact whose
    ``query_ids`` were edited before the migration ran.
    """
    source = Path(queries_file or meta.get("source_file") or "")
    if not source.name:
        raise QueryEmbeddingError("no source_file recorded — the id mapping cannot be re-derived")
    if not source.exists():
        raise QueryEmbeddingError(
            f"{source} is not on this machine, so the id mapping cannot be re-derived"
        )
    recorded_source = meta.get("source_sha256")
    actual_source = sha256_file(source)
    if recorded_source and recorded_source != actual_source:
        raise QueryEmbeddingError(
            f"{source} sha256 {actual_source[:12]}… does not match the file these embeddings "
            f"were built from ({str(recorded_source)[:12]}…) — it cannot attest the mapping"
        )
    expected = query_ids_from_source(source)
    recorded_ids = list(meta.get("query_ids") or [])
    if expected != recorded_ids:
        first = next(
            (i for i, (a, b) in enumerate(zip(expected, recorded_ids)) if a != b),
            min(len(expected), len(recorded_ids)),
        )
        raise QueryEmbeddingError(
            f"query id mapping disagrees with {source}: {len(expected)} ids in the file, "
            f"{len(recorded_ids)} in the metadata, first difference at row {first} "
            f"(file says {expected[first : first + 1]}, metadata says {recorded_ids[first : first + 1]})"
        )


def upgrade_v1_meta(
    artifact_dir: Path | str,
    *,
    queries_file: Path | str | None = None,
    allow_unverified_mapping: bool = False,
) -> dict:
    """Add ``bundle_sha256`` to a v1 artifact in place, without re-encoding.

    The v2 gate rejects v1 artifacts, and the two shipped packs
    (``data/query_embeddings/so400m_*``) were produced under v1. Re-running the
    producer would mint new vectors — new ``created_utc``, new
    ``features_sha256``, and every hash quoted as evidence in
    ``Plan32GB_Final_Report.md`` invalidated for no gain, since the matrices
    themselves are fine.

    Two things are verified before anything is stamped:

    * the matrix still matches the hash the producer recorded;
    * the row->query mapping still matches the query file it was built from.

    The second one is the point. v1 hashed only the matrix, so its ``query_ids``
    were unprotected — and a migration that stamps ``bundle_sha256`` over
    whatever the v1 JSON happens to say converts an *unverified* mapping into a
    *sealed* one, which is worse than leaving it unverified (R3-04). Pass
    ``allow_unverified_mapping=True`` when the source file is genuinely gone;
    the metadata then records ``bundle_mapping_verified: false`` so nobody has
    to guess later which kind of attestation this artifact carries.
    """
    artifact_dir = Path(artifact_dir)
    meta_path = artifact_dir / META_NAME
    features_path = artifact_dir / FEATURES_NAME
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    previous = meta.get("schema_version")
    if previous == QUERY_EMBED_SCHEMA_VERSION:
        return meta
    if previous != 1:
        raise QueryEmbeddingError(f"{meta_path}: cannot upgrade schema_version={previous}")

    recorded = meta.get("features_sha256")
    actual = sha256_file(features_path)
    if recorded != actual:
        raise QueryEmbeddingError(
            f"{features_path}: sha256 mismatch (meta {str(recorded)[:12]}…, file {actual[:12]}…) "
            f"— refusing to bless a matrix that already fails its own v1 hash"
        )

    mapping_verified = True
    try:
        verify_mapping_against_source(meta, queries_file)
    except QueryEmbeddingError:
        if not allow_unverified_mapping:
            raise
        mapping_verified = False

    meta["schema_version"] = QUERY_EMBED_SCHEMA_VERSION
    meta["bundle_upgraded_from"] = previous
    meta["bundle_mapping_verified"] = mapping_verified
    meta.pop(_BUNDLE_HASH_FIELD, None)
    meta[_BUNDLE_HASH_FIELD] = bundle_digest(meta)
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta


def load_query_embeddings(artifact_dir: Path | str, *, verify_hash: bool = True) -> QueryEmbeddings:
    """Load and verify a precomputed query-embedding artifact."""
    artifact_dir = Path(artifact_dir)
    features_path = artifact_dir / FEATURES_NAME
    meta_path = artifact_dir / META_NAME

    if not features_path.exists():
        raise QueryEmbeddingError(f"missing {features_path}")
    if not meta_path.exists():
        raise QueryEmbeddingError(
            f"missing {meta_path} — an unlabelled .npy cannot be trusted "
            f"(no embed_space, no hash, no query ids)"
        )

    try:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        # Callers catch QueryEmbeddingError, per this module's contract. A
        # half-written metadata file used to escape as a raw JSONDecodeError
        # straight past them (R13).
        raise QueryEmbeddingError(f"{meta_path}: not readable JSON ({exc})") from exc
    if not isinstance(meta, dict):
        raise QueryEmbeddingError(f"{meta_path}: expected a JSON object")
    schema = meta.get("schema_version")
    if schema != QUERY_EMBED_SCHEMA_VERSION:
        raise QueryEmbeddingError(
            f"{artifact_dir}: schema_version={schema} does not match required "
            f"{QUERY_EMBED_SCHEMA_VERSION}; regenerate with "
            f"scripts/aic_precompute_queries.py"
        )
    if verify_hash:
        recorded = meta.get("features_sha256")
        if not recorded:
            raise QueryEmbeddingError(f"{meta_path}: missing features_sha256")
        actual = sha256_file(features_path)
        if recorded != actual:
            raise QueryEmbeddingError(
                f"{features_path}: sha256 mismatch (meta {recorded[:12]}…, file {actual[:12]}…) "
                f"— the artifact was modified after it was written"
            )
        recorded_bundle = meta.get(_BUNDLE_HASH_FIELD)
        if not recorded_bundle:
            raise QueryEmbeddingError(f"{meta_path}: missing {_BUNDLE_HASH_FIELD}")
        actual_bundle = bundle_digest(meta)
        if recorded_bundle != actual_bundle:
            raise QueryEmbeddingError(
                f"{meta_path}: metadata {_BUNDLE_HASH_FIELD} mismatch "
                f"(meta {recorded_bundle[:12]}…, computed {actual_bundle[:12]}…) — the query id "
                f"mapping or the labels were edited after the vectors were produced"
            )

    raw_vectors = np.load(features_path)
    declared_dtype = meta.get("dtype")
    if declared_dtype and str(raw_vectors.dtype) != str(declared_dtype):
        # Written since v1 and never read back. The matrix is cast to float32
        # immediately below, so a wrong declaration silently disappeared.
        raise QueryEmbeddingError(
            f"{features_path}: dtype is {raw_vectors.dtype} but the metadata says {declared_dtype}"
        )
    vectors = raw_vectors.astype(np.float32)
    query_ids = list(meta.get("query_ids") or [])
    if any(not isinstance(q, str) or not q for q in query_ids):
        raise QueryEmbeddingError(f"{meta_path}: query_ids must all be non-empty strings")
    if len(set(query_ids)) != len(query_ids):
        duplicates = sorted({q for q in query_ids if query_ids.count(q) > 1})
        raise QueryEmbeddingError(f"{meta_path}: duplicate query id(s): {duplicates[:5]}")
    if vectors.ndim != 2:
        raise QueryEmbeddingError(f"{features_path}: expected 2-D, got shape {vectors.shape}")
    if len(query_ids) != vectors.shape[0]:
        raise QueryEmbeddingError(
            f"{artifact_dir}: meta lists {len(query_ids)} query ids but the matrix has "
            f"{vectors.shape[0]} rows"
        )
    if meta.get("n_rows") is not None and int(meta["n_rows"]) != vectors.shape[0]:
        raise QueryEmbeddingError(
            f"{artifact_dir}: meta n_rows={meta['n_rows']} but the matrix has {vectors.shape[0]}"
        )
    if meta.get("dim") is not None and int(meta["dim"]) != vectors.shape[1]:
        raise QueryEmbeddingError(
            f"{artifact_dir}: meta dim={meta['dim']} but the matrix has {vectors.shape[1]}"
        )
    embed_space = meta.get("embed_space") or ""
    if not embed_space:
        raise QueryEmbeddingError(f"{meta_path}: missing embed_space")

    return QueryEmbeddings(
        query_ids=query_ids,
        vectors=vectors,
        embed_space=embed_space,
        model_name=meta.get("model_name") or "",
        text_field=meta.get("text_field") or "",
        query_chunking=meta.get("query_chunking") or "off",
        source_file=meta.get("source_file") or "",
        source_sha256=meta.get("source_sha256") or "",
        created_utc=meta.get("created_utc") or "",
        meta=meta,
    )
