"""B5 — vì sao đường service nóng chậm 1,9x so với runbook.

Không đo lại gì cả. Hai lần đo CŨ và MỚI chạy **cùng 100 câu, cùng cấu hình**
(3 arm, k=3, top=100, translation_source=typed) và cả hai đều ghi lại
`arms: {arm1, arm2, arm3}` cho từng câu. Vậy con số 1,9x tự nó phân rã được:
theo arm, và theo vị trí câu trong lần chạy (proxy cho thời gian).

Ba giả thuyết phân biệt được bằng đúng hai file này:

  H1 nhiễu CPU nền đều tay  -> mọi arm chậm xấp xỉ cùng hệ số, trải đều 100 câu
  H2 nhiễu theo đợt          -> chậm dồn cục ở vài đoạn, phần còn lại bình thường
  H3 một arm bị hồi quy      -> đúng một arm nổ, hai arm kia giữ nguyên

Chạy:  python runs/latency/b5_decompose.py
"""

from __future__ import annotations

import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / "runs" / "t1_service" / "latency_fused_typed_en.json"
NEW = ROOT / "runs" / "latency" / "bench_precomputed" / "latency_precomputed_en.json"
ARMS = ("arm1", "arm2", "arm3")


def load(path: Path) -> tuple[dict, dict[str, dict]]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    return doc["summary"], {r["query_id"]: r for r in doc["per_query"]}


def pct(vals: list[float], q: float) -> float:
    s = sorted(vals)
    if not s:
        return float("nan")
    i = min(len(s) - 1, max(0, round(q * (len(s) - 1))))
    return s[i]


def band(rows: list[dict], key) -> list[float]:
    return [key(r) for r in rows]


