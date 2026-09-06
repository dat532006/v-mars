# AIC 2026 R3 — Reliability and Deployment Runbook

Tài liệu này là runbook vận hành cho bản phát hành sau PR #66. Nguồn authority
duy nhất của deployment là `config/aic_deployment.json`. Không sửa root trực
tiếp trong source và không dùng `/health` thay cho contest preflight.

## 1. Quy tắc an toàn

- Không upload BTC tự động. Operator là người quyết định cuối cùng cho frame,
  answer, thứ tự, selection, Freeze và file upload.
- `Search V2` vẫn mặc định OFF. Deployment hardening không đổi ranking, model,
  embedding, arm, RRF hay default này.
- `SAFE_MAPPED_ONLY` vẫn là frame policy mặc định/fallback. Intermediate chỉ
  được phép cho KIS/QA khi có attestation video-backed hợp lệ; TRAKE luôn
  mapped-only.
- Không dùng artifact trong `runs/**` làm deployment authority.

## 2. Authority manifest và drift

Mở `config/aic_deployment.json` và kiểm tra `deployment_id`, các root, expected
counts, model revision/cache files, tool names, disk thresholds và
`offline_mode`. Chỉ các environment variable trong allowlist của
`backend/aic/deployment.py::PATH_ENVIRONMENT` được override.

Preflight luôn hiển thị cả giá trị configured và effective. Override khác
manifest tạo `CONFIG_DRIFT`/`WARNING`; asset effective sai vẫn làm subsystem
tương ứng `INVALID`. Không che drift bằng cách sửa source hoặc bỏ check.

Deployment digest là SHA-256 của effective deployment đã chuẩn hóa. Ghi lại
`deployment_id` và `deployment_digest` cùng workspace/round trước khi Search.

## 3. Khởi động offline

Tại repository root:

```powershell
$env:AIC_OFFLINE = '1'
$env:AIC_WARMUP = '0'
.venv\Scripts\python.exe -m uvicorn backend.aic_app:app --host 127.0.0.1 --port 8010
```

`AIC_OFFLINE=1` bắt buộc dependency flags offline, model load local-only và
chặn socket ngoài loopback. Thiếu cache phải fail closed bằng lỗi local-cache;
không được hạ sang online hoặc cho phép download trong lúc thi.

Sau khi preflight READY có thể gọi `POST /api/aic/warmup`, hoặc khởi động lại
với `AIC_WARMUP=1`. Nếu cache/model invalid, warmup phải bị bỏ qua.

## 4. Contest preflight

Kiểm tra từ CLI:

```powershell
$p = Invoke-RestMethod http://127.0.0.1:8010/api/aic/preflight
$p.CONTEST_READY
$p.deployment_id
$p.deployment_digest
$p.checks | Format-Table name,status,summary
```

Hoặc trong UI mở panel **AIC CONTEST PREFLIGHT** và bấm **Recheck**. Chỉ bắt
đầu Search All khi:

- có đủ 14 check và tất cả đều `READY`;
- `CONTEST_READY=true`;
- video/map/keyframe lần lượt là 873/873/177321;
- official corpus và retrieval assets đúng identity;
- model cache, ffmpeg, ffprobe, workspace atomic write, disk và runtime READY;
- offline/cache READY và external connection attempt bằng 0.

`GET /api/aic/health` chỉ xác nhận service và official corpus health. HTTP 200
không phải bằng chứng contest-ready.

## 5. Search, LOCK và review

- Search chạy inference ngoài workspace write lock. Khi commit, server reload
  revision mới nhất và chỉ cập nhật search-owned fields. Nếu chính query đã đổi
  trong lúc inference, server trả 409; reload rồi chạy lại theo quyết định
  operator.
- Tạo/review/chọn query khác trong lúc Search không được mất sau commit.
- Sau LOCK, kiểm tra từng arm. `WARNING` vẫn là arm thành công nhưng phải hiện
  nội dung cảnh báo; `ERROR` là lỗi riêng. Không bỏ qua warning truncation.
- Bộ đếm **Đã review** dùng `human_review_confirmed`, độc lập với bucket
  **Ready**. Query READY vẫn phải được tính là đã review.

## 6. Intermediate frame và restart

Attestation persisted phải khớp video nguồn, decoder ordinal, serialization
rule, PTS, stable video identity, pixel SHA-256 và pixel shape. Sau restart,
server re-decode đúng ordinal và dựng lại process ledger trước khi coi frame là
READY.

Nếu video/cache thiếu hoặc attestation bị sửa, workspace vẫn mở để sửa nhưng
confirm, Freeze và Pack phải fail closed. Không sửa JSON workspace bằng tay và
không mở filmstrip chỉ để tạo một PASS giả.

## 7. TRAKE và ba attempt

- TRAKE phải đúng cardinality và thứ tự thời gian trước confirm/Freeze; frame
  ordinal giảm là invalid. Validator ZIP giữ cùng rule như defense cuối.
- Attempt 1 là mapped baseline.
- Attempt 2 cho phép mọi KIS/QA cải thiện hợp lệ đã được operator review; không
  còn giới hạn cứng tối đa 5 query. Ít nhất một thay đổi hợp lệ vẫn bắt buộc.
- Attempt 3 cho phép operator đổi tuple TRAKE mapped hợp lệ. Query/type,
  review/selection, cardinality, temporal order và map membership vẫn được kiểm
  fail closed; intermediate TRAKE không được phép.

## 8. Freeze, Pack và kết thúc

Trước Freeze, kiểm manifest/coverage, confirmation, selection preview, duplicate
identity, QA stale state và TRAKE blockers. Fallback không được chèn lại chính
selected carrier; collision thật giữa hai carrier khác nhau vẫn phải block.

Chỉ dùng Final ZIP khi validator pass, freeze hiện hành khớp revision/hash và
operator xác nhận upload. Test ZIP, screenshot, log, cache, local runtime state
và nội dung `runs/**` không phải release artifact và không được commit hoặc
upload.

Cuối buổi ghi lại deployment ID/digest, workspace ID/revision, Freeze hash,
Final ZIP SHA-256 và quyết định operator. Dừng service; không xóa ledger hoặc
historical evidence workspace.
