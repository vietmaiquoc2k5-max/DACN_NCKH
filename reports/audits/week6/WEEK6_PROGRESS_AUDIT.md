# FIREWATCH — KIỂM TOÁN TIẾN ĐỘ & MA TRẬN NGHIỆM THU TUẦN 6 (WEEK6_PROGRESS_AUDIT)

- **Ngày kiểm toán:** 05/12/2026 (UTC+7)
- **RUN ID phiên kiểm toán:** `week6_closure_20261205_ebf22804`
- **Thư mục bằng chứng raw:** `runs/week6_closure_20261205_ebf22804/`
- **Quy chuẩn nghiệm thu:** [DeCuong_NCKH_PhatHienChay_Camera.docx](../../../DeCuong_NCKH_PhatHienChay_Camera.docx) (Mục tiêu MT1–MT5, Quy trình 6 bước, Mốc kiểm tra 2 — Tuần 6)
- **Kết luận tổng thể Tuần 6:** **`PARTIAL — SCIENTIFIC_ACCEPTANCE_BLOCKED`** (Hạ tầng kỹ thuật, export/parity CPU, benchmark file cục bộ và test hồi quy tập trung đã xác minh; nghiệm thu khoa học bị chặn cứng do Validation Gate `BLOCKED`, `phase_3_eligible=false`, `0/50` lỗi có xác nhận con người và `TensorRT/ORT-CUDA/OpenVINO-GPU/RTSP` bị chặn môi trường).

---

## 1. XÁC MINH GIT SNAPSHOT (P0 — FIRST ACTION)

| Hạng mục | Giá trị đo thực tế (05/12/2026) |
| :--- | :--- |
| Thư mục làm việc (`pwd`) | `D:\DACN_NCKH` |
| Nhánh hiện tại | `fix-4` |
| HEAD Commit SHA | `ebf228043e1b7049821c0fbbd5acc35f032df123` (`feat(week6): add cohort preflight, event metrics, and model input checks`) |
| Remote URL (`origin`) | `https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git` |
| Các nhánh thực tế trên remote (`git ls-remote --heads origin`) | `main` (`5b0034ae`), `publish/week6-hardening` (`7d6cb0ac`), `release/week6-engineering-selective` (`dd46fc22`), `week8/final-integration` (`4dab524f`), `week8/final-integration-closure` (`be9bab14`), `week8/rc-7d6cb0ac` (`53bf2002`). **Lưu ý: `refs/heads/fix-4` KHÔNG tồn tại trên remote `origin`!** |
| Cache tracking local (`git status --short --branch`) | `## fix-4...origin/fix-4 [ahead 7, behind 1]` (tracking ref local đã cũ so với remote) |
| Merge-base `fix-4` vs `origin/fix-4` | `0275afeb5456428fe88ea9ca71021404f7ad8a67` |
| Merge-base `fix-4` vs `main` | `0c13477dd77dde56effeb9b706cdbcedf2549008` |
| Staged changes (index trước phiên) | **39 tệp** (gồm các báo cáo trong `reports/audits/week6/`, `scripts/benchmark_week6_runtime.py`, `scripts/run_week6_ablation.py`, `scripts/week6/*`, `src/week6_ablation_io.py`, `src/week6_event_metrics.py`, các test Tuần 6 và 1 tệp lỗi thao tác pager `"witch fix-4"` chứa text hướng dẫn `less`) |
| Unstaged modifications (working tree trước phiên) | **3 tệp**: `src/camera_manager.py`, `src/detector.py`, `tests/test_camera_tracker_isolation.py` (bản vá `cancel_event` chống treo shutdown camera 9→4) |
| Untracked trước phiên | `reports/audits/week6/WEEK6_BLOCKER_CLOSURE_REPORT.md`, `reports/audits/week6/WEEK6_FINAL_BLOCKER_TRIAGE.md`, `reports/audits/week8/` |
| Git LFS status | Không có LFS object chờ đẩy; toàn bộ 39 tệp staged đều lưu dưới dạng Git blob thường |
| Cam kết thao tác Git trong phiên | **0 commit, 0 push, 0 merge, 0 rebase, 0 checkout, 0 reset, 0 clean, 0 xóa tệp cũ** |

