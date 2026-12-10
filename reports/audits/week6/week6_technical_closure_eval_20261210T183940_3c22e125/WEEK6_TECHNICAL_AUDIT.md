# WEEK 6 TECHNICAL AUDIT — `week6/technical-closure-20261208`

- **Repository:** `vietmaiquoc2k5-max/DACN_NCKH`
- **Audited Branch / HEAD:** `week6/technical-closure-20261208` @ `3c22e125d2786d1590feb8918c1c9d0e1740ff29`
- **Operational Scope:** Read-Only evaluation sau khi kích hoạt **STOP CONDITION** (workspace trước đó ở sai nhánh `fix/week6-eof-auditor-closure-20261208`, có 7 tệp untracked `cc/*.crdownload`, và nhánh `3c22e125` chưa nhận các fix EOF/CI từ nhánh `fix/week6`). Chủ dự án đã phê duyệt checkout sang `3c22e125` chỉ để ghi & push bộ báo cáo đánh giá này, giữ nguyên 100% source code/tests/GT.

---

## 1. Đánh giá chi tiết từng hạng mục kỹ thuật & khoa học (O2 & O3)

### A. EOF Auditor & Video Integrity (`PARTIAL` trên `3c22e125`)
- **Code hiện có trên `3c22e125`:** [scripts/audit_negative_video_technical_integrity.py](../../../scripts/audit_negative_video_technical_integrity.py) dừng ở commit `36e25c5b` — **chưa** có `43492525` và `68ed5b9d`.
- **8 lỗ hổng đã xác nhận trong `WEEK6_COMPLETE_CLOSURE_AUDIT_V4_20261210.md` còn tồn tại trên `3c22e125`:**
  1. Missing `ffmpeg`/`ffprobe` fallback có thể cho `NORMAL_EOF`.
  2. `ffprobe` exit `0` + JSON hợp lệ có thể bỏ qua `stderr`.
  3. `pts_monotonic` gán cứng `True` thay vì kiểm tra presentation-order frame PTS.
  4. Equal/exceeded frame counts thiếu đối soát decoded timeline duration vs stream duration.
  5. Seek tail không xác minh vị trí index frame thực tế sau `cap.set(CAP_PROP_POS_FRAMES, ...)`.
  6. `--no-probe` receipt thiếu trường EOF có thể mặc định `NORMAL_EOF`.
  7. Review SHA chỉ kiểm tra khi được cung cấp thay vì bắt buộc cho `VERIFIED_NEGATIVE`.
  8. Chỉ kiểm tra track video đầu tiên (`v:0` / `0:v:0`, mức P2).
- **Trạng thái dữ liệu 3 video lỗi forensic (`VN_NEG_10.mp4`, `VN_NEG_48.mp4`, `VN_POS_28.mp4`):** Đều fail strict FFmpeg `-xerror` (`rc=3199971767`) với lỗi `Invalid NAL unit size` / AVCC. Ngoài ra, 177-video Windows CMD batch (`174 OK / 3 DECODE_ERROR`) thiếu CSV nên 3 tên file CMD vẫn **`UNKNOWN / NOT_VERIFIED`**.

### B. Ablation & Experimental Readiness (`NOT_RUN` khoa học; Guard `IMPLEMENTED`/`TESTED`)
- `scripts/run_week6_ablation.py` & `tests/test_week6_ablation_execution_guard.py` thực thi cơ chế fail-closed: từ chối chạy khi Validation Gate `BLOCKED` hoặc `--split test` (exit `1`), chỉ cho phép `--dry-run` (9 cấu hình: `image_size`, `confidence`).
- Các trục `K/N` và `day/night` chưa thể chạy khoa học do `phase_3_eligible = false` và thiếu `day/night` ground truth / strata đã được con người duyệt.

