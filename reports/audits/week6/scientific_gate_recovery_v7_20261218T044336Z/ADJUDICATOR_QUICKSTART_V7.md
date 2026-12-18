# Hướng dẫn adjudicator

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

Đăng nhập vai trò adjudicator do quản trị viên cấp. Chọn Adjudication và Video ID đã được giao. Kiểm tra nguồn, hai revision hiện hành, bằng chứng độc lập và lý do. Chỉ tự đưa quyết định khi được ủy quyền. Giữ adjudication và receipt có chữ ký trong hệ thống riêng.
