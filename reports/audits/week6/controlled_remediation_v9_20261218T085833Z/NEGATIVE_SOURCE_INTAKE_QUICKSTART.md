# Intake ứng viên âm tính
Chuẩn bị metadata JSON riêng có acquisition_reference, rights_reference, acquired_on (YYYY-MM-DD) và source_group. Chuẩn bị registry JSON có sha256, source_group và split cho từng nguồn đã biết. Điều phối viên xác minh registry, giấy phép và nguồn ảnh trước khi phân công A/B.

Từ PowerShell tại repo:
    $registrySha = (Get-FileHash -Algorithm SHA256 -LiteralPath .\\registry.json).Hash.ToLowerInvariant()
    .\\.venv\\Scripts\\python.exe -B -m scripts.week6.intake_negative_candidate_v9 --incoming datasets/heldout_validation_incoming --video clip.mp4 --metadata .\\metadata.json --registry .\\registry.json --registry-sha256 $registrySha --output <new-private-evidence-folder>

Sau khi chủ dự án duyệt catalog và source SHA, dùng Studio hiện có:
    .\\.venv\\Scripts\\python.exe -B -m streamlit run ground_truth_studio/app.py

Điều phối viên giao từng reviewer nguồn đã duyệt qua Negative Review và không cho xem kết quả người kia. Intake chỉ tạo biên nhận, chưa có tích hợp tự thêm vào catalog Studio.
