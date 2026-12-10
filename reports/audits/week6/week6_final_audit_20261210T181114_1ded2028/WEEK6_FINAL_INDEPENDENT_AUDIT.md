# BÁO CÁO KIỂM TOÁN ĐỘC LẬP & NGHIỆM THU TUẦN 6 — FIREWATCH (FINAL AUDIT)

- **Run ID Kiểm toán:** `week6_final_audit_20261210T181114_1ded2028`
- **Thời điểm xác minh:** `2026-12-10 UTC+7` (Read-Only Strict Mode trên workspace sạch tại `D:\DACN_NCKH`)
- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Nhánh / HEAD kiểm toán hiện tại:** `fix/week6-eof-auditor-closure-20261208` @ `1ded2028640750f20ece560c75c38929c622b0ff` (`origin/main` @ `469992308dae646d37ae2036fb9741ec5338d02e`)

---

## 1. Xác minh toàn bộ 8 Nhánh GitHub & Sai lệch SHA tham khảo

`git fetch origin --prune` thực hiện thành công (exit `0`). Các HEAD thực tế khác với SHA tham khảo cũ trong prompt:

| Nhánh (`origin/*`) | HEAD SHA Thực tế | SHA tham khảo cũ | Merge-base vs `main` | Ahead / Behind `main` | Commit mới nhất |
|---|---|---|---|---|---|
| `main` | `469992308dae646d37ae2036fb9741ec5338d02e` | Khớp | `46999230...` | `0 / 0` | Merge V2.3 & review artifacts (`2026-12-08`) |
| `week6/technical-closure-20261208` | `3c22e125d2786d1590feb8918c1c9d0e1740ff29` | `2f1cd2c2...` (là parent) | `3f9ee7d8...` | `23 / 20` | `docs(audit): publish Week 6 closure audit V4` (`2026-12-10 02:32`) |
| `fix/week6-eof-auditor-closure-20261208` | `1ded2028640750f20ece560c75c38929c622b0ff` | `f6cfc893...` (tổ tiên cũ) | `3f9ee7d8...` | `37 / 20` | `audit(week6): publish P0/P1 closure package` (`2026-12-10 17:56`) |
| `optimization/firewatch-v2` | `2f9a90ef7ad7d41480d201cd7d04fdd7cde638bd` | `9ea5d176...` (tổ tiên cũ) | `5bebec60...` | `16 / 7` | `docs(training): prepare Option B cohort manifest` (`2026-12-10 17:45`) |
| `sync/fix4-all-files-20261207` | `60d6304b13be17b339a5832faee59c09f7e31924` | — | `3f9ee7d8...` | `8 / 20` | `docs(audit): add Week 6 full gap audit` (`2026-12-08`) |
| `audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | Khớp | `e1a48f2a...` | `0 / 28` | Đã merge vào `main` |
| `publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | Khớp | `7d6cb0ac...` | `0 / 62` | Đã merge vào `main` |
| `release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | Khớp | `dd46fc22...` | `0 / 86` | Đã merge vào `main` |

---

## 2. Đối soát Tài liệu & Receipts Mục 3 trên từng Nhánh

| Tài liệu / Receipt Mục 3 | Có trên `main`? | Có trên `week6/technical-closure` (`3c22e125`)? | Có trên `fix/week6` (`1ded2028`)? | Ghi chú kiểm toán |
|---|---|---|---|---|
| `reports/audits/week6/WEEK6_ACCEPTANCE_AUDIT_20261210.md` | `NOT_FOUND` | **CÓ** (`2f1cd2c2`) | `NOT_FOUND` | Đọc trực tiếp qua `git show`; kết luận Engineering `PARTIAL`, Gate `BLOCKED` |
| `reports/audits/week6/WEEK6_COMPLETE_CLOSURE_AUDIT_V4_20261210.md` | `NOT_FOUND` | **CÓ** (`3c22e125`) | `NOT_FOUND` | Đọc trực tiếp; nêu 8 lỗ hổng EOF trên `f6cfc893` (trước khi `68ed5b9d` vá) |
| `reports/audits/week6/WEEK6_FULL_DECODE_CLOSURE_AUDIT_20261210.md` | `NOT_FOUND` | **CÓ** | **CÓ** | Nêu CMD 177 files (`174 OK / 3 ERROR`, 3 tên `UNKNOWN`), Gate `0/18,000s` |
| `reports/audits/week6/WEEK6_CURRENT_STATUS_AND_USER_ACTION_CHECKLIST.md` | `NOT_FOUND` | **CÓ** | **CÓ** | Có mặt trên cả `sync/fix4`, `technical-closure`, `fix/week6` |
| `reports/WEEK6_EOF_AUDITOR_CLOSURE_REPORT_20261209.md` | `NOT_FOUND` | `NOT_FOUND` | **CÓ** | Báo cáo vá B1–B6 (`43492525`) & forensic 3 video (`VN_NEG_10/48`, `VN_POS_28`) |
| `deliverables/week6/WEEK6_CLOSURE_V6.md` | `NOT_FOUND` | `NOT_FOUND` | **CÓ** (`dba26bed`) | Có ORT CUDA `1.20.2` 48/48, 14 PTS holds (`ERR_027..057`), CI `48394121994`, V6 profiling |
| `deliverables/week6/week6_eof_auditor_closure_receipt_20261209.json` | `NOT_FOUND` | `NOT_FOUND` | **CÓ** | Pin SHA-256 3 file patch `43492525` & 6 ca synthetic fixtures |
| `deliverables/week6/week6_full_regression_receipt_20261208.json` | `NOT_FOUND` | **CÓ** | **CÓ** | Historical receipt trên `ed2acb5f`: Targeted `110/0/0`, Broad `1030/11/5` (11 Windows failures) |
| `deliverables/week6/week6_export_parity_receipt_20261208.json` | `NOT_FOUND` | **CÓ** | **CÓ** | Pin `55941296`, ORT CPU & OpenVINO CPU `48/48` frames, `42/42` dets, IoU `>=0.999997` |
| `deliverables/week6/week6_runtime_benchmark_receipt_20261208.json` | `NOT_FOUND` | **CÓ** | **CÓ** | Pin `55941296`, AVI 4-stream chậm nhất: CUDA `4.42–4.48 FPS`, OV `3.38–3.43`, ORT `2.66–2.80` |
| `deliverables/week6/mt2_standardized_eval_20261208.json` | `NOT_FOUND` | **CÓ** | **CÓ** | Pin `ec6656eb`, `yolov8n` 3 seed (`0.76670±0.00051`), `yolo11n` 2 seed (`0.76856±0.00038`), thiếu 10 runs |

---

## 3. Tổng hợp Kết quả Kiểm toán Khoa học & Kỹ thuật (MT1–MT5, EOF, Ablation, Error Catalog, Regression)

- **P0 Validation Gate & MT1 (`BLOCKED`):**
  - `validation_gate_status = "BLOCKED"`, `phase_3_eligible = false`, `FAR = UNDEFINED` (`0.0/5.0h`), `OP = PROVISIONAL`.
  - **5 Validation Positive (`0/5` agreed):** Xác nhận nguyên nhân `WORKSHEET_ID_COLLISION`: `events.jsonl` khớp AVI trong `datasets/test_videos/pos/`, còn worksheet gắn `VN_POS_{07,08,17,18}.mp4` gây overrun `+6.40s` (`POS_07`) và `+15.093911s` (`POS_08`, thông tin GPS đã ẩn).
  - **13 Validation Negative (`0/13` verified):** `VN_NEG_03` (`35.1s`) `NORMAL_EOF`, `11` clip (`VN_NEG_42..47, 49..53`, `5,011.79s`) decode FFmpeg `rc=0` sạch nhưng mang nhãn `UNKNOWN_EOF` do lệch `reported_frames` 2–6 frame từ container/edit-list, `VN_NEG_48` (`84.43s`) bị **`DECODE_ERROR`** (AVCC NAL lỗi ở 2533/8445). Tổng pool sạch tối đa hiện chỉ `5,046.89s` (`1.4019h`), thiếu ít nhất `3.5981h` (`12,953.11s`) tới mốc `5.0h`.
  - **177-Video CMD & D-Fire:** Báo cáo `174 OK / 3 ERROR` thiếu CSV Export nên 3 file lỗi từ đợt CMD là `UNKNOWN / NOT_VERIFIED`. D-Fire có `2,547` cặp trùng SHA Train/Val; VN `3,121` frame (`1,222` nhãn) có `0%` cross-review người thứ hai.
- **P1 EOF Auditor (`PARTIAL` -> sẵn sàng tích hợp phần vá P1):**
  - Xem chi tiết tại `WEEK6_EOF_CODE_REVIEW.md`: commit `68ed5b9d` trên `fix/week6` đã vá triệt để **7/7 lỗi P1** của Audit V4 (`L331/803` missing tools, `L593` ffprobe stderr, `L687` presentation PTS monotonic, `L1040-1080` duration reconciliation, `L957-972` tail seek verify, `L392-414/1327` `--no-probe` strict receipt, `L1174` SHA review bắt buộc). Còn thiếu 1 unit test mock `ffprobe` exit-0 + `stderr`, edge case nhỏ `L1074` khi `declared_video_duration<=0`, và hạng mục P2 #8 (track cố định `v:0`).
- **MT2 (`PARTIAL`):** Chỉ có `2` kiến trúc detector (`yolov8n` 3 seed, `yolo11n` 2 seed); thiếu `10` run (`yolo11n_42`, `yolov8s x3`, `yolo11s x3`, `rtdetr x3`), `B1` chuẩn hóa chỉ chạy static (`use_motion=False`, F1 `0.02314`, negative FPR `97.21%`), `B2` thiếu checkpoint `mobilenetv3_b2.pt`.
- **MT3 (`BLOCKED`) & Ablation (`NOT_RUN`):** `phase_3_eligible=false`, `FAR = UNDEFINED`. `run_week6_ablation.py` đã test fail-closed live: từ chối `BLOCKED` Gate (exit `1`) và từ chối `--split test` (exit `1`), `--dry-run` xuất 9 cấu hình (exit `0`).
- **MT4 (`FAIL` ở pilot):** Seed 42 `strategy_c_best.pt` (`356a288f...`): Replay 20% chỉ đạt `+1.58 pp` VN / `-3.05 pp` D-Fire (hụt ngưỡng `+5 pp` VN và `<=2 pp` quên), chưa chạy seed 123/456 & Independent Test. Nhánh `optimization/firewatch-v2` (`2f9a90ef`) đã chuẩn bị `Option B cohort` mới để train sạch lại.
- **Error Catalog (`BLOCKED`):** `60/60` ảnh + SHA hợp lệ (M0 `f3631798...`), `0` schema violation, split `40 train / 1 val / 19 test`, nhưng **`0/50` verified** (`60 PENDING_REVIEW`), kèm `14` ca hold PTS (`ERR_027..057`).
- **MT5 Export & Benchmark (`PARTIAL`):**
  - Parity: ORT CPU `1.20.1` & OV CPU `2024.6.0` PASS `48/48` frames / `42/42` dets (`IoU >= 0.999997`); ORT CUDA `1.20.2` PASS `48/48` isolated (`8,352` CUDA nodes, CPU fallback disabled). TensorRT & OV GPU `BLOCKED_ENVIRONMENT`; `.venv` mặc định thiếu `onnx`/`onnxruntime`/`openvino`/`tensorrt`/`fastapi`.
  - Hiệu năng 4 luồng AVI M0 (batch=1): CUDA `4.42–6.33 FPS`, OV CPU `3.38–3.43`, ORT CPU `2.66–2.80` (chưa đạt `>=15 GPU / >=5 CPU`, nghẽn chính ở shared-forward admission wait `111–455ms`). V2.3 soak synthetic RTSP đạt `23.022 FPS` dùng model khác (`b9163379...` provenance-blocked) và tăng private bytes `2,855.12 -> 2,912.10 MiB` (`COMPLETED_MEMORY_REVIEW_REQUIRED`). Physical RTSP thật `NOT_RUN`.
- **Regression & CI (`PARTIAL`):**
  - Thực thi live trên `634563bf` (code/test giống hệt `HEAD` `1ded2028`): Targeted `313 passed, 11 skipped` (exit `0`), CI Step 7 `53 passed, 1 skipped` (exit `0`), Full `-m "not hardware and not external_service and not stability and not private_catalog"` **`1,061 passed, 16 skipped, 14 deselected, 83 subtests passed`** (exit `0`, `0 failed`). `11` lỗi Windows trước đây trên receipt `ed2acb5f` là do host Windows từ chối symlink `WinError 1314` và open-handle rename `WinError 5/32`, đã được `tests/test_validation_gate.py` trên `eb813a6c` chuyển thành capability skip có điều kiện trên Windows (giữ nguyên assertions trên Linux). CI `main` `48039929536` và CI `eb813a6c` `48394121994` (`1 failed, 9 errors` do thiếu artifact M0 private) đã được `dba26bed` tách marker `-m private_catalog` để xử lý.
