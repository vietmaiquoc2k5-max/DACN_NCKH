# Hướng dẫn reviewer

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

Đăng nhập tài khoản được giao. Positive Review dùng cho draft đang có sau khi chọn nguồn chuẩn. Negative Review → BẢN NHÁP CỦA TÔI dùng để tiếp tục VN_NEG_46 khi được giao. Negative Review → Toàn bộ video → REVIEWED dùng khi xác nhận riêng VN_NEG_47/50. Không chuyển interval từ một SHA sang SHA khác.
