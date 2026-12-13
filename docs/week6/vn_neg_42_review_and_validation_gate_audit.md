# Tuần 6 — Đối soát VN_NEG_42 từ Studio đến Validation Gate

Audit ngày `2026-12-13` (+07:00), chỉ đọc commit và ref GitHub. **Review `NOT VERIFIED` từ commit. Decode `PASS` cho nguồn đã pin trong receipt v2. Negative exposure `INELIGIBLE` trong Gate đã commit. Validation Gate `BLOCKED`.** Receipt có `NORMAL_EOF`, còn kết quả Gate mới nhất đã commit vẫn dùng kết quả OpenCV probe và `PENDING_HUMAN_REVIEW`.

## Git và nguồn bằng chứng

| Hạng mục | Bằng chứng |
| --- | --- |
| Branch và HEAD lúc audit | `week6/technical-closure-20261208` · `a9eced62b421d309ecdb9edb99e8aa8e769c4d99`. `git ls-remote` trả cùng SHA. Working tree sạch. |
| Thay đổi từ audit trước | Từ `789127015f457e2e52b98e64284652d866a33594` đến HEAD audit chỉ có báo cáo [VN_NEG_03 lineage](vn_neg_03_validation_gate_lineage_audit.md). |
| Studio fix | `070ec028d3df117430b82b1e6bd6a73777a47378`. Regression tests dùng fixture cô lập. [Báo cáo test](studio_post_fix_evidence_audit.md) |
| Gate mới nhất đã commit tìm thấy | Recovery V1 được thêm tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0`, chạy lúc `2026-12-12 10:26:37 +07:00` trên runtime HEAD `b20872ef840af780098cb5658d22fabf24fc4fc2`. [Gate result](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L153) |
| Receipt decode | Decode v2 được thêm tại `fe6e22998adb1269ec4b0be081fa1815ea94714a`. [Receipt](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_42/record.json#L4) |

## Review Studio và điều kiện Gate

Người dùng báo đã xem toàn bộ `VN_NEG_42`, không thấy lửa hoặc khói do cháy, có khói khí thải và bụi xe dễ gây nhầm, và đã nhấn **Save Draft**. Dữ liệu được báo là selector **Nhãn** `UNCERTAIN`, semantic decision `VERIFIED_NEGATIVE`, evidence reference `FULL_VIDEO_REVIEW_VN_NEG_42`, ghi chú và hai danh sách interval trống. Đây là dữ liệu do người dùng cung cấp. Trong cây commit HEAD không tìm thấy evidence reference này hoặc artifact xác nhận review ID, owner, revision hay sự kiện `SAVE_DRAFT` của lượt cụ thể.

| Trạng thái | Cơ chế và kết quả |
| --- | --- |
| `DRAFT` | `review_sessions` giữ review ID, video, owner, slot, revision, status, source JSON, payload JSON và `submitted_at`. `review_heads` trỏ tới review ID theo video/slot. Save giữ `DRAFT`, tăng revision trên cùng ID và ghi số revision cùng hash vào audit log. Lần lưu được báo là **NOT VERIFIED** từ commit. [Schema](../../ground_truth_studio/review_repository.py#L55) · [Save](../../ground_truth_studio/review_repository.py#L228) |
| `SUBMITTED` | Submit yêu cầu evidence, xác nhận xem toàn bộ, xác nhận độc lập nếu là lượt A/B, kiểm tra lại SHA nguồn và provenance của interval nếu có. Hàng đã Submit bị khóa. `VN_NEG_42` **NOT VERIFIED** ở tầng này. [Submit checks](../../ground_truth_studio/annotation_service.py#L39) · [Khóa hàng](../../ground_truth_studio/review_repository.py#L73) |
| `SIGNED` / A/B | A/B cần hai lượt đã Submit từ hai người khác nhau, đúng action A/B, xác nhận độc lập và cùng SHA nguồn. Export A/B vẫn chờ phân xử. Chữ ký và thẩm quyền ký là bước xác minh riêng. Với `VN_NEG_42`, reviewer thứ hai, artifact và chữ ký đều **NOT VERIFIED**. [A/B comparison](../../ground_truth_studio/independent_review.py#L44) · [Trust policy](../../reports/audits/week6/TRUST_POLICY_V1_DESIGN.md#L71) |
| Gate accepted | Gate đọc CSV và media, kiểm tra cohort, source SHA, decode, reviewer, timestamp và xác nhận xem toàn bộ. Loader không lấy review ID, revision hay payload từ SQLite. `VN_NEG_42` được đọc với `PENDING_HUMAN_REVIEW` và bị loại khỏi FAR. [Negative loader](../../scripts/validate_week6_gate.py#L1014) · [Eligible exposure](../../scripts/validate_week6_gate.py#L1463) |

Selector `UNCERTAIN` chỉ tạo dữ liệu khi thêm hoặc cập nhật interval. Nếu hai danh sách interval đều rỗng, riêng lựa chọn đó không xung đột với semantic decision `VERIFIED_NEGATIVE`. Service từ chối `VERIFIED_NEGATIVE` khi có event hoặc uncertain interval. [Editor](../../ground_truth_studio/app.py#L233) · [Validation](../../ground_truth_studio/annotation_service.py#L27)

## Source, decode và cohort

- **VERIFIED cho nguồn đã pin:** `datasets/negative_videos/VN_NEG_42.mp4` có SHA-256 `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` trong receipt và Gate result. Receipt ghi SHA trước và sau decode khớp. File đang chạy trong phiên Studio của người dùng là **NOT VERIFIED**. [Receipt](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_42/record.json#L138) · [Gate row](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L153)
- **PASS kỹ thuật trên receipt:** OpenCV full count, ffprobe frame/packet và FFmpeg đều ghi 8.038. Tiến trình FFmpeg kết thúc sạch với `progress=end`. Timeline liên tục, first PTS 512 ticks, timebase `1/12800`, 25 fps và duration 321,52 s. Metadata legacy ghi 8.041 frame và 321,64 s. [Timeline và counts](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_42/record.json#L110) · [Metadata legacy](../../data/video_dataset_list.csv#L110)
- **FAIL kiểm tra kỹ thuật trong artifact Gate:** Row đã commit còn mang `PASS_OPENCV_PROBE_UNVERIFIED_EOF`. Validator yêu cầu `NORMAL_EOF` hoặc `PASS_NORMAL_EOF`, source SHA khớp và technical verdict phù hợp. Receipt v2 cần được đối chiếu và gắn với row qua quy trình được duyệt. [Gate errors](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L112) · [Quy tắc EOF](../../scripts/validate_week6_gate.py#L1422)
- **VERIFIED trên split manifest:** cả 9 sample của `VN_NEG_42` thuộc `val`, category `neg`. Audit xác định bản copy ở thư mục ngoài repo khớp cùng source. Nguồn gốc upstream, scene overlap và membership vật lý loader thật đã đọc còn **NOT VERIFIED**. [Split](../../datasets/vn_dataset/split_manifest.csv#L2913) · [Duplicate audit](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/DUPLICATE_SPLIT_AUDIT.md#L36) · [Source provenance](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv#L65)

## Exposure, blocker và việc cần làm

Recovery V1 ghi **Positive 0/5**, **Negative 0/13**, **exposure 0/5 giờ**, `phase_3_eligible=false`. `VN_NEG_42` đóng góp **0 giây**. Nếu được chấp nhận trong tương lai, exposure chỉ tăng bằng phần giao giữa khoảng âm tính được phê duyệt và coverage đã xác minh. 321,52 s là thời lượng kỹ thuật của nguồn. Tổng thời lượng khai báo của cohort V1 là 1,4805 giờ trước khi loại đoạn không đủ điều kiện. [Gate summary](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L1) · [Coverage policy](../../reports/audits/week6/TRUST_POLICY_V1_DESIGN.md#L91)

1. **Reviewer xác nhận Draft:** kiểm tra đúng tài khoản, video, review ID, revision, `DRAFT`, evidence, notes, hai danh sách interval và SHA nguồn. Nếu sẵn sàng nộp và giữ quyết định, chính reviewer thực hiện Submit. Khi dùng luồng A/B, reviewer thứ hai làm lượt độc lập.
2. **Điều phối viên đối soát artifact:** lấy review đã khóa và attestation theo policy đã duyệt, gắn review và receipt EOF với cùng source SHA trong input Gate. Cần ledger interval đủ điều kiện đã ký và proof coverage theo run trước khi cộng exposure.
3. **Chủ dự án và maintainer xử lý Gate:** phê duyệt và tích hợp trust root/signature policy, xác minh positive signed consensus, physical split và checkpoint lineage, rồi xử lý thiếu exposure. Các blocker bắt buộc vẫn có trong source hiện tại. [Negative protocol blockers](../../scripts/validate_week6_gate.py#L1509) · [Overall blockers](../../scripts/validate_week6_gate.py#L1635)

Audit không mở SQLite, không đọc media local, không chạy Studio, test hoặc Gate. Các kết quả runtime sau Recovery V1 và dữ liệu review thực tế ngoài commit vẫn là **NOT VERIFIED**.
