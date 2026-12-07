# FIREWATCH — WEEK 6 WINDOWS-FIRST TECHNICAL CLOSURE REPORT

- **Run ID:** `week6_windows_closure_20261206_ebf22804`
- **Date (UTC):** `2026-12-06`
- **Repository:** `D:\DACN_NCKH` (`https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git`)
- **Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123` (`feat(week6): add cohort preflight, event metrics, and model input checks`)
- **Verified Remote `origin/main`:** `a00f0eaea625612039ae767de5420deea205fa26` *(live `git ls-remote --heads origin` exit `0`; `refs/heads/fix-4` absent on remote)*
- **Host Environment:** `Windows-10-10.0.26300-SP0` | AMD Ryzen 5 7535HS (6C/12T) | NVIDIA GeForce RTX 4050 Laptop GPU (6141 MiB, CUDA `12.1`) | Python `3.10.11` | `torch 2.5.1+cu121` | `ultralytics 8.4.190` | `opencv-python 5.0.0` | `pytest 9.2.0` | Vendored `export_deps`: `onnx 1.17.0`, `onnxruntime 1.20.1` (`CPUExecutionProvider` only), `openvino 2024.6.0` (`CPU` only)
- **Overall Week 6 Technical Closure Verdict:** **`PARTIAL`** *(Windows technical tasks — test harness portability repairs, live ONNX/OpenVINO CPU export & 42/42 box parity, live reproducible benchmarks, error catalog provenance audit & human-review queue, and Git/Scientific Guard invariants — are **`VERIFIED`**; Scientific Acceptance remains **`BLOCKED`** due to pending Validation Gate human review, `0/50` human-verified error cases, incomplete MT2 detector architectures, and environment-blocked TensorRT / ORT-CUDA / OpenVINO-GPU / RTSP / POSIX Linux verification).*

---

## 1. Phase A — Repository & Worktree Safety (`PASS`)

- **Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123` (unchanged).
- **Staged Snapshot:** **`39` files**, `1,754,036` bytes, SHA-256 **`b3c7bf51f4274cde716861cfc0d3ca8166ac4da936d92f63c64d0b5783a21cec`** (`VERIFIED` unchanged).
- **Protected `MM` Files:**
  - `scripts/run_week6_ablation.py`: `13,970 B`, SHA-256 `bb0801bb8a2cc7ec9acf091b315fd31f8eb6ec9297cf6855db82170f514b748c` (unchanged).
  - `tests/test_week6_ablation_execution_guard.py`: `8,670 B`, SHA-256 `312d8914390e1911899a42f332e8a259ce4c30ea5f452a1fe5a212e71437adfb` (unchanged).
- **Git Operations Guard:** `0` commits, `0` pushes, `0` merges/rebases/resets/cleans/deletions; `git diff --check` = **`exit 0`**.

---

## 2. Phase B — Test Harness Portability Repairs & Full Windows Regression (`PARTIAL`)

