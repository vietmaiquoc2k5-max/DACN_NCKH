# FIREWATCH — WEEK 6 EXECUTION COMPLETION & AUDIT REPORT

- **Run ID:** `week6_exec_20261206_ebf22804`
- **Date (UTC):** `2026-12-06`
- **Repository:** `D:\DACN_NCKH` (`https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git`)
- **Active Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123` (`feat(week6): add cohort preflight, event metrics, and model input checks`)
- **Remote Divergence Snapshot (`git ls-remote --heads origin`):**
  - `origin/main`: `a00f0eaea625612039ae767de5420deea205fa26` (`fix-4` vs `origin/main`: merge-base `0275afeb5456428fe88ea9ca71021404f7ad8a67`, **ahead 7, behind 57**)
  - `origin/fix-4` (stale local tracking ref): `80ccf6ae` (`ahead 7, behind 1`; **`refs/heads/fix-4` does NOT exist on remote `origin`**)
  - Other remote heads: `publish/week6-hardening` (`7d6cb0ac`), `release/week6-engineering-selective` (`dd46fc22`), `week8/final-integration` (`4dab524f`), `week8/final-integration-closure` (`700e564c`), `week8/rc-7d6cb0ac` (`53bf2002`)
- **Overall Week 6 Status:** **`PARTIAL — ENGINEERING_VERIFIED / SCIENTIFIC_GATE_BLOCKED`**
  - **Validation Gate:** **`BLOCKED`** (`phase_3_eligible = false`)
  - **Operating Point:** **`PROVISIONAL / UNLOCKED`** (`conf=0.35`, `K=3`, `N=8`, `feature_threshold=0.02`, `cooldown_sec=5.0`, `merge_gap_sec=2.0`)
  - **Phase 3 Scientific Ablation:** **`NOT_RUN / BLOCKED`** (strictly enforced; zero Test-split leakage)
  - **Staged Snapshot Preservation:** **INTACT** (`39` staged files, `1,754,036` bytes, SHA-256 `b3c7bf51f4274cde716861cfc0d3ca8166ac4da936d92f63c64d0b5783a21cec`), both `MM` files untouched, `0` commits/pushes/merges/resets.

> **Additive Policy Notice:** This report is strictly additive and does NOT overwrite or modify any prior audit reports (`WEEK6_PROGRESS_AUDIT.md`, `WEEK6_EXPORT_PARITY_REPORT.md`, `WEEK6_BENCHMARK_REPORT.md`, `WEEK6_FAILURE_CATALOG_REPORT.md`, `WEEK6_ABLATION_REPORT.md`, `WEEK6_TEST_REPORT.md`, `WEEK6_REMAINING_BLOCKERS.md`).

---

## 1. Environment & Tooling Inventory

| Component | Verified Value |
| :--- | :--- |
| **OS** | `Windows-10-10.0.26300-SP0` |
| **CPU** | `AMD Ryzen 5 7535HS` (`AMD64 Family 25 Model 68 Stepping 1`, 6C/12T) |
| **GPU** | `NVIDIA GeForce RTX 4050 Laptop GPU` (6141 MiB VRAM, Driver `617.42`, SM `8.9`) |
| **Python / PyTorch / Ultralytics / OpenCV / pytest** | `3.10.11` / `2.5.1+cu121` (`CUDA 12.1`) / `8.4.190` / `5.0.0` / `9.2.0` |
| **Vendored Export Runtime (`export_deps`)** | `onnx 1.17.0`, `onnxruntime 1.20.1` (`AzureExecutionProvider`, `CPUExecutionProvider` only — NO CUDA EP), `openvino 2024.6.0` (`CPU` only — NO GPU) |
| **Unavailable Host Dependencies** | `tensorrt`, `trtexec`, `nvcc`, `ffmpeg`, `ffprobe`, `mediamtx`, `docker`, WSL/Linux kernel |

---

## 2. CI Run `47632926273` Forensic Diagnosis & Code/Test Fixes

- **CI Reference:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/47632926273`
- **CI Commit:** `a00f0eaea625612039ae767de5420deea205fa26` (current `origin/main` HEAD; Ubuntu `ubuntu-latest`, Python 3.10).
- **CI Summary:** `45 passed, 4 failed, 1 skipped` across `test_inference_admission.py`, `test_detector_accounting.py`, `test_onnx_cpu_backend.py`, `test_webcam_capture.py`, `test_week7_camera.py`, `test_week7_api.py`, `test_week6_infrastructure.py`.

