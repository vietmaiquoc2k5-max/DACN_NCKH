# Ground Truth Review Studio — Session state blocker audit

## 1. Executive Summary

**CONFIRMED từ source** — Nút **Mở / tiếp tục phiên review** xóa `editing_payload` nhưng giữ `editing_review`. Nếu mở lại cùng review ID, điều kiện khởi tạo bỏ qua lần nạp payload và dòng 181 truy cập khóa đã bị xóa. Lỗi có thể xảy ra khi draft vẫn nằm trong SQLite.

**NOT VERIFIED trên instance thật** — Người dùng báo `Negative Review → VN_NEG_03 → Review độc lập`, trạng thái `DRAFT`, Revision 3 và traceback `KeyError: 'st.session_state has no key "editing_payload"'`. Chưa xác định thao tác kích hoạt, review ID, loại lượt hoặc nội dung thực tế của Revision 3.

**BLOCKED theo điều kiện dừng** — Một lần lưu thành công từ Revision 3 có thể thay payload bằng Revision 4 ngay trên cùng hàng. Audit dừng ở source và không chạy Studio, test hoặc truy vấn SQLite thật.

## 2. Git Baseline

| Hạng mục | Baseline tại thời điểm audit |
| --- | --- |
| Branch | `week6/technical-closure-20261208` |
| HEAD | `f7fa109a7c8d17831bf2f2a674594b41d45f5af7` |
| Commit | `docs(week6): document Studio readiness blocker and acceptance order` |
| Timestamp tác giả và commit | `2026-12-12 18:18:08 +07:00` |
| Working tree | Sạch. Nhánh trùng ref tracking local `origin/week6/technical-closure-20261208`. |
| Commit cuối sửa `app.py` | `ed406cca8fced883ec2a35de6a912987e9d69f2e` · `2026-11-15 01:04:35 +07:00` · `feat: implement ground truth studio and week 5 domain adaptation recovery pipeline` |
| Commit cuối sửa `review_repository.py` và `independent_review.py` | `973970918e97cad6ac91d180fb455959601fae67` · `2026-11-13 23:11:54 +07:00` · `feat: add research configurations, ground truth studio, and validation test suite` |

Source và test được đọc từ commit baseline. Traceback, trạng thái màn hình và các trường đã nhập là quan sát runtime do người dùng báo. Trạng thái Git chỉ phản ánh các thay đổi được theo dõi hoặc hiển thị trong `git status`.

## 3. Root Cause

