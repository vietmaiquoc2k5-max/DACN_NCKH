# FIREWATCH — BÁO CÁO KIỂM TOÁN CATALOG TRƯỜNG HỢP LỖI TUẦN 6 (WEEK6_FAILURE_CATALOG_REPORT)

- **Ngày kiểm toán:** 05/12/2026 (UTC+7)
- **RUN ID:** `week6_closure_20261205_ebf22804`
- **Source Commit:** `ebf228043e1b7049821c0fbbd5acc35f032df123` (nhánh `fix-4`)
- **Bằng chứng raw kiểm toán trực tiếp:** [p3_failure_catalog_audit.json](../../../runs/week6_closure_20261205_ebf22804/p3_failure_catalog/p3_failure_catalog_audit.json)
- **Tệp nguồn được kiểm toán (không chỉnh sửa):**
  - [runs/audits/week6/error_review_manifest.csv](../../../runs/audits/week6/error_review_manifest.csv) (SHA-256: `9aaebbe5c92942eedde442628c3955477e0f39a22f588800c572dbe94772bc6b`)
  - [reports/audits/week6/blocker_closure_evidence_20261203/error_candidates_coordinator.csv](../../../reports/audits/week6/blocker_closure_evidence_20261203/error_candidates_coordinator.csv) (SHA-256: `0c34370035f9e6c1faee448e5ad8e227d3a332ceb7dd60005a5a6c900153b01c`)
- **Kết luận hạng mục ≥50 Failure Cases:** **`BLOCKED`** — Có **60 ứng viên FP thật có ảnh bằng chứng & nguồn video khớp SHA-256 100%**, nhưng **0/60 trường hợp được con người xác minh (`VERIFIED = 0`)**, chưa đạt chỉ tiêu tối thiểu **≥50 lỗi đã xác minh khoa học**.

---

## 1. THỐNG KÊ TỔNG HỢP CATALOG HIỆN HÀNH (ĐO TRỰC TIẾP 05/12/2026)

| Chỉ số kiểm toán | Giá trị thực tế | Đánh giá |
| :--- | :---: | :--- |
| Tổng số ứng viên trong `error_review_manifest.csv` | **60** (`ERR_001` .. `ERR_060`) | Đạt số lượng ứng viên kỹ thuật |
| Số video nguồn duy nhất | **17** video âm tính (`VN_NEG_01, 03, 04, 06, 07, 08, 09, 11, 12, 13, 15, 18, 21, 25, 29, 30, 31`) | Tập trung mạnh ở `VN_NEG_04` (19 ca) và `VN_NEG_31` (16 ca) |
| Kiểm chứng ảnh snapshot bằng chứng (`runs/audits/week6/error_review_evidence/*.jpg`) | **60/60 tồn tại, 60/60 đọc được bằng OpenCV, 0 lệch SHA-256** | **VERIFIED** về byte tệp ảnh |
| Kiểm chứng mã băm SHA-256 video nguồn gốc | **17/17 khớp 100% (`source_video_sha_mismatches = []`)** | **VERIFIED** về provenance video |
| Phân bố lớp dự đoán (archive) | `FIRE`: **30**, `SMOKE`: **30** | Cân bằng giữa lửa và khói |
| Phân bố split tại thời điểm archive | `train`: **40**, `test`: **19**, `val`: **1** (`ERR_006` trên `VN_NEG_03`) | **Cảnh báo:** chỉ 1 ca ở Validation, 40 ca thuộc Train và 19 ca thuộc Test |
| Xung đột provenance checkpoint (`checkpoint_claim_conflict`) | **60/60 trường hợp** | Archive ghi nhận dự đoán từ **M0** (`f3631798...`), trong khi `error_review_manifest.csv` ghi **Strategy C** (`356a288f...`) |
| Trạng thái Human Review (`reviewer_status`) | **`PENDING_REVIEW`: 60**, **`VERIFIED`: 0**, `REJECTED`: 0, `INCONCLUSIVE`: 0 | **BLOCKED** — tuyệt đối không tự nâng trạng thái |
| Phân bố nguyên nhân (`suspected_cause`) | **`UNASSIGNED`: 60** | Chờ con người gán nhãn nguyên nhân |
| Đạt hạn mức tối thiểu ≥50 lỗi xác minh (`meets_minimum_50_quota`) | **`FALSE` (0 / 50)** | **BLOCKED** |

---

## 2. ĐỐI CHIẾU ĐẦY ĐỦ 12 NHÓM PHÂN LOẠI LỖI THEO YÊU CẦU TUẦN 6

