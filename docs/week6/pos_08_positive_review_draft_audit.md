# POS_08 — kiểm toán Positive Review và Save Draft

**`LIVE_DRAFT_NOT_VERIFIABLE_FROM_COMMITTED_SOURCE`.** Git có hai event lịch sử `FIRE` và `SMOKE` của POS_08, cùng ở trạng thái `pending_verification`. Chưa tìm thấy payload đọc lại hoặc audit event xác nhận lần Save Draft người dùng báo đã lưu cả hai event. Gate Recovery V1 vẫn `BLOCKED`, `phase_3_eligible=false`.

## Phạm vi và Git provenance

Kiểm toán trực tiếp từ GitHub trên nhánh `week6/technical-closure-20261208` tại `9ebf370b2c84406dd75a7e21ab6ed34a9bd459d6`. HEAD lúc đó thêm báo cáo VN_POS_07. Commit Studio liên quan gần nhất là `070ec028d3df117430b82b1e6bd6a73777a47378`. Hai event lịch sử có trong `data/ground_truth/events.jsonl` tại `30239cc18f07a963b97461e7191b8d11e2e70cbf`. Gate gần nhất tại snapshot là `ee5bcd3f275a07209e9f565219e55e4482a70cd0`. GitHub Code Search trả `401`, nên kết luận giới hạn ở commit, diff, tree và artifact truy xuất được. SQLite và phiên Studio ngoài phạm vi. Báo cáo này được công bố bằng một commit tài liệu sau kiểm toán.

## Bằng chứng theo event

Người dùng báo đã xem hết `datasets/test_videos/pos/posVideo6.875.avi`, không tua, quan sát thấy FIRE và SMOKE và không nhận thấy phát bất thường. Người dùng báo đã nhấn Save Draft. `FULL_VIDEO_REVIEW_POS_08` là evidence reference được cung cấp. Chưa tìm thấy bản ghi đã commit xác nhận evidence ref, revision hoặc các interval của lần lưu này.

| Event | Bằng chứng lịch sử trong Git | Trạng thái của Draft vừa báo |
|---|---|---|
| POS_08 – FIRE | `events.jsonl:12` có interval **0,40–25,80 giây**, `pending_verification`. | **NOT VERIFIED**. Chưa tìm thấy event trong payload đọc lại. |
| POS_08 – SMOKE | `events.jsonl:13` có interval **8,80–25,80 giây**, `pending_verification`. | **NOT VERIFIED**. Chưa tìm thấy event trong payload đọc lại. |

