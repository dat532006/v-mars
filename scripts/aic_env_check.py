"""Competition-morning environment gate (C3).

The runbook used to ask an operator to read six things off a screen and compare
them to prose. Two of those things had already bitten us:

* ``AIC_EXPECTED_QUERIES`` defaults to **100** — the internal query set — while a
  real round is 25–35 questions. Unchanged, the export gate refuses the real
  submission, and it refuses it at the moment there is no time to read code.
* ``HF_HOME`` was written into the runbook as a literal drive path. A path is
  correct on exactly one machine, and the machine that matters on the night is
  whichever one is in the room.

So this asks the machine instead of asking the reader. Everything is read from
the environment and from the files themselves; nothing about the host is
hard-coded, and the one number that must match — manifest lines vs
``AIC_EXPECTED_QUERIES`` — is counted, not remembered.

It deliberately does **not** re-implement the offline model check.
``scripts/aic_warm_cache.py --check`` actually loads every default arm with
``HF_HUB_OFFLINE=1``, which is the only honest answer to "will this start with
the network unplugged"; this script reports whether the cache looks present and
then tells you to run that one.

    py scripts/aic_env_check.py
    py scripts/aic_env_check.py --strict      # warnings fail too
    py scripts/aic_env_check.py --json        # machine-readable

Exit 0 = every hard check passed. Exit 1 = at least one FAIL (or, with
``--strict``, at least one WARN).
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic import official  # noqa: E402
from backend.aic.frames import VIDEO_DIR_ENV, index_videos, video_root  # noqa: E402
from backend.aic.keyframe_map import DEFAULT_MAP_KEYFRAMES_DIR  # noqa: E402
from backend.aic.keyframes import KEYFRAME_DIR_ENV, keyframes_root  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parent.parent

OK, WARN, FAIL = "OK", "WARN", "FAIL"

#: Free space below this on a drive we write to is a hard stop; below the warn
#: threshold it is worth knowing about before an export, not during one.
DISK_FAIL_GB = 1.0
DISK_WARN_GB = 5.0

#: How many corpus videos to look for before reporting coverage. The full sweep
#: is 873 stat calls over a possibly-external drive; a sample answers "is the
#: drive mounted and laid out the way the probe expects" just as well.
VIDEO_SAMPLE = 25


@dataclass
class Check:
    name: str
    status: str
    detail: str
    fix: str = ""
    data: dict = field(default_factory=dict)


def _free_gb(path: Path) -> float | None:
    probe = path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    try:
        return shutil.disk_usage(probe).free / 1024**3
    except OSError:
        return None


def check_official_ruler() -> list[Check]:
    """The one number that must match the pack BTC just handed out."""
    try:
        config = official.load_official_config()
    except RuntimeError as exc:
        return [
            Check(
                "official ruler",
                FAIL,
                str(exc),
                "fix the AIC_OFFICIAL_MANIFEST / AIC_EXPECTED_QUERIES value in this shell",
            )
        ]

    path = config.manifest_path
    resolved = (path if path.is_absolute() else REPO_ROOT / path).resolve()
    from_env = os.environ.get("AIC_OFFICIAL_MANIFEST", "").strip()
    checks: list[Check] = []

    if not resolved.is_file():
        return [
            Check(
                "official ruler",
                FAIL,
                f"manifest not found: {resolved}",
                "set AIC_OFFICIAL_MANIFEST to the manifest built from the BTC pack",
                {"manifest": str(resolved)},
            )
        ]

    lines = sum(1 for line in resolved.read_text(encoding="utf-8").splitlines() if line.strip())
    matches = lines == config.expected_queries
    checks.append(
        Check(
            "official ruler",
            OK if matches else FAIL,
            f"{resolved} holds {lines} queries, AIC_EXPECTED_QUERIES={config.expected_queries}",
            ""
            if matches
            else f'set $env:AIC_EXPECTED_QUERIES="{lines}" (count the file, not the docs)',
            {"manifest": str(resolved), "lines": lines, "expected": config.expected_queries},
        )
    )

    if not from_env:
        # Not a failure before the pack arrives; a hard one after. The script
        # cannot tell which, so it says exactly what it knows.
        checks.append(
            Check(
                "official ruler source",
                WARN,
                "AIC_OFFICIAL_MANIFEST is unset — the built-in default is in use "
                f"({path.as_posix()}, the internal query set)",
                "after BTC releases the pack, point this at the manifest built from it",
            )
        )

    if config.sha256_pin:
        actual = official.sha256_file(resolved)
        pinned = actual == config.sha256_pin
        checks.append(
            Check(
                "manifest content pin",
                OK if pinned else FAIL,
                f"sha256 {actual[:12]}… vs pin {config.sha256_pin[:12]}…",
                "" if pinned else "the manifest changed under the pin — re-hash or restore it",
            )
        )
    else:
        checks.append(
            Check(
                "manifest content pin",
                WARN,
                "AIC_OFFICIAL_MANIFEST_SHA256 unset — path + line count only",
                "optional, but it is what catches a manifest overwritten in place",
            )
        )
    return checks


def check_model_cache() -> list[Check]:
    """Is there a HuggingFace cache, and does it hold anything?"""
    raw = os.environ.get("HF_HOME", "").strip()
    if not raw:
        return [
            Check(
                "HF_HOME",
                FAIL,
                "unset — the towers would be fetched to the default user cache, "
                "which is not the one the rehearsal filled",
                "set $env:HF_HOME to the cache directory this machine warmed "
                "(scripts/aic_warm_cache.py writes it)",
            )
        ]
    home = Path(raw)
    if not home.exists():
        return [
            Check(
                "HF_HOME",
                FAIL,
                f"HF_HOME={home} does not exist on this machine",
                "point HF_HOME at a real directory, then run scripts/aic_warm_cache.py "
                "while the network is up",
            )
        ]
    hub = home / "hub"
    repos = sorted(p.name for p in hub.glob("models--*")) if hub.exists() else []
    size_gb = sum(f.stat().st_size for f in home.rglob("*") if f.is_file()) / 1024**3
    return [
        Check(
            "HF_HOME",
            OK if repos else WARN,
            f"{home} · {len(repos)} model repo(s) · {size_gb:.2f} GB",
            "" if repos else "no models--* directories: run scripts/aic_warm_cache.py while online",
            {"hf_home": str(home), "repos": repos, "size_gb": round(size_gb, 2)},
        ),
        Check(
            "offline proof",
            WARN,
            "not proven here — this script does not load the towers",
            "run: scripts/aic_warm_cache.py --check (forces HF_HUB_OFFLINE=1, exit 1 if an arm dies)",
        ),
    ]


def check_offline_flags() -> list[Check]:
    flags = {
        name: os.environ.get(name, "").strip()
        for name in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "AIC_OFFLINE")
    }
    on = [name for name, value in flags.items() if value not in ("", "0")]
    return [
        Check(
            "offline flags",
            OK if len(on) == 3 else WARN,
            f"set: {', '.join(on) if on else 'none'}",
            ""
            if len(on) == 3
            else "before the round: set all three so a stray download cannot stall a query",
            {"flags": flags},
        )
    ]


def check_disks(paths: dict[str, Path]) -> list[Check]:
    checks: list[Check] = []
    for label, path in paths.items():
        free = _free_gb(path)
        if free is None:
            checks.append(Check(f"disk: {label}", WARN, f"cannot stat {path}"))
            continue
        status = FAIL if free < DISK_FAIL_GB else (WARN if free < DISK_WARN_GB else OK)
        checks.append(
            Check(
                f"disk: {label}",
                status,
                f"{path} · {free:.1f} GB free",
                "" if status == OK else "an export writes a ZIP here; free space before the round",
                {"path": str(path), "free_gb": round(free, 1)},
            )
        )
    return checks


def check_videos(map_dir: Path, sample: int = VIDEO_SAMPLE) -> list[Check]:
    """Frame-exact needs the source videos. Absent is a warning, not a failure.

    The submission path works without them — it is the A4 filmstrip and the
    frame-exact GT that do not. Calling that FAIL would train an operator to
    ignore a red line on a night when red lines matter.
    """
    root = video_root()
    if not map_dir.exists():
        return [Check("videos", WARN, f"no map-keyframes at {map_dir}; cannot check video ids")]
    ids = sorted(p.stem for p in map_dir.glob("*.csv"))[:sample]
    if not ids:
        return [Check("videos", WARN, f"no map-keyframes CSVs under {map_dir}")]
    # One walk for the whole sample: video_file() falls back to an rglob per id,
    # which on a mounted 77 GB drive would be 25 full walks.
    index = index_videos()
    found = [vid for vid in ids if vid in index]
    status = OK if len(found) == len(ids) else WARN
    return [
        Check(
            "videos (frame-exact)",
            status,
            f"{len(found)}/{len(ids)} sampled video ids resolve under {root.as_posix()} "
            f"({'$' + VIDEO_DIR_ENV if os.environ.get(VIDEO_DIR_ENV, '').strip() else 'repo default'})",
            ""
            if status == OK
            else f"set ${VIDEO_DIR_ENV} to the drive holding the BTC videos; without them "
            "/api/aic/filmstrip and scripts/aic_frame_probe.py stay BLOCKED",
            {"root": str(root), "found": len(found), "sampled": len(ids)},
        )
    ]


def check_keyframes() -> list[Check]:
    """Which keyframe archive the review screen will actually read (F1).

    The Round 1 rehearsal concluded "this machine has no keyframe images" — from
    the repo default, ``data/keyframes``, while 873 video folders sat on another
    drive. ``keyframes_root()`` resolves ``AIC_KEYFRAME_DIR`` per call, so the
    archive was one environment variable away the whole time and nothing on
    screen said which path was in use. Reviewing without the images means
    judging a same-second nudge by a deep link that only resolves to the second,
    which for 212 of the rehearsal's 586 moves is no judgement at all.

    WARN, not FAIL: the submission path itself does not need the images.
    """
    root = keyframes_root()
    from_env = os.environ.get(KEYFRAME_DIR_ENV, "").strip()
    source = f"${KEYFRAME_DIR_ENV}" if from_env else "repo default"
    if not root.is_dir():
        return [
            Check(
                "keyframes (review images)",
                WARN,
                f"no keyframe archive at {root.as_posix()} ({source})",
                f"set ${KEYFRAME_DIR_ENV} to the drive holding the BTC keyframe JPEGs; "
                f"without them the review screen judges frames by 1-second deep links",
                {"root": root.as_posix(), "source": source, "videos": 0},
            )
        ]
    videos = sum(1 for child in root.iterdir() if child.is_dir())
    return [
        Check(
            "keyframes (review images)",
            OK if videos else WARN,
            f"{videos} video folder(s) under {root.as_posix()} ({source})",
            ""
            if videos
            else f"the path exists but holds no per-video folders; check ${KEYFRAME_DIR_ENV}",
            {"root": root.as_posix(), "source": source, "videos": videos},
        )
    ]


def check_corpora(dirs: list[Path]) -> list[Check]:
    checks: list[Check] = []
    for path in dirs:
        exists = (path / "meta.json").is_file()
        checks.append(
            Check(
                f"corpus: {path.as_posix()}",
                OK if exists else FAIL,
                "meta.json present" if exists else "missing — an arm will not start",
                "" if exists else "build it (pipelines/build_aic_corpus.py) or fix the path",
            )
        )
    return checks


def run_checks(args: argparse.Namespace) -> list[Check]:
    checks: list[Check] = []
    checks += check_official_ruler()
    checks += check_model_cache()
    checks += check_offline_flags()
    checks += check_corpora([Path(p) for p in args.corpus_dir])
    checks += check_videos(Path(args.map_dir))
    checks += check_keyframes()
    hf = os.environ.get("HF_HOME", "").strip()
    disks = {"exports (runs/)": REPO_ROOT / "runs", "videos": video_root()}
    if hf:
        disks["model cache"] = Path(hf)
    checks += check_disks(disks)
    return checks


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--corpus-dir",
        action="append",
        default=None,
        help="repeatable; defaults to the two corpora the default arms use",
    )
    parser.add_argument("--map-dir", default=str(DEFAULT_MAP_KEYFRAMES_DIR))
    parser.add_argument("--strict", action="store_true", help="treat WARN as failure")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)
    if args.corpus_dir is None:
        from backend.aic.service import DEFAULT_ARMS

        args.corpus_dir = sorted({arm.corpus_dir for arm in DEFAULT_ARMS})

    checks = run_checks(args)
    failures = [c for c in checks if c.status == FAIL]
    warnings = [c for c in checks if c.status == WARN]

    if args.json:
        print(
            json.dumps(
                {
                    "checks": [
                        {
                            "name": c.name,
                            "status": c.status,
                            "detail": c.detail,
                            "fix": c.fix,
                            **({"data": c.data} if c.data else {}),
                        }
                        for c in checks
                    ],
                    "failures": len(failures),
                    "warnings": len(warnings),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        width = max(len(c.name) for c in checks)
        for check in checks:
            print(f"[{check.status:<4}] {check.name.ljust(width)}  {check.detail}")
            if check.fix and check.status != OK:
                print(f"{'':<7} {'':<{width}}  -> {check.fix}")
        print(
            f"\n{len(checks) - len(failures) - len(warnings)} ok · "
            f"{len(warnings)} warn · {len(failures)} fail"
        )

    if failures:
        return 1
    return 1 if (args.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
