# FireWatch

**[Điều phối thoát nạn V1](docs/operations/VOICE_EVACUATION_V1.md)** · Tổng quan → Điều phối thoát nạn. Giọng tiếng Việt ngoại tuyến tắt mặc định. Admin nhập tầng và sơ đồ đã duyệt. [Báo cáo kiểm thử kỹ thuật](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/reports/audits/voice_evacuation_v1/FINAL_REPORT.md).

**Bàn giao V7.2** · [Báo cáo và cập nhật tài liệu bảo vệ](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/reports/audits/final_closure_v7_2/FINAL_V7_2_REPORT.md) · [Cài đặt và tái lập](reports/audits/final_closure_v7_2/POST_GATE_EXPERIMENT_RUNBOOK.md) · [Demo 03:10 với RTSP tổng hợp và box giả lập](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/reports/audits/final_closure_v7_2/DEMO_READINESS.md) · [Điều kiện còn thiếu](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/reports/audits/final_closure_v7_2/REMAINING_BLOCKERS.md). Scientific Gate BLOCKED, OP PROVISIONAL.

FireWatch xem camera trực tiếp, phát hiện lửa/khói bằng mô hình AI, ghi sự kiện vào SQLite và hỗ trợ gửi cảnh báo Telegram. Ứng dụng web chính dùng Streamlit (`web_app.py`); giao diện desktop riêng dùng CustomTkinter (`app.py`). Hai giao diện dùng chung một số module nhưng có cách chạy riêng.

Phạm vi bàn giao Tuần 8 ghi Telegram `DEFERRED_BY_USER`. Các bước chạy và kiểm chứng trong gói này dùng môi trường staging với cảnh báo ra ngoài tắt.

> FireWatch hỗ trợ giám sát, không thay thế thiết bị báo cháy đạt chuẩn hoặc quy trình PCCC tại hiện trường.

## Chạy nhanh trên Windows

### Mở bộ ứng dụng tích hợp

Nhấp đúp **`chay_firewatch.bat`** hoặc chạy `python firewatch.py`. Trình duyệt mở bảng giám sát. Hai liên kết trong thanh bên mở các công cụ duyệt dữ liệu. Giữ cửa sổ lệnh đang chạy và nhấn **Ctrl+C** để dừng cả bộ.

| Lệnh chạy riêng | Chức năng | Địa chỉ mặc định |
|---|---|---|
| `python firewatch.py web` | Giám sát camera và API nhúng sau khi mở trang | 127.0.0.1:8501 và 127.0.0.1:8000 |
| `python firewatch.py studio` | [Ground Truth Studio](ground_truth_studio/README.md) với tài khoản người duyệt | 127.0.0.1:8514 |
| `python firewatch.py review` | [Duyệt dữ liệu và quyền sử dụng](docs/research/HUMAN_DATA_REVIEW_TOOL.md) | 127.0.0.1:8515 |
| `python firewatch.py desktop` | Ứng dụng desktop | Cửa sổ riêng |

Để đồng bộ sau khi pull, dừng phiên FireWatch cũ, chạy `cai_dat_moi_truong.bat` rồi mở `chay_firewatch.bat`. Bộ cài dùng Python 3.11+ và Streamlit 1.67.0. Nếu `.venv` dùng Python cũ, bộ cài giữ nguyên môi trường đó và tạo `.venv-firewatch`. Bảng giám sát vẫn hỗ trợ Streamlit 1.50.0 trên môi trường cũ. Thêm `--headless` để chạy máy chủ mà không bật trình duyệt.

Khi cổng 8000 đang bận, API cục bộ tự chọn cổng trống nếu chưa đặt `FIREWATCH_API_PORT` và `FIREWATCH_API_INTERNAL_URL`. Xem cổng trong nhật ký FireWatch. Nếu cấu hình cổng cố định, hãy dừng phiên cũ hoặc đổi cổng và cập nhật URL tương ứng. Trang **Kết nối Telegram** hiển thị riêng lỗi khởi động API và lỗi đọc SQLite. Mỗi máy dùng tệp `.env` và cơ sở dữ liệu riêng.

Studio giữ dữ liệu duyệt riêng theo `GT_STUDIO_PRIVATE_DIR`. Trang D-Fire đọc tệp do người dùng chọn hoặc `FIREWATCH_HUMAN_REVIEW_CSV`. Việc khởi động không tự gán nhãn, huấn luyện hay chuyển dữ liệu sang tập đánh giá chính thức. Các lệnh kiểm định và huấn luyện vẫn chạy riêng theo quy trình phê duyệt của dự án.

