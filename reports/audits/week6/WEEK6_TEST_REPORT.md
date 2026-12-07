# FIREWATCH — WEEK 6 TEST VERIFICATION & DIAGNOSTIC REPORT

- **Run ID:** `week6_closure_20261205_ebf22804`
- **Date:** `2026-12-05`
- **Repository:** `D:\DACN_NCKH`
- **Branch / HEAD:** `fix-4` @ `ebf228043e1b7049821c0fbbd5acc35f032df123`
- **Test Runner:** `D:\DACN_NCKH\.venv\Scripts\python.exe` (Python `3.10.11`, `pytest 9.2.0`, `pluggy 1.7.0`, Windows `10.0.26300`)
- **Test Execution Verdict:**
  - **Targeted Week 6 + Temporal + MT4 + GT Studio + Gate Regression (Batch 1, 14 files):** **`PASS`** (`174 passed, 37 subtests passed, 0 failed, 0 skipped`, Exit `0`)
  - **Targeted ByteTrack + Dynamic Camera + Dashboard Regression (Batch 2, 3 files):** **`PASS`** (`37 passed, 0 failed, 0 skipped`, Exit `0`)
  - **Environment-Blocked Diagnostic Probes (Batch 3, 2 files):** **`FAIL / ENV_BLOCKED`** (`15 passed, 3 failed [2 subtests + 1 test], 1 skipped, 8 subtests passed`, Exit `1`)
  - **OpenSSH Cohort Suite (`tests/test_week6_cohort.py`):** **`NOT_RUN / BLOCKED_QA_HOST`** (`20 collected`, Exit `0` on `--collect-only`)
  - **Full Project Suite (`tests/`, `651` tests collected):** **`NOT_RUN / NOT_FULL_SUITE_PASS`** (không tuyên bố Full Suite PASS)

---

## 1. Summary Matrix of Executed Test Commands

Mọi log gốc được lưu không chỉnh sửa trong `runs/week6_closure_20261205_ebf22804/p5_tests/`.

| Batch | Scope | Exact Command | Collected | Passed | Subtests Passed | Failed | Skipped | Duration | Exit Code | Status | Raw Log |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| **B1** | Week 6 Guards, Event Metrics, Infra, Model Inputs, Phase 2, Recovery, Validation Verification, Tracker Isolation, Temporal Features, Verifier ByteTrack, Domain Adaptation, GT Annotations, Validation Gate, Scientific Integrity (14 files) | `.\.venv\Scripts\python.exe -m pytest -v tests/test_week6_ablation_execution_guard.py tests/test_week6_event_metrics.py tests/test_week6_infrastructure.py tests/test_week6_model_inputs.py tests/test_week6_phase2.py tests/test_week6_recovery_readiness.py tests/test_week6_validation_verification.py tests/test_camera_tracker_isolation.py tests/test_temporal_features.py tests/test_temporal_verifier_bytetrack.py tests/test_domain_adaptation.py tests/test_gt_studio_annotations.py tests/test_validation_gate.py tests/test_scientific_validation_integrity.py` | 174 | 174 | 37 | 0 | 0 | 71.95s | `0` | **PASS** | `runs/week6_closure_20261205_ebf22804/p5_tests/targeted_week6.log` |
| **B2** | ByteTrack Adapter, Dynamic Camera Selection (gồm `9->4` camera shutdown & `cancel_event`), Dashboard System (3 files) | `.\.venv\Scripts\python.exe -m pytest -v tests/test_bytetrack_adapter.py tests/test_dynamic_camera_selection.py tests/test_dashboard_system.py` | 37 | 37 | 0 | 0 | 0 | 29.80s | `0` | **PASS** | `runs/week6_closure_20261205_ebf22804/p5_tests/camera_dashboard_targeted.log` |
| **B3** | Environment-Blocked Diagnostic Probes (`test_fix4_evidence_gates.py`, `test_gt_studio_video.py`) | `.\.venv\Scripts\python.exe -m pytest -v tests/test_fix4_evidence_gates.py tests/test_gt_studio_video.py` | 17 | 15 | 8 | 3 (2 subfails + 1 fail) | 1 | 18.30s | `1` | **ENV_BLOCKED** | `runs/week6_closure_20261205_ebf22804/p5_tests/env_blocked_probes.log` |
| **C1** | Full Test Discovery (`tests/`) | `.\.venv\Scripts\python.exe -m pytest --collect-only -q tests/` | 651 | — | — | — | — | 8.27s | `0` | **COLLECTED (FULL SUITE NOT_RUN)** | `runs/week6_closure_20261205_ebf22804/p5_tests/full_collect.log` |
| **C2** | OpenSSH Cohort Discovery (`tests/test_week6_cohort.py`) | `.\.venv\Scripts\python.exe -m pytest --collect-only -q tests/test_week6_cohort.py` | 20 | — | — | — | — | 0.24s | `0` | **NOT_RUN (AWAITING QA HOST)** | `runs/week6_closure_20261205_ebf22804/p5_tests/cohort_collect.log` |

