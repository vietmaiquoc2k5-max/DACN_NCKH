# FIREWATCH — WEEK 6 REMAINING BLOCKERS & REPRODUCIBILITY HANDOFF

- **Run ID:** `week6_closure_20261205_ebf22804`
- **Date:** `2026-12-05`
- **Repository:** `D:\DACN_NCKH`
- **Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123`
- **Overall Week 6 Verdict:**
  - **Engineering / Verification / Audit Infrastructure:** **`PARTIAL (Strong Engineering Readiness)`**
  - **Scientific Acceptance (Nghiệm thu khoa học Tuần 6 — Mốc kiểm tra 2):** **`BLOCKED`**

---

## 1. Phân loại Blockers Theo Mức Ưu Tiên

Tài liệu này liệt kê **tất cả** các blocker còn lại cần người dùng / nhóm nghiên cứu / quản trị môi trường xử lý để mở khóa hoàn toàn nghiệm thu khoa học Tuần 6. Tuyệt đối không có hạng mục nào bị làm mờ hay chuyển thành `PASS` giả tạo.

---

### P0 — Scientific, Ground Truth & Human-in-the-Loop Blockers (Chặn trực tiếp Phase 3 & Nghiệm thu Khoa học)

| ID | Blocker | Current Verified State | Target Required by Proposal / Protocol | Owner | Exact Unblock Action |
|---|---|---|---|---|---|
| **P0-1** | **Validation Positive Event GT Cross-Verification** | **`0 / 5` agreed** (`VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_08_SMOKE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE` đều `PENDING_REVIEW`; toàn tập `24/35` pending) | **`5 / 5` Validation positive events** cross-verified độc lập bởi `annotator_02` | Human Annotator 2 (Blind) | Dùng `gt_studio` / `runs/audits/week6/validation_gt_review_worksheet.csv` để `annotator_02` gán mốc onset/offset độc lập (không xem mốc `annotator_01`), sau đó đối chiếu đồng thuận. |
| **P0-2** | **Validation Negative Video Content Review** | **`0 / 13` verified** (`13 PENDING_HUMAN_REVIEW`; `VN_NEG_48` bị loại vĩnh viễn do `FAIL_TRUNCATED_STREAM`) | **`12 / 12` Cohort 12** được con người xem đầy đủ & xác nhận không có cháy/khói thật | Human Reviewer | Hoàn tất xác nhận nội dung cho 12 video (`VN_NEG_03`, `VN_NEG_42..47`, `VN_NEG_49..53`) trong `runs/audits/week6/validation_negative_review_manifest.csv` với bằng chứng full-view attestation; giữ nguyên loại trừ `VN_NEG_48`. |
| **P0-3** | **Validation FAR Exposure Shortfall (`>= 5.0 h`)** | **`0.0 / 5.0 h`** (`0 / 18,000 s`). Tổng thời lượng Cohort 12 giải mã hợp lệ tối đa chỉ là **`5,046.96 s` (~1.4019 h)** | **`>= 5.0 h` (`>= 18,000 s`)** video âm tính hợp lệ, đã kiểm duyệt, không trùng nguồn/SHA với tập Test | Mai Quốc Việt (Data Lead) | Thu thập và kiểm duyệt bổ sung tối thiểu **`~12,953 s` (~3.60 giờ)** video không cháy có cảnh nhiễu thực tế (đèn xe, hoàng hôn, hơi nước, tia hàn, phản chiếu), làm mờ mặt/biển số nếu công bố, khóa SHA-256 + EOF verification. |
| **P0-4** | **Failure Catalog Human Review & Provenance Closure (`>= 50` cases)** | **`0 / 60` human-verified** (`60 PENDING_REVIEW`, `60 UNASSIGNED`, `meets_minimum_50_quota = false`); **60/60 xung đột checkpoint** (`M0 f3631798...` vs `Strategy C 356a288f...`); **0 FN cases**; **40/60 thuộc train / 19 test / 1 val** | **`>= 50` lỗi (gồm cả FP & FN)** được con người gắn taxonomy & ký tên, **khớp đúng 1 checkpoint chính thức**, tập trung trên tập đánh giá hợp lệ (không lẫn train/rò rỉ) | Mai Quốc Việt / Lê Minh Thiên | (1) Khóa 1 checkpoint chính thức cho Failure Catalog; (2) Sau khi mở Validation Gate, trích xuất bổ sung FN từ positive videos + FP trên Validation/Test hợp lệ; (3) Con người gắn nhãn taxonomy 12 nhóm và ký tên tối thiểu 50 case thật (không dùng auto-label). |
| **P0-5** | **Day/Night Metadata cho Ablation** | Chưa có trường `day`/`night` đã kiểm duyệt cho từng video Validation | Đầy đủ metadata `day`/`night` được con người xác nhận cho Cohort Validation | Mai Quốc Việt | Bổ sung bảng metadata chiếu sáng (`day` / `night`) đã kiểm duyệt người và ràng buộc SHA-256 vào pipeline ablation trước khi chạy Phase 3. |
| **P0-6** | **Dataset Integrity: D-Fire Overlap & Handoff Mismatches** | Tồn tại ghi nhận lịch sử **2,547 ảnh trùng SHA giữa D-Fire Train–Val** và **26 sai lệch SHA trong handoff manifest** | Tập Train/Val/Test sạch tuyệt đối, 0 rò rỉ nhóm/SHA, 100% checksum khớp | Lê Minh Thiên & Mai Quốc Việt | Thực hiện kiểm toán và dọn sạch tập tách theo nhóm/SHA (tạo version manifest mới, không ghi đè lịch sử kiểm toán cũ) trước khi huấn luyện/đánh giá lại MT2/MT4. |
| **P0-7** | **MT2 (≥4 Detectors + B1/B2) & MT4 (Domain Adaptation Thresholds)** | Mới có trọng tâm YOLOv8n (`best.pt`, `M0`, `Strategy C`); chưa hoàn tất đối chứng đầy đủ ≥4 mô hình (`YOLOv8n/s`, `YOLO11n/s`, `RT-DETR-R18`) × 3 seed + kiểm chứng lại ngưỡng MT4 (`+>=5 mAP VN`, giảm `<=2 mAP D-Fire`) trên bộ dữ liệu sạch | Đủ ≥4 mô hình + B1/B2, 3 seed (mean ± std), đạt chỉ tiêu MT2/MT4 hoặc báo cáo trung thực | Lê Minh Thiên (Chủ nhiệm) | Phối hợp với Chủ nhiệm hoàn tất huấn luyện & kiểm định chéo MT2/MT4 trên tập không rò rỉ. |
| **P0-8** | **Khóa Operating Point & Chạy Phase 3 Scientific Ablation** | `OP = PROVISIONAL / UNLOCKED`; 9/9 cấu hình ablation mới ở mức `DRY_RUN` | `Validation Gate = PASS` -> chạy toàn bộ 5 trục ablation trên Val -> khóa `OP = OFFICIAL/LOCKED` -> đánh giá cuối 1 lần trên Test | Toàn nhóm | Sau khi giải quyết P0-1..P0-5, chạy `scripts/validate_week6_gate.py` xác nhận `phase_3_eligible=true`, sau đó chạy scientific ablation. |

---

### P1 — Environment, Deployment Backend & QA Infrastructure Blockers

| ID | Blocker | Current Verified State | Impact | Exact Unblock Action |
|---|---|---|---|---|
| **P1-1** | **TensorRT SDK / `tensorrt` Python wheel / `trtexec` / `nvcc`** | `tensorrt` absent, `where trtexec` exit `1`, `where nvcc` exit `1` | Không thể export, kiểm chứng parity, hoặc benchmark **TensorRT FP16** theo đề cương | Cài CUDA Toolkit (`nvcc`) tương thích CUDA 12.1 + NVIDIA TensorRT SDK (`trtexec` + wheel `tensorrt` cho Python 3.10) trên máy GPU RTX 4050. |
| **P1-2** | **ONNX Runtime CUDA EP & OpenVINO GPU Plugin** | Main `.venv` chưa cài `onnx`/`onnxruntime`/`openvino`; bản vendored chỉ có `['AzureExecutionProvider', 'CPUExecutionProvider']` và OpenVINO `['CPU']` (`ort_gpu` & `openvino_gpu` trả exit `3` fail-closed) | Không thể đo **ORT CUDA EP** và **OpenVINO GPU**; đồng thời main `.venv` thiếu gói export trực tiếp | Cài `onnx`, `onnxruntime-gpu` (tương thích CUDA 12.1 + cuDNN 9), `openvino` vào `.venv` chuẩn (hoặc venv export riêng có pin version). |
| **P1-3** | **CPU 4-Stream Target (`>= 5 FPS/stream`) với Native Export** | Đo live đợt này: ORT CPU B4 = `3.54–3.55 FPS/stream`, OpenVINO CPU B4 (8T/1S) = `4.01–4.27 FPS/stream` (đều < 5 FPS/stream; ghi nhận lịch sử OpenVINO B1 multi-request 12T/4S từng đạt `5.62 FPS/stream`) | Cần xác nhận cấu hình tái lập chuẩn OpenVINO multi-request (4 async infer requests, 12T) và đo ổn định nhiều lượt để chứng minh đạt `>= 5 FPS/stream` trên CPU | Bổ sung cờ chạy multi-request chuẩn hóa vào script benchmark xuất khẩu và tái đo trên 4 luồng với cùng protocol `12s+ / repeats >= 3`. |
| **P1-4** | **RTSP Streaming Benchmark (`MediaMTX` + `FFmpeg` + 4 luồng RTSP)** | `where mediamtx` exit `1`, `where ffmpeg` exit `1`, `where ffprobe` exit `1` | **RTSP End-to-End 4-stream benchmark đang `NOT_RUN / BLOCKED_ENVIRONMENT`**; mọi số đo hiện tại mới là `file_pipeline` (local AVI) | Cài `mediamtx` và `ffmpeg`/`ffprobe` vào PATH; dựng 4 luồng RTSP cục bộ (có mạng loopback) và chạy benchmark end-to-end đo FPS, latency, queue/drop, reconnect. |
| **P1-5** | **Isolated QA Host cho Full Test Suite (`651` tests)** | Sandbox chặn: (a) `git clone` MSYS2 IPC (`test_fix4_evidence_gates.py:31`), (b) loopback socket `WinError 10013` (`test_gt_studio_video.py:74`), (c) thiếu `ffmpeg`/`ffprobe` (`test_gt_studio_video.py:52`), (d) chưa chạy 20 test OpenSSH (`tests/test_week6_cohort.py`) | Không thể tuyên bố **Full Suite PASS (`651/651`)** | Chạy toàn bộ `pytest tests/` trên QA host Windows có `git` (MSYS2 không bị chặn), loopback socket, `ffmpeg`/`ffprobe`, và môi trường OpenSSH được cấp phép. |
| **P1-6** | **Hardware Metadata Mismatch trong `week6_protocol.yaml`** | File protocol ghi `Intel64 Family 6 Model 141`, máy hiện tại là `AMD Ryzen 5 7535HS` + `RTX 4050 Laptop GPU` | Có thể gây lệch truy xuất phần cứng khi kiểm toán lại | Ghi chú rõ cấu hình máy thực tế trong mọi run manifest mới; cập nhật bản protocol `v2` (không ghi đè lịch sử cũ) nếu đổi máy chính thức. |

---

### P2 — Git Hygiene & Repository Synchronization Blockers (Yêu cầu Người Dùng Quyết Định)

| ID | Blocker | Current Verified State | Risk | Recommended User Action |
|---|---|---|---|---|
| **P2-1** | **File rác bị staged nhầm: `"witch fix-4"`** | Đang nằm ở trạng thái `A` (staged) trong Git index; nội dung là trang help của trình `less` | Nếu commit nguyên index hiện tại sẽ đẩy file rác vào lịch sử Git | Người dùng kiểm tra và gỡ khỏi index (`git reset HEAD "witch fix-4"`) rồi xóa khỏi working tree sau khi xác nhận không cần dùng. |
| **P2-2** | **Nhánh `fix-4` không tồn tại trên remote `origin`** | `git ls-remote --heads origin` chỉ có `main`, `publish/week6-hardening`, `release/week6-engineering-selective`, `week8/*`; ref `origin/fix-4` cục bộ đã stale (`ahead 7, behind 1`) | Rủi ro xung đột/mất đồng bộ khi push hoặc tạo PR | Người dùng xác định chiến lược nhánh chính thức (chọn lọc commit từ `fix-4` sang nhánh release mới hoặc `git fetch --prune` và quyết định nhánh đích). |
| **P2-3** | **39 file staged + 3 file unstaged tồn đọng chưa được rà soát commit** | 39 file staged (gồm scripts/reports Tuần 6 + `"witch fix-4"`) và 3 file unstaged (`src/camera_manager.py`, `src/detector.py`, `tests/test_camera_tracker_isolation.py` — bản vá `cancel_event` camera `9->4`) | Trộn lẫn code fix, artifact báo cáo và file nháp trong 1 lần commit | Rà soát từng nhóm file (tách commit code `cancel_event`, commit scripts/tests Tuần 6, và commit báo cáo kiểm toán sau khi loại bỏ `"witch fix-4"`). |

---

## 2. Hướng dẫn Tái lập Đầy đủ (Reproducibility Runbook)

Toàn bộ kết quả trong báo cáo đợt `week6_closure_20261205_ebf22804` có thể tái lập trên Windows PowerShell từ thư mục `D:\DACN_NCKH` (lưu ý đặt biến môi trường `YOLO_CONFIG_DIR`, `YOLO_AUTOINSTALL=false`, `OPENVINO_TELEMETRY_OPTOUT=1` nếu chạy trong môi trường hạn chế quyền ghi `AppData`):

```powershell
# 1. Live Validation Gate Recheck
.\.venv\Scripts\python.exe scripts/validate_week6_gate.py --output-dir runs/week6_closure_20261205_ebf22804/p0_gate_recheck

# 2. PyTorch B1 Model-Only & File Pipeline Benchmark (CPU + CUDA, 1 & 4 streams)
.\.venv\Scripts\python.exe scripts/benchmark_week6_runtime.py --seconds 12 --repeats 2 --warmup 12 --devices cpu cuda:0 --streams 1 4 --torch-threads 4 --output-dir runs/week6_closure_20261205_ebf22804/p2_benchmark/pytorch_runtime

# 3. PyTorch CUDA FP16 B4 Batched 4-Stream Benchmark
.\.venv\Scripts\python.exe scripts/benchmark_week6_recovery.py --smoke --devices cuda:0 --streams 4 --seconds 12 --repeats 2 --warmup 12 --output-dir runs/week6_closure_20261205_ebf22804/p2_benchmark/pytorch_cuda_b4

# 4. Exported Native Backends Benchmark (ORT CPU, OpenVINO CPU; GPU probes fail-closed exit 3)
$env:PYTHONPATH = "D:\DACN_NCKH\runs\benchmarks\week6_sprint\sprint_20261129_cbb0ad36\blocker_unlock_20261129_cbb0ad36\export_deps"
.\.venv\Scripts\python.exe scripts/week6/benchmark_exported_runtime.py --backend ort_cpu --threads 8 --seconds 12 --model-seconds 3 --repeats 2 --warmup 12 --output-dir runs/week6_closure_20261205_ebf22804/p2_benchmark/ort_cpu
.\.venv\Scripts\python.exe scripts/week6/benchmark_exported_runtime.py --backend openvino_cpu --threads 8 --seconds 12 --model-seconds 3 --repeats 2 --warmup 12 --output-dir runs/week6_closure_20261205_ebf22804/p2_benchmark/openvino_cpu

# 5. Ablation Dry-Run & Synthetic Event Ablation
.\.venv\Scripts\python.exe scripts/run_week6_ablation.py --dry-run --output-dir runs/week6_closure_20261205_ebf22804/p4_ablation_dry_run --data-yaml data_vn.yaml
.\.venv\Scripts\python.exe scripts/week6/synthetic_event_ablation.py --output runs/week6_closure_20261205_ebf22804/p4_synthetic_event_ablation.json

# 6. Targeted Regression Tests (17 files -> 211 passed, 37 subtests passed, Exit 0)
.\.venv\Scripts\python.exe -m pytest -v tests/test_week6_ablation_execution_guard.py tests/test_week6_event_metrics.py tests/test_week6_infrastructure.py tests/test_week6_model_inputs.py tests/test_week6_phase2.py tests/test_week6_recovery_readiness.py tests/test_week6_validation_verification.py tests/test_camera_tracker_isolation.py tests/test_temporal_features.py tests/test_temporal_verifier_bytetrack.py tests/test_domain_adaptation.py tests/test_gt_studio_annotations.py tests/test_validation_gate.py tests/test_scientific_validation_integrity.py
.\.venv\Scripts\python.exe -m pytest -v tests/test_bytetrack_adapter.py tests/test_dynamic_camera_selection.py tests/test_dashboard_system.py
```

---

## 3. Khuyến nghị Hành động Tiếp theo (Ưu tiên Ngắn hạn)

1. **Ưu tiên số 1 (Dữ liệu & Con người):** Hoàn tất **P0-1** (`5/5` Val positive GT blind review) và **P0-2** (`12/12` Cohort 12 negative human review) ngay trong khi thu thập bổ sung **~3.60 giờ** video âm tính sạch (**P0-3**).
2. **Ưu tiên số 2 (Failure Catalog):** Thống nhất checkpoint chính thức và hoàn tất gắn nhãn người **≥50 trường hợp lỗi** gồm cả FP & FN (**P0-4**).
3. **Ưu tiên số 3 (Môi trường Triển khai & QA):** Cài `onnxruntime-gpu`, `openvino`, `TensorRT`, `ffmpeg`/`ffprobe`, `mediamtx` trên máy GPU/QA host để hoàn tất **TensorRT FP16**, **ORT CUDA**, **4-stream RTSP benchmark**, và **Full Suite `651` tests** (**P1-1..P1-5**).
4. **Ưu tiên số 4 (Git Hygiene):** Gỡ staged file `"witch fix-4"` và rà soát đồng bộ nhánh `fix-4` trước khi commit/push (**P2-1..P2-3**).
