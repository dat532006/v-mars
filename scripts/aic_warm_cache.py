"""Fill the local HuggingFace cache with exactly the towers the arms will use.

Run this **while the network still works**. Everything else in the competition
path runs with ``HF_HUB_OFFLINE=1``; if a tower's weights are not in ``HF_HOME``
by then, that arm dies at warmup and there is no way to fix it without a
network.

Why this script exists rather than "just load an encoder for each corpus"
(R6-10). The obvious loop is over corpora, calling ``make_text_encoder(
corpus.embed_space)``. That is *not* what the arms do. ``arm1`` declares
``encoder="clip"``, so it takes ``build_encoder``'s ``kind == "clip"`` branch and
ends up on ``timm/vit_base_patch32_clip_224.openai`` — while
``make_text_encoder`` on the very same corpus returns
``MultilingualClipTextEncoder``, a completely different repo
(``sentence-transformers/clip-ViT-B-32-multilingual-v1``). Warming by corpus
therefore downloads a tower **no default arm uses** and still leaves arm1 unable
to start. Round 6 hit exactly this and fetched 0.55 GB of the wrong weights.

So the loop here is over ``DEFAULT_ARMS`` and goes through ``build_encoder(
arm.encoder, corpus)`` — the same function ``service`` and ``aic_search`` call.
There is no second copy of the tower-selection rule to drift.

    py scripts/aic_warm_cache.py                  # warm every default arm
    py scripts/aic_warm_cache.py --check          # verify only, download nothing

``--check`` sets ``HF_HUB_OFFLINE=1`` itself, so it answers the only question
that matters on competition morning: *would these arms start with the network
unplugged?* Exit 1 if any would not.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.corpus import load_corpus  # noqa: E402
from backend.aic.service import DEFAULT_ARMS, build_encoder  # noqa: E402


def _cache_bytes(root: Path) -> int:
    return sum(f.stat().st_size for f in root.rglob("*") if f.is_file()) if root.exists() else 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--check",
        action="store_true",
        help="offline verification only: force HF_HUB_OFFLINE=1 and report which "
        "arms could not load. Downloads nothing; exits 1 if any arm would fail.",
    )
    args = parser.parse_args()

    if args.check:
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"

    hf_home = os.environ.get("HF_HOME", "")
    print(f"HF_HOME       : {hf_home or '(unset -- HuggingFace will use ~/.cache/huggingface)'}")
    print(
        f"mode          : {'CHECK (offline, no downloads)' if args.check else 'WARM (may download)'}"
    )
    if not hf_home:
        # The whole point of R6-10: the repo used to name two different caches,
        # and picking the wrong one produced no symptom beyond one startup line.
        print(
            "WARNING: HF_HOME is unset, so this warms a cache the competition run "
            "will probably not read. Set it to the one path the AIC docs name "
            '(PowerShell: $env:HF_HOME="D:\\hf-cache") and re-run.'
        )

    before = _cache_bytes(Path(hf_home)) if hf_home else 0
    failures: list[str] = []

    for arm in DEFAULT_ARMS:
        print(f"\n[{arm.name}] {arm.label}")
        print(f"  corpus_dir  : {arm.corpus_dir}")
        print(f"  encoder kind: {arm.encoder}")
        started = time.time()
        try:
            corpus = load_corpus(arm.corpus_dir)
            encoder = build_encoder(arm.encoder, corpus)
            # Construction is lazy in all three towers, so it proves nothing on
            # its own -- exactly the R6-09 trap. One real encode is what forces
            # the weights to resolve.
            encoder.encode_one("warm the cache")
        except Exception as exc:  # noqa: BLE001 - reported per arm, never swallowed
            print(f"  -> FAILED after {time.time() - started:.1f}s: {type(exc).__name__}: {exc}")
            failures.append(arm.name)
            continue
        model_name = getattr(encoder, "model_name", type(encoder).__name__)
        print(f"  tower       : {type(encoder).__name__} ({model_name})")
        print(f"  -> ok in {time.time() - started:.1f}s")

    if hf_home:
        after = _cache_bytes(Path(hf_home))
        print(
            f"\ncache {hf_home}: {after / 1e9:.2f} GB (+{(after - before) / 1e9:.2f} GB this run)"
        )

    if failures:
        print(f"\n{len(failures)}/{len(DEFAULT_ARMS)} arm(s) could NOT load: {', '.join(failures)}")
        print(
            "With the network unplugged these arms will fail at warmup and "
            "/api/aic/status will report load_error for them."
            if args.check
            else "Re-run with a network, or fix HF_HOME, before going offline."
        )
        return 1

    print(f"\nall {len(DEFAULT_ARMS)} arm(s) loaded their weights.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