def main() -> int:
    old_sum, old = load(OLD)
    new_sum, new = load(NEW)

    shared = [q for q in old if q in new]
    shared.sort(key=lambda q: int(q[1:]))
    print(f"cau chung ca hai lan do: {len(shared)}")
    print(
        f"cau hinh CU : arms={old_sum['arms']} k={old_sum['k']} top={old_sum['top']} "
        f"nmt={old_sum['allow_nmt']} src={list(old_sum['by_translation_source'])}"
    )
    print(
        f"cau hinh MOI: arms={new_sum['arms']} k={new_sum['k']} top={new_sum['top']} "
        f"nmt={new_sum['allow_nmt']} src={list(new_sum['by_translation_source'])}"
    )
    print()

    # ---- 1. phan ra theo arm -------------------------------------------------
    print("== 1. Phan ra 1,9x theo tung arm (server-side, ms/cau) ==")
    print(
        f"{'arm':<8}{'CU p50':>9}{'MOI p50':>10}{'ti le':>8}"
        f"{'CU tong':>10}{'MOI tong':>11}{'delta_s':>10}{'%delta':>9}"
    )
    tot_delta = 0.0
    arm_delta: dict[str, float] = {}
    for a in ARMS:
        o = [old[q]["arms"][a] for q in shared]
        n = [new[q]["arms"][a] for q in shared]
        arm_delta[a] = (sum(n) - sum(o)) / 1000.0
        tot_delta += arm_delta[a]
    for a in ARMS:
        o = [old[q]["arms"][a] for q in shared]
        n = [new[q]["arms"][a] for q in shared]
        print(
            f"{a:<8}{pct(o, 0.5):>9.0f}{pct(n, 0.5):>10.0f}{pct(n, 0.5) / pct(o, 0.5):>8.2f}"
            f"{sum(o) / 1000:>10.1f}{sum(n) / 1000:>11.1f}{arm_delta[a]:>10.1f}"
            f"{100 * arm_delta[a] / tot_delta:>8.1f}%"
        )
    o_srv = [old[q]["server_ms"] for q in shared]
    n_srv = [new[q]["server_ms"] for q in shared]
    print(
        f"{'server':<8}{pct(o_srv, 0.5):>9.0f}{pct(n_srv, 0.5):>10.0f}"
        f"{pct(n_srv, 0.5) / pct(o_srv, 0.5):>8.2f}{sum(o_srv) / 1000:>10.1f}"
        f"{sum(n_srv) / 1000:>11.1f}{(sum(n_srv) - sum(o_srv)) / 1000:>10.1f}"
    )
    print()

    # ---- 2. do treo cua client (ngoai server) --------------------------------
    o_gap = [old[q]["client_ms"] - old[q]["server_ms"] for q in shared]
    n_gap = [new[q]["client_ms"] - new[q]["server_ms"] for q in shared]
    print("== 2. Khoang cach client - server (phan KHONG phai compute retrieval) ==")
    print(
        f"CU : p50 {pct(o_gap, 0.5):7.1f} ms  p95 {pct(o_gap, 0.95):7.1f}  tong {sum(o_gap) / 1000:6.1f} s"
    )
    print(
        f"MOI: p50 {pct(n_gap, 0.5):7.1f} ms  p95 {pct(n_gap, 0.95):7.1f}  tong {sum(n_gap) / 1000:6.1f} s"
    )
    print()

    # ---- 3. phan bo ti le theo tung cau --------------------------------------
    ratios = [(q, new[q]["server_ms"] / old[q]["server_ms"]) for q in shared]
    rv = [r for _, r in ratios]
    print("== 3. Ti le MOI/CU theo tung cau (100 gia tri doc lap) ==")
    print(
        f"min {min(rv):.2f}  p10 {pct(rv, 0.10):.2f}  p25 {pct(rv, 0.25):.2f}  "
        f"p50 {pct(rv, 0.5):.2f}  p75 {pct(rv, 0.75):.2f}  p90 {pct(rv, 0.90):.2f}  max {max(rv):.2f}"
    )
    faster = [q for q, r in ratios if r < 1.0]
    print(f"so cau MOI *nhanh hon* CU: {len(faster)}/{len(shared)}")
    worst = sorted(ratios, key=lambda t: -t[1])[:8]
    print("8 cau te nhat: " + ", ".join(f"{q}={r:.1f}x" for q, r in worst))
    print()

    # ---- 4. dien bien theo vi tri cau trong lan chay --------------------------
    print("== 4. Dien bien theo vi tri cau trong lan chay (10 cau / khoi) ==")
    print(f"{'khoi':<10}{'CU p50':>9}{'MOI p50':>10}{'ti le':>8}{'MOI max':>10}")
    for i in range(0, len(shared), 10):
        blk = shared[i : i + 10]
        o = [old[q]["server_ms"] for q in blk]
        n = [new[q]["server_ms"] for q in blk]
        print(
            f"{blk[0]}-{blk[-1]:<4}{pct(o, 0.5):>9.0f}{pct(n, 0.5):>10.0f}"
            f"{pct(n, 0.5) / pct(o, 0.5):>8.2f}{max(n):>10.0f}"
        )
    print()

    # ---- 5. H1 vs H2: bao nhieu phan cham nam o duoi phan bo? ----------------
    print("== 5. H1 (deu tay) hay H2 (theo dot)? ==")
    delta = sorted(((new[q]["server_ms"] - old[q]["server_ms"]), q) for q in shared)
    total_delta = sum(d for d, _ in delta)
    for frac in (0.10, 0.20, 0.30, 0.50):
        k = max(1, round(frac * len(delta)))
        top = sum(d for d, _ in delta[-k:])
        print(
            f"  {int(frac * 100):>3}% cau te nhat ({k:>2} cau) gom {100 * top / total_delta:5.1f}% "
            f"tong do cham ({top / 1000:6.1f} s / {total_delta / 1000:.1f} s)"
        )
    med_r = st.median(rv)
    print(
        f"  he so bien thien cua ti le: {st.pstdev(rv) / st.mean(rv):.3f} "
        f"(gan 0 = deu tay -> H1; lon = theo dot -> H2)"
    )
    print(f"  ti le trung vi {med_r:.2f} vs ti le tong {sum(n_srv) / sum(o_srv):.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