### C. MT1–MT5 & Scientific Gate (`BLOCKED`)
- **Scientific Gate:** `0/5` Validation positive agreed (`WORKSHEET_ID_COLLISION` trên `POS_07/08/17/18`: `events.jsonl` khớp AVI trong `datasets/test_videos/pos/` mà worksheet gán sang `VN_POS_{07,08,17,18}.mp4` gây overrun `+6.40s` và `+15.093911s`), `0/13` Validation negative verified (`VN_NEG_48` lỗi AVCC sau `2533/8445`; 11 clip sạch `5,011.79s` lệch `reported_frames` +2..+6; tổng pool sạch tối đa `1.4019h`), **`0.0 / 18,000s` admissible exposure**, **`FAR = UNDEFINED`**, **`phase_3_eligible = false`**, **`OP = PROVISIONAL`**.
- **VN Labeled Frames:** `3,121` frames (`143` video IDs, `1,222` nonempty labels) đạt về số lượng thô `>= 1,000`, nhưng **`0%` dual-human cross-review signer 2** (cần `>= 313` frames).
- **D-Fire:** Bản vật lý có `2,547` cặp trùng SHA Train/Val *(trên nhánh `optimization/firewatch-v2` @ `3a7241d6`, Cohort B+ `9,325/1,790/4,306` đã preflight PASS ở trạng thái `READY_AWAITING_APPROVAL`, chờ chữ ký chủ dự án)*.
- **MT2:** Mới xác minh `2/4` kiến trúc (`yolov8n` 3 seed `0.76670±0.00051`, `yolo11n` 2 seed `0.76856±0.00038`); thiếu `10` runs (`yolo11n_42`, `yolov8s x3`, `yolo11s x3`, `rtdetr x3`), `B1` chuẩn hóa mới chạy static (`use_motion=False`, F1 `0.02314`, FPR âm `97.21%`), `B2` thiếu checkpoint `mobilenetv3_b2.pt`.
- **MT3:** `BLOCKED` do Gate `BLOCKED` & `FAR = UNDEFINED`.
- **MT4:** `FAIL` trên pilot seed 42 (`strategy_c_best.pt` `356a288f...`: Replay 20% `+1.58 pp` VN / `-3.05 pp` D-Fire so với yêu cầu `+>= 5 pp` VN / `<= 2 pp` quên); seeds `123/456` & Independent Test `NOT_RUN`.
- **MT5:** Xem chi tiết tại `WEEK6_EXPORT_PARITY_REPORT.md` & `WEEK6_BENCHMARK_REPORT.md`.

---

## 2. Bảng tổng hợp O3 — Phân biệt trạng thái Kỹ thuật vs Khoa học (`3c22e125`)

| Hạng mục | Tiêu chí | Bằng chứng | Trạng thái | Thiếu gì |
|---|---|---|---|---|
| **EOF Auditor** | Phân loại EOF đúng | `36e25c5b` trên `3c22e125` + đối chiếu Audit V4 (`68ed5b9d` ở `fix/week6`) | **PARTIAL** | Chưa đưa `68ed5b9d` (đóng 7 lỗi P1 EOF) vào nhánh này + unit test `ffprobe` exit-0 stderr + track selection P2 |
| **Ablation** | Đúng protocol | `run_week6_ablation.py`, `test_week6_ablation_execution_guard.py`, `dry-run` 9 runs | **NOT_RUN** *(Guard: **PASS**)* | Mở Scientific Gate (`phase_3_eligible=true`) & metadata `day/night` hợp lệ |
| **Export** | Backend inference thật | `week6_export_parity_receipt_20261208.json` (`48/48` ONNX/OV CPU) | **PARTIAL** | ORT CUDA (`.venv` thiếu packages), OpenVINO GPU & TensorRT FP16 `BLOCKED_ENVIRONMENT` |
| **Benchmark** | Đúng quy trình đo | `week6_runtime_benchmark_receipt_20261208.json` (4 AVI batch=1) | **PARTIAL** *(Under target)* | M0 4-stream CUDA `4.42–4.48 < 15 FPS`, OV CPU `3.38–3.43 < 5 FPS`; RTSP vật lý thật `NOT_RUN` |
| **Error Analysis** | `>= 50` ứng viên, provenance | `failure_catalog_validation_20261208.json` (`60/60` valid M0 `f3631798...`, `0/50` verified) | **BLOCKED** | Con người duyệt `>= 50/60` ca, xử lý `14` ca hold PTS (`ERR_027..057`), bổ sung FN |
| **Regression** | Test suite | `week6_full_regression_receipt_20261208.json` (`ed2acb5f`: `110/110` targeted; `1030/11/5` broad) | **PARTIAL** *(Broad `FAIL` trên `3c22e125`)* | `11` fails Windows symlink/open-handle chưa fix trên `3c22e125` (`eb813a6c` nằm ở `fix/week6`), thiếu Linux CI xanh trên `3c22e125` |
| **Scientific Gate** | Điều kiện dữ liệu/GT | `0/5` pos agreed, `0/13` neg verified, `0.0/18,000s`, `FAR=UNDEFINED` | **BLOCKED** | Chốt `POS_07/08/17/18`, loại `VN_NEG_48`, thêm `>= 3.60h` Val âm sạch, ký 2 người thật, trust root policy |
