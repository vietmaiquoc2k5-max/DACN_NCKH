# Hướng dẫn reviewer negative

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

Vào Negative Review → Toàn bộ video hoặc BẢN NHÁP CỦA TÔI → Tiếp tục. Khớp nguồn SHA, tự xem cả video, ghi môi trường, confounder và interval. Save Draft rồi Submit khi đủ xác nhận. Đối với lượt trắng A/B, chỉ dùng nguồn và queue blind được giao.