### Root-Cause Matrix for All 4 CI Blockers (+ 1 Skip)

| # | CI Item (`a00f0eae`, Ubuntu) | Verified Root Cause | Present on `fix-4`? | Action Taken on `fix-4` | Status |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **1** | `test_webcam_capture.py`: `test_camera_scan_avoids_native_dshow_probe_on_opencv5` & `test_default_webcam_open_uses_msmf_only_on_opencv5` (wrong `VideoCapture` call count/backend) | On `origin/main`, `list_system_cameras()` and `open_opencv_capture()` branch on `os.name == "nt" and opencv_major >= 5`, whereas the tests monkeypatched `cv2.__version__ = "5.0.0"` **without** monkeypatching `os.name = "nt"`. On Ubuntu (`os.name == "posix"`), `open_opencv_capture()` fell into the `else` branch `("CAP_ANY", "CAP_MSMF", "CAP_DSHOW")` (3 calls instead of 1). | `test_webcam_capture.py` does **not** exist on `fix-4`, **but** `fix-4`'s `src/camera_manager.py` lacked `_opencv_major_version()` / OS-aware backend selection and duplicated `CAP_DSHOW` when `preferred_backend="CAP_DSHOW"`. | Added `_opencv_major_version()` + OS-aware deduplicated backend selection in `src/camera_manager.py` and added cross-platform tests in `tests/test_webcam_capture_regression.py` that explicitly mock `os.name` for both `"nt"` (OpenCV 4 & 5) and `"posix"`. | **FIXED & TESTED (`fix-4`)**; `origin/main` still requires cherry-pick/sync. |
| **2** | `test_webcam_capture.py`: `test_unavailable_webcam_releases_every_attempt` (missing `release()` on failed attempts) | **Genuine resource-leak bug in `src/camera_manager.py` (both `origin/main` and `fix-4`):** inside `for b in backend_candidates:`, when `cap = cv2.VideoCapture(idx, b)` returns a non-None handle with `cap.isOpened() == False`, `cap.release()` was skipped before moving to the next backend candidate (leaking every attempt except the last). | **YES** (`src/camera_manager.py` lines 232–249 on `fix-4`). | Refactored attempt loop in `src/camera_manager.py` with `attempt_cap` + `finally: attempt_cap.release()` whenever an attempt is not promoted to `cap`. Verified via `test_unavailable_webcam_releases_every_attempt_on_windows_opencv4` and `test_posix_webcam_open_and_scan_use_cap_any_and_release`. | **FIXED & VERIFIED (`fix-4`)** |
| **3** | `test_week6_infrastructure.py`: `test_manifest_hashes_match` (SHA-256 mismatch on Ubuntu) | **Cross-platform CRLF vs LF Git storage mismatch (mathematically proven):** `configs/experiments/week6_protocol.yaml` pins Windows CRLF SHA-256 digests (`b72e210b...` for `handoff/week5/dataset_manifest.json` [10,925,327 B]; `5ba1855d...` for `data/negative_videos_manifest.json` [119,417 B]). Both files are **missing** from `.gitattributes`, so Git stores them as LF blobs (`09bfdbc7...` [10,710,887 B] and `3afc88d2...` [116,610 B]). Windows checkout (`core.autocrlf=true`) expands LF→CRLF and passes; Ubuntu CI checks out raw LF blobs and fails. By contrast, `data/ground_truth/events.jsonl` **is** in `.gitattributes` (`-text`) and matches (`8c6f30bb...`) on both OSes. | **Passes on Windows `fix-4`**; will fail on Linux checkout until committed with `-text` in `.gitattributes` + blob renormalization (or canonical LF/CRLF protocol update). | **Did NOT rewrite protocol hashes or mutate manifests** (strictly forbidden). Documented exact byte proof for repo owner to resolve in a controlled Git commit. Also upgraded `test_missing_dependencies_reported_accurately` in `tests/test_week6_infrastructure.py` to monkeypatch both `MISSING_PACKAGE` and `AVAILABLE` states deterministically. | **ROOT-CAUSE PROVEN; REPO-LEVEL GIT BLOB FIX PENDING** |
| **4** | `test_week6_infrastructure.py`: `test_protocol_checkpoint_hashes` (SKIPPED on CI) | `runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/checkpoints/strategy_c_best.pt` (`6,223,523 B`, SHA `356a288f...`) is ignored by `.gitignore:57 (/runs/benchmarks/**)` and NOT tracked in Git (`git ls-tree` confirms). Ephemeral GitHub Actions runners therefore lack the weight file and hit `pytest.skip(...)`. | **Exists locally & PASSES** on Windows `fix-4` (`356a288f...` exact match; M0 `f3631798...` exact match). | **Did NOT fabricate or commit weights.** Requires artifact storage / release download step in CI if full checkpoint verification is desired on GitHub runners. | **ROOT-CAUSE PROVEN; EXTERNAL ARTIFACT PACKAGING PENDING** |

