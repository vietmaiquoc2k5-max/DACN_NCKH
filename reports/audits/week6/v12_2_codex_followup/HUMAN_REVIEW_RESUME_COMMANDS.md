# Tiếp tục Ground Truth Studio

Studio hiện được phát hiện đang lắng nghe tại http://127.0.0.1:8514. Phiên này đã được mở trong trình duyệt. Dùng thanh **Điều hướng** sau khi đăng nhập để chọn **Đề nghị chỉnh lý POS_08**. Route Streamlit này chỉ hiện với `annotator_02`.

Nếu lần sau Studio đã dừng, dùng:

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
```

Sau khi nhận đủ receipt khoa học, xác minh theo đường trust chính thức ở thư mục kết quả mới. Hiện tại lệnh `scripts/validate_week6_gate.py --trust-root <public-root.json> --signed-bundle <bundle.json> --output-dir <new-dir>` chỉ cho chẩn đoán fail-closed vì scope khoa học chưa được pin độc lập. Giữ Phase 3 khóa cho tới khi tích hợp và nghiệm thu verifier chính thức.

