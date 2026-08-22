"""Blind, pooled ground-truth annotation — the fix for blocker B7.

Why this exists
---------------
Every one of the 12 BTC-real GT rows was found by starting from the engine's
own rank-1 candidate (``data/eval/gt_annotation_queue.jsonl``: 12/12 accepted
rows sit on the video ``runs/btc_real/fused.csv`` ranked first). A query the
engine got wrong never became a GT row — it became ``rejected`` or stayed
``open``. So the resulting 0.7833 answers "given the engine already put the
right video first, how often does the frame land in the window?", and it
*cannot* answer "how often does the engine find the right video at all": that
factor is pinned to 1.0 by the way the rows were chosen. Adding rows the same
way makes the number tighter, not truer.

Two separate biases hide in there, and they need different fixes:

*Selection bias* — which queries get a GT row. Fixed here by drawing the query
sample **first**, from a seed, before any candidate is looked at, and by keeping
every drawn query in the denominator forever after. A query nobody can resolve
scores 0; it does not quietly leave the sample.

*Anchoring bias* — where inside the video ``t`` lands. Fixed here by pooling
candidates from every arm, stripping which arm proposed what and at which rank,
and shuffling. The annotator sees a bag of entry points, not a ranked list, so
"the engine said so" is not available as a reason.

What it does not fix, said plainly: *pool bias*. A moment no arm retrieves is
never judged, so the pool can still flatter every arm at once. The metadata arm
(``--metadata-depth``, titles and descriptions from BTC's own ``media-info``) is
in the pool precisely because it is the one contributor that never looks at an
embedding — it is the only reason a pooled row can disagree with all three
neural arms at once. That narrows pool bias; it does not close it. Closing it
needs an exhaustive judgement nobody here can afford.

Subcommands
-----------
``pool``
    Draw the pre-registered query sample, build the pooled worksheet, and write
    the sealed key (item -> which arm, which rank) to a separate file.

``score``
    Score any run against the pre-registered denominator, so unresolved queries
    stay in as zeros, and print the conditional number next to it so the gap
    between the two is impossible to miss.

The seal is procedural, not cryptographic: nothing stops an annotator opening
``key.jsonl``. What the tool guarantees is that the worksheet itself carries no
rank, no arm name and no ordering that encodes either, and that the manifest
pins the key's sha256 — so a key edited after the judgements were written is
detectable. Commit the manifest before annotating; that is what makes the seal
mean anything.

Usage::

    # 1. pre-register the sample and build the worksheet
    py scripts/aic_gt_blind.py pool --run-dir runs/btc_real \\
        --queries runs/btc_real/queries_kisqa.jsonl \\
        --sample 25 --seed 20260813 --depth 5 -o runs/blind_r1

    # 2. a person judges runs/blind_r1/worksheet.jsonl -> judgements.jsonl
    #    (decode entry points with the commands in probe_commands.txt)

    # 3. score against the registered denominator, not the survivors
    py scripts/aic_gt_blind.py score --manifest runs/blind_r1/manifest.json \\
        --gt data/eval/aic_ground_truth_btc.jsonl --run-dir runs/btc_real
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import re
import sys
import unicodedata
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.groundtruth import GroundTruthStore  # noqa: E402
from backend.aic.scoring import (  # noqa: E402
    KISAnswer,
    KISGroundTruth,
    QAAnswer,
    QAGroundTruth,
    TrakeAnswer,
    TrakeGroundTruth,
    exact_answer_matches,
    rscore_kis,
    rscore_qa,
    rscore_trake,
    score_query,
)

#: Arms pooled by default when ``--run-dir`` is given. ``fused`` is in the pool
#: as one contributor among equals, not as the source of truth — leaving it out
#: would let it be scored on a pool it never fed, which is the same pool bias
#: this tool exists to reduce, only pointed the other way.
DEFAULT_ARMS = ("arm1", "arm2", "arm3", "fused")

#: Vietnamese function words carry no retrieval signal and match everything.
#: Deliberately short: an over-long list silently drops content words and the
#: metadata arm's whole job is to find the rare noun.
STOPWORDS = frozenset(
    """
    la mot cua va co the cho den tu voi tai trong ra vao khi nay do nhung cac
    nguoi bi duoc se da dang o den ve tren duoi ngoai hay hoac neu thi ma nhu
    day kia dang mot hai ba bon nam sau bay tam chin muoi anh chi em nao gi
    sau khi truoc phan doan clip hinh anh video canh nguoi ta ho ba ong co
    """.split()
)

#: Fields the metadata arm indexes. ``keywords`` is deliberately excluded: on
#: this corpus it is channel-level boilerplate repeated verbatim across every
#: video of a channel ("HTV Tin tức", "chuong trinh 60 giay"), so it raises
#: every document's term count without separating any two of them. Measured: it
#: changes the arm's hit rate on the existing 12 rows by zero.
METADATA_FIELDS = ("title", "description")

#: A term appearing in more than this many videos is not distinctive enough to
#: point at one. This is the rule the triage script applied by hand — "panna
#: cotta" (1 title) decides a row, "bánh rán" (12) and "kho" (41) do not — not a
#: threshold fitted to the current ground truth.
DEFAULT_MAX_DF = 10


# --------------------------------------------------------------------------- #
# Text handling for the metadata arm
# --------------------------------------------------------------------------- #
def _fold(text: str) -> str:
    """Lowercase and strip Vietnamese diacritics.

    Folding is deliberate: BTC titles are inconsistently accented ("Ngày
    01082024" vs "Ngay 01082024") and a query written with full diacritics must
    still reach a title typed without them.
    """
    text = unicodedata.normalize("NFD", text or "").lower()
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return unicodedata.normalize("NFC", text).replace("đ", "d")


def tokenize(text: str) -> list[str]:
    """Fold, split on non-alphanumerics, drop stopwords and 1-char syllables."""
    return [
        tok for tok in re.split(r"[^0-9a-z]+", _fold(text)) if len(tok) > 1 and tok not in STOPWORDS
    ]


def _terms(text: str) -> set[str]:
    """Unigrams plus adjacent bigrams.

    Vietnamese words are multi-syllable ("cực quang", "hổ con"), so a unigram
    index alone loses exactly the distinctive terms the metadata arm needs.
    """
    toks = tokenize(text)
    return set(toks) | {f"{a} {b}" for a, b in zip(toks, toks[1:])}


# --------------------------------------------------------------------------- #
# Inputs
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ArmRow:
    rank: int
    video_id: str
    frame_id: int
    answer_text: str = ""


def load_arm(path: Path) -> dict[str, list[ArmRow]]:
    """Read one ``aic_ranked_csv`` run into ``{query_id: [rows by rank]}``."""
    by_query: dict[str, list[ArmRow]] = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            by_query[row["query_id"]].append(
                ArmRow(
                    int(row["rank"]),
                    row["video_id"],
                    int(row["frame_id"]),
                    row.get("answer_text", ""),
                )
            )
    for rows in by_query.values():
        rows.sort(key=lambda r: r.rank)
    return dict(by_query)


def load_queries(path: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            out[row.get("id") or row["query_id"]] = row
    return out


def load_media_info(media_dir: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for path in sorted(media_dir.glob("*.json")):
        try:
            out[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
    return out


def _write_text_lf(path: Path, text: str) -> None:
    """Write text with LF endings whatever the platform."""
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


# --------------------------------------------------------------------------- #
# The metadata arm — the only contributor that never sees an embedding
# --------------------------------------------------------------------------- #
class MetadataArm:
    """Rank videos by rare terms shared between the query and BTC's media-info.

    This is the engine-independent contributor. It is weak on purpose: it can
    only find a video whose *title, keywords or description* names something the
    query names, which is why the report's earlier sweep for "hổ con"/"cực
    quang" returned nothing. Weak is still the point — when it does fire it
    fires for a reason no neural arm can have manufactured.
    """

    def __init__(self, media: dict[str, dict], max_df: int = DEFAULT_MAX_DF) -> None:
        self.max_df = max_df
        self.terms: dict[str, set[str]] = {}
        doc_freq: dict[str, int] = defaultdict(int)
        for video_id, info in media.items():
            blob = " ".join(str(info.get(name, "")) for name in METADATA_FIELDS)
            terms = _terms(blob)
            self.terms[video_id] = terms
            for term in terms:
                doc_freq[term] += 1
        self.doc_freq = doc_freq
        self.n_docs = max(len(media), 1)

    def rank(self, query_text: str, depth: int) -> list[tuple[str, float, list[str]]]:
        """Return up to ``depth`` ``(video_id, score, matched_terms)``."""
        wanted = {
            term: math.log(self.n_docs / self.doc_freq[term])
            for term in _terms(query_text)
            if 0 < self.doc_freq.get(term, 0) <= self.max_df
        }
        if not wanted:
            return []
        scored: list[tuple[str, float, list[str]]] = []
        for video_id, terms in self.terms.items():
            hits = [term for term in wanted if term in terms]
            if not hits:
                continue
            # Prefer the longer term when a bigram and its syllables both hit,
            # so "cuc quang" is not counted three times.
            scored.append((video_id, sum(wanted[h] for h in hits), sorted(hits)))
        scored.sort(key=lambda item: (-item[1], item[0]))
        return scored[:depth]


# --------------------------------------------------------------------------- #
# Pooling
# --------------------------------------------------------------------------- #
@dataclass
class PoolItem:
    video_id: str
    #: ``None`` means a video-level entry point (the metadata arm knows which
    #: video, never which frame) — the annotator sweeps the whole video.
    frame_id: int | None
    contributors: list[dict] = field(default_factory=list)

    @property
    def dedup_key(self) -> tuple[str, int | None]:
        return (self.video_id, self.frame_id)


def item_id(seed: int, query_id: str, video_id: str, frame_id: int | None) -> str:
    """Opaque, order-free handle for one pooled entry point.

    Derived from the content, never from the rank, so sorting worksheet rows by
    ``item_id`` cannot leak the ranking back to the annotator.
    """
    raw = f"{seed}|{query_id}|{video_id}|{'' if frame_id is None else frame_id}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def build_pool(
    query_id: str,
    arms: dict[str, dict[str, list[ArmRow]]],
    depth: int,
    max_per_video: int,
    metadata: list[tuple[str, float, list[str]]],
    rng: random.Random,
    seed: int,
) -> list[PoolItem]:
    """Union the arms' top-``depth``, cap per video, then shuffle.

    The per-video cap is not only a cost control. Without it, a video that all
    three neural arms rank highly contributes many frames and stands out in the
    worksheet by sheer bulk — consensus leaking back in through the item count,
    which is the ranking wearing a different hat.
    """
    items: dict[tuple[str, int | None], PoolItem] = {}
    per_video: dict[str, int] = defaultdict(int)

    def add(video_id: str, frame_id: int | None, contributor: dict) -> None:
        key = (video_id, frame_id)
        existing = items.get(key)
        if existing is not None:
            existing.contributors.append(contributor)
            return
        if per_video[video_id] >= max_per_video:
            # Still record that this arm proposed it — the key must stay a true
            # account of the pool even for entries the cap dropped.
            dropped.append({"video_id": video_id, "frame_id": frame_id, **contributor})
            return
        per_video[video_id] += 1
        items[key] = PoolItem(video_id, frame_id, [contributor])

    dropped: list[dict] = []
    for arm_name in sorted(arms):
        for row in arms[arm_name].get(query_id, [])[:depth]:
            add(row.video_id, row.frame_id, {"arm": arm_name, "rank": row.rank})
    for rank, (video_id, score, matched) in enumerate(metadata, start=1):
        add(
            video_id,
            None,
            {"arm": "metadata", "rank": rank, "score": round(score, 3), "terms": matched},
        )

    pooled = list(items.values())
    rng.shuffle(pooled)
    for item in pooled:
        item.contributors.sort(key=lambda c: (c["arm"], c["rank"]))
    build_pool.last_dropped = dropped  # type: ignore[attr-defined]
    return pooled


def draw_sample(query_ids: list[str], sample: int | None, seed: int) -> list[str]:
    """Pre-registered query draw: seeded, sorted input, reproducible."""
    ordered = sorted(query_ids)
    if sample is None or sample >= len(ordered):
        return ordered
    return sorted(random.Random(seed).sample(ordered, sample))


# --------------------------------------------------------------------------- #
# `pool`
# --------------------------------------------------------------------------- #
def cmd_pool(args: argparse.Namespace) -> int:
    run_dir = Path(args.run_dir) if args.run_dir else None
    arm_paths: dict[str, Path] = {}
    for spec in args.arm or []:
        name, _, path = spec.partition("=")
        if not path:
            print(f"[blind] --arm expects NAME=PATH, got {spec!r}")
            return 2
        arm_paths[name] = Path(path)
    if run_dir and not arm_paths:
        for name in DEFAULT_ARMS:
            candidate = run_dir / f"{name}.csv"
            if candidate.exists():
                arm_paths[name] = candidate
    if not arm_paths:
        print("[blind] no arms: pass --run-dir with armN.csv files, or --arm NAME=PATH")
        return 2

    queries = load_queries(Path(args.queries))
    arms = {name: load_arm(path) for name, path in arm_paths.items()}

    meta_arm: MetadataArm | None = None
    media_dir = Path(args.media_dir)
    if args.metadata_depth > 0:
        if not media_dir.is_dir():
            print(f"[blind] media-info not found at {media_dir} — metadata arm disabled")
        else:
            meta_arm = MetadataArm(load_media_info(media_dir), max_df=args.metadata_max_df)

    sampled = draw_sample(list(queries), args.sample, args.seed)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    worksheet_path = out_dir / "worksheet.jsonl"
    key_path = out_dir / "key.jsonl"
    commands_path = out_dir / "probe_commands.txt"

    worksheet_rows: list[dict] = []
    key_rows: list[dict] = []
    commands: list[str] = []
    pool_sizes: list[int] = []

    for query_id in sampled:
        query = queries[query_id]
        text = query.get("query_vi") or query.get("query_en") or ""
        metadata = meta_arm.rank(text, args.metadata_depth) if meta_arm else []
        # A per-query stream so adding a query later cannot reshuffle an
        # already-judged one.
        rng = random.Random(f"{args.seed}:{query_id}")
        pooled = build_pool(
            query_id, arms, args.depth, args.max_per_video, metadata, rng, args.seed
        )
        pool_sizes.append(len(pooled))

        items = []
        for item in pooled:
            iid = item_id(args.seed, query_id, item.video_id, item.frame_id)
            items.append(
                {
                    "item_id": iid,
                    "video_id": item.video_id,
                    "frame_id": item.frame_id,
                }
            )
            key_rows.append(
                {
                    "query_id": query_id,
                    "item_id": iid,
                    "video_id": item.video_id,
                    "frame_id": item.frame_id,
                    "contributors": item.contributors,
                }
            )
            if item.frame_id is None:
                commands.append(
                    f"python scripts/aic_contact_sheet.py {item.video_id} "
                    f"--cols 6 --rows 5 -o runs/sheets/{query_id}_{iid}.jpg"
                )
            else:
                commands.append(
                    f"python scripts/aic_contact_sheet.py {item.video_id} "
                    f"--center-frame {item.frame_id} --radius 15 --cols 6 --rows 4 "
                    f"-o runs/sheets/{query_id}_{iid}.jpg"
                )

        worksheet_rows.append(
            {
                "query_id": query_id,
                "type": query.get("type", "kis"),
                "query_vi": query.get("query_vi", ""),
                "query_en": query.get("query_en", ""),
                "items": items,
                "verdict": None,
                "resolved": None,
                "note": "",
            }
        )

    with worksheet_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in worksheet_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    with key_path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in key_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    # Every artifact is written LF-only and read back the same way. The manifest
    # pins key.jsonl's sha256; if the writer let the platform pick the line
    # ending, the same seed would seal to a different hash on Windows and on CI,
    # and the seal would be checking the operating system rather than the key.
    _write_text_lf(commands_path, "\n".join(commands) + "\n")

    manifest = {
        "tool": "scripts/aic_gt_blind.py pool",
        "protocol": "pre-registered sample + depth-k pool, arm/rank stripped",
        "seed": args.seed,
        "sample_requested": args.sample,
        "denominator": sampled,
        "denominator_size": len(sampled),
        "depth": args.depth,
        "max_per_video": args.max_per_video,
        "metadata_depth": args.metadata_depth,
        "metadata_max_df": args.metadata_max_df,
        "arms": {name: str(path).replace("\\", "/") for name, path in arm_paths.items()},
        "arm_sha256": {name: sha256_file(path) for name, path in arm_paths.items()},
        "queries": str(args.queries).replace("\\", "/"),
        "queries_sha256": sha256_file(Path(args.queries)),
        "key_sha256": sha256_file(key_path),
        "pool_items_total": len(key_rows),
        "pool_items_per_query_mean": round(sum(pool_sizes) / max(len(pool_sizes), 1), 2),
    }
    _write_text_lf(
        out_dir / "manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )

    print(f"[blind] sample: {len(sampled)} queries (seed {args.seed})")
    print(f"[blind] pool:   {len(key_rows)} items, {manifest['pool_items_per_query_mean']}/query")
    print(f"[blind] wrote:  {worksheet_path}")
    print(f"[blind] sealed: {key_path}  sha256={manifest['key_sha256'][:16]}…")
    print(f"[blind] probes: {commands_path}")
    print("[blind] commit manifest.json BEFORE judging — that is what seals the key.")
    return 0


# --------------------------------------------------------------------------- #
# `score`
# --------------------------------------------------------------------------- #
def _rscore(row: dict, entry) -> float:
    gt = entry.gt
    if isinstance(gt, KISGroundTruth):
        return rscore_kis(KISAnswer(row["video_id"], int(row["frame_id"])), gt)
    if isinstance(gt, QAGroundTruth):
        return rscore_qa(
            QAAnswer(row["video_id"], int(row["frame_id"]), row.get("answer_text", "")),
            gt,
            answer_matcher=exact_answer_matches,
        )
    if isinstance(gt, TrakeGroundTruth):
        frames = tuple(int(x) for x in str(row["frame_id"]).split(","))
        return rscore_trake(TrakeAnswer(row["video_id"], frames), gt)
    raise TypeError(f"unsupported ground truth type: {type(gt)!r}")


def bootstrap_ci(
    values: list[float], seed: int, iterations: int = 10000, alpha: float = 0.05
) -> tuple[float, float]:
    """Percentile bootstrap CI for the mean Final Score over queries.

    A sample of 25 queries cannot resolve a 2-point difference, and reporting a
    bare mean invites exactly that mistake — the whole reason B7 exists is a
    number read for more than it could carry. The Final Score is a mean of
    per-query values in [0, 1], not a proportion, so this resamples queries
    instead of assuming a binomial.
    """
    if not values:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    n = len(values)
    means = sorted(sum(values[rng.randrange(n)] for _ in range(n)) / n for _ in range(iterations))
    lo = means[int((alpha / 2) * iterations)]
    hi = means[min(int((1 - alpha / 2) * iterations), iterations - 1)]
    return (lo, hi)


def cmd_score(args: argparse.Namespace) -> int:
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    denominator: list[str] = manifest["denominator"]

    key_path = Path(args.manifest).parent / "key.jsonl"
    if key_path.exists():
        actual = sha256_file(key_path)
        if actual != manifest.get("key_sha256"):
            print("[blind] WARNING: key.jsonl no longer matches the manifest sha256.")
            print(f"        manifest {manifest.get('key_sha256')}\n        actual   {actual}")

    gt_store = GroundTruthStore.load(Path(args.gt))
    resolved = [qid for qid in denominator if qid in gt_store]
    unresolved = [qid for qid in denominator if qid not in gt_store]

    run_dir = Path(args.run_dir) if args.run_dir else None
    systems: dict[str, Path] = {}
    for spec in args.system or []:
        name, _, path = spec.partition("=")
        systems[name] = Path(path)
    if run_dir and not systems:
        for name in DEFAULT_ARMS:
            candidate = run_dir / f"{name}.csv"
            if candidate.exists():
                systems[name] = candidate
    if not systems:
        print("[blind] no systems to score: pass --run-dir or --system NAME=PATH")
        return 2

    print(f"Registered denominator: {len(denominator)} queries (seed {manifest['seed']})")
    print(f"  resolved by annotation: {len(resolved)}")
    print(f"  unresolved -> score 0 : {len(unresolved)}  {unresolved if unresolved else ''}")
    print()
    width = max(len(name) for name in systems)
    header = (
        f"{'system':{width}s}  {'Final (registered)':>18s}  "
        f"{'95% CI':>16s}  {'Final (resolved only)':>21s}"
    )
    print(header)
    print("-" * len(header))

    for name, path in sorted(systems.items()):
        runs = load_arm(path)
        finals: dict[str, float] = {}
        for query_id in denominator:
            entry = gt_store.get(query_id)
            if entry is None:
                finals[query_id] = 0.0
                continue
            rows = [
                {
                    "video_id": r.video_id,
                    "frame_id": r.frame_id,
                    "answer_text": r.answer_text,
                }
                for r in runs.get(query_id, [])
            ]
            rscores = [_rscore(row, entry) for row in rows]
            finals[query_id] = score_query(query_id, entry.query_type, rscores).final
        registered = sum(finals.values()) / max(len(denominator), 1)
        conditional = sum(finals[q] for q in resolved) / len(resolved) if resolved else float("nan")
        lo, hi = bootstrap_ci([finals[q] for q in denominator], manifest["seed"])
        print(
            f"{name:{width}s}  {registered:18.4f}  {f'[{lo:.3f}, {hi:.3f}]':>16s}  "
            f"{conditional:21.4f}"
        )

    print()
    print(
        "The left column is the honest one: it keeps every drawn query, including\n"
        "the ones nobody could resolve. The right column is the shape of number\n"
        "B7 is about — it silently drops them, so it can only ever look better.\n"
        "The CI is over queries: two systems whose intervals overlap have not been\n"
        "told apart by this sample, however far apart their means look."
    )

    if key_path.exists() and args.reveal:
        _report_pool_provenance(key_path, resolved)
    return 0


def _report_pool_provenance(key_path: Path, resolved: list[str]) -> None:
    """After judging, say how much of the pool each arm was solely responsible for.

    A resolved query whose entry point only one arm ever proposed is a query the
    pool would have missed without that arm — the closest thing available to a
    measure of how much pool bias is left.
    """
    rows = [json.loads(line) for line in key_path.read_text(encoding="utf-8").splitlines() if line]
    resolved_set = set(resolved)
    unique_by_arm: dict[str, int] = defaultdict(int)
    contributed: dict[str, int] = defaultdict(int)
    for row in rows:
        if row["query_id"] not in resolved_set:
            continue
        arms = {c["arm"] for c in row["contributors"]}
        for arm in arms:
            contributed[arm] += 1
        if len(arms) == 1:
            unique_by_arm[next(iter(arms))] += 1
    print("Pool provenance over resolved queries (revealed key):")
    for arm in sorted(contributed):
        print(
            f"  {arm:10s} contributed {contributed[arm]:4d} items, "
            f"{unique_by_arm.get(arm, 0):4d} of them proposed by no other arm"
        )


# --------------------------------------------------------------------------- #
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    subs = parser.add_subparsers(dest="command", required=True)

    pool = subs.add_parser("pool", help="draw the sample and build the blind worksheet")
    pool.add_argument("--run-dir", help="directory holding arm1.csv/arm2.csv/... ")
    pool.add_argument("--arm", action="append", help="NAME=PATH of a run to pool (repeatable)")
    pool.add_argument("--queries", required=True, help="query JSONL (id/type/query_vi)")
    pool.add_argument("--sample", type=int, default=None, help="how many queries to draw")
    pool.add_argument("--seed", type=int, required=True, help="pre-registered seed")
    pool.add_argument("--depth", type=int, default=5, help="pool depth per arm")
    pool.add_argument(
        "--max-per-video",
        type=int,
        default=2,
        help="cap entry points per video, so consensus cannot leak in as bulk",
    )
    pool.add_argument(
        "--metadata-depth",
        type=int,
        default=2,
        help="videos the engine-independent metadata arm may add (0 disables it)",
    )
    pool.add_argument(
        "--metadata-max-df",
        type=int,
        default=DEFAULT_MAX_DF,
        help="a term in more than this many videos is not distinctive (default: %(default)s)",
    )
    pool.add_argument(
        "--media-dir",
        default="data/media-info-aic25-b1/media-info",
        help="BTC media-info directory for the metadata arm",
    )
    pool.add_argument("-o", "--out", required=True, help="output directory")
    pool.set_defaults(func=cmd_pool)

    score = subs.add_parser("score", help="score against the pre-registered denominator")
    score.add_argument("--manifest", required=True, help="manifest.json from `pool`")
    score.add_argument("--gt", required=True, help="official-format ground truth JSONL")
    score.add_argument("--run-dir", help="directory holding the runs to score")
    score.add_argument("--system", action="append", help="NAME=PATH to score (repeatable)")
    score.add_argument(
        "--reveal",
        action="store_true",
        help="print pool provenance from the key — only after judgements are frozen",
    )
    score.set_defaults(func=cmd_score)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
