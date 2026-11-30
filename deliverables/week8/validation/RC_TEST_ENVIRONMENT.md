# Môi trường test RC — W8V4-20261130-7d6cb0ac

Windows, Python 3.11.9, pip 24.0, pytest 8.4.2. PyTorch 2.15.0+cpu, CUDA false. OpenCV 5.0.0, NumPy 2.4.6, Ultralytics 8.4.198, FastAPI 0.115.12, Streamlit 1.66.1, SQLite 3.45.1, FFmpeg/FFprobe 9.0.2.

Tạo môi trường bằng D:/workspace/DACN_NCKH/.venv/Scripts/python.exe -m venv D:/workspace/DACN_NCKH_week8_rc/.venv-test, exit 0. Thêm .pth ở site-packages của venv mới để đọc runtime khoa học gốc. Không viết bytecode vào stack dùng chung.

Cài bằng .venv-test/Scripts/python.exe -m pip install --no-cache-dir pytest==8.4.2 fastapi==0.115.12 starlette==0.46.2 pydantic==2.11.4 python-dotenv==1.1.0 pywebpush==2.0.3 scipy==1.15.3, exit 0. Pip check ban đầu exit 1 vì setuptools 65.5.0 thấp hơn yêu cầu torch >=77.0.3. Chạy .venv-test/Scripts/python.exe -m pip install --no-cache-dir setuptools==80.9.0, exit 0, rồi pip check và probe import đều exit 0. Không đổi .venv gốc. Máy mới cần runtime khoa học đã pin. [Inventory](RC_TEST_PACKAGE_INVENTORY.txt).

Test dùng temp riêng, lọc credential, socket Python loopback, synthetic fixtures, mock notifier. Marker hardware/external_service/stability bị loại có công bố. Không xác nhận hiệu năng GPU hoặc dịch vụ thật.
