"""Does the F3 fix proposed in the rehearsal report actually remove duplicates?

The report proposed a used-set: walk the rows of a query in rank order, keep a
set of the ``(video_id, frame_id)`` identities already emitted, and when a
centring target is already taken, skip the move and keep the original instead.

That reads as if it enforces uniqueness. It does not, and q8 is the reason:

    q8 r1  original 2986   centred 3010
    q8 r2  original 3010   centred 3010 (does not move)

r1 goes first, 3010 is free, r1 emits 3010. r2 does not move at all, so there is
no move to skip -- its *original* identity is the one that was just taken. The
used-set can only ever constrain a row that moves. A row that stays put walks
straight into the collision.

This script does not argue that. It runs it, on the real 81-query rehearsal
corpus, against the real corpus shot grouping, using the production
``shot_centers`` / ``center_rows`` imported read-only:

    S0  production today
    S1  the used-set exactly as the report proposed it
    S2  the conservative variant: never move onto an identity some other row
        already owns as its original
    S2b S2 plus tracking of mover outputs (the hole S2 leaves open)
    S3  collision groups solved as an assignment problem, which is what this
        actually is

The measured verdict of each is ``output duplicate count == 0`` or nothing.

    py runs/r1_duplicate_remediation/f3_strategy_sim.py
"""

from __future__ import annotations

import collections
import csv
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from scripts.aic_center_in_shot import center_rows, shot_centers  # noqa: E402
from scripts.validate_submission import load_query_manifest  # noqa: E402

FUSED = REPO / "runs/r1_final_rehearsal/fused.csv"
CENTERED = REPO / "runs/r1_final_rehearsal/fused_centered.csv"
MANIFEST = REPO / "runs/a1_rehearsal/query_manifest.jsonl"
CORPUS = REPO / "data/aic_corpus_so400m_reshot"
OUT = ROOT / "f3_strategy_sim.json"

Ident = tuple[str, int]


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def duplicates(assignment: dict[str, list[Ident]]) -> dict:
    """``{total excess rows, queries affected, group sizes, examples}``."""
    total = 0
    affected: list[str] = []
    sizes: collections.Counter[int] = collections.Counter()
    examples: list[str] = []
    for query_id, idents in assignment.items():
        counts = collections.Counter(idents)
        hit = False
        for ident, n in sorted(counts.items()):
            if n > 1:
                total += n - 1
                sizes[n] += 1
                hit = True
                if len(examples) < 8:
                    examples.append(f"{query_id}: {ident[0]}:{ident[1]} x{n}")
        if hit:
            affected.append(query_id)
    return {
        "duplicate_rows": total,
        "queries_affected": len(affected),
        "group_size_histogram": dict(sorted(sizes.items())),
        "examples": examples,
    }


def by_query(rows: list[dict[str, str]]) -> dict[str, list[dict[str, str]]]:
    out: dict[str, list[dict[str, str]]] = {}
    for row in rows:
        out.setdefault(row["query_id"], []).append(row)
    for group in out.values():
        group.sort(key=lambda r: int(r["rank"]))
    return out


def movable(row: dict[str, str], query_types: dict[str, str]) -> bool:
    """A row centring is allowed to touch at all (KIS/Q&A, integer frame)."""
    if query_types.get(row["query_id"]) == "trake":
        return False
    return "," not in row["frame_id"]


def target_of(row: dict[str, str], centers: dict[Ident, int], query_types) -> int:
    """Where production centring would put this row, as an int frame id."""
    if not movable(row, query_types):
        return -1
    frame = int(row["frame_id"])
    center = centers.get((row["video_id"], frame))
    return frame if center is None else center


# --------------------------------------------------------------------------
# strategies
# --------------------------------------------------------------------------


def strategy_s1(rows, centers, query_types) -> tuple[list[Ident], dict]:
    """The used-set exactly as the rehearsal report proposed it."""
    used: set[Ident] = set()
    out: list[Ident] = []
    suppressed = 0
    for row in rows:
        if not movable(row, query_types):
            out.append((row["video_id"], row["frame_id"]))
            continue
        original = int(row["frame_id"])
        target = target_of(row, centers, query_types)
        if target != original and (row["video_id"], target) in used:
            final = original  # "skip the move, keep the original"
            suppressed += 1
        else:
            final = target
        out.append((row["video_id"], final))
        used.add((row["video_id"], final))
    return out, {"moves_suppressed": suppressed}


