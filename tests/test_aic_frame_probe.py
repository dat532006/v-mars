"""Frame-exact decode (A3): does ``frame_idx`` mean what we say it means?

The claim under test is narrow and load-bearing: **decoding a video at index
``N`` returns the ``N``-th encoded frame**, and that index is the one the
submission carries. Everything the competition scores for KIS/Q&A/TRAKE rests on
it, and until now nothing in the repo exercised it — ``keyframe_map`` proves the
*ordinal → frame_idx* half from a CSV, and the other half (frame_idx → picture)
had no test because there were no videos.

These tests build their own video. A synthetic clip whose frame ``i`` is a solid
grey of value ``10 + 8i`` is enough to answer the question that matters: ask for
frame 13, get the grey that was written at position 13. That is real encoding and
real decoding — mp4v, a real container, a real seek — just not BTC's bytes. The
BTC half of the gate (our decoded frame == the JPEG BTC shipped) needs the 77.3
GB video download and the ~200 GB keyframe archive and is recorded UNVERIFIED
until they exist; ``keyframe_parity`` is exercised here against a reference
image this test controls, including a **negative control** so a gate that can
only ever say "pass" would fail the suite.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.aic.frames import (
    DEFAULT_VIDEO_ROOT,
    VIDEO_DIR_ENV,
    FrameProbeError,
    decode_frames,
    index_videos,
    keyframe_parity,
    probe,
    video_file,
    video_fps,
    video_root,
    window_indices,
)

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")

FRAMES = 30
WIDTH, HEIGHT = 160, 120
FPS = 25.0


def grey_for(index: int) -> int:
    """The value written at frame ``index`` — steps of 8 survive mp4v."""
    return 10 + 8 * index


def make_video(path: Path, *, frames: int = FRAMES, fps: float = FPS) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (WIDTH, HEIGHT))
    if not writer.isOpened():  # pragma: no cover - environment without the codec
        pytest.skip("cv2 cannot open an mp4v writer here")
    for i in range(frames):
        writer.write(np.full((HEIGHT, WIDTH, 3), grey_for(i), dtype=np.uint8))
    writer.release()
    return path


def make_map_csv(map_dir: Path, video_id: str, rows: list[tuple[int, float, float, int]]) -> Path:
    """A minimal ``map-keyframes`` CSV: ``n, pts_time, fps, frame_idx``."""
    map_dir.mkdir(parents=True, exist_ok=True)
    path = map_dir / f"{video_id}.csv"
    lines = ["n,pts_time,fps,frame_idx"]
    lines += [f"{n},{pts},{fps},{idx}" for n, pts, fps, idx in rows]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


# --------------------------------------------------------------------------- #
# locating the source video
# --------------------------------------------------------------------------- #


def test_video_root_prefers_argument_then_env_then_default(monkeypatch) -> None:
    monkeypatch.delenv(VIDEO_DIR_ENV, raising=False)
    assert video_root() == DEFAULT_VIDEO_ROOT
    monkeypatch.setenv(VIDEO_DIR_ENV, "E:/aic/videos")
    assert video_root() == Path("E:/aic/videos")
    # An explicit argument still wins: the CLI flag must beat a stale profile.
    assert video_root("D:/other") == Path("D:/other")


def test_video_root_treats_an_empty_env_var_as_unset(monkeypatch) -> None:
    # A blank line in a shell profile exported "" and would otherwise make the
    # repo root the video root — the same class of bug as R6-07.
    monkeypatch.setenv(VIDEO_DIR_ENV, "   ")
    assert video_root() == DEFAULT_VIDEO_ROOT


def test_video_file_finds_every_btc_layout(tmp_path: Path) -> None:
    root = tmp_path / "videos"
    flat = make_video(root / "L21_V001.mp4")
    nested = make_video(root / "Videos_L22" / "video" / "L22_V007.mp4")
    grouped = make_video(root / "L23" / "L23_V002.mp4")

    assert video_file("L21_V001", root) == flat.resolve()
    assert video_file("L22_V007", root) == nested.resolve()
    assert video_file("L23_V002", root) == grouped.resolve()


def test_video_file_falls_back_to_a_walk_for_an_unseen_layout(tmp_path: Path) -> None:
    root = tmp_path / "videos"
    odd = make_video(root / "Videos_L21_a" / "video" / "extra" / "L21_V009.mp4")
    assert video_file("L21_V009", root) == odd.resolve()


def test_video_file_returns_none_rather_than_raising_when_absent(tmp_path: Path) -> None:
    root = tmp_path / "videos"
    root.mkdir()
    assert video_file("L21_V001", root) is None
    assert video_file("L21_V001", tmp_path / "not-created") is None


@pytest.mark.parametrize("bad", ["../secrets", "L21/V001", "L21_V001.mp4", ""])
def test_video_file_rejects_ids_that_are_not_video_ids(tmp_path: Path, bad: str) -> None:
    # This id arrives as a URL path segment on /api/aic/filmstrip.
    assert video_file(bad, tmp_path) is None


@pytest.mark.parametrize("escape_kind", ["directory", "file"])
def test_video_file_rejects_symlink_escape(tmp_path: Path, escape_kind: str) -> None:
    root = tmp_path / "authorized"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    secret = make_video(outside / "L21_V001.mp4")
    try:
        if escape_kind == "directory":
            (root / "Videos_L21_a").symlink_to(outside, target_is_directory=True)
        else:
            nested = root / "Videos_L21_a" / "video" / "extra"
            nested.mkdir(parents=True)
            (nested / "L21_V001.mp4").symlink_to(secret)
    except OSError as exc:
        pytest.skip(f"host cannot create symbolic links: {exc}")

    assert video_file("L21_V001", root) is None
    assert "L21_V001" not in index_videos(root)


def test_index_videos_walks_once_for_every_layout(tmp_path: Path) -> None:
    """The bulk lookup the env gate uses instead of one rglob per id."""
    root = tmp_path / "videos"
    make_video(root / "L21_V001.mp4")
    make_video(root / "Videos_L22" / "video" / "L22_V007.mp4")

    index = index_videos(root)
    assert sorted(index) == ["L21_V001", "L22_V007"]
    assert index["L22_V007"].name == "L22_V007.mp4"


def test_index_videos_is_empty_rather_than_raising_without_a_root(tmp_path: Path) -> None:
    assert index_videos(tmp_path / "never-created") == {}


# --------------------------------------------------------------------------- #
# fps provenance
# --------------------------------------------------------------------------- #


def test_video_fps_comes_from_map_keyframes_not_from_the_container(tmp_path: Path) -> None:
    """The CSV is authoritative even when the container disagrees."""
    video_id = "L25_V004"
    root = tmp_path / "videos"
    make_video(root / f"{video_id}.mp4", fps=FPS)  # container says 25
    map_dir = tmp_path / "map"
    make_map_csv(map_dir, video_id, [(1, 0.0, 29.97, 0), (2, 3.0, 29.97, 90)])

    assert video_fps(video_id, map_dir) == 29.97

    result = probe(
        video_id, center_frame=5, radius_seconds=0.0, root=root, map_dir=map_dir, with_images=False
    )
    assert result["fps"] == 29.97
    assert video_id in result["fps_source"]


def test_video_fps_raises_when_the_csv_is_missing(tmp_path: Path) -> None:
    with pytest.raises(FrameProbeError, match="no map-keyframes CSV"):
        video_fps("L21_V001", tmp_path)


# --------------------------------------------------------------------------- #
# window arithmetic
# --------------------------------------------------------------------------- #


def test_window_indices_always_contains_the_centre() -> None:
    assert window_indices(100, 3, 1) == [97, 98, 99, 100, 101, 102, 103]
    assert window_indices(100, 4, 2) == [96, 98, 100, 102, 104]
    # A stride that does not divide the radius must not drop the centre.
    assert 100 in window_indices(100, 5, 3)


def test_window_indices_clips_below_zero_and_caps_nearest_first() -> None:
    assert window_indices(2, 5, 1)[0] == 0
    capped = window_indices(100, 10, 1, limit=5)
    assert capped == [98, 99, 100, 101, 102]


@pytest.mark.parametrize("stride,radius", [(0, 5), (-1, 5)])
def test_window_indices_rejects_a_stride_below_one(stride: int, radius: int) -> None:
    with pytest.raises(ValueError, match="stride"):
        window_indices(10, radius, stride)


# --------------------------------------------------------------------------- #
# the claim: decode at N returns the N-th encoded frame
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("index", [0, 1, 7, 13, 29])
def test_decoding_at_an_index_returns_the_frame_written_at_that_index(
    tmp_path: Path, index: int
) -> None:
    path = make_video(tmp_path / "clip.mp4")
    frames, _ = decode_frames(path, [index], fps=FPS)

    assert [f.frame_idx for f in frames] == [index]
    got = float(frames[0].image.mean())
    # mp4v shifts the level by a couple of units; neighbours are 8 apart, so the
    # nearest written value is unambiguous.
    nearest = min(range(FRAMES), key=lambda i: abs(grey_for(i) - got))
    assert nearest == index, f"decoded grey {got:.1f} looks like frame {nearest}, asked for {index}"


def test_a_whole_window_decodes_in_index_order_with_no_gaps(tmp_path: Path) -> None:
    path = make_video(tmp_path / "clip.mp4")
    wanted = [10, 11, 12, 13, 14]
    frames, seek_exact = decode_frames(path, wanted, fps=FPS)

    assert [f.frame_idx for f in frames] == wanted
    assert seek_exact is True
    greys = [float(f.image.mean()) for f in frames]
    assert greys == sorted(greys), "frames came back out of order"


def test_pts_time_matches_the_index_over_fps(tmp_path: Path) -> None:
    """The decoder's own timestamp, not a number we computed for it."""
    path = make_video(tmp_path / "clip.mp4")
    frames, _ = decode_frames(path, [0, 7, 20], fps=FPS)
    for frame in frames:
        assert frame.pts_time == pytest.approx(frame.frame_idx / FPS, abs=0.001)
        assert frame.nominal_time == pytest.approx(frame.frame_idx / FPS, abs=1e-6)


