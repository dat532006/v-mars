import cv2
import numpy as np
import torch

from transformers import AutoProcessor, AutoModel

from backend.aic.frames import (
    decode_frames,
    video_fps,
    video_file,
)
from backend.aic.keyframes import keyframe_file
from backend.aic.keyframe_map import KeyframeMap


MODEL = "google/siglip2-so400m-patch14-384"

# Các video đã smoke decode thành công trên máy này.
VIDEOS = [
    "L21_V001",  # 30 FPS
    "L22_V001",  # 30 FPS
    "L23_V014",  # 25 FPS
]

TARGET_TOTAL = 100


# ---------------------------------------------------------
# Load model exactly once
# ---------------------------------------------------------

print("Loading:", MODEL)

proc = AutoProcessor.from_pretrained(MODEL)

model = (
    AutoModel.from_pretrained(
        MODEL,
        dtype=torch.float16,
    )
    .to("cuda")
    .eval()
)

print("GPU:", torch.cuda.get_device_name(0))


# ---------------------------------------------------------
# Same embedding path for JPEG and decoded frame
# ---------------------------------------------------------

def embed(bgr):
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)

    px = proc(
        images=rgb,
        return_tensors="pt",
    )["pixel_values"]

    px = px.half().to("cuda")

    with torch.no_grad():
        out = model.get_image_features(
            pixel_values=px
        )

    # Newer transformers may return BaseModelOutputWithPooling
    if hasattr(out, "pooler_output"):
        f = out.pooler_output
    else:
        f = out

    f = f.float().cpu().numpy()[0]

    return f / (np.linalg.norm(f) + 1e-12)


# ---------------------------------------------------------
# Find available BTC keyframes
# ---------------------------------------------------------

km = KeyframeMap.load()

candidates = []

for vid in VIDEOS:

    n = 1

    while True:

        jpg_path = keyframe_file(vid, n)

        if jpg_path is None:
            break

        candidates.append(
            (vid, n, jpg_path)
        )

        n += 1

    print(
        f"{vid}: {n - 1} BTC keyframes found"
    )


if not candidates:
    raise RuntimeError(
        "No BTC keyframes found."
    )


# ---------------------------------------------------------
# Spread 100 samples across available keyframes
# ---------------------------------------------------------

sample_count = min(
    TARGET_TOTAL,
    len(candidates)
)

positions = np.linspace(
    0,
    len(candidates) - 1,
    sample_count,
    dtype=int,
)

samples = [
    candidates[i]
    for i in positions
]

print()
print(
    f"Testing {len(samples)} JPEG/decode pairs..."
)


# ---------------------------------------------------------
# JPEG vs decoded frame
# ---------------------------------------------------------

cosines = []
failures = []


for i, (vid, n, jpg_path) in enumerate(
    samples,
    start=1,
):

    try:

        fps = video_fps(vid)
        path = video_file(vid)

        frame_idx = (
            km[vid].frame_idx_for_n(n)
        )

        decoded, seek_exact = decode_frames(
            path,
            [frame_idx],
            fps=fps,
            with_images=True,
        )

        if len(decoded) != 1:
            raise RuntimeError(
                f"decoded={len(decoded)}"
            )

        decoded_bgr = decoded[0].image

        if decoded_bgr is None:
            raise RuntimeError(
                "decoded image is None"
            )

        jpeg_bgr = cv2.imread(
            str(jpg_path),
            cv2.IMREAD_COLOR,
        )

        if jpeg_bgr is None:
            raise RuntimeError(
                f"cannot read {jpg_path}"
            )

        # SAME embedding function for both paths.
        jpeg_embedding = embed(jpeg_bgr)
        decoded_embedding = embed(decoded_bgr)

        cosine = float(
            np.dot(
                jpeg_embedding,
                decoded_embedding,
            )
        )

        cosines.append(cosine)

        print(
            f"[{i:03d}/{len(samples)}] "
            f"{vid} n={n} "
            f"frame={frame_idx} "
            f"decoded={decoded[0].frame_idx} "
            f"exact={seek_exact} "
            f"cos={cosine:.6f}"
        )

    except Exception as exc:

        failures.append(
            (vid, n, str(exc))
        )

        print(
            f"[FAIL] {vid} n={n}: {exc}"
        )


# ---------------------------------------------------------
# Result
# ---------------------------------------------------------

if not cosines:
    raise RuntimeError(
        "All JPEG-domain samples failed."
    )


x = np.asarray(
    cosines,
    dtype=np.float32,
)

median = float(np.median(x))


print()
print("=" * 60)
print("JPEG DOMAIN SHIFT RESULT")
print("=" * 60)

print("Requested :", len(samples))
print("Successful:", len(cosines))
print("Failed    :", len(failures))

print()
print(f"Median : {median:.6f}")
print(f"Mean   : {np.mean(x):.6f}")
print(f"Min    : {np.min(x):.6f}")
print(f"P05    : {np.percentile(x, 5):.6f}")
print(f"P95    : {np.percentile(x, 95):.6f}")
print(f"Max    : {np.max(x):.6f}")

print()

if median > 0.98:

    print(
        "DECISION: RAW PIXEL PASS"
    )

elif median >= 0.95:

    print(
        "DECISION: JPEG Q~90 BEFORE ENCODE"
    )

else:

    print(
        "DECISION: REPORT TO LEADER"
    )

if failures:

    print()
    print("FAILURES:")

    for failure in failures:
        print(failure)