def strategy_s2(rows, centers, query_types) -> tuple[list[Ident], dict]:
    """Never move onto an identity another row already owns as its original."""
    originals = collections.Counter(
        (row["video_id"], row["frame_id"]) for row in rows if movable(row, query_types)
    )
    out: list[Ident] = []
    suppressed = 0
    for row in rows:
        if not movable(row, query_types):
            out.append((row["video_id"], row["frame_id"]))
            continue
        original = int(row["frame_id"])
        target = target_of(row, centers, query_types)
        occupied_by_other = (
            originals.get((row["video_id"], str(target)), 0) > 0 and target != original
        )
        if target != original and occupied_by_other:
            final = original
            suppressed += 1
        else:
            final = target
        out.append((row["video_id"], final))
    return out, {"moves_suppressed": suppressed}


def strategy_s2b(rows, centers, query_types) -> tuple[list[Ident], dict]:
    """S2, plus the hole S2 leaves: two movers converging on a free identity."""
    originals = collections.Counter(
        (row["video_id"], row["frame_id"]) for row in rows if movable(row, query_types)
    )
    emitted: set[Ident] = set()
    out: list[Ident] = []
    suppressed = 0
    for row in rows:
        if not movable(row, query_types):
            out.append((row["video_id"], row["frame_id"]))
            continue
        original = int(row["frame_id"])
        target = target_of(row, centers, query_types)
        blocked = target != original and (
            originals.get((row["video_id"], str(target)), 0) > 0
            or (row["video_id"], target) in emitted
        )
        final = original if blocked else target
        suppressed += 1 if blocked else 0
        out.append((row["video_id"], final))
        emitted.add((row["video_id"], final))
    return out, {"moves_suppressed": suppressed}


def strategy_s3(rows, centers, query_types) -> tuple[list[Ident], dict]:
    """Solve each collision group as an assignment problem.

    Every row offers a candidate set -- ``{centred, original}`` for a mover,
    ``{original}`` for anything else -- and the group needs a system of distinct
    representatives. Preference order inside a group, highest first:

    1. a higher-ranked row keeps its centred frame (that is the move that was
       judged worth making);
    2. every row keeps *some* identity it owns; no slot is dropped.

    Groups here are tiny (2-3 rows), so this brute-forces the permutations and
    scores them, rather than pulling in a matching library for a 3-element
    problem.
    """
    candidates: list[list[int]] = []
    for row in rows:
        if not movable(row, query_types):
            candidates.append([])
            continue
        original = int(row["frame_id"])
        target = target_of(row, centers, query_types)
        candidates.append([target, original] if target != original else [original])

    # Provisional assignment = production behaviour, then repair the collisions.
    final: list[int | None] = [c[0] if c else None for c in candidates]
    groups: dict[Ident, list[int]] = collections.defaultdict(list)
    for i, row in enumerate(rows):
        if final[i] is not None:
            groups[(row["video_id"], final[i])].append(i)

    collision_groups = 0
    resolved = 0
    for _ident, members in groups.items():
        if len(members) < 2:
            continue
        collision_groups += 1
        best = None
        for perm in itertools.product(*(candidates[i] for i in members)):
            if len(set(perm)) != len(perm):
                continue
            # score: reward keeping the centred choice at the best rank
            score = sum(
                (len(members) - pos) * (2 if value == candidates[i][0] else 1)
                for pos, (i, value) in enumerate(zip(members, perm))
            )
            if best is None or score > best[0]:
                best = (score, perm)
        if best is not None:
            for i, value in zip(members, best[1]):
                final[i] = value
            resolved += 1

    out: list[Ident] = []
    for i, row in enumerate(rows):
        out.append((row["video_id"], row["frame_id"] if final[i] is None else final[i]))
    return out, {"collision_groups": collision_groups, "groups_resolved": resolved}


