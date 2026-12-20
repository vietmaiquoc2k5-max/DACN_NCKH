# Các thao tác còn cần thẩm quyền

Studio đang mở tại http://127.0.0.1:8514. Không cần tạo phiên mới. Mở đối tượng bằng chính tài khoản đã giữ phiên.

| Role | Đối tượng | Thao tác trong Studio hoặc hồ sơ | Receipt cần có |
| --- | --- | --- | --- |
| annotator_02 | POS_08 | **Đề nghị chỉnh lý POS_08** → ghi liên kết FIRE lịch sử và SMOKE hiện hành trên AVI đã đối chiếu → **Gửi yêu cầu** | `POS08_AMENDMENT_REQUESTED`, đúng hai revision đã khóa |
| Chủ dự án | POS_07/08/17/18 | Duyệt source SHA, quyền và timeline trong `CANONICAL_AVI_DOSSIER.json` | Owner-signed canonical receipt |
| annotator_01 | POS_07 rev 3, POS_08 rev 3, POS_17 rev 4, POS_18 rev 7 | **Positive Review** → chọn đúng **Video nguồn** → **Mở / tiếp tục phiên review**. Sau canonical approval, bổ sung interval còn thiếu bằng frame/PTS do reviewer tự xác định | Revision và audit của chính reviewer; giữ full-view đã attest ở bản hiện có |
| Điều phối / đúng hai reviewer | VN_NEG_03/51 | Xác minh độc lập rồi từng reviewer dùng **Tải bản review để ký độc lập** trên submission của mình | Hai receipt gắn actor, source, scope, review ID và revision |
| annotator_02 | VN_NEG_46 rev 0 | **Negative Review** → **BẢN NHÁP CỦA TÔI** → **Tiếp tục VN_NEG_46**. Chỉ Submit sau khi phần quyết định và xác nhận xem đầy đủ hợp lệ | Một receipt đúng draft hiện hữu |
| adjudicator | VN_NEG_42/43/50/52/53 | Sau khi xác minh tính độc lập, dùng **Adjudication** → chọn video → **Ghi quyết định phân xử** | Receipt giới hạn đúng cặp review SHA và PTS |
| pts_approver, sau đó admin | 38 ca HOLD | Approver ký danh sách ID đã xác minh theo ledger. Admin dùng **Điều phối PTS M0** → nhóm nguồn → **Receipt PTS đã ký** → **Xác minh và nhập receipt PTS** | Audit chỉ cho các case đã ký. Test vẫn audit-only; rev draft không bị sửa |
| Chủ dự án / quản trị | 257 nhóm D-Fire, 48 nguồn âm ngoài cohort | Duyệt bằng chứng provenance/quyền theo nhóm sau khi làm rõ tham chiếu Train/Test. Giữ PA1, 653 quarantine và dataset gốc | Quyết định theo nhóm hoặc scope mới do chủ dự án ký |
| Quản trị trust / permit issuer | Official run | Provision public keys và owner-signed scope qua kênh độc lập, rồi kiểm tra permit thật | Root/scope pins, exact manifests và signed permit |

`HUMAN_RECEIPT_PREVIEW.json` dành cho điều phối, có tham chiếu revision/hash cần ký khi các thẩm quyền đã đủ. Không dùng preview để cung cấp nhãn hay quyết định của người khác cho reviewer blind.

Các file preannotation `VN_POS_*` tìm được chưa gắn được với chính reviewer A, đúng video `POS_*` và canonical AVI. Không nhập chúng vào draft A. Người dùng chỉ cần bổ sung phần interval thực sự còn thiếu.

M0 hiện có 22 submission. Có 41 ca non-Test trong 60 ứng viên; nếu mục tiêu 50 theo protocol phải đạt hoàn toàn ở non-Test thì cần ít nhất 9 ứng viên mới hợp lệ, kể cả khi mọi ca non-Test hiện có đều được chấp nhận. Không lựa chọn hoặc điều chỉnh Operating Point từ 19 ca Test.

