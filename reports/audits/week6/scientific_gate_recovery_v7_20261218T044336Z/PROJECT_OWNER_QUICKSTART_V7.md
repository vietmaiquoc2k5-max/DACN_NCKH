# Hướng dẫn chủ dự án

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

Dùng mẫu xác minh người review trong hệ thống riêng. Gửi queue blind và nguồn tương ứng, tách tài liệu đối chiếu nhãn. Giao queue adjudication cho vai trò được cấp quyền. Cấp approved policy pin qua quy trình riêng. Không công bố manifest đến khi có đủ receipt và thẩm quyền.