| # | Nhóm lỗi yêu cầu | Số ca đã xác minh (VERIFIED) | Hiện trạng trong nguồn dữ liệu |
| :---: | :--- | :---: | :--- |
| 1 | False positive | `0` | Có 60 ứng viên từ 17 video âm tính đang `PENDING_REVIEW` |
| 2 | False negative | `0` | **Thiếu hoàn toàn ứng viên (0 ca)** do 5 sự kiện dương tính Validation chưa hoàn tất cross-verification (0/5 consensus) |
| 3 | Smoke/fire confusion | `0` | Chưa phân loại (chờ human review) |
| 4 | Lighting/reflection | `0` | Chưa phân loại (chờ human review; ghi chú sơ bộ lịch sử có nhiều ca đèn xe/phản xạ) |
| 5 | Fog/dust/steam | `0` | Chưa phân loại (chờ human review; ghi chú sơ bộ có bụi đường trên `VN_NEG_03`) |
| 6 | Motion/noise | `0` | Chưa phân loại (chờ human review) |
| 7 | Small/distant object | `0` | Chưa phân loại (chờ human review) |
| 8 | Occlusion | `0` | Chưa phân loại (chờ human review) |
| 9 | Camera transition | `0` | Chưa phân loại (chờ human review) |
| 10 | Temporal verification error | `0` | Chưa tách biệt lỗi temporal khỏi lỗi detector trên tập có GT khóa |
| 11 | Decode/stream error | `0` (trong queue 60) | Đã ghi nhận thực tế **2 lỗi kỹ thuật có provenance ngoài queue**: `VN_NEG_48` (`FAIL_TRUNCATED_STREAM`, thiếu 5,912 frames, lỗi NAL unit, SHA `d1d098b0...`) và `VN_NEG_10` (cờ truncated) |
| 12 | Backend parity error | `0` (FP32) / 4 ca FP16 | FP32 ORT/OpenVINO đạt 0 sai lệch (61/61 khớp); PyTorch CUDA FP16 có 4/61 hộp lệch IoU dưới 0.98 so với FP32 trên 96 khung hình AVI |

---

## 3. CÁC VẤN ĐỀ PROVENANCE BẮT BUỘC PHẢI XỬ LÝ TRƯỚC KHI CHẤM ĐẠT

1. **Chưa có đánh giá của con người (0/60 `VERIFIED`):** Tuân thủ nghiêm ngặt quy tắc nghiên cứu, toàn bộ 60 ứng viên giữ nguyên trạng thái `PENDING_REVIEW`. Không tự gán nguyên nhân hoặc chữ ký reviewer.
2. **Xung đột Checkpoint trên 60/60 hàng:** `error_review_manifest.csv` ghi `checkpoint_sha256 = 356a288f...` (Strategy C), nhưng bằng chứng archive gốc (`error_candidates_coordinator.csv` / `error_pts_raw.json`) ghi nhận `prediction_checkpoint_sha256 = f3631798...` (Baseline M0). Khi thẩm định, người duyệt phải mở **video nguồn gốc tại đúng mốc `pts_seconds` / `pts_ticks`** (không chỉ dựa vào ảnh preview legacy có nhãn checkpoint mâu thuẫn).
3. **Thiếu hoàn toàn trường hợp False Negative (FN):** Cả 60 ứng viên đều lấy từ video âm tính (`VN_NEG_*`). Cần bổ sung ứng viên FN từ các video dương tính sau khi 5 sự kiện Validation (và/hoặc tập dương tính có GT chuẩn) được 2 reviewer độc lập xác nhận.
4. **Rò rỉ ngữ cảnh Train/Test trong tập ứng viên:** 40/60 ứng viên nằm ở `train` và 19/60 ở `test`, chỉ có 1/60 ở `val`. Cần tách bạch rõ khi báo cáo để không dùng lỗi trên `test` cho việc tinh chỉnh ngưỡng hay chọn Operating Point.

---

## 4. HỒ SƠ BÀN GIAO CHO NGƯỜI DUYỆT & LỆNH KIỂM CHỨNG

- Biểu mẫu trắng cho 2 reviewer độc lập:
  - [reviewer_A_blank.csv](blocker_closure_evidence_20261203/reviewer_A_blank.csv)
  - [reviewer_B_blank.csv](blocker_closure_evidence_20261203/reviewer_B_blank.csv)
- Trình xem HTML trực quan đã chuẩn bị: [error_review_view.html](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/error_review_view.html)
- Lệnh kiểm tra lại hợp lệ sau khi 2 reviewer điền xong (chỉ nâng `VERIFIED` khi có tên reviewer hợp lệ, timestamp ISO 8601 và nguyên nhân nằm trong taxonomy):

```powershell
.\.venv\Scripts\python.exe -B scripts/validate_week6_error_reviews.py --manifest runs/audits/week6/error_review_manifest.csv
```
