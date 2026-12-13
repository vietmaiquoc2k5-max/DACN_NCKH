# VN_NEG_51 — kiểm toán Draft và Validation Gate

**Draft Save `NOT VERIFIED` từ bằng chứng Git.** Receipt xác minh giải mã đến EOF trên nguồn pin. Gate Recovery V1 vẫn `BLOCKED`, `phase_3_eligible=false` và VN_NEG_51 đóng góp **0 giây** exposure đủ điều kiện FAR.

## Phạm vi và provenance

Kiểm toán ngày 13/12/2026 (+07:00) trên `week6/technical-closure-20261208`. HEAD local và GitHub tại thời điểm kiểm toán cùng là `553941e008e2d78a64206da0ef90e6c472086d28`. Commit HEAD khi đó thêm báo cáo VN_NEG_50. Commit gần nhất thay đổi bằng chứng VN_NEG_51 là `d612873e92cbe02430045cc76a31e189f190e33f`, ngày 13/12/2026 lúc 17:22:32 +07:00, ghi nhận SHA nguồn và trạng thái review chưa xác nhận. Kiểm toán chỉ đọc Git commit và artifact. SQLite nằm ngoài phạm vi. Báo cáo này được công bố bằng commit tài liệu sau kiểm toán. [Báo cáo kiểm kê dòng 82](vn_neg_commit_inventory_audit.md#L82)

## Bằng chứng human review

Người dùng báo đã xem hết video, không thấy lửa hay khói, có sương dày, độ ẩm cao và mưa phùn. Người dùng báo phát bình thường, không thấy đứng hình, mất frame, gián đoạn hay kết thúc bất thường. Các giá trị kỳ vọng là `decision=VERIFIED_NEGATIVE`, `evidence_ref=FULL_VIDEO_REVIEW_VN_NEG_51`, `events=[]` và `uncertain_intervals=[]`.

| Hạng mục | Kết quả tại snapshot kiểm toán |
|---|---|
| `COMMIT_VERIFIED` | Đã đối chiếu SHA các nhánh GitHub bằng `git ls-remote` với ref tracking local. |
| `DRAFT_SAVE_REPORTED` | Quan sát và giá trị kỳ vọng do người dùng cung cấp. |
| `DRAFT_SAVE_VERIFIED_BY_COMMITTED_AUDIT` | `NOT VERIFIED`. Chưa tìm thấy review ID, slot, revision, ghi chú nguyên văn đã lưu, event audit `SAVE_DRAFT`, payload hoặc hash khớp audit log. Tìm chuỗi evidence ref chính xác tại HEAD và lịch sử artifact đã kiểm tra không có kết quả trước khi công bố tài liệu này. |
| `SUBMITTED` | `NOT VERIFIED`. Chưa tìm thấy `SUBMIT_REVIEW` cho lượt đánh giá này. |
| `REVIEWER_2_COMPLETE` | `NOT VERIFIED`. Chưa thấy submission độc lập thứ hai trên SHA nguồn pin. |
| `ADJUDICATED` | `NOT VERIFIED`. Chưa thấy quyết định phân xử tương ứng. |
| `TECHNICAL_DECODE_VERIFIED` | Receipt FFmpeg/ffprobe xác nhận `NORMAL_EOF` trên nguồn pin. |
| `GATE_ACCEPTED` | `BLOCKED`. Gate ghi `PENDING_HUMAN_REVIEW` và `admissible_far=false`. |
| `ADMISSIBLE_FAR_EXPOSURE` | **0 giây**. |

Biểu mẫu `VN_NEG_51_HUMAN_REVIEW_FORM.md` tại `cbb0ad362633f6fb0c117695a9a9d3458e8487de` còn trống. Worksheet điều phối dòng 12 và Recovery V1 review queue dòng 65 ghi `PENDING_HUMAN_REVIEW`. [Biểu mẫu lịch sử](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/cbb0ad362633f6fb0c117695a9a9d3458e8487de/VN_NEG_51_HUMAN_REVIEW_FORM.md) · [Worksheet](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv#L12) · [Review queue](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/HUMAN_REVIEW_QUEUE.csv#L65)

## SHA nguồn, decode và Gate

Manifest, catalog, receipt và Gate cùng pin `datasets/negative_videos/VN_NEG_51.mp4` tại SHA-256 `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339`. Blob Git lịch sử tại `49e62b2e95f5e3740f44ca107b655aa66d8413f2` có SHA-256 `5f6685a89dff25bf0051383f8fc9e210213417bf0c76240e26ed378e5b05ed0a`. SHA bản thực tế người dùng đã xem chưa được xác minh. [Manifest dòng 1719](../../data/negative_videos_manifest.json#L1719) · [Catalog dòng 247](../../data/video_catalog_local_v2.json#L247) · [Đối chiếu blob dòng 149](vn_neg_commit_inventory_audit.md#L149)

Receipt tại `fe6e22998adb1269ec4b0be081fa1815ea94714a` ghi `NORMAL_EOF`, `progress=end`, **1.687 frame ở 25 fps**, PTS liên tục, stream **67,48 giây** và container **67,586848 giây**. OpenCV khai báo 1.690 frame. Audit ngày 10/12 tại `a127fd78d11a8ebecdbe93ede7f39e926a0c77a9` ghi `UNKNOWN_EOF` do số frame khai báo thiếu hoặc khác, dù FFmpeg exit `0` và giải mã được 1.687 frame. [Receipt Week 4](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_51/record.json#L112) · [Audit ngày 10/12](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/a127fd78d11a8ebecdbe93ede7f39e926a0c77a9/reports/audits/week6/human_review_evidence_20261210_152610/video_decode_audit.csv)

Gate tại `ee5bcd3f275a07209e9f565219e55e4482a70cd0` dùng **67,60 giây**, trạng thái `PROBED_OPENCV_OK_UNVERIFIED_EOF` và verdict `PASS_OPENCV_PROBE_UNVERIFIED_EOF`. Gate báo lỗi trạng thái decode và lỗi cặp trạng thái/verdict ở dòng 129–130. Tổng negative verified là **0/13**, exposure FAR admissible **0/5 giờ**. Cần đối soát receipt EOF và trường duration theo cùng SHA pin trước khi đánh giá lại. [Gate errors](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L129) · [Gate row VN_NEG_51](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L252)

## Việc người đánh giá cần thực hiện

Xác nhận SHA bản đã xem và kiểm tra Draft trong Studio. Bằng chứng đọc lại cần có review ID, slot, revision, decision, evidence ref, ghi chú, intervals, thời điểm `SAVE_DRAFT` và SHA payload khớp audit log. Reviewer thứ hai hoàn tất lượt độc lập trên cùng SHA trước khi điều phối viên phân xử.
