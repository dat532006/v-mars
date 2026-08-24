"""Regression against the immutable Round 1 BTC package and real tokenizer."""

from pathlib import Path

import pytest

from backend.aic.encoder import SiglipTextEncoder
from backend.aic.service import long_query_warning
from scripts.aic_import_btc_real import _collapse

ROUND1_DIR = Path("docs/De_Thi/SOTUYEN1-bo-de-thi")
EXPECTED_OVER_BUDGET = {
    "query-p1-4-kis",
    "query-p1-5-kis",
    "query-p1-6-kis",
    "query-p1-7-kis",
    "query-p1-8-kis",
    "query-p1-11-kis",
    "query-p1-12-kis",
    "query-p1-14-kis",
    "query-p1-15-qa",
    "query-p1-16-trake",
    "query-p1-17-qa",
    "query-p1-18-kis",
    "query-p1-19-kis",
    "query-p1-20-kis",
    "query-p1-21-kis",
    "query-p1-23-kis",
    "query-p1-24-kis",
}


@pytest.mark.skipif(not ROUND1_DIR.is_dir(), reason="immutable Round 1 package unavailable")
def test_round1_warning_matches_real_siglip_tokenizer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setenv("TRANSFORMERS_OFFLINE", "1")
    encoder = SiglipTextEncoder(model_name="google/siglip2-so400m-patch14-384")
    try:
        warnings = {
            path.stem
            for path in ROUND1_DIR.glob("*.txt")
            if long_query_warning(
                path.stem,
                _collapse(path.read_text(encoding="utf-8-sig")),
                encoder,
            )
        }
    except OSError as exc:
        pytest.skip(f"production tokenizer is not present in the offline cache: {exc}")

    assert warnings == EXPECTED_OVER_BUDGET
    assert len(warnings) == 17
    assert "query-p1-5-kis" in warnings  # 52 words but 64 tokens: old heuristic missed it.
