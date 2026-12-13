# POS_17 — kiểm toán Positive Review, Save Draft và nguồn video

**Tái kiểm tra: `SAVE_DRAFT_VERIFIED_LOCAL`, Revision 4, payload chưa có event.** Bản đọc lại SQLite khớp audit log của Draft. Việc lưu event SMOKE cho lượt này chưa được xác nhận vì payload đọc lại có `events=[]`. Git có một event SMOKE lịch sử từ **0,40 đến 20,10 giây**, trạng thái `pending_verification`. Quan hệ AVI–MP4 vẫn `BLOCKED`. Gate Recovery V1 giữ `VAL_POS_17_SMOKE` ở `PENDING_REVIEW` và `phase_3_eligible=false`.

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
| Event POS_17 lịch sử | **VERIFIED** | `events.jsonl:27` có đúng một record cho ID `POS_17`, label `SMOKE`, **0,40–20,10 giây**, `pending_verification`. |
| FIRE hoặc trùng trong GT lịch sử | **VERIFIED trong phạm vi events.jsonl** | Không có record FIRE hoặc record POS_17 thứ hai. Worksheet và Gate tham chiếu cùng event lịch sử. |
| Interval lịch sử trong biên thời lượng | **VERIFIED về biên** | Nằm trong thời lượng đã ghi nhận của cả AVI và MP4. Audit EOF ánh xạ offset sang native PTS 20,12 giây của MP4, vẫn `PENDING_INDEPENDENT_REVIEW`. |
| Source binding giữa Studio catalog và worksheet | **BLOCKED** | Catalog dùng AVI, worksheet pin MP4 khác SHA và timeline. |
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

## Đối soát bổ sung về provenance và receipt

Trước khi cập nhật tài liệu, HEAD local và nhánh GitHub `week6/technical-closure-20261208` cùng trỏ tới `bc9648c342d8c9be4799b4f7a03c8944134ae944`. Commit đó chỉ thêm báo cáo kiểm toán ban đầu. Tìm chính xác `FULL_VIDEO_REVIEW_POS_17` trong lịch sử tài liệu và artifact đã kiểm tra chỉ tìm thấy báo cáo, chưa thấy review record hoặc receipt độc lập. [Diff báo cáo ban đầu](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/bc9648c342d8c9be4799b4f7a03c8944134ae944)

| Hạng mục | Kết quả đối soát |
|---|---|
| AVI đã commit | `git ls-tree` tìm thấy `FireSmokeLabeler/videos/testpos06.822.avi`, Git blob `123fb3987fd5737f68be5ce2bbaabf0eeb8b8833`. SHA-256 tính từ toàn bộ 1.420.202 byte Git blob là `fb28263a6215465aaa617ddc52e4f08d498f37dcbc7a80687282f0722fa4975b`, khớp artifact Recovery V1 cho cả hai đường dẫn AVI. |
| AVI tại đường dẫn ưu tiên và MP4 worksheet | Cây của HEAD đã kiểm tra không chứa `datasets/test_videos/pos/testpos06.822.avi` hoặc `datasets/negative_videos/VN_POS_17.mp4`. SHA MP4 được đối chiếu giữa worksheet và receipt decode `VN_POS_17`, chưa được tính lại từ media. |
| Quan hệ nội dung và timeline | **BLOCKED.** Hai SHA và hai timeline khác nhau. Worksheet ghi original parent timeline chưa xác minh. Báo cáo EOF ghi PTS tương ứng với mốc trên MP4, chưa có ánh xạ frame/PTS từ AVI sang MP4 hoặc bằng chứng về đoạn cắt, nguồn cha hay nội dung tương ứng. |
| Sự kiện lịch sử | Đọc lại `events.jsonl` cho đúng ID `POS_17` thu được một event `SMOKE`, `0,40–20,10` giây, `pending_verification`. Không thấy FIRE hoặc event POS_17 thứ hai trong file này. |