### 2.1 Root-Cause Classification & Portable Fixes Applied (Unstaged/Untracked Only)
| Issue Investigated | Classification | Fix Applied (No Weakened Assertions) | Verification |
| :--- | :--- | :--- | :--- |
| `ModuleNotFoundError: No module named 'test_validation_gate'` in `tests/test_week6_gate_fail_closed.py` | **Test fixture portability defect** (relied on `pytest.ini` `pythonpath=tests`) | Added `sys.path.insert(0, str(Path(__file__).resolve().parent))` in `tests/test_week6_gate_fail_closed.py` | **`5/5 PASS` (`exit 0`)** even with `-o pythonpath=` (`logs/targeted_portability_no_pythonpath.log`) |
| `test_sha256_on_disk_file_mismatch` & `test_negative_existing_file_with_wrong_sha_is_hash_mismatch` depended on untracked `VN_NEG_03.mp4` | **Test fixture portability defect** + default-arg `repo_root: Path = ROOT` binding in `verify_media_sha256()` | Changed `verify_media_sha256(..., repo_root: Path \| None = None)` in `scripts/validate_week6_gate.py` (+3/-1 lines) and refactored both tests in `tests/test_validation_gate.py` to use isolated `tmp_path` fixtures | **`2/2 PASS` (`exit 0`)** (`logs/targeted_repaired_sha_mismatch_tests.log`) |
| Missing `data/error_cases_catalog.csv` in earlier reduced archive | **Incomplete archive environment only** | Verified present in full Windows workspace `D:\DACN_NCKH` | `tests/test_week6_infrastructure.py` **`16/16 PASS` (`exit 0`)** |
| `git show HEAD:...` failure in earlier no-`.git` archive | **Incomplete archive environment only** | Kept strict in `tests/test_week6_manifest_hash_parity.py` (no skip added) | **`5/5 PASS` (`exit 0`)** in complete Windows Git workspace |
| 11 failures in `tests/test_validation_gate.py` | **Windows OS permission/locking limitations** (`5× WinError 1314` symlinks + `6× WinError 5/32` open-handle locks; **`0` real code defects**) | Kept fail-closed (no skips/mocks added) | `200 passed, 11 failed` (`exit 1`) |

### 2.2 Complete Windows Workspace Test Results (`runs/week6_windows_closure_20261206_ebf22804/test_summary.json`)
Non-overlapping regression totals across 23 test files: **`461 passed, 11 failed (Windows OS limits), 0 errors, 2 skipped`**.

| Suite | Scope | Exit | Passed / Failed / Skipped | Log Path | Status |
| :--- | :--- | :---: | :---: | :--- | :---: |
| `targeted_portability_no_pythonpath` | `test_week6_gate_fail_closed.py` (`-o pythonpath=`) | **`0`** | `5 / 0 / 0` | `logs/targeted_portability_no_pythonpath.log` | **`PASS`** |
| `targeted_repaired_sha_mismatch_tests` | 2 repaired `tmp_path` tests in `test_validation_gate.py` | **`0`** | `2 / 0 / 0` | `logs/targeted_repaired_sha_mismatch_tests.log` | **`PASS`** |
| `targeted_p0_and_week6_core` | 14 Week 6 & P0 test files | **`0`** | `138 / 0 / 1` (`WinError 1314` symlink in `test_week6_cohort.py`) | `logs/targeted_p0_and_week6_core.log` | **`PASS`** |
| `sec_f1_validation_gate_full` | `tests/test_validation_gate.py` (211 tests) | **`1`** | `200 / 11 / 0` (`5× WinError 1314`, `6× WinError 5/32`) | `logs/sec_f1_validation_gate_full.log` | **`PARTIAL`** |
| `core_camera_temporal_audit` | 8 ByteTrack / Camera / Temporal / Poisson / Audit files | **`0`** | `123 / 0 / 1` (`ffprobe` unavailable) | `logs/core_camera_temporal_audit.log` | **`PASS`** |
| **Linux / POSIX Real FS** | Not required by Windows-first closure; unavailable on host | — | `0 / 0 / 0` | — | **`NOT_VERIFIED` (`NOT_RUN`)** |

---

## 3. Phase C — Live Model Export & Backend Parity (`PARTIAL` — CPU `PASS`, GPU Exported `BLOCKED_ENVIRONMENT`)

Raw artifact: `runs/week6_windows_closure_20261206_ebf22804/export/export_and_parity_report.json` (48 mixed real AVI frames: 24 positive `posVideo1/posVideo10` + 24 negative `negsVideo1/negsVideo10`, **42 real fire/smoke reference detections**, Baseline M0 SHA `f3631798...`, class map `{0: smoke, 1: fire}`, `LetterBox(640, auto=False), BGR->RGB, NCHW, /255.0`, `NMS(conf=0.35, iou=0.70, max_det=25)`).