### 1. Cài môi trường một lần

1. Cài Python **3.11 trở lên, 64-bit** và bật tùy chọn **Add Python to PATH** trong bộ cài.
2. Từ nguồn nội bộ đã được duyệt, checkout SHA ghi trong phiếu bàn giao và kiểm bằng `git rev-parse HEAD`. Giữ `best.pt` ở thư mục gốc dự án.
3. Nhấp đúp `cai_dat_moi_truong.bat` và đợi cài xong. Cần kết nối Internet để tải thư viện; PyTorch và OpenCV có thể làm bước này mất thời gian.

Cài thủ công trong PowerShell, tại thư mục dự án:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt -r ground_truth_studio/requirements.txt
```

### 2. Mở ứng dụng web

Nhấp đúp `chay_giao_dien_web.bat`, hoặc chạy:

```powershell
.venv\Scripts\python.exe -m streamlit run web_app.py
```

Streamlit mở ứng dụng trong trình duyệt tại `http://localhost:8501` (hoặc báo địa chỉ khác nếu cổng mặc định đang bận). Giữ cửa sổ terminal đang chạy để ứng dụng tiếp tục hoạt động.

### 3. Kết nối camera

1. Mở **Quản lý camera**, chọn nguồn video, webcam, DroidCam hoặc RTSP và lưu cấu hình.
2. Mở **Giám sát camera** và bấm **Kết nối** cho camera cần xem. Camera không tự kết nối khi khởi động ứng dụng.
3. Mở **Cảnh báo & lịch sử** để xem sự kiện đã ghi. Các sự kiện được lưu vào SQLite.

#### Dùng điện thoại DroidCam

1. Cài và mở ứng dụng DroidCam trên điện thoại; điện thoại và máy tính phải cùng mạng Wi-Fi.
2. Trong **Quản lý camera**, thêm camera mới với loại nguồn **DroidCam qua Wi-Fi**.
3. Nhập IP Wi-Fi đang hiển thị trong DroidCam và cổng (mặc định `4747`), lưu camera rồi kết nối. FireWatch đọc trực tiếp luồng `http://IP:port/video`; không cần chọn webcam ảo trong Windows.

Nếu dùng DroidCam như webcam ảo của Windows, giữ loại nguồn **Webcam máy tính** và chọn đúng chỉ số webcam đã được Windows nhận diện.

Giao diện có thêm các trang **Kết nối Telegram** và **Cài đặt hệ thống**. Hướng dẫn cấu hình Telegram nằm tại [docs/telegram-setup.md](docs/operations/telegram-setup.md) và [docs/TELEGRAM_RECONNECT.md](docs/operations/TELEGRAM_RECONNECT.md). Chỉ bật gửi cảnh báo sau khi đã cấu hình và kiểm tra thông tin bot.

## Kiểm checkpoint và chạy Docker staging

Đối chiếu SHA-256 trước khi chạy, chỉ sử dụng trọng số từ kênh bàn giao đã duyệt.

```powershell
Get-FileHash .\best.pt -Algorithm SHA256
# b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f

# Tùy chọn ONNX CPU, dùng binary 416 đã xác minh
.venv\Scripts\python.exe -m pip install -r requirements.txt -r requirements-onnx.txt
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe scripts/export_verified_onnx.py --verify-only "<đường dẫn tới firewatch-best-416.onnx>"
# 4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18
```

Để chạy trực tiếp ONNX, đặt `FIREWATCH_MODEL_PATH` tới đúng tệp `.onnx` trước khi chạy Streamlit. Chế độ này cần `CPUExecutionProvider` và sẽ báo lỗi nếu tệp hoặc backend không hợp lệ.

Docker Compose cần tệp `.env` cục bộ dành riêng cho staging. Đặt `FIREWATCH_MODEL_HOST_PATH` tới tệp đã xác minh. Với PyTorch dùng tên mount mặc định `firewatch.pt`. Với ONNX đặt `FIREWATCH_MODEL_FILENAME=firewatch-best-416.onnx` để chọn đúng backend. Image nhận model qua mount chỉ đọc. SQLite và ảnh sự kiện dùng volumes riêng.

