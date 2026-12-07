# FIREWATCH — WEEK 6 TECHNICAL CLOSURE & SCIENTIFIC ACCEPTANCE REPORT

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Ngày lập báo cáo:** `2026-12-08` (`UTC+07:00`)
- **Nhánh làm việc (dedicated closure branch):** `week6/technical-closure-20261208` *(tách từ `origin/sync/fix4-all-files-20261207` tại `60d6304b13be17b339a5832faee59c09f7e31924`; KHÔNG sửa và KHÔNG merge trực tiếp vào `main`)*
- **Commit chính chứa đầy đủ bằng chứng trước báo cáo:** `87f8db3033fd8ccacb6863edff3107c82ce554ab`
- **Tổng kết luận kỹ thuật (Technical Engineering Closure):** `PARTIAL` *(đã đóng toàn bộ hạng mục kỹ thuật khả thi trên phần cứng/môi trường hiện có với bằng chứng raw có SHA-256; không che giấu lỗi Windows OS SEC-F1 hay backend thiếu thư viện)*
- **Tổng kết luận khoa học Tuần 6 (Scientific Acceptance Verdict):** **`BLOCKED`** *(KHÔNG đủ điều kiện nghiệm thu `PASS`/`COMPLETE` vì Scientific Gate đang `BLOCKED`, `phase_3_eligible = false`, `MT1 = BLOCKED`, `MT3 = BLOCKED`, `Ablation = NOT_RUN`, `Error Analysis = 0/50 human-verified`, `MT2 = PARTIAL`, `MT4 = FAIL`, `MT5 = PARTIAL`, `TensorRT/CUDA-EP = BLOCKED_ENVIRONMENT`)*

---

## 1. Xác Minh Git & Provenance (Live `git ls-remote --heads origin`, exit `0`)

### 1.1. Remote Heads tại thời điểm khởi chạy (`2026-12-08T00:26+07:00`)

