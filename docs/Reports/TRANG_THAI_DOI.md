# Trạng thái đội — máy, người, thiết bị

> Tạo 2026-08-12, gộp từ `PlanCompetition.md` §0/§5, `Plan4GB.md` header/§1.5,
> [[aic-home-machine-ram-wall]] (bộ nhớ phiên làm việc), và câu trả lời trực
> tiếp của người dùng cùng ngày. File này là chủ sở hữu duy nhất của các sự
> thật **về đội** (khác `docs/Competition/aic2026_official_rules_digest.md`,
> chủ sở hữu các sự thật **về luật**). Cập nhật đè khi trạng thái đổi — không
> phải sổ append-only.

## 1. Nhân sự

**NgMienNuiChat** — Đại học Khoa học Tự nhiên TP.HCM (HCMUS), 5 thành viên
(đúng trần "tối đa 5 thành viên" của luật — xem digest §5):

| STT | Thành viên | Vai trò |
|---|---|---|
| 1 | Nguyễn Đức Đạt | Leader / System Architect |
| 2 | Võ Văn Cường | Backend / Retrieval Engineer |
| 3 | Tô Lãng Nghị | Multimedia Processing Engineer |
| 4 | Ngô Gia Minh | UI Engineer |
| 5 | Đỗ Nguyên Tiến Phú | LLM / NLP Engineer |

## 2. Máy — đã xác nhận

| Máy | Cấu hình | Vai trò | Trạng thái (12/8/2026) |
|---|---|---|---|
| Máy nhà (4 GB) | **4,09 GB RAM tổng, ~0,45 GB khả dụng thực tế**, CPU-only, không keyframe/video gốc | Việc người: annotate GT, viết tài liệu, validator, runbook | Đang dùng |
| Máy 32 GB (đồng đội) | Core Ultra 5 125H (14 nhân / 18 luồng), **31,6 GB RAM**, Intel Arc (torch không chạy được trên GPU này), **một** ổ NVMe 953,9 GB chia `C:` 299,8 GB (**còn 3,7 GB** 🔴) + `D:` 652,1 GB (còn 469,3 GB), Python 3.14.2, `HF_HOME=D:\hf-cache` (16,10 GB, 4 repo model) | **Máy chủ lực đêm thi** — chạy được tower so400m, fusion 3 nhánh | ✅ Xác nhận vẫn dùng được cho đêm thi (12/8/2026) |

> 🔴 **Đo lại trực tiếp trên máy đó 12/8/2026** (`Get-CimInstance` +
> `Get-PhysicalDisk`, xem [`Prequal_21Aug_Readiness_Final_Report.md`](Prequal_21Aug_Readiness_Final_Report.md) §1):
> `C:` chỉ còn **3,7 GB**, mà `runs/` — nơi mọi ZIP bài nộp được ghi — nằm trên
> `C:`. **Phải dọn trước 21/8.** Con số "ổ D: 492,6 GB" ở bản trước là dung
> lượng khả dụng cũ; hiện là 652,1 GB tổng / 469,3 GB trống.
>
> `Get-PhysicalDisk` thấy **đúng một ổ** — tức **SSD rời chưa được gắn vào máy
> này** tại thời điểm đo. `D:` là phân vùng của chính ổ NVMe trong máy, đang
> chứa tài liệu cá nhân, **không phải** SSD 512 GB.
| Quán net | RTX 3060 12 GB, dữ liệu trên `H:\` (mất khi đăng xuất) | Đo lại các số cần GPU khi cần | Nguồn của 0.4880/0.5040 gốc — **quyền truy cập đêm thi CHƯA xác nhận** (xem §4) |

**SSD rời:** kế hoạch gốc là 1 TB; team đã đặt **512 GB** — **✅ đã về tay**
(xác nhận 12/8/2026), nhưng **chưa gắn vào máy 32 GB** tại lần đo cùng ngày.
Đủ nếu chỉ mang keyframe đã lọc + `features.npy` + index (Nhánh A, xem §3);
**có thể thiếu** nếu chung kết bắt giữ toàn bộ ảnh gốc batch đầy đủ (~340–510 GB
ước tính cho quy mô 1.478 video — xem `PlanCompetition.md` trong `_archive/`).

**512 GB có đủ cho vòng sơ tuyển không — có.** Số đo thật của batch 1 (bảng dung
lượng ở digest §3): video **77,3 GB** + keyframe **28,7 GB** + objects 610 MB +
CLIP features 173 MB + map/media ~6 MB = **≈ 107 GB**. Cả batch 1 + batch 2 ước
**≈ 180 GB** (quy mô 2025 đầy đủ 1.478 video ≈ 1,7× batch 1). Layout đề nghị:

| Thư mục trên SSD | Nội dung | Dung lượng |
|---|---|---:|
| `videos/` | video batch 1 (rồi batch 2) — trỏ `AIC_VIDEO_DIR` vào đây | 77,3 GB → ~135 GB |
| `keyframes/` | ảnh keyframe BTC | 28,7 GB → ~50 GB |
| `hf-cache/` | trọng số 3 tower | ~16 GB (đo thật) |
| `corpus/` | `features.npy` + index + objects | ~2 GB |
| trống | phòng batch 2 + export | ~300 GB |

## 3. Tường RAM so400m — sự thật đo được, không phải kết luận rút gọn

- **Peak RSS đo thật khi load so400m: ~2.288 MiB ≈ 2,3 GB** (đo trên máy 32 GB /
  quán net, PR #57 §5).
- **4,5 GB là cỡ *file trên đĩa***, không phải RAM cần lúc chạy.
- Máy nhà (4 GB) vẫn **segfault khi load so400m** (exit 139), kể cả với
  `low_cpu_mem_usage=True` + fp16 — nhưng lý do nhiều khả năng là máy chỉ còn
  **~0,45 GB khả dụng** (không phải model quá nặng cho RAM tổng).
- **Kết luận đúng:** so400m/fusion **không chạy được trên máy nhà**, nhưng
  **chạy tốt trên máy 32 GB**. Đây không phải "tường RAM không tồn tại" (một số
  báo cáo cũ nói vậy) và cũng không phải "so400m cần ≥4,5 GB" (báo cáo cũ khác
  nói vậy) — cả hai đều bị rút gọn quá tay từ cùng một phép đo.
- CLIP ViT-B/32 text tower (~0,35 GB) và NMT vinai (~1,7 GB, chạy qua pagefile,
  ~22,5 s/query) **chạy được** trên máy nhà.

## 4. Chưa xác nhận — ghi đúng là *chưa xác nhận*, không phải *không có*

Hai câu hỏi mở từ 5/8/2026 (`PlanCompetition.md` §1), **chưa bao giờ được trả
lời**, và quyết định Nhánh A (chỉ retrieval, không cần GPU lúc thi) hay Nhánh B
(cần VLM local lúc thi, cần GPU 24 GB tại chỗ):

- Có ai trong đội sở hữu GPU 24 GB tại chỗ (3090/4090) không?
- Đội có ra được quán net RTX 3060 vào đêm thi nếu cần không?

## 5. Vì sao file này tồn tại

Trước 2026-08-12, các sự thật trên nằm rải rác ở `PlanCompetition.md`,
`Plan4GB.md`, `FinalTest.md`, `tongketfinaltest.md` — bốn file, một số claim
mâu thuẫn nhau (tường RAM), một số đã hết hạn (SSD 1 TB → 512 GB). Bốn file
nguồn đã chuyển vào `_archive/`; đọc `_archive/README.md` nếu cần tra lịch sử
đo đạc chi tiết hơn con số cô đọng ở đây.
