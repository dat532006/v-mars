"""B5 buoc 2 — tach phan "may bi nhieu" ra khoi phan "he thong cham that".

Buoc 1 (b5_decompose.py) cho hai dau hieu nguoc chieu nhau:
  - arm2 va arm3 cham dung 1,94x nhu nhau, arm1 chi 1,20x  -> nghi hoi quy co cau
  - nhung co 17/100 cau MOI *nhanh hon* CU, va co khoi 10 cau ti le 0,75x
    -> khong the co hoi quy co cau, vi hoi quy thi khong khoi nao nhanh hon duoc

Buoc nay quyet dinh giua hai cach doc do, bang ba phep kiem:

  T1  Chia 100 cau thanh "sach" va "nhiem" theo chinh lan chay MOI, roi do lai
      ti le tung arm RIENG trong nhom sach. Neu nhom sach ~1,0x o CA BA arm thi
      khong co hoi quy co cau nao het — 1,9x la nhiem, khong phai he thong.
  T2  Trong cung mot cau, ba arm co cham cung luc khong? Nhieu tu ngoai lam ca
      ba arm cham cung nhau; hoi quy mot model chi lam arm dung model do cham.
  T3  Duong client-server (gan nhu khong compute) cham bao nhieu lan so voi
      duong compute? Nhieu CPU ngoai lam ca hai cham; hoi quy compute chi lam
      duong compute cham.

Chay:  python runs/latency/b5_isolate.py
"""

from __future__ import annotations

import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / "runs" / "t1_service" / "latency_fused_typed_en.json"
NEW = ROOT / "runs" / "latency" / "bench_precomputed" / "latency_precomputed_en.json"
ARMS = ("arm1", "arm2", "arm3")


def load(path: Path) -> dict[str, dict]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    return {r["query_id"]: r for r in doc["per_query"]}


def pct(vals, q: float) -> float:
    s = sorted(vals)
    i = min(len(s) - 1, max(0, round(q * (len(s) - 1))))
    return s[i]