| Branch | Verified Remote HEAD SHA | Ghi chú |
|---|---|---|
| `origin/main` | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | Giữ nguyên 100%, không chạm trực tiếp |
| `origin/sync/fix4-all-files-20261207` | `60d6304b13be17b339a5832faee59c09f7e31924` | Base của nhánh `week6/technical-closure-20261208` |
| `origin/optimization/firewatch-v2` | `5bebec60323445f3970b367fc8889eb4d314c1d0` | Tối ưu V2/V2.3 (CUDA micro-batching), tách nhánh riêng |
| `origin/audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | Gói blind human review |
| `origin/publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | Tổ tiên lịch sử của `main` |
| `origin/release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | Tổ tiên lịch sử của `main` |

### 1.2. Chuỗi Commit Logic trên `week6/technical-closure-20261208`

| # | Commit SHA | Nội dung |
|---|---|---|
| 1 | `de755fcc91f787928527046e32e2236d1f271ac8` | `test(gate): add fail-closed regression checks for reviewer, SHA, split, EOF, timestamp, and zero-exposure FAR` + fallback an toàn cho `python-dotenv` trong `src/config.py` |
| 2 | `ec6656eb4ef029188ae33c481a21aa94cbec41cd` | `feat(week6): add fail-closed M0 failure catalog validator, tests, and audit receipt` |
| 3 | `559412965dc98e6134c652fa1e514e6e21c15598` | `feat(week6): add standardized MT2 D-Fire test evaluation and raw receipt` |
| 4 | `55604b3cf0b4c816287c474e533b05f00420f02c` | `feat(week6): add fresh ONNX/OpenVINO export parity and 1/2/4-cam benchmark receipts` |
| 5 | `3012dee641e690bf6e1709bd45af01fbc7bc3160` | `fix(regression): support legacy lock fallback in acquire_inference_slot and guard optional fastapi tests` |
| 6 | `ed2acb5f14935511f0f4db0a6da7caf0979d067b` | `fix(camera): release unopened VideoCapture handles and restrict POSIX backends to CAP_ANY` |
| 7 | `87f8db3033fd8ccacb6863edff3107c82ce554ab` | `docs(week6): add clean-SHA full pytest regression audit receipt (110/110 targeted, 1030/1041 broad)` |

*Không sửa, xóa hay giả lập bất kỳ Ground Truth, chữ ký reviewer, split membership, checkpoint gốc hay manifest nghiên cứu lịch sử nào.*

---

## 2. Ma Trận Trạng Thái MT1–MT5 & Hạng Mục Tuần 6

| Hạng mục | Chỉ tiêu Đề cương | Trạng thái | Tóm tắt Bằng chứng & Lý do |
|---|---|---|---|
| **Scientific Gate** | `phase_3_eligible = true` (fail-closed) | **`BLOCKED`** | Chạy kiểm chứng mới (`validation_gate_result.json`, `2026-12-07T17:34Z`): `phase_3_eligible = false`, `positive_events_agreed = 0/5`, `negative_videos_verified = 0/13`, `admissible_far_exposure_hours = 0.0 / 5.0`, `13/13` lỗi `PROBED_OPENCV_OK_UNVERIFIED_EOF` / `VN_NEG_48` `TRUNCATED_STREAM`. Đã bổ sung 7 regression test fail-closed (`de755fcc`), `12/12` PASS. |
| **MT1 (Dữ liệu & GT)** | D-Fire; ≥20 dương; ≥5h âm; ≥1.000 frame VN; cross-review ≥10%; split theo video | **`BLOCKED`** | Dữ liệu D-Fire xác nhận thực tế trên đĩa (`train=17.221`, `val=4.700`, `test=2.153`). Tuy nhiên GT video dương Val còn `0/5` đồng thuận, `POS_07` lệch `+6.400s` & `POS_08` lệch `~15.094s`, phơi nhiễm âm tính hợp lệ `0.0h / 5.0h` (thiếu `5.0h`), `10%` cross-review VN chưa ký. |
| **MT2 (Bộ phát hiện)** | ≥4 kiến trúc × 3 seed + B1 + B2; D-Fire `mAP@0.5 ≥ 0.75`; per-class; FPS | **`PARTIAL`** | Đã chạy đánh giá chuẩn hóa mới trên toàn bộ **D-Fire `test` (`2.153` ảnh)** (`deliverables/week6/mt2_standardized_eval_20261208.json`): `yolov8n` 3 seed đạt `mAP@0.5 = 0.76670 ± 0.00051` (PASS `≥ 0.75`), `yolo11n` 2 seed đạt `0.76856 ± 0.00038`, Baseline B1 raw JSON đầy đủ `2.153` ảnh. Thiếu `yolo11n_seed42`, `yolov8s`, `yolo11s`, `rtdetr-l` (`10` run `NOT_RUN`) và `Baseline B2` (`BLOCKED_MISSING_CHECKPOINT`). |
| **MT3 (Giảm báo giả)** | FAR `-≥50%`, Recall `-≤5 pp`, Delay `≤10s`, khóa OP trước Test | **`BLOCKED`** | `phase_3_eligible = false`, `exposure = 0.0h` ⇒ **`FAR = UNDEFINED` (`None`, tuyệt đối không báo `0`)**. Operating Point `0.35 / 3/8 / 0.02 / 5s / 2s` giữ nguyên `PROVISIONAL / UNLOCKED`. |
| **MT4 (Thích nghi miền)** | 3 chiến lược; VN `+≥5 pp`; D-Fire giảm `≤2 pp`; 3 seed + Test | **`FAIL`** | Pilot GPU `seed=42` lịch sử (giữ nguyên trung thực, không che giấu): Full `-0.12/-4.02 pp`, Freeze `-0.54/-2.60 pp`, Freeze+Replay 20% `+1.58 pp < +5 pp` trên VN & quên `-3.05 pp > 2 pp` trên D-Fire. Chưa chạy lại 3 seed + Independent Test do dữ liệu VN đang chờ làm sạch rò rỉ cảnh & khóa Gate. |
| **MT5 (Hệ thống & Benchmark)** | ≥4 RTSP; GPU `≥15 FPS/luồng`; CPU `≥5 FPS`; Telegram `≤5s`; Docker; Soak `≥2h` | **`PARTIAL`** | Đo mới sạch tại `imgsz=640`, `batch=1` (`LOCAL_AVI_FILE_PLAYBACK`, không phải RTSP vật lý): OpenVINO CPU 1-cam `12.56–14.28 FPS` & 2-cam `6.45–6.94 FPS/luồng` (PASS `≥5 FPS CPU`), ORT CPU 1-cam `10.77–11.10 FPS` & 2-cam `5.59–5.80 FPS/luồng`; PyTorch CUDA FP16 1-cam `18.57–18.87 FPS` nhưng 4-cam tuần tự `batch=1` chỉ `4.42–4.48 FPS/luồng` (chứng minh cần micro-batching từ `optimization/firewatch-v2` hoặc TensorRT). Thiếu camera RTSP vật lý (`NOT_VERIFIED`) & receipt Telegram nhận ảnh trên điện thoại (`BLOCKED`). |
| **Ablation Study** | Ablation `imgsz`, `conf`, `K/N`, `feature`, `Day/Night` trên Val khóa Gate | **`NOT_RUN`** | Bị chặn hợp lệ bởi guard fail-closed (`phase_3_eligible = false`). Đã kiểm chứng `7/7` unit test guard (`test_week6_ablation_execution_guard.py`). |
| **Export & Backend Parity** | ONNX, OpenVINO, TensorRT FP16, kiểm tra parity không fallback | **`PARTIAL`** *(ONNX/OV CPU `PARITY_VERIFIED`; TRT/CUDA-EP/OV-GPU `BLOCKED_ENVIRONMENT`)* | Export mới (`run_id=week6_closure_20261208_r1`) từ M0 (`f3631798...`): ONNX FP32 (`opset=17`) & OpenVINO IR FP32 đều **`48/48` frames `PARITY_VERIFIED`** (`42/42` detections, `min_IoU=0.999997`, zero fallback). TensorRT FP16, ORT CUDA EP và OpenVINO GPU trả về rõ ràng **`BLOCKED_ENVIRONMENT` (`exit_code=3`)**. |
| **Error Analysis (≥50 lỗi)** | ≥50 lỗi xác minh bởi 2 người độc lập | **`BLOCKED`** | Validator chống tự nâng cấp (`validate_failure_catalog.py`, `5/5` unit test PASS) xác nhận: `60/60` ứng viên từ M0 (`f3631798...`) có đầy đủ ảnh trên đĩa, `0` vi phạm schema/chống tự duyệt, nhưng **`0 / 50` human-verified** (`60` `PENDING_HUMAN_REVIEW`). |
| **Full Regression** | Full pytest trên clean commit SHA | **`PARTIAL`** *(Targeted `110/110` PASS; Broad `1.030/1.041` PASS, `11` Windows SEC-F1 FAIL)* | Chạy trên clean working tree tại `ed2acb5f`: Targeted 10 file Tuần 6/Core **`110 passed, 0 failed` (`exit 0`, `34.54s`)**. Broad suite **`1.030 passed, 11 failed, 5 skipped, 4 deselected, 0 errors` (`exit 1`, `288.41s`)**; 100% (`11/11`) lỗi là nhóm test SEC-F1 symlink/open-handle Windows OS trong `test_validation_gate.py` (không làm yếu/xóa test). |

---

## 3. Bằng Chứng Thực Nghiệm Mới Thu Thập (Raw Evidence & SHA-256)

### 3.1. Danh mục Artifact Mới đã Commit

| Artifact | Đường dẫn | SHA-256 (Full) | Run ID / Git SHA |
|---|---|---|---|
| Failure Catalog Audit | `deliverables/week6/failure_catalog_validation_20261208.json` | `566a0c0310c055d83f882818f5f7c3ebfb00b21b42444d5432b73fc669f700fc` | `de755fcc...` |
| MT2 Standardized Eval | `deliverables/week6/mt2_standardized_eval_20261208.json` | `ef33a35f0ee15a0856bfbcb860fdacb4d6065c31696e1b436bffc03184a142fb` | `week6_mt2_test_eval_20261208_r1` / `ec6656eb...` |
| Export & Parity Receipt | `deliverables/week6/week6_export_parity_receipt_20261208.json` | `1ea80e0fab45e0d9c71d6dcfb830c6041ab3fe4dfab1aaba7fbfd24fbca2f1ce` | `week6_closure_20261208_r1` / `55941296...` |
| 1/2/4-Cam Benchmark | `deliverables/week6/week6_runtime_benchmark_receipt_20261208.json` | `ef75ecefd89061480c408b6b11bd03a452fe37b86cd3b420ea52fb6f2c3801a4` | `week6_closure_20261208_r1` / `55941296...` |
| Full Regression Receipt | `deliverables/week6/week6_full_regression_receipt_20261208.json` | `170d96231273a9fe0deb65b96375bbe96a97b3cc05baa3a6896651aa400da6ff` | `week6_regression_20261208_r1` / `ed2acb5f...` |

### 3.2. Kết Quả Đánh Giá Chuẩn Hóa MT2 trên D-Fire `test` (`2.153` ảnh, `imgsz=640`, RTX 4050)

*Nguồn: `deliverables/week6/mt2_standardized_eval_20261208.json` (`data_dfire.yaml` SHA `86cf24ba...`, `0=smoke`, `1=fire`).*

| Model / Run | Arch | Seed | Checkpoint SHA-256 (prefix) | Overall P | Overall R | mAP@0.5 | mAP@0.5:0.95 | Smoke mAP50 | Fire mAP50 | GPU FP16 FPS (model-only) | CPU FP32 FPS (model-only) | Status |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `yolov8n_seed42` (M0) | YOLOv8n | `42` | `f3631798de1cbc57` | `0.75468` | `0.69760` | `0.76658` | `0.42831` | `0.82485` | `0.70831` | `32.889` | `9.838` | `VERIFIED_MEASURED` |
| `yolov8n_seed123` | YOLOv8n | `123` | `620061ff1be61e55` | `0.77701` | `0.69814` | `0.76725` | `0.43924` | `0.83061` | `0.70390` | `31.612` | `8.813` | `VERIFIED_MEASURED` |
| `yolov8n_seed456` | YOLOv8n | `456` | `4b01af752a09f964` | `0.76621` | `0.68948` | `0.76626` | `0.44032` | `0.83481` | `0.69771` | `29.394` | `9.140` | `VERIFIED_MEASURED` |
| **YOLOv8n (Mean ± SD, n=3)** | **YOLOv8n** | **3 seeds** | — | — | — | **`0.76670 ± 0.00051`** | **`0.43596 ± 0.00664`** | **`0.83009`** | **`0.70331`** | — | — | **PASS `≥0.75`** |
| `yolo11n_seed42` | YOLO11n | `42` | `MISSING` | — | — | — | — | — | — | — | — | `NOT_RUN` |
| `yolo11n_seed123` | YOLO11n | `123` | `f3381f9b42a550f5` | `0.76074` | `0.69586` | `0.76883` | `0.44447` | `0.84697` | `0.69069` | `22.902` | `8.747` | `VERIFIED_MEASURED` |
| `yolo11n_seed456` | YOLO11n | `456` | `0b96d6fc7aaad682` | `0.75581` | `0.69803` | `0.76829` | `0.44173` | `0.83979` | `0.69679` | `23.933` | `8.472` | `VERIFIED_MEASURED` |
| **YOLO11n (Mean ± SD, n=2)** | **YOLO11n** | **2/3 seeds** | — | — | — | **`0.76856 ± 0.00038`** | **`0.44310 ± 0.00194`** | **`0.84338`** | **`0.69374`** | — | — | **PARTIAL (thiếu seed 42)** |
| `yolov8s`, `yolo11s`, `rtdetr-l` | 3 kiến trúc | `42,123,456` | `MISSING` | — | — | — | — | — | — | — | — | `NOT_RUN` (9 runs) |
| **Baseline B1** (HSV/YCbCr static) | Rule-based | N/A | `input_sha=4c13d5a0...` | `0.01244` | `0.16660` | N/A (`F1=0.02314`) | N/A | `P=0.00779 / R=0.15484` | `P=0.02126 / R=0.17591` | N/A | `29.115` (`34.35 ms`) | `MEASURED` (`FPR neg = 974/1002 = 97.21%`) |
| **Baseline B2** (MobileNetV3-Small) | Classification | N/A | `MISSING` | — | — | N/A (Cls) | N/A (Cls) | — | — | — | — | `BLOCKED_MISSING_CHECKPOINT` |

### 3.3. Export & Numerical Parity (`run_id=week6_closure_20261208_r1`, M0 `f3631798...`, `imgsz=640`, `48` khung hình thực tế)

*Nguồn: `deliverables/week6/week6_export_parity_receipt_20261208.json` (`parity_input_tensor_sha256: 7a83a3ab97eb22f1...`, chạy runtime từ offline wheelhouse `D:\FIREWATCH_WHEELHOUSE` cô lập trong scratch, không chạm `.venv`).*

| Backend | Precision / Shape | Artifact SHA-256 (prefix) | Frames Matched | Detections Matched | Min IoU | Max Conf Delta | Coord Max Abs Diff | Score Max Abs Diff | Exit Code | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **ONNX Runtime CPU (`1.20.1`)** | FP32, static `[1,3,640,640]`, opset 17 | `7866f0f6ea2c5c91` (`12.25 MB`) | **`48 / 48`** | **`42 / 42`** | `0.999997` | `1.85e-06` | `0.002350` | `5.66e-06` | `0` | **`PARITY_VERIFIED`** |
| **OpenVINO CPU (`2024.6.0`)** | FP32 IR, static `[1,3,640,640]` | xml `b8de997a...` / bin `dda61314...` | **`48 / 48`** | **`42 / 42`** | `0.999997` | `9.54e-07` | `0.004578` | `8.73e-06` | `0` | **`PARITY_VERIFIED`** |
| **ONNX Runtime CUDA EP** | FP16/FP32 | — | — | — | — | — | — | — | `3` | **`BLOCKED_ENVIRONMENT`** *(chỉ có `CPUExecutionProvider`)* |
| **OpenVINO GPU** | FP16/FP32 | — | — | — | — | — | — | — | `3` | **`BLOCKED_ENVIRONMENT`** *(`available_devices=['CPU']`)* |
| **TensorRT FP16** | FP16 | — | — | — | — | — | — | — | `3` | **`BLOCKED_ENVIRONMENT`** *(không có `tensorrt`/`trtexec`/`nvcc`)* |

### 3.4. Benchmark 1 / 2 / 4 Luồng tại `imgsz=640`, `batch=1` (`2` repeats × `5s`, `dropped_frames=0`)

*Nguồn: `deliverables/week6/week6_runtime_benchmark_receipt_20261208.json` — **LƯU Ý PHẠM VI:** Đây là benchmark `LOCAL_AVI_FILE_PLAYBACK` (4 file `.avi` thực có SHA-256) và `SYNTHETIC_TENSOR` (`model_only`), **KHÔNG PHẢI** bằng chứng camera RTSP vật lý.*

| Backend | Mode | Streams | Total FPS (Rep1 / Rep2) | Slowest Stream FPS (Rep1 / Rep2) | p50 Latency (ms) | p95 Latency (ms) | RSS (MiB) | Peak VRAM (MiB) | Đánh giá ngưỡng MT5 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| `pytorch_cuda_fp16` | `model_only` | `1` | `20.75 / 24.98` | `20.75 / 24.98` | `46.64 / 39.37` | `58.50 / 46.47` | `1648.2` | `17.64` | ≥15 FPS (1-cam) |
| `pytorch_cuda_fp16` | `file_end_to_end` | `1` | `18.57 / 18.87` | `18.57 / 18.87` | `51.12 / 52.63` | `68.04 / 62.40` | `1658.9` | `17.64` | ≥15 FPS (1-cam) |
| `pytorch_cuda_fp16` | `file_end_to_end` | `2` | `16.68 / 19.20` | `8.34 / 9.60` | `58.93 / 51.89` | `75.59 / 59.44` | `1664.0` | `17.64` | <15 FPS/luồng (tuần tự `b=1`) |
| `pytorch_cuda_fp16` | `file_end_to_end` | `4` | `17.92 / 17.67` | **`4.48 / 4.42`** | `54.38 / 53.56` | `68.75 / 71.01` | `1677.2` | `17.64` | **CHƯA ĐẠT `≥15/luồng`** ở `batch=1` tuần tự (cần CUDA micro-batching V2.3 / TensorRT) |
| `pytorch_cpu_fp32` | `model_only` | `1` | `7.10 / 7.22` | `7.10 / 7.22` | `137.54 / 136.88` | `167.19 / 154.75` | `1695.4` | N/A | ≥5 FPS CPU (1-cam) |
| `pytorch_cpu_fp32` | `file_end_to_end` | `1` | `6.64 / 6.52` | `6.64 / 6.52` | `148.98 / 149.22` | `167.66 / 193.02` | `1700.2` | N/A | ≥5 FPS CPU (1-cam) |
| `onnxruntime_cpu_fp32` | `model_only` | `1` | `13.52 / 13.23` | `13.52 / 13.23` | `72.05 / 73.34` | `82.48 / 87.97` | `1695.7` | N/A | **PASS `≥5 FPS CPU`** (1.88× PyTorch CPU) |
| `onnxruntime_cpu_fp32` | `file_end_to_end` | `1` | `11.10 / 10.77` | `11.10 / 10.77` | `87.10 / 87.87` | `104.33 / 121.99` | `1700.5` | N/A | **PASS `≥5 FPS CPU`** |
| `onnxruntime_cpu_fp32` | `file_end_to_end` | `2` | `11.60 / 11.18` | `5.80 / 5.59` | `85.22 / 89.01` | `98.35 / 102.80` | `1700.7` | N/A | **PASS `≥5 FPS/luồng CPU`** |
| `onnxruntime_cpu_fp32` | `file_end_to_end` | `4` | `11.19 / 10.65` | `2.80 / 2.66` | `87.78 / 91.78` | `102.57 / 109.97` | `1705.6` | N/A | Tổng `10.65–11.19 FPS` (`2.66–2.80/luồng`) |
| `openvino_cpu_fp32` | `model_only` | `1` | `16.94 / 17.47` | `16.94 / 17.47` | `56.36 / 56.02` | `77.31 / 72.69` | `1703.8` | N/A | **PASS `≥5 FPS CPU`** (2.40× PyTorch CPU) |
| `openvino_cpu_fp32` | `file_end_to_end` | `1` | `14.28 / 12.56` | `14.28 / 12.56` | `67.80 / 77.39` | `86.26 / 93.10` | `1709.0` | N/A | **PASS `≥5 FPS CPU`** |
| `openvino_cpu_fp32` | `file_end_to_end` | `2` | `12.89 / 13.88` | `6.45 / 6.94` | `76.92 / 67.38` | `92.05 / 95.98` | `1709.1` | N/A | **PASS `≥5 FPS/luồng CPU`** |
| `openvino_cpu_fp32` | `file_end_to_end` | `4` | `13.53 / 13.74` | `3.38 / 3.43` | `72.93 / 69.89` | `90.00 / 95.54` | `1715.2` | N/A | Tổng `13.53–13.74 FPS` (`3.38–3.43/luồng`) |

### 3.5. Kết Quả Full Regression trên Clean Commit SHA (`ed2acb5f14935511f0f4db0a6da7caf0979d067b`)

*Nguồn: `deliverables/week6/week6_full_regression_receipt_20261208.json` (`working_tree_clean_before_run: true`).*

| Suite | Lệnh | Exit Code | Passed | Failed | Skipped | Deselected | Errors | Elapsed | Raw Log SHA-256 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Week 6 & Core Targeted (10 files)** | `python -B -m pytest -ra -q tests/test_week6_gate_fail_closed.py tests/test_week6_failure_catalog_validator.py tests/test_week6_event_metrics.py tests/test_week6_ablation_execution_guard.py tests/test_week6_manifest_hash_parity.py tests/test_week6_infrastructure.py tests/test_temporal_verifier_bytetrack.py tests/test_camera_tracker_isolation.py tests/test_week7_camera.py tests/test_week7_database.py` | **`0`** | **`110`** | **`0`** | `0` | `0` | `0` | `34.54s` | `055ea3da...` |
| **Broad Full Suite (`tests`, `week4_recovery_toolkit/tests`, `studio_catalog_fix`)** | `python -B -m pytest -v -ra --tb=short -m "not hardware and not external_service and not stability"` | **`1`** | **`1.030`** | **`11`** | `5` | `4` | `0` | `288.41s` | `c55e9237...` |

**Phân tích trung thực 11 lỗi còn lại (`11/11` trong `tests/test_validation_gate.py`):**
Toàn bộ 11 lỗi thuộc nhóm kiểm thử bảo mật SEC-F1 kiểm tra tấn công race symlink (`WinError 1314` thiếu đặc quyền tạo symlink trên Windows không chạy Administrator/Developer Mode) và đổi tên thư mục khi file đang mở handle (`WinError 5` khóa handle cấp hệ điều hành Windows). Các test này được thiết kế chủ đích `"never fakes PASS on Windows"` và **phải được kiểm chứng trên Linux CI (`ubuntu-latest`)**; không làm yếu hay bỏ qua test.

**Các lỗi thực tế đã phát hiện và sửa sạch trong quá trình chạy Regression:**
1. `src/config.py` (`de755fcc`): Bổ sung fallback an toàn khi thiếu gói tùy chọn `python-dotenv` trong `.venv` (trước đó làm crash toàn bộ `conftest.py`).
2. `src/detector.py` (`3012dee6`): Bổ sung fallback khóa an toàn trong `acquire_inference_slot`/`release_inference_slot` cho đối tượng stub/legacy khởi tạo qua `__new__`.
3. `tests/test_telegram_reconnect.py` & `tests/test_week7_telegram_management.py` (`3012dee6`): Đồng bộ `pytest.importorskip("fastapi")` giống `test_week7_api.py` và `test_week7_security.py` để tránh lỗi collection khi môi trường không cài `fastapi`.
4. `src/camera_manager.py` (`ed2acb5f`): Sửa lỗi rò rỉ handle `VideoCapture` không gọi `cap.release()` khi `isOpened() == False` và loại bỏ backend Windows-only (`CAP_MSMF`, `CAP_DSHOW`) khỏi nhánh POSIX (trước đó khiến `test_webcam_capture_regression.py` làm sập toàn phiên pytest với `PosixPath`).

---

## 4. Danh Sách Lệnh Tái Lập (Reproducible Commands)

```powershell
# 1. Kiểm tra Scientific Gate (read-only sang thư mục riêng)
python -B scripts/validate_week6_gate.py --output-dir <scratch_gate_dir>

