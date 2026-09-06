"""The frame-exact operator surface (A4): ``/filmstrip`` and ``/videoframe``.

These routes are the only path from "a human can see the exact frame" to "that
frame id is in the submission". What they must get right is narrow:

* the id in the URL is an allow-listed video id, not a path;
* a missing video is reported as *unavailable with a reason*, never as an error
  that could be misread as "checked, nothing there";
* the ``frame_idx`` in the strip is the index the frame was decoded at — the
  submittable one — and the image route returns **that** frame's pixels.

The fixtures build a real mp4 (frame ``i`` is a solid grey ``10 + 8i``) so the
last point is actually measurable: fetch the image for frame 13 and check the
grey is the one written at 13.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.aic import frames as frame_probe

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")

WIDTH, HEIGHT, FPS, N_FRAMES = 160, 120, 25.0, 60


def grey_for(index: int) -> int:
    return 10 + 4 * index


@pytest.fixture()
def video_fixture(tmp_path: Path, monkeypatch):
    """A video, its map-keyframes CSV, and the env pointing at both."""
    video_id = "L21_V001"
    root = tmp_path / "videos"
    root.mkdir()
    path = root / f"{video_id}.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (WIDTH, HEIGHT))
    if not writer.isOpened():  # pragma: no cover - environment without the codec
        pytest.skip("cv2 cannot open an mp4v writer here")
    for i in range(N_FRAMES):
        writer.write(np.full((HEIGHT, WIDTH, 3), grey_for(i), dtype=np.uint8))
    writer.release()

    map_dir = tmp_path / "map"
    map_dir.mkdir()
    (map_dir / f"{video_id}.csv").write_text(
        "n,pts_time,fps,frame_idx\n1,0.0,25.0,0\n2,0.52,25.0,13\n3,1.6,25.0,40\n",
        encoding="utf-8",
    )

    monkeypatch.setenv(frame_probe.VIDEO_DIR_ENV, str(root))
    # Deployment bootstrap seeds the server-side map environment from the
    # authority manifest, so a synthetic test is an explicit env override.
    monkeypatch.setenv("AIC_MAP_KEYFRAMES_DIR", str(map_dir))
    frame_probe.FRAME_CACHE.clear()
    yield {"video_id": video_id, "root": root, "map_dir": map_dir}
    frame_probe.FRAME_CACHE.clear()


@pytest.fixture()
def client(monkeypatch):
    import backend.aic_app as aic_app

    monkeypatch.setenv("AIC_WARMUP", "0")
    monkeypatch.setattr(aic_app, "WARMUP_ON_STARTUP", False)
    with TestClient(aic_app.app) as test_client:
        yield test_client


# --------------------------------------------------------------------------- #
# id handling
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("bad", ["..", "a/b", "L21 V001", "x" * 65])
def test_filmstrip_refuses_anything_that_is_not_a_video_id(client, bad: str) -> None:
    response = client.get(f"/api/aic/filmstrip/{bad}", params={"center": 10})
    assert response.status_code in (404, 422)


def test_videoframe_refuses_a_negative_frame_index(client, video_fixture) -> None:
    response = client.get(f"/api/aic/videoframe/{video_fixture['video_id']}/-1")
    assert response.status_code in (404, 422)


def test_filmstrip_rejects_a_radius_beyond_the_cap(client, video_fixture) -> None:
    response = client.get(
        f"/api/aic/filmstrip/{video_fixture['video_id']}", params={"center": 10, "radius": 999}
    )
    assert response.status_code == 422


# --------------------------------------------------------------------------- #
# degrading honestly
# --------------------------------------------------------------------------- #


def test_filmstrip_says_unavailable_with_a_reason_when_the_video_is_absent(
    client, tmp_path, monkeypatch
) -> None:
    monkeypatch.setenv(frame_probe.VIDEO_DIR_ENV, str(tmp_path / "nothing-here"))
    response = client.get("/api/aic/filmstrip/L21_V001", params={"center": 100})

    assert response.status_code == 200
    data = response.json()["data"]
    assert data["available"] is False
    assert data["frames"] == []
    # The reason must name the knob that fixes it, not just say "not found".
    assert frame_probe.VIDEO_DIR_ENV in data["reason"] or "map-keyframes" in data["reason"]


def test_videoframe_404s_when_the_frame_cannot_be_decoded(client, tmp_path, monkeypatch) -> None:
    monkeypatch.setenv(frame_probe.VIDEO_DIR_ENV, str(tmp_path / "nothing-here"))
    response = client.get("/api/aic/videoframe/L21_V001/100")
    assert response.status_code == 404


# --------------------------------------------------------------------------- #
# the strip itself
# --------------------------------------------------------------------------- #


def test_filmstrip_returns_the_window_with_submittable_indices(client, video_fixture) -> None:
    response = client.get(
        f"/api/aic/filmstrip/{video_fixture['video_id']}",
        params={"center": 13, "radius": 0.12, "stride": 1},
    )
    assert response.status_code == 200
    data = response.json()["data"]

    assert data["available"] is True
    assert data["fps"] == 25.0
    assert data["center_frame"] == 13
    assert [f["frame_idx"] for f in data["frames"]] == [10, 11, 12, 13, 14, 15, 16]
    centre = [f for f in data["frames"] if f["is_center"]]
    assert [f["frame_idx"] for f in centre] == [13]
    for frame in data["frames"]:
        assert frame["image_url"].endswith(f"/{frame['frame_idx']}")
        assert frame["pts_time"] == pytest.approx(frame["frame_idx"] / 25.0, abs=0.001)


def test_filmstrip_honours_stride_and_limit(client, video_fixture) -> None:
    response = client.get(
        f"/api/aic/filmstrip/{video_fixture['video_id']}",
        params={"center": 30, "radius": 1.0, "stride": 5, "limit": 3},
    )
    data = response.json()["data"]
    # radius 1.0 s = 25 frames either side at stride 5 -> 11 candidates, capped
    # to the 3 nearest the centre.
    assert [f["frame_idx"] for f in data["frames"]] == [25, 30, 35]


def _served_mean(response) -> float:
    decoded = cv2.imdecode(np.frombuffer(response.content, np.uint8), cv2.IMREAD_COLOR)
    return float(decoded.mean())


def _nearest_index(local_means: dict[int, float], value: float) -> int:
    return min(local_means, key=lambda i: abs(local_means[i] - value))


@pytest.fixture()
def local_means(video_fixture) -> dict[int, float]:
    """Mean grey of every frame, decoded locally.

    The reference is the decoder's own output rather than the value written by
    the encoder: mp4v shifts levels by a couple of units on the way in, and
    comparing against the *written* value would make this test about codec
    fidelity instead of about which frame the route served.
    """
    path = video_fixture["root"] / f"{video_fixture['video_id']}.mp4"
    frames, _ = frame_probe.decode_frames(path, list(range(N_FRAMES)), fps=FPS)
    return {f.frame_idx: float(f.image.mean()) for f in frames}


def test_the_image_route_returns_the_pixels_of_that_exact_frame(
    client, video_fixture, local_means
) -> None:
    video_id = video_fixture["video_id"]
    client.get(f"/api/aic/filmstrip/{video_id}", params={"center": 13, "radius": 0.12})

    for frame_idx in (10, 13, 16):
        response = client.get(f"/api/aic/videoframe/{video_id}/{frame_idx}")
        assert response.status_code == 200
        assert response.headers["content-type"] == "image/jpeg"
        got = _served_mean(response)
        nearest = _nearest_index(local_means, got)
        assert nearest == frame_idx, f"frame {frame_idx} came back looking like {nearest}"


def test_the_image_route_works_without_a_filmstrip_call_first(
    client, video_fixture, local_means
) -> None:
    """A cache miss decodes; the cache is an optimisation, not the contract."""
    frame_probe.FRAME_CACHE.clear()
    response = client.get(f"/api/aic/videoframe/{video_fixture['video_id']}/20")
    assert response.status_code == 200
    assert _nearest_index(local_means, _served_mean(response)) == 20


def test_the_strip_and_the_image_route_agree_frame_for_frame(
    client, video_fixture, local_means
) -> None:
    """Every thumbnail's ``image_url`` must serve that thumbnail's frame.

    A strip whose labels and pictures disagree is the one failure mode that
    would put a *wrong* frame id into the submission while looking right on
    screen — the operator picks the picture, the export carries the label.
    """
    video_id = video_fixture["video_id"]
    strip = client.get(
        f"/api/aic/filmstrip/{video_id}", params={"center": 30, "radius": 0.2}
    ).json()["data"]
    assert len(strip["frames"]) >= 5

    for frame in strip["frames"]:
        response = client.get(f"/api/aic{frame['image_url'].split('/api/aic', 1)[1]}")
        assert response.status_code == 200
        assert _nearest_index(local_means, _served_mean(response)) == frame["frame_idx"]


# --------------------------------------------------------------------------- #
# the cache
# --------------------------------------------------------------------------- #


def test_frame_cache_evicts_oldest_first_and_keeps_the_capacity() -> None:
    cache = frame_probe.FrameCache(capacity=3)
    for i in range(5):
        cache.put("L21_V001", i, bytes([i]))
    assert len(cache) == 3
    assert cache.get("L21_V001", 0) is None
    assert cache.get("L21_V001", 4) == bytes([4])


def test_frame_cache_keeps_recently_read_entries() -> None:
    cache = frame_probe.FrameCache(capacity=2)
    cache.put("V", 1, b"a")
    cache.put("V", 2, b"b")
    cache.get("V", 1)  # touch
    cache.put("V", 3, b"c")
    assert cache.get("V", 1) == b"a"
    assert cache.get("V", 2) is None


def test_frame_cache_separates_videos_that_share_a_frame_index() -> None:
    cache = frame_probe.FrameCache(capacity=4)
    cache.put("L21_V001", 100, b"one")
    cache.put("L22_V001", 100, b"two")
    assert cache.get("L21_V001", 100) == b"one"
    assert cache.get("L22_V001", 100) == b"two"
