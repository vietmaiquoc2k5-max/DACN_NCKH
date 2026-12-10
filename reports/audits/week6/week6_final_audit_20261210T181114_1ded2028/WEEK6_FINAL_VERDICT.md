# KẾT LUẬN NGHIỆM THU ĐỘC LẬP TUẦN 6 — FIREWATCH (WEEK 6 FINAL VERDICT)

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Audited Commit (`fix/week6-eof-auditor-closure-20261208`):** `1ded2028640750f20ece560c75c38929c622b0ff`
- **Audited Main (`origin/main`):** `469992308dae646d37ae2036fb9741ec5338d02e`
- **Audited Technical Closure (`origin/week6/technical-closure-20261208`):** `3c22e125d2786d1590feb8918c1c9d0e1740ff29`
- **Audited Optimization (`origin/optimization/firewatch-v2`):** `2f9a90ef7ad7d41480d201cd7d04fdd7cde638bd`

---

## 1. Phán quyết chính thức theo từng hạng mục (Mục 16)

*(Chỉ sử dụng từ khóa hợp lệ: `PASS`, `PARTIAL`, `FAIL`, `BLOCKED`, `NOT_RUN`, `NOT_VERIFIED`, `PROVISIONAL`)*

| Hạng mục | Verdict chính thức | Lý do tóm tắt |
|---|---|---|
| **Engineering closure** | **`PARTIAL`** | Công cụ EOF hardening (`68ed5b9d`), fail-closed Gate/Ablation guards, failure catalog validator, ONNX/OV/CUDA parity và local regression (`1,061 passed / 0 failed` với `16` skips môi trường) đã có trên `fix/week6`; nhưng chưa tích hợp vào `main`, MT2/MT5 chưa đủ phần cứng/kiến trúc, và còn rác nhánh. |
| **Scientific acceptance** | **`BLOCKED`** | `phase_3_eligible = false`. Validation Gate `BLOCKED`: `0/5` positive agreed (`WORKSHEET_ID_COLLISION`), `0/13` negative verified (`0.0/5.0h` admissible, `VN_NEG_48` hỏng), `FAR = UNDEFINED`, `0/50` error catalog verified. |
| **MT1 (Dữ liệu & GT)** | **`BLOCKED`** | Đạt số lượng khung hình VN (`3,121` frames, `1,222` nhãn), nhưng thiếu hoàn toàn dual-human review (`0%` signer 2), `0.0/5.0h` negative admissible, `VN_NEG_48` corrupt, `POS_07/08/17/18` ID collision, `177` CMD 3 lỗi chưa rõ tên (`NOT_VERIFIED`), và `2,547` exact SHA overlap D-Fire. |
| **MT2 (Bộ phát hiện & Baseline)** | **`PARTIAL`** | Mới có `2` kiến trúc (`yolov8n` 3/3 seed = `0.76670±0.00051`, `yolo11n` 2/3 seed = `0.76856±0.00038`) đạt `>=0.75` lịch sử; thiếu `10` run (`yolo11n_42`, `yolov8s x3`, `yolo11s x3`, `rtdetr x3`), `B1` chuẩn hóa mới chạy static (`F1=0.02314`), `B2` thiếu weights. |
| **MT3 (Temporal & FAR)** | **`BLOCKED`** *(OP: **`PROVISIONAL`**)* | `TemporalVerifier` & `week6_event_metrics` đã triển khai và qua test unit; nhưng `FAR = UNDEFINED` do `0.0h` admissible exposure và Operating Point `(0.35, k=3, N=8)` mới là `PROVISIONAL`. |
| **MT4 (Thích nghi miền)** | **`FAIL`** | Pilot seed 42 fail cả 2 ngưỡng (`Replay 20%` chỉ đạt `+1.58 pp` VN vs `>=+5 pp`, và `-3.05 pp` D-Fire vs `>=-2 pp`); seed 123/456, Independent Test và video evaluation `NOT_RUN`. |
| **MT5 (Triển khai & Hiệu năng)** | **`PARTIAL`** | ONNX CPU, OpenVINO CPU và isolated ORT CUDA `1.20.2` đạt parity `48/48`; nhưng M0 AVI 4 luồng chưa đạt KPI (`CUDA 4.42–6.33 < 15 FPS`, `OV CPU 3.38–3.43 < 5 FPS`), TensorRT & OV GPU `BLOCKED`, V2.3 soak `23.022 FPS` dùng checkpoint unprovenanced `b9163379...` & có tăng RAM (`2,855->2,912 MiB`), RTSP vật lý thật `NOT_RUN`. |
| **Training readiness** | **`PARTIAL`** | Đã có pipeline `train_benchmarks.py` & hardening V1.0–V1.4 + Option B cohort trên `optimization/firewatch-v2` (`2f9a90ef`), nhưng dataset D-Fire `2,547` overlap + VN provenance + Gate `BLOCKED` chưa được chủ dự án phê duyệt chốt cohort. |
| **Deployment readiness** | **`PARTIAL`** | Dashboard/API/CameraManager/Telegram/Docker đã có; tuy nhiên code mới trên `main` (`video_upload.py` / V2.3), `fix/week6` (webcam/EOF/CI), và `optimization` (`take_retired_track_ids`) chưa hợp nhất; `.venv` mặc định thiếu `onnx`/`onnxruntime`/`openvino`/`fastapi`; chưa có soak RTSP vật lý 4+ camera bằng checkpoint được duyệt. |
| **Gate readiness** | **`BLOCKED`** | Script & test fail-closed đạt kỹ thuật (`PASS` test), nhưng dữ liệu đầu vào vi phạm ở mức P0 (`0/5` pos, `0/13` neg, `0/18,000s`, thiếu trust root/lineage/attestations) nên Gate buộc giữ **`BLOCKED`**. |