---

## 3. P0 Audit — Scientific Gate, Data Provenance & SEC-F1

### 3.1 Live Validation Gate Recheck (`2026-12-06`)
- **Command:** `D:\DACN_NCKH\.venv\Scripts\python.exe -B scripts/validate_week6_gate.py --output-dir runs/week6_exec_20261206_ebf22804/gate`
- **Exit Code:** `0`
- **Artifact:** `runs/week6_exec_20261206_ebf22804/gate/validation_gate_result.json`
- **Verdict:** **`BLOCKED`** (`phase_3_eligible = false`)
  - **Positive Events Gate (`BLOCKED`):** `0 / 5` agreed (`5 PENDING_REVIEW`, `0 disputed`, `0 invalid`, `blind_intact = true`).
  - **Negative Videos Gate (`BLOCKED`):** `0 / 13` verified (`13 PENDING_HUMAN_REVIEW`, `13` technical faults flagged by hardened G2 validator: `1` permanent exclusion `VN_NEG_48` [`FAIL_TRUNCATED_STREAM`] + `12` `PROBED_OPENCV_OK_UNVERIFIED_EOF` videos; all `13/13` physical files under `datasets/negative_videos/` passed `HASH_MATCH` via G3 hardened verifier).
  - **FAR Exposure Gate (`BLOCKED`):** `0.0 / 5.0 h` (`0.0 / 18,000.0 s`, shortfall `18,000.0 s`; even after human review of Cohort 12 [`~1.4019 h`], an additional `~3.60 h` independent Validation negative video exposure is required).
  - **Provenance Gate (`VALID`):** `5 / 5` artifacts matched exact SHA-256 (`events.jsonl` `8c6f30bb...`, `split_manifest.csv` `2e7567b1...`, `validation_gt_review_worksheet.csv` `470e6110...`, `validation_negative_review_manifest.csv` `1a060fdc...`, `far_exposure_reconciliation.json` `34c4116f...`).

### 3.2 Dataset & Manifest Provenance (MT1 Compliance)
| Dataset / Manifest | Verified Count / Metric | SHA-256 (Disk) | Status |
| :--- | :--- | :--- | :--- |
| `handoff/week5/dataset_manifest.json` | `15,742` train/val rows (`DFIRE train=12,409, val=2,547`; `VN train=585, val=201`), `split_locked=True`, `leakage_review_complete=True` | `b72e210b29724943bf762b1b17bbdf0d06ee077a3630061e58c4b593f07d2864` (CRLF) / `09bfdbc7...` (Git LF blob) | **VERIFIED (disk)**; CRLF/LF Git mismatch on Linux |
| `datasets/vn_dataset/split_manifest.csv` | `3,121` labeled VN frames (`train=1,868 / 85 videos`, `val=623 / 29 videos`, `test=630 / 29 videos`; **0 video overlap** across all pairs) | `2e7567b16d0aa378bb700a52fbc18e025440bb8131083422baa908a86f7c5fd4` | **VERIFIED** (meets ≥1,000 frames & 60/20/20 video-level split) |
| `data/negative_videos_manifest.json` | `79` negative videos (`77` valid untruncated `6.9846 h`, `2` truncated [`VN_NEG_10`, `VN_NEG_48`] `0.1465 h`; physical `7.1312 h`, canonical `7.2026 h`, `929,939` decoded frames) | `5ba1855d624f65339f60fcd741ed2edc874ac5e327529a0d2c99c8460592ef23` (CRLF) / `3afc88d2...` (Git LF blob) | **VERIFIED (disk, ≥5 h total)**; **BLOCKED** for Validation-only FAR exposure (`0.0/5.0 h` verified) |
| `data/ground_truth/events.jsonl` | `35` events (`11` `cross_verified` [31.4%], `24` `pending_verification` [68.6%]; `0/5` Validation events verified) | `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3` (CRLF, `-text` in `.gitattributes`) | **VERIFIED**; Validation GT **BLOCKED** |
| `data/video_dataset_list.csv` | `192` videos (`104` positive: `fire_pos=11, smoke_pos=13, vn_pos=80`; `88` negative: `fire_neg=16, smoke_neg=9, vn_neg=63`) | Verified on disk | **VERIFIED** (≥20 positive videos) |

