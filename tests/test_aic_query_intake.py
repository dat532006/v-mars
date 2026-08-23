"""Parsing BTC's query package — the intake half of the UI-only workflow.

The cases here are the ones a competition night actually produces: a phase
prefix nobody's regex was written for, a TRAKE body whose labels BTC mistyped,
a Vietnamese query that must survive round-tripping byte-for-byte, and an
operator who drops the whole folder including the one file that is not a query.
"""

from __future__ import annotations

import hashlib

import pytest

from backend.aic import query_intake as qi

KIS_BODY = "Mẩu tin giới thiệu về đàn hổ tại một địa phương ở miền Nam.\n"
QA_BODY = "Trong đoạn video có 2 câu thơ. Hai câu thơ đó là gì?\n"
TRAKE_BODY = (
    "Đoạn video múa lân một con lân màu vàng đen trắng, tìm các sự kiện sau:\n"
    "E1: Lân quay vòng trên cột số 4.\n"
    "E2: Khoảnh khắc 4 chân hoàn toàn chạm đất.\n"
    "E3: Hai người biểu diễn chào ban giám khảo.\n"
    "E4: Con rồng cử động đầu.\n"
)


def _b(text: str) -> bytes:
    return text.encode("utf-8")


# --------------------------------------------------------------------------- #
# filenames
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "filename,expect_id,expect_type",
    [
        ("query-p1-2-kis.txt", "query-p1-2-kis", "kis"),
        ("query-p1-19-qa.txt", "query-p1-19-qa", "qa"),
        ("query-p1-4-trake.txt", "query-p1-4-trake", "trake"),
        # Not anchored on p1: a later phase must import with no code change.
        ("query-p2-7-kis.txt", "query-p2-7-kis", "kis"),
        ("query-p12-103-trake.txt", "query-p12-103-trake", "trake"),
        # 2025's shape — a bare number, no phase at all.
        ("query-5-kis.txt", "query-5-kis", "kis"),
        # BTC has shipped round-prefixed names before.
        ("pack1_query-1-qa.txt", "pack1_query-1-qa", "qa"),
    ],
)
def test_filename_yields_the_id_the_manifest_will_use(filename, expect_id, expect_type) -> None:
    """The id is the whole stem *including* the type suffix.

    That is what ``scripts/aic_import_btc_package.py`` writes into the manifest,
    and the packer's filename bridge resolves a manifest id to BTC's own CSV by
    trying ``query_id + ".csv"`` first. A shorter id here would silently stop
    matching on exactly the ids (phase-prefixed) that cannot be paired by number.
    """
    assert qi.parse_filename(filename) == (expect_id, expect_type)


def test_a_path_is_reduced_to_its_basename() -> None:
    assert qi.parse_filename("some/dir/query-p1-2-kis.txt")[0] == "query-p1-2-kis"


def test_a_non_txt_file_is_refused_by_extension() -> None:
    with pytest.raises(ValueError, match=qi.INVALID_EXTENSION):
        qi.parse_filename("query-p1-2-kis.pdf")


def test_an_unknown_type_suffix_says_so_rather_than_guessing() -> None:
    with pytest.raises(ValueError, match=qi.UNKNOWN_QUERY_TYPE):
        qi.parse_filename("query-p1-2-xyz.txt")


def test_a_name_with_no_type_suffix_is_refused_without_a_guess() -> None:
    with pytest.raises(ValueError, match=qi.INVALID_FILENAME):
        qi.parse_filename("notes.txt")


# --------------------------------------------------------------------------- #
# bodies
# --------------------------------------------------------------------------- #


def test_kis_keeps_btc_text_verbatim_and_hashes_the_bytes() -> None:
    parsed = qi.parse_query_file("query-p1-2-kis.txt", _b(KIS_BODY))

    assert parsed.query_type == "kis"
    # The source is byte-exact; only the *search* text is collapsed.
    assert parsed.btc_source_text == KIS_BODY
    assert parsed.btc_source_sha256 == hashlib.sha256(_b(KIS_BODY)).hexdigest()
    assert parsed.search_text_vi == KIS_BODY.strip()
    assert parsed.events == []
    assert parsed.n_events == 0