[Blob AVI GitHub](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/bc9648c342d8c9be4799b4f7a03c8944134ae944/FireSmokeLabeler/videos/testpos06.822.avi) · [Receipt MP4](../../runs/benchmarks/vn_pos_preannotation/run_20261114_6942fa56/records/VN_POS_17/record.json) · [Worksheet dòng 5](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv#L5)

### Transaction và bằng chứng đọc lại

Studio tạo review ID riêng và giữ owner, video, slot, revision, trạng thái, payload và metadata nguồn trong `review_sessions`. Nút Save Draft chuyển review ID, revision và payload sang `AnnotationService.save`. Service kiểm tra owner và nguồn rồi gọi repository. Repository cập nhật đúng owner, revision và trạng thái `DRAFT`, tăng revision và ghi `SAVE_DRAFT` trong cùng giao dịch. Bản ghi audit có actor, ref là review ID, timestamp UTC, revision mới và SHA-256 của `json.dumps(payload, sort_keys=True).encode()`. Sau giao dịch, repository gọi `self.review(token, review_id)` để trả bản ghi đọc lại. Luồng này ghi hash và đọc lại record. Việc xác minh hash của bản đọc lại cần đối chiếu với audit event tương ứng. [Nút Save Draft](../../ground_truth_studio/app.py#L279) · [Dữ liệu nguồn và payload](../../ground_truth_studio/annotation_service.py#L20) · [Giao dịch và audit hash](../../ground_truth_studio/review_repository.py#L228) · [Audit timestamp](../../ground_truth_studio/review_repository.py#L97)

**NOT VERIFIED cho lượt POS_17 được báo.** Chưa có artifact ghi đồng thời ID, reviewer/slot, revision, timestamp, SHA nguồn, evidence ref, payload và `SAVE_DRAFT` có hash khớp bản đọc lại. Kết quả trên chỉ xác nhận thiết kế của Studio. Không đọc SQLite, không mở video để đánh giá nội dung, không tạo event và không thay đổi interval hoặc cohort.

### Gate và test

Gate snapshot gần nhất trong Git vẫn ghi `VAL_POS_17_SMOKE=PENDING_REVIEW`, thiếu annotator_02, `0/5` positive events agreed, `BLOCKED` và `phase_3_eligible=false`. Kiểm tra bằng Git và script đọc blob trong bộ nhớ hoàn tất exit `0`. **NOT_RUN** cho pytest vì bản cập nhật chỉ sửa tài liệu. Không chạy Phase 3. [Gate snapshot](../../reports/audits/week6/gt_recovery_v1_20261212T025600Z/raw/gate_audit/validation_gate_result.json)

## Xác minh receipt và provenance tại `943cd16e`

Trước lần cập nhật này, HEAD local và GitHub của `week6/technical-closure-20261208` cùng là `943cd16ed4441ad1f562fe0a9d984be421d2d53e`. Working tree và index sạch. Kết luận bên trên các mục lịch sử mô tả phạm vi Git của lần trước. Lần này đã đối chiếu đúng video qua bản đọc SQLite chỉ đọc và chỉ đưa kết quả kỹ thuật tối thiểu vào báo cáo. Database, payload nguyên văn, tên tài khoản, notes và giá trị evidence ref thực tế được giữ ở nơi lưu nội bộ. [Commit trước](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/943cd16ed4441ad1f562fe0a9d984be421d2d53e)

| Hạng mục receipt | Kết quả đọc lại |
|---|---|
| Review ID và slot | `8711ae32-8aed-4f3b-9e30-f2f88b3c78e3`, `POS_17`, head của `annotator_01`. Actor của các sự kiện audit khớp owner của record. |
| Trạng thái và revision | `DRAFT`, Revision **4**, `submitted_at=NULL`. Chỉ một review POS_17 trong database đã đọc. |
| Audit timestamp UTC | `START_DRAFT` lúc `2026-12-13T15:06:53.298116+00:00`. `SAVE_DRAFT` Revision 4 lúc `2026-12-13T15:11:59.971068+00:00` (22:11:59 +07:00). |
| Hash và readback | SHA-256 tính lại theo đúng `json.dumps(payload, sort_keys=True).encode()` là `3f5bcef4a246647b67f809ff96af8cecf453e2a990f1f44840244e79ec48bd67`. Hash khớp sự kiện `SAVE_DRAFT` của cùng ID và Revision 4. Cả bốn lần lưu ghi cùng hash. |
| Source | Studio catalog trỏ `datasets/test_videos/pos/testpos06.822.avi`. Snapshot nguồn trong review ghi SHA AVI `fb28263a6215465aaa617ddc52e4f08d498f37dcbc7a80687282f0722fa4975b`, `SOURCE_PTS`, 201 frame, 10 fps và 20,10 giây. |
| Nội dung payload | `events=[]`, `uncertain_intervals=[]`, `decision=""`. Có notes. `attest_full_view=true` và `attest_independent=true`. Evidence ref có giá trị nhưng **khác** `FULL_VIDEO_REVIEW_POS_17` khi so sánh chính xác. Chưa có interval SMOKE hoặc FIRE trong Draft này. |
| Vòng đời review | Chưa có `SUBMIT_REVIEW`, lượt thứ hai hoặc adjudication trong snapshot. Hai cờ xác nhận thuộc cùng Draft. |

**Root cause của phần event còn thiếu.** Bản lưu thành công chứa danh sách event rỗng. UI chỉ đưa event vào payload khi thêm hoặc cập nhật interval. Save Draft có thể lưu danh sách rỗng, kèm notes và các cờ xác nhận. Audit chứng minh payload đã lưu, chưa xác định được thao tác UI nào dẫn đến danh sách rỗng. Event SMOKE lịch sử không được tính là event của Draft Revision 4. [Add Event](../../ground_truth_studio/app.py#L242) · [Save Draft](../../ground_truth_studio/app.py#L279) · [Validator](../../ground_truth_studio/annotation_service.py#L20)

**Nguồn AVI và MP4.** Tính SHA-256 bằng `Get-FileHash` trên đúng hai đường dẫn nguồn đã ghi nhận. AVI **1.420.202 byte** khớp SHA trong Draft và blob AVI đã commit. MP4 **307.904.523 byte** khớp SHA `12b0557237d1f68acf667f8574011b4ff542d3241305fd4efab8d06bf541408e` trong worksheet và receipt preannotation. Receipt MP4 ghi `NORMAL_EOF`, 37.511 frame, 25 fps và stream **1.500,44 giây**. Bằng chứng xác nhận danh tính byte của hai file. Chưa có bằng chứng nguồn cha, đoạn cắt, offset hoặc bảng ánh xạ frame/PTS giữa chúng. Quan hệ nội dung và timeline **`BLOCKED`**. [Receipt MP4](../../runs/benchmarks/vn_pos_preannotation/run_20261114_6942fa56/records/VN_POS_17/record.json) · [Worksheet](../../reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv#L5)

### Cơ chế receipt tối thiểu đề xuất

Người có quyền đọc Studio giữ bản receipt đầy đủ trong khu vực riêng. Trong một snapshot nhất quán, đọc row theo video/review ID và slot, lấy audit event `SAVE_DRAFT` cùng ref, revision và actor, rồi tính lại hash trên **payload gốc** theo serializer của repository. Giữ timestamp UTC, source path/SHA, evidence ref, các event với frame/PTS và provenance, cùng kết quả so khớp hash. Khi chia sẻ qua Git, dùng bản tóm tắt đã lọc như bảng trên. Bản đã lọc phục vụ kiểm tra trạng thái và trỏ tới bằng chứng nội bộ. Việc tái tính hash gốc cần payload gốc trong khu vực được phép đọc.

### Kiểm tra và trạng thái

- Truy vấn POS_17 chạy bằng `.\.venv\Scripts\python.exe -B -` với SQLite `mode=ro&immutable=1` và `PRAGMA query_only=ON`, exit **0**. Trước/sau có cùng fingerprint database, không có sidecar và `total_changes=0`. Không gọi repository constructor hoặc chạy Studio.
- Tính SHA-256 hai file nguồn bằng `Get-FileHash -Algorithm SHA256 -LiteralPath <source>`, cả hai thành công trong lượt kiểm tra exit **0**. Bước này kiểm tra byte, không giải mã lại hoặc đánh giá nội dung video.
- **`NOT_RUN` pytest:** commit chỉ sửa báo cáo. Không chạy Gate hay Phase 3.
- Một record SMOKE lịch sử vẫn ở `pending_verification`. Gate `BLOCKED`, `VAL_POS_17_SMOKE=PENDING_REVIEW`, `phase_3_eligible=false`. Lượt Draft mới đã lưu và chưa có event, Submit, reviewer thứ hai hoặc adjudication.

## Bằng chứng cần bổ sung

Reviewer mở lại đúng Draft POS_17 ở Revision 4 và xác nhận SHA AVI. Nếu xác nhận có SMOKE, đánh dấu hai frame do chính reviewer xác định, chọn SMOKE, bấm **Add Event** và kiểm tra event xuất hiện trong danh sách. Kiểm tra evidence ref theo quy ước `FULL_VIDEO_REVIEW_POS_17`, sau đó chính reviewer Save Draft và kiểm tra revision kế tiếp, payload đọc lại cùng audit hash. Nếu có phiên lưu xen giữa, tải lại revision hiện hành trước khi chỉnh. Reviewer thứ hai thực hiện lượt độc lập trên cùng nguồn trước khi phân xử.

Điều phối viên cần xác nhận nguồn có thẩm quyền cho event. Nếu đề xuất dùng MP4 cho sự kiện đã review trên AVI, cần bằng chứng nguồn cha hoặc đoạn cắt và ánh xạ frame/PTS giữa hai SHA. Nếu chưa có ánh xạ, tiếp tục giữ trạng thái `BLOCKED` cho provenance và `PENDING_REVIEW` cho event.
