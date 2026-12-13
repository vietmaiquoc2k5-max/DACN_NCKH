# VN_POS_07 và POS_07 — đối chiếu nguồn và Positive Review

**Kết luận `BLOCKED` cho xác minh Draft và nghiệm thu sự kiện.** Lượt Positive Review người dùng báo đã lưu là `POS_07` trên nguồn AVI. Worksheet điều phối lại ghim sự kiện lịch sử `VAL_POS_07_FIRE` vào nguồn MP4 `VN_POS_07`. Hai nguồn có SHA-256, FPS và timeline khác nhau. Chưa có bằng chứng đọc lại Draft hoặc `SAVE_DRAFT` cho lượt được báo. Gate Recovery V1 vẫn ghi sự kiện `PENDING_REVIEW`.

## Phạm vi

Kiểm toán ngày 13/12/2026 (+07:00) trên `week6/technical-closure-20261208` tại `3cdb855452a8381a371919ac913dd0dccba653df`. Đọc code, Git history và artifact đã commit. SQLite và phiên Studio đang chạy nằm ngoài phạm vi. Báo cáo này ghi lại kiểm toán và được công bố bằng một commit tài liệu sau đó.

## Đối chiếu nguồn và timeline

| ID | Nguồn và SHA-256 | Decode đã ghi nhận |
|---|---|---|
| `POS_07` | `datasets/test_videos/pos/posVideo5.874.avi`, `dd0461b4fc585efa27c7dd632b642a93cfbddced1acb25a6c3462618aa188454` | Recovery V1 ghi `NORMAL_EOF`, 2.406 frame, khoảng 29,97 fps, 80,2802 giây. |
| `VN_POS_07` | `datasets/negative_videos/VN_POS_07.mp4`, `60d119f204a1da65f641e46d5774c5452711e0d1d0f5977fe41622a6ff5339e7` | Recovery V1 ghi `NORMAL_EOF`, 1.847 frame, 25 fps, stream 73,88 giây và container 73,955556 giây. |

Studio xây dựng catalog Positive Review từ các ID bắt đầu bằng `POS_`, ưu tiên đường dẫn AVI trong CSV và xét bản cùng tên trong `FireSmokeLabeler/videos/` làm fallback. `VN_POS_07` là ID ứng viên riêng. Đường dẫn AVI xuất hiện trong lời báo và catalog. SHA của file đã phát trong phiên người dùng chưa được kiểm tra trực tiếp. [Catalog dòng 8 và 58](../../data/video_dataset_list.csv#L8) · [Mapping Studio](../../ground_truth_studio/integrity_service.py#L31) · [Decode AVI dòng 228](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L228) · [Decode MP4 dòng 122](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L122)

**HIGH — Lệch nguồn và timeline ở worksheet.** Worksheet `positive_events_coordinator.csv:2` ghi `video_id=POS_07` nhưng pin `VN_POS_07.mp4` cho `VAL_POS_07_FIRE`. Interval lịch sử 0,10–80,28 giây có offset vượt stream MP4 **6,40 giây**. Hai nguồn cần được đối soát riêng trước khi dùng interval cho Gate. Các timestamp lịch sử chưa được xác nhận cho lượt review mới. [Worksheet](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv#L2) · [Forensic timestamp, dòng 35](../../FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md#L35)

## Positive Review và Save Draft

Người dùng báo đã xem hết `POS_07` trên nguồn AVI, thấy lửa từ đầu đến cuối, không thấy khói và không nhận thấy phát bất thường. Người dùng báo đã nhấn Save Draft. Ảnh trước khi lưu được mô tả là `DRAFT · Revision 0`. `FULL_VIDEO_REVIEW_POS_07` là evidence reference kỳ vọng. Chưa tìm thấy giá trị này trong review payload đã commit. Chưa có bằng chứng tương ứng cho một lượt review riêng trên `VN_POS_07`.

- **`IMPLEMENTED`.** Editor tạo event `FIRE` hoặc `SMOKE` từ hai frame được đánh dấu khi bấm **Add Event**. Event lưu label, onset/offset, frame ordinal, timestamp provenance và SHA nguồn. `UNCERTAIN` được đưa vào `uncertain_intervals`. Save Draft lưu evidence reference, notes, các interval và hai cờ `attest_full_view` / `attest_independent`. Studio kiểm tra source theo video ID của review và lưu metadata nguồn. [Editor](../../ground_truth_studio/app.py#L232) · [Schema](../../ground_truth_studio/models.py#L17) · [Annotation service](../../ground_truth_studio/annotation_service.py#L20)
- **Revision và resume.** Lượt mới bắt đầu ở Revision 0. Save Draft cập nhật khi owner, trạng thái `DRAFT` và revision khớp, tăng revision 1, ghi `SAVE_DRAFT` cùng SHA-256 payload trong một giao dịch và đọc lại record. Xung đột revision bị từ chối. Resume tải lại payload đã lưu khi đổi review ID hoặc thiếu payload trong session. Save Draft giữ trạng thái `DRAFT`. [Persistence](../../ground_truth_studio/review_repository.py#L204) · [Resume](../../ground_truth_studio/app.py#L186)
- **`TESTED` trên fixture.** Báo cáo tại `e9fc8233c10ed1ac2d25efbf3d31ad9661692928` ghi hai lượt test trên `070ec028d3df117430b82b1e6bd6a73777a47378` có exit `0`, lần lượt 11 và 2 test passed. Test UI bao phủ Save Draft và resume trên fixture. Lần kiểm toán này chỉ đọc test và kết quả đã commit. [Test Save Draft](../../tests/test_gt_studio_ui.py#L143) · [Kết quả đã commit](studio_post_fix_evidence_audit.md#L36)
- **MEDIUM — Có thể lưu Draft thiếu event.** Mark Start/End chỉ đánh dấu frame trong session. Một event `FIRE` chỉ có mặt trong payload sau khi dùng **Add Event**. Ghi chú lửa xuất hiện từ đầu đến cuối chưa xác nhận một interval cụ thể. [Mã Add Event](../../ground_truth_studio/app.py#L232)
- **`NOT_VERIFIED` cho bản lưu thật.** Chưa thấy review ID, reviewer/slot, revision sau lưu, payload `FIRE`, event PTS, hai cờ attestation hoặc audit event `SAVE_DRAFT` khớp hash payload cho lượt được báo. Chưa xác minh được Submit. Gate snapshot `ee5bcd3f275a07209e9f565219e55e4482a70cd0` ghi `VAL_POS_07_FIRE` là `PENDING_REVIEW`, với Annotator 2 còn trống. [Gate snapshot dòng 26](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L26)

## Việc còn thiếu

Reviewer mở lại đúng lượt `POS_07` trên nguồn AVI đã xem, kiểm tra SHA, review ID, slot, revision, evidence ref, notes và cờ xác nhận. Đối chiếu hai frame/PTS nguồn của event `FIRE` với payload đọc lại, rồi kiểm tra `SAVE_DRAFT` và hash cùng revision. Điều phối viên cần xác minh nguồn và timeline riêng cho worksheet `VAL_POS_07_FIRE` trước khi dùng bất kỳ interval nào trên `VN_POS_07.mp4`.
