# Hướng dẫn chủ dự án

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

Xem HUMAN_ACTION_QUEUE.csv theo thứ tự. Chốt nguồn và quyền sử dụng trước khi giao việc. Chỉ chia sẻ queue blind và nguồn đã duyệt cho reviewer; dùng tài khoản adjudicator cho các cặp được phép phân xử.
