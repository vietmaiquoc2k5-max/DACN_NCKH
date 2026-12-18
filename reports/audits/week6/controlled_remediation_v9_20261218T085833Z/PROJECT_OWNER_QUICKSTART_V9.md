# Hướng dẫn thao tác
Mở [trung tâm phê duyệt](PROJECT_OWNER_APPROVAL_CHECKLIST.md) trước. Dùng PowerShell tại D:\DACN_NCKH.

Để đọc lại plan receipt mà không tạo dataset:
    $run = Get-Content -LiteralPath (Join-Path $env:TEMP 'firewatch-v9-pointer.txt')
    & '.\.venv\Scripts\python.exe' -B -m scripts.week6.controlled_remediation_v9 --source datasets/dfire --destination datasets/dfire_clean_v1 --plan (Join-Path $run 'plan')

Sau khi đủ điều kiện và được duyệt A02, dùng tùy chọn --materialize-approved-receipt-sha256 cùng SHA của receipt đã duyệt. Ứng viên hiện tại vẫn có label HOLD. Tái tạo plan và đối chiếu lại fingerprint khi điều kiện thay đổi.

Xem NEGATIVE_SOURCE_INTAKE_QUICKSTART.md để ghi evidence cho nguồn mới. Sau khi được cấp tài khoản và khóa nguồn, mở Studio:
    & '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1

Reviewer được giao chỉ mở Positive Review hoặc Negative Review phù hợp. Điều phối viên dùng trang Adjudication để giao hồ sơ đủ điều kiện.