### Các commit gần nhất liên quan Tuần 6 trên `fix-4`
- `ebf22804` — `feat(week6): add cohort preflight, event metrics, and model input checks`
- `81ba629b` — `Merge branch 'fix-4' of https://github.com/vietmaiquoc2k5-max/DACN_NCKH into fix-4`
- `0275afeb` — `feat(firewatch): publish safe week 6 engineering checkpoint`
- `1589253b` — `feat: add cohort 12 ffmpeg audit reports, benchmarks, and validation tests`
- `cbb0ad36` — `feat: add camera manager, automated test audit reports, and validation documentation`
- `5ba7f4b5` — `refactor: add validation gate auditor and negative video ingestion pipelines for Week 6`

---

## 2. MÔI TRƯỜNG & CHECKPOINT / CONFIG PROVENANCE (ĐO TRỰC TIẾP 05/12/2026)

Nguồn bằng chứng: [p0_environment_and_provenance.json](../../../runs/week6_closure_20261205_ebf22804/p0_environment_and_provenance.json)

- **OS:** `Windows-10-10.0.26300-SP0`
- **CPU:** `AMD64 Family 25 Model 68 Stepping 1, AuthenticAMD` (Ryzen 5 7535HS, 6 physical / 12 logical cores)
- **RAM / Disk:** `15.31 GiB` tổng RAM (`2.95 GiB` khả dụng tại preflight), `194.01 GiB` trống
- **GPU:** `NVIDIA GeForce RTX 4050 Laptop GPU`, Driver `617.42`, VRAM `6141 MiB`, Compute Capability `8.9`
- **Python & Main Venv:** `D:\DACN_NCKH\.venv\Scripts\python.exe` (`3.10.11`), `torch 2.5.1+cu121` (`CUDA 12.1`, `cuda_available=True`), `ultralytics 8.4.190`, `opencv 5.0.0`, `numpy 2.2.6`, `pytest 9.2.0`, `psutil 7.2.2`. *(Main `.venv` KHÔNG cài `onnx`, `onnxruntime`, `openvino`, `tensorrt`)*.
- **Vendored Export Runtime (`runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/blocker_unlock_20261129_cbb0ad36/export_deps`):**
  - `onnx 1.17.0`
  - `onnxruntime 1.20.1` — Providers: `["AzureExecutionProvider", "CPUExecutionProvider"]` *(KHÔNG có `CUDAExecutionProvider`)*
  - `openvino 2024.6.0-17404-4c0f47d2335-releases/2024/6` — Devices: `["CPU"]` *(KHÔNG có thiết bị GPU)*
  - `tensorrt`: **Không cài đặt** (`trtexec`, `nvcc` vắng trên PATH)
- **CLI Tools trên PATH:** `nvidia-smi` (OK), `ssh-keygen` (OK); `ffmpeg`, `ffprobe`, `trtexec`, `nvcc`, `mediamtx`, `docker` **đều vắng trên PATH (exit 1)**.

### Mã băm SHA-256 các tệp nền tảng (đo trực tiếp ngày 05/12/2026)

