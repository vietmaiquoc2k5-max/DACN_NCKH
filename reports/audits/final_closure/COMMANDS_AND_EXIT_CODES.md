# Lệnh và phạm vi

Windows Python 3.11.9, FFmpeg và FFprobe trên PATH. Tệp .log công khai đã thay đường dẫn riêng, thông tin đăng nhập fixture và dòng có thể nhận dạng. Kết quả kiểm thử dùng dữ liệu kỹ thuật.

- git fetch --all --prune và git ls-remote --heads origin trong checkout chính thành công sau khi cấp quyền mạng. Fetch bản sao week8-handover gặp ref đã mất, đối chiếu lại main. GitHub Actions API tra theo SHA.
- Python venv ban đầu thiếu pytest (exit 1), Python hệ thống thiếu dotenv (exit 4). Thêm phụ thuộc ngoài repo vào PYTHONPATH. FFmpeg qua thư mục ffmpeg. Pytest 9.2.0, Streamlit 1.66.1, OpenCV 5.0.0, torch 2.7.1+cu126, ORT 1.23.2, scipy 1.17.1, FastAPI 0.168.3. PYTHONUTF8=1, YOLO_AUTOINSTALL=false, YOLO_CONFIG_DIR riêng.
- python -m pytest -q -rs tests/test_v23_memory_retention.py tests/test_webcam_capture.py tests/test_gt_studio_ui.py tests/test_bbox_qa.py trước sửa trả 2 lỗi, 18 đạt. Không giữ exit code lần này. Sau sửa exit 0, 20 đạt. Xem BEFORE.log và TARGET.log, thay đổi 29b99fe5.
- python -m pytest -q -rs và python -m unittest discover tests -p "test_*.py" -v trên c3bc813cb7979af326df898c1e525b0bcf0c00af và 14036aa2c0a1bfc1ccf71c179aa52814bdaaadea. Đặt FIREWATCH_ONNX_MODEL_PATH trỏ tới ONNX 416 theo mã băm trong CPU.json. Kết quả ở REGRESSION_REPORT.md.
- python -m pytest -q -rs -s tests/test_week7_integration.py tests/test_week7_performance.py exit 0. Đặt FIREWATCH_RUN_RTSP_INTEGRATION=1, FIREWATCH_RUN_PERFORMANCE=1, FIREWATCH_RTSP_HOSTS=127.0.0.1, FIREWATCH_DB_PATH mới. FIREWATCH_TEST_RTSP_1 đến 4 tương ứng rtsp://127.0.0.1:18754/cam1 đến cam4. FIREWATCH_PERF_SOURCE_1 đến 9 lặp vòng qua 4 URL. LIVE.log gộp cảnh báo lặp.
- python -m pytest -q -rs tests/test_v7_events.py tests/test_week6_event_metrics.py tests/test_v7_plan.py exit 0. Các lệnh nhóm còn lại nằm trong SCIENTIFIC_INTEGRITY_REPORT.md và WEEK_READINESS.md.
- python scripts/validate_week6_gate.py --output-dir ../v7gate exit 0, verdict BLOCKED. Kiểm tra thứ hai dùng API sau, exit 0, BLOCKED. Tệp riêng giữ ngoài Git.

```python
from scripts.validate_week6_gate import ValidationGateAuditor
from pathlib import Path
import json
p=Path('../../runs/audits/week6')
gate=ValidationGateAuditor(p/'validation_gt_review_worksheet.csv',Path('data/ground_truth/events.jsonl'),p/'validation_negative_review_manifest.csv',Path('datasets/vn_dataset/split_manifest.csv'),p/'far_exposure_reconciliation.json',Path('../v7localgate'),[Path('../../datasets/negative_videos'),Path('../../datasets/test_videos'),Path('../../negative_videos')])
result=gate.run_full_validation_gate()
print(result['validation_gate_status'],result['summary_metrics'],result['provenance_gate']['status'])
```

- docker compose config --quiet ban đầu exit 1 do thiếu biến model. Dùng FIREWATCH_MODEL_HOST_PATH trỏ best.pt và .env trống trong worktree riêng, exit 0. docker build --pull=false -t firewatch-v7:c3bc813c . exit 0, image sha256:809a7de9862332f35b7288ff12bac1373ca482b6165f114cfc3682cc918619ed. Container tạm --network none, bind chỉ đọc checkpoint, token ngẫu nhiên chỉ trong tiến trình. Kiểm tra HTTP /_stcore/health, Streamlit AppTest chạy /app/web_app.py và GET /health trên loopback, exit 0. Đã dừng container. Không kiểm thử toàn bộ stack Compose.
- Profiler Python scripts/profile_firewatch_v2.py chạy với profiler_args trong từng biên nhận. Thay đường dẫn OUTPUT bằng thư mục mới và ONNX bằng model có cùng SHA. Dùng MediaMTX loopback TCP, bốn publisher FFmpeg với từng i từ 1 tới 4, cổng CPU 18755 và CUDA 18754. Biến OPENCV_FFMPEG_CAPTURE_OPTIONS=rtsp_transport;tcp. Lệnh mẫu

```
ffmpeg -hide_banner -loglevel warning -re -f lavfi -i testsrc2=size=640x360:rate=30,hue=h=<31*i> -c:v libx264 -threads 1 -preset ultrafast -tune zerolatency -g 30 -pix_fmt yuv420p -rtsp_transport tcp -f rtsp rtsp://127.0.0.1:<port>/cam<i>
```

Mỗi lần chạy có run_id, SHA nguồn, checkpoint, hash chương trình, dấu thời gian và profiler_exit_code trong JSON. Controller dùng tên thư mục final-v23-soak cho cả phép đo ngắn CPU, phân biệt theo tham số thực.