| Backend | Artifact / Shape / Active Provider | Matched Detections | `min_matched_iou` | `max_conf_delta` | `coord_max_abs` / `score_max_abs` | Status |
| :--- | :--- | :---: | ---: | ---: | ---: | :---: |
| **Fresh ONNX Opset 17 B1 + ORT CPU** | `export/m0_fp32_b1_fresh.onnx` (`ba08172a...`, `12,258,199 B`), `[1,3,640,640]→[1,6,8400]`, `onnx.checker` PASS, `CPUExecutionProvider` (no silent fallback) | **`42 / 42`** (`48/48` frames) | **`0.9999973`** | **`1.85e-6`** | `0.00235` / `5.66e-6` | **`PASS`** |
| **OpenVINO IR FP32 B1 + CPU** | Pinned `m0_fp32_b1.xml` (`3c6da38c...`), `read_model` PASS, device `CPU` (no silent fallback) | **`42 / 42`** (`48/48` frames) | **`0.9999970`** | **`1.13e-6`** | `0.00510` / `5.39e-6` | **`PASS`** |
| **PyTorch CUDA FP16 (RTX 4050)** | `best.pt` FP16 on `cuda:0` | **`42 / 42`** (`48/48` frames) | **`0.98553`** | `0.00227` | `5.756` / `0.00977` | **`PARTIAL`** *(expected FP16 raw-logit delta vs strict FP32 coord threshold)* |
| **ORT CUDA EP / OpenVINO GPU / TensorRT FP16** | Absent on host (`ort` lacks CUDA EP; OpenVINO `['CPU']`; `tensorrt`/`trtexec`/`nvcc` absent) | `NOT_RUN` | — | — | — | **`BLOCKED_ENVIRONMENT`** |

---

## 4. Phase D — Live Reproducible Windows Benchmarks (`PARTIAL` — Local AVI `VERIFIED`, RTSP/TRT `BLOCKED_ENVIRONMENT`)

Raw artifacts: `runs/week6_windows_closure_20261206_ebf22804/benchmark/windows_benchmark_summary.json`, `ort_cpu_live/native_profile.jsonl`, `openvino_cpu_live/native_profile.jsonl`. All runs used warmup, 2 repeats, and **`0` dropped/skipped frames** (never dropping frames to inflate FPS). **All end-to-end runs are `LOCAL_AVI_FILE_PLAYBACK` (strictly separated from `RTSP`, which is `NOT_RUN / BLOCKED_ENVIRONMENT`).**