| Tệp | Kích thước (bytes) | SHA-256 |
| :--- | ---: | :--- |
| `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (Baseline M0) | 6,247,332 | `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` |
| `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/checkpoints/strategy_c_best.pt` (Strategy C) | 6,223,523 | `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df` |
| `best.pt` (Root Dashboard checkpoint) | 6,229,802 | `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` |
| `configs/experiments/week6_protocol.yaml` | 3,370 | `25f1a8386505336a8dfe4b18cd1e950f5133e4e6b890c1d79e3d79a855d273ba` |
| `configs/research/week6_experiment_plan.json` | 3,124 | `31746ff58862ab4028541b5f4ec899f83f1bdbdeb0d789ebbe87acb2d7e081d1` |
| `data/ground_truth/events.jsonl` | 21,097 | `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3` |
| `data/negative_videos_manifest.json` | 119,417 | `5ba1855d624f65339f60fcd741ed2edc874ac5e327529a0d2c99c8460592ef23` |
| `datasets/vn_dataset/split_manifest.csv` | 307,699 | `2e7567b16d0aa378bb700a52fbc18e025440bb8131083422baa908a86f7c5fd4` |
| `handoff/week5/dataset_manifest.json` | 10,925,327 | `b72e210b29724943bf762b1b17bbdf0d06ee077a3630061e58c4b593f07d2864` |
| `runs/audits/week6/error_review_manifest.csv` | 12,672 | `9aaebbe5c92942eedde442628c3955477e0f39a22f588800c572dbe94772bc6b` |

---

## 3. MA TRẬN KIỂM TOÁN CHI TIẾT CÁC ĐẦU VIỆC TUẦN 6

Quy ước trạng thái:
- **IMPLEMENTED:** Có mã nguồn/script thực thi.
- **TESTED:** Đã chạy lệnh thực tế có đầu ra và exit code.
- **VERIFIED:** Đã đối chiếu tái lập byte/SHA/output trong phạm vi kỹ thuật.
- **ACCEPTED:** Đạt trọn vẹn chỉ tiêu nghiệm thu theo đề cương.
- **PASS / PARTIAL / FAIL / BLOCKED / NOT_RUN / NOT VERIFIED:** Kết luận theo phạm vi thực tế.

| REQUIREMENT | IMPLEMENTATION STATUS | TEST STATUS | EVIDENCE STATUS | FILE/PATH | RUN ID | SOURCE COMMIT | CHECKPOINT SHA256 | CONFIG SHA256 | TEST COMMAND | EXIT CODE | BLOCKER | NEXT ACTION |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- | :--- |
| **1A. Ablation: Image size (416/640/960)** | IMPLEMENTED | TESTED (Dry-run & Guard PASS); Scientific **NOT_RUN** | **BLOCKED** (Gate `BLOCKED`) | `scripts/run_week6_ablation.py`, `src/week6_ablation_io.py` | `week6_closure_20261205_ebf22804` | `ebf22804` | `356a288f...` (Strategy C) | `25f1a838...` / `31746ff5...` | `python -B scripts/run_week6_ablation.py --dry-run --output-dir runs/.../p4_ablation_dry_run --data-yaml data_vn.yaml` | `0` (dry-run) | Validation Gate `BLOCKED` (`phase_3_eligible=false`, 0/5 GT consensus, 0/18,000s exposure) | Duyệt Validation Gate, cấp `gate_result` `PASSED` và chạy thực nghiệm khoa học trên `val` |
| **1B. Ablation: Confidence (0.25/0.35/0.50)** | IMPLEMENTED | TESTED (Dry-run & Guard PASS); Scientific **NOT_RUN** | **BLOCKED** | `scripts/run_week6_ablation.py` | `week6_closure_20261205_ebf22804` | `ebf22804` | `356a288f...` | `25f1a838...` / `31746ff5...` | Như mục 1A + `pytest tests/test_week6_ablation_execution_guard.py` | `0` (guard/dry-run) | Validation Gate `BLOCKED` | Chạy sweep Validation sau khi Gate `PASSED`; không đụng Test |
| **1C. Ablation: K & N (2/8, 3/8, 4/10)** | IMPLEMENTED (metric engine + synthetic runner) | TESTED (Synthetic & Unit PASS); Scientific **NOT_RUN** | **BLOCKED** | `src/week6_event_metrics.py`, `scripts/week6/synthetic_event_ablation.py` | `week6_closure_20261205_ebf22804` | `ebf22804` | N/A (synthetic) | `25f1a838...` | `python -B scripts/week6/synthetic_event_ablation.py` + `pytest tests/test_week6_event_metrics.py` | `0` | Validation Gate `BLOCKED`; runner ảnh từ chối trục `k_n`, cần runner sự kiện thật sau Gate | Hoàn thiện consensus 5 sự kiện dương & 18,000s âm, chạy event sweep |
| **1D. Ablation: Day / Night** | PARTIAL (synthetic strata engine; thiếu metadata nhãn ngày/đêm thật) | TESTED (Synthetic PASS); Scientific **NOT_RUN** | **BLOCKED** | `scripts/week6/synthetic_event_ablation.py`, `configs/research/week6_experiment_plan.json` | `week6_closure_20261205_ebf22804` | `ebf22804` | N/A (synthetic) | `31746ff5...` | `python -B scripts/week6/synthetic_event_ablation.py` | `0` (synthetic) | `HUMAN_METADATA_REQUIRED` (chưa có nhãn ngày/đêm được duyệt) + Gate `BLOCKED` | Người duyệt gán nhãn ngày/đêm cho video Validation rồi chạy phân tầng |
| **2A. Export & Parity: ONNX (OPSET 17) + ORT CPU** | IMPLEMENTED | TESTED & **VERIFIED** (CPU B4) | **PASS (CPU)**; GPU **BLOCKED_ENVIRONMENT** | `runs/week6_finalization/.../m0_fp32_b{1,2,4}.onnx`, `runs/week6_closure_20261205_ebf22804/p1_export_parity/` | `week6_closure_20261205_ebf22804` | `ebf22804` | `f3631798...` (M0) | `25f1a838...` | `python -B scratch/p1_run_export_parity.py` | `0` | Main `.venv` thiếu `onnx/ort`; vendored ORT 1.20.1 chỉ có CPU/Azure EP, thiếu CUDA EP | Cài `onnxruntime-gpu` tương thích CUDA 12.1/cuDNN nếu cần ORT GPU |
| **2B. Export & Parity: OpenVINO IR (FP32 B1/B2/B4)** | IMPLEMENTED | TESTED & **VERIFIED** (CPU B1 & B4) | **PASS (CPU)**; GPU **BLOCKED_ENVIRONMENT** | `runs/week6_finalization/.../m0_fp32_b{1,2,4}.{xml,bin}`, `p1_export_parity/` | `week6_closure_20261205_ebf22804` | `ebf22804` | `f3631798...` (M0) | `25f1a838...` | `python -B scratch/p1_run_export_parity.py` | `0` | OpenVINO `Core.available_devices=['CPU']` (không hỗ trợ NVIDIA GPU) | Giữ OpenVINO cho mục tiêu CPU; dùng TensorRT/ORT-CUDA cho NVIDIA GPU |
| **2C. Export & Parity: TensorRT FP16** | PARTIAL (probe có trong `export_and_benchmark_models.py`) | **NOT_RUN** | **BLOCKED_ENVIRONMENT** | `scripts/export_and_benchmark_models.py`, `p1_export_and_parity_report.json` | `week6_closure_20261205_ebf22804` | `ebf22804` | `f3631798...` (M0) | `25f1a838...` | `python -B -c "import tensorrt"` & `where.exe trtexec nvcc` | `1` | Thiếu `tensorrt` Python wheel, `trtexec`, `nvcc`, TensorRT SDK DLLs | Cài TensorRT 10.x Windows SDK + wheel `cp310` tương thích RTX 4050 (SM 8.9), build & parity |
| **3. Preprocessing, NMS, Shape, Class Mapping, Parity** | IMPLEMENTED | TESTED & **VERIFIED** | **PARTIAL** (FP32 ORT/OV **PASS** 96/96; CUDA FP16 57/61 tại IoU≥0.98) | `src/detector.py`, `scripts/benchmark_week6_runtime.py`, `p1_export_and_parity_report.json` | `week6_closure_20261205_ebf22804` | `ebf22804` | `f3631798...` (M0) | `25f1a838...` | `python -B scratch/p1_run_export_parity.py` | `0` | Sai lệch lượng tử hóa FP16 trên 4/61 detection nhỏ so với ngưỡng chặt IoU≥0.98; TensorRT chưa đo | Ghi nhận ngưỡng FP16 riêng; hoàn tất parity TensorRT khi có SDK |
| **4. Failure Cases Catalog (≥50 trường hợp)** | IMPLEMENTED (60 ứng viên FP + validator) | TESTED (Audit & Validator PASS kỹ thuật) | **BLOCKED** (0/60 human verified; 0 FN) | `runs/audits/week6/error_review_manifest.csv`, `reports/audits/week6/blocker_closure_evidence_20261203/error_candidates_coordinator.csv`, `p3_failure_catalog_audit.json` | `week6_closure_20261205_ebf22804` | `ebf22804` | Mâu thuẫn: archive `f3631798...` vs legacy `356a288f...` | `25f1a838...` | `python -B scratch/p3_audit_failure_catalog.py` | `0` | 60/60 `PENDING_REVIEW` (0/50 verified), 60/60 xung đột checkpoint M0 vs Strategy C, 0 FN từ video dương | 2 reviewer độc lập chấm 60 ca theo nguồn tại PTS, xử lý xung đột checkpoint, bổ sung FN sau khi khóa GT dương |
| **5A. Benchmark: PyTorch CPU & CUDA (Model-only & File 1/4 luồng)** | IMPLEMENTED | TESTED & **VERIFIED** | **PARTIAL** (CUDA B4 đạt **17.32–18.20 FPS/luồng** > 15 trên file; CPU B1 đạt 1.80–2.03 FPS/luồng < 5) | `scripts/benchmark_week6_runtime.py`, `scripts/benchmark_week6_recovery.py`, `p2_benchmark/` | `week6_closure_20261205_ebf22804` | `ebf22804` | `f3631798...` (M0) | `25f1a838...` | `scripts/benchmark_week6_runtime.py` & `scripts/benchmark_week6_recovery.py --smoke` | `0` | CPU B1 PyTorch nghẽn shared lock (~354–389 ms wait); số liệu chỉ áp dụng file local AVI | Bổ sung benchmark RTSP khi có MediaMTX/camera thật |
| **5B. Benchmark: Exported ONNX/OpenVINO CPU & GPU** | IMPLEMENTED | TESTED & **VERIFIED** | **PARTIAL** (ORT CPU 3.54–3.55 FPS/luồng, OV CPU B4 4.01–4.27 FPS/luồng < 5; GPU probes exit 3 fail-closed) | `scripts/week6/benchmark_exported_runtime.py`, `p2_benchmark/{ort,openvino}_{cpu,gpu}/` | `week6_closure_20261205_ebf22804` | `ebf22804` | `f3631798...` (M0) | `25f1a838...` | `python -B -m scripts.week6.benchmark_exported_runtime ...` | `0` (CPU), `3` (GPU BLOCKED) | ORT/OV CPU B4 hiện hành dưới 5 FPS/luồng (cần multi-request B1 12T/4S để đạt >5 FPS như run 30/11); GPU EP vắng | Cung cấp ORT CUDA EP / TensorRT; giữ tách biệt báo cáo B4 vs B1 multi-request |
| **5C. Benchmark: RTSP đa luồng** | PARTIAL (có `src/camera_manager.py`, chưa có RTSP harness staging) | **NOT_RUN** | **BLOCKED_ENVIRONMENT** | `src/camera_manager.py` | `week6_closure_20261205_ebf22804` | `ebf22804` | N/A | N/A | `where.exe mediamtx ffmpeg` | `1` | Vắng `mediamtx`, `ffmpeg`, không có biến `RTSP_STREAMS` hay 4 nguồn RTSP thật | Cấp MediaMTX localhost hoặc 4 luồng RTSP hợp pháp (Tuần 7) |
| **6. Test & Regression Tuần 6** | IMPLEMENTED | Targeted **PASS** (174+37=211 passed, exit 0); Full suite **BLOCKED / NOT_RUN** | **PARTIAL** | `tests/test_week6_*.py`, `p5_tests/` | `week6_closure_20261205_ebf22804` | `ebf22804` | `f3631798...` & `356a288f...` | `25f1a838...` | `pytest tests/test_week6_*.py ...` (14 files + 3 camera/tracker files) | `0` (targeted), `1` (env probe) | Full suite bị chặn bởi: Git/MSYS IPC Win32 error 5, local socket WinError 10013, vắng `ffmpeg/ffprobe` (10 skip), OpenSSH signing fixture (20 `NOT_RUN`), Streamlit AppTest hang trong sandbox | Chạy full suite trên host QA được cấp quyền IPC/socket/FFmpeg/OpenSSH |