---

## 2. Trả lời trực diện 8 câu hỏi cốt lõi (Final Objectives)

1. **Commit thật mới nhất của từng nhánh là gì?**
   - `origin/main`: `469992308dae646d37ae2036fb9741ec5338d02e`
   - `origin/week6/technical-closure-20261208`: `3c22e125d2786d1590feb8918c1c9d0e1740ff29`
   - `origin/fix/week6-eof-auditor-closure-20261208`: `1ded2028640750f20ece560c75c38929c622b0ff`
   - `origin/optimization/firewatch-v2`: `2f9a90ef7ad7d41480d201cd7d04fdd7cde638bd`
   - `origin/sync/fix4-all-files-20261207`: `60d6304b13be17b339a5832faee59c09f7e31924`
   - `origin/audit/week6-human-review-20261206`: `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` (ancestor of `main`)
   - `origin/publish/week6-hardening`: `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` (ancestor of `main`)
   - `origin/release/week6-engineering-selective`: `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` (ancestor of `main`)
2. **Các fix trên nhánh Week 6 có thực sự giải quyết 8 lỗi EOF của Audit V4 không?**
   - Commit `68ed5b9d` trên `fix/week6-eof-auditor-closure-20261208` **ĐÃ ĐÓNG 7/7 LỖI P1** (#1 missing tool fallback, #2 ffprobe stderr ignore, #3 hardcoded `pts_monotonic`, #4 missing duration check vs container padding, #5 unverified tail seek, #6 `--no-probe` default `NORMAL_EOF`, #7 optional review SHA). Còn #8 (P2 cố định track `0:v:0`), thiếu 1 unit test mock `ffprobe` exit-0 + non-empty `stderr`, và một edge case nhỏ ở `L1074` nếu `stream_duration <= 0`. Ngược lại, `origin/week6/technical-closure-20261208` (`3c22e125`) và `origin/main` (`46999230`) **VẪN CHƯA CÓ** các bản vá `68ed5b9d` này.
3. **Validation Gate và dữ liệu MT1 có đủ điều kiện mở Phase 3 chưa?**
   - **CHƯA (`BLOCKED` / `phase_3_eligible = false`).** `0/5` positive agreed (`WORKSHEET_ID_COLLISION`), `0/13` negative verified, `0.0/5.0h` admissible exposure (`FAR = UNDEFINED`). Không được chạy MT3 FAR hoặc Phase 3 ablation.
4. **MT2–MT5 đạt hay chưa đạt so với đề cương NCKH?**
   - **CHƯA ĐẠT ĐẦY ĐỦ:** MT1 `BLOCKED`, MT2 `PARTIAL` (2/4 kiến trúc, thiếu 10 runs + B1 motion + B2 weights), MT3 `BLOCKED`, MT4 `FAIL` trên pilot seed 42, MT5 `PARTIAL` (M0 AVI 4 luồng dưới ngưỡng GPU >=15 / CPU >=5, physical RTSP `NOT_RUN`).
5. **Ablation và Error Catalog ≥50 cases đạt chưa?**
   - **CHƯA:** Scientific Ablation `NOT_RUN` (bị guard khóa hợp lệ do Gate `BLOCKED`), Error Catalog `BLOCKED` (`0/50` human-verified trong 60 candidates, kèm 14 PTS holds `ERR_027..057`).
6. **Regression và Export Parity đạt ở phạm vi nào?**
   - **Regression (`PARTIAL`):** Chạy live trên code/test `634563bf`/`1ded2028` đạt `313/0/11` (targeted, exit `0`), `53/0/1` (CI Step 7, exit `0`), và `1,061 passed / 0 failed / 16 skipped / 14 deselected` (full non-hardware/non-private-catalog, exit `0`). Bị giới hạn do 12 skip quyền Windows (`WinError 1314/5/32`), 4 skip thiếu `fastapi`, và 14 deselected (`hardware`/`external`/`stability`/`private_catalog`). CI `main` `48039929536` vẫn `FAIL`; cần kiểm chứng Linux CI sau tích hợp.
   - **Export Parity (`PARTIAL`):** ORT CPU `1.20.1`, OpenVINO CPU `2024.6.0` và isolated ORT CUDA `1.20.2` PASS `48/48` frames (`42/42` dets, IoU `>=0.999997`). TensorRT FP16 và OpenVINO GPU `BLOCKED_ENVIRONMENT`. `.venv` mặc định thiếu `onnx`/`onnxruntime`/`openvino`/`tensorrt`.
7. **Nhánh nào có xung đột hoặc không nên tích hợp thẳng?**
   - **KHÔNG merge nguyên nhánh `week6/technical-closure-20261208`, `fix/week6-eof-auditor-closure-20261208` hay `optimization/firewatch-v2` vào `main`.** Rủi ro xung đột trực diện tại `src/camera_manager.py` + `tests/test_webcam_capture.py` (cả 3 nhánh đều sửa) và nguy cơ mất `src/video_upload.py` của `main`, plus file rác `-remote --heads origin`, `witch fix-4` và `sec_*.patch` (`ac2ad282`/`e44d85e4`). Phải cherry-pick chọn lọc từ một nhánh tích hợp mới xuất phát từ `main`.
8. **Danh sách chính xác những gì người dùng và engineering team phải làm tiếp theo?**
   - **Chủ dự án & 2 Reviewer người thật (P0):**
     1. Quyết định khôi phục binding AVI gốc (`posVideo5.874.avi`, `posVideo6.875.avi`, `testpos06/07.avi`) hoặc gán nhãn mới hoàn toàn cho `VN_POS_{07,08,17,18}.mp4` (không cắt/clamp timestamp).
     2. Loại `VN_NEG_48.mp4` (`DECODE_ERROR`), bổ sung >=`3.60h` video âm sạch không dính Train/Test vào Validation để đủ >=`5.0h` (`18,000s`), chốt đồng bộ `reported_frames` trên 11 clip `UNKNOWN_EOF`.
     3. Truy nguồn/phục hồi per-file log có SHA-256 cho đợt CMD `177` video (để xác định 3 file lỗi), chốt xử lý `2,547` cặp trùng SHA D-Fire (`Option B` trên `optimization/firewatch-v2`), xác minh nguồn gốc `333/347` video và `VN_POS_50==51`.
     4. Ký blind dual-human review độc lập: `5/5` Val positive, `13/13` (hoặc cohort Val âm mới >=`5.0h`) full-view, `>=313/3,121` khung hình VN (cross-review >=10%), và giải quyết `14` PTS holds + verify `>=50/60` Error Catalog cases.
   - **Engineering / MLOps (P1 — song song, không đụng Gate/GT):**
     1. Tích hợp có kiểm soát từ `main` (`46999230`): lấy `68ed5b9d` + `eb813a6c` + `dba26bed` + `f6cfc893` (lọc bỏ file rác `-remote --heads origin`, `witch fix-4`, `sec_*.patch`) và ghép thủ công `src/camera_manager.py` (`take_retired_track_ids` từ `optimization`, webcam fix từ `f6cfc893`, giữ nguyên `video_upload.py` của `main`), kèm 1 unit test `ffprobe` exit-0 + non-empty `stderr`.
     2. Xác nhận Linux CI pass xanh sạch, cài đầy đủ `fastapi`/`onnx`/`onnxruntime`/`openvino` vào môi trường chuẩn hoặc Docker.
     3. Hoàn thiện 10 runs MT2 còn thiếu + `B1 motion` + `B2 MobileNetV3` trên split sạch đã duyệt; tối ưu CUDA micro-batching trên checkpoint M0 đã duyệt, khắc phục memory growth V2.3 và đo RTSP vật lý thật >=4 camera + soak 2h.
     4. Chỉ sau khi `validate_week6_gate.py` trả **`PASS` (`phase_3_eligible=true`)**: mới chạy MT3 trên Validation/Test, khóa Operating Point, chạy Scientific Ablation và tái huấn luyện/đánh giá MT4 3 chiến lược x 3 seeds.
