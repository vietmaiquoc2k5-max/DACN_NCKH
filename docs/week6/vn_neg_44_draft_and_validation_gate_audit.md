# Tuần 6 — Audit Draft và Validation Gate của VN_NEG_44

Audit ngày `2026-12-13` (+07:00), chỉ đọc commit. **VN_NEG_44 có trong cohort Validation âm tính. Receipt độc lập ghi `NORMAL_EOF` cho nguồn đã pin. Draft được báo là `NOT FOUND IN COMMIT`. Gate `BLOCKED`, video đóng góp 0 giây FAR exposure.**

## Git và trạng thái theo bằng chứng commit

| Hạng mục | Kết quả | Bằng chứng commit | Trạng thái |
| --- | --- | --- | --- |
| Branch/HEAD | `week6/technical-closure-20261208` · `19d5473e5be26d22e38949511732000887d477f1` · `2026-12-13 14:54:15 +07:00` · `docs(week6): record VN_NEG_43 review and Gate evidence`. Working tree sạch khi audit. | HEAD chỉ thêm [báo cáo VN_NEG_43](vn_neg_43_review_and_validation_gate_audit.md). | `VERIFIED` |
| Manifest và split | `datasets/negative_videos/VN_NEG_44.mp4`, 1920×1080, 25 fps. Chín sample `val`, `neg`. ID nằm trong cohort Gate 13 video. Không có event cho ID này trong GT JSONL tại HEAD. | [Negative manifest, `fdaa4d8e`](../../data/negative_videos_manifest.json#L1474) · [Catalog](../../data/video_dataset_list.csv#L112) · [Split, `256065e7`](../../datasets/vn_dataset/split_manifest.csv#L2931) · [Gate cohort, `e44d85e4`](../../scripts/validate_week6_gate.py#L55) · [GT JSONL](../../data/ground_truth/events.jsonl) | `VERIFIED` |
| SHA-256 | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` khớp trong manifest, receipt và Gate. File được mở trong phiên Studio của reviewer chưa được đối chiếu. | [Manifest](../../data/negative_videos_manifest.json#L1477) · [Receipt, `fe6e2299`](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_44/record.json#L138) · [Gate row, `ee5bcd3f`](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L175) | `VERIFIED` cho artifact |
| Decode receipt | `NORMAL_EOF`, 8.050 frame, 322,00 s, 25 fps và timeline liên tục. FFmpeg và ffprobe exit `0`, FFmpeg có `progress=end`. Metadata legacy ghi 8.053 frame / 322,12 s. Negative manifest vẫn ghi `NEEDS_REVIEW`. | [Receipt `fe6e2299`](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_44/record.json#L110) · [Metadata legacy](../../data/video_dataset_list.csv#L112) · [Manifest](../../data/negative_videos_manifest.json#L1480) | `VERIFIED` cho nguồn trong receipt |
| Draft ID/revision | Người dùng báo đã nhấn Save Draft. Không tìm thấy UUID, revision, payload hoặc sự kiện `SAVE_DRAFT` của lượt này trong phạm vi commit đã đọc. | [Persistence, `97397091`](../../ground_truth_studio/review_repository.py#L228) · [Review queue, `ee5bcd3f`](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv#L58) | `NOT FOUND IN COMMIT` |
| Label | `UNCERTAIN`. Chưa xác minh label thực tế đã được lưu thành interval. | [Editor](../../ground_truth_studio/app.py#L233) | `USER-REPORTED` |
| Semantic | `CONTAINS_FIRE`. Chưa xác minh giá trị đã lưu. | [Semantic selector](../../ground_truth_studio/app.py#L270) | `USER-REPORTED` |
| Event interval | `00:02:24–00:02:30` (144–150 s). Chưa thấy annotation đã commit với hai mốc này. | [Schema frame, timestamp và SHA](../../ground_truth_studio/models.py#L16) | `USER-REPORTED` |
| Evidence reference | Dự kiến `FULL_VIDEO_REVIEW_VN_NEG_44`. Tìm đúng chuỗi trong cây HEAD không có kết quả. | [Trường evidence](../../ground_truth_studio/app.py#L273) | `NOT FOUND IN COMMIT` |
| Validator | Save Draft cho phép `CONTAINS_FIRE` với interval `UNCERTAIN` hợp lệ. Submit yêu cầu interval `FIRE` trong `events`. Nếu chỉ có `UNCERTAIN`, service trả `A positive interval is required for this decision`. | [Điều hướng interval](../../ground_truth_studio/app.py#L242) · [Validator, `97397091`](../../ground_truth_studio/annotation_service.py#L27) | `VERIFIED` |
| Submit/signature | Chưa có bằng chứng Submit hay chữ ký của lượt được báo. Audit lịch sử ghi `PENDING_REVIEW` và `reviewer_signature_verified=FALSE`. | [Source identity audit, `0275afeb`](../../VN_NEG_44_SOURCE_IDENTITY_FINAL_AUDIT.md#L81) | `NOT VERIFIED` |
| Gate và FAR | Recovery V1 ghi `PENDING_HUMAN_REVIEW`, `PASS_OPENCV_PROBE_UNVERIFIED_EOF`, `admissible_far=false`, `phase_3_eligible=false`. Video đóng góp 0 giây. Toàn Gate ghi Positive 0/5, Negative 0/13 và exposure 0/5 giờ. | [Lỗi decode](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L116) · [Gate summary, `ee5bcd3f`](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L1) | `BLOCKED` |

## Quan sát và xác minh nguồn

Người dùng báo đã xem toàn bộ video không tua, video phát bình thường, có bụi đường, bụi xây dựng, khí thải phương tiện, khói nhà máy, đốt rơm rạ và lửa/khói ở bãi rác. Khoảng lửa được báo là 144–150 s. Các quan sát này chưa được xác nhận bằng một bản ghi review đã commit.

Hồ sơ nguồn lịch sử giữ `SOURCE_IDENTITY_REVIEW_REQUIRED`. Preview từ nguồn đã pin được mô tả là cảnh công cộng có sương và đèn trang trí. Cần đối chiếu các quan sát hiện tại trên đúng source SHA và mốc 144–150 s. Audit không xem media và chưa xác định nguồn reviewer đã mở. [Source identity audit](../../VN_NEG_44_SOURCE_IDENTITY_FINAL_AUDIT.md#L45) · [Worksheet HOLD](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv#L5)

## Hành động và ảnh hưởng tới Gate

1. **Reviewer:** Kiểm tra Draft theo đúng tài khoản, review ID, revision và SHA nguồn. Giữ mốc **144–150 s** cùng ghi chú khi xác minh. Nếu xác nhận lửa trên nguồn, dùng hai frame nguồn để ghi interval `FIRE` tương ứng với `CONTAINS_FIRE`. Nếu còn bất định, giữ `UNCERTAIN` để đối chiếu độc lập trước khi Submit. [Schema annotation](../../ground_truth_studio/models.py#L28) · [Submit checks](../../ground_truth_studio/annotation_service.py#L37)
2. **Điều phối viên:** Giải quyết cờ danh tính nguồn, đối chiếu review, attestation và receipt EOF. Nếu xác nhận lửa, xử lý xung đột với cohort âm tính theo quy trình phê duyệt. Schema Gate loại `FIRE_PRESENT`, `SMOKE_PRESENT` và `UNCERTAIN` khỏi negative exposure. [Quy tắc Gate](../../scripts/validate_week6_gate.py#L1463)
3. **Gate:** Recovery V1 vẫn dùng probe OpenCV cũ. Cần gắn receipt EOF vào đầu vào đã phê duyệt, xác minh review/chữ ký và các điều kiện exposure. Audit giữ nguyên cohort, split, GT và kết quả Gate. [Quy tắc EOF](../../scripts/validate_week6_gate.py#L1422) · [Blocker exposure](../../scripts/validate_week6_gate.py#L1509)

Audit không mở SQLite, không chạy Studio, test hoặc Gate và không thay đổi dữ liệu.

## Đối soát lại commit trên nhánh Tuần 6

**`PARTIALLY_VERIFIED`.** Commit `81d9c7245d99ae469e705c4c86a4f2130df34570` đã thêm báo cáo này. Diff từ parent `19d5473e5be26d22e38949511732000887d477f1` chỉ thêm file Markdown. `UNCERTAIN`, `CONTAINS_FIRE`, mốc `00:02:24–00:02:30` và evidence reference dự kiến được ghi là thông tin do người dùng báo. Draft Studio vẫn **`NOT VERIFIED IN COMMIT`** vì chưa có review ID, revision, payload hoặc bản ghi `SAVE_DRAFT` cho lượt này.

| Hạng mục | Kết quả đối soát |
| --- | --- |
| Git snapshot | Local HEAD và ref tracking `origin/week6/technical-closure-20261208` cùng trỏ tới `81d9c7245d99ae469e705c4c86a4f2130df34570`, ahead/behind `0/0` tại lúc kiểm tra. Author và committer `minhthien26102005`, timestamp `2026-12-13 15:21:10 +07:00`, subject `docs(week6): record VN_NEG_44 draft and Gate evidence`. Ref GitHub live chưa được truy vấn trong lần đối soát này. |
| Phạm vi tìm kiếm | 13 tip SHA phân biệt từ local branches và remote-tracking refs. `git log --all --full-history --no-ext-diff --no-textconv -S FULL_VIDEO_REVIEW_VN_NEG_44` trả exit `0` và chỉ nhận diện commit thêm báo cáo này. Không tìm thấy SQLite Studio trong lịch sử các ref đã kiểm tra. |
| Review lịch sử trên nhánh khác | `93cecfe6be7488ce52485a6904eea47a8024de54` nằm trên `fix-4` và `backup/week6-before-large-file-recovery-20261129`. `git merge-base --is-ancestor 93cecfe6 HEAD` trả exit `1`. Hồ sơ đó ghi quan sát sương/đèn, chưa có mốc nghi vấn cụ thể, giữ `PENDING_REVIEW` và `reviewer_signature_verified=FALSE`. [Hồ sơ lịch sử](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/93cecfe6be7488ce52485a6904eea47a8024de54/VN_NEG_44_HUMAN_REVIEW_RECORD.md#L16) |
| Gate và bước tiếp theo | Chưa có bằng chứng commit mới về Submit, chữ ký, thay đổi cohort hoặc Gate acceptance. Recovery V1 tiếp tục là snapshot gần nhất tìm thấy, với `admissible_far=false` và `phase_3_eligible=false`. Reviewer cần xác nhận review ID, revision và source SHA của lượt trong Studio. Một commit riêng chứa artifact Draft có thể được đối chiếu theo SHA hoặc ref cụ thể. [Gate row](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L175) |

## Xác minh Draft trong SQLite chỉ đọc

**`VERIFIED_LOCAL_DRAFT`.** Đối soát database thực tế xác nhận `VN_NEG_44` đã được lưu ở `DRAFT`, Revision `2`. Phần trước của báo cáo chỉ xác nhận phạm vi Git tại thời điểm đó. Lần đối soát này bắt đầu trên `week6/technical-closure-20261208` tại `86dca0cf9942291bc3dbe97354604f93421d502f`, cùng SHA với ref tracking Tuần 6.

| Hạng mục | Bằng chứng |
| --- | --- |
| SQLite | `D:\week4_private_human_review\ground_truth_studio.sqlite3`. Truy vấn theo video tìm đúng một hàng, khớp SHA nguồn. |
| Video và SHA nguồn | `VN_NEG_44` · `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e`. Hash file media tại đường dẫn catalog khớp source metadata, catalog pin và negative manifest. |
| Review ID và owner | `3c433756-a3fd-4453-8dff-cb99d195a251`, `reviewer01`, slot và role `annotator_01`. Review head trỏ cùng ID. |
| Trạng thái, label và interval | `DRAFT`, Revision `2`, `submitted_at=NULL`. `decision=CONTAINS_FIRE`. Truy vấn trả `label=null`, `events=[]`, `uncertain_intervals=[]`. Mốc `00:02:24–00:02:30` có trong notes. |
| Evidence và notes | `FULL_VIDEO_REVIEW_VN_NEG_44`. Notes ghi đã xem hết video, các yếu tố gây nhiễu và quan sát lửa/khói tại bãi rác ở mốc trên. SHA-256 UTF-8 của notes là `a7c6fd5f597dedf54c506a7c8300618070d71a8a9ab030a29e2ede0abb1d68c3`. |
| Thời gian từ audit log | SQLite không có cột `created_at`/`updated_at` trên `review_sessions`. `START_DRAFT`: `2026-12-13T07:53:50.641838Z`. `SAVE_DRAFT` Revision 1: `2026-12-13T08:14:35.122667Z`. `SAVE_DRAFT` Revision 2: `2026-12-13T08:14:39.272008Z`. Cả ba action thuộc `reviewer01`. |
| Payload và xác nhận | SHA-256 audit `05be632f1aea916fe10c9ce48960ae3b136c86e7037d2b57f529edc70d1f1fbf` khớp log Save Draft Revision 2. `attest_full_view=true`, `attest_independent=true`. Không có `SUBMIT_REVIEW`, action mở lượt A/B, reviewer thứ hai, chữ ký payload hoặc adjudication cho video trong dữ liệu đã kiểm tra. Hai cờ là xác nhận trong Draft. |
| Export và Gate | Bảng `exports` không có mục khớp video/review ID. Tại HEAD trước khi bổ sung báo cáo, tìm UUID và hash payload trong Git không có kết quả. CSV Gate local vẫn `PENDING_HUMAN_REVIEW`, `attest_full_video_viewed=FALSE`, OpenCV probe chưa xác minh EOF. SHA-256 CSV `1a060fdc6beabfc86ebd36520d9c384ebb92b75a867f82ff0f1a7a6c41773979` khớp input Recovery V1. Gate đã commit vẫn `BLOCKED`, `phase_3_eligible=false`, `admissible_far=false`. [Gate row](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L175) |

Windows handle mở bằng `FileAccess.Read` và `FileShare.Read`. SQLite kết nối `mode=ro&immutable=1`, bật `query_only` và authorizer chỉ cho `SELECT`/`READ`. Truy vấn exit `0`, `total_changes=0`. WAL, SHM và journal vắng mặt trước/sau. SHA-256 database trước và sau đều là `a9474d346cb47abad620a5cc533b3b91ef2328ff19a0f81dcb9761a815c25d74`. Last-write giữ nguyên `2026-12-13T08:17:56.4553343Z`.

Draft hiện tại chưa có interval `FIRE` để Submit `CONTAINS_FIRE`. Điều phối viên vẫn cần giải quyết cờ danh tính nguồn và đối chiếu review đã khóa, chữ ký và EOF receipt theo quy trình được phê duyệt. Không có thao tác Save, Submit, export hoặc cập nhật Gate trong audit. [Validator](../../ground_truth_studio/annotation_service.py#L27)
