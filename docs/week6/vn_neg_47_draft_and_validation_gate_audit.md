# VN_NEG_47 — kiểm toán Save Draft và Validation Gate

**`SAVE_DRAFT = NOT VERIFIABLE FROM COMMITTED EVIDENCE`.** Các artifact Git xác nhận nguồn pin và receipt `NORMAL_EOF`. Chưa tìm thấy audit event hoặc payload đọc lại cho Draft của VN_NEG_47. Gate Recovery V1 vẫn `BLOCKED`, `phase_3_eligible=false` và VN_NEG_47 đóng góp **0 giây** exposure đủ điều kiện FAR.

## Git provenance

GitHub xác nhận nhánh `week6/technical-closure-20261208` ở `bba153b1cc4038a2d13dca59222e0ec3171a0cfb` tại thời điểm kiểm toán. Commit đó thêm báo cáo VN_NEG_52. So sánh GitHub từ Gate Recovery V1 đến HEAD gồm 22 commit. Diff có nhắc VN_NEG_47 nằm ở báo cáo kiểm kê được thêm tại `d612873e92cbe02430045cc76a31e189f190e33f`, ngày 13/12/2026 lúc 17:22:32 +07:00. Kiểm toán đọc trực tiếp GitHub metadata, tree, diff và artifact. GitHub Code Search trả `401`, nên kết luận giới hạn trong bằng chứng đã truy xuất. SQLite và filesystem local nằm ngoài phạm vi kiểm toán. Báo cáo này được công bố bằng commit tài liệu sau đó. [HEAD kiểm toán](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/bba153b1cc4038a2d13dca59222e0ec3171a0cfb) · [Diff kiểm kê](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/d612873e92cbe02430045cc76a31e189f190e33f)

## Bằng chứng human review

Người dùng báo đã xem toàn bộ video, không tua, không thấy lửa, có khói đen phát ra từ xe lửa và không thấy đứng hình, mất frame, gián đoạn hoặc kết thúc bất thường. `UNCERTAIN` và `FULL_VIDEO_REVIEW_VN_NEG_47` là các giá trị do người dùng cung cấp. Bản ghi lưu các giá trị này chưa được xác minh.

| Hạng mục | Kết quả tại thời điểm kiểm toán |
|---|---|
| Review ID, reviewer/slot và revision | Chưa tìm thấy bản ghi cụ thể. Worksheet để trống reviewer và timestamp. |
| Semantic, evidence ref và intervals | Chưa tìm thấy payload đọc lại có decision, evidence ref, events hoặc uncertain intervals của lượt review. |
| `START_DRAFT`, `SAVE_DRAFT` và hash payload | Chưa tìm thấy audit event, hash payload hoặc bằng chứng đọc lại cho lượt này. |
| Reviewer thứ hai và phân xử | Chưa tìm thấy submission độc lập, attestation hoặc adjudication tương ứng. |
| Human review queue | `PENDING_HUMAN_REVIEW`. |

[Review queue Recovery V1](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv) · [Worksheet điều phối](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv)

## SHA nguồn, EOF và Gate

- **Danh tính nguồn.** Manifest và catalog pin `datasets/negative_videos/VN_NEG_47.mp4`, split `val`, SHA-256 `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad`. Receipt và Gate khớp SHA này. Báo cáo kiểm kê đã xác định blob lịch sử `VN_NEG_47.mp4.mp4` có SHA-256 `5c8a0013902a5dd9af1967d4f207b8209166e8a67bab1e514dff90ff5bfc0ea2`. Nguồn upstream ghi `UNKNOWN_SOURCE`. SHA của bản reviewer đã xem chưa được xác minh. [Manifest](../../data/negative_videos_manifest.json) · [Catalog](../../data/video_catalog_local_v2.json) · [Đối chiếu blob](vn_neg_commit_inventory_audit.md#L145) · [Source provenance](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_SOURCE_PROVENANCE_SUMMARY.csv)
- **Decode/EOF.** Receipt tại `fe6e22998adb1269ec4b0be081fa1815ea94714a` ghi `NORMAL_EOF`, FFmpeg `progress=end`, FFmpeg và ffprobe cùng đếm **98.603 frame**, PTS liên tục, FPS **30**, stream **3.286,766667 giây** và container **3.286,980454 giây**. OpenCV khai báo 98.609 frame và giải mã 98.603. Recovery V1 technical integrity cũng ghi `NORMAL_EOF` trên cùng SHA. [Receipt Week 4](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_47/record.json#L112) · [Technical integrity](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv)
- **Gate.** Snapshot tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0` báo `HASH_MATCH`, nhưng đầu vào vẫn dùng `PROBED_OPENCV_OK_UNVERIFIED_EOF` và `PASS_OPENCV_PROBE_UNVERIFIED_EOF`. Gate báo lỗi trạng thái decode và cặp trạng thái/verdict. Hàng VN_NEG_47 ghi `PENDING_HUMAN_REVIEW` và `admissible_far=false`. Tổng Gate là **0/13 negative verified**, **0/5 giờ FAR đủ điều kiện**. Cần đối soát receipt EOF với đầu vào Gate theo cùng SHA. [Gate result](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## Việc còn thiếu

Reviewer xác nhận SHA của bản đã xem và mở lại đúng lượt VN_NEG_47. Bằng chứng Save Draft cần review ID, reviewer/slot, revision và payload đọc lại, cùng sự kiện `SAVE_DRAFT` có SHA-256 khớp payload của chính revision đó. Reviewer thứ hai hoàn tất lượt độc lập trên cùng nguồn pin trước khi phân xử.
