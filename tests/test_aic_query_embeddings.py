"""Integrity contract for precomputed query embeddings (Plan32GB T2).

The danger this schema guards against is the same one ``load_corpus`` guards
against: a query matrix from the wrong space, the wrong query set or a stale
build still multiplies cleanly and still returns a confident ranking. Every test
here is a way that could happen.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from backend.aic.query_embeddings import (
    FEATURES_NAME,
    META_NAME,
    QUERY_EMBED_SCHEMA_VERSION,
    QueryEmbeddingError,
    bundle_digest,
    load_query_embeddings,
    query_ids_from_source,
    save_query_embeddings,
    sha256_file,
    upgrade_v1_meta,
)


def _unit(n: int, dim: int, seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    vectors = rng.normal(size=(n, dim)).astype(np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def _read_meta(out) -> dict:
    return json.loads((out / META_NAME).read_text(encoding="utf-8"))


def _write_meta(out, meta: dict, *, restamp: bool = False) -> None:
    """Write metadata back; ``restamp`` recomputes the bundle hash.

    Restamping models the worst case — an edit made by something that knows the
    schema — which is what leaves the *structural* checks as the last line of
    defence.
    """
    if restamp:
        meta["bundle_sha256"] = bundle_digest(meta)
    (out / META_NAME).write_text(json.dumps(meta), encoding="utf-8")


@pytest.fixture
def artifact(tmp_path):
    ids = ["q101", "q102", "q103"]
    vectors = _unit(3, 8)
    queries = tmp_path / "queries.jsonl"
    queries.write_text(
        "\n".join(json.dumps({"id": q, "query_vi": f"cau {q}"}) for q in ids),
        encoding="utf-8",
    )
    out = tmp_path / "artifact"
    save_query_embeddings(
        out,
        ids,
        vectors,
        embed_space="siglip2-so400m-patch14-384",
        model_name="google/siglip2-so400m-patch14-384",
        text_field="query_vi",
        query_chunking="mean",
        source_file=str(queries),
        source_sha256=sha256_file(queries),
    )
    return out, queries, ids, vectors


def test_round_trip_preserves_vectors_and_provenance(artifact) -> None:
    out, queries, ids, vectors = artifact

    loaded = load_query_embeddings(out)

    assert loaded.query_ids == ids
    assert loaded.embed_space == "siglip2-so400m-patch14-384"
    assert loaded.text_field == "query_vi"
    assert loaded.query_chunking == "mean"
    assert loaded.dim == 8
    np.testing.assert_allclose(loaded.vectors, vectors, rtol=0, atol=0)
    np.testing.assert_allclose(loaded.vector_for("q102"), vectors[1], rtol=0, atol=0)
    loaded.require_source(queries)


def test_tampered_matrix_is_rejected(artifact) -> None:
    """The core anti-tamper gate: edit the .npy, keep the meta, get caught."""
    out, _, ids, _ = artifact
    poisoned = _unit(len(ids), 8, seed=99)
    np.save(out / FEATURES_NAME, poisoned)

    with pytest.raises(QueryEmbeddingError, match="sha256 mismatch"):
        load_query_embeddings(out)


def test_hash_check_can_be_skipped_only_explicitly(artifact) -> None:
    out, _, ids, _ = artifact
    np.save(out / FEATURES_NAME, _unit(len(ids), 8, seed=7))

    loaded = load_query_embeddings(out, verify_hash=False)
    assert loaded.query_ids == ids


def test_row_count_mismatch_is_rejected(artifact) -> None:
    out, _, _, _ = artifact
    meta = _read_meta(out)
    meta["query_ids"] = meta["query_ids"][:2]
    _write_meta(out, meta, restamp=True)

    with pytest.raises(QueryEmbeddingError, match="query ids but the matrix has"):
        load_query_embeddings(out)


def test_stale_schema_version_is_rejected(artifact) -> None:
    out, _, _, _ = artifact
    meta = _read_meta(out)
    meta["schema_version"] = QUERY_EMBED_SCHEMA_VERSION + 1
    _write_meta(out, meta, restamp=True)

    with pytest.raises(QueryEmbeddingError, match="schema_version"):
        load_query_embeddings(out)


# --- metadata integrity (R05) ------------------------------------------------ #


def test_reordered_query_ids_are_rejected(artifact) -> None:
    """The silent-wrong-answer case: the matrix is untouched, the labels move.

    Before ``bundle_sha256`` every check passed and ``vector_for("q101")``
    returned q102's row — a confident ranking for the wrong query.
    """
    out, _, ids, vectors = artifact
    meta = _read_meta(out)
    meta["query_ids"] = [ids[1], ids[0], ids[2]]
    _write_meta(out, meta)

    with pytest.raises(QueryEmbeddingError, match="bundle_sha256 mismatch"):
        load_query_embeddings(out)


def test_relabelled_provenance_is_rejected(artifact) -> None:
    out, _, _, _ = artifact
    meta = _read_meta(out)
    meta["embed_space"] = "openai-clip-vit-b32"
    _write_meta(out, meta)

    with pytest.raises(QueryEmbeddingError, match="bundle_sha256 mismatch"):
        load_query_embeddings(out)


def test_a_false_dtype_is_rejected(artifact) -> None:
    """``dtype`` was written since v1 and never read back."""
    out, _, _, _ = artifact
    meta = _read_meta(out)
    meta["dtype"] = "float16"
    _write_meta(out, meta, restamp=True)

    with pytest.raises(QueryEmbeddingError, match="dtype"):
        load_query_embeddings(out)


def test_duplicate_query_ids_in_meta_are_rejected(artifact) -> None:
    out, _, ids, _ = artifact
    meta = _read_meta(out)
    meta["query_ids"] = [ids[0], ids[0], ids[2]]
    _write_meta(out, meta, restamp=True)

    with pytest.raises(QueryEmbeddingError, match="duplicate query id"):
        load_query_embeddings(out)


def test_truncated_meta_raises_the_contract_error_not_a_json_error(artifact) -> None:
    """R13 residual: callers catch QueryEmbeddingError, so nothing else may escape."""
    out, _, _, _ = artifact
    text = (out / META_NAME).read_text(encoding="utf-8")
    (out / META_NAME).write_text(text[: len(text) // 2], encoding="utf-8")

    with pytest.raises(QueryEmbeddingError, match="not readable JSON"):
        load_query_embeddings(out)


def test_publish_leaves_no_staging_files_behind(artifact) -> None:
    out, _, _, _ = artifact
    assert sorted(p.name for p in out.iterdir()) == [META_NAME, FEATURES_NAME]


def test_republishing_over_an_existing_artifact_is_consistent(artifact, tmp_path) -> None:
    """The R13 window: a new matrix must never be left under the old metadata."""
    out, queries, _, _ = artifact
    save_query_embeddings(
        out,
        ["q201", "q202"],
        _unit(2, 8, seed=5),
        embed_space="siglip2-so400m-patch14-384",
        source_file=str(queries),
        source_sha256=sha256_file(queries),
    )

    loaded = load_query_embeddings(out)
    assert loaded.query_ids == ["q201", "q202"]


def test_missing_meta_is_rejected(artifact) -> None:
    out, _, _, _ = artifact
    (out / META_NAME).unlink()

    with pytest.raises(QueryEmbeddingError, match="missing"):
        load_query_embeddings(out)


def test_embed_space_mismatch_is_rejected(artifact) -> None:
    out, _, _, _ = artifact
    loaded = load_query_embeddings(out)

    loaded.require_space("siglip2-so400m-patch14-384")
    with pytest.raises(QueryEmbeddingError, match="openai-clip-vit-b32"):
        loaded.require_space("openai-clip-vit-b32")


def test_uncovered_query_id_is_rejected(artifact) -> None:
    out, _, _, _ = artifact
    loaded = load_query_embeddings(out)

    loaded.require_covers(["q101", "q103"])
    with pytest.raises(QueryEmbeddingError, match="q999"):
        loaded.require_covers(["q101", "q999"])


def test_edited_query_file_is_rejected(artifact, tmp_path) -> None:
    """Queries changed but vectors did not — the stale-artifact case."""
    out, queries, _, _ = artifact
    queries.write_text(
        queries.read_text(encoding="utf-8") + '\n{"id": "q104", "query_vi": "moi"}\n',
        encoding="utf-8",
    )

    with pytest.raises(QueryEmbeddingError, match="did not"):
        load_query_embeddings(out).require_source(queries)


def test_writer_rejects_unnormalized_vectors(tmp_path) -> None:
    with pytest.raises(QueryEmbeddingError, match="not L2-normalized"):
        save_query_embeddings(
            tmp_path / "bad",
            ["q1"],
            np.array([[3.0, 4.0]], dtype=np.float32),
            embed_space="x",
        )


def test_writer_rejects_duplicate_query_ids(tmp_path) -> None:
    with pytest.raises(QueryEmbeddingError, match="duplicate"):
        save_query_embeddings(tmp_path / "bad", ["q1", "q1"], _unit(2, 4), embed_space="x")


def test_writer_rejects_id_vector_count_mismatch(tmp_path) -> None:
    with pytest.raises(QueryEmbeddingError, match="query ids but"):
        save_query_embeddings(tmp_path / "bad", ["q1"], _unit(2, 4), embed_space="x")


def test_writer_requires_an_embed_space(tmp_path) -> None:
    with pytest.raises(QueryEmbeddingError, match="embed_space is required"):
        save_query_embeddings(tmp_path / "bad", ["q1"], _unit(1, 4), embed_space="")


# --------------------------------------------------------------------------- #
# R3-04 — `extra` is provenance, not a way into the schema
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "smuggled",
    [
        {"query_ids": ["q3", "q2", "q1"]},
        {"features_sha256": "0" * 64},
        {"embed_space": "openai-clip-vit-b32"},
        {"n_rows": 99},
        {"bundle_sha256": "0" * 64},
    ],
)
def test_writer_refuses_to_let_extra_overwrite_the_schema(tmp_path, smuggled) -> None:
    """The reproduced hole: ``**extra`` was splatted after the computed fields.

    ``extra={"query_ids": reversed}`` produced an artifact whose bundle hash was
    computed *over the reversed mapping*, so every gate in the loader passed and
    ``vector_for("q1")`` returned q3's row — a confident, silent, wrong answer of
    exactly the kind this module exists to prevent.
    """
    with pytest.raises(QueryEmbeddingError, match="extra may not set"):
        save_query_embeddings(
            tmp_path / "bad",
            ["q1", "q2", "q3"],
            _unit(3, 4),
            embed_space="siglip2-so400m-patch14-384",
            extra=smuggled,
        )


def test_writer_still_accepts_ordinary_provenance(tmp_path) -> None:
    meta = save_query_embeddings(
        tmp_path / "ok",
        ["q1"],
        _unit(1, 4),
        embed_space="siglip2-so400m-patch14-384",
        extra={"corpus_dir": "data/aic_corpus", "encoder_kind": "siglip2", "encode_seconds": 1.5},
    )
    assert meta["corpus_dir"] == "data/aic_corpus"
    assert load_query_embeddings(tmp_path / "ok").query_ids == ["q1"]


# --------------------------------------------------------------------------- #
# R3-04 — the v1 migration must not seal a mapping it never checked
# --------------------------------------------------------------------------- #


def _downgrade_to_v1(out) -> dict:
    """Make the fixture look like a pre-`bundle_sha256` artifact."""
    meta = _read_meta(out)
    meta["schema_version"] = 1
    meta.pop("bundle_sha256", None)
    (out / META_NAME).write_text(json.dumps(meta), encoding="utf-8")
    return meta


def test_v1_upgrade_verifies_the_mapping_against_the_source(artifact) -> None:
    out, queries, ids, _ = artifact
    _downgrade_to_v1(out)

    meta = upgrade_v1_meta(out)

    assert meta["schema_version"] == QUERY_EMBED_SCHEMA_VERSION
    assert meta["bundle_upgraded_from"] == 1
    assert meta["bundle_mapping_verified"] is True
    assert load_query_embeddings(out).query_ids == ids


def test_v1_upgrade_refuses_a_mapping_the_source_contradicts(artifact) -> None:
    """v1 hashed only the matrix, so its ``query_ids`` were unprotected.

    Stamping ``bundle_sha256`` over an edited v1 mapping converts an unverified
    mapping into a *sealed* one — the loader would then defend the wrong answer.
    """
    out, queries, _ids, _ = artifact
    meta = _downgrade_to_v1(out)
    meta["query_ids"] = ["q103", "q102", "q101"]
    (out / META_NAME).write_text(json.dumps(meta), encoding="utf-8")

    with pytest.raises(QueryEmbeddingError, match="mapping disagrees"):
        upgrade_v1_meta(out)
    # And the artifact is left as it was: still v1, still not blessed.
    assert _read_meta(out)["schema_version"] == 1


def test_v1_upgrade_refuses_when_the_source_is_gone(artifact) -> None:
    out, queries, _ids, _ = artifact
    _downgrade_to_v1(out)
    queries.unlink()

    with pytest.raises(QueryEmbeddingError, match="cannot be re-derived"):
        upgrade_v1_meta(out)


def test_v1_upgrade_records_an_unverified_mapping_as_unverified(artifact) -> None:
    """The escape hatch exists, and it writes down that it was used."""
    out, queries, ids, _ = artifact
    _downgrade_to_v1(out)
    queries.unlink()

    meta = upgrade_v1_meta(out, allow_unverified_mapping=True)

    assert meta["bundle_mapping_verified"] is False
    assert load_query_embeddings(out).query_ids == ids


def test_v1_upgrade_refuses_an_edited_source_file(artifact) -> None:
    out, queries, _ids, _ = artifact
    _downgrade_to_v1(out)
    queries.write_text(queries.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    with pytest.raises(QueryEmbeddingError, match="cannot attest the mapping"):
        upgrade_v1_meta(out)


def test_mapping_verification_reads_both_id_spellings(tmp_path) -> None:
    """The producer accepts `id` or `query_id`; so must the re-derivation."""
    path = tmp_path / "q.jsonl"
    path.write_text(
        json.dumps({"id": "q1", "query_vi": "a"}) + "\n" + json.dumps({"query_id": "q2"}) + "\n",
        encoding="utf-8",
    )
    assert query_ids_from_source(path) == ["q1", "q2"]
