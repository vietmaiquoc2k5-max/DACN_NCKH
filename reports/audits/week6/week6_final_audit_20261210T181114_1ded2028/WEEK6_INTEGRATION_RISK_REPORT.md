# WEEK 6 BRANCH INTEGRATION RISK REPORT (SECTION 13)

- **Audit Date:** 2026-12-10 UTC+7
- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Reference Main:** `origin/main` @ `469992308dae646d37ae2036fb9741ec5338d02e`

---

## 1. Cấu trúc phân nhánh & Divergence thực tế

| Nhánh đối chiếu | HEAD SHA | Merge-base vs `main` | Ahead / Behind `main` | Tình trạng tích hợp |
|---|---|---|---|---|
| `origin/week6/technical-closure-20261208` | `3c22e125d2786d1590feb8918c1c9d0e1740ff29` | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `23 ahead / 20 behind` | Phân nhánh từ `a852bcc1` với +3 commit báo cáo (`6780fa43`, `2f1cd2c2`, `3c22e125`) — KHÔNG có fix EOF `68ed5b9d` hay fix CI `dba26bed` |
| `origin/fix/week6-eof-auditor-closure-20261208` | `1ded2028640750f20ece560c75c38929c622b0ff` | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `37 ahead / 20 behind` | Chứa toàn bộ `43492525`, `f6cfc893`, `68ed5b9d`, `eb813a6c`, `dba26bed`, +7 gói P0/P1 audit đến `1ded2028` |
| `origin/optimization/firewatch-v2` | `2f9a90ef7ad7d41480d201cd7d04fdd7cde638bd` | `5bebec60323445f3970b367fc8889eb4d314c1d0` | `16 ahead / 7 behind` | V2.3 profiler, fix `take_retired_track_ids`, `human_data_review`, `dfire_training_readiness` (V1.0–V1.4 + Option B cohort) |
| `origin/audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `e1a48f2a...` | `0 ahead / 28 behind` | Đã merge trong `main` |
| `origin/publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` | `7d6cb0ac...` | `0 ahead / 62 behind` | Đã merge trong `main` |
| `origin/release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` | `dd46fc22...` | `0 ahead / 86 behind` | Đã merge trong `main` |
| `origin/sync/fix4-all-files-20261207` | `60d6304b13be17b339a5832faee59c09f7e31924` | `3f9ee7d8...` | `8 ahead / 20 behind` | Tổ tiên của nhánh closure Week 6 |

- Hai nhánh Week 6 chia tay nhau tại `a852bcc15b9cb60c10395612632583601d239816`: `technical-closure` rẽ theo `6780fa43..3c22e125` (+3 commits), còn `fix/week6` đi trước 17 commits (`43492525..1ded2028`) và chỉ có thể chứa `12` file code/test khác biệt so với `technical-closure`:
  `.gitattributes`, `.github/workflows/ci.yml`, `scripts/audit_negative_video_technical_integrity.py`, `scripts/week6/benchmark_local_pipeline.py`, `scripts/week6/run_export_parity_and_bench.py`, `src/camera_manager.py`, `tests/test_negative_video_audit.py`, `tests/test_validation_gate.py`, `tests/test_webcam_capture.py`, `tests/test_week6_export_evidence.py`, `tests/test_week6_gate_fail_closed.py`, `tests/test_week6_m0_catalog_rebuild.py`.

---

## 2. Xung đột file & Logic giữa `main`, `fix/week6` và `optimization/firewatch-v2`

| Vùng rủi ro | Các nhánh đụng độ | Bản chất xung đột / Nguy cơ runtime | Khuyến nghị xử lý |
|---|---|---|---|
| **`src/camera_manager.py` & `tests/test_webcam_capture.py`** | `main` vs `fix/week6` (`f6cfc893`) vs `optimization` (`9aa21e6e`) | **XUNG ĐỘT BA CHIỀU (HIGH RISK):** `main` mang code V2.3 + thay đổi upload/API (`src/camera_manager.py` diff 922 dòng so với `HEAD`); `fix/week6` thêm `_windows_capture_platform()` & fix `cap.release()`; `optimization` cũng sửa `_windows_capture_platform()` + thêm `self.tracker.take_retired_track_ids()` (`src/bytetrack_adapter.py`). Nếu merge thô từ `fix/week6` sẽ làm mất V2.3 hoặc xóa nhầm hàm của `main`. | **KHÔNG merge nguyên nhánh.** Lấy `main` làm gốc (hoặc nhánh tích hợp tạo mới từ `main`), port thủ công patch `f6cfc893` (webcam POSIX fallback + `finally: release()`) và patch `take_retired_track_ids()` từ `optimization`, sau đó chạy `test_webcam_capture.py` + `test_camera_tracker_isolation.py`. |
| **`src/video_upload.py` & `tests/test_safe_video_upload.py`** | `main` vs `fix/week6` & `optimization` | Hai file này đã được merge vào `main` (`46999230`) SAU merge-base `3f9ee7d8` và `5bebec60`. Vì vậy khi nhìn diff `main..HEAD` hoặc `main..optimization` thấy hiển thị `-146/-126` lines xóa nếu so chiều ngược. | Nếu tạo candidate branch, bắt buộc nhánh nền phải xuất phát từ **`main` (`46999230`)** để không vô tình xóa module upload video của `main`. |
| **EOF Auditor & Gate Tests (`scripts/audit_negative_video_technical_integrity.py`, `tests/test_validation_gate.py`, `.github/workflows/ci.yml`, `pytest.ini`)** | `fix/week6` (`68ed5b9d`, `eb813a6c`, `dba26bed`) vs `technical-closure` (`43492525`) | `technical-closure` có bản EOF auditor cũ (`43492525`) mang 8 blocker của Audit V4. `fix/week6` (`68ed5b9d`) đã đóng P1 #1–#7; `dba26bed` thêm marker `private_catalog` để CI Linux không fail vì thiếu artifact local của M0. | Cherry-pick bản mới hơn từ `fix/week6` (`68ed5b9d` + `eb813a6c` + `dba26bed` + `.gitattributes` từ `f6cfc893`), KHÔNG lấy bản cũ từ `technical-closure`. |
| **`src/config.py`, `src/detector.py`, `src/temporal_verifier.py`, `src/onnx_cpu_model.py`, `src/week7_api.py`** | `main` vs `HEAD` (`fix/week6`) | Xuất hiện trong `MAIN_VS_HEAD_SHARED_CODE`: do `main` đã tiến 20 commits so với merge-base `3f9ee7d8`. Phần lớn là thay đổi ở `main` (`integration/week7-v23-final`), cần giữ nguyên tính năng `main` và chỉ mang các script/module Tuần 6 mới (`scripts/week6/*`, `src/week6_*`) sang. | Rà soát `git diff 3f9ee7d8..main` vs `3f9ee7d8..HEAD` trước khi cherry-pick vào nhánh tích hợp. |

---

## 3. Tệp rác / Bất thường trong cây Git (`ac2ad282` / `e44d85e4`)

Kiểm tra trực tiếp `git ls-tree HEAD` và `git log --all --stat`:
1. **`-remote --heads origin`** (blob `cc43a196718b20bde3e52dddb86941e01832615a`) và **`witch fix-4`** (blob `cc43a196718b20bde3e52dddb86941e01832615a`): Tracked ở thư mục gốc của cả `fix/week6`, `week6/technical-closure-20261208` và `sync/fix4-all-files-20261207`. Cả 2 là bản sao y hệt 17,499 bytes phần help của trình xem trang `less` (`SHA-256: 58e245fe68fbb2e6c34c061a796c031a29d538158549c13438b63c52e82bb952`), phát sinh từ lỗi gõ lệnh trong commit `ac2ad282` / `e44d85e4`.
2. **`sec_ci.patch` (57 lines), `sec_f1.patch` (3,621 lines), `sec_f1_staged.patch` (0 lines), `sec_tests.patch` (2,235 lines), `sec_validate.patch` (1,329 lines)**: Tổng 7,242 dòng patch tạm được add vào commit `ac2ad282` & `e44d85e4` (`2026-12-07`).

**Đánh giá nguy cơ:** Những file này tạo rác cấu trúc root, gây khó đọc tên file bắt đầu bằng dấu `-` trên shell (`-remote --heads origin`), và không có vai trò thực thi. Khi thực hiện tích hợp selective sang `main`, **cần loại trừ** các commit rác hoặc chủ động `git rm` chúng trên nhánh tích hợp mới (KHÔNG `rebase`/`filter-repo` viết lại lịch sử nhánh cũ của thành viên khác).