def test_decode_frames_stops_cleanly_past_the_end_of_the_video(tmp_path: Path) -> None:
    path = make_video(tmp_path / "clip.mp4")
    frames, _ = decode_frames(path, [28, 29, 30, 500], fps=FPS)
    assert [f.frame_idx for f in frames] == [28, 29]


def test_decode_frames_reports_an_unopenable_file(tmp_path: Path) -> None:
    broken = tmp_path / "broken.mp4"
    broken.write_bytes(b"not a video")
    with pytest.raises(FrameProbeError, match="cannot open video"):
        decode_frames(broken, [0], fps=FPS)


def test_probe_refuses_when_the_video_is_not_on_disk(tmp_path: Path) -> None:
    map_dir = tmp_path / "map"
    make_map_csv(map_dir, "L21_V001", [(1, 0.0, 25.0, 0)])
    with pytest.raises(FrameProbeError, match=VIDEO_DIR_ENV):
        probe("L21_V001", center_frame=10, root=tmp_path / "videos", map_dir=map_dir)


def test_probe_needs_exactly_one_centre(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="exactly one"):
        probe("L21_V001", center_frame=1, center_time=1.0, map_dir=tmp_path)
    with pytest.raises(ValueError, match="exactly one"):
        probe("L21_V001", map_dir=tmp_path)