> **Tổng kết hợp nhất các test đã chạy trực tiếp (B1 + B2):** **211/211 test chính PASS** (+ **37 subtests PASS**, **0 failed**, **0 skipped**, Exit `0`). Không sửa bất kỳ test nào để che giấu lỗi.

---

## 2. Chi tiết Kiểm chứng Theo Nhóm Chức năng (Batch 1 & Batch 2)

1. **Ablation Execution Guard & Split Protection (`test_week6_ablation_execution_guard.py`, `test_week6_infrastructure.py`, `test_week6_model_inputs.py`):**
   - Toàn bộ 28 test PASS: xác nhận cấm tập `test`, chặn chạy không có gate receipt, vô hiệu receipt khi hash thay đổi, từ chối trộn trục event vào image runner, giữ nguyên cặp JSON/CSV cũ khi publish lỗi, và phát hiện sai lệch membership/label.
2. **Event-Level Metrics & Scientific Integrity (`test_week6_event_metrics.py`, `test_scientific_validation_integrity.py`):**
   - Toàn bộ 47 test PASS: xác nhận tính `event_recall`, `event_precision`, `mean_delay_sec`, `far_per_hour`, `event_f1` fail-closed trên `NaN`/`inf`/âm/mẫu số 0, phân biệt frame FP vs detection FP, cooldown nhân quả theo lớp/camera, nguyên tắc Poisson rule-of-three, và từ chối coi cấu hình RTSP là phép đo thật.
3. **Validation Gate & Ground Truth Integrity (`test_validation_gate.py`, `test_week6_validation_verification.py`, `test_week6_phase2.py`, `test_gt_studio_annotations.py`):**
   - Toàn bộ 53 test PASS: xác nhận khóa mù `annotator_01`, cấm tự xác minh (self-verification), loại vĩnh viễn video `TRUNCATED_STREAM` (`VN_NEG_48`), chặn `UNKNOWN_EOF`, kiểm tra SHA-256 on-disk, kiểm tra đủ 5 giờ exposure, và compare-and-swap chống ghi đè đồng thời giữa hai tiến trình.
4. **Temporal Verifier, Features, ByteTrack & Camera Isolation (`test_temporal_verifier_bytetrack.py`, `test_temporal_features.py`, `test_bytetrack_adapter.py`, `test_camera_tracker_isolation.py`, `test_week6_recovery_readiness.py`):**
   - Toàn bộ 30 test PASS: xác nhận cô lập hoàn toàn tracker state, feature extractor, cooldown theo camera & lớp `FIRE`/`SMOKE`, cơ chế `cancel_event` ngắt chỉ camera bị dừng, và cửa sổ trượt `k/N`.
5. **Dynamic Camera Selection & Dashboard (`test_dynamic_camera_selection.py`, `test_dashboard_system.py`):**
   - Toàn bộ 30 test PASS: bao gồm `test_04_switch_from_9_to_4_cameras`, `test_24_shutdown_timeout_retains_handles_and_refuses_duplicate`, `test_25_observable_manual_connection_transitions`, kiểm tra ẩn mật khẩu RTSP, cách ly lỗi đa luồng, tắt còi khi xác nhận/bỏ qua.
6. **Domain Adaptation Contracts (`test_domain_adaptation.py`):**
   - Toàn bộ 23 test (+ subtests) PASS: xác nhận không đảo ngược class mapping, không chấp nhận label rỗng làm negative approval, giữ cố định backbone/BN trong chế độ đóng băng, và không chọn mô hình khi thiếu số đo validation + video đầy đủ.

---

## 3. Root-Cause Diagnosis của Các Test Không Pass / Bị Chặn Môi trường (Batch 3 & Cohort)

Không có test nào trong Batch 3 bị sửa đổi hay vô hiệu hóa. Tất cả lỗi đều được truy vết đến đúng file, dòng code, và ngoại lệ thực tế từ `runs/week6_closure_20261205_ebf22804/p5_tests/env_blocked_probes.log`:

