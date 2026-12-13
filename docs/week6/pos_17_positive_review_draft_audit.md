# POS_17 — kiểm toán Positive Review, Save Draft và nguồn video

**`LIVE_DRAFT_NOT_VERIFIABLE_FROM_COMMITTED_SOURCE`.** Git có một event SMOKE lịch sử cho POS_17, từ **0,40 đến 20,10 giây**, ở trạng thái `pending_verification`. Chưa thấy bằng chứng đã commit xác nhận lần Save Draft mới. Gate Recovery V1 ghi `PENDING_REVIEW` cho `VAL_POS_17_SMOKE` và `phase_3_eligible=false`.

## Phạm vi và commit

Snapshot kiểm toán trực tiếp từ GitHub là nhánh `week6/technical-closure-20261208` tại `02c03694da78c048e9d53bef0a7128f8e8ab3c75`. HEAD lúc đó cập nhật báo cáo POS_08. Kiểm tra các nhánh công bố trên GitHub chưa thấy commit chứa bản lưu Draft POS_17. GitHub Code Search trả `401`, nên kết luận giới hạn ở commit, diff, tree và artifact truy xuất được. SQLite, runtime và video local nằm ngoài phạm vi kiểm toán. Báo cáo này được công bố bằng một commit tài liệu sau đó.

| Commit | Thời gian (+07:00) và tác giả | Bằng chứng |
|---|---|---|
| [`30239cc18f07a963b97461e7191b8d11e2e70cbf`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/30239cc18f07a963b97461e7191b8d11e2e70cbf) | 13/11/2026 12:56:24, `thienle` | Event SMOKE lịch sử trong `data/ground_truth/events.jsonl`. |
| [`e44d85e46a36de2374e3b872f5c54e8142ded856`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/e44d85e46a36de2374e3b872f5c54e8142ded856) | 07/12/2026 21:34:07, `minhthien26102005` | Worksheet ghim `VAL_POS_17_SMOKE` vào `VN_POS_17.mp4`. |
| [`ee5bcd3f275a07209e9f565219e55e4482a70cd0`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ee5bcd3f275a07209e9f565219e55e4482a70cd0) | 12/12/2026 10:32:21, `minhthien26102005` | Decode và Gate Recovery V1. |
| [`405f2dde74b63c1dad984e333e760e6f2f4437fb`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/405f2dde74b63c1dad984e333e760e6f2f4437fb) | 12/12/2026 18:02:37, `minhthien26102005` | Báo cáo Ground Truth yêu cầu đối soát source binding cho POS_17. |
| [`070ec028d3df117430b82b1e6bd6a73777a47378`](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/070ec028d3df117430b82b1e6bd6a73777a47378) | 13/12/2026 13:37:15, `minhthien26102005` | Sửa luồng tải lại payload Studio dùng chung. |

## Bằng chứng event và Draft

Người dùng báo đã xem toàn bộ video khoảng 20 giây, chỉ thấy SMOKE, không thấy FIRE, không thấy gián đoạn, đứng hình, mất frame hoặc kết thúc bất thường, và đã nhấn Save Draft. Đây là thông tin do người dùng báo. Chưa xác minh được interval thực tế hoặc trạng thái giao dịch lưu.

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Event POS_17 lịch sử | **PASS** | `events.jsonl:27` có đúng một record cho ID `POS_17`, label `SMOKE`, **0,40–20,10 giây**, `pending_verification`. |
| FIRE hoặc trùng trong GT lịch sử | **PASS trong phạm vi events.jsonl** | Không có record FIRE hoặc record POS_17 thứ hai. Worksheet và Gate tham chiếu cùng event lịch sử. |
| Interval lịch sử trong biên thời lượng | **PASS về biên** | Nằm trong thời lượng đã ghi nhận của cả AVI và MP4. Audit EOF ánh xạ offset sang native PTS 20,12 giây của MP4, vẫn `PENDING_INDEPENDENT_REVIEW`. |
| Source binding giữa Studio catalog và worksheet | **FAIL** | Catalog dùng AVI, worksheet pin MP4 khác SHA và timeline. |
| Review ID, reviewer/slot, timestamp, revision | **NOT VERIFIED** | Chưa tìm thấy artifact thuộc lần lưu mới. Thông tin annotator_01 trong JSONL thuộc annotation lịch sử. |
| `FULL_VIDEO_REVIEW_POS_17`, payload, `SAVE_DRAFT` và SHA-256 | **NOT VERIFIED** | Chưa tìm thấy payload đọc lại hoặc audit event có revision/hash tương ứng. |
| Reviewer 2, phân xử và Gate acceptance | **NOT VERIFIED / PENDING_REVIEW** | Gate thiếu annotator_02 và chưa ghi nhận event đồng thuận hoặc accepted. |

[Event lịch sử dòng 27](../../data/ground_truth/events.jsonl#L27) · [Worksheet dòng 5](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv#L5) · [Đối chiếu native PTS trên nhánh EOF](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/639eb06a7e251ec6e1be937b66222d2b7e055e9a/reports/audits/week6/final_closure_20261210_144000/positive_5_blocker_report.csv#L5)

## Source binding và Gate

| Nguồn | SHA-256 | Metadata decode đã commit |
|---|---|---|
| `POS_17` · `datasets/test_videos/pos/testpos06.822.avi` | `fb28263a6215465aaa617ddc52e4f08d498f37dcbc7a80687282f0722fa4975b` | `NORMAL_EOF`, 201 frame, 10 fps, 20,10 giây. Gói Recovery V1 ghi cùng SHA cho bản tại `FireSmokeLabeler/videos/testpos06.822.avi`. |
| `VN_POS_17` · `datasets/negative_videos/VN_POS_17.mp4` | `12b0557237d1f68acf667f8574011b4ff542d3241305fd4efab8d06bf541408e` | `NORMAL_EOF`, 37.511 frame, 25 fps, stream 1.500,44 giây. |

**HIGH — Lệch nguồn AVI/MP4.** Worksheet giữ ID `POS_17` và ghim MP4 dài khoảng 25 phút. Khoảng 0,40–20,10 giây nằm trong biên MP4. Bằng chứng hiện có chưa xác nhận đoạn đó tương ứng với nội dung SMOKE trong AVI hoặc đúng nguồn reviewer đã xem. Cần đối chiếu SHA và native PTS trước khi dùng interval cho Gate. [Catalog dòng 18](../../data/video_dataset_list.csv#L18) · [AVI dòng 238](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L238) · [MP4 dòng 132](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L132)

**HIGH — Chưa có bằng chứng Save Draft và review độc lập.** Gate Recovery V1 tại `ee5bcd3f` ghi `VAL_POS_17_SMOKE=PENDING_REVIEW`, reviewer thứ hai còn trống, toàn Gate `BLOCKED`, **0/5 positive events agreed** và `phase_3_eligible=false`. Kết quả kỹ thuật decode và annotation lịch sử chưa xác nhận lượt review mới. [Gate snapshot](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## Bằng chứng cần bổ sung

Reviewer cần xác nhận SHA của bản đã xem và mở lại đúng lượt POS_17. Bằng chứng đọc lại cần có review ID, reviewer/slot, revision, source SHA, event SMOKE với hai mốc frame/PTS thực tế và evidence ref `FULL_VIDEO_REVIEW_POS_17`. Xác nhận `SAVE_DRAFT` của cùng review và revision qua SHA-256 khớp payload. Reviewer thứ hai thực hiện lượt độc lập trên cùng nguồn trước khi phân xử.