Docker mặc định cài wheel PyTorch và torchvision CPU, giữ hỗ trợ checkpoint `.pt` trên CPU và kiểm tra dependency bằng `pip check`. Nếu dùng Docker Desktop với WSL 2, kiểm tra dung lượng trống trên ổ chứa disk image trước khi build. Xem [hướng dẫn Docker và MediaMTX](docs/deployment/WEEK7_DEPLOYMENT.md#docker-and-mediamtx-simulation).

```powershell
docker compose -p firewatch-week8-smoke config --quiet
docker compose -p firewatch-week8-smoke build
docker compose -p firewatch-week8-smoke up -d
# Mở http://127.0.0.1:8501 trong trình duyệt để khởi tạo dashboard và API nhúng
$health = Invoke-RestMethod http://127.0.0.1:8000/health
$health.status
$health.model | Select-Object loaded, backend, device
docker compose -p firewatch-week8-smoke ps
docker compose -p firewatch-week8-smoke down
```

Kỳ vọng `status=ok`, `model.loaded=true` và backend đúng cấu hình. Trong smoke ONNX, `backend` phải là `onnx-cpu` và `device` phải chứa `CPUExecutionProvider`. Dùng tên project staging mới cho lần nghiệm thu sạch. `down` giữ các volume.

Lần kiểm thử Docker trên Windows/WSL 2 đã chạy FireWatch với ONNX CPU và một rồi bốn luồng RTSP tổng hợp. Xem [biên nhận Docker staging](deliverables/week8/validation/DOCKER_ONNX_STAGING_RECEIPT.json) để đối chiếu kết quả, phạm vi và log thực thi. Hồ sơ bàn giao cũ lưu trạng thái Docker tại thời điểm bàn giao.

Kiểm thử mã nguồn bằng `python -m pip install -r requirements-dev.txt -r requirements-onnx.txt`, rồi `python -m pytest -q tests -m "not hardware and not external_service and not stability"`. Xem [hồ sơ bàn giao](deliverables/week8/README.md) để đối chiếu phạm vi test và kết quả.

## Chạy bản desktop

Giao diện desktop là lối vào riêng, không phải cửa sổ của dashboard web. Chạy từ thư mục dự án:

```powershell
.venv\Scripts\python.exe app.py
```

## Chạy bản EXE

Nếu đã có gói build, mở `dist\FireWatch\FireWatch.exe`. Giữ nguyên toàn bộ thư mục `dist\FireWatch`, gồm thư mục `_internal`; chỉ chép riêng file `.exe` sẽ không chạy. Đây là gói ứng dụng dạng thư mục, không phải bộ cài một file. EXE khởi động máy chủ cục bộ và mở trình duyệt; để cửa sổ ứng dụng mở trong lúc sử dụng.

Gói EXE không chứa `.env`, video người dùng, video tải lên hay cơ sở dữ liệu chạy thực tế. `alerts.db` được tạo cạnh `FireWatch.exe`; ảnh snapshot và video tải lên nằm trong thư mục gói chạy. Hãy dùng thư mục có quyền ghi và sao lưu dữ liệu cần giữ trước khi thay hoặc xóa gói.

### Tự build EXE

Sau khi tạo `.venv` và cài `requirements.txt`, mở PowerShell tại thư mục dự án:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build_firewatch_exe.ps1
```

Kết quả nằm tại `dist\FireWatch\FireWatch.exe`. Script cài PyInstaller theo `requirements-build.txt` vào `.venv` và dùng PyInstaller chế độ one-folder. Bản build có thể chiếm nhiều dung lượng do PyTorch; thư mục `build\` là file trung gian có thể tạo lại, còn `dist\` là gói EXE cần giữ nếu muốn chạy bản đã build.

## Cấu hình riêng tư và dữ liệu

- Khi dùng API quản lý camera hoặc Telegram, tạo file cấu hình local từ mẫu:

  ```powershell
  Copy-Item .env.example .env
  ```

- Đặt token quản trị dài, riêng tư vào `FIREWATCH_API_TOKEN`; chỉ đưa các hostname camera được phép vào `FIREWATCH_RTSP_HOSTS`. Xem [docs/WEEK7_API.md](docs/deployment/WEEK7_API.md) và [docs/WEEK7_DEPLOYMENT.md](docs/deployment/WEEK7_DEPLOYMENT.md) để cấu hình API.
- Telegram cần `TELEGRAM_BOT_TOKEN` và `TELEGRAM_CHAT_ID`. Không commit `.env`, token, mật khẩu camera hoặc dữ liệu nhận diện lên Git.
- `FIREWATCH_DB_PATH` và `FIREWATCH_MODEL_PATH` lần lượt đổi vị trí database và model; mặc định là `alerts.db` và `best.pt` trong thư mục chạy.
- `alerts.db`, thư mục `alerts/`, `uploads/`, model và video có thể chứa dữ liệu vận hành. Không xóa chúng khi chỉ muốn dọn file build/cache.

## Các môi trường Python

Mỗi requirements phục vụ một mục đích; không cài gộp tất cả vào cùng môi trường:

| Tệp | Dùng khi |
|---|---|
| `requirements.txt` | Chạy giao diện và backend FireWatch thông thường. |
| `requirements-dev.txt` | Phát triển/chạy bộ kiểm thử; tệp này bao gồm `requirements.txt`. |
| `requirements-build.txt` | Đóng gói EXE bằng PyInstaller; cài bổ sung vào `.venv` khi build. |
| `requirements-training.txt` | Huấn luyện/nghiên cứu GPU Week 5; dùng môi trường riêng và cài PyTorch CUDA theo hướng dẫn trong tệp. |

Script dựng môi trường GPU nghiên cứu là `scripts/setup_cuda_env.ps1`; không cần chạy script này để mở ứng dụng FireWatch. Tài liệu Docker/API chuyên biệt ở [docs/WEEK7_DEPLOYMENT.md](docs/deployment/WEEK7_DEPLOYMENT.md).

## Lỗi thường gặp

- **Không tìm thấy Python:** cài Python 3.10 64-bit, bật PATH rồi mở terminal mới.
- **Thiếu thư viện hoặc khởi động lỗi sau khi đổi phiên bản Python:** chạy lại `cai_dat_moi_truong.bat`. Nếu `.venv` được tạo bằng một Python khác, đóng ứng dụng, xóa riêng thư mục `.venv` rồi cài lại; thao tác này không xóa `alerts.db` hay video.
- **Trình duyệt báo không kết nối:** kiểm tra cửa sổ terminal còn chạy và dùng đúng địa chỉ Streamlit vừa in ra.
- **Camera không lên hình:** kiểm tra nguồn và thông tin RTSP, quyền truy cập webcam, rồi thử nút kết nối lại. Với RTSP, hostname phải được cho phép trong `FIREWATCH_RTSP_HOSTS` khi dùng API quản lý.
- **Telegram không gửi:** kiểm tra token bot, Chat ID, `FIREWATCH_API_TOKEN` và trạng thái kiểm tra kết nối trong trang Telegram; xem hướng dẫn Telegram ở trên.

## Cấu trúc liên quan khi chạy

```text
web_app.py                    # Dashboard Streamlit chính
app.py                        # Giao diện desktop
src/                          # Camera, AI, xác minh cảnh báo, SQLite và API
best.pt                       # Model phát hiện lửa/khói
requirements*.txt             # Các môi trường runtime/dev/build/training riêng
scripts/build_firewatch_exe.ps1
                              # Tạo gói Windows one-folder trong dist/FireWatch
```

## Cấu hình hiệu năng FireWatch V2 & Benchmark

Dashboard hỗ trợ 5 cấu hình hiệu năng theo phần cứng (tương thích ngược với các tên cũ):

| Cấu hình V2 | Mô tả | `imgsz` | `frame_skip` | `target_fps_per_cam` | `display_fps_cap` |
|---|---|---:|---:|---:|---:|
| `CPU_ECO` | Tiết kiệm CPU (tương đương `Low Resource`) | 416 | 3 | 8 | 5.0 |
| `CPU_BALANCED` | Cân bằng đa camera trên CPU (tương đương `Balanced`) | 416 | 2 | 12 | 8.0 |
| `CPU_MAX_THROUGHPUT` | Tối đa FPS trên CPU (`onnx_intra_op_threads=8`) | 416 | 1 | 30 | 8.0 |
| `GPU_REALTIME` | Thời gian thực trên GPU CUDA (tương đương `High Performance`) | 416 | 1 | 30 | 10.0 |
| `GPU_HIGH_ACCURACY` | Độ phân giải cao trên GPU (`imgsz=640`) | 640 | 1 | 24 | 10.0 |

> Lưu ý: Các backend cố định kích thước đầu vào (như `firewatch-best-416.onnx`) tự động giữ `imgsz=416`. Luồng hiển thị chỉ nén JPEG cho các camera đang hiển thị trên lưới và giới hạn theo `display_fps_cap`, trong khi luồng suy luận AI và ghi SQLite vẫn chạy đầy đủ.

Chạy benchmark 4 camera (30 giây warm-up + 60 giây đo × 3 lần):

```powershell
.venv\Scripts\python.exe scripts\profile_firewatch_v2.py --mode full-4cam --output deliverables\week8\validation\PERFORMANCE_BENCHMARK_RECEIPT.json
```

Xem báo cáo chi tiết tại [deliverables/week8/validation/PERFORMANCE_OPTIMIZATION_REPORT.md](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/PERFORMANCE_OPTIMIZATION_REPORT.md).
