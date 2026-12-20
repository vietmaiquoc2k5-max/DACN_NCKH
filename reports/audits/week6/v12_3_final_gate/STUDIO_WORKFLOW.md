# Ground Truth Studio — thứ tự thao tác Tuần 6

Mở http://127.0.0.1:8514. Codex đã mở phiên Studio đang chạy. Đăng nhập bằng tài khoản của đúng người được phân công.

| Bước | Role và đối tượng | Thao tác | Bằng chứng cần lấy |
| --- | --- | --- | --- |
| 1 | `annotator_02`, POS_08 | **Đề nghị chỉnh lý POS_08** → ghi liên kết FIRE lịch sử và SMOKE hiện tại trên AVI `posVideo6.875.avi` → **Gửi yêu cầu**. `admin` hoặc `adjudicator` mở **Theo dõi chỉnh lý POS_08** | Yêu cầu đã lưu, tham chiếu cả hai revision. Giữ interval: AVI 25,8 s, MP4 10,706089 s |
| 2 | Chủ dự án, POS_07/08/17/18 | Dùng phiếu canonical AVI đã có, xác nhận path, source SHA-256, quyền và native timeline. Reviewer A chỉ bổ sung phần còn thiếu dưới **Positive Review** sau phân công | Canonical receipt có chữ ký hợp lệ; review ID/revision khóa đúng nguồn |
| 3 | Điều phối và hai reviewer, VN_NEG_03/51 | Kiểm chứng hai lượt thực sự độc lập và đúng nguồn; tra bản đã Submit theo từng tài khoản dưới **Review Progress** | Hai signed review receipts gắn actor riêng, review ID/revision, source/timeline SHA, blind và full-view attestation |
| 4 | `annotator_02`, VN_NEG_46 | **Negative Review** → mở đúng draft hiện hành → xác nhận giờ xem và nguồn → **Submit Review** chỉ khi bản đã hoàn chỉnh | Submit receipt và revision đã khóa. Nếu bất đồng, đưa đến bước 5 |
| 5 | `adjudicator`, VN_NEG_42/43/50/52/53 | **Adjudication** → **Video cần phân xử** → đối chiếu hai lượt sau khi độc lập đã xác minh → chọn quyết định và interval → **Ghi quyết định phân xử** | Quyết định lưu cùng provenance và hash của cả hai bản khóa; chữ ký scope-bound |
| 6 | PTS approver độc lập, 38 mapping gồm ERR_044 | Dùng `M0_PTS_APPROVAL_LEDGER.csv`; đối chiếu source SHA, frame, offset và native PTS; ký phiên bản ledger đã chọn. Studio chưa có nút phê duyệt PTS hàng loạt | Ledger ký bởi role `pts_approver`; không tự giải phóng HOLD |
| 7 | Reviewer được giao, M0 | **Error Catalog Review** → chọn ca → **Verify and open original evidence** → **Save Draft** hoặc **Submit Review** khi hệ thống cho phép và quyết định đã hoàn tất | Nguồn/frame/checkpoint và review revision. Dùng lại 22 submission; 19 Test chỉ audit |
| 8 | Chủ dự án / quản trị trust / permit issuer | Đối chiếu `DFIRE_SOURCE_DECISIONS.csv` đối với 752 dòng Train/Val; duyệt chứng cứ theo nhóm. Tạo và pin hồ sơ scope, public-key registry và permit bằng quy trình provision đã có | Scope owner-signed, hai pin được cấp qua kênh quản trị riêng, permit gắn scope và đúng hash thực tế |

Nếu Studio đã dừng, khởi động từ `D:\DACN_NCKH`:

```powershell
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
```