def main() -> int:
    old, new = load(OLD), load(NEW)
    shared = sorted((q for q in old if q in new), key=lambda q: int(q[1:]))

    # --- T1: chia sach / nhiem ------------------------------------------------
    # Moc "sach" lay tu chinh lan chay MOI, khong nhin lan CU: mot cau la sach
    # neu server_ms cua no <= trung vi cua 30% cau nhanh nhat * 1,25. Nghia la
    # no chay o toc do tot nhat ma may do dat duoc trong chinh lan chay do.
    n_srv = sorted(new[q]["server_ms"] for q in shared)
    floor = st.median(n_srv[: max(1, round(0.30 * len(n_srv)))])
    thr = floor * 1.25
    clean = [q for q in shared if new[q]["server_ms"] <= thr]
    dirty = [q for q in shared if new[q]["server_ms"] > thr]
    print("== T1. Ti le tung arm, tach nhom SACH va nhom NHIEM ==")
    print(f"nen toc do tot nhat cua lan MOI: {floor:.0f} ms; moc sach <= {thr:.0f} ms")
    print(f"nhom SACH {len(clean)} cau | nhom NHIEM {len(dirty)} cau\n")
    print(f"{'arm':<8}{'CU p50':>9}{'SACH p50':>11}{'ti le':>8}   |{'NHIEM p50':>11}{'ti le':>8}")
    for a in ARMS + ("server_ms",):
        get = (lambda q, a=a: new[q]["arms"][a]) if a in ARMS else (lambda q: new[q]["server_ms"])
        geto = (lambda q, a=a: old[q]["arms"][a]) if a in ARMS else (lambda q: old[q]["server_ms"])
        o50 = pct([geto(q) for q in shared], 0.5)
        c50 = pct([get(q) for q in clean], 0.5)
        d50 = pct([get(q) for q in dirty], 0.5)
        name = "server" if a == "server_ms" else a
        print(f"{name:<8}{o50:>9.0f}{c50:>11.0f}{c50 / o50:>8.2f}   |{d50:>11.0f}{d50 / o50:>8.2f}")
    print()

    # doi chung: cung moc "sach" ap len lan CU
    o_all = sorted(old[q]["server_ms"] for q in shared)
    o_floor = st.median(o_all[: max(1, round(0.30 * len(o_all)))])
    print(
        f"doi chung — nen toc do tot nhat cua lan CU: {o_floor:.0f} ms "
        f"(MOI: {floor:.0f} ms, ti le nen {floor / o_floor:.2f})"
    )
    print(
        "  -> nen la toc do khi may ranh. Hai nen bang nhau = may van con "
        "kha nang chay nhanh nhu cu.\n"
    )

    # --- T2: ba arm co cham cung luc trong cung mot cau khong? ----------------
    print("== T2. Trong cung mot cau, ba arm co cham dong thoi khong? ==")
    base = {a: st.median([new[q]["arms"][a] for q in clean]) for a in ARMS}
    both_hi = sum(1 for q in dirty if all(new[q]["arms"][a] > 1.3 * base[a] for a in ARMS))
    only_heavy = sum(
        1
        for q in dirty
        if new[q]["arms"]["arm1"] <= 1.3 * base["arm1"]
        and all(new[q]["arms"][a] > 1.3 * base[a] for a in ("arm2", "arm3"))
    )
    print(f"  cau NHIEM co CA BA arm cham (>1,3x nen):        {both_hi}/{len(dirty)}")
    print(f"  cau NHIEM chi hai arm so400m cham, arm1 binh thuong: {only_heavy}/{len(dirty)}")
    print("  ca ba cung cham = nguon ngoai chiem CPU; chi so400m cham = loi model.\n")

    # --- T3: duong khong-compute cham hon hay it hon duong compute? -----------
    o_gap = [old[q]["client_ms"] - old[q]["server_ms"] for q in shared]
    n_gap_c = [new[q]["client_ms"] - new[q]["server_ms"] for q in clean]
    n_gap_d = [new[q]["client_ms"] - new[q]["server_ms"] for q in dirty]
    print("== T3. Duong client->server (HTTP + json, gan nhu khong compute) ==")
    print(f"  CU        p50 {pct(o_gap, 0.5):6.1f} ms")
    print(
        f"  MOI SACH  p50 {pct(n_gap_c, 0.5):6.1f} ms  ({pct(n_gap_c, 0.5) / pct(o_gap, 0.5):.2f}x)"
    )
    print(
        f"  MOI NHIEM p50 {pct(n_gap_d, 0.5):6.1f} ms  ({pct(n_gap_d, 0.5) / pct(o_gap, 0.5):.2f}x)"
    )
    print("  duong nay khong chay model. No cham theo = CPU bi giat o muc he dieu hanh,")
    print("  khong phai retrieval cham.\n")

    # --- ket luan dinh luong --------------------------------------------------
    lost_clean = sum(new[q]["server_ms"] - old[q]["server_ms"] for q in clean) / 1000
    lost_dirty = sum(new[q]["server_ms"] - old[q]["server_ms"] for q in dirty) / 1000
    print("== Quy trach 106,4 s cham them ==")
    print(f"  nhom SACH  ({len(clean):>2} cau): {lost_clean:+7.1f} s")
    print(f"  nhom NHIEM ({len(dirty):>2} cau): {lost_dirty:+7.1f} s")
    print()

    # --- T4: hoa giai 1,9x (service) voi 1,25x (NMT) --------------------------
    # Lap luan cu bac bo gia thuyet "chung mot nguon nhieu" vi hai ti le khong
    # bang nhau. Lap luan do chi dung neu nhieu chay LIEN TUC. Voi nhieu THEO DOT
    # thi ti le phu thuoc phan thoi gian bi phu:
    #     ti_le = (1 - f) + f * c
    # f = phan cong viec roi vao dot nhieu, c = he so cham trong dot. Mot lan chay
    # dai hon se pha loang cung mot dot nhieu thanh ti le nho hon. Nen hai ti le
    # khac nhau la DU DOAN cua gia thuyet nay, khong phai bang chung chong lai no.
    c = st.median([new[q]["server_ms"] for q in dirty]) / st.median(
        [new[q]["server_ms"] for q in clean]
    )
    svc_wall_new, svc_wall_old = 273.92, 160.78
    nmt_new, nmt_old = 1342.87, 1071.7
    print("== T4. 1,9x (service) va 1,25x (NMT) co mau thuan nhau khong? ==")
    print(f"  he so cham trong dot, do tu chinh lan chay MOI: c = {c:.2f}")
    for name, new_s, old_s in (
        ("service", svc_wall_new, svc_wall_old),
        ("NMT    ", nmt_new, nmt_old),
    ):
        ratio = new_s / old_s
        f = (ratio - 1.0) / (c - 1.0)
        print(
            f"  {name}: {old_s:7.1f}s -> {new_s:7.1f}s = {ratio:.2f}x"
            f"  => phan bi phu f = {f * 100:4.1f}%  (~{f * new_s:5.0f} s bi nhieu)"
        )
    print("  Hai lan chay chiu luong nhieu tuyet doi cung bac do lon (97 s vs 172 s,")
    print(
        f"  lech 1,8 lan), nhung lan NMT dai gap {nmt_new / svc_wall_new:.1f} lan nen pha loang cung"
    )
    print("  luong nhieu do thanh ti le nho hon. Vay 1,90x va 1,25x KHONG mau thuan:")
    print("  chung la dieu PHAI xay ra neu nguon nhieu chay theo dot chu khong lien tuc.")
    print("  Day la kiem tra tinh nhat quan, khong phai bang chung ve thu pham — muon")
    print("  chi dich danh tien trinh thi phai co sentinel (xem b5_join.py).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