def strategy_s3b(rows, centers, query_types) -> tuple[list[Ident], dict]:
    """S3, but the candidate pool is the group's, not the row's.

    S3 lets each row choose only between the two identities *it* owns, and that
    is exactly why S3 cannot reproduce what the operator actually did on q8: r2
    never moves, so it owns only ``3010``, so the only distinct assignment left
    is r1 back to ``2986`` -- the beneficial move undone.

    The operator instead reassigned *within the group*: the pair kept the same
    two identities ``{2986, 3010}`` and swapped which rank held which. That is a
    different problem statement -- preserve the multiset of identities the group
    already covers, and let rank preference decide the mapping.
    """
    candidates: list[list[int]] = []
    for row in rows:
        if not movable(row, query_types):
            candidates.append([])
            continue
        original = int(row["frame_id"])
        target = target_of(row, centers, query_types)
        candidates.append([target, original] if target != original else [original])

    final: list[int | None] = [c[0] if c else None for c in candidates]
    groups: dict[Ident, list[int]] = collections.defaultdict(list)
    for i, row in enumerate(rows):
        if final[i] is not None:
            groups[(row["video_id"], final[i])].append(i)

    swaps = 0
    resolved = 0
    for _ident, members in groups.items():
        if len(members) < 2:
            continue
        pool = sorted({value for i in members for value in candidates[i]})
        best = None
        for perm in itertools.permutations(pool, len(members)):
            if len(set(perm)) != len(perm):
                continue
            # Rank preference is lexicographic, not additive. An earlier rank
            # must get its first choice even when that forces every later row
            # onto a second choice -- with a flat sum the two q8 assignments
            # score identically and the tie is broken by iteration order, which
            # is how the beneficial move gets thrown away by accident.
            score = 0
            for pos, (i, value) in enumerate(zip(members, perm)):
                weight = 10 ** (len(members) - pos)
                if value == candidates[i][0]:
                    score += 3 * weight
                elif value in candidates[i]:
                    score += 2 * weight
                else:
                    score += 1 * weight
            if best is None or score > best[0]:
                best = (score, perm)
        if best is not None:
            resolved += 1
            for i, value in zip(members, best[1]):
                if value not in candidates[i]:
                    swaps += 1
                final[i] = value

    out: list[Ident] = []
    for i, row in enumerate(rows):
        out.append((row["video_id"], row["frame_id"] if final[i] is None else final[i]))
    return out, {
        "collision_groups_s3b": len([m for m in groups.values() if len(m) > 1]),
        "groups_resolved_s3b": resolved,
        "cross_row_swaps": swaps,
    }


def normalise(idents: list[Ident]) -> list[Ident]:
    return [(v, str(f)) for v, f in idents]


def load_gt() -> dict[str, tuple[str, list]]:
    pack = {}
    src = (REPO / "runs/a1_rehearsal/queries_pack.jsonl").read_text(encoding="utf-8")
    for line in src.splitlines():
        if line.strip():
            entry = json.loads(line)
            pack[entry["orig_id"]] = entry["id"]
    gt: dict[str, tuple[str, list]] = {}
    raw = (REPO / "data/eval/gt_btc_real_kis.jsonl").read_text(encoding="utf-8")
    for line in raw.splitlines():
        if line.strip():
            entry = json.loads(line)
            qid = pack.get(entry["query_id"])
            if qid:
                gt[qid] = (entry["video_id"], entry["ranges"])
    return gt


def gt_scan(grouped, assign, gt) -> dict:
    """MISS->HIT and HIT->MISS over every row of every query that has GT."""
    hits = misses = 0
    detail: list[str] = []
    for query_id, group in grouped.items():
        if query_id not in gt:
            continue
        gt_video, ranges = gt[query_id]
        for row, (video_id, frame) in zip(group, assign[query_id]):
            if video_id != gt_video:
                continue
            before = any(lo <= int(row["frame_id"]) <= hi for lo, hi in ranges)
            after = any(lo <= int(frame) <= hi for lo, hi in ranges)
            if after and not before:
                hits += 1
                detail.append(
                    f"MISS->HIT {query_id} r{row['rank']} {video_id} {row['frame_id']}->{frame}"
                )
            elif before and not after:
                misses += 1
                detail.append(
                    f"HIT->MISS {query_id} r{row['rank']} {video_id} {row['frame_id']}->{frame}"
                )
    return {"miss_to_hit": hits, "hit_to_miss": misses, "detail": detail}


def best_correct_rank(grouped, assign, gt) -> dict[str, int | None]:
    """The rank of the first correct frame per GT query -- the scoring metric.

    Per-row MISS->HIT counting overstates harm: q8 r2 moving off ``3010`` reads
    as HIT->MISS, but ``3010`` is still submitted at rank 1, so the query scores
    exactly the same and one slot has been recovered. What KIS actually pays for
    is the best rank at which a correct frame appears.
    """
    out: dict[str, int | None] = {}
    for query_id, group in grouped.items():
        if query_id not in gt:
            continue
        gt_video, ranges = gt[query_id]
        best = None
        for row, (video_id, frame) in zip(group, assign[query_id]):
            if video_id != gt_video:
                continue
            if any(lo <= int(frame) <= hi for lo, hi in ranges):
                best = int(row["rank"])
                break
        out[query_id] = best
    return out


