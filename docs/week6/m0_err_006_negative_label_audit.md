# FireWatch Week 6 — Kiểm toán lựa chọn âm tính cho M0 ERR_006

**Kết luận.** Ground Truth Studio hỗ trợ âm tính toàn video qua `VERIFIED_NEGATIVE`. M0 Error Catalog đánh giá alert theo mã `FP` nếu hai reviewer độc lập xác nhận ca báo khói là báo giả. SOP của gói gọi kết quả này là `CONFIRMED_FP`, còn validator hiện tại chỉ nhận `FP`. Sai khác SOP và validator chặn nghiệm thu các ca hoàn tất đúng theo SOP.

## Phạm vi và bằng chứng

- Nhánh `week6/technical-closure-20261208`. HEAD kiểm toán `11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d`.
- Đọc source ở HEAD và hai file của gói `runs/week6_m0_error_catalog_20261206_ebf22804` trong workspace. SHA-256 của `human_review_instructions.md` là `3abc54f4dfdba82922ed337683a6e7ae52da885e668d3027710ada5bc5e221fb` và của `human_review_manifest.csv` là `f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`. Cả hai khớp [receipt lịch sử](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/m0_package_verification.json).
- Dòng 2 của manifest ghi `ERR_006`, `VN_NEG_03`, split `val`, PTS `13.8 s`, frame `414`, dự đoán M0 `SMOKE`, `ground_truth` trống và `reviewer_status=PENDING_REVIEW`. Hai trường quyết định reviewer để trống. Worksheet V5 ghi cửa sổ `8.8–18.8 s`. [Worksheet V5](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99/reports/audits/week6/week6_closure_v5_20261211T082124Z/FAILURE_CATALOG_REVIEWER_A_V5.csv#L2)
- Người dùng báo đã xem toàn bộ video và không quan sát thấy FIRE hoặc SMOKE. Phiên kiểm toán ghi nhận lời báo cáo. Chưa xác minh nội dung video, DB hiện hành hoặc giao diện đang chạy.

## Schema và nguyên nhân

| Lớp | Hành vi tại HEAD kiểm toán | Nguồn |
| --- | --- | --- |
| Nhãn interval của Studio | Bộ chọn `Nhãn` hiện FIRE, SMOKE và UNCERTAIN. FIRE/SMOKE lưu trong `events`, UNCERTAIN lưu trong `uncertain_intervals`. Validator từ chối NEGATIVE làm nhãn interval. | [app.py dòng 233](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/ground_truth_studio/app.py#L233) · [models.py dòng 66](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/ground_truth_studio/models.py#L66) |
| Quyết định toàn video của Studio | Negative Review có trường `Quyết định semantic` với VERIFIED_NEGATIVE. Quyết định này yêu cầu `events=[]` và `uncertain_intervals=[]`. Submit yêu cầu evidence reference và xác nhận xem toàn bộ. CSV export ánh xạ sang NEGATIVE. | [app.py dòng 270](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/ground_truth_studio/app.py#L270) · [annotation_service.py dòng 28](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/ground_truth_studio/annotation_service.py#L28) · [Export schema dòng 39](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/ground_truth_studio/EXPORT_SCHEMA.md#L39) |
| Quyết định alert trong M0 | Validator nhận FP, FN, TP và AMBIGUOUS cho hai reviewer và adjudication. NEGATIVE và CONFIRMED_FP đều ở ngoài enum này. | [validate_failure_catalog.py dòng 28](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/scripts/week6/validate_failure_catalog.py#L28) |
| `ground_truth` của M0 | Cột tham chiếu để trống đến khi có đồng thuận. Validator hiện không yêu cầu hoặc kiểm tra cột này. SOP cấm mặc định BACKGROUND. | SOP dòng 26–27 · [Schema bắt buộc dòng 50](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/scripts/week6/validate_failure_catalog.py#L50) |
| `reviewer_status` của M0 | PENDING_REVIEW chưa tính vào ca xác minh. VERIFIED kích hoạt kiểm tra hai người thật khác nhau, quyết định, nguyên nhân, timestamp có múi giờ và xác nhận xem ngữ cảnh. Validator yêu cầu phân xử khi hai quyết định khác nhau. | [validate_failure_catalog.py dòng 234](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/scripts/week6/validate_failure_catalog.py#L234) |

**Mức độ thấp về giao diện.** Nhãn `Nhãn` trong phần interval có thể bị hiểu là kết luận cho cả video. Trường semantic riêng đã có trên Negative Review.

**Mức độ cao đối với nghiệm thu M0.** SOP dòng 16–20 hướng dẫn các mã CONFIRMED_FP, TRUE_HAZARD_FIRE, TRUE_HAZARD_SMOKE và INCONCLUSIVE. Các mã này khác enum của validator. Taxonomy nguyên nhân cũng lệch, ví dụ CLOUD_OR_FOG trong SOP và FOG_STEAM_DUST trong validator. SOP yêu cầu phân xử khi khác quyết định hoặc nguyên nhân. Validator chỉ kiểm tra adjudication khi quyết định khác nhau. [Taxonomy validator dòng 30](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/scripts/week6/validate_failure_catalog.py#L30) · [Điều kiện adjudication dòng 271](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/scripts/week6/validate_failure_catalog.py#L271)

## Ảnh hưởng và xử lý đề xuất

- Quan sát của người dùng có thể xuất hiện trong báo cáo chỉ đọc. Việc lưu review, submit hoặc điền worksheet cần quyền ghi riêng. Audit trước ghi nhận Draft Revision 3 của VN_NEG_03 có VERIFIED_NEGATIVE, 0 events và 0 uncertain intervals. Đây là bằng chứng của lần kiểm tra trước. [Audit Revision 3](vn_neg_03_revision_3_integrity_audit.md)
- Khi được cấp quyền sửa, đổi tên hai trường UI thành **Nhãn khoảng thời gian** và **Kết luận toàn video**. Đồng bộ SOP, worksheet và validator quanh một bộ mã quyết định và taxonomy. Nếu cần đọc hồ sơ cũ, chuẩn hóa các mã tương đương ở đầu vào, ví dụ CONFIRMED_FP → FP, và giữ dữ liệu đã lưu. Áp dụng adjudication cho cả bất đồng nguyên nhân và bất đồng quyết định. Giữ quy trình hai reviewer độc lập.
- Với ERR_006, hai reviewer cần xác nhận trên đúng nguồn SHA-bound trong cửa sổ `8.8–18.8 s`. Nếu cùng xác nhận alert SMOKE là báo giả, quyết định ca M0 là FP. Kết luận cho cả video vẫn dùng luồng Negative Review. Chưa có căn cứ gán một nguyên nhân cụ thể, chọn UNCERTAIN hoặc nâng trạng thái GT.
- Snapshot Gate tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0` ghi VN_NEG_03 chờ human review và `admissible_far=false`. Exposure hợp lệ là `0.0 h` và `phase_3_eligible=false`. Quyết định ca M0 không tự đổi cohort hoặc eligibility. Gate cần review nguồn và bằng chứng kỹ thuật, interval được ký cùng coverage inference gắn với run. [Gate snapshot](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/ee5bcd3f275a07209e9f565219e55e4482a70cd0/reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L142) · [Gate validator dòng 1471](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/11d0d1a724d87e92aca34b71aa3b1a64a9bcae9d/scripts/validate_week6_gate.py#L1471)

## Kiểm thử sau khi được cấp quyền sửa

Chỉ chạy trên fixture cô lập. Kiểm tra VERIFIED_NEGATIVE với hai danh sách interval rỗng, từ chối khi còn interval, round-trip CSV NEGATIVE, hỗ trợ CONFIRMED_FP cũ nếu có lớp chuẩn hóa, từ chối khi thiếu reviewer thứ hai và yêu cầu adjudication khi nguyên nhân bất đồng. Đối chiếu Draft hoặc FP không làm tăng admissible exposure.

```powershell
.\.venv\Scripts\python.exe -B -m pytest --noconftest -p no:cacheprovider -q tests/test_week6_failure_catalog_validator.py tests/test_gt_studio_annotations.py tests/test_gt_studio_ui.py tests/test_gt_studio_independent_rounds.py tests/test_gt_studio_integrity.py tests/test_validation_gate.py
```

**NOT RUN.** Phiên audit chỉ đọc hai file M0, source và receipt. Phiên đồng bộ sau audit lưu riêng tài liệu này theo yêu cầu của chủ dự án.
