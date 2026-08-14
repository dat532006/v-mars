"""Render the 321 pre-registered blind entry points into contact sheets.

``runs/blind_r1/probe_commands.txt`` is the sealed round's own list, one
``aic_contact_sheet.py`` invocation per pooled entry point. This runs them,
with three deliberate differences and no others:

* **Output goes where there is room.** ``-o`` is rewritten to ``--out-dir``
  because the machine that has the videos has 1.4 GB free on C: and 280 GB on
  D:. The seal lives in ``key.jsonl`` + ``manifest.json``; ``probe_commands.txt``
  is a convenience file and where its JPEGs land is not part of the protocol.
* **Resumable.** An entry point whose sheet already exists is skipped, so an
  interrupted run costs nothing. Sheets are never regenerated, so the annotator
  cannot get a different picture for the same item on a second pass.
* **Failures are recorded, not fatal.** A video that will not decode is a
  finding about that entry point, not a reason to abandon the round. The
  summary lists them so the count of judged-vs-unjudgeable stays honest.

It renders pictures. It does not judge anything and it never touches
``key.jsonl``.

    py runs/blind_r1_sheets.py --out-dir D:/aic_sheets
"""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMANDS = ROOT / "runs/blind_r1/probe_commands.txt"


def rewrite(cmd: str, out_dir: Path) -> tuple[list[str], Path]:
    """Return (argv, output_path) with -o redirected into out_dir."""
    parts = shlex.split(cmd)
    idx = parts.index("-o")
    name = Path(parts[idx + 1]).name
    dest = out_dir / name
    parts[idx + 1] = str(dest)
    parts[0] = sys.executable
    return parts, dest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default="D:/aic_sheets")
    parser.add_argument("--video-dir", default="D:/AIC_Videos")
    parser.add_argument("--limit", type=int, default=0, help="stop after N (0 = all)")
    parser.add_argument("--report", default=str(ROOT / "runs/blind_r1_sheets_report.json"))
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    import os

    env = dict(os.environ)
    env["AIC_VIDEO_DIR"] = args.video_dir
    env["PYTHONUTF8"] = "1"

    commands = [c.strip() for c in COMMANDS.read_text(encoding="utf-8").splitlines() if c.strip()]
    if args.limit:
        commands = commands[: args.limit]

    made, skipped, failed = 0, 0, []
    started = time.time()
    for i, cmd in enumerate(commands, 1):
        argv, dest = rewrite(cmd, out_dir)
        if dest.exists() and dest.stat().st_size > 0:
            skipped += 1
            continue
        proc = subprocess.run(argv, capture_output=True, text=True, env=env, cwd=str(ROOT))
        if proc.returncode != 0 or not dest.exists():
            failed.append(
                {
                    "item": dest.stem,
                    "rc": proc.returncode,
                    "stderr": (proc.stderr or proc.stdout or "")[-400:],
                }
            )
        else:
            made += 1
        if i % 20 == 0:
            rate = (time.time() - started) / max(i - skipped, 1)
            print(
                f"  {i}/{len(commands)}  made={made} skipped={skipped} failed={len(failed)} "
                f"({rate:.1f}s/sheet)",
                flush=True,
            )

    report = {
        "total_commands": len(commands),
        "made": made,
        "skipped_existing": skipped,
        "failed": failed,
        "out_dir": str(out_dir),
        "wall_s": round(time.time() - started, 1),
    }
    Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nmade {made}, skipped {skipped}, failed {len(failed)}, {report['wall_s']}s")
    for f in failed[:10]:
        print(f"  FAILED {f['item']}: rc={f['rc']} {f['stderr'][:160]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
