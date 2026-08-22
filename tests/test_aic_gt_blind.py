"""Blind pooled GT annotation (scripts.aic_gt_blind) — blocker B7.

The properties under test are the ones the protocol rests on. If the worksheet
leaks a rank, or a drawn query can slip out of the denominator, the tool is
worse than useless: it produces a number that *looks* debiased.
"""

from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.aic_gt_blind import (  # noqa: E402
    ArmRow,
    MetadataArm,
    _fold,
    _terms,
    build_pool,
    draw_sample,
    item_id,
    main,
    tokenize,
)


def _rng() -> random.Random:
    return random.Random(0)


class TestSampleIsPreRegistered:
    def test_same_seed_draws_the_same_queries(self):
        ids = [f"q{i:02d}" for i in range(50)]
        assert draw_sample(ids, 10, 7) == draw_sample(ids, 10, 7)

    def test_a_different_seed_draws_a_different_sample(self):
        ids = [f"q{i:02d}" for i in range(50)]
        assert draw_sample(ids, 10, 7) != draw_sample(ids, 10, 8)

    def test_input_order_cannot_change_the_draw(self):
        # The pool is built from dict iteration order elsewhere; if that leaked
        # into the draw, re-running after an unrelated edit would silently
        # re-register a different sample.
        ids = [f"q{i:02d}" for i in range(50)]
        shuffled = list(reversed(ids))
        assert draw_sample(ids, 10, 7) == draw_sample(shuffled, 10, 7)

    def test_asking_for_more_than_exists_takes_everything(self):
        ids = ["b", "a", "c"]
        assert draw_sample(ids, 99, 1) == ["a", "b", "c"]
        assert draw_sample(ids, None, 1) == ["a", "b", "c"]


class TestPoolHidesTheRanking:
    def _arms(self):
        return {
            "armA": {"q1": [ArmRow(1, "V1", 100), ArmRow(2, "V2", 200)]},
            "armB": {"q1": [ArmRow(1, "V3", 300), ArmRow(2, "V1", 100)]},
        }

    def test_the_same_entry_point_from_two_arms_is_one_item(self):
        pool = build_pool("q1", self._arms(), 5, 2, [], _rng(), 1)
        keys = [item.dedup_key for item in pool]
        assert len(keys) == len(set(keys)) == 3
        v1 = next(item for item in pool if item.dedup_key == ("V1", 100))
        assert {c["arm"] for c in v1.contributors} == {"armA", "armB"}

    def test_item_id_ignores_arm_and_rank(self):
        # Two runs that disagree about ranking must produce identical handles,
        # otherwise sorting by item_id reconstructs the ranking.
        swapped = {
            "armA": {"q1": [ArmRow(1, "V2", 200), ArmRow(2, "V1", 100)]},
            "armB": {"q1": [ArmRow(1, "V1", 100), ArmRow(2, "V3", 300)]},
        }
        a = {
            item_id(1, "q1", i.video_id, i.frame_id)
            for i in build_pool("q1", self._arms(), 5, 2, [], _rng(), 1)
        }
        b = {
            item_id(1, "q1", i.video_id, i.frame_id)
            for i in build_pool("q1", swapped, 5, 2, [], _rng(), 1)
        }
        assert a == b

    def test_worksheet_order_is_not_rank_order(self):
        arms = {"armA": {"q1": [ArmRow(i, f"V{i}", i * 10) for i in range(1, 21)]}}
        pool = build_pool("q1", arms, 20, 2, [], random.Random(3), 1)
        assert [item.video_id for item in pool] != [f"V{i}" for i in range(1, 21)]

    def test_per_video_cap_limits_entry_points_but_the_key_keeps_the_truth(self):
        arms = {"armA": {"q1": [ArmRow(1, "V1", 10), ArmRow(2, "V1", 20), ArmRow(3, "V1", 30)]}}
        pool = build_pool("q1", arms, 5, 2, [], _rng(), 1)
        assert len(pool) == 2
        dropped = build_pool.last_dropped
        assert [d["frame_id"] for d in dropped] == [30]

    def test_metadata_candidates_enter_as_video_level_entry_points(self):
        pool = build_pool("q1", {}, 5, 2, [("V9", 4.2, ["cuon chay"])], _rng(), 1)
        assert [(i.video_id, i.frame_id) for i in pool] == [("V9", None)]
        assert pool[0].contributors[0]["arm"] == "metadata"


class TestTextHandling:
    def test_folding_strips_diacritics_and_d_stroke(self):
        assert _fold("Đồng Nai") == "dong nai"

    def test_stopwords_and_single_syllables_are_dropped(self):
        assert "la" not in tokenize("đây là một con hổ")
        assert "hai" not in tokenize("hai con hổ")

    def test_bigrams_survive_because_vietnamese_words_are_multi_syllable(self):
        assert "cuc quang" in _terms("ánh sáng cực quang")


class TestMetadataArm:
    MEDIA = {
        "V1": {"title": "CUỐN CHAY ĐẬU HỦ RAU RỪNG", "description": "món ngon mỗi ngày"},
        "V2": {"title": "60 Giây Sáng - Ngày 01082024", "description": "món ngon mỗi ngày"},
        "V3": {"title": "60 Giây Chiều - Ngày 02082024", "description": "món ngon mỗi ngày"},
    }

    def test_a_distinctive_term_points_at_its_video(self):
        arm = MetadataArm(self.MEDIA, max_df=1)
        ranked = arm.rank("cảnh cuốn chay đậu hủ", depth=2)
        assert ranked and ranked[0][0] == "V1"

    def test_a_term_shared_by_the_whole_corpus_points_at_nothing(self):
        arm = MetadataArm(self.MEDIA, max_df=1)
        assert arm.rank("món ngon mỗi ngày", depth=2) == []

    def test_a_query_with_no_shared_term_returns_nothing(self):
        arm = MetadataArm(self.MEDIA, max_df=2)
        assert arm.rank("phi hành gia ngoài không gian", depth=2) == []


