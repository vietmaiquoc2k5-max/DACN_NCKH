# Môi trường regression — W8V3-20261130-7d6cb0ac

**BLOCKED** chờ quyền tạo worktree và cài lớp test. Đã kiểm đúng interpreter `D:/workspace/DACN_NCKH/.venv/Scripts/python.exe`. Lỗi đã xác định là thiếu package phát triển trong interpreter này. Không thấy xung đột dependency đã cài theo pip check; khác runtime CUDA trong báo cáo cũ.

| Lệnh | Exit | Kết quả |
|---|---:|---|
| `.venv/Scripts/python.exe --version` | 0 | 3.11.9 |
| `.venv/Scripts/python.exe -m pip show pytest` | 1 | Package not found |
| `.venv/Scripts/python.exe -m pip check` | 0 | No broken requirements found |
| `.venv/Scripts/python.exe -m pip freeze` | 0 | torch 2.15.0, torchvision 0.29.2, NumPy 2.4.6, opencv-python 5.0.0.93, Ultralytics 8.4.198, httpx 0.28.1, psutil 7.2.2. |
| `.venv/Scripts/python.exe -c "import torch; print(torch.__version__); print(torch.cuda.is_available()); print(torch.version.cuda)"` | 0 | `2.15.0+cpu`, `False`, `None` |

Candidate khai báo `pytest>=8.0.0` trong `requirements-dev.txt`, và `pytest.ini` định nghĩa integration/hardware/external_service/stability. `conftest.py` đặt temp và YOLO config về `temp_pytest` trong checkout. Không thấy lock Python hoặc pyproject cấp root. FastAPI, Pydantic, python-dotenv, pywebpush cũng vắng trong venv. Cần xác minh tương thích Starlette trước khi thêm API dependencies vào môi trường thử riêng. `pip check` xanh chỉ phản ánh packages đã cài.

Lệnh đề xuất, chờ ngài duyệt đúng phạm vi V3:

```powershell
git worktree add --detach .week8-candidate-7d6cb0ac 7d6cb0ac38006d9028e0ce0fdc85c8297f766916
.venv/Scripts/python.exe -m pip install --target .week8-candidate-7d6cb0ac/.test-deps pytest==8.4.2
```

Dùng `PYTHONPATH` trỏ lớp test khi chạy từ candidate, fixture DB/temp trong checkout cô lập và mock camera, Telegram. Không thêm package khoa học. Sau khi được cấp quyền, kiểm version, pip check, freeze baseline và inventory lớp cài; chạy targeted trước, full suite nếu prerequisites/API được duyệt. Không tính test loại hardware/external/stability như PASS.

Các test ưu tiên nằm trong [receipt](REGRESSION_RESULTS.json). Trước khi chạy, kiểm từng tên test và marker để loại rõ các test có side effect ngoài môi trường. Chạy `--collect-only`, rồi các nhóm an toàn bằng `-m "not hardware and not external_service and not stability"` và timeout của runner. Lưu cả log collection và log execution, phân biệt deselected với skipped. API tests chờ môi trường tương thích riêng nếu thiếu dependency.
