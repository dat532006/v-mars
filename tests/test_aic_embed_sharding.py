"""Sharding / resume / output-manifest contract for the GPU re-embed pipeline (T5).

These cover the logic added for a *paid* GPU session, where a bug is measured in
money: a bad shard split silently drops videos, a broken resume re-encodes work
already paid for, and a missing manifest means a truncated download is only
discovered hours later when the corpus build fails.

Model inference is deliberately not exercised here — it is unchanged upstream
code, and on this CPU the so400m image tower runs at 0.246 img/s (measured), so
a meaningful end-to-end run is a GPU activity.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from backend.aic.keyframe_map import Keyframe, VideoKeyframes
from pipelines.embed_aic_keyframes import (
    _pending_videos,
    existing_blocks,
    npy_header,
    parse_shard,
    read_run_stamp,
    require_compatible_run,
    select_shard,
    shard_videos,
    write_output_manifest,
    write_run_stamp,
)

BASE_MODEL = "google/siglip2-base-patch16-224"
SO400M = "google/siglip2-so400m-patch14-384"

DIM = 4


def _video(video_id: str, n_frames: int) -> VideoKeyframes:
    return VideoKeyframes(
        video_id=video_id,
        keyframes=[
            Keyframe(video_id=video_id, n=i + 1, frame_idx=i * 25, pts_time=float(i), fps=25.0)
            for i in range(n_frames)
        ],
    )


def _write_block(
    out_dir, video: VideoKeyframes, *, rows: int | None = None, dim: int = DIM, dtype=np.float16
) -> None:
    """A finished per-video block, exactly as the encoder writes one."""
    np.save(
        out_dir / f"{video.video_id}.npy",
        np.zeros((len(video) if rows is None else rows, dim), dtype=dtype),
    )


class _FakeMap:
    def __init__(self, videos):
        self._videos = videos

    def iter_videos(self):
        return iter(self._videos)


# --- shard parsing ---------------------------------------------------------- #


def test_parse_shard_accepts_a_valid_spec() -> None:
    assert parse_shard("0/1") == (0, 1)
    assert parse_shard("3/4") == (3, 4)


@pytest.mark.parametrize("bad", ["", "1", "4/4", "-1/4", "0/0"])
def test_parse_shard_rejects_nonsense(bad: str) -> None:
    with pytest.raises(ValueError):
        parse_shard(bad)


# --- partitioning ----------------------------------------------------------- #


def test_shards_are_disjoint_and_cover_every_video() -> None:
    videos = [_video(f"L21_V{i:03d}", 10) for i in range(37)]

    parts = [select_shard(videos, i, 4) for i in range(4)]
    ids = [{v.video_id for v in part} for part in parts]

    assert sum(len(p) for p in parts) == len(videos)
    assert set().union(*ids) == {v.video_id for v in videos}
    for i in range(4):
        for j in range(i + 1, 4):
            assert not (ids[i] & ids[j])


def test_round_robin_balances_uneven_video_lengths() -> None:
    """Contiguous blocks would strand one worker; round-robin must not."""
    # Lengths sweep 50..640 in map order — the shape batch 1 actually has.
    videos = [_video(f"V{i:03d}", 50 + (i * 7) % 590) for i in range(200)]

    frames = [sum(len(v) for v in select_shard(videos, i, 4)) for i in range(4)]

    spread = (max(frames) - min(frames)) / (sum(frames) / 4)
    assert spread < 0.10, f"shards differ by {spread:.1%}: {frames}"


def test_single_shard_is_the_identity() -> None:
    videos = [_video(f"V{i}", 5) for i in range(6)]
    assert select_shard(videos, 0, 1) == videos


# --- resume ----------------------------------------------------------------- #


def test_pending_skips_videos_already_written(tmp_path) -> None:
    videos = [_video(f"V{i}", 4) for i in range(5)]
    kmap = _FakeMap(videos)
    _write_block(tmp_path, videos[0])
    _write_block(tmp_path, videos[3])

    pending = _pending_videos(kmap, 0, tmp_path, overwrite=False)

    assert [v.video_id for v in pending] == ["V1", "V2", "V4"]


def test_overwrite_ignores_existing_output(tmp_path) -> None:
    videos = [_video(f"V{i}", 4) for i in range(3)]
    _write_block(tmp_path, videos[0])

    pending = _pending_videos(_FakeMap(videos), 0, tmp_path, overwrite=True)

    assert len(pending) == 3


def test_resume_and_shard_compose(tmp_path) -> None:
    """A reclaimed spot instance restarts one shard, not the whole corpus."""
    videos = [_video(f"V{i}", 4) for i in range(8)]
    # shard 1 of 2 is V1, V3, V5, V7; pretend V3 finished before the crash.
    _write_block(tmp_path, videos[3])

    pending = _pending_videos(_FakeMap(videos), 0, tmp_path, overwrite=False, shard=(1, 2))

    assert [v.video_id for v in pending] == ["V1", "V5", "V7"]


# --- resume integrity (R08) --------------------------------------------------- #


def test_a_truncated_block_is_re_encoded(tmp_path) -> None:
    """`path.exists()` trusted whatever the killed process left behind."""
    videos = [_video("V0", 4), _video("V1", 4)]
    _write_block(tmp_path, videos[1])
    (tmp_path / "V0.npy").write_bytes(b"\x93NUMPY\x01\x00truncated")

    pending = _pending_videos(_FakeMap(videos), 0, tmp_path, overwrite=False)

    assert [v.video_id for v in pending] == ["V0"]


def test_a_block_with_the_wrong_row_count_is_re_encoded(tmp_path) -> None:
    videos = [_video("V0", 4), _video("V1", 4)]
    _write_block(tmp_path, videos[0], rows=1)  # a flush that caught one batch
    _write_block(tmp_path, videos[1])

    pending = _pending_videos(_FakeMap(videos), 0, tmp_path, overwrite=False)

    assert [v.video_id for v in pending] == ["V0"]


def test_a_block_in_the_wrong_dtype_is_re_encoded(tmp_path) -> None:
    videos = [_video("V0", 4)]
    _write_block(tmp_path, videos[0], dtype=np.float32)

    assert [v.video_id for v in _pending_videos(_FakeMap(videos), 0, tmp_path, False)] == ["V0"]


def test_a_block_whose_dim_disagrees_with_the_others_is_re_encoded(tmp_path) -> None:
    """A shard restarted against a different model leaves a mixed directory."""
    videos = [_video(f"V{i}", 4) for i in range(4)]
    for video in videos[:3]:
        _write_block(tmp_path, video, dim=1152)
    _write_block(tmp_path, videos[3], dim=768)

    pending = _pending_videos(_FakeMap(videos), 0, tmp_path, overwrite=False)

    assert [v.video_id for v in pending] == ["V3"]


def test_a_complete_shard_has_nothing_pending(tmp_path) -> None:
    videos = [_video(f"V{i}", 4) for i in range(3)]
    for video in videos:
        _write_block(tmp_path, video)

    assert _pending_videos(_FakeMap(videos), 0, tmp_path, overwrite=False) == []


def test_npy_header_reads_shape_and_dtype_without_loading(tmp_path) -> None:
    np.save(tmp_path / "V0.npy", np.zeros((7, 1152), dtype=np.float16))

    assert npy_header(tmp_path / "V0.npy") == ((7, 1152), np.dtype(np.float16))
    assert npy_header(tmp_path / "missing.npy") is None


# --- output manifest -------------------------------------------------------- #


def test_manifest_hashes_every_produced_file(tmp_path) -> None:
    videos = [_video("V0", 3), _video("V1", 2)]
    for video in videos:
        np.save(tmp_path / f"{video.video_id}.npy", np.zeros((len(video), 4), dtype=np.float16))

    path = write_output_manifest(tmp_path, videos, {"model": "m", "shard": "0/1"})
    manifest = json.loads(path.read_text(encoding="utf-8"))

    assert path.name == "embed_manifest_shard0of1.json"
    assert manifest["n_files"] == 2
    assert {f["video_id"] for f in manifest["files"]} == {"V0", "V1"}
    assert all(len(f["sha256"]) == 64 for f in manifest["files"])
    assert manifest["files"][0]["keyframes"] == 3
    assert manifest["total_bytes"] == sum(f["bytes"] for f in manifest["files"])


def test_manifest_covers_files_from_an_earlier_run_too(tmp_path) -> None:
    """R08: the manifest was built from *this run's* pending list.

    After a resume that meant the shard's earlier output — already on disk,
    about to be downloaded with everything else — appeared in no manifest and
    could not be verified. The scope is the shard, not the run.
    """
    owned = [_video("V0", 3), _video("V1", 2)]
    _write_block(tmp_path, owned[0])  # written before the crash
    _write_block(tmp_path, owned[1])  # written by this run
    pending = owned[1:]

    from_pending = json.loads(
        write_output_manifest(tmp_path, pending, {"shard": "0/1"}).read_text(encoding="utf-8")
    )
    from_shard = json.loads(
        write_output_manifest(tmp_path, owned, {"shard": "0/1"}).read_text(encoding="utf-8")
    )

    assert from_pending["n_files"] == 1  # the old behaviour, for contrast
    assert from_shard["n_files"] == 2
    assert from_shard["total_bytes"] == sum(
        (tmp_path / f"{v.video_id}.npy").stat().st_size for v in owned
    )


def test_shard_videos_lists_everything_the_shard_owns(tmp_path) -> None:
    videos = [_video(f"V{i}", 4) for i in range(8)]
    _write_block(tmp_path, videos[3])

    owned = shard_videos(_FakeMap(videos), 0, shard=(1, 2))

    assert [v.video_id for v in owned] == ["V1", "V3", "V5", "V7"]


def test_manifest_skips_a_video_that_never_got_written(tmp_path) -> None:
    """A shard killed mid-run must produce a manifest of what exists, not a lie."""
    videos = [_video("V0", 3), _video("V1", 2)]
    np.save(tmp_path / "V0.npy", np.zeros((3, 4), dtype=np.float16))

    manifest = json.loads(
        write_output_manifest(tmp_path, videos, {"shard": "0/1"}).read_text(encoding="utf-8")
    )

    assert manifest["n_files"] == 1
    assert manifest["files"][0]["video_id"] == "V0"


# --- R3-05: resume is bound to the encoder, not just to the shape ----------- #


def test_a_fresh_directory_accepts_any_model(tmp_path) -> None:
    require_compatible_run(tmp_path, SO400M, overwrite=False, adopt=False)


def test_resuming_with_a_different_model_is_refused(tmp_path) -> None:
    """The accident this prevents: default run first, so400m run second.

    Every block still matches its own keyframe count and the dimension the other
    blocks agree on, so resume skips them all, the run exits early — and the
    manifest it writes on the way out names so400m over base/768 vectors.
    """
    _write_block(tmp_path, _video("V0", 3))
    write_run_stamp(tmp_path, BASE_MODEL, 768)

    with pytest.raises(SystemExit, match="was built with --model"):
        require_compatible_run(tmp_path, SO400M, overwrite=False, adopt=False)


def test_resuming_with_the_same_model_is_allowed(tmp_path) -> None:
    _write_block(tmp_path, _video("V0", 3))
    write_run_stamp(tmp_path, SO400M, 1152)

    require_compatible_run(tmp_path, SO400M, overwrite=False, adopt=False)


def test_overwrite_bypasses_the_stamp(tmp_path) -> None:
    """`--overwrite` re-encodes everything, so there is nothing to mix."""
    _write_block(tmp_path, _video("V0", 3))
    write_run_stamp(tmp_path, BASE_MODEL, 768)

    require_compatible_run(tmp_path, SO400M, overwrite=True, adopt=False)


def test_blocks_with_no_stamp_are_refused_rather_than_assumed(tmp_path) -> None:
    """Directories written before the stamp existed cannot prove their model."""
    _write_block(tmp_path, _video("V0", 3))

    with pytest.raises(SystemExit, match="no embed_run.json"):
        require_compatible_run(tmp_path, SO400M, overwrite=False, adopt=False)

    require_compatible_run(tmp_path, SO400M, overwrite=False, adopt=True)


def test_a_corrupt_stamp_is_treated_as_missing(tmp_path) -> None:
    _write_block(tmp_path, _video("V0", 3))
    (tmp_path / "embed_run.json").write_text("{not json", encoding="utf-8")

    assert read_run_stamp(tmp_path) is None
    with pytest.raises(SystemExit, match="no embed_run.json"):
        require_compatible_run(tmp_path, SO400M, overwrite=False, adopt=False)


def test_the_stamp_is_not_mistaken_for_a_block(tmp_path) -> None:
    write_run_stamp(tmp_path, SO400M, 1152)
    np.save(tmp_path / "V0.tmp.npy", np.zeros((3, DIM), dtype=np.float16))

    assert existing_blocks(tmp_path) == []
    require_compatible_run(tmp_path, BASE_MODEL, overwrite=False, adopt=False)


def test_manifest_hash_changes_when_the_file_changes(tmp_path) -> None:
    videos = [_video("V0", 3)]
    np.save(tmp_path / "V0.npy", np.zeros((3, 4), dtype=np.float16))
    first = json.loads(
        write_output_manifest(tmp_path, videos, {"shard": "0/1"}).read_text(encoding="utf-8")
    )["files"][0]["sha256"]

    np.save(tmp_path / "V0.npy", np.ones((3, 4), dtype=np.float16))
    second = json.loads(
        write_output_manifest(tmp_path, videos, {"shard": "0/1"}).read_text(encoding="utf-8")
    )["files"][0]["sha256"]

    assert first != second