# 2. Kiểm định tính toàn vẹn Failure Catalog (60 ứng viên M0, chống tự duyệt)
python -B scripts/week6/validate_failure_catalog.py --output-json deliverables/week6/failure_catalog_validation_20261208.json

# 3. Đánh giá chuẩn hóa MT2 (5 YOLO checkpoints + Baseline B1 trên D-Fire test)
python -B scripts/week6/eval_mt2_standardized.py --run-id week6_mt2_test_eval_20261208_r1 --split test --batch 32 --b1-max-images 2153 --project-dir <scratch_dir> --output-json deliverables/week6/mt2_standardized_eval_20261208.json

# 4. Export ONNX/OpenVINO mới + Parity 48 khung + Benchmark 1/2/4 camera (imgsz=640)
python -B scripts/week6/run_export_parity_and_bench.py --run-id week6_closure_20261208_r1 --work-dir runs/benchmarks/week6_closure_20261208_r1 --export-receipt deliverables/week6/week6_export_parity_receipt_20261208.json --bench-receipt deliverables/week6/week6_runtime_benchmark_receipt_20261208.json --imgsz 640 --duration 5.0 --repeats 2

# 5. Huấn luyện bổ sung các kiến trúc MT2 còn thiếu (cần phê duyệt GPU compute)
python scripts/train_benchmarks.py --models yolo11n --seeds 42 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
python scripts/train_benchmarks.py --models yolov8s yolo11s rtdetr-l --seeds 42 123 456 --data data_dfire.yaml --epochs 50 --imgsz 640 --batch 16
python baselines/train_b2.py --epochs 15 --batch 32; python baselines/evaluate_b2.py
```

---

## 5. Danh Sách Công Việc Bắt Buộc Con Người Thực Hiện (`HUMAN_REQUIRED` — 10 Hạng Mục)

1. **Khóa nguồn `.avi` gốc & căn chỉnh timeline cho `POS_07` (`+6.400s`), `POS_08` (`~15.094s`), `POS_17`, `POS_18`** trên worksheet đối soát dương tính.
2. **Hai người đánh giá độc lập chấm mù & ký đồng thuận ≥ 20 video dương** (bắt buộc đủ **`5/5` sự kiện Val**) với `reviewer_id` thực và timestamp có múi giờ.
3. **Duyệt và cung cấp đủ ≥ 5.0 giờ (`≥ 18.000s`) video âm tính sạch**: loại bỏ `VN_NEG_10`/`VN_NEG_48` (cụt stream) và `3.446h` video nhiễm train, chạy decode FFmpeg xác nhận EOF (`DECODE_EOF_VERIFIED`), ký xác nhận không có cháy/khói.
4. **Cross-review độc lập ≥ 10% khung hình Việt Nam (`≥ 312` ảnh có Reviewer ID)** và xử lý trùng byte `VN_POS_50 = VN_POS_51` + cụm rò rỉ cảnh `SCENE_0cb59466783f80a1`.
5. **Chạy lại `scripts/validate_week6_gate.py` sau các bước 1–4** để đạt `phase_3_eligible = true` (tuyệt đối chỉ chạy MT3 & Week 6 Ablation + khóa Operating Point `OFFICIAL` trên Val **sau khi** Gate mở).
6. **Xác minh & ký duyệt tối thiểu `50 / 60` lỗi** trong `runs/week6_m0_error_catalog_20261206_ebf22804/human_review_manifest.csv` bởi 2 reviewer độc lập, rồi xác thực lại bằng `scripts/week6/validate_failure_catalog.py`.
7. **Phê duyệt ngân sách thời gian GPU để huấn luyện bổ sung MT2 (`yolo11n_seed42`, `yolov8s`, `yolo11s`, `rtdetr-l` × 3 seed + `Baseline B2`)** và **huấn luyện lại MT4 (3 chiến lược × 3 seed + Independent Test)** trên tập VN đã làm sạch.
8. **Cấp môi trường NVIDIA TensorRT (`tensorrt`, `trtexec`, `nvcc`) và `onnxruntime-gpu`** (hoặc xác nhận giới hạn môi trường trong báo cáo) để hoàn tất Export/Parity GPU FP16.
9. **Thực hiện đo MT5 trên camera RTSP vật lý (≥ 4 luồng)** và **thu nhận `TELEGRAM_RECEIPT.json` đo thực tế thời gian nhận ảnh trên điện thoại (`≤ 5 s`)**.
10. **Review Pull Request hợp nhất có chọn lọc từ `week6/technical-closure-20261208` và `optimization/firewatch-v2` vào `main`** kèm chạy CI Linux (`ubuntu-latest`) để xác nhận `11/11` test SEC-F1 symlink/open-handle PASS trên POSIX.
