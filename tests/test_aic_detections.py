"""Instance-level detection store: what ObjectIndex throws away, kept.

Two tests need the shipped source tree (`data/objects-aic25-b1/objects/`) and
are skipped when it is absent. The rest run against a synthetic tree, because
the properties under test -- duplicate labels survive, missing data is not
absence, frame identity comes only from the resolver -- are properties of this
code rather than of the organisers' data.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from backend.aic.corpus import CorpusRow
from backend.aic.detections import (
    DEFAULT_RAW_DETECTIONS_DIR,
    Detection,
    DetectionsError,
    DetectionStore,
    detections_meta_path,
    parse_detections,
    write_detections_meta,
)
from backend.aic.frame_identity import AuthoritativeFrameResolver, FrameIdentityError
from backend.aic.objects import DEFAULT_OBJECTS_INDEX_PATH, ObjectIndex, parse_object_labels

RAW_DIR_AVAILABLE = DEFAULT_RAW_DETECTIONS_DIR.is_dir()
REAL_SAMPLE = DEFAULT_RAW_DETECTIONS_DIR / "L21_V001" / "001.json"

#: Three "Person" boxes plus one "Hat", all above any sensible threshold. The
#: duplicate label is the point: ObjectIndex collapses it, this store must not.
SYNTHETIC_KEYFRAME = {
    "detection_class_entities": ["Person", "Person", "Person", "Hat"],
    # Scores and boxes ship as strings in the source export.
    "detection_scores": ["0.94", "0.88", "0.51", "0.42"],
    "detection_boxes": [
        ["0.10", "0.20", "0.50", "0.40"],
        ["0.12", "0.55", "0.52", "0.75"],
        ["0.30", "0.05", "0.80", "0.25"],
        ["0.05", "0.22", "0.15", "0.36"],
    ],
}


def _write_raw_tree(root: Path, video_id: str = "L01_V001", n: int = 1) -> Path:
    video_dir = root / video_id
    video_dir.mkdir(parents=True, exist_ok=True)
    (video_dir / f"{n:03d}.json").write_text(json.dumps(SYNTHETIC_KEYFRAME), encoding="utf-8")
    return root


# ---------------------------------------------------------------------------
# 1. Real shipped data (skipped when the source tree is not on this machine)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not RAW_DIR_AVAILABLE, reason="shipped detection source unavailable")
def test_a_real_keyframe_parses_to_floats_in_the_order_it_ships() -> None:
    data = json.loads(REAL_SAMPLE.read_text(encoding="utf-8"))

    detections = parse_detections(data)

    assert len(detections) == 100
    for item in detections:
        assert isinstance(item.score, float)
        assert all(isinstance(edge, float) for edge in item.box)
    # The export is score-ordered and that order is preserved, not re-sorted.
    raw_scores = [float(value) for value in data["detection_scores"]]
    assert [item.score for item in detections] == raw_scores


@pytest.mark.skipif(not RAW_DIR_AVAILABLE, reason="shipped detection source unavailable")
def test_a_real_video_builds_a_store_keyed_by_video_and_ordinal() -> None:
    store = DetectionStore.from_raw_dir(DEFAULT_RAW_DETECTIONS_DIR, videos=["L21_V001"])

    assert len(store) > 0
    assert store.videos_covered == {"L21_V001"}
    assert store.get("L21_V001", 1)


# ---------------------------------------------------------------------------
# 2. Duplicate labels survive here and do not survive ObjectIndex
# ---------------------------------------------------------------------------


def test_duplicate_labels_are_kept_as_separate_instances() -> None:
    """Three people are three detections; ObjectIndex reports one label.

    This is the whole reason the module exists: a deduplicated label list cannot
    answer "how many", and the count is the answer for 13 of the 41 clues.
    """
    detections = parse_detections(SYNTHETIC_KEYFRAME)

    assert [item.label for item in detections] == ["Person", "Person", "Person", "Hat"]
    assert len([item for item in detections if item.label == "Person"]) == 3

    # Same input through the retrieval path collapses the duplicates.
    labels = parse_object_labels(SYNTHETIC_KEYFRAME, min_score=0.3, top_n=10)
    assert labels.count("Person") == 1
    assert len(labels) == 2


def test_scores_and_boxes_are_preserved_rather_than_discarded() -> None:
    detections = parse_detections(SYNTHETIC_KEYFRAME)

    assert detections[0] == Detection(
        label="Person", score=0.94, y1=0.10, x1=0.20, y2=0.50, x2=0.40
    )
    # Normalized [y1, x1, y2, x2], not converted to xywh.
    assert detections[0].box == (0.10, 0.20, 0.50, 0.40)


def test_min_score_is_a_query_parameter_not_a_store_parameter() -> None:
    """A threshold fixed at load time could not be varied per verifier."""
    store = DetectionStore({("L01_V001", 1): parse_detections(SYNTHETIC_KEYFRAME)})

    assert len(store.get("L01_V001", 1)) == 4
    assert len(store.get("L01_V001", 1, min_score=0.5)) == 3
    assert len(store.get("L01_V001", 1, min_score=0.9)) == 1
    # The store itself is unchanged by any of those queries.
    assert len(store.get("L01_V001", 1)) == 4


def test_a_malformed_score_or_box_is_skipped_rather_than_raised() -> None:
    detections = parse_detections(
        {
            "detection_class_entities": ["Person", "Hat", "Tree"],
            "detection_scores": ["0.9", "not-a-number", "0.4"],
            "detection_boxes": [["0.1", "0.2", "0.3", "0.4"], ["0", "0", "1", "1"], ["0.1"]],
        }
    )

    assert [item.label for item in detections] == ["Person"]


# ---------------------------------------------------------------------------
# 3. The retrieval object index is never touched
# ---------------------------------------------------------------------------


def test_building_detections_does_not_touch_the_retrieval_object_index(
    tmp_path: Path,
) -> None:
    """objects.jsonl is production ranking input; this build must not write it.

    Both the index and its manifest are present on this machine, so the check is
    a real before/after hash comparison rather than an absence assertion.
    """
    existed = DEFAULT_OBJECTS_INDEX_PATH.is_file()
    before = DEFAULT_OBJECTS_INDEX_PATH.read_bytes() if existed else None
    meta = DEFAULT_OBJECTS_INDEX_PATH.with_suffix(".meta.json")
    meta_before = meta.read_bytes() if meta.is_file() else None

    out = tmp_path / "detections.jsonl"
    store = DetectionStore.from_raw_dir(_write_raw_tree(tmp_path / "raw"))
    out.write_text(
        "".join(json.dumps(record) + "\n" for record in store.iter_records()),
        encoding="utf-8",
    )
    write_detections_meta(out)

    assert DEFAULT_OBJECTS_INDEX_PATH.is_file() is existed
    if existed:
        assert DEFAULT_OBJECTS_INDEX_PATH.read_bytes() == before
    if meta_before is not None:
        assert meta.read_bytes() == meta_before

    # And the new artifact is genuinely somewhere else.
    assert out.resolve() != DEFAULT_OBJECTS_INDEX_PATH.resolve()
    assert detections_meta_path(out).is_file()


def test_the_two_indexes_stay_independent_artifacts() -> None:
    assert DEFAULT_OBJECTS_INDEX_PATH.name == "objects.jsonl"
    assert ObjectIndex is not DetectionStore


# ---------------------------------------------------------------------------
# 4. frame_idx comes only from the authoritative resolver
# ---------------------------------------------------------------------------


def _resolver() -> AuthoritativeFrameResolver:
    return AuthoritativeFrameResolver(
        [
            CorpusRow(row=0, video_id="L01_V001", n=1, frame_idx=100, pts_time=4.0, shot_id=0),
            CorpusRow(row=1, video_id="L01_V001", n=2, frame_idx=257, pts_time=10.3, shot_id=1),
        ]
    )


def test_frame_idx_comes_from_the_resolver_and_is_never_derived_from_n() -> None:
    """n=2 maps to frame_idx=257, which no arithmetic on n would produce."""
    store = DetectionStore({("L01_V001", 2): parse_detections(SYNTHETIC_KEYFRAME)})

    identity = store.resolve_frame(_resolver(), "L01_V001", 2)

    assert identity.frame_idx == 257
    assert identity.n == 2
    assert identity.video_id == "L01_V001"


def test_an_unresolvable_ordinal_fails_closed_rather_than_guessing() -> None:
    store = DetectionStore({("L01_V001", 9): parse_detections(SYNTHETIC_KEYFRAME)})

    with pytest.raises(FrameIdentityError, match="missing authoritative frame identity"):
        store.resolve_frame(_resolver(), "L01_V001", 9)

    with pytest.raises(FrameIdentityError):
        store.resolve_frame(_resolver(), "L99_V999", 1)


# ---------------------------------------------------------------------------
# 5. Missing data is empty, not an error and not an absence claim
# ---------------------------------------------------------------------------


def test_an_unknown_video_or_ordinal_returns_empty_without_raising() -> None:
    """Empty means "I could not look", and the caller must abstain on it.

    A negation verifier that reads this as "no such object is present" reports a
    confident wrong answer, which is worse than reporting nothing at all.
    """
    store = DetectionStore({("L01_V001", 1): parse_detections(SYNTHETIC_KEYFRAME)})

    assert store.get("L99_V999", 1) == ()
    assert store.get("L01_V001", 4242) == ()
    assert store.get("L01_V001", 1) != ()


def test_a_missing_source_directory_yields_an_empty_store(tmp_path: Path) -> None:
    store = DetectionStore.from_raw_dir(tmp_path / "does-not-exist")

    assert len(store) == 0
    assert store.videos_covered == frozenset()


def test_a_missing_compiled_artifact_yields_an_empty_store(tmp_path: Path) -> None:
    assert len(DetectionStore.load(tmp_path / "absent.jsonl")) == 0


# ---------------------------------------------------------------------------
# 6. Round trip and integrity
# ---------------------------------------------------------------------------


def test_a_compiled_artifact_round_trips_and_verifies_its_hash(tmp_path: Path) -> None:
    built = DetectionStore.from_raw_dir(_write_raw_tree(tmp_path / "raw"))
    out = tmp_path / "detections.jsonl"
    out.write_text(
        "".join(json.dumps(record) + "\n" for record in built.iter_records()),
        encoding="utf-8",
    )
    meta = write_detections_meta(out)

    loaded = DetectionStore.load(out)

    assert loaded.get("L01_V001", 1) == built.get("L01_V001", 1)
    assert meta["n_rows"] == 1
    assert meta["n_videos"] == 1
    assert meta["detections_sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()


def test_an_artifact_that_disagrees_with_its_manifest_fails_closed(tmp_path: Path) -> None:
    """A silently-wrong index would make every verdict built on it unreproducible."""
    built = DetectionStore.from_raw_dir(_write_raw_tree(tmp_path / "raw"))
    out = tmp_path / "detections.jsonl"
    out.write_text(
        "".join(json.dumps(record) + "\n" for record in built.iter_records()),
        encoding="utf-8",
    )
    write_detections_meta(out)

    out.write_text(out.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    with pytest.raises(DetectionsError, match="does not match"):
        DetectionStore.load(out)

    assert len(DetectionStore.load(out, verify_hash=False)) == 1
