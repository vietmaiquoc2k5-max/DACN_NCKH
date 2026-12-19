# Thao tác Ground Truth Tuần 6

Nếu Studio hiện đang chạy, mở http://127.0.0.1:8514 trên trình duyệt và dùng phiên hiện có. Khi cần khởi động, dùng PowerShell trong thư mục dự án với cấu hình Ground Truth hiện tại:

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
```

## Canonical và positive

1. Chủ dự án xác nhận 4 AVI trong `AVI_CANONICAL_APPROVAL_PACKAGE.md` theo từng video, SHA-256 và quyền sử dụng. Phiếu này dành cho chủ dự án. Không đưa các khoảng thời gian lịch sử cho reviewer đang làm blind.
2. Reviewer `annotator_02` vào **Đề nghị chỉnh lý POS_08**, nhập lý do “ràng buộc bản khóa FIRE lịch sử và SMOKE hiện hành vào cùng canonical AVI; bảo toàn cả hai revision”, rồi **Gửi yêu cầu**. Quản trị hoặc adjudicator vào **Theo dõi chỉnh lý POS_08** để tra yêu cầu. Trang theo dõi chưa thực hiện phê duyệt nguồn hoặc khóa consensus.
3. Điều phối viên sau phê duyệt nguồn bố trí Reviewer A `annotator_01` vào **Positive Review**, mở đúng POS_07, POS_08, POS_17, POS_18 và hoàn tất phần còn thiếu theo canonical. Reviewer B giữ bản khóa hiện có nếu nguồn, revision, attestation và bằng chứng độc lập được xác nhận. Nếu bằng chứng về độc lập của lượt cũ thiếu, điều phối viên xác minh trước khi dùng lại, rồi phân công một reviewer đủ điều kiện cho phần chưa được kiểm định độc lập.
4. Kiểm tra revision và thời gian dưới **Review Progress**. Đối với bản đã Submit, đối chiếu receipt, source SHA, event frame/PTS và actor theo quyền xem của từng tài khoản. Giữ amendment liên kết với revision gốc. Không đổi offset bằng cách clamp.

## Negative và phân xử

- VN_NEG_03, VN_NEG_51 có quan sát đồng thuận trước đây. Điều phối viên xác minh tính độc lập và ký receipt đúng nguồn trước khi đề nghị công nhận.
- VN_NEG_46. Reviewer B `annotator_02` mở **Negative Review**, lấy đúng draft hiện có và xác minh nguồn/trạng thái trước khi hoàn tất phần còn thiếu. Giữ bản khóa lịch sử.
- VN_NEG_42, 43, 50, 52, 53. Sau khi đủ bằng chứng độc lập, tài khoản `adjudicator` mở **Adjudication**, chọn từng video và xử lý bất đồng trên hai bản khóa. Các ca 44/45/47/49 tiếp tục giữ phân xử sau khi có nguồn kỹ thuật hợp lệ. VN_NEG_48 đi theo quyết định source riêng của chủ dự án.
- Quản trị vào **Tiếp nhận video âm tính**, dùng thư mục incoming hiện trên màn hình. Với cấu hình mặc định hiện có, vị trí là `D:\week4_private_human_review\heldout_validation_incoming`. Nhập tham chiếu nguồn, tài liệu quyền sử dụng và provenance. Đối chiếu hash, nguồn camera và privacy trước khi duyệt cohort. Sau khi cohort được phê duyệt, điều phối hai người độc lập vào **Negative Review**.

## Error Catalog

Người phê duyệt PTS kiểm tra `M0_PTS_APPROVAL_LEDGER.csv` và proposal nguồn, ký riêng từng mapping hoặc một manifest ghi chính xác các mapping được chấp nhận. **Error Catalog Review** dùng tài khoản `annotator_01` hoặc `annotator_02` được phân công. Tái sử dụng 22 submission, xác nhận lượt độc lập còn thiếu. ERR_044 cần kiểm lại anchor draft sau phê duyệt PTS. Các hàng HOLD chờ receipt hợp lệ và đường tích hợp được duyệt, không chỉnh DB hoặc tự sửa timestamp. 19 ca Test chỉ audit.

## Trust root và permit

Chủ dự án chỉ định quản trị trust và người ký thực. Thu proof nhận dạng/độc lập, khóa công khai đã phê duyệt, receipt đã ký cho canonical, review heads, phân xử, split và interval eligibility. Chủ dự án phê duyệt bản tích hợp verifier riêng vì source Gate hiện vẫn có trạng thái `TRUST_VERIFIER_NOT_PROVISIONED`. Không dùng nút Submit hoặc một CSV để thay thế chữ ký dưới protocol. Điều kiện chính xác ghi trong `ACCEPTANCE_INPUTS.md`.