### 3.3 SEC-F1 Security Hardening Status
- **Implementation (`scripts/validate_week6_gate.py`):** **IMPLEMENTED** — Direction 1 open-time containment (`dir_fd` + `O_NOFOLLOW | O_DIRECTORY | O_CLOEXEC` root/dir traversal + `O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` leaf open on POSIX, fail-closed `ENOTSUP`; Windows `lstat` + `os.open` + `fstat`; SEC-F2 EBADF-safe `_close_fd_safely`; explicit root symlink & pre/post root identity verification; no unverified continuous read-time claims).
- **Windows Test Execution (`tests/test_validation_gate.py`):** **`200 passed, 11 failed, 0 skipped`** (`EXIT 1`, 54.23s) — all 11 failures are honest Windows OS constraints (`5 × WinError 1314` symlink privilege, `6 × WinError 5/32` open-handle file/directory locking including W3/W4 rename races). Companion suite `tests/test_week6_gate_fail_closed.py`: **`5 passed`** (`EXIT 0`).
- **POSIX Kernel Verification:** **`NOT_VERIFIED`** — `.github/workflows/ci.yml` defines Ubuntu job `posix-validation-gate-security` (YAML validated), pending execution on a real Linux runner after commit/push by repo owner.

---

## 4. P1 Audit — Detectors (MT2), Export & Parity, Reproducible Benchmarks

### 4.1 MT2 Detector & Baseline Inventory (Honest Audit — Distinct Architectures Only)
Proposal MT2 requires **≥ 4 distinct detector architectures** (`YOLOv8n/s`, `YOLO11n/s`, `RT-DETR-R18`) + **2 baselines** (`B1`, `B2`), `3` seeds each, `mAP@0.5 >= 0.75` on D-Fire.