def main() -> int:
    rows = read_rows(FUSED)
    produced = read_rows(CENTERED)
    query_types = {qid: spec["type"] for qid, spec in load_query_manifest(str(MANIFEST)).items()}
    centers = shot_centers(CORPUS)

    grouped = by_query(rows)

    # S0 -- production, recomputed here rather than trusted from the artifact,
    # then checked against the artifact that actually shipped.
    s0_rows, s0_moves = center_rows(rows, query_types, centers)
    if [(r["video_id"], r["frame_id"]) for r in s0_rows] != [
        (r["video_id"], r["frame_id"]) for r in produced
    ]:
        raise SystemExit("S0 replay does not reproduce fused_centered.csv -- refusing to continue")

    results: dict[str, dict] = {}
    assignments: dict[str, dict[str, list[Ident]]] = {}

    s0_assign = {q: [] for q in grouped}
    for row in s0_rows:
        s0_assign[row["query_id"]].append((row["video_id"], row["frame_id"]))
    results["S0_production"] = duplicates(s0_assign) | {"moves": len(s0_moves)}
    assignments["S0_production"] = s0_assign

    for name, fn in (
        ("S1_naive_used_set", strategy_s1),
        ("S2_original_occupied", strategy_s2),
        ("S2b_original_plus_emitted", strategy_s2b),
        ("S3_collision_assignment", strategy_s3),
        ("S3b_group_pool_assignment", strategy_s3b),
    ):
        assign: dict[str, list[Ident]] = {}
        extra: collections.Counter = collections.Counter()
        for query_id, group in grouped.items():
            idents, info = fn(group, centers, query_types)
            assign[query_id] = normalise(idents)
            for key, value in info.items():
                extra[key] += value
        results[name] = duplicates(assign) | dict(extra)
        assignments[name] = assign

    # moves preserved relative to production, and the q8 canonical case
    q8_rows = grouped["q8"][:2]
    q8_detail = {
        "fused_r1": f"{q8_rows[0]['video_id']}:{q8_rows[0]['frame_id']}",
        "fused_r2": f"{q8_rows[1]['video_id']}:{q8_rows[1]['frame_id']}",
        "center_target_r1": target_of(q8_rows[0], centers, query_types),
        "center_target_r2": target_of(q8_rows[1], centers, query_types),
        "r2_moves_at_all": target_of(q8_rows[1], centers, query_types)
        != int(q8_rows[1]["frame_id"]),
    }
    for name, assign in assignments.items():
        q8_detail[name] = [f"{v}:{f}" for v, f in assign["q8"][:2]]

    # how many production collisions involve a row that never moves?
    collisions_by_kind: collections.Counter[str] = collections.Counter()
    moved_keys = {(m["query_id"], m["rank"]) for m in s0_moves}
    for query_id, group in grouped.items():
        seen: dict[Ident, list[dict]] = collections.defaultdict(list)
        for row, out_row in zip(group, [r for r in s0_rows if r["query_id"] == query_id]):
            seen[(out_row["video_id"], out_row["frame_id"])].append(row)
        for _ident, members in seen.items():
            if len(members) < 2:
                continue
            movers = sum(1 for m in members if (m["query_id"], m["rank"]) in moved_keys)
            stayers = len(members) - movers
            collisions_by_kind[f"{movers}_mover_{stayers}_stayer"] += 1

    # GT sensitivity of the beneficial q8 move under each strategy, and the
    # same question asked of every row of every GT-backed query.
    gt = load_gt()
    gt_note = {
        "gt_queries_available": len(gt),
        "q8_r1_gt_range": [2989, 3089],
        "q8_r1_original_2986_is": "MISS (outside the verified range)",
        "q8_r1_centered_3010_is": "HIT",
    }
    for name, assign in assignments.items():
        frame = int(assign["q8"][0][1])
        gt_note[f"{name}_r1_verdict"] = "HIT" if 2989 <= frame <= 3089 else "MISS"
        gt_note[f"{name}_population"] = gt_scan(grouped, assign, gt)

    baseline_rank = best_correct_rank(
        grouped, {q: [(r["video_id"], r["frame_id"]) for r in g] for q, g in grouped.items()}, gt
    )
    rank_table = {"fused_uncentered": baseline_rank}
    for name, assign in assignments.items():
        rank_table[name] = best_correct_rank(grouped, assign, gt)

    # how many of the 586 production moves each strategy still performs
    moves_kept = {}
    for name, assign in assignments.items():
        kept = 0
        for query_id, group in grouped.items():
            for row, (_video, frame) in zip(group, assign[query_id]):
                if str(frame) != row["frame_id"]:
                    kept += 1
        moves_kept[name] = kept

    report = {
        "fused": str(FUSED).replace("\\", "/"),
        "rows": len(rows),
        "queries": len(grouped),
        "strategies": results,
        "q8_canonical_case": q8_detail,
        "production_collision_composition": dict(collisions_by_kind),
        "rows_differing_from_fused": moves_kept,
        "gt_sensitivity": gt_note,
        "best_correct_rank_per_gt_query": rank_table,
        "verdict": {
            name: ("PASS" if info["duplicate_rows"] == 0 else "FAIL")
            for name, info in results.items()
        },
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