### 3.1. `tests/test_fix4_evidence_gates.py:31` — 2 Subtest Failures (`ENV_BLOCKED: SANDBOX_GIT_MSYS_IPC`)
- **Test:** `TestFix4EvidenceGates::test_clean_checkout_preserves_crlf_in_both_git_modes` (subtests `core_autocrlf='false'` và `core_autocrlf='true'`).
- **Exception:** `subprocess.CalledProcessError: Command '['git', 'clone', '--shared', '--no-checkout', 'D:\\DACN_NCKH', 'C:\\Users\\Admin\\AppData\\Local\\Temp\\...\\checkout']' returned non-zero exit status 128.`
- **Root Cause:** Trên Windows Sandbox hiện tại, tiến trình con Git/MSYS2 (`sh.exe`) bị chặn IPC (`NtCreateDirectoryObject` / `0xC0000022` / Win32 error 5) khi thực thi `git clone` nội bộ. Lưu ý rằng **9/10 test logic khác** trong cùng file `tests/test_fix4_evidence_gates.py` (kể cả `test_lf_conversion_is_detected_without_hash_fallback`, `test_pending_positive_gt_blocks_official_even_if_other_gates_pass`, `test_tracked_historical_output_is_rejected_without_writes`) đều **PASSED**.
- **Required Fix / Action:** Chạy xác minh trên QA host Windows không bị chặn sandbox MSYS2 IPC (không sửa test).

### 3.2. `tests/test_gt_studio_video.py:74` — 1 Failure (`ENV_BLOCKED: SANDBOX_LOOPBACK_SOCKET`)
- **Test:** `TestStudioVideo::test_streaming_range_and_path_traversal`
- **Exception:** `urllib.error.URLError: <urlopen error [WinError 10013] An attempt was made to access a socket in a way forbidden by its access permissions>`
- **Root Cause:** Sandbox chặn kết nối TCP loopback tới local HTTP test server trên `127.0.0.1` (`WinError 10013`). **5/7 test khác** trong `tests/test_gt_studio_video.py` (catalog isolation, frame stepping, missing/corrupt block, SHA mismatch, VFR PTS seek) đều **PASSED**.
- **Required Fix / Action:** Chạy trên QA host cho phép loopback socket `127.0.0.1`.

### 3.3. `tests/test_gt_studio_video.py:52` — 1 Skip (`ENV_MISSING_TOOL: FFMPEG_FFPROBE`)
- **Test:** `TestStudioVideo::test_real_vfr_fixture_uses_source_pts_and_exact_ordinal`
- **Reason Logged:** `SKIPPED [1] tests\test_gt_studio_video.py:52: FFmpeg/ffprobe unavailable for VFR integration fixture`
- **Root Cause:** `where ffmpeg` và `where ffprobe` đều trả Exit `1` trong môi trường hiện tại.
- **Required Fix / Action:** Cài đặt `ffmpeg` và `ffprobe` vào PATH trên QA host rồi chạy lại để đạt PASS thực sự (không coi SKIP là PASS).

### 3.4. `tests/test_week6_cohort.py` — 20 Tests Collected, `NOT_RUN` (`AWAITING_ISOLATED_QA_HOST`)
- **Collection Log:** `runs/week6_closure_20261205_ebf22804/p5_tests/cohort_collect.log` (20 tests collected in 0.24s, Exit `0`).
- **Reason Not Run:** Bộ test kiểm chứng chữ ký OpenSSH (`ssh-keygen -Y sign/verify`), symlink boundary và manifest cohort yêu cầu môi trường QA host cô lập được cấp quyền đầy đủ (đồng thời tránh sinh/chạm cấu hình khóa ngoài sandbox).
- **Status:** **`NOT_RUN / BLOCKED_QA_HOST`**.

---

## 4. Tuyên bố Trung thực về Phạm vi Kiểm thử (Audit Statement)

- **Đã đạt:** Targeted Week 6 / Temporal / MT4 / Camera / Dashboard regression **PASS 100% (`211 passed, 37 subtests passed, 0 failed, 0 skipped`)**.
- **Chưa đạt:** **Full Project Test Suite (`651` tests) chưa được chạy toàn bộ và không được tuyên bố `FULL SUITE PASS`** vì tồn tại 4 nhóm ràng buộc môi trường nêu tại Mục 3 (`git clone` sandbox IPC, loopback socket `WinError 10013`, thiếu `ffmpeg`/`ffprobe` trên PATH, và 20 test `test_week6_cohort.py` chờ QA host).
- **Không có thay đổi trái phép:** Không có file test hoặc mã nguồn nào bị sửa trong đợt kiểm toán `week6_closure_20261205_ebf22804` để làm đẹp kết quả.
