"""B5 buoc 3 — ghep cau cham voi tien trinh dang an CPU tai dung luc do.

Dau vao:
  * `latency_<tag>.json` do `scripts/aic_service_bench.py` sinh ra — nay moi cau
    co `started_at` tuyet doi.
  * `sentinel_*.jsonl` do `scripts/aic_cpu_sentinel.ps1` sinh ra — moi 2 giay mot
    mau CPU tung tien trinh, cung ho thoi gian (UTC).

Dau ra: voi moi cau CHAM, in ra tien trinh nao dang an CPU trong cua so sentinel
phu len cau do. Ket qua co ba dang, va ca ba deu la ket luan dung duoc:

  * mot ten lap di lap lai o cac cau cham  -> thu pham, tat no di
  * chinh python/uvicorn chiem gan het CPU -> khong phai nhieu ngoai; cham that,
    phai di tim o code/model/thread
  * khong tien trinh nao ban ma van cham    -> khong phai tranh CPU; nghi den
    throttling nhiet/dien nang, hoac I/O — do bang cong cu khac

Chay:
  python runs/latency/b5_join.py --latency runs/latency/bench_precomputed/latency_precomputed_en.json \
      --sentinel runs/latency/sentinel_run1.jsonl
"""

from __future__ import annotations

import argparse
import json
import statistics as st
from collections import Counter
from datetime import datetime
from pathlib import Path

# Cac tien trinh la mot phan cua chinh phep do — chung ban la dung, khong phai
# thu pham. Tach rieng de bao cao khong do loi nham cho uvicorn.
OURS = {"python", "python3", "pythonw", "uvicorn"}


def parse_ts(s: str) -> float:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--latency", required=True, type=Path)
    ap.add_argument("--sentinel", required=True, type=Path)
    ap.add_argument(
        "--slow-factor",
        type=float,
        default=1.5,
        help="cau cham = server_ms > factor * trung vi cua 30%% cau nhanh nhat",
    )
    args = ap.parse_args()

    doc = json.loads(args.latency.read_text(encoding="utf-8"))
    rows = doc["per_query"]
    if not rows or "started_at" not in rows[0]:
        print(
            "[b5-join] file latency nay khong co `started_at` — no duoc sinh boi\n"
            "          ban aic_service_bench.py cu. Chay lai bench voi ban moi;\n"
            "          khong the ghep bang suy dien vi tri cau.",
        )
        return 2

    samples = []
    header = None
    for line in args.sentinel.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line:
            continue
        obj = json.loads(line)
        if obj.get("kind") == "sentinel_header":
            header = obj
        elif obj.get("kind") == "sample":
            end = parse_ts(obj["at"])
            samples.append((end - float(obj["window_s"]), end, obj))
    if not samples:
        print("[b5-join] sentinel khong co mau nao.")
        return 2

    if header:
        print(
            f"may do: {header.get('host')} · {header.get('cpu')} · "
            f"{header.get('logical_cores')} luong · {header.get('total_ram_gb')} GB"
        )
    print(f"bench: {doc['summary'].get('started_at')} -> {doc['summary'].get('finished_at')}")
    print(f"sentinel: {len(samples)} mau\n")

    srv = sorted(r["server_ms"] for r in rows)
    floor = st.median(srv[: max(1, round(0.30 * len(srv)))])
    thr = floor * args.slow_factor
    slow = [r for r in rows if r["server_ms"] > thr]
    print(
        f"nen (30% nhanh nhat): {floor:.0f} ms · moc cham: >{thr:.0f} ms · "
        f"{len(slow)}/{len(rows)} cau cham\n"
    )

    blame: Counter[str] = Counter()
    machine_slow: list[float] = []
    machine_fast: list[float] = []
    uncovered = 0

    for r in rows:
        t0 = parse_ts(r["started_at"])
        t1 = t0 + r["client_ms"] / 1000.0
        hit = [s for s in samples if s[1] > t0 and s[0] < t1]
        if not hit:
            uncovered += 1
            continue
        mpct = max(s[2]["machine_pct"] for s in hit)
        is_slow = r["server_ms"] > thr
        (machine_slow if is_slow else machine_fast).append(mpct)
        if is_slow:
            for s in hit:
                for p in s[2]["top"]:
                    if p["name"].lower() not in OURS:
                        blame[p["name"]] += p["cpu_s"]

    if uncovered:
        print(
            f"canh bao: {uncovered} cau khong co mau sentinel phu len "
            f"(sentinel bat tre hoac tat som)\n"
        )

    print("== CPU toan may, cau cham vs cau nhanh ==")
    for label, vals in (("cau CHAM ", machine_slow), ("cau nhanh", machine_fast)):
        if vals:
            print(
                f"  {label}: n={len(vals):>3}  machine_pct trung vi "
                f"{st.median(vals):5.1f}  max {max(vals):5.1f}"
            )
    if machine_slow and machine_fast:
        d = st.median(machine_slow) - st.median(machine_fast)
        print(f"  chenh: {d:+.1f} diem phan tram")
        if d < 5:
            print("  -> cau cham KHONG trung luc may ban hon. Tranh CPU khong giai")
            print("     thich duoc; tim huong khac (throttling nhiet, I/O, swap).")
        else:
            print("  -> cau cham TRUNG luc may ban hon. Tranh CPU la huong dung.")
    print()

    print("== Tien trinh ngoai an CPU nhieu nhat trong cac cau CHAM ==")
    if not blame:
        print("  khong co tien trinh ngoai nao vuot nguong. Neu van cham thi cho")
        print("  cham nam trong chinh tien trinh do (hoac ngoai CPU).")
    for name, cpu_s in blame.most_common(10):
        print(f"  {name:<28}{cpu_s:>9.1f} s CPU")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