def test_vietnamese_survives_intake_unchanged() -> None:
    parsed = qi.parse_query_file("query-p1-2-kis.txt", _b(KIS_BODY))
    assert "Mẩu tin giới thiệu về đàn hổ" in parsed.search_text_vi
    assert parsed.btc_source_text.encode("utf-8") == _b(KIS_BODY)


def test_qa_import_leaves_the_answer_empty() -> None:
    parsed = qi.parse_query_file("query-p1-19-qa.txt", _b(QA_BODY))

    assert parsed.query_type == "qa"
    assert parsed.search_text_vi == QA_BODY.strip()
    # Nothing here tries to guess an answer out of the question.
    assert parsed.events == []


def test_trake_splits_events_and_keeps_the_context_line() -> None:
    parsed = qi.parse_query_file("query-p1-16-trake.txt", _b(TRAKE_BODY))

    assert parsed.n_events == 4
    assert parsed.search_text_vi.startswith("Đoạn video múa lân")
    assert parsed.events[0] == "Lân quay vòng trên cột số 4."
    assert parsed.events[3] == "Con rồng cử động đầu."


def test_official_manifest_policy_prepends_context_as_first_event() -> None:
    body = "Bối cảnh mở đầu.\nE1: một.\nE2: hai.\nE3: ba.\n"
    parsed = qi.parse_query_file("query-p1-16-trake.txt", _b(body))
    resolved = qi.apply_manifest_event_policy(
        parsed,
        {
            "type": "trake",
            "n_events": 4,
            "context_is_event": True,
            "source_sha256": parsed.btc_source_sha256,
        },
    )

    assert resolved.n_events == 4
    assert resolved.events == ["Bối cảnh mở đầu.", "một.", "hai.", "ba."]


def test_context_event_policy_never_applies_to_different_source_bytes() -> None:
    body = "Bối cảnh mở đầu.\nE1: một.\nE2: hai.\nE3: ba.\n"
    parsed = qi.parse_query_file("query-p1-16-trake.txt", _b(body))

    assert (
        qi.apply_manifest_event_policy(
            parsed,
            {
                "type": "trake",
                "n_events": 4,
                "context_is_event": True,
                "source_sha256": "0" * 64,
            },
        )
        == parsed
    )


def test_trake_without_a_context_line_is_fine() -> None:
    body = "E1: một.\nE2: hai.\n"
    parsed = qi.parse_query_file("query-p1-4-trake.txt", _b(body))
    assert parsed.search_text_vi == ""
    assert parsed.events == ["một.", "hai."]


@pytest.mark.parametrize("count", [1, 4, 5, 7])
def test_n_events_is_whatever_the_file_says(count) -> None:
    """Never assume 4. ``n_events = 1`` is a legal TRAKE query."""
    body = "".join(f"E{i}: moment {i}.\n" for i in range(1, count + 1))
    parsed = qi.parse_query_file("query-p1-9-trake.txt", _b(body))
    assert parsed.n_events == count
    assert len(parsed.events) == count


def test_a_trake_file_with_no_event_heads_is_refused() -> None:
    with pytest.raises(ValueError, match=qi.MALFORMED_TRAKE):
        qi.parse_query_file("query-p1-4-trake.txt", _b("just a paragraph\n"))


def test_a_skipped_event_index_is_refused_not_renumbered() -> None:
    with pytest.raises(ValueError, match="skip E2"):
        qi.parse_query_file("query-p1-4-trake.txt", _b("E1: a.\nE3: b.\n"))


def test_a_duplicate_event_index_is_refused() -> None:
    """BTC really shipped this: ``query-p1-18-trake.txt`` is labelled E1,E2,E2,E4.

    Refused rather than repaired. Renumbering would put a tuple on screen that
    is not the tuple BTC wrote, and the operator would never be told; the
    Copy/Paste form is the explicit repair path.
    """
    with pytest.raises(ValueError, match="repeat E2"):
        qi.parse_query_file("query-p1-18-trake.txt", _b("E1: a.\nE2: b.\nE2: c.\nE4: d.\n"))


