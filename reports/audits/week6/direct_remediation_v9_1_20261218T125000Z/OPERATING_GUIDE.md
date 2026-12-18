# Thao tác V9.1

## Kiểm tra kế hoạch materialize

Dry-run đọc biên nhận và không ghi dataset.

    $plan = Join-Path $env:TEMP 'firewatch-v9_1-strict-plan'
    & '.\.venv\Scripts\python.exe' -B -m scripts.week6.controlled_remediation_v9 --source datasets/dfire --destination datasets/dfire_clean_v1 --plan $plan

Sau khi xử lý các blocker và có phê duyệt chính xác, lệnh materializer nhận --materialize-approved-receipt-sha256 với SHA được duyệt. Ba manifest đầy đủ cần dùng ở thư mục $plan. Bản CSV bàn giao trong Git phục vụ kiểm toán. Đích đã tồn tại được bảo vệ khỏi ghi đè.

## Studio

Reviewer 2 mở **Đề nghị chỉnh lý POS_08**. Hệ thống ràng buộc lý do, cùng SHA nguồn, SUBMIT audit, hash hai payload và phiên SMOKE hiện hành, rồi ghi yêu cầu vào audit. Người có quyền mở **Theo dõi chỉnh lý POS_08**. Yêu cầu này chờ xác minh canonical và quyết định của con người trước khi có annotation mới.

Admin đặt tệp mới trong heldout_validation_incoming bên dưới thư mục private của Studio và mở **Tiếp nhận video âm tính**. Luồng kiểm SHA nguồn, nhóm đã khai báo, trùng với catalog và hồ sơ intake cũ, cùng EOF nghiêm ngặt. Kết quả là biên nhận riêng hoặc cách ly. Catalog thiếu phân vùng hay provenance đầy đủ tiếp tục chặn việc tiếp nhận chính thức.

## Permit huấn luyện

Bốn entry point đang quản lý đều yêu cầu FIREWATCH_TRAINING_PERMIT và FIREWATCH_TRAINING_PERMIT_SHA256. Pin phải do operator cấp riêng. Permit ràng buộc phiên bản schema, operation, tham số, thời hạn, output, trạng thái resume, dataset fingerprint và SHA input. Với replay phải có fingerprint manifest. Lệnh huấn luyện mới và pin production cần phê duyệt riêng.

Biên nhận phương án nghiêm ngặt SHA-256: a564d0f819f854bb350999f06159ae872b9222009a2098b39365c71a46038fc8. Đây là fingerprint của dry-run còn HOLD, chưa phải biên nhận cho phép build.
