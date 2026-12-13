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

## Tái kiểm toán tại `a0da37a9`

GitHub xác nhận `a0da37a937a9f660e6faf4f85f05e46103db3dbc` là HEAD nhánh Tuần 6 tại thời điểm tái kiểm tra. Commit ngày 13/12/2026 lúc 20:55:38 +07:00 có parent `bba153b1cc4038a2d13dca59222e0ec3171a0cfb`. Full diff thêm 31 dòng trong báo cáo này. Chưa có commit mới hơn trên nhánh tại thời điểm kiểm tra. Kết quả Save Draft vẫn **`NOT VERIFIABLE FROM COMMITTED EVIDENCE`**. [Diff đã kiểm tra](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/a0da37a937a9f660e6faf4f85f05e46103db3dbc)

Người dùng làm rõ rằng chưa đủ căn cứ xác định khói đen từ xe lửa là do cháy hay khí thải. `UNCERTAIN` và `FULL_VIDEO_REVIEW_VN_NEG_47` vẫn là giá trị do người dùng cung cấp. Các artifact truy xuất từ GitHub chưa xác nhận decision, evidence ref, events, uncertain intervals hoặc attestation đã lưu. Chưa thấy `SUBMIT_REVIEW` cho lượt này. [Review queue dòng 61](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv#L61)

### Luồng lưu và đọc lại

- `start_review` tạo UUID và Revision 0 khi mở lượt mới. Nút Save Draft gọi `AnnotationService.save`, kiểm tra nguồn và intervals, rồi chuyển payload đã xác thực cùng metadata nguồn cho repository. [Tạo review](../../ground_truth_studio/review_repository.py#L204) · [Nút Save Draft](../../ground_truth_studio/app.py#L279) · [AnnotationService](../../ground_truth_studio/annotation_service.py#L20)
- Repository cập nhật record khi owner, revision và trạng thái `DRAFT` khớp, tăng revision thêm 1 rồi ghi `SAVE_DRAFT` vào `audit_log`. SHA-256 được tính từ `json.dumps(payload, sort_keys=True).encode()`. Sau khi ghi, repository trả record từ `self.review`. UI resume nạp payload đã lưu khi đổi review ID hoặc khi session thiếu `editing_payload`. Xác minh một lượt lưu cụ thể cần đối chiếu hash từ payload đọc lại với audit record của đúng revision. [Lưu và hash](../../ground_truth_studio/review_repository.py#L228) · [Resume](../../ground_truth_studio/app.py#L186)
- Báo cáo test ghi hai lượt chạy pytest trên `070ec028d3df117430b82b1e6bd6a73777a47378`. Nhóm UI và independent rounds có exit `0`, **11 passed**. Hai test chọn lọc từ preannotation và recovery có exit `0`, **2 passed**. Các lượt dùng fixture tổng hợp. Tái kiểm toán chỉ đọc test và kết quả đã commit. [Test UI](../../tests/test_gt_studio_ui.py#L133) · [Lệnh và kết quả test](studio_post_fix_evidence_audit.md#L30)

### Đối soát lại Gate

Review queue xác nhận `NORMAL_EOF` và `PENDING_HUMAN_REVIEW` cho cùng nguồn pin. Gate Recovery V1 vẫn ghi `PASS_OPENCV_PROBE_UNVERIFIED_EOF`, có lỗi trạng thái decode và trạng thái/verdict. Gate giữ `phase_3_eligible=false` và **0 giây FAR** cho VN_NEG_47. Việc đọc lại nguồn, receipt và diff được thực hiện qua GitHub. SQLite và filesystem của dự án nằm ngoài phạm vi tái kiểm toán. [Queue dòng 61](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv#L61) · [Gate snapshot](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## Việc còn thiếu

Reviewer xác nhận SHA của bản đã xem và mở lại đúng lượt VN_NEG_47. Bằng chứng Save Draft cần review ID, reviewer/slot, revision và payload đọc lại, cùng sự kiện `SAVE_DRAFT` có SHA-256 khớp payload của chính revision đó. Reviewer thứ hai hoàn tất lượt độc lập trên cùng nguồn pin trước khi phân xử.
