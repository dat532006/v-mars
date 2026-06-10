"""Tests for Tier-B brand synonym expansion at the retrieval layer."""

from __future__ import annotations

import unittest

from backend.utils.text_normalization import normalized_variants, strip_accents


class BrandExpansionTest(unittest.TestCase):
    """Verify that brand queries expand to expected synonyms via _QUERY_ALIASES."""

    def _variants_lower(self, query: str) -> set[str]:
        return {v.lower() for v in normalized_variants(query)}

    # -- Government / organizations --

    def test_ubnd_expands_to_uy_ban(self) -> None:
        variants = self._variants_lower("UBND")
        self.assertIn("uy ban", variants)
        self.assertIn("uy ban nhan dan", variants)

    def test_uy_ban_expands_to_ubnd(self) -> None:
        variants = self._variants_lower("uy ban")
        self.assertIn("ubnd", variants)

    # -- Media brands --

    def test_vtv_expands_to_vtv_world(self) -> None:
        variants = self._variants_lower("VTV")
        self.assertIn("vtv world", variants)

    def test_vtv_world_expands_to_vtv(self) -> None:
        variants = self._variants_lower("VTV World")
        self.assertIn("vtv", variants)

    # -- Automotive / tech brands --

    def test_vinfast_expands_to_vf9(self) -> None:
        variants = self._variants_lower("VinFast")
        self.assertIn("vf 9", variants)
        self.assertIn("vf9", variants)

    def test_vf9_expands_to_vinfast(self) -> None:
        variants = self._variants_lower("VF 9")
        self.assertIn("vinfast", variants)

    def test_vingroup_expands_to_vinfast(self) -> None:
        variants = self._variants_lower("Vingroup")
        self.assertIn("vinfast", variants)

    # -- OCR mis-readings --

    def test_vimfast_ocr_misread_expands_to_vinfast(self) -> None:
        variants = self._variants_lower("VIMFAST")
        self.assertIn("vinfast", variants)

    def test_vihfast_ocr_misread_expands_to_vinfast(self) -> None:
        variants = self._variants_lower("VIHFAST")
        self.assertIn("vinfast", variants)

    # -- Countries --

    def test_han_quoc_expands_to_korea(self) -> None:
        variants = self._variants_lower("HÀN QUỐC")
        # strip_accents produces "han quoc" which should match the alias key
        self.assertIn("korea", variants)

    def test_korea_expands_to_han_quoc(self) -> None:
        variants = self._variants_lower("Korea")
        self.assertIn("han quoc", variants)

    def test_nhat_ban_expands_to_japan(self) -> None:
        variants = self._variants_lower("NHẬT BẢN")
        self.assertIn("japan", variants)

    # -- No false expansion --

    def test_random_word_does_not_expand(self) -> None:
        variants = self._variants_lower("bicycle")
        self.assertEqual(variants, {"bicycle"})

    # -- Unaccent alias lookup --

    def test_alias_lookup_uses_strip_accents(self) -> None:
        """Accented query 'HÀN QUỐC' should match alias key 'han quoc' via strip_accents."""
        self.assertEqual(strip_accents("HÀN QUỐC"), "han quoc")
        self.assertEqual(strip_accents("NHẬT BẢN"), "nhat ban")
        self.assertEqual(strip_accents("TRUNG QUỐC"), "trung quoc")


if __name__ == "__main__":
    unittest.main()
