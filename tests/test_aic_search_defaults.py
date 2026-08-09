from __future__ import annotations

import numpy as np

from backend.aic.corpus import Corpus, CorpusRow
from backend.aic.densify import NeighborSpans
from backend.aic.media_info import MediaInfoStore
from scripts.aic_search import run_query


class _EncoderStub:
    def encode_one(self, text: str) -> np.ndarray:
        assert text
        return np.array([1.0, 0.0], dtype=np.float32)


def _corpus() -> Corpus:
    rows = [
        CorpusRow(
            row=index,
            video_id="V1",
            n=index + 1,
            frame_idx=1000 + index * 10,
            pts_time=float(index),
            shot_id=index,
        )
        for index in range(120)
    ]
    features = np.zeros((len(rows), 2), dtype=np.float32)
    features[:, 0] = 1.0
    return Corpus(features=features, rows=rows)


def test_run_query_default_emits_only_mapped_frames() -> None:
    corpus = _corpus()
    spans = NeighborSpans.from_corpus(corpus)
    mapped = {(row.video_id, row.frame_idx) for row in corpus.rows}

    slots = run_query(
        "q1",
        "news anchor",
        _EncoderStub(),
        corpus,
        MediaInfoStore({}),
        spans,
        lexical_mode="overlap",
    )

    assert len(slots) == 100
    assert all(slot.offset == 0 for slot in slots)
    assert all((slot.video_id, slot.frame_id) in mapped for slot in slots)
