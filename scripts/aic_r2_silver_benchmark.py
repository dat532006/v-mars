"""Replay Round 2 Silver GT on locked assets and measure bounded Phase 5 cuts.

The benchmark never calls Silver GT official truth.  Global retrieval is built
once per query; Stage-1 Phase 5 configurations reuse that bundle.  Holdout mode
requires an explicit frozen configuration and a one-shot marker.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.aic.atomic_io import atomic_write_text
from backend.aic.r2_silver import (
    STAGE_ORDER,
    StageSnapshot,
    build_boundary_ledger,
    load_silver_gt,
    ranking_metrics,
)
from backend.aic.request_embeddings import RequestEmbeddingCache
from backend.aic.search_v2.aggregation import aggregate_retrieval_bundle
from backend.aic.search_v2.localization import (
    PHASE5_MAX_ROWS_SCORED,
    Phase3PlusContestOutcome,
    RefinementRuns,
    RetainedFrame,
    TargetSelection,
    apply_verifier_adjustments,
    build_localization_bundle,
    build_refinement_bundle,
    rematch_refinement,
    retain_within_video_candidates,
    run_within_video_refinement,
    select_final_slots,
    select_refinement_targets,
)
from backend.aic.search_v2.temporal import build_temporal_bundle
from backend.aic.service import DEFAULT_ARMS, AicSearchService
from scripts.aic_searchv2_calibrate import CalibrationBlocked, verify_archived_authority

STAGE1_CONFIGS = (
    (5, 1, False),
    (5, 3, True),
    (5, 5, True),
    (10, 1, False),
    (10, 3, True),
    (10, 5, True),
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_text(path: Path, text: str) -> None:
    with atomic_write_text(path, newline="\n") as handle:
        handle.write(text)


def _write_json(path: Path, payload: Any) -> None:
    _write_text(path, json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")


def _service(authority: dict[str, Any]) -> AicSearchService:
    arm1 = authority["arm1_corpus_dir"]
    arm23 = authority["so400m_corpus_dir"]
    arms = tuple(
        replace(
            arm,
            corpus_dir=arm1 if arm.name == "arm1" else arm23,
            objects_index=str(Path(arm1) / "objects.jsonl")
            if arm.name == "arm1"
            else arm.objects_index,
        )
        for arm in DEFAULT_ARMS
    )
    return AicSearchService(arms=arms, media_dir=authority["media_dir"], verify_hash=False)


def _workspace_queries(path: Path) -> dict[int, dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    result: dict[int, dict[str, Any]] = {}
    for record in payload.get("queries", []):
        match = re.search(r"p2-(\d+)-", str(record.get("query_id", "")))
        if match:
            result[int(match.group(1))] = record
    return result


def _verify_submission_source(
    records: tuple[Any, ...], *, submission_dir: Path, submission_zip: Path
) -> dict[str, Any]:
    expected_zip = "70269a5ebc4db13767a74d1edfaaeb19dd41e9d4bcb7ce248310deb028d88d56"
    if _sha256(submission_zip) != expected_zip:
        raise CalibrationBlocked("Round 2 14.8 submission ZIP SHA-256 mismatch")
    verified = 0
    for record in records:
        source = record.source_submission
        path = submission_dir / str(source["csv_file"])
        if path.stat().st_size != int(source["csv_bytes"]) or _sha256(path) != source["csv_sha256"]:
            raise CalibrationBlocked(f"Round 2 submission CSV mismatch for {record.query_id}")
        first_line = path.read_text(encoding="utf-8-sig").splitlines()[0]
        if first_line != source["first_row_raw"]:
            raise CalibrationBlocked(f"Round 2 submission first-row mismatch for {record.query_id}")
        next(csv.reader([first_line]))
        verified += 1
    return {
        "status": "EXACT",
        "zip_sha256": expected_zip,
        "verified_csv_count": verified,
        "submission_dir": str(submission_dir.resolve()),
    }


def _candidate(
    *,
    video_id: str,
    frame_idx: int | None,
    rank: int,
    score: float | None = None,
    clue_id: str | None = None,
    channel: str | None = None,
    official_n: int | None = None,
    selected: bool | None = None,
    retained: bool | None = None,
    drop_reason: str | None = None,
    truncation_boundary: str | None = None,
) -> dict[str, Any]:
    return {
        "video_id": video_id,
        "frame_idx": frame_idx,
        "official_n": official_n,
        "clue_id": clue_id,
        "arm_channel": channel,
        "score": score,
        "rank": rank,
        "selected": selected,
        "retained": retained,
        "drop_reason": drop_reason,
        "truncation_boundary": truncation_boundary,
    }


def _snapshot(stage: str, candidates: tuple[dict[str, Any], ...]) -> StageSnapshot:
    if stage in {"raw_arm1", "raw_arm2", "raw_arm3", "phase4", "phase5_rematch"}:
        return StageSnapshot(stage, candidates, loss_boundary=False)
    if stage in {"phase3", "phase5_target"}:
        return StageSnapshot(stage, candidates, tracks_frame=False)
    return StageSnapshot(stage, candidates)


def _snapshots(legacy: Any, source: Any, outcome: Any) -> tuple[StageSnapshot, ...]:
    snapshots: list[StageSnapshot] = []
    for arm_index, arm in enumerate(legacy.arms, start=1):
        rows = tuple(
            _candidate(
                video_id=slot.video_id,
                frame_idx=int(slot.frame_id),
                rank=rank,
                score=float(slot.score),
                channel=arm.name,
            )
            for rank, slot in enumerate(arm.slots, start=1)
        )
        snapshots.append(_snapshot(f"raw_arm{arm_index}", rows))
    snapshots.append(
        _snapshot(
            "legacy_rrf",
            tuple(
                _candidate(
                    video_id=item.video_id,
                    frame_idx=int(item.frame_id),
                    rank=rank,
                    score=float(item.score),
                    channel="legacy_rrf",
                )
                for rank, item in enumerate(legacy.fused, start=1)
            ),
        )
    )
    snapshots.append(
        _snapshot(
            "phase2b",
            tuple(
                _candidate(
                    video_id=item.frame.video_id,
                    frame_idx=item.frame.frame_idx,
                    official_n=item.frame.official_n,
                    rank=item.rank,
                    score=item.score,
                    clue_id=item.clue_id,
                    channel=item.channel_id,
                )
                for item in source.evidence
            ),
        )
    )
    snapshots.append(
        _snapshot(
            "phase3",
            tuple(
                _candidate(video_id=item.video_id, frame_idx=None, rank=rank, score=item.score)
                for rank, item in enumerate(outcome.aggregation.videos, start=1)
            ),
        )
    )
    phase4_rows = []
    for rank, hypothesis in enumerate(outcome.temporal.hypotheses, start=1):
        for step in hypothesis.steps:
            if step.frame is not None:
                phase4_rows.append(
                    _candidate(
                        video_id=hypothesis.video_id,
                        frame_idx=step.frame.frame_idx,
                        official_n=step.frame.official_n,
                        rank=rank,
                        score=step.score,
                        clue_id=step.clue_id,
                    )
                )
    snapshots.append(_snapshot("phase4", tuple(phase4_rows)))
    snapshots.append(
        _snapshot(
            "phase5_target",
            tuple(
                _candidate(
                    video_id=video_id,
                    frame_idx=None,
                    rank=rank,
                    selected=True,
                )
                for rank, video_id in enumerate(
                    outcome.target_selection.admitted_video_ids, start=1
                )
            ),
        )
    )
    full_rows = []
    retained_rows = []
    for run in outcome.refinement_runs.runs:
        retained_ranks = {frame.rank_within_video for frame in run.frames}
        for rank, item in enumerate(run.observed_candidates, start=1):
            full_rows.append(
                _candidate(
                    video_id=item.row.video_id,
                    frame_idx=item.row.frame_idx,
                    official_n=item.row.n,
                    rank=rank,
                    score=float(item.score),
                    clue_id=run.target.clue_id,
                    channel=run.arm,
                    selected=True,
                    retained=rank in retained_ranks,
                    drop_reason=None if rank in retained_ranks else "PHASE5_RETAIN_DEPTH",
                    truncation_boundary=None if rank in retained_ranks else "max_frames_per_clue",
                )
            )
        for frame in run.frames:
            retained_rows.append(
                _candidate(
                    video_id=frame.candidate.row.video_id,
                    frame_idx=frame.candidate.row.frame_idx,
                    official_n=frame.candidate.row.n,
                    rank=frame.rank_within_video,
                    score=float(frame.candidate.score),
                    clue_id=run.target.clue_id,
                    channel=run.arm,
                    selected=True,
                    retained=True,
                )
            )
    snapshots.append(_snapshot("within_video_full", tuple(full_rows)))
    snapshots.append(_snapshot("phase5_retained", tuple(retained_rows)))
    rematch_rows = []
    for rank, hypothesis in enumerate(outcome.rematch.hypotheses, start=1):
        for step in hypothesis.steps:
            if step.frame is not None:
                rematch_rows.append(
                    _candidate(
                        video_id=hypothesis.video_id,
                        frame_idx=step.frame.frame_idx,
                        official_n=step.frame.official_n,
                        rank=rank,
                        score=step.score,
                        clue_id=step.clue_id,
                        retained=True,
                    )
                )
    snapshots.append(_snapshot("phase5_rematch", tuple(rematch_rows)))
    snapshots.append(
        _snapshot(
            "x3_final",
            tuple(
                _candidate(
                    video_id=item.video_id,
                    frame_idx=int(item.frame_id),
                    rank=rank,
                    score=float(item.score),
                    channel="+".join(item.arms),
                    retained=True,
                )
                for rank, item in enumerate(outcome.final_selection.slots, start=1)
            ),
        )
    )
    return tuple(snapshots)


def _rebuild_ledger(record: Any, saved: dict[str, Any]) -> dict[str, Any]:
    observations = saved["ledger"]["observations"]
    snapshots = tuple(_snapshot(stage, tuple(observations.get(stage, ()))) for stage in STAGE_ORDER)
    ledger = dict(build_boundary_ledger(record, snapshots))
    ledger["silver_confidence"] = record.confidence
    ledger["query_type"] = record.query_type
    ledger["observations"] = observations
    return ledger


def _weighted_reciprocal_rank(records: Any, ranked: dict[str, list[dict[str, Any]]]) -> float:
    numerator = 0.0
    denominator = 0.0
    for record in records:
        candidates = ranked.get(record.query_id)
        if candidates is None:
            continue
        rank = next(
            (
                item["rank"]
                for item in candidates
                if item["video_id"] == record.video_id
                and item["frame_idx"] in record.mapped_frame_ids
            ),
            None,
        )
        denominator += record.confidence_weight
        numerator += record.confidence_weight * (0.0 if rank is None else 1.0 / rank)
    return numerator / denominator if denominator else 0.0


def _derive_contest_outcome(
    *,
    source: Any,
    aggregation: Any,
    temporal: Any,
    selection: TargetSelection,
    full_runs: RefinementRuns,
    legacy_fused: Any,
    frame_resolver: Any,
    shot_map: Any,
    max_videos: int,
    frames_per_clue: int,
    shot_diverse: bool,
) -> Phase3PlusContestOutcome:
    admitted_ids = selection.admitted_video_ids[:max_videos]
    admitted = frozenset(admitted_ids)
    cut_selection = TargetSelection(
        targets=tuple(target for target in selection.targets if target.video_id in admitted),
        stop_reasons=selection.stop_reasons,
        admitted_video_ids=admitted_ids,
    )
    derived_runs = []
    for run in full_runs.runs:
        if run.target.video_id not in admitted:
            continue
        retained, truncated = retain_within_video_candidates(
            run.observed_candidates,
            max_frames_per_clue=frames_per_clue,
            shot_map=shot_map,
            shot_diverse=shot_diverse,
        )
        derived_runs.append(
            replace(
                run,
                frames=tuple(
                    RetainedFrame(
                        target=run.target,
                        candidate=candidate,
                        rank_within_video=rank,
                        arm=run.arm,
                    )
                    for rank, candidate in retained
                ),
                truncated=truncated,
            )
        )
    runs = RefinementRuns(
        runs=tuple(derived_runs),
        rows_scored=sum(run.rows_scored for run in derived_runs),
        stop_reasons=full_runs.stop_reasons,
        embedding_cache_diagnostics=full_runs.embedding_cache_diagnostics,
    )
    refinement = build_refinement_bundle(
        source,
        temporal,
        runs,
        frame_resolver=frame_resolver,
        max_videos=max_videos,
        max_frames_per_clue=frames_per_clue,
        max_rows_scored=PHASE5_MAX_ROWS_SCORED,
    )
    rematch = rematch_refinement(refinement, temporal, max_videos=max_videos)
    localization = build_localization_bundle(
        refinement,
        rematch,
        max_frames_per_clue=frames_per_clue,
    )
    adjusted = apply_verifier_adjustments(localization, ())
    final = select_final_slots(adjusted, legacy_fused, shot_map=shot_map)
    return Phase3PlusContestOutcome(
        source_candidate_count=len(source.candidates),
        aggregation=aggregation,
        temporal=temporal,
        target_selection=cut_selection,
        refinement_runs=runs,
        refinement=refinement,
        rematch=rematch.bundle,
        localization=localization,
        adjusted_localization=adjusted,
        final_selection=final,
    )


def run(args: argparse.Namespace) -> dict[str, Any]:
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.split == "holdout":
        if args.holdout_open_token != "OPEN_ONCE" or args.frozen_config is None:
            raise CalibrationBlocked(
                "holdout requires --frozen-config and --holdout-open-token OPEN_ONCE"
            )
        marker = args.out_dir / "HOLDOUT_OPENED.json"
        if marker.exists():
            raise CalibrationBlocked("holdout marker already exists; the one-shot gate is consumed")
        configs = [
            tuple(
                json.loads(args.frozen_config.read_text(encoding="utf-8"))[key]
                for key in ("max_videos", "frames_per_clue", "shot_diverse")
            )
        ]
    else:
        configs = list(STAGE1_CONFIGS)

    all_silver_records = load_silver_gt(args.fixture)
    source_submission_audit = _verify_submission_source(
        all_silver_records,
        submission_dir=args.submission_dir,
        submission_zip=args.submission_zip,
    )
    records_all = tuple(record for record in all_silver_records if record.split == args.split)
    records = tuple(record for record in records_all if record.query_type != "TRAKE")
    workspace = _workspace_queries(args.workspace)
    missing = [record.query_id for record in records if record.query_number not in workspace]
    if missing:
        raise CalibrationBlocked(f"workspace lacks frozen typed query authority for: {missing}")
    authority = verify_archived_authority(args.authority_archive_root, args.media_dir)
    service = _service(authority)
    warmup = service.warmup()
    if warmup:
        raise CalibrationBlocked(f"service warmup failed: {warmup!r}")
    arm_name = "arm2" if "arm2" in service.arms else next(iter(service.arms))
    arm = service.arms[arm_name]
    frame_resolver = service.frame_resolver(arm.corpus_dir)
    shot_map = service.shot_map(arm.corpus_dir)

    results: dict[str, dict[str, Any]] = {
        f"v{max_videos}_f{frames}_{'diverse' if diverse else 'prefix'}": {
            "config": {
                "max_videos": max_videos,
                "frames_per_clue": frames,
                "shot_diverse": diverse,
            },
            "ranked": {},
            "rows_scored": 0,
            "runtime_ms": 0.0,
            "truncated_queries": 0,
            "ledgers": [],
        }
        for max_videos, frames, diverse in configs
    }
    for index, record in enumerate(records, start=1):
        checkpoint_dir = args.out_dir / "checkpoints" / args.split / record.query_id
        checkpoint_paths = {label: checkpoint_dir / f"{label}.json" for label in results}
        if all(path.exists() for path in checkpoint_paths.values()):
            for label, bucket in results.items():
                saved = json.loads(checkpoint_paths[label].read_text(encoding="utf-8"))
                ledger = _rebuild_ledger(record, saved)
                saved["ledger"] = ledger
                _write_json(checkpoint_paths[label], saved)
                bucket["ledgers"].append(ledger)
                bucket["ranked"][record.query_id] = saved["ranked"]
                bucket["rows_scored"] += saved["rows_scored"]
                bucket["runtime_ms"] += saved["runtime_ms"]
                bucket["truncated_queries"] += saved["truncated"]
            print(
                f"R2_REPLAY={index}/{len(records)} QUERY={record.query_id} CHECKPOINT=REUSED",
                flush=True,
            )
            continue
        query = workspace[record.query_number]
        source_text = str(query["btc_source_text"])
        source_sha = str(query["btc_source_sha256"])
        if (
            source_sha != record.query.get("sha256")
            or hashlib.sha256(source_text.encode("utf-8")).hexdigest() != source_sha
        ):
            raise CalibrationBlocked(f"typed source identity mismatch for {record.query_id}")
        legacy = service.search(
            query_vi=source_text,
            query_en=str(query["search_text_en"]),
            query_id=str(query["query_id"]),
            query_type=str(query["query_type"]),
            enable_search_v2=False,
        )
        sidecar = service._search_v2_sidecar_outcome(
            query_id=str(query["query_id"]),
            query_type=str(query["query_type"]),
            source_text=source_text,
            source_text_sha256=source_sha,
        )
        if sidecar.bundle is None or sidecar.resolver is None:
            raise CalibrationBlocked(
                f"validated Phase2B bundle unavailable for {record.query_id}: {sidecar.record}"
            )
        phase5_shared_started = time.perf_counter()
        aggregation = aggregate_retrieval_bundle(sidecar.bundle)
        temporal = build_temporal_bundle(
            aggregation,
            sidecar.bundle.evidence,
            clues=sidecar.bundle.clues,
        )
        widest_selection = select_refinement_targets(
            temporal,
            source_clues=sidecar.bundle.clues,
            clue_text_by_id=sidecar.clue_text_by_id,
            resolver=sidecar.resolver,
            max_videos=max(int(config[0]) for config in configs),
        )
        full_runs = run_within_video_refinement(
            service,
            widest_selection,
            max_frames_per_clue=1,
            max_rows_scored=PHASE5_MAX_ROWS_SCORED,
            arm_name=arm_name,
            embedding_cache=RequestEmbeddingCache(),
        )
        phase5_shared_ms = (time.perf_counter() - phase5_shared_started) * 1000.0
        for (max_videos, frames, diverse), (label, bucket) in zip(
            configs, results.items(), strict=True
        ):
            started = time.perf_counter()
            outcome = _derive_contest_outcome(
                source=sidecar.bundle,
                aggregation=aggregation,
                temporal=temporal,
                selection=widest_selection,
                full_runs=full_runs,
                legacy_fused=legacy.fused,
                frame_resolver=frame_resolver,
                shot_map=shot_map,
                max_videos=int(max_videos),
                frames_per_clue=int(frames),
                shot_diverse=bool(diverse),
            )
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            snapshots = _snapshots(legacy, sidecar.bundle, outcome)
            ledger = dict(build_boundary_ledger(record, snapshots))
            ledger["silver_confidence"] = record.confidence
            ledger["query_type"] = record.query_type
            ledger["observations"] = {
                snapshot.stage: list(snapshot.candidates) for snapshot in snapshots
            }
            bucket["ledgers"].append(ledger)
            bucket["ranked"][record.query_id] = [
                {
                    "video_id": item.video_id,
                    "frame_idx": int(item.frame_id),
                    "shot_id": shot_map.get((item.video_id, int(item.frame_id))),
                    "rank": rank,
                }
                for rank, item in enumerate(outcome.final_selection.slots, start=1)
            ]
            bucket["rows_scored"] += outcome.refinement_runs.rows_scored
            bucket["runtime_ms"] += phase5_shared_ms + elapsed_ms
            bucket["truncated_queries"] += int(outcome.refinement.bounds.truncated)
            _write_json(
                checkpoint_paths[label],
                {
                    "schema": "aic.r2.silver_benchmark.checkpoint.v1",
                    "query_id": record.query_id,
                    "config": bucket["config"],
                    "ranked": bucket["ranked"][record.query_id],
                    "rows_scored": outcome.refinement_runs.rows_scored,
                    "runtime_ms": phase5_shared_ms + elapsed_ms,
                    "truncated": int(outcome.refinement.bounds.truncated),
                    "ledger": ledger,
                },
            )
            print(
                f"R2_REPLAY={index}/{len(records)} CONFIG={label} QUERY={record.query_id} ROWS={outcome.refinement_runs.rows_scored} SHARED_MS={phase5_shared_ms:.1f} DERIVE_MS={elapsed_ms:.1f}",
                flush=True,
            )

    compact_results = []
    for label, bucket in results.items():
        metrics = dict(ranking_metrics(records, bucket["ranked"], shot_map=shot_map))
        metrics["weighted_frame_mrr"] = _weighted_reciprocal_rank(records, bucket["ranked"])
        metrics["rows_scored"] = bucket["rows_scored"]
        metrics["runtime_ms"] = bucket["runtime_ms"]
        metrics["truncated_rate"] = bucket["truncated_queries"] / len(records)
        ledger_path = args.out_dir / f"boundary-ledger-{args.split}-{label}.jsonl"
        _write_text(
            ledger_path,
            "".join(
                json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n"
                for row in bucket["ledgers"]
            ),
        )
        compact_results.append(
            {
                "label": label,
                "config": bucket["config"],
                "metrics": metrics,
                "boundary_ledger": str(ledger_path),
            }
        )

    report = {
        "schema": "aic.r2.silver_benchmark.v1",
        "ground_truth_class": "SILVER_GT",
        "engineering_gt": True,
        "official_gt": False,
        "split": args.split,
        "query_count": len(records),
        "excluded_query_ids": [
            record.query_id for record in records_all if record.query_type == "TRAKE"
        ],
        "exclusion_reason": "TRAKE uses its dedicated temporal engine, not the KIS/QA Phase5 path",
        "fixture_sha256": _sha256(args.fixture),
        "workspace_sha256": _sha256(args.workspace),
        "authority": authority,
        "source_submission_audit": source_submission_audit,
        "phase5_rows_bound": PHASE5_MAX_ROWS_SCORED,
        "results": compact_results,
    }
    report_path = args.out_dir / f"r2-silver-{args.split}-phase5-stage1.json"
    _write_text(report_path, json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    if args.split == "holdout":
        _write_text(
            args.out_dir / "HOLDOUT_OPENED.json",
            json.dumps({"count": 1, "report": str(report_path)}, indent=2) + "\n",
        )
    print(f"R2_SILVER_REPORT={report_path}")
    return report


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fixture", type=Path, default=Path("tests/fixtures/aic_r2_silver_gt_v1.jsonl")
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=Path("runs/workspaces/ws-20260828-123645-6ca82a/workspace.json"),
    )
    parser.add_argument(
        "--submission-dir",
        type=Path,
        default=Path(r"C:\Users\Admin\Downloads\submission14_8"),
    )
    parser.add_argument(
        "--submission-zip",
        type=Path,
        default=Path(r"C:\Users\Admin\Downloads\submission14_8.zip"),
    )
    parser.add_argument("--out-dir", type=Path, default=Path("runs/r2-silver-calibration"))
    parser.add_argument("--split", choices=("dev", "holdout"), default="dev")
    parser.add_argument("--frozen-config", type=Path)
    parser.add_argument("--holdout-open-token", default="")
    parser.add_argument(
        "--authority-archive-root",
        type=Path,
        default=Path(r"D:\AIC_Authority_Archive\SearchV2_Phase2B_LockedInputs_2026-08-27"),
    )
    parser.add_argument(
        "--media-dir",
        type=Path,
        default=Path(
            r"C:\Users\Admin\AppData\Local\Temp\aic_p2b_latency_gov_20260827\recovery\data\media-info-aic25-b1\media-info"
        ),
    )
    return parser


def main() -> int:
    run(_parser().parse_args())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
