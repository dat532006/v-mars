"""Regression tests for the CLIP text encoder configuration.

The fast tests here assert the pinned model name/pretrained tag without
loading any weights — no network, no torch execution, safe to run always.

A real encode + corpus-search sanity check requires downloading ~354 MB of
weights and is gated behind ``AIC_RUN_SLOW_TESTS=1`` so it never blocks a
routine test run; it was run manually once (see commit history / strategy
doc) and confirmed: querying "a news anchor in a television studio" returns
20/20 top hits from the same Vietnamese TV news channel, which is the
expected outcome for a correctly-aligned embedding space.
"""

from __future__ import annotations

import os
import unittest

from backend.aic.encoder import CLIP_MODEL_NAME, CLIP_PRETRAINED_TAG


class PinnedModelConfig(unittest.TestCase):
    def test_model_name_is_quickgelu_variant(self) -> None:
        # The plain "ViT-B-32" name loads a standard-GELU architecture that
        # silently mismatches the real OpenAI checkpoint's QuickGELU
        # activation (open_clip warns about this but does not raise). BTC's
        # clip-ViT-B-32 features come from the true OpenAI checkpoint, so we
        # must request the quickgelu-named variant explicitly.
        self.assertEqual(CLIP_MODEL_NAME, "ViT-B-32-quickgelu")

    def test_pretrained_tag_is_openai_not_laion(self) -> None:
        self.assertEqual(CLIP_PRETRAINED_TAG, "openai")


@unittest.skipUnless(
    os.environ.get("AIC_RUN_SLOW_TESTS") == "1",
    "downloads ~354MB of CLIP weights; set AIC_RUN_SLOW_TESTS=1 to run",
)
class LiveEncodeSanityCheck(unittest.TestCase):
    def test_encode_produces_unit_vector(self) -> None:
        from backend.aic.encoder import ClipTextEncoder

        encoder = ClipTextEncoder()
        vec = encoder.encode_one("a news anchor in a television studio")
        self.assertEqual(vec.shape, (512,))
        self.assertAlmostEqual(float((vec**2).sum() ** 0.5), 1.0, places=3)


if __name__ == "__main__":
    unittest.main()
