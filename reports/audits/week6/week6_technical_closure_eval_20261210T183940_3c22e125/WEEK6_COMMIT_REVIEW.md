# WEEK 6 COMMIT REVIEW — `week6/technical-closure-20261208`

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208`
- **Base Audit HEAD:** `70a2e95061e698d8353ce966ba4d4173efcc0aad` *(parent `3c22e125d2786d1590feb8918c1c9d0e1740ff29`; merge-base với `origin/main` `46999230...` là `3f9ee7d8858c18059e56915224c8f3715382bdb3`)*

---

## 1. Phân loại các Commit Lịch sử trên `week6/technical-closure-20261208` (`3f9ee7d8..70a2e950`)

- **Code & Test Execution Commits (`IMPLEMENTED` / `TESTED`):** `e44d85e4` *(sync `fix-4`, có tệp rác `witch fix-4`, `-remote --heads origin`, `sec_*.patch`)*, `de755fcc` (gate fail-closed checks), `ec6656eb` (failure catalog validator), `55941296` (MT2 D-Fire test eval), `55604b3c` (export parity + bench scripts), `3012dee6` (lock fallback & optional `fastapi` guard), `ed2acb5f` (webcam handle release & POSIX `CAP_ANY`).
- **Audit / Receipt / Document-Only Commits:** `bf51f2c6`, `5d9010b0`, `0db76436`, `6666364b`, `4e57f04a`, `0e7d53e4`, `60d6304b`, `87f8db30`, `2d277c30`, `b5cb5e3d`, `e4cfd5a0`, `0651856e`, `a852bcc1`, `6780fa43`, `2f1cd2c2`, `3c22e125`, `70a2e950`.

---

## 2. Sửa lỗi kỹ thuật V2 thực hiện trực tiếp trên `week6/technical-closure-20261208` (không cherry-pick từ nhánh khác)

| File thay đổi | Nguyên nhân gốc (`Root Cause`) | Cách sửa | Test xác nhận |
|---|---|---|---|
| `scripts/audit_negative_video_technical_integrity.py` | Bản cũ (`36e25c5b`) bỏ qua `decoder_errors` khi `diff <= 0`, nuốt timeout FFmpeg bằng `except Exception: pass`, thiếu `ffprobe` `-show_frames` PTS/duration check, thiếu fail-closed khi thiếu tool / `ffprobe` `stderr` != rỗng, cho phép `--no-probe` mặc định `NORMAL_EOF` và `VERIFIED_NEGATIVE` không bắt buộc review SHA-256 | Triển khai `StreamProbeResult`, `_run_subprocess_with_cleanup`, `_inspect_with_ffprobe` (tách container vs stream duration, DTS/presentation PTS monotonicity, VFR cadence, selected stream index, fail on non-empty `stderr`), `_run_ffmpeg_decode_audit` (`-err_detect +explode -xerror`, phân tách benign null-muxer DTS warning vs decode errors), `probe_video_stream_detailed`, strict schema v2 `--no-probe`, bắt buộc SHA review, từ chối ghi vào `datasets/`, default `--output-dir` theo timestamp | `tests/test_negative_video_audit.py`: **`48/48 passed`** (exit `0`, `26.40s`) |
| `tests/test_negative_video_audit.py` | Mới có `26` test cũ, chưa kiểm chứng FFmpeg timeout, AVCC bad NAL, concealed P-frame, `ffprobe` exit-0 + `stderr`, missing tools, B-frame PTS, VFR, non-zero `start_time`, 1-frame, missing/0-byte, hash immutability | Bổ sung `TestHardenedForensicEOFRequirements` (`22` test cases mới), giữ nguyên 100% `26` test gốc | **`48/48 passed`** (exit `0`) |
| `src/camera_manager.py`, `tests/test_webcam_capture.py`, `tests/test_webcam_capture_regression.py` | Trên POSIX (`os.name != "nt"`), `open_opencv_capture` vẫn nhận `preferred_backend="CAP_DSHOW"/"CAP_MSMF"`, và 2 test OpenCV 5 Windows trong `test_webcam_capture.py` không ghim `os.name == "nt"` | Lọc `CAP_DSHOW`/`CAP_MSMF` khi `os.name != "nt"` trong `src/camera_manager.py`; ghim `monkeypatch.setattr("src.camera_manager.os.name", "nt")` trong 2 test OpenCV 5 Windows; thêm test POSIX `preferred_backend="CAP_DSHOW"` trong `test_webcam_capture_regression.py` | Targeted `232 passed, 2 skipped` (exit `0`) |
| `.gitattributes` | `handoff/week5/dataset_manifest.json` (`b72e210b...`) & `data/negative_videos_manifest.json` (`5ba1855d...`) lưu LF trong index nhưng `test_manifest_hashes_match` kiểm SHA CRLF -> rủi ro fail khi checkout trên Linux CI | Khai báo `text eol=crlf` cho 2 file manifest (không sửa byte nội dung hoặc GT/membership) | `TestWeek6ExperimentProtocol::test_manifest_hashes_match` `PASS` |
| `scripts/week6/run_export_parity_and_bench.py`, `tests/test_week6_export_parity_unit.py` | `_compare_outputs` crash `ValueError` khi khác shape (`(1,6,8400)` vs `(1,6,3549)`); `relative_to(ROOT)` crash nếu `--work-dir` nằm ngoài repo | Xử lý shape mismatch trả `parity_pass_fp32=False` kèm metadata shape; thêm `_display_path`; viết `4` unit test cho wrong shape, swapped class mapping, shifted box, different NMS IoU & external work-dir | `tests/test_week6_export_parity_unit.py` **`4/4 passed`**; live `--work-dir` ngoài repo **`exit 0`** |
| `.github/workflows/ci.yml` | Workflow CI chưa chạy push/PR trên `week6/technical-closure-20261208` và chưa chạy suite EOF/Parity/Guard mới | Thêm `week6/technical-closure-20261208` vào `on.push.branches` và bước chạy 9 file test Week 6 cốt lõi (không xóa hay skip test nào) | Targeted suite cục bộ **`232 passed, 2 skipped`** (exit `0`) |
