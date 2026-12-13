# Tuần 6 — Xác minh Draft VN_NEG_45 và Validation Gate

Audit ngày `2026-12-13` (+07:00). **`VERIFIED_LOCAL_DRAFT`, Revision 7 ở lần tái kiểm tra.** SQLite có đúng một review, là head của `reviewer01` và khớp SHA-256 nguồn đã pin. Mốc **00:00:36–00:00:39** có trong ghi chú. Hai danh sách interval đều rỗng, nên Draft còn thiếu interval `SMOKE` để Submit `CONTAINS_SMOKE`. Gate vẫn **`BLOCKED`** và video đóng góp **0 giây** exposure. Các mục dưới lưu bằng chứng ở Revision 2 và phần tái kiểm tra ở Revision 7.

## Git và bản ghi SQLite

Lúc audit, nhánh `week6/technical-closure-20261208` và ref tracking `origin/week6/technical-closure-20261208` cùng trỏ tới `fe83524d1961b19eeffa2ff6e0c42b89ce255838` (`docs(week6): verify local VN_NEG_44 draft revision`). Ahead/behind `0/0`, working tree sạch. Audit dùng refs hiện có và chưa kiểm tra remote trực tiếp. [Audit VN_NEG_43](vn_neg_43_review_and_validation_gate_audit.md) · [Audit SQLite VN_NEG_44](vn_neg_44_draft_and_validation_gate_audit.md#xác-minh-draft-trong-sqlite-chỉ-đọc)

| Hạng mục | Giá trị xác minh |
| --- | --- |
| Database | `D:\week4_private_human_review\ground_truth_studio.sqlite3`. Truy vấn theo video trả đúng một review và một head. |
| Video và source SHA-256 | `VN_NEG_45` · `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28`. Khớp file media local tại `datasets/negative_videos/VN_NEG_45.mp4`, source metadata, catalog pin và negative manifest. [Manifest](../../data/negative_videos_manifest.json#L1509) |
| Review ID / head | `3ed2a420-1dc0-46f0-b7fc-fb3f8916fab0` |
| Owner / slot / role | `reviewer01` / `annotator_01` / `annotator_01` |
| Status / revision / submitted_at | `DRAFT` / `2` / `NULL` |
| Label và semantic | `label=null`, `payload.decision=CONTAINS_SMOKE` |
| Intervals | `events=[]`, `uncertain_intervals=[]` |
| Evidence và ghi chú | `FULL_VIDEO_REVIEW_VN_NEG_45`. Ghi chú xác nhận xem hết video, không thấy lửa, ghi bụi/khói gây nhiễu và khói từ đốt đồng/rơm rạ ở 36–39 giây. |
| Attestation flags | `attest_full_view=true`, `attest_independent=true`. |
| SHA-256 payload theo audit | `0de410c5b189e04288091094794891e76f588da76df1d8b6061a33153544b275`, khớp audit log Revision 2. |

`review_sessions` không có cột `created_at`/`updated_at`. Các mốc dưới đây được lấy từ `audit_log`, cùng ngày `2026-12-13` (+07:00) và cùng actor `reviewer01`. Hai lần Save ghi cùng hash payload. [Schema](../../ground_truth_studio/review_repository.py#L59) · [Cách tính audit hash](../../ground_truth_studio/review_repository.py#L228)

| Thời điểm (+07:00) | Action | Revision |
| --- | --- | --- |
| `15:17:56.452689` | `START_DRAFT` | — |
| `15:57:10.281667` | `SAVE_DRAFT` | `1` |
| `15:57:13.144191` | `SAVE_DRAFT` | `2` |

## Submit, independent review và chữ ký

- **`DRAFT_SCHEMA_INCOMPLETE` cho Submit, `NOT_SUBMITTED`.** Save Draft cho phép hai danh sách interval rỗng. Submit `CONTAINS_SMOKE` yêu cầu ít nhất một interval `SMOKE` trong `events`, với mốc trong duration, `frame_start`/`frame_end` hợp lệ, source SHA khớp và timestamp provenance rõ. Giá trị được phép là `SOURCE_PTS` hoặc `ESTIMATED_FRAME_INDEX_OVER_FPS`. Metadata Draft hiện ghi `SOURCE_PTS`. Submit còn yêu cầu evidence và xác nhận xem toàn bộ, cùng xác nhận độc lập nếu là lượt A/B. [Service](../../ground_truth_studio/annotation_service.py#L20) · [Interval validation](../../ground_truth_studio/models.py#L42)
- **Chữ ký và A/B `NOT_VERIFIED`.** Không có `SUBMIT_REVIEW`, action mở lượt A/B, reviewer thứ hai, chữ ký payload, adjudication hoặc mục export khớp video/review ID trong dữ liệu đã kiểm tra. Các cờ xác nhận nằm trong Draft. A/B cần hai người đã Submit và kết quả còn chờ phân xử. Hồ sơ điều phối lịch sử giữ `HOLD` và yêu cầu đối chiếu ghi chú `04:10–06:20` vì vượt thời lượng video. [A/B service](../../ground_truth_studio/independent_review.py#L44) · [Audit reviewer thứ hai](../../VN_NEG_45_SECOND_REVIEW_AUDIT_REPORT.md#L20) · [Worksheet điều phối](../../reports/audits/week6/blocker_closure_evidence_20261203/negative_videos_coordinator.csv#L6)

## Decode và Gate

Receipt v2 ở `fe6e22998adb1269ec4b0be081fa1815ea94714a` ghi **`NORMAL_EOF`** cho đúng source SHA trước và sau decode. OpenCV sequential decode, ffprobe frame/packet count và FFmpeg đều ghi **4.695**. Hai lượt ffprobe và FFmpeg exit `0`, stderr sạch và FFmpeg có `progress=end`. PTS liên tục, không có DTS regression, 25 fps, timebase `1/12800` và duration 187,80 s. Metadata cũ ghi 4.698 frame và Gate cũ dùng 187,92 s. [Receipt v2](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_45/record.json#L110) · [Recovery summary](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/VIDEO_TECHNICAL_INTEGRITY_SUMMARY.csv#L69)

`VN_NEG_45` có trong cohort Validation âm tính. CSV local `runs/audits/week6/validation_negative_review_manifest.csv` khớp SHA-256 input Recovery V1 `1a060fdc6beabfc86ebd36520d9c384ebb92b75a867f82ff0f1a7a6c41773979`. Dòng video còn `PENDING_HUMAN_REVIEW`, `attest_full_video_viewed=FALSE`, `PROBED_OPENCV_OK_UNVERIFIED_EOF`. Gate đã commit ở `ee5bcd3f275a07209e9f565219e55e4482a70cd0` vẫn `BLOCKED`, `admissible_far=false`, `phase_3_eligible=false`, Positive `0/5`, Negative `0/13`, exposure `0/5 giờ`. Output local mặc định cũ hơn cũng ghi `BLOCKED`. Trước khi thêm báo cáo, tìm review UUID và evidence reference trong artifact đã commit không có kết quả. [Split](../../datasets/vn_dataset/split_manifest.csv#L2940) · [Gate row](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L186)

## Bằng chứng chỉ đọc và bước tiếp theo

Database được giữ bằng Windows handle chỉ đọc chặn ghi đồng thời. SQLite dùng `mode=ro&immutable=1`, `query_only=ON` và authorizer chỉ cho `SELECT`/`READ`. Truy vấn exit `0` và `total_changes=0`. WAL, SHM và journal vắng mặt trước/sau. SHA-256 toàn file trước/sau cùng là `bbd461f5d4362b1f1eb073982111dc6c029a3698094afbde55a036374a392a9b`, last-write giữ nguyên `2026-12-13T08:57:13.1463389Z`. Audit không chạy Studio, decode, test hay Gate, và không thay đổi dữ liệu.

Reviewer đối chiếu hai frame nguồn tại **36–39 giây**. Nếu khói được xác nhận theo SOP, reviewer thực hiện lưu interval `SMOKE` với mốc frame thật trước khi Submit. Người đánh giá độc lập và điều phối viên phụ trách đối soát thời điểm lịch sử, chữ ký và receipt EOF. Audit này không công nhận MT1 PASS hoặc cho phép Phase 3.

## Tái kiểm tra Revision 7

Trước khi lưu phần bổ sung này, local HEAD và ref tracking Tuần 6 cùng trỏ tới `16150f40e563f7bd65b326a7c571370cd273220b` (`docs(week6): verify VN_NEG_45 draft and Gate evidence`). Đây là commit lưu snapshot Revision 2. Commit `fe83524d1961b19eeffa2ff6e0c42b89ce255838` là audit SQLite của `VN_NEG_44` và nằm trong lịch sử của cả hai ref hiện có. Remote GitHub live chưa được truy vấn.

Đọc lại `D:\week4_private_human_review\ground_truth_studio.sqlite3` xác nhận đúng một record `VN_NEG_45`, review ID `3ed2a420-1dc0-46f0-b7fc-fb3f8916fab0`, là head của `reviewer01` với slot và role `annotator_01`. Trạng thái **`DRAFT`, Revision `7`, `submitted_at=NULL`**. Source SHA khớp catalog và hash lại file media local. Payload vẫn `decision=CONTAINS_SMOKE`, `evidence_ref=FULL_VIDEO_REVIEW_VN_NEG_45`, `events=[]`, `uncertain_intervals=[]`, không có trường `label` cấp payload. Ghi chú vẫn có mốc 36–39 giây. Timestamp interval và frame provenance của đoạn này chưa được lưu, nên không có interval có cấu trúc để kiểm tra lệch timestamp hoặc FPS.

| Action mới | Revision | Thời điểm ngày 2026-12-13 (+07:00) |
| --- | --- | --- |
| `SAVE_DRAFT` | `3` | `16:05:20.194363` |
| `SAVE_DRAFT` | `4` | `16:05:23.216838` |
| `SAVE_DRAFT` | `5` | `16:05:30.714410` |
| `SAVE_DRAFT` | `6` | `16:06:00.042985` |
| `SAVE_DRAFT` | `7` | `16:06:46.069431` |

Cả bảy lần `SAVE_DRAFT` ghi SHA-256 `0de410c5b189e04288091094794891e76f588da76df1d8b6061a33153544b275`. Hash tính lại từ payload Revision 7 khớp audit log. Hai cờ `attest_full_view` và `attest_independent` vẫn `true`. Không có `SUBMIT_REVIEW`, trường chữ ký, action A/B, reviewer thứ hai, adjudication hoặc mục registry export tương ứng. Trạng thái **`DRAFT_SCHEMA_INCOMPLETE`** cho Submit, **`NOT_SUBMITTED`**, **`NOT_SIGNED`**, **`INDEPENDENT_REVIEW_PENDING`**. `CONTAINS_SMOKE` yêu cầu một interval `SMOKE` trong `events`, với mốc giây hữu hạn trong duration, frame ordinal hợp lệ, source SHA và timestamp provenance. [Validator](../../ground_truth_studio/annotation_service.py#L27) · [Schema interval](../../ground_truth_studio/models.py#L42)

Receipt v2 ghi `NORMAL_EOF` cho 4.695 frame tại 25 fps và duration 187,80 s. Preflight của receipt ghi FFmpeg và ffprobe `9.0.2-essentials_build-www.gyan.dev`. Hai lượt ffprobe và full decode FFmpeg exit `0`, stderr rỗng, `progress=end` và PTS liên tục. CSV Gate local vẫn khớp digest input Recovery V1. Gate đã commit và output local cũ vẫn ghi `PENDING_HUMAN_REVIEW`, verdict OpenCV chưa xác minh EOF, `admissible_far=false`, **`GATE_BLOCKED`**, `phase_3_eligible=false`. Không chạy lại Gate hoặc decode. [Preflight](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/preflight.json#L597) · [Receipt](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_45/record.json#L110) · [Gate row](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L186)

SQLite được mở bằng handle chỉ đọc chặn ghi đồng thời, `mode=ro&immutable=1`, `query_only=ON` và authorizer chỉ cho `SELECT`/`READ`. Truy vấn exit `0`, `total_changes=0`. WAL/SHM/journal đều vắng mặt trước và sau. SHA-256 database trước và sau là `2199da99a45fed58917ec03800ac7ee159635d5a721207f2d5d9da82d224d489`. Last-write giữ nguyên `2026-12-13T09:06:46.0806039Z`. Bản cập nhật Tuần 6 chỉ ghi bằng chứng audit.

## Đối chiếu báo cáo Revision 7 trên GitHub với SQLite

`git ls-remote --exit-code origin refs/heads/week6/technical-closure-20261208` trả exit `0` và SHA `3a5e916ca62ad23f16be7ef9fb00ec64b148db4f`, khớp HEAD local và ref tracking tại thời điểm audit. Commit này chỉ sửa báo cáo Markdown. UUID review trong Git xuất hiện ở báo cáo, dưới dạng bằng chứng đối soát SQLite. [Commit báo cáo Revision 7](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/3a5e916ca62ad23f16be7ef9fb00ec64b148db4f)

Truy vấn độc lập lần này vẫn thấy một head `3ed2a420-1dc0-46f0-b7fc-fb3f8916fab0`, `DRAFT` Revision `7`, `submitted_at=NULL`. Hash payload khớp `SAVE_DRAFT` Revision 7 và hash toàn database trước/sau trùng với lần audit ghi ở trên. Không có `SAVE_DRAFT` mới, `SUBMIT_REVIEW`, lượt A/B hoặc adjudication cho video. Source media đã được hash lại và khớp SHA nguồn.

Kết luận theo từng lớp: **`VERIFIED`** cho technical integrity đã pin; **`DRAFT_ONLY`** cho human content review; **`BLOCKED`** cho cohort eligibility và Validation Gate. Mốc 36–39 giây vẫn chỉ có trong ghi chú. Cần lưu event `SMOKE` trên hai frame nguồn nếu reviewer xác nhận khói theo SOP, sau đó mới xét điều kiện Submit. CSV Gate còn `PENDING_HUMAN_REVIEW` với probe OpenCV cũ. Gate đang lưu ghi `admissible_far=false`, `phase_3_eligible=false`. Không chạy lại Gate hay sửa dữ liệu. [Add Event](../../ground_truth_studio/app.py#L242) · [Validator](../../ground_truth_studio/annotation_service.py#L37) · [Gate row](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L186)

## Hướng dẫn reviewer hoàn tất interval `SMOKE`

Đợt đối soát hướng dẫn xác nhận local HEAD và ref GitHub `week6/technical-closure-20261208` cùng trỏ tới `a3735ec34078153bfd64f2b10e8937732c97213f`, hậu duệ trực tiếp của `3a5e916c`. Kết quả `git ls-remote` exit `0`. SQLite vẫn có đúng một review và head, Revision `7`, `DRAFT`, hash payload trùng audit và `events=[]`, `uncertain_intervals=[]`. [Commit baseline](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/a3735ec34078153bfd64f2b10e8937732c97213f)

Studio đánh số frame nguồn từ 0 và hiển thị thời gian theo `PTS[frame] − PTS[0]`. Timeline đã commit có timebase `1/12800`, PTS đầu `512` ticks và 4.695 frame. Digest timeline khớp receipt sau khi khôi phục xuống dòng CRLF. Các ordinal sau là mốc tìm kiếm; reviewer xác định ranh giới khói bằng hình ảnh. [Frame mapping](../../ground_truth_studio/video_service.py#L113) · [Timeline](../../runs/benchmarks/week4_decode_audit_v2/run_20261113/records/VN_NEG_45/timeline.stdout)

| Mốc tìm kiếm | Frame lân cận |
| --- | --- |
| `36,00 s` | `899` = `35,96 s`, `900` = `36,00 s`, `901` = `36,04 s` |
| `39,00 s` | `974` = `38,96 s`, `975` = `39,00 s`, `976` = `39,04 s` |

1. Đăng nhập `reviewer01`, vào **Negative Review → VN_NEG_45 → Mở / tiếp tục phiên review**. Xác nhận đúng nguồn đã pin và `DRAFT · Revision 7`. Nút mở lượt A/B trắng có thể tạo review ID mới và chuyển head. [Mở draft và lượt A/B](../../ground_truth_studio/app.py#L128)
2. Dùng **Tua đến giây** và **Định vị timestamp** gần 36 và 39 giây. Kiểm tra UI báo `SOURCE_PTS`, rồi dùng **Previous Frame / Next Frame** để xác nhận hai ranh giới thật. Bấm **Mark Start** tại frame onset và **Mark End** tại frame offset. Chọn **Nhãn `SMOKE`**, kiểm tra `Onset < Offset` rồi bấm **Add Event**. Danh sách phải hiện nhãn và hai mốc đã đánh dấu. [Điều hướng và đánh dấu](../../ground_truth_studio/app.py#L214)
3. Giữ semantic `CONTAINS_SMOKE` nếu phù hợp với quan sát, cùng `FULL_VIDEO_REVIEW_VN_NEG_45` và notes. Bấm **Save Draft** và kiểm tra thông báo lưu thành công. Revision dự kiến tăng lên 8 nếu không có phiên khác lưu xen giữa. Kiểm tra SQLite chỉ đọc thấy cùng review ID và source SHA, interval `SMOKE` xuất hiện trong `events` cùng frame ordinal, timestamp và provenance, và hash tính lại khớp audit `SAVE_DRAFT` của revision mới. Nếu hash vẫn như Revision 7, interval chưa vào payload. [Save UI](../../ground_truth_studio/app.py#L270) · [Revision và hash](../../ground_truth_studio/review_repository.py#L228)
4. Trước **Submit Review**, kiểm tra interval có nhãn `SMOKE`, hai frame hợp lệ, SHA nguồn, evidence reference và xác nhận xem toàn bộ. Nếu còn nghi vấn về nguồn hoặc ranh giới, giữ Draft để đối chiếu. Điều phối viên xác định cách sử dụng lượt hiện tại trong SOP A/B vì audit log của Revision 7 chưa có marker A/B. Reviewer thứ hai làm lượt độc lập bằng tài khoản riêng. Adjudicator phải là người khác hai reviewer và ghi quyết định, lý do cùng evidence. [Submit validator](../../ground_truth_studio/annotation_service.py#L20) · [A/B requirements](../../ground_truth_studio/independent_review.py#L44) · [Adjudication](../../ground_truth_studio/adjudication_service.py#L26)

Review hoàn tất cho riêng video này vẫn cần đi qua quy trình Gate đã phê duyệt. Snapshot hiện tại có Positive 0/5, Negative 0/13, 12 cặp decode status/verdict OpenCV legacy lỗi, `VN_NEG_48` bị `TRUNCATED_STREAM`, exposure 0/5 giờ và `phase_3_eligible=false`. Còn thiếu trust root/chữ ký, physical split và checkpoint lineage, negative protocol, ledger interval đã ký và coverage theo run. Nếu phiên review xác nhận `SMOKE_PRESENT` theo schema Gate, video vẫn bị loại khỏi negative exposure. [Quy tắc Gate](../../scripts/validate_week6_gate.py#L1463) · [Gate summary](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json#L1)

Audit chỉ đọc xác nhận hash toàn file SQLite trước/sau bằng `2199da99a45fed58917ec03800ac7ee159635d5a721207f2d5d9da82d224d489`, `total_changes=0`, WAL/SHM/journal vắng mặt. Không thực hiện các bước UI, Submit, sign, adjudicate, chạy lại Gate hoặc ghi dữ liệu.