def test_an_event_with_no_description_is_refused() -> None:
    with pytest.raises(ValueError, match=qi.MALFORMED_TRAKE):
        qi.parse_query_file("query-p1-4-trake.txt", _b("E1: a.\nE2:\n"))


def test_an_empty_file_is_refused() -> None:
    with pytest.raises(ValueError, match=qi.EMPTY_QUERY):
        qi.parse_query_file("query-p1-2-kis.txt", b"   \n\n")


def test_non_utf8_bytes_are_refused_rather_than_replaced() -> None:
    """A query with a replacement character is a *different* query.

    It would travel into the search vector looking perfectly normal, so there is
    no lossy fallback here.
    """
    with pytest.raises(ValueError, match=qi.ENCODING_ERROR):
        qi.parse_query_file("query-p1-2-kis.txt", b"\xff\xfe not utf-8")


def test_a_bom_is_stripped_but_the_text_is_otherwise_untouched() -> None:
    """Notepad on Windows writes one; it is not part of the query."""
    parsed = qi.parse_query_file("query-p1-2-kis.txt", _b("﻿" + KIS_BODY))
    assert parsed.btc_source_text == KIS_BODY
    # The digest still covers the bytes as they were on disk, BOM included —
    # it is lineage for the file, not for our reading of it.
    assert parsed.btc_source_sha256 == hashlib.sha256(_b("﻿" + KIS_BODY)).hexdigest()


def test_too_many_events_is_refused() -> None:
    body = "".join(f"E{i}: m{i}.\n" for i in range(1, qi.MAX_TRAKE_EVENTS + 2))
    with pytest.raises(ValueError, match=qi.TOO_MANY_EVENTS):
        qi.parse_query_file("query-p1-4-trake.txt", _b(body))


# --------------------------------------------------------------------------- #
# whole drops
# --------------------------------------------------------------------------- #


def test_a_mixed_drop_imports_the_good_files_and_names_the_bad_one() -> None:
    """One malformed file must not cost the operator the other three."""
    parsed, rejected = qi.parse_many(
        [
            ("query-p1-2-kis.txt", _b(KIS_BODY)),
            ("query-p1-19-qa.txt", _b(QA_BODY)),
            ("query-p1-16-trake.txt", _b(TRAKE_BODY)),
            ("query-p1-18-trake.txt", _b("E1: a.\nE2: b.\nE2: c.\nE4: d.\n")),
        ]
    )

    assert [p.query_id for p in parsed] == [
        "query-p1-2-kis",
        "query-p1-19-qa",
        "query-p1-16-trake",
    ]
    assert len(rejected) == 1
    assert rejected[0].filename == "query-p1-18-trake.txt"
    assert rejected[0].code == qi.MALFORMED_TRAKE


def test_a_drop_that_names_one_query_twice_keeps_the_first_and_reports_the_second() -> None:
    parsed, rejected = qi.parse_many(
        [
            ("query-p1-2-kis.txt", _b(KIS_BODY)),
            ("query-p1-2-kis.txt", _b("something else\n")),
        ]
    )

    assert len(parsed) == 1
    assert parsed[0].search_text_vi == KIS_BODY.strip()
    assert rejected[0].code == "DUPLICATE_IN_DROP"
    assert rejected[0].query_id == "query-p1-2-kis"


def test_every_file_in_a_drop_gets_a_verdict() -> None:
    """No silent skipping: the counts must add up to what was handed in."""
    files = [
        ("query-p1-2-kis.txt", _b(KIS_BODY)),
        ("readme.md", b"not a query"),
        ("query-p1-3-xyz.txt", _b("body")),
        ("query-p1-5-kis.txt", b"\xff\xfe"),
    ]
    parsed, rejected = qi.parse_many(files)

    assert len(parsed) + len(rejected) == len(files)
    assert {r.code for r in rejected} == {
        qi.INVALID_EXTENSION,
        qi.UNKNOWN_QUERY_TYPE,
        qi.ENCODING_ERROR,
    }
