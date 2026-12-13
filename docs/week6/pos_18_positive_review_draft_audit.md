# POS_18 — xác minh Save Draft và nguồn video

**`SAVE_DRAFT_VERIFIED` · `DRAFT_SAVED_BUT_NO_SMOKE_EVENT`.** SQLite lưu POS_18 ở **`DRAFT · Revision 7`**. Payload đọc lại khớp SHA-256 của `SAVE_DRAFT` cùng review ID và revision. Payload có `events=[]`. Sự kiện SMOKE lịch sử vẫn `PENDING_REVIEW` trong Gate và `phase_3_eligible=false`.

## Snapshot và phương pháp

Kiểm tra ngày 13/12/2026 (+07:00) trên nhánh `week6/technical-closure-20261208` tại `2c5945f33dd864a7a2352c2c603a4dec88faa4db`. HEAD local và ref tracking khớp, working tree sạch. Phương pháp đối chiếu payload và audit log theo chuẩn đã dùng cho POS_17. Báo cáo này tóm tắt kết quả và được công bố bằng commit tài liệu sau đó. [Mẫu kiểm chứng POS_17](pos_17_positive_review_draft_audit.md#L67)

Studio phân giải private directory theo cấu hình, ưu tiên `GT_STUDIO_PRIVATE_DIR` hoặc giá trị trong `GT_STUDIO_CONFIG`. Shell kiểm tra không có override, nên database được chọn theo đường dẫn mặc định ngoài repository và tên file do repository quy định. Truy vấn lọc đúng `POS_18` chạy bằng `.\.venv\Scripts\python.exe -B -` với `mode=ro&immutable=1`, `PRAGMA query_only=ON`, exit **0**, `total_changes=0`. Fingerprint database trước/sau trùng nhau và không có sidecar WAL, SHM hoặc journal. Lệnh kiểm tra process bằng `Get-CimInstance Win32_Process` bị từ chối quyền, exit **1**, nên cấu hình của tiến trình Studio đang chạy chưa được kiểm tra trực tiếp. Kết quả bên dưới dựa trên bản ghi trong database snapshot đã đọc. [Cấu hình Studio](../../ground_truth_studio/config.py#L34) · [Tên database](../../ground_truth_studio/review_repository.py#L42)

## Receipt và payload đọc lại

Người dùng báo đã xem toàn bộ video, thấy SMOKE xuyên suốt khoảng 70 giây, không thấy FIRE hoặc bất thường phát lại, và đã nhấn Save Draft. Receipt bên dưới xác nhận lần lưu bền vững trong database đã đọc. Các quan sát nội dung video là thông tin do người đánh giá cung cấp.

| Hạng mục | Kết quả |
|---|---|
| Review ID, video, slot | `ac119cb7-71a6-4d85-900a-c0f1f7d61e0e`, `POS_18`, head của `annotator_01`. Audit actor khớp owner của record. |
| Trạng thái | `DRAFT`, Revision **7**, `submitted_at=NULL`. Có đúng một review POS_18 trong database đã đọc. |
| Audit timestamps | `START_DRAFT` lúc `2026-12-13T15:11:03.388871Z`. Có `SAVE_DRAFT` Revision 1–7, lần cuối `2026-12-13T15:40:11.089350Z` (22:40:11 +07:00). |
| Payload SHA-256 | `d03260f0bc89a8b24ca37a3b6dc725f62dde59e3aadf3d05676943b025634601`. Tính lại theo serializer của repository và khớp audit event cùng ID, actor và Revision 7. Cả bảy lần lưu ghi cùng hash. |
| Events | `events=[]`, `uncertain_intervals=[]`. **0 SMOKE, 0 FIRE, 0 event trùng**. Không có onset, offset, ordinal hoặc PTS event để đối chiếu. |
| Decision, notes và evidence | `decision=""`. Có notes. `evidence_ref=FULL_VIDEO_REVIEW_POS_18`. |
| Attestation | `attest_full_view=true`, `attest_independent=true` trong cùng Draft. |
| Vòng đời review | Chưa có `SUBMIT_REVIEW`, lượt reviewer thứ hai, adjudication hoặc export tương ứng trong snapshot. |

**HIGH — Draft lưu thành công, danh sách event còn trống.** Studio chỉ đưa interval mới vào payload khi reviewer thêm bằng **Add Event**. Save Draft vẫn có thể lưu notes, evidence ref và hai cờ xác nhận với danh sách event rỗng. Receipt chứng minh dữ liệu được lưu, chưa xác định được thao tác UI nào dẫn đến payload rỗng. [Editor](../../ground_truth_studio/app.py#L232) · [Save Draft](../../ground_truth_studio/app.py#L279) · [Cơ chế cập nhật revision và hash](../../ground_truth_studio/review_repository.py#L228)

## Source provenance, event lịch sử và Gate

| Nguồn | SHA-256 tính lại bằng `Get-FileHash` | Metadata decode |
|---|---|---|
| `POS_18` · `datasets/test_videos/pos/testpos07.823.avi` | `f6d26e5c3a9552819590ece4e9acd1c7d160e6ab66ec3985d8999390b7d41c4f`, 4.612.564 byte. Khớp SHA trong Draft và Recovery V1. | Draft ghi `SOURCE_PTS`, 701 frame, 10 fps, 70,10 giây. Recovery V1 ghi `NORMAL_EOF` trên cùng SHA. |
| `VN_POS_18` · `datasets/negative_videos/VN_POS_18.mp4` | `beb07e78c7e95e21530f6b64018ef6538935b4d1b9709ed0bb108e558eea303f`, 900.457.975 byte. Khớp worksheet và receipt MP4. | Receipt ghi `NORMAL_EOF`, 132.750 frame, 30 fps và stream 4.425,00 giây, container 4.425,049977 giây. |

Xác minh SHA của hai file thành công với exit **0**. Metadata PTS, frame count và EOF lấy từ bản ghi nguồn hoặc receipt. Lần kiểm toán không giải mã lại media. **PROVENANCE VERIFIED cho định danh nguồn AVI của Draft. PROVENANCE BLOCKED cho ánh xạ AVI–MP4.** Các nguồn có SHA và timeline khác nhau. Chưa tìm thấy ánh xạ frame/PTS để chuyển event giữa chúng. [Catalog dòng 19](../../data/video_dataset_list.csv#L19) · [Decode AVI dòng 239](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L239) · [Receipt MP4](../../runs/benchmarks/vn_pos_preannotation/run_20261114_6942fa56/records/VN_POS_18/record.json) · [Worksheet dòng 6](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv#L6)

`events.jsonl:28` ghi SMOKE lịch sử **11,20–70,10 giây**, `pending_verification`. Gate tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0` vẫn ghi `VAL_POS_18_SMOKE=PENDING_REVIEW`, reviewer thứ hai trống, **0/5 positive events agreed**, `BLOCKED` và `phase_3_eligible=false`. Interval lịch sử chưa xuất hiện trong payload đọc lại ở Revision 7. [Event lịch sử](../../data/ground_truth/events.jsonl#L28) · [Gate dòng 82](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L82)

## Kiểm tra trước khi thêm event SMOKE

Kiểm tra lại nhánh `week6/technical-closure-20261208` tại `c26c7f235ead55a6223755b43e8faae951c8bb98`. Commit này chỉ công bố báo cáo POS_18. Working tree sạch trước lần kiểm tra. Truy vấn SQLite theo đúng review ID chạy ở chế độ `mode=ro&immutable=1` và `query_only`, exit `0`, `total_changes=0`. Fingerprint database trước và sau truy vấn trùng nhau, không có sidecar.

| Hạng mục | Kết quả kiểm tra lại |
|---|---|
| Review hiện hành | `ac119cb7-71a6-4d85-900a-c0f1f7d61e0e`, POS_18, head của `annotator_01`, `DRAFT`, Revision **7**, `submitted_at=NULL`. |
| Receipt và readback | `SAVE_DRAFT` Revision 7 lúc `2026-12-13T15:40:11.089350Z`, actor khớp owner. Hash audit và hash tính lại từ payload cùng là `d03260f0bc89a8b24ca37a3b6dc725f62dde59e3aadf3d05676943b025634601`. |
| Nội dung trước thao tác | `events=[]`, `uncertain_intervals=[]`. Chưa có SMOKE hoặc FIRE trong Draft. |
| Nguồn AVI | SHA-256 tính lại từ `datasets/test_videos/pos/testpos07.823.avi` là `f6d26e5c3a9552819590ece4e9acd1c7d160e6ab66ec3985d8999390b7d41c4f`, khớp snapshot nguồn của review. Snapshot ghi `SOURCE_PTS`, 701 frame, 10 fps, 70,10 giây. |
| Onset và offset SMOKE | **BLOCKED**. Reviewer chưa cung cấp hai frame hoặc PTS đã xác nhận trên nguồn AVI này. Quan sát khoảng 70 giây và interval lịch sử chưa xác lập hai mốc cho lượt mới. |
| Kết quả thao tác | Chưa thực hiện Add Event hoặc Save Draft. Revision trước và sau kiểm tra đều là **7**. Reviewer 2 vẫn chờ. Gate vẫn `BLOCKED`, `phase_3_eligible=false`. |

Repository lưu revision kế tiếp bằng cách cập nhật cùng review row và giữ revision/hash trong audit log. Để bảo toàn toàn bộ Revision 7 theo yêu cầu, cần giữ bản đọc lại riêng tư trước lần lưu kế tiếp. Cần reviewer xác nhận cả onset và offset bằng frame index hoặc source PTS trước khi thực hiện. [Editor Mark Start/End và Add Event](../../ground_truth_studio/app.py#L235) · [Cơ chế lưu revision](../../ground_truth_studio/review_repository.py#L228)

## Việc còn thiếu

Reviewer mở lại đúng lượt POS_18 trên AVI, xác nhận SHA và kiểm tra revision hiện hành. Nếu xác nhận SMOKE, chọn hai frame hoặc PTS theo quan sát trực tiếp, dùng **Add Event** và kiểm tra danh sách trước khi Save Draft. Đối chiếu revision mới và `SAVE_DRAFT` với hash payload đọc lại. Reviewer thứ hai cần đánh giá độc lập đúng nguồn. Nếu điều phối viên chọn MP4, cần bằng chứng ánh xạ frame/PTS trước khi dùng interval từ AVI. Lần kiểm toán không chạy pytest, Gate hay Phase 3.