def test_probe_converts_a_centre_time_with_the_btc_fps(tmp_path: Path) -> None:
    video_id = "L21_V001"
    root = tmp_path / "videos"
    make_video(root / f"{video_id}.mp4")
    map_dir = tmp_path / "map"
    make_map_csv(map_dir, video_id, [(1, 0.0, 25.0, 0)])

    result = probe(
        video_id,
        center_time=0.4,  # 0.4 s * 25 fps = frame 10
        radius_seconds=0.08,  # +/- 2 frames
        root=root,
        map_dir=map_dir,
    )
    assert result["center_frame"] == 10
    assert result["radius_frames"] == 2
    assert [f.frame_idx for f in result["frames"]] == [8, 9, 10, 11, 12]


# --------------------------------------------------------------------------- #
# the acceptance gate, and proof it can fail
# --------------------------------------------------------------------------- #


def _parity_fixture(tmp_path: Path, reference_index: int) -> dict:
    """A video, a map CSV pinning n=1 to frame 13, and a reference JPEG."""
    video_id = "L21_V001"
    root = tmp_path / "videos"
    path = make_video(root / f"{video_id}.mp4")
    map_dir = tmp_path / "map"
    make_map_csv(map_dir, video_id, [(1, 0.52, 25.0, 13)])

    frames, _ = decode_frames(path, [reference_index], fps=25.0)
    keyframes_root = tmp_path / "keyframes"
    (keyframes_root / video_id).mkdir(parents=True)
    cv2.imwrite(str(keyframes_root / video_id / "001.jpg"), frames[0].image)
    return {
        "video_id": video_id,
        "root": root,
        "map_dir": map_dir,
        "keyframes_root": keyframes_root,
    }


def test_parity_matches_at_offset_zero_when_the_reference_is_that_frame(tmp_path: Path) -> None:
    fx = _parity_fixture(tmp_path, reference_index=13)
    result = keyframe_parity(
        fx["video_id"],
        1,
        root=fx["root"],
        map_dir=fx["map_dir"],
        keyframes_root=fx["keyframes_root"],
    )
    assert result.frame_idx == 13
    assert result.best_offset == 0
    assert result.matched is True
    assert result.distance == min(result.distances.values())


def test_parity_fails_when_the_reference_is_a_neighbouring_frame(tmp_path: Path) -> None:
    """Negative control — a gate that cannot fail proves nothing.

    If our ``frame_idx`` convention were off by three, this is exactly what the
    real gate would report on BTC data.
    """
    fx = _parity_fixture(tmp_path, reference_index=16)
    result = keyframe_parity(
        fx["video_id"],
        1,
        root=fx["root"],
        map_dir=fx["map_dir"],
        keyframes_root=fx["keyframes_root"],
    )
    assert result.best_offset == 3
    assert result.matched is False


def test_parity_is_blocked_not_passed_when_the_keyframe_image_is_absent(tmp_path: Path) -> None:
    video_id = "L21_V001"
    root = tmp_path / "videos"
    make_video(root / f"{video_id}.mp4")
    map_dir = tmp_path / "map"
    make_map_csv(map_dir, video_id, [(1, 0.52, 25.0, 13)])

    with pytest.raises(FrameProbeError, match="no BTC keyframe image"):
        keyframe_parity(
            video_id, 1, root=root, map_dir=map_dir, keyframes_root=tmp_path / "keyframes"
        )


def test_parity_is_blocked_when_the_video_is_absent(tmp_path: Path) -> None:
    fx = _parity_fixture(tmp_path, reference_index=13)
    with pytest.raises(FrameProbeError, match="no source video"):
        keyframe_parity(
            fx["video_id"],
            1,
            root=tmp_path / "elsewhere",
            map_dir=fx["map_dir"],
            keyframes_root=fx["keyframes_root"],
        )
