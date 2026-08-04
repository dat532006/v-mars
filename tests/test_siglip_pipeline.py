"""Tests for the W4 SigLIP embedding CLI helpers."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from pipelines import run_siglip


class SiglipPipelineTest(unittest.TestCase):
    def test_default_cli_uses_approved_open_clip_siglip_model(self) -> None:
        with mock.patch.object(sys, "argv", ["run_siglip.py"]):
            args = run_siglip.parse_args()

        self.assertEqual(args.output, "data/embeddings/siglip")
        self.assertEqual(args.model, "ViT-B-16-SigLIP-256")
        self.assertEqual(args.pretrained, "webli")

    def test_versioned_output_paths(self) -> None:
        combined, metadata, manifest = run_siglip.resolve_combined_output_paths(
            Path("data/embeddings/siglip"), "v001"
        )

        self.assertEqual(combined.name, "all_embeddings_v001.npy")
        self.assertEqual(metadata.name, "frame_metadata_v001.json")
        self.assertEqual(manifest.name, "run_manifest_v001.json")

    def test_overwrite_guard_rejects_existing_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "all_embeddings_v001.npy"
            path.write_bytes(b"existing")

            with self.assertRaises(FileExistsError):
                run_siglip.ensure_artifacts_can_be_written([path], overwrite=False)


if __name__ == "__main__":
    unittest.main()
