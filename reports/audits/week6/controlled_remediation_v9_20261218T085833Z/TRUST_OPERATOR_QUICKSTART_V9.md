# Hướng dẫn người vận hành trust

1. Chủ dự án chỉ định operator theo A12, xác minh hai người thật và quyền tài khoản qua kênh riêng. Chuẩn bị public-key roster theo slot và chính sách có phiên bản. Private key nằm ngoài Git và do chủ khóa giữ.
2. Đối chiếu fingerprint public key trong PowerShell bằng ssh-keygen -l -E sha256 -f <public-key-file>. Xác nhận ngoài băng với từng chủ khóa. Hash policy theo canonical_bytes hiện có trong ground_truth_studio/v6_review_staging.py và ghi digest riêng do chủ dự án duyệt.
3. Tạo statement qua luồng của chính reviewer sau khi đã khóa SUBMITTED. Ký byte chuẩn qua namespace firewatch-week6-review-v1, đúng policy digest. Người vận hành cung cấp current_heads có thẩm quyền cho verify_pair. Chỉ công bố tham chiếu, scope, thời gian, trạng thái xác minh và hash receipt.
4. Khi đổi khóa, phê duyệt policy/pin mới theo cùng quy trình. Thu hồi khóa cũ, nhập effective time và lưu lịch sử policy. Khi nghi lộ khóa, giữ HOLD hồ sơ bị ảnh hưởng tới khi có quyết định khôi phục.
5. Cơ chế xác minh hiện nay dùng OpenSSH, Ed25519, source SHA và native PTS. Kết quả verify_pair thuộc quarantine và chưa nhập Gate. Fixture đạt không cấp quyền production. Chờ A12 và review vận hành trước khi công bố trust root.