class TestEndToEnd:
    def _fixture(self, tmp_path: Path) -> tuple[Path, Path]:
        queries = tmp_path / "queries.jsonl"
        queries.write_text(
            "\n".join(
                json.dumps({"id": f"q{i}", "type": "kis", "query_vi": "cuốn chay"})
                for i in range(1, 5)
            )
            + "\n",
            encoding="utf-8",
        )
        arm = tmp_path / "arm1.csv"
        rows = ["query_id,rank,video_id,frame_id,answer_text"]
        for i in range(1, 5):
            for rank in range(1, 4):
                rows.append(f"q{i},{rank},V{rank},{rank * 100},")
        arm.write_text("\n".join(rows) + "\n", encoding="utf-8")
        return queries, arm

    def test_worksheet_carries_no_arm_and_no_rank(self, tmp_path: Path):
        queries, arm = self._fixture(tmp_path)
        out = tmp_path / "out"
        assert (
            main(
                [
                    "pool",
                    "--queries",
                    str(queries),
                    "--arm",
                    f"arm1={arm}",
                    "--seed",
                    "1",
                    "--depth",
                    "3",
                    "--metadata-depth",
                    "0",
                    "-o",
                    str(out),
                ]
            )
            == 0
        )
        text = (out / "worksheet.jsonl").read_text(encoding="utf-8")
        assert "rank" not in text
        assert "arm1" not in text
        for line in text.splitlines():
            for item in json.loads(line)["items"]:
                assert set(item) == {"item_id", "video_id", "frame_id"}
        # …and the ranking is still recoverable afterwards, from the key alone.
        key = [
            json.loads(line)
            for line in (out / "key.jsonl").read_text(encoding="utf-8").splitlines()
        ]
        assert all(row["contributors"] for row in key)

    def test_manifest_pins_the_denominator_and_the_key_hash(self, tmp_path: Path):
        queries, arm = self._fixture(tmp_path)
        out = tmp_path / "out"
        main(
            [
                "pool",
                "--queries",
                str(queries),
                "--arm",
                f"arm1={arm}",
                "--seed",
                "1",
                "--sample",
                "3",
                "--metadata-depth",
                "0",
                "-o",
                str(out),
            ]
        )
        manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        assert len(manifest["denominator"]) == manifest["denominator_size"] == 3
        assert len(manifest["key_sha256"]) == 64

    def test_an_unresolved_query_stays_in_the_denominator(self, tmp_path: Path, capsys):
        queries, arm = self._fixture(tmp_path)
        out = tmp_path / "out"
        main(
            [
                "pool",
                "--queries",
                str(queries),
                "--arm",
                f"arm1={arm}",
                "--seed",
                "1",
                "--metadata-depth",
                "0",
                "-o",
                str(out),
            ]
        )
        # Only one of the four drawn queries ever gets ground truth.
        gt = tmp_path / "gt.jsonl"
        gt.write_text(
            json.dumps({"query_id": "q1", "type": "kis", "video_id": "V1", "ranges": [[90, 110]]})
            + "\n",
            encoding="utf-8",
        )
        main(
            [
                "score",
                "--manifest",
                str(out / "manifest.json"),
                "--gt",
                str(gt),
                "--system",
                f"arm1={arm}",
            ]
        )
        printed = capsys.readouterr().out
        assert "resolved by annotation: 1" in printed
        assert "unresolved -> score 0 : 3" in printed
        # q1 is a perfect hit; over the registered 4 it must land at 1/4 of that.
        assert "0.2500" in printed and "1.0000" in printed

    def test_qa_score_uses_answer_text_from_ranked_csv(self, tmp_path: Path, capsys):
        queries = tmp_path / "queries.jsonl"
        queries.write_text(
            json.dumps({"id": "q1", "type": "qa", "query_vi": "câu hỏi"}) + "\n",
            encoding="utf-8",
        )
        arm = tmp_path / "arm1.csv"
        arm.write_text(
            "query_id,rank,video_id,frame_id,answer_text\n"
            "q1,1,V1,100,Hỏa hồng Nhật Tảo oanh thiên địa\n",
            encoding="utf-8",
        )
        out = tmp_path / "out"
        assert (
            main(
                [
                    "pool",
                    "--queries",
                    str(queries),
                    "--arm",
                    f"arm1={arm}",
                    "--seed",
                    "1",
                    "--metadata-depth",
                    "0",
                    "-o",
                    str(out),
                ]
            )
            == 0
        )
        gt = tmp_path / "gt.jsonl"
        gt.write_text(
            json.dumps(
                {
                    "query_id": "q1",
                    "type": "qa",
                    "video_id": "V1",
                    "ranges": [[90, 110]],
                    "answers": ["Hỏa hồng Nhật Tảo oanh thiên địa"],
                },
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )
        assert (
            main(
                [
                    "score",
                    "--manifest",
                    str(out / "manifest.json"),
                    "--gt",
                    str(gt),
                    "--system",
                    f"arm1={arm}",
                ]
            )
            == 0
        )
        printed = capsys.readouterr().out
        assert "resolved by annotation: 1" in printed
        assert "1.0000" in printed
