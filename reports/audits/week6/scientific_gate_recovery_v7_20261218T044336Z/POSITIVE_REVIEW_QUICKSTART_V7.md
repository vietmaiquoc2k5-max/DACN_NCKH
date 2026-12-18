# Hướng dẫn reviewer positive

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

Chờ chủ dự án chốt nguồn. Chọn Positive Review, mở đúng video và SHA được giao. Đánh dấu frame nguồn, thêm event của chính mình, ghi evidence reference và attestation. Không dùng mốc của bản mã hóa khác.