[Hai sự kiện lịch sử](../../data/ground_truth/events.jsonl#L12)

## Nguồn và timeline Gate

| ID | Nguồn đã ghi trong artifact | SHA-256 | Decode Recovery V1 |
|---|---|---|---|
| `POS_08` | `datasets/test_videos/pos/posVideo6.875.avi` | `94bd37ea4a952fab0d76028c199607d0f42c2b58df312ab53bea5954599e7912` | `NORMAL_EOF`, 258 frame, 10 fps, 25,80 giây |
| `VN_POS_08` | `datasets/negative_videos/VN_POS_08.mp4` | `ecdccc494555a09ae60bedfd4fe67100be90446316fe083a914ac4ff4a654870` | `NORMAL_EOF`, 321 frame, stream 10,706089 giây |

Positive Review của `POS_08` dùng catalog AVI. `VN_POS_08` là ID ứng viên MP4 riêng. `POS_07` và `VN_POS_07` cũng là các ID riêng ngoài lượt review này. SHA bản phát trong phiên người dùng chưa được xác minh trực tiếp. [Catalog POS_08 dòng 9](../../data/video_dataset_list.csv#L9) · [Catalog VN_POS_08 dòng 59](../../data/video_dataset_list.csv#L59) · [Decode AVI dòng 229](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L229) · [Decode MP4 dòng 123](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L123)

**HIGH — Worksheet Gate pin MP4 cho cả hai event lịch sử.** `VAL_POS_08_FIRE` và `VAL_POS_08_SMOKE` ghi `video_id=POS_08` nhưng tham chiếu SHA của `VN_POS_08.mp4`. Offset 25,80 giây vượt stream MP4 khoảng **15,094 giây**. Cả hai event Gate vẫn `PENDING_REVIEW`, Annotator 2 còn trống. Điều phối viên cần xác nhận nguồn có thẩm quyền và đối chiếu timeline trước khi dùng các interval này. [Worksheet dòng 3–4](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv#L3) · [Kiểm toán timestamp dòng 36–37](../../FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md#L36) · [Gate snapshot](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## Cơ chế Save Draft và bằng chứng test

- **`IMPLEMENTED`.** Mark Start/End giữ hai điểm frame cho event đang chỉnh. **Add Event** thêm event mới vào payload. FIRE và SMOKE có thể cùng nằm trong `events` dưới hai ID riêng, với label, onset/offset, ordinal frame, timestamp provenance và SHA nguồn. Validator kiểm tra lớp và giới hạn thời lượng. Các event khác label có thể chồng thời gian. [Editor](../../ground_truth_studio/app.py#L232) · [Model và validator](../../ground_truth_studio/models.py#L17)
- **Lưu và đọc lại.** Save Draft ghi `events`, `uncertain_intervals`, `evidence_ref`, `notes`, hai cờ xác nhận và metadata nguồn. Repository kiểm tra owner, revision và trạng thái `DRAFT`, tăng revision thêm 1, ghi `SAVE_DRAFT` cùng SHA-256 của JSON payload sắp xếp khóa, rồi đọc lại record. Resume tải payload đã lưu khi đổi review ID hoặc mất payload trong session. Đường lưu cho phép Draft chưa đủ hai event. [Handler](../../ground_truth_studio/app.py#L270) · [Service validator](../../ground_truth_studio/annotation_service.py#L20) · [Repository](../../ground_truth_studio/review_repository.py#L228) · [Resume](../../ground_truth_studio/app.py#L186)
- **`TESTED` trên fixture.** Báo cáo `e9fc8233c10ed1ac2d25efbf3d31ad9661692928` ghi hai lượt test tại `070ec028d3df117430b82b1e6bd6a73777a47378`, lần lượt exit `0` với 11 passed và 2 passed. Test `tests/test_gt_studio_annotations.py:55` có kịch bản lưu và đọc lại FIRE cùng SMOKE trên fixture POS_01. Hai lượt test đã ghi kết quả không bao gồm test riêng đó. Lần kiểm toán này chỉ đọc test và log đã công bố. [Kết quả test](studio_post_fix_evidence_audit.md#L30) · [Test hai event](../../tests/test_gt_studio_annotations.py#L55)

## Đối chiếu các nhánh GitHub

Kiểm tra lại trên GitHub ngày 13/12/2026 (+07:00) xác nhận `ee1c75462446c46f6cbcb669f6dc2f1da9c8f951` là HEAD nhánh Tuần 6 và là commit liên quan POS_08 mới nhất tìm được. Commit lúc 21:53:46 +07:00, parent `9ebf370b2c84406dd75a7e21ab6ed34a9bd459d6`, thêm 39 dòng trong báo cáo này. Hai event lịch sử vẫn nằm ở `data/ground_truth/events.jsonl:12–13` tại `30239cc18f07a963b97461e7191b8d11e2e70cbf`. [Diff báo cáo](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ee1c75462446c46f6cbcb669f6dc2f1da9c8f951) · [Commit chứa hai event lịch sử](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/30239cc18f07a963b97461e7191b8d11e2e70cbf)

| Nhánh GitHub | HEAD tại thời điểm đối chiếu |
|---|---|
| `week6/technical-closure-20261208` | `ee1c75462446c46f6cbcb669f6dc2f1da9c8f951` |
| `audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` |
| `fix/week6-eof-auditor-closure-20261208` | `639eb06a7e251ec6e1be937b66222d2b7e055e9a` |
| `publish/week6-hardening` | `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` |
| `release/week6-engineering-selective` | `dd46fc22fbbcfd810353b4ea7de45abe1afdd769` |
| `sync/fix4-all-files-20261207` | `60d6304b13be17b339a5832faee59c09f7e31924` |
| `main` | `469992308dae646d37ae2036fb9741ec5338d02e` |
| `optimization/firewatch-v2` | `3a7241d62fda82d15134a04feb5ef69c6f4c62b5` |

Các commit riêng của bảy nhánh còn lại đều có thời gian trước `ee1c7546`. GitHub giới hạn diff tổng hợp của nhánh EOF ở 300 file, nên đối chiếu trực tiếp thêm các artifact POS_08 trên nhánh đó. Báo cáo audit `e1a48f2a` ghi cả hai event chờ reviewer thứ hai. Báo cáo blocker và receipt PTS trên nhánh EOF `639eb06a` đều tham chiếu SHA của **MP4** `VN_POS_08`, dù receipt mang tên `POS_08_native_pts.json`. Cả hai event bị ghi `OUTSIDE_BOUND_STREAM` và `HOLD_TIMESTAMP` trên nguồn đó. [Audit positive blockers](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804/val_positive_blockers.csv) · [Blocker report nhánh EOF](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/639eb06a7e251ec6e1be937b66222d2b7e055e9a/reports/audits/week6/final_closure_20261210_144000/positive_5_blocker_report.csv) · [Receipt PTS nhánh EOF](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/639eb06a7e251ec6e1be937b66222d2b7e055e9a/reports/audits/week6/human_review_evidence_20261210_152610/receipts/POS_08_native_pts.json)

Kết luận giữ nguyên: **Git xác nhận có đủ hai event lịch sử, còn Draft hiện tại là `LIVE_DRAFT_NOT_VERIFIABLE_FROM_COMMITTED_SOURCE`.** Gate Recovery V1 giữ cả hai event ở `PENDING_REVIEW` và `phase_3_eligible=false`. Kiểm toán chỉ sử dụng dữ liệu từ GitHub. SQLite, runtime và filesystem local ngoài phạm vi.

## Bằng chứng cần bổ sung

Mở lại đúng lượt `POS_08` trên AVI và kiểm tra cả hai event FIRE, SMOKE với frame đầu/cuối tương ứng. Đối chiếu review ID, reviewer/slot, revision, source SHA và `FULL_VIDEO_REVIEW_POS_08` trong payload đọc lại. Để xác nhận lưu bền vững, cần `SAVE_DRAFT` của cùng review ID và revision, với SHA-256 khớp payload. Chưa xác minh được lần lưu hiện tại hoặc Submit.