Call path khớp traceback: `main()` tại dòng 395 → `review_page(..., "negative")` tại dòng 363 → đọc `editing_payload` tại dòng 181. Negative, Positive và VN_POS Candidate chạy cùng editor. [Điểm vào](../../ground_truth_studio/app.py#L393) · [Điều hướng](../../ground_truth_studio/app.py#L345)

1. Nút mở đặt `active_review` rồi xóa `editing_payload`. Repository trả về ID hiện có khi tài khoản đã có draft ở slot đó. [Nút mở](../../ground_truth_studio/app.py#L128) · [Tra cứu lượt hiện tại](../../ground_truth_studio/review_repository.py#L204)
2. Editor đọc bản ghi đúng owner, kiểm tra video, hiển thị status và revision, sau đó chờ metadata. Khi metadata sẵn sàng, app chỉ sao chép `review["payload"]` nếu `editing_review` khác ID hiện tại. [Tải bản ghi](../../ground_truth_studio/app.py#L132) · [Khởi tạo payload](../../ground_truth_studio/app.py#L154)
3. Khi ID trùng và khóa payload bị thiếu, nhánh khởi tạo không chạy và dòng 181 phát sinh `KeyError`. Một session đã thiếu khóa có thể gặp lỗi trên lần rerun tiếp theo dù SQLite đọc được draft. [Điều kiện và truy cập khóa](../../ground_truth_studio/app.py#L176)

Trang có guard khi chưa có `active_review`. Điều hướng, seek và rerun sau khi metadata sẵn sàng có thể đưa người dùng trở lại editor. Các đường đó không trực tiếp xóa riêng `editing_payload`. Nút **Mở lượt độc lập trắng A/B** xóa `editing_review` rồi rerun, do đó editor nạp lại payload ngay cả khi backend trả lại cùng ID. Tiêu đề “Review độc lập” được hiển thị chung và không xác định loại lượt. [Guard và nhánh A/B](../../ground_truth_studio/app.py#L132) · [Rerun khi chuẩn bị metadata](../../ground_truth_studio/app.py#L39) · [Seek](../../ground_truth_studio/app.py#L213)

## 4. Evidence

| Phát hiện | Provenance | Vị trí |
| --- | --- | --- |
| Nút mở xóa payload và editor chỉ nạp khi ID đổi | `git blame` quy về `b6a5d086` | [Nút mở](../../ground_truth_studio/app.py#L128) · [Editor](../../ground_truth_studio/app.py#L176) |
| Nhánh A/B xóa marker | `git blame` quy về `97397091` | [A/B](../../ground_truth_studio/app.py#L140) |
| Schema, phân quyền và lưu draft | Đọc từ baseline. Commit cuối của module là `97397091`. | [Schema](../../ground_truth_studio/review_repository.py#L55) · [Authentication](../../ground_truth_studio/review_repository.py#L101) · [Save](../../ground_truth_studio/review_repository.py#L228) |
| Cấu hình và model | Baseline khai báo `streamlit>=1.66,<2` và không track `.streamlit/`. Phiên bản và cấu hình runtime chưa được kiểm tra. | [Requirements](../../ground_truth_studio/requirements.txt#L2) · [Settings](../../ground_truth_studio/config.py#L24) · [Annotation model](../../ground_truth_studio/models.py#L28) |

## 5. Revision 3 Integrity Assessment

- **CONFIRMED** — `review_sessions` giữ payload và metadata nguồn dạng JSON trong `<private_dir>/ground_truth_studio.sqlite3`. `review_heads` trỏ tới lượt hiện tại theo video và slot. `GT_STUDIO_PRIVATE_DIR` có thể thay đường dẫn mặc định. [Settings](../../ground_truth_studio/config.py#L24) · [Schema](../../ground_truth_studio/review_repository.py#L38)
- **CONFIRMED** — Nếu Revision 3 vẫn là draft hiện tại của đúng tài khoản, `start_review()` trả ID, `review()` đọc bản ghi theo owner, sau đó editor sao chép JSON đã giải mã. Mở lại draft hiện tại giữ hàng đó. Thao tác mở có thể tạo hàng mới khi chưa có lượt. Nút A/B có thể tạo backup và chuyển head sang lượt mới, đồng thời giữ hàng cũ. [Load](../../ground_truth_studio/review_repository.py#L190) · [Start](../../ground_truth_studio/review_repository.py#L204) · [A/B start](../../ground_truth_studio/independent_review.py#L21)
- **CONFIRMED** — Save Draft từ Revision 3 cập nhật tại chỗ nếu ID, owner, revision và trạng thái `DRAFT` khớp. Revision tăng lên 4 và payload được thay. Audit log lưu revision và hash. `own_review_history()` giữ lịch sử theo lượt còn trong bảng. Save Draft không tạo bản sao payload cho từng revision. [Review history](../../ground_truth_studio/review_repository.py#L183) · [Save và audit log](../../ground_truth_studio/review_repository.py#L228)
- **NOT VERIFIED** — Chưa xác định payload, owner, slot, head, backup hoặc các audit action của Revision 3 thật. Khi có snapshot SQLite nhất quán đã tồn tại và phản ánh WAL, có thể dùng kết nối chỉ đọc và `SELECT` giới hạn vào review ID, revision, head và audit action. Chỉ đọc các trường review được phép. Constructor của repository có thể chạy schema, migration, cập nhật catalog và snapshot CSV nên không phù hợp làm đường truy vấn chỉ đọc. [Khởi tạo repository](../../ground_truth_studio/review_repository.py#L38) · [Kết nối WAL](../../ground_truth_studio/review_repository.py#L83)

## 6. Review Workflow Assessment

| Hạng mục | Bằng chứng source |
| --- | --- |
| Label và Semantic Decision | Selector **Nhãn** gán label khi thêm hoặc cập nhật interval. Semantic Decision lưu riêng ở `payload["decision"]`. Nếu đã thêm interval `UNCERTAIN`, `VERIFIED_NEGATIVE` bị từ chối khi Save Draft hoặc Submit. Chỉ chọn `UNCERTAIN` trên selector chưa tạo interval. [UI](../../ground_truth_studio/app.py#L223) · [Validation](../../ground_truth_studio/annotation_service.py#L27) |
| Evidence Reference và Review Notes | Các trường có widget key theo review ID và được đưa vào payload. Giá trị đã lưu có thể được nạp lại từ draft. Việc giữ giá trị chưa lưu khi chuyển trang trong phiên thật là **NOT VERIFIED**. [Trường nhập và nút lưu](../../ground_truth_studio/app.py#L262) |
| Save Draft và Submit | Cả hai kiểm tra payload và nguồn. Save giữ `DRAFT`. Submit yêu cầu evidence, xác nhận xem toàn bộ, xác nhận độc lập với lượt A/B và kiểm tra provenance. Hàng `SUBMITTED` bị khóa qua trigger. [Save service](../../ground_truth_studio/annotation_service.py#L20) · [Trigger](../../ground_truth_studio/review_repository.py#L73) |
| Reviewer A/B | Role cố định xác định slot. Đọc bản ghi yêu cầu owner. `person_id` duy nhất và so sánh A/B yêu cầu hai lượt đã Submit với hai `person_id` khác nhau cùng attestation. Độ chính xác của danh tính thật phụ thuộc khâu cấp tài khoản. [Schema](../../ground_truth_studio/review_repository.py#L55) · [Cấp tài khoản](../../ground_truth_studio/review_repository.py#L101) · [Owner check](../../ground_truth_studio/review_repository.py#L196) · [A/B comparison](../../ground_truth_studio/independent_review.py#L44) |

Người dùng báo đã chọn `UNCERTAIN`, `VERIFIED_NEGATIVE`, nhập `FULL_VIDEO_REVIEW_VN_NEG_03` và ghi chú đã xem toàn bộ video. Các giá trị đã lưu, trạng thái Submit và tính hợp lệ khoa học đều **NOT VERIFIED**.

## 7. Regression Risk

- Negative, Positive và VN_POS Candidate dùng cùng editor. Bản sửa cần giữ decision riêng của Negative và kiểm tra split manifest/SHA của Candidate. [Review page](../../ground_truth_studio/app.py#L95) · [Semantic decision](../../ground_truth_studio/app.py#L262)
- A/B, blind re-review và đổi reviewer cần giữ ranh giới giữa các ID và owner. Logout hiện xóa session state. [A/B và blind re-review](../../ground_truth_studio/app.py#L140) · [Logout](../../ground_truth_studio/app.py#L352)
- App đọc revision mới trên mỗi rerun nhưng có thể giữ payload cũ cho cùng ID. Nếu phiên khác đã lưu, Save tiếp theo có thể gửi payload cũ với revision mới và vượt qua kiểm tra xung đột. Đây là rủi ro từ source. Sự cố thực tế trên `VN_NEG_03` chưa được xác minh. [Tải row](../../ground_truth_studio/app.py#L135) · [Payload cache](../../ground_truth_studio/app.py#L176) · [Save](../../ground_truth_studio/app.py#L269)
- Frame marks theo review ID. `edit_event` là khóa chung, nên cần test chuyển lượt trong lúc đang sửa interval. [Annotation state](../../ground_truth_studio/app.py#L225) · [Edit event](../../ground_truth_studio/app.py#L241)

## 8. Proposed Minimal Fix

Nạp `deepcopy(review["payload"])` vào editor khi ID đổi hoặc khi thiếu `editing_payload`. Nạp từ bản ghi đã qua kiểm tra owner trong lần chạy hiện tại rồi cập nhật marker. Nếu bản ghi không còn hoặc bị từ chối truy cập, hủy lựa chọn editor và hiển thị yêu cầu mở phiên phù hợp. Tạo draft vẫn cần thao tác rõ ràng của người dùng. [Tải review](../../ground_truth_studio/app.py#L135) · [Khởi tạo payload](../../ground_truth_studio/app.py#L176)

Giữ revision cùng payload tại thời điểm nạp và dùng revision đó khi Save/Submit. Khi phát hiện xung đột, hiển thị thông báo để reviewer chủ động nạp lại. Sau Save thành công, cập nhật từ row trả về. Gắn trạng thái widget và sửa interval với review ID. Log lý do nạp lại hoặc xung đột, loại trang và revision. Kiểm tra nguy cơ widget cũ ghi ngược vào payload đã nạp và việc mở lại có thể thay nội dung chưa lưu. Giữ mọi payload revision lâu dài cần quyết định riêng về mô hình lưu trữ. [Editor và Save/Submit](../../ground_truth_studio/app.py#L245) · [Compare-and-swap](../../ground_truth_studio/review_repository.py#L228)

## 9. Test Matrix

**NOT RUN** — Test hiện có bao phủ luồng UI Save/Submit và sửa interval, reload repository, cạnh tranh ghi, phân quyền, A/B và Candidate UI. Khoảng trống trực tiếp là mở lại cùng ID khi marker còn nhưng payload đã mất. [UI](../../tests/test_gt_studio_ui.py#L22) · [Draft và concurrency](../../tests/test_gt_studio_annotations.py#L55) · [Reviewer isolation](../../tests/test_gt_studio_independence.py#L10) · [A/B](../../tests/test_gt_studio_independent_rounds.py#L8) · [Candidate UI](../../tests/test_preannotation_studio.py#L71)

| Ca trên fixture cô lập | Kỳ vọng |
| --- | --- |
| Negative Review lần đầu | Trang yêu cầu mở lượt. Điều hướng không tạo hàng. |
| `VN_NEG_03` ở Revision 3 | Mở hai lần cùng ID. Payload đúng, revision và hash trong SQLite giữ nguyên. |
| Chuyển trang rồi quay lại | Đúng video, review ID, evidence, notes và intervals. |
| Rerun do metadata, seek hoặc widget | Editor vẫn dùng được, revision giữ nguyên. |
| Thiếu `editing_payload`, marker còn | Cùng ID nạp được payload. Không ghi draft. |
| Có draft nhưng editor chưa nạp | Khôi phục bản ghi của đúng reviewer khi mở. |
| Không có draft | Hiện trạng thái chưa mở hoặc phiên không còn. Chỉ tạo Revision 0 sau thao tác mở có chủ đích. |
| Reviewer khác đăng nhập | Draft, widget và interval của tài khoản cũ không xuất hiện. |
| Lượt A/B | Hai slot tách biệt, lượt mới rỗng, mở lại đúng ID và giữ lượt trước. |
| Save Draft và tải lại | Draft giữ đủ trường, chỉ tăng revision có chủ đích và từ chối writer có revision cũ. |
| Lịch sử | Mở/rerun giữ Revision 3. Save theo mô hình hiện tại giữ các lượt cũ và bản đã Submit. |
| Positive và VN_POS Candidate | Mở lại được cùng ID. Candidate vẫn kiểm tra manifest và SHA. |

## 10. Human Actions Required

Người có thẩm quyền xác định private directory của tiến trình Studio và cung cấp snapshot SQLite nhất quán đã tồn tại hoặc kết quả truy vấn read-only đã lọc. Trong lúc chờ đối soát, giữ phiên và tránh thao tác Save Draft, Submit Review, nạp CSV hoặc mở lượt A/B trắng trên hồ sơ cần kiểm tra. Tạo snapshot mới hoặc triển khai bản sửa cần phê duyệt riêng.

## 11. Final Status

| Hạng mục | Trạng thái |
| --- | --- |
| Git baseline, nguyên nhân source, call path và cơ chế lưu | **CONFIRMED** |
| Nút kích hoạt traceback và loại lượt runtime | **PARTIAL** |
| Payload và nguồn gốc Revision 3 thật | **NOT VERIFIED** |
| Xác minh bằng thao tác trên Studio hoặc SQLite thật | **BLOCKED** |
| Studio và regression tests | **NOT RUN** |

Audit chỉ đọc commit và trạng thái Git. File này ghi lại kết quả audit cho dự án Tuần 6.
