# VN_NEG_52 — kiểm toán Save Draft và Validation Gate

**`BLOCKED_LOCAL_DATABASE_EVIDENCE`.** Chưa tìm thấy bằng chứng Save Draft trong các commit đã kiểm tra. Receipt xác nhận `NORMAL_EOF` trên nguồn pin. Gate Recovery V1 ghi `BLOCKED`, `phase_3_eligible=false` và VN_NEG_52 đóng góp **0 giây** exposure đủ điều kiện FAR.

## Phạm vi và Git provenance

Kiểm tra ngày 13/12/2026 (+07:00). HEAD local và GitHub của `week6/technical-closure-20261208` cùng là `d7012c2b7bb616ae58d52fc64a5ad9f51f4ea1f0`, xác nhận qua `git ls-remote`. Commit gần nhất thay đổi tài liệu có nội dung VN_NEG_52 là `d612873e92cbe02430045cc76a31e189f190e33f`, thêm báo cáo kiểm kê. Các commit sau đó đến HEAD đã kiểm tra chỉ thay đổi báo cáo VN_NEG_49, VN_NEG_50 hoặc VN_NEG_51. Phạm vi kiểm toán gồm commit và artifact đã commit. SQLite local nằm ngoài phạm vi. [Kiểm kê dòng 83](vn_neg_commit_inventory_audit.md#L83)

## Bằng chứng Save Draft

| Hạng mục | Kết quả tại snapshot kiểm tra |
|---|---|
| Review ID, reviewer/slot, revision | Chưa tìm thấy bản ghi riêng của VN_NEG_52. |
| Decision và evidence ref | `VERIFIED_NEGATIVE` và `FULL_VIDEO_REVIEW_VN_NEG_52` là giá trị kỳ vọng. Chưa tìm thấy payload đã lưu hoặc chuỗi evidence ref trong các commit đã kiểm tra trước khi công bố báo cáo này. |
| Events, uncertain intervals và attestation | Hai danh sách rỗng là giá trị kỳ vọng. Chưa xác minh giá trị đã lưu hoặc các cờ `attest_full_view`, `attest_independent`. |
| `SAVE_DRAFT`, payload SHA-256 và read-back | Chưa tìm thấy audit event, hash payload để đối chiếu hoặc bản đọc lại sau khi lưu. |
| Submit, reviewer 2 và adjudication | Chưa tìm thấy bằng chứng cho các bước này. |

Biểu mẫu `VN_NEG_52_HUMAN_REVIEW_FORM.md` tại `cbb0ad362633f6fb0c117695a9a9d3458e8487de` còn trống. Review queue Recovery V1 và worksheet điều phối ghi `PENDING_HUMAN_REVIEW`. [Biểu mẫu lịch sử](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/cbb0ad362633f6fb0c117695a9a9d3458e8487de/VN_NEG_52_HUMAN_REVIEW_FORM.md) · [Queue dòng 66](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv#L66) · [Worksheet dòng 13](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv#L13)

Trong Studio, nút **Save Draft** gọi `AnnotationService.save`. Repository cập nhật review khi owner, revision và trạng thái `DRAFT` khớp, tăng revision thêm 1 và ghi `SAVE_DRAFT` cùng SHA-256 của JSON payload sắp xếp theo khóa. Sau đó repository đọc lại review. Test UI thực hiện luồng này trên fixture. Kết quả fixture không cung cấp bản ghi đã lưu của VN_NEG_52. [UI](../../ground_truth_studio/app.py#L279) · [Service](../../ground_truth_studio/annotation_service.py#L20) · [Repository](../../ground_truth_studio/review_repository.py#L228) · [Test fixture](../../tests/test_gt_studio_ui.py#L143)

## SHA nguồn, decode và Gate

- **Nguồn pin và split.** `datasets/negative_videos/VN_NEG_52.mp4`, split `val`, SHA-256 `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160`. Manifest, catalog, decode receipt và Gate khớp SHA này. SHA bản thực tế được reviewer xem chưa xác minh. [Manifest dòng 1754](../../data/negative_videos_manifest.json#L1754) · [Catalog dòng 252](../../data/video_catalog_local_v2.json#L252) · [Split dòng 2997](../../datasets/vn_dataset/split_manifest.csv#L2997)
- **Blob video lịch sử.** `VN_NEG_52.mp4.mp4` tại `49e62b2e95f5e3740f44ca107b655aa66d8413f2` có Git blob ID `b4648ca34575c0abcf3aa1219cc2c8981ba5c476`. SHA-256 tính từ toàn bộ byte là `770ad3434a12b6c5fea83a3898d0905f136ff53f1b4d6479e5e0194c633f61c1`, khác SHA nguồn pin. [Kiểm kê dòng 150](vn_neg_commit_inventory_audit.md#L150)
- **Decode/EOF.** Receipt tại `fe6e22998adb1269ec4b0be081fa1815ea94714a` ghi `NORMAL_EOF`, FFmpeg `progress=end`, FFmpeg và ffprobe cùng đếm **2.123 frame**, PTS liên tục và stream **84,92 giây ở 25 fps**. OpenCV báo 2.126 frame và giải mã 2.123. Container theo ffprobe dài **85,048254 giây**. Audit ngày 10/12 tại `a127fd78d11a8ebecdbe93ede7f39e926a0c77a9` ghi `UNKNOWN_EOF` do số frame khai báo thiếu hoặc khác, dù FFmpeg exit `0`. [Receipt Week 4](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_52/record.json#L112) · [Audit ngày 10/12](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a127fd78d11a8ebecdbe93ede7f39e926a0c77a9/reports/audits/week6/human_review_evidence_20261210_152610/video_decode_audit.csv)
- **Checksum receipt.** `record.sha256` ghi `3a9561ab22f74dcbe3633e3b49249d3d6af2466c27c753104de97187125ef8e1`. Git blob của `record.json` có SHA-256 `22432d683b1979912affbd30aae3798be088e02e6693137ee73027ca78354889`. Tái tạo CRLF trong bộ nhớ cho `record.json`, `counts.stdout` và `timeline.stdout` cho checksum khớp giá trị ghi nhận. `ffmpeg.stdout` và ba tệp stderr khớp trực tiếp. Các checksum này dùng cho artifact decode. [Checksum receipt](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_52/record.sha256)
- **Gate.** Snapshot tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0` xác nhận `HASH_MATCH` cho nguồn pin, dùng **85,04 giây**, và báo lỗi cặp `PROBED_OPENCV_OK_UNVERIFIED_EOF` / `PASS_OPENCV_PROBE_UNVERIFIED_EOF`. Row vẫn `PENDING_HUMAN_REVIEW`, `admissible_far=false`. Toàn Gate có **0/13** negative verified và **0/5 giờ** FAR đủ điều kiện. [Lỗi Gate dòng 131–132](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L131) · [Gate row dòng 263](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L263)

## Việc người đánh giá cần thực hiện

Xác nhận SHA bản đã xem rồi mở lại đúng lượt VN_NEG_52 trong Studio. Để xác minh Save Draft, cần đối chiếu review ID, reviewer/slot, revision và payload đọc lại với `SAVE_DRAFT` của cùng revision và SHA-256 audit. Reviewer thứ hai cần thực hiện lượt độc lập trên cùng nguồn pin trước khi điều phối viên phân xử. Cần đối soát receipt EOF với đầu vào Gate theo SHA trước khi đánh giá lại FAR.
