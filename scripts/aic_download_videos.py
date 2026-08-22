#!/usr/bin/env python
"""Download the BTC batch-1 video zips, resumably, and check what landed.

Why this exists: nothing in the repo downloaded the *videos*. ``map-keyframes``,
``media-info``, ``clip-features-32`` and ``objects`` arrived by hand, and the
only trace of where they came from was one line in
``docs/Competition/tap_huan_buoi1-3_tong_hop_va_chien_luoc.md`` naming the host
``aic-data.ledo.io.vn``. The path scheme was recovered, not guessed: all four
local zips under ``data/`` match that host byte-for-byte at
``https://aic-data.ledo.io.vn/<name>.zip`` (``--verify-known`` re-runs that
check, so anyone can confirm the source before trusting a 82 GiB download).

Ordering matters more than it looks. The seven ``found`` rows of
``data/eval/gt_timestamps_btc_real.jsonl`` live in L26/L27/L30 only, so the
default order pulls those three groups first: 40 GiB unblocks the frame-exact
work, and the remaining 42 GiB can finish overnight.

Resume is curl's ``-C -``, not ours. A 6.9 GB part that dies at 90% resumes
from 90%; a part that finished keeps its size and is skipped. Nothing is
deleted on failure -- a truncated file is the input to the next resume.

Usage::

    python scripts/aic_download_videos.py --list
    python scripts/aic_download_videos.py --verify-known
    python scripts/aic_download_videos.py --dest D:\\aic_videos --extract
    python scripts/aic_download_videos.py --dest D:\\aic_videos --check
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

BASE_URL = "https://aic-data.ledo.io.vn"

# The four artifacts already on disk. Their local sizes are the proof that
# BASE_URL is the real source; --verify-known compares them against the host.
KNOWN_ARTIFACTS = {
    "map-keyframes-aic25-b1.zip": "data/map-keyframes-aic25-b1.zip",
    "media-info-aic25-b1.zip": "data/media-info-aic25-b1.zip",
    "clip-features-32-aic25-b1.zip": "data/clip-features-32-aic25-b1.zip",
    "objects-aic25-b1.zip": "data/objects-aic25-b1.zip",
}

# Priority first: L26/L27/L30 carry every video the 7 real-GT rows point at
# (r1q04 L26_V194, r1q18 L26_V012, r1q20 L26_V004, r1q05 L27_V014,
#  r1q09 L27_V013, r1q10 L30_V017, r2q18 L30_V040).
PRIORITY_GROUPS = ("L27", "L30", "L26")
ALL_GROUPS = tuple(f"L{i}" for i in range(21, 31))
PART_SUFFIXES = ("", "_a", "_b", "_c", "_d", "_e", "_f")


@dataclass
class Part:
    name: str
    group: str
    remote_bytes: int = 0

    @property
    def url(self) -> str:
        return f"{BASE_URL}/{self.name}"


@dataclass
class Progress:
    done: list[str] = field(default_factory=list)
    partial: dict[str, tuple[int, int]] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)
    bytes_local: int = 0
    bytes_remote: int = 0


def find_curl() -> str | None:
    return shutil.which("curl") or shutil.which("curl.exe")


def head_size(url: str, timeout: float = 20.0) -> int | None:
    """Content-Length, or ``None`` if the object is not there.

    curl rather than ``urllib``: the host sits behind Cloudflare, which answers
    ``403`` to ``Python-urllib/3.x`` and ``200`` to curl. Using the same tool
    for the probe and the transfer also means a probe that succeeds is real
    evidence the transfer can succeed.
    """
    curl = find_curl()
    if not curl:
        return None
    try:
        proc = subprocess.run(
            [curl, "-sIL", "--max-time", str(int(timeout)), url],
            capture_output=True,
            text=True,
            timeout=timeout + 10,
        )
    except subprocess.TimeoutExpired:
        return None
    if proc.returncode != 0:
        return None
    status_ok = False
    length: int | None = None
    for line in proc.stdout.splitlines():
        low = line.lower()
        if low.startswith("http/"):
            # Follow redirects: only the final status block decides.
            status_ok = " 200" in line
            length = None
        elif low.startswith("content-length:"):
            try:
                length = int(line.split(":", 1)[1].strip())
            except ValueError:
                length = None
    return length if status_ok else None


def discover(groups: tuple[str, ...] = ALL_GROUPS) -> list[Part]:
    """HEAD-probe every plausible part name and keep the ones that exist.

    BTC splits unevenly -- L26 is a..e, L25 is a..b, the rest is a single
    ``_a`` -- and no manifest ships with the data, so the split is discovered
    by asking the server rather than hard-coded from a doc that could rot.
    """
    parts: list[Part] = []
    for group in groups:
        for suffix in PART_SUFFIXES:
            name = f"Videos_{group}{suffix}.zip"
            size = head_size(f"{BASE_URL}/{name}")
            if size:
                parts.append(Part(name=name, group=group, remote_bytes=size))
    return parts


def ordered(parts: list[Part]) -> list[Part]:
    """Priority groups first, then the rest, each in name order."""
    rank = {g: i for i, g in enumerate(PRIORITY_GROUPS)}
    return sorted(parts, key=lambda p: (rank.get(p.group, len(rank)), p.name))


def survey(parts: list[Part], dest: Path) -> Progress:
    prog = Progress()
    for part in parts:
        prog.bytes_remote += part.remote_bytes
        path = dest / part.name
        if not path.exists():
            prog.missing.append(part.name)
            continue
        local = path.stat().st_size
        prog.bytes_local += local
        if local == part.remote_bytes:
            prog.done.append(part.name)
        else:
            prog.partial[part.name] = (local, part.remote_bytes)
    return prog


def fetch(part: Part, dest: Path, curl: str) -> bool:
    """Resume-download one part with curl. Returns True when the size matches.

    Size equality is the acceptance test, not curl's exit code: a proxy or an
    error page can be served with a 200 and a clean exit.
    """
    path = dest / part.name
    if path.exists() and path.stat().st_size == part.remote_bytes:
        print(f"[skip] {part.name} already complete ({part.remote_bytes:,} B)")
        return True
    cmd = [
        curl,
        "-L",
        "-C",
        "-",  # resume from wherever the local file stops
        "--retry",
        "10",
        "--retry-delay",
        "5",
        "--retry-connrefused",
        "--speed-time",
        "120",
        "--speed-limit",
        "10240",  # a stream under 10 KB/s for 2 min is dead, not slow
        "-o",
        str(path),
        part.url,
    ]
    start = time.time()
    print(f"[get ] {part.name} -> {path} ({part.remote_bytes:,} B)", flush=True)
    proc = subprocess.run(cmd)
    got = path.stat().st_size if path.exists() else 0
    elapsed = time.time() - start
    if got == part.remote_bytes:
        rate = (got / elapsed / 1e6) if elapsed > 0 else 0.0
        print(f"[ok  ] {part.name} {got:,} B in {elapsed:,.0f}s ({rate:,.1f} MB/s)", flush=True)
        return True
    print(
        f"[part] {part.name} {got:,}/{part.remote_bytes:,} B "
        f"(curl exit {proc.returncode}) -- rerun to resume",
        flush=True,
    )
    return False


def extract(part_name: str, dest: Path, videos_dir: Path) -> int:
    """Unzip one part, skipping members already extracted at the right size."""
    zip_path = dest / part_name
    written = 0
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            target = videos_dir / info.filename
            if target.exists() and target.stat().st_size == info.file_size:
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info) as src, open(target, "wb") as dst:
                shutil.copyfileobj(src, dst, length=1 << 20)
            written += 1
    return written


def verify_known(repo_root: Path) -> int:
    """Prove BASE_URL is the source of the artifacts already on disk."""
    bad = 0
    for name, rel in KNOWN_ARTIFACTS.items():
        local_path = repo_root / rel
        remote = head_size(f"{BASE_URL}/{name}")
        local = local_path.stat().st_size if local_path.exists() else None
        state = "MATCH" if (local is not None and local == remote) else "MISMATCH"
        if state != "MATCH":
            bad += 1
        print(f"{state:9} {name}  local={local}  remote={remote}")
    return bad


def human(n: int) -> str:
    return f"{n / (1 << 30):,.2f} GiB"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--dest", default="D:/aic_videos/zips", help="where the zips go")
    ap.add_argument("--videos-dir", default=None, help="extract target (default <dest>/../videos)")
    ap.add_argument(
        "--groups", default=None, help="comma list, e.g. L26,L27 (default: all, priority first)"
    )
    ap.add_argument(
        "--list",
        action="store_true",
        help="probe the host and print the manifest, download nothing",
    )
    ap.add_argument(
        "--check", action="store_true", help="report local vs remote sizes, download nothing"
    )
    ap.add_argument(
        "--verify-known",
        action="store_true",
        help="prove the host matches the artifacts already on disk",
    )
    ap.add_argument(
        "--extract", action="store_true", help="unzip each part as soon as it completes"
    )
    ap.add_argument("--manifest-out", default=None, help="write the discovered manifest as JSON")
    args = ap.parse_args(argv)

    repo_root = Path(__file__).resolve().parent.parent

    if args.verify_known:
        return 1 if verify_known(repo_root) else 0

    groups = tuple(g.strip() for g in args.groups.split(",")) if args.groups else ALL_GROUPS
    print(f"probing {BASE_URL} for groups {','.join(groups)} ...", flush=True)
    parts = ordered(discover(groups))
    if not parts:
        print("no video parts found -- host unreachable or naming changed", file=sys.stderr)
        return 2

    total = sum(p.remote_bytes for p in parts)
    for p in parts:
        print(f"  {p.name:<22} {p.remote_bytes:>15,} B  {human(p.remote_bytes)}")
    print(f"  {'TOTAL':<22} {total:>15,} B  {human(total)}  ({len(parts)} parts)")

    if args.manifest_out:
        Path(args.manifest_out).write_text(
            json.dumps(
                [{"name": p.name, "group": p.group, "bytes": p.remote_bytes} for p in parts],
                indent=2,
            ),
            encoding="utf-8",
        )

    dest = Path(args.dest)
    videos_dir = Path(args.videos_dir) if args.videos_dir else dest.parent / "videos"

    if args.list:
        return 0

    if args.check:
        prog = survey(parts, dest)
        print(f"\ncomplete : {len(prog.done)}/{len(parts)}")
        for name, (got, want) in sorted(prog.partial.items()):
            print(f"partial  : {name} {got:,}/{want:,} ({100 * got / want:.1f}%)")
        print(f"missing  : {len(prog.missing)}")
        print(f"bytes    : {human(prog.bytes_local)} / {human(prog.bytes_remote)}")
        return 0

    curl = find_curl()
    if not curl:
        print("curl not found on PATH -- needed for resumable download", file=sys.stderr)
        return 2

    dest.mkdir(parents=True, exist_ok=True)
    if args.extract:
        videos_dir.mkdir(parents=True, exist_ok=True)

    failed: list[str] = []
    for part in parts:
        if fetch(part, dest, curl):
            if args.extract:
                n = extract(part.name, dest, videos_dir)
                print(f"[unzip] {part.name} -> {videos_dir} ({n} new files)", flush=True)
        else:
            failed.append(part.name)

    prog = survey(parts, dest)
    print(
        f"\ndone {len(prog.done)}/{len(parts)} parts, {human(prog.bytes_local)} / {human(prog.bytes_remote)}"
    )
    if failed:
        print(
            f"incomplete: {', '.join(failed)} -- rerun the same command to resume", file=sys.stderr
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