| Backend & Mode | Streams / Batch | Total FPS | Slowest-Stream FPS | p50 / p95 Latency (ms) | Drops / Backlog | CPU / RAM | MT5 Comparison |
| :--- | :---: | ---: | ---: | ---: | :---: | :--- | :--- |
| **PyTorch CPU FP32 — Model-only** | 1 / B1 | `10.24 – 10.41` | `10.24 – 10.41` | `94.28–94.92` / `100.13–107.95` | `0 / 0` | — | Model-only reference |
| **PyTorch CPU FP32 — Local AVI 1-stream** | 1 / B1 | `9.62 – 9.69` | `9.62 – 9.69` | `102.28–103.42` / `108.59–110.63` | `0 / 0` | — | 1-stream > 5 FPS |
| **PyTorch CUDA FP16 — Model-only** | 1 / B1 | `36.55 – 36.65` | `36.55 – 36.65` | `26.81–26.88` / `34.09–34.40` | `0 / 0` | RTX 4050 | Model-only reference |
| **PyTorch CUDA FP16 — Local AVI 1-stream** | 1 / B1 | `22.72 – 23.97` | `22.72 – 23.97` | `39.21–40.81` / `52.52–60.93` | `0 / 0` | RTX 4050 | 1-stream > 15 FPS |
| **PyTorch CUDA FP16 — Local AVI 4-stream (sync single-process B4)** | 4 / B4 | `50.81 – 51.13` | `12.70 – 12.78` | `77.93–78.89` / `85.72–87.52` | `0 / 0` | RTX 4050 | Single-process decode+letterbox bottleneck (`12.7–12.8 < 15`); multithreaded harness reached `17.32–18.20 FPS/stream` on 05/12 |
| **ORT CPU FP32 — Model-only B4 (8T)** | 4 / B4 | `18.20` | — | `219.05` / `226.84` | `0 / 0` | `68.8%` / `845 MiB` | Model-only reference |
| **ORT CPU FP32 — Local AVI 4-stream B4 (8T)** | 4 / B4 | `16.37 – 16.65` | **`4.09 – 4.16`** | `226.57–231.73` / `252.90–263.24` | `0 / 0` | `59.6–59.8%` / `849 MiB` | **Below 5 FPS/stream CPU** (B4 sync) |
| **OpenVINO CPU FP32 — Model-only B4 (8T)** | 4 / B4 | `17.06` | — | `237.96` / `268.95` | `0 / 0` | `49.3%` / `709 MiB` | Model-only reference |
| **OpenVINO CPU FP32 — Local AVI 4-stream B4 (8T)** | 4 / B4 | `14.37 – 14.78` | **`3.59 – 3.69`** | `254.06–259.89` / `314.71–319.25` | `0 / 0` | `34.9–36.7%` / `713 MiB` | **Below 5 FPS/stream CPU** (B4 sync) |
| **ORT GPU / OpenVINO GPU** | 4 / B4 | `NOT_RUN` | — | — | — | — | **`BLOCKED_ENVIRONMENT`** (`exit 3` fail-closed) |
| **TensorRT FP16 / RTSP 4-stream** | 4 | `NOT_RUN` | — | — | — | — | **`BLOCKED_ENVIRONMENT`** |

---

## 5. Phase E — Error Catalog Audit & Human-Review Queue (`BLOCKED`)

Raw artifacts: `runs/week6_windows_closure_20261206_ebf22804/error_catalog_audit/error_catalog_audit_summary.json` & `human_review_queue.csv`.
- **Schema & Deduplication (`PASS`):** `60` unique `case_id`s (`ERR_001..ERR_060`), **`0` duplicate case IDs**, **`0` duplicate `(video_id, frame_index, timestamp)` keys**, **`60/60` snapshot JPEGs readable by OpenCV with `0` SHA mismatches**, **`17/17` unique source videos verified with `0` SHA mismatches**.
- **Unresolved Scientific Blockers (`BLOCKED`):**
  1. **`0 / 60` human-verified** (`PENDING_REVIEW = 60`, `UNASSIGNED = 60`, `meets_minimum_50_verified_quota = false`). No statuses were altered or auto-labeled.
  2. **`60 / 60` checkpoint provenance conflict:** `error_review_manifest.csv` (`9aaebbe5...`) lists Strategy C (`356a288f...`), while archive `error_candidates_coordinator.csv` (`0c343700...`) records Baseline M0 (`f3631798...`).
  3. **`0` False Negative (FN) candidates** (all 60 come from negative videos; `40 train / 19 test / 1 val`).

---

## 6. Phase F — Scientific Guards Verification (`VERIFIED_BLOCKED`)

- **Live Validation Gate (`scripts/validate_week6_gate.py --output-dir runs/week6_windows_closure_20261206_ebf22804/gate_check`, `exit 0`):** **`BLOCKED`**, **`phase_3_eligible = false`** (`0/5` positive val events agreed, `0/13` negative videos verified, `0.0/5.0 h` exposure).
- **Operating Point (`configs/experiments/week6_protocol.yaml`):** Strictly **`PROVISIONAL / UNLOCKED`**; zero ablation or OP tuning run on pending GT or Test split.
- **Scope Honesty:** Technical export/benchmark results are strictly deployment metrics — **NOT** MT3 scientific acceptance. MT2 (`2/4` distinct detectors on disk) and MT4 (Strategy A/B/C trained on `seed42` only, pending independent post-Gate evaluation) are **NOT** claimed complete.