| Model / Baseline | Trained Checkpoints on Disk | Seeds Present | Verified Metric (from `results.csv` / reports) | MT2 Status |
| :--- | :--- | :---: | :--- | :--- |
| **YOLOv8n** (Detector #1) | `runs/detect/runs/benchmarks/yolov8n_seed{42,123,456}/weights/best.pt` (`f3631798...`, `620061ff...`, `4b01af75...`) | **3 / 3** | D-Fire `best mAP@0.5`: `0.7636`, `0.7690`, `0.7644` (mean `0.7657 ± 0.0029` ≥ `0.75`) | **VERIFIED** |
| **YOLO11n** (Detector #2) | `runs/detect/runs/benchmarks/yolo11n_seed{123,456}/weights/best.pt` (`f3381f9b...`, `0b96d6fc...`) | **2 / 3** (`seed42` weights missing!) | D-Fire `best mAP@0.5`: `0.7636`, `0.7631` | **PARTIAL** (missing `seed42`) |
| **YOLOv8s** (Detector #3) | None | **0 / 3** | `NOT_RUN` | **MISSING / NOT_RUN** |
| **YOLO11s** (Detector #4) | None | **0 / 3** | `NOT_RUN` | **MISSING / NOT_RUN** |
| **RT-DETR-R18** (Detector #5) | None | **0 / 3** | `NOT_RUN` | **MISSING / NOT_RUN** |
| **Baseline B1** (HSV/YCbCr + MOG2) | `baselines/baseline_b1.py` (no weights; rule-based) | N/A | VN 210 static frames: `F1=0.0015`; video MOG2: `45.7 FPS` CPU (`docs/baseline_b1_report.md`) | **IMPLEMENTED / TESTED** |
| **Baseline B2** (MobileNetV3-Small) | `baselines/baseline_b2_mobilenet.py`, `train_b2.py`, `evaluate_b2.py` (trained weights file not tracked on disk) | N/A | D-Fire 200 frames: Smoke `F1=53.81%`, Fire `F1=0.00%`, `72.8 FPS` CPU (`docs/baseline_b2_report.md`) | **PARTIAL** (code & report exist; checkpoint absent; Fire F1=0%) |
| *Note — Week 5 DA (MT4)* | `strategy_{a,b,c}_best.pt` (`11f460c7...`, `0fa658c2...`, `356a288f...`) | 1 (`seed42`) | VN `best mAP@0.5`: Full `0.4755`, Freeze `0.4761`, Replay 20% `0.4931` *(all are YOLOv8n — NOT counted as extra MT2 architectures)* | **MT4 Reference Only** |

**MT2 Verdict:** **`PARTIAL / FAIL TARGET (2/4 distinct detectors on disk; 1/4 with complete 3 seeds)`**.

### 4.2 Export & Backend Parity Verification (Raw Artifact: `runs/week6_closure_20261205_ebf22804/p1_export_parity/p1_export_and_parity_report.json`)
- **Exported Checkpoint:** Baseline M0 (`runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt`, SHA `f3631798...`, class map `{0: SMOKE, 1: FIRE}`).
- **Pre/Post-Processing:** `LetterBox(640x640, auto=False), BGR->RGB, NCHW, /255.0`; `NMS(conf=0.35, iou=0.70, max_det=25, nc=2)`.
- **Exported Artifacts & Parity Results (96 AVI frames, 61 reference detections):**

| Backend | Artifact / Shape | Active Provider / Device | Matched Detections | `coord_max_abs` | `score_max_abs` | `min_matched_iou` | Verdict |
| :--- | :--- | :--- | :---: | ---: | ---: | ---: | :--- |
| **ONNX Opset 17 (B1/B2/B4)** | `m0_fp32_b{1,2,4}.onnx` (`93e63f42...`, `1dd9ce76...`, `35ad5933...`), static `[B,3,640,640]→[B,6,8400]` | ORT `CPUExecutionProvider` (no silent fallback) | `61 / 61` (96/96 frames) | `0.00526` | `3.76e-6` | `1.0000` | **PASS (CPU)** |
| **OpenVINO IR FP32 (B1/B2/B4)** | `m0_fp32_b{1,2,4}.{xml,bin}` (`3c6da38c...`, `1c6d4b23...`, `00498db2...`) | OpenVINO `CPU` | `61 / 61` (96/96 frames, B1 & B4) | `0.00526` | `5.72e-6` | `1.0000` | **PASS (CPU)** |
| **PyTorch CUDA FP16 (B1)** | `best.pt` FP16 on `cuda:0` | PyTorch CUDA 12.1 | `57 / 61` (92/96 frames) | `6.0353` | `0.00663` | `0.9818` | **PARTIAL** (4/61 small-box FP16 delta vs strict FP32 threshold) |
| **ORT CUDA EP / OpenVINO GPU / TensorRT FP16** | N/A | Unavailable on host | `NOT_RUN` | — | — | — | **`BLOCKED_ENVIRONMENT`** |

### 4.3 Reproducible Runtime Benchmarks (Raw Artifact: `runs/week6_closure_20261205_ebf22804/p2_benchmark_summary.json`)
- **Input Source Separation:** All measurements below are **Local File AVI** (`file_pipeline` / `model_only`); **RTSP 4-stream = `NOT_RUN / BLOCKED_ENVIRONMENT`** (no `mediamtx`/`ffmpeg`/live RTSP endpoints).

| Backend & Mode | Streams / Batch | Total FPS | Slowest-Stream FPS | p50 / p95 Latency (ms) | Drop / Lock Wait | CPU / RAM / GPU / VRAM | MT5 Target Comparison |
| :--- | :---: | ---: | ---: | ---: | :--- | :--- | :--- |
| **PyTorch CUDA FP16 — Model-only** | 1 / B1 | `45.74 – 46.42` | `45.74 – 46.42` | `20.72–21.42` / `28.52–28.76` | N/A | `36–39%` / `1160–1168 MiB` / `17–24%` / `1007 MiB` | Reference only |
| **PyTorch CUDA FP16 — File 1-stream** | 1 / B1 | `29.83 – 30.97` | `29.83 – 30.97` | `32.06–33.40` / `45.14–45.32` | `0` drop / `0.0 ms` | `32–37%` / `1332 MiB` / `16–44%` / `1011–1022 MiB` | > 15 FPS |
| **PyTorch CUDA FP16 — File 4-stream (B1 shared lock)** | 4 / B1 | `38.50 – 38.60` | `9.60 – 9.62` | `103.06–103.57` / `119.47–120.24` | `0` drop / `64.2–64.7 ms` lock | `34%` / `1339–1340 MiB` / `25–28%` / `1037 MiB` | **BELOW 15 FPS/stream** (lock contention) |
| **PyTorch CUDA FP16 — File 4-stream (B4 batched)** | 4 / B4 | **`69.28 – 72.78`** | **`17.32 – 18.20`** | `41.59–44.30` / `54.01–55.68` | `0` skip (`19.85–21.29 ms` batch infer) | `32–40%` / `1183–1184 MiB` / `31–39%` / `1043 MiB` | **MEETS ≥15 FPS/stream GPU (File only; RTSP NOT_RUN)** |
| **PyTorch CPU FP32 — File 4-stream (B1)** | 4 / B1 | `7.32 – 8.23` | `1.80 – 2.03` | `486.83–538.51` / `559.33–680.19` | `0` drop / `354–389 ms` lock | `89–91%` / `641–649 MiB` | **BELOW 5 FPS/stream CPU** |
| **ORT CPU FP32 — File 4-stream (B4)** | 4 / B4 | `14.15 – 14.19` | `3.54 – 3.55` | `274.21–278.66` / `297.81–302.78` | `0` skip / `0` backlog | `69–70%` / `849 MiB` | **BELOW 5 FPS/stream CPU** (model-only: `15.18` total) |
| **OpenVINO CPU FP32 — File 4-stream (B4)** | 4 / B4 | `16.02 – 17.07` | `4.01 – 4.27` | `230.58–244.08` / `279.76–336.20` | `0` skip / `0` backlog | `57–65%` / `716 MiB` | **BELOW 5 FPS/stream CPU (B4)** (model-only: `21.54` total) |
| **ORT GPU / OpenVINO GPU / TensorRT / RTSP 4-stream** | 4 | `NOT_RUN` | `NOT_RUN` | — | — | — | **`BLOCKED_ENVIRONMENT`** |

---

## 5. P2 Audit — Ablation & Failure Cases Catalog (≥ 50)

### 5.1 Ablation Study
- **Engineering Pipeline / Guards / Dry-Run / Synthetic Event Logic:** **`PASS`** (9 dry-run configs verified for `imgsz`, `conf`, `k_n` on `split=val`, generation `577c57e3...`, Test split strictly forbidden, synthetic `K/N` and `day/night` fail-closed math verified).
- **Scientific Ablation on Real Validation Data (`imgsz`, `conf`, `K`, `N`, `day/night`):** **`NOT_RUN / BLOCKED`** because Validation Gate is `BLOCKED` (`phase_3_eligible = false`) and `day/night` lacks human-reviewed lighting metadata (`HUMAN_METADATA_REQUIRED`).

### 5.2 Failure Cases Catalog (≥ 50)
- **Raw Audit Artifact:** `runs/week6_closure_20261205_ebf22804/p3_failure_catalog/p3_failure_catalog_audit.json`
- **Technical Inventory:** `60` FP candidates (`ERR_001`..`ERR_060`) across `17` negative videos (`60/60` snapshot images exist, readable by OpenCV, `0` SHA mismatches; `17/17` source video SHAs verified).
- **Scientific Status:** **`BLOCKED`** — **`0 / 60` human-verified (`PENDING_REVIEW = 60`, `VERIFIED = 0`)**, **`60 / 60` checkpoint provenance conflict** (`error_review_manifest.csv` lists Strategy C `356a288f...` while archive `error_candidates_coordinator.csv` lists Baseline M0 `f3631798...`), **`0` FN candidates** (pending positive Validation GT consensus), and split imbalance (`40 train / 19 test / 1 val`). Human review was NOT fabricated.

---

## 6. Executed Test Suites & Verbatim Evidence (`2026-12-06`)

All commands ran with `PYTHONPYCACHEPREFIX`/bytecode disabled (`-B`), `-p no:cacheprovider`, `--basetemp` outside repo, and sandbox-safe `YOLO_CONFIG_DIR`.

| Suite | Scope | Command (Summary) | Result | Exit Code | Log Artifact |
| :--- | :--- | :--- | :--- | :---: | :--- |
| **Targeted Fix Verification** | Webcam regression + Week 6 infrastructure (2 files) | `pytest -v tests/test_webcam_capture_regression.py tests/test_week6_infrastructure.py` | **22 passed, 0 failed, 0 skipped** (6.52s) | **`0`** | inline stdout |
| **Suite A1 — Week 6 Full Suite** | All 12 Week 6 + webcam regression test files (`test_webcam_capture_regression`, `test_week6_{infrastructure,ablation_execution_guard,cohort,event_metrics,export_safety,failure_catalog,gate_fail_closed,model_inputs,phase2,recovery_readiness,validation_verification}`) | `pytest -q -rs <12 files>` | **130 passed, 1 skipped** (`WinError 1314` symlink in `test_week6_cohort.py:222`), **0 failed** (47.18s) | **`0`** | `runs/week6_exec_20261206_ebf22804/tests/suite_a1_week6_only.log` |
| **Suite A2 — Core Camera / Temporal / Audit** | 8 core files (`test_bytetrack_adapter`, `test_camera_tracker_isolation`, `test_temporal_features`, `test_temporal_verifier_bytetrack`, `test_poisson_ci`, `test_dashboard_system`, `test_dynamic_camera_selection`, `test_video_audit_and_consistency`) | `pytest -q -rs <8 files>` | **123 passed, 1 skipped** (`ffprobe` unavailable in `test_video_audit_and_consistency.py:294`), **0 failed** (38.47s) | **`0`** | `runs/week6_exec_20261206_ebf22804/tests/suite_a2_core_system.log` |
| **Suite B — Validation Gate Security (SEC-F1 / G2 / G3)** | `tests/test_validation_gate.py` (211 tests) | `pytest -q -rs tests/test_validation_gate.py` | **200 passed, 11 failed** (`5 × WinError 1314` symlinks + `6 × WinError 5/32` open-handle file/dir rename locking), **0 skipped** (54.23s) | **`1`** | `runs/week6_exec_20261206_ebf22804/tests/suite_b_validation_gate.log` |
| **Static & Diff Hygiene** | AST parse (5 files), YAML parse (`.github/workflows/ci.yml`), `git diff --check` | `python -B -c ...` + `git diff --check` | **PASS** | **`0`** | inline stdout |

---

## 7. Prioritized Remaining Blockers for Full Week 6 Closure

1. **P0 — Human Validation Gate Completion (Blocks Phase 3 & Scientific Ablation):**
   - `annotator_02` blind cross-verification of all `5/5` Validation positive events.
   - Human content review + EOF-verified decode audit of Cohort 12 + acquisition/review of `~3.60 h` additional independent Validation negative videos to meet `>= 5.0 h` (`18,000 s`) FAR exposure.
   - Signed reviewer provenance & `day/night` lighting metadata.
2. **P0 — Git Branch Synchronization & Linux CI Execution:**
   - Synchronize `fix-4` with `origin/main` (`a00f0eae`, diverged `ahead 7, behind 57`), cherry-pick webcam `release()` & cross-platform test fixes to `origin/main`, resolve `.gitattributes` `-text` + blob renormalization for `handoff/week5/dataset_manifest.json` & `data/negative_videos_manifest.json`, and run Ubuntu CI (`posix-validation-gate-security`) to obtain real POSIX kernel verification for SEC-F1.
3. **P1 — MT2 Detector Architecture Gap:**
   - Train missing `YOLO11n seed42` and at least 2 additional distinct architectures (`YOLOv8s`, `YOLO11s`, `RT-DETR-R18`) across 3 seeds each on D-Fire to satisfy MT2 (`>= 4` detectors).
4. **P1 — Deployment Environment & RTSP Gap:**
   - Provision TensorRT 10.x SDK / `onnxruntime-gpu` (CUDA 12.1) for GPU exported parity & benchmark; provision MediaMTX + FFmpeg for true 4-stream RTSP benchmark; verify multi-request CPU B1/async throughput vs MT5 ≥ 5 FPS CPU target.
5. **P2 — ≥ 50 Failure Cases Human Review:**
   - Resolve `60/60` M0 vs Strategy C checkpoint provenance conflict, complete independent human review of ≥ 50 cases, and add False Negative (FN) cases once positive Validation GT is locked.
