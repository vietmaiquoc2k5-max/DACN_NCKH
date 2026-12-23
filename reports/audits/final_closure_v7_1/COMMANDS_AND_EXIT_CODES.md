# Lệnh và mã thoát V7.1

Từ worktree tích hợp .tools/v7, đường dẫn tương đối phụ thuộc cấu hình máy kiểm thử. Dùng thư mục mới cho từng lần đo. Không dùng lại DB hoặc ghi đè tệp gốc.

## Git và nguồn

git fetch --all --prune, git ls-remote --heads origin, git status -sb và git diff --check đều exit 0 trong các lần xác nhận. Đã kiểm tra năm tệp EOF sạch, sao lưu riêng, git diff --output=../v71eof-backup/changes.patch HEAD 2b206a7d với năm đường dẫn, git apply --check và git apply exit 0. Lệnh restore trước đó bị từ chối trước khi chạy. [Lệnh kiểm kê](ARTIFACT_COMMANDS.md), [parity và video](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/reports/audits/final_closure_v7_1/PARITY_REPORT.md), [kiểm tra khoa học](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/reports/audits/final_closure_v7_1/SCIENCE_READINESS.md).

## Hồi quy Windows

Mỗi lệnh kiểm thử cuối bên dưới exit 0. Nhóm precision chạy trước commit 231d26a8, nhóm WebSocket trước 3c62c037, nhóm guard và EOF trong giai đoạn tích hợp. Lệnh toàn bộ cuối trên e3a04c7ec39039d757737d7a302bc98e6060ec45.

```powershell
$env:PATH="$(Resolve-Path ../ffmpeg);$env:PATH"
$env:PYTHONUTF8=1
$env:PYTHONPATH="$(Resolve-Path ../v23-cuda-deps);$(Resolve-Path ../v7deps);$(Resolve-Path ../v23-python-deps);$(Resolve-Path ../v7more)"
$env:YOLO_CONFIG_DIR="$PWD\..\v7yolo"
$env:YOLO_AUTOINSTALL="false"
$env:FIREWATCH_ONNX_MODEL_PATH="D:\workspace\DACN_NCKH_week8_rc\temp_pytest\v6_export_runs_3643d511\firewatch-best-416.onnx"
python -m pytest -q -rs tests/test_v71_precision.py tests/test_detector_accounting.py tests/test_week7_detector_rollback.py tests/test_firewatch_v2_optimization.py
python -m pytest -q -rs tests/test_v71_science.py tests/test_final_scientific_guards.py tests/test_v71_precision.py tests/test_camera_tracker_isolation.py tests/test_week7_api.py
python -m pytest -q tests/test_v71_display.py tests/test_week7_api.py
python -m pytest -q -rs --tb=short tests/test_video_audit_v2.py tests/test_v71_review_candidates.py tests/test_week6_phase2.py tests/test_week6_validation_verification.py tests/test_preannotation_studio.py
python -m pytest -q -rs
python -m unittest discover tests -p "test_*.py" -v
$env:FIREWATCH_RUN_RTSP_INTEGRATION='1'; $env:FIREWATCH_RUN_PERFORMANCE='1'; $env:FIREWATCH_RTSP_HOSTS='127.0.0.1'; $env:FIREWATCH_DB_PATH="$PWD\..\v71-integration.db"; foreach ($i in 1..9){$n=1+(($i-1)%4); Set-Item "Env:FIREWATCH_PERF_SOURCE_$i" "rtsp://127.0.0.1:18754/cam$n"; if($i -le 4){Set-Item "Env:FIREWATCH_TEST_RTSP_$i" "rtsp://127.0.0.1:18754/cam$n"}}; python -m pytest -q -rs -s tests/test_week7_integration.py tests/test_week7_performance.py
```

## RTSP và Compose

python -m scripts.v71_rtsp_recovery --output ../v71rt1 --model $env:FIREWATCH_ONNX_MODEL_PATH --server D:/workspace/DACN_NCKH_week8_rc/temp_pytest/v6_staging_3643d511/mediamtx/mediamtx.exe --ffmpeg ../ffmpeg/ffmpeg.exe chạy trong môi trường trên, exit 0. MediaMTX loopback cổng 19241 và 19242. Nguồn sinh bởi FFmpeg. Chi tiết từng tiến trình và cách gây lỗi ở scripts/v71_rtsp_recovery.py.

docker desktop start --timeout 100 để khởi động daemon sau khi docker info báo thiếu pipe. Image thứ nhất firewatch-v71:231d26a8 chạy Compose đầy đủ, exit 0, probe chỉ có một ảnh. Bài bổ sung chuyển sang các ô đang hiển thị và kiểm tra số frame trả exit 1 trước sửa. Hai lần đều dọn tài nguyên. Lần cuối sau sửa, build và script exit 0. Dùng .env trống, model chỉ đọc, cổng 8000, 8501, 8554 và 8888 cục bộ. Chrome headless và websockets 17.4. API token ngẫu nhiên cho riêng staging.

```powershell
docker build --pull=false -t firewatch-v71:display .
$env:PYTHONPATH=(Resolve-Path ../v71docs).Path
$env:FIREWATCH_MODEL_HOST_PATH=$env:FIREWATCH_ONNX_MODEL_PATH
$env:FIREWATCH_MODEL_FILENAME='firewatch-best-416.onnx'
$env:FIREWATCH_DOCKER_CLI=(Get-Command docker).Source
$env:FIREWATCH_API_TOKEN=[guid]::NewGuid().ToString('N'); if((Get-Item .env).Length -ne 0){throw 'unexpected environment'}
$env:FW71_OUTPUT='../v71display3'; python scripts/v71_compose_e2e.py
```

## Soak và tài liệu

Chạy trên worktree sạch 231d26a8a5398d8ab1bb163d8fd4bf8e8bb14230, cùng controller kỹ thuật V7, đổi ID, output và base. Tệp SOAK_V71.json ghi tham số profiler, mã thoát, phiên bản, SHA nguồn, model, executable và hash log. Từ hướng dẫn tạo publisher trong [V7](../final_closure/COMMANDS_AND_EXIT_CODES.md), dùng 4 endpoint tổng hợp cam1 tới cam4 tại loopback cổng 18754, MediaMTX và FFmpeg TCP, 30 FPS 640×360. Trong môi trường Python ở trên chạy

```
python scripts/profile_firewatch_v2.py --mode rtsp-v23 --soak --backend pytorch-cuda-fp16 --cameras 4 --gpu-imgsz 640 --gpu-batch-size 4 --gpu-batch-wait-ms 2 --warmup-s 30 --measure-s 7200 --reps 1 --output <new-dir>/soak.json --rtsp-urls rtsp://127.0.0.1:18754/cam1 rtsp://127.0.0.1:18754/cam2 rtsp://127.0.0.1:18754/cam3 rtsp://127.0.0.1:18754/cam4
```

Tectonic 0.17.0 --only-cached --keep-logs --outdir ../v71tex deliverables/week8/IEEE_MANUSCRIPT.tex, exit 0. Tệp PDF được kiểm tra số trang và tham chiếu. Tệp tổng kết và slide dùng python-docx, python-pptx và HTML in bằng Chrome headless. Không quay video hay gửi thông báo.
