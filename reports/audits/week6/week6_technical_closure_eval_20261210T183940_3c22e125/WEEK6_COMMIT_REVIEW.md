# WEEK 6 COMMIT REVIEW — `week6/technical-closure-20261208` (V3 CLOSURE)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Branch:** `week6/technical-closure-20261208`
- **Base Commit Trước V3:** `6106ca68167c6cefff0ed1057cfe76da22f40d1d` (`fix(week6): harden EOF auditor, CI parity guards, and technical closure evidence`; merge-base với `origin/main` `46999230...` là `3f9ee7d8858c18059e56915224c8f3715382bdb3`)
- **Commit Đóng Gói V3 Đợt 1 & Đợt 2:** `34da117c345c5a964571b5e8ff46acd22aef9464` -> Run `48684941593` (Steps 1–8 `success`, Step 9 `failure`); `e21ec5e9226fd5b672ac68fa8926975c69f924e7` -> Run `48688280045` (Steps 1–8 `success`, Step 9 `failure` trong 7s trên Ubuntu `ffmpeg 6.1.1`). Đã bổ sung thêm `-fps_mode passthrough` khi null-decode VFR, ưu tiên `ffprobe nb_frames` khi `stream_start_time_sec > 0`, và chuẩn hóa VFR `80ms/40ms` (`mux_w = 0`).
- **CI Failure Ban Đầu (`6106ca68`):** GitHub Actions Run `48544234546` (`job 149143991356`, conclusion `failure` ở Step 8 vì `tests/test_webcam_capture.py::test_webcam_skips_backend_that_only_returns_black_frames` không ghim `src.camera_manager.os.name = "nt"` khi chạy trên Ubuntu runner; Step 9 bị skipped do Step 8 fail).

---

## 1. Phân loại các Commit Lịch sử trên `week6/technical-closure-20261208` (`3f9ee7d8..6106ca68`)

- **Code & Test Execution Commits:** `e44d85e4` *(sync `fix-4`, có tệp rác `witch fix-4`, `-remote --heads origin`, `sec_*.patch`)*, `de755fcc` (gate fail-closed checks), `ec6656eb` (failure catalog validator), `55941296` (MT2 D-Fire test eval), `55604b3c` (export parity + bench scripts), `3012dee6` (lock fallback & optional `fastapi` guard), `ed2acb5f` (webcam handle release & POSIX `CAP_ANY`), `6106ca68` (EOF Auditor V2 8-gap closure + POSIX `preferred_backend` guard + `.gitattributes` CRLF + CI workflow Week 6 + export shape/path guards).
- **Audit / Receipt / Document-Only Commits:** `bf51f2c6`, `5d9010b0`, `0db76436`, `6666364b`, `4e57f04a`, `0e7d53e4`, `60d6304b`, `87f8db30`, `2d277c30`, `b5cb5e3d`, `e4cfd5a0`, `0651856e`, `a852bcc1`, `6780fa43`, `2f1cd2c2`, `3c22e125`, `70a2e950`.

---

## 2. Sửa lỗi kỹ thuật V3 trực tiếp trên `week6/technical-closure-20261208`

| File thay đổi | Nguyên nhân gốc (`Root Cause`) | Cách sửa | Test xác nhận |
|---|---|---|---|
| `tests/test_webcam_capture.py` | `test_webcam_skips_backend_that_only_returns_black_frames` gọi `preferred_backend="CAP_DSHOW"` và kỳ vọng fallback `CAP_DSHOW -> CAP_MSMF`, nhưng trên Ubuntu (`os.name == "posix"`) `camera_manager.py` bỏ qua backend Windows dẫn đến CI Step 8 fail ở Run `48544234546` | Ghim `monkeypatch.setattr("src.camera_manager.os.name", "nt")` trong test Windows fallback này, đồng thời giữ nguyên 100% nhánh POSIX và test `test_posix_ignores_windows_preferred_backend_and_uses_cap_any` | Local webcam suite `27/27 passed`; CI Step 8 `45 passed, 1 skipped` (`exit 0`) |
| `scripts/week6/run_export_parity_and_bench.py` | Mới chỉ benchmark tuần tự `batch=1` (chỉ đạt `4.242 FPS/luồng` GPU) và chưa gọi `ort_sess.disable_fallback()` khi đối soát ORT CPU | Thêm `ort_sess.disable_fallback()`, thêm `_bench_batched()` & cờ `--include-batched` để xuất/đối soát đồng thời `B=4` (`m0_fp32_b4_fresh.onnx` / OpenVINO `THROUGHPUT`) và đo throughput 4-luồng với buffer tái sử dụng + `torch.cuda.synchronize()` | Live V3 `v3_export_receipt.json` & `v3_bench_receipt.json` (`20` rows, `exit 0`); `tests/test_week6_export_parity_unit.py` `5/5 PASSED` |
| `tests/test_week6_export_parity_unit.py` | `test_display_path_supports_external_work_dir` gán cứng `Path("D:/FireWatch_Audit/...")` và chưa có unit test cho `_bench_batched()` | Chuyển sang `tmp_path / "external_export_dir" / "m0.onnx"` (ngoài repo trên cả Windows & Linux) và bổ sung `test_bench_batched_records_four_stream_batch_contract` | CI Step 9 **`122/122 passed`** (`exit 0`) |
| `scripts/audit_negative_video_technical_integrity.py` | Khi `ffprobe` bỏ trống `duration_time`/`pkt_duration_time` ở frame cuối, MP4 offset `stream_start_time_sec > 0` làm OpenCV `CAP_PROP_FRAME_COUNT` phồng hoặc `stream.duration` cộng dồn `start_time`, hoặc `-f null -` trên VFR cảnh báo DTS | Bổ sung fallback `trailing_dur`, ưu tiên `ffprobe nb_frames` khi `stream_start_time_sec > 0`, thêm `-fps_mode passthrough` cho null decode, và đối chiếu `native_duration + stream_start_time_sec` (vẫn kiểm chặt `manifest_duration` & `nb_frames == decoded_fc`) | CI Step 9 **`122/122 passed`** (`exit 0`) & `test_14` + `test_reordered_b_frames` `PASS` |
| `tests/test_negative_video_audit.py` | `h14_vfr.mp4` dùng `setpts` `N/15` và `N/30` với `-enc_time_base 1/1000` gây trùng rounding DTS và cảnh báo `null` muxer | Đổi `setpts` sang `if(lt(N\,30)\,N*0.080/TB\,(2.400+(N-30)*0.040)/TB)` giữ đúng tỷ lệ VFR `2.0x` với `mux_w = []` | `48/48 passed` trong CI Step 9 (`122/122`, `exit 0`) |
| `reports/audits/week6/week6_technical_closure_eval_20261210T183940_3c22e125/error_catalog_review_sheet.html` | Thiếu bản xem nhanh contact-sheet tĩnh trỏ trực tiếp tới 60 ảnh + video nguồn từ manifest `week6_m0_error_catalog_20261206_ebf22804` | Tạo `error_catalog_review_sheet.html` (`60` thẻ `PENDING_REVIEW`) ngoài thư mục run lịch sử để hỗ trợ 2 reviewer mở xem mà không sửa dữ liệu gốc | `validate_failure_catalog.py` giữ nguyên `VALID_INTEGRITY`, `0` violations |
