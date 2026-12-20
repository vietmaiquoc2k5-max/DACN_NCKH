# Lệnh và mã thoát

Worktree tích hợp .tools/v7, PowerShell Windows, Python 3.11.9. Các thư mục đầu ra mới nằm ngoài worktree. Log công khai lược đường dẫn cá nhân. Không commit checkpoint, private archive, DB hoặc môi trường.

## Kiểm kê

git fetch origin --no-tags, git worktree list, git log dc45de4f..fa705cf6, git show, git diff, git ls-remote và các lần đẩy thành công đều exit 0. Lần đầu fetch bị chặn ghi FETCH_HEAD, chạy lại theo quyền Git. gh chưa đăng nhập, dùng REST công khai theo head_sha. Không đổi safe.directory toàn cục.

Chạy hai khối Python [V7.1](../final_closure_v7_1/ARTIFACT_COMMANDS.md) với đích ../v72audit.csv, exit 0. Sandbox không phân giải 10 đường dẫn archive. Tài khoản sở hữu quét lại alias trong đúng archive bằng SHA-256 của đường dẫn tương đối POSIX, dùng 24 ký tự đầu cùng đuôi file, so kích thước và hash nội dung. Kết quả ../v72verified.csv chỉ tồn tại cục bộ. Có thể chạy lại hai khối với tài khoản sở hữu và đích ../v72verified.csv còn trống. python reports/audits/final_closure_v7_2/reconcile.py thất bại lần đầu vì Git kiểm ownership worktree khác. Chạy lại bằng tài khoản sở hữu exit 0. [CHECKOUT](CHECKOUT.log) và [FIX4](FIX4.log). scan_splits.py exit 0 trên cây datasets cục bộ, chỉ đọc. Các dòng near_candidate đếm cặp khác hash pixel có khoảng cách Hamming dHash ≤4. Độ phân giải 9×8, 5 dải bit. Không dùng dHash để sửa membership.

## Regression và smoke

```powershell
$a='reports/audits/final_closure_v7_2'
$p='../../.venv/Scripts/python.exe'
$env:PYTHONUTF8=1
$env:PATH="$(Resolve-Path ../ffmpeg);$env:PATH"
$env:PYTHONPATH="$(Resolve-Path ../v23-cuda-deps);$(Resolve-Path ../v7deps);$(Resolve-Path ../v23-python-deps);$(Resolve-Path ../v7more);$(Resolve-Path ../v72deps)"
$env:YOLO_CONFIG_DIR="$PWD\..\v7yolo"
$env:YOLO_AUTOINSTALL="false"
$d='D:/workspace/DACN_NCKH_week8_rc/temp_pytest'
$env:FIREWATCH_ONNX_MODEL_PATH="$d/v6_export_runs_3643d511/firewatch-best-416.onnx"
& $p "$a/scan_splits.py"
& $p -m pip check
& $p -m scripts.rtdetr_r18 smoke --weights ../v72weights
& $p -m pytest -q -rs --tb=short tests/test_rtdetr_r18.py tests/test_domain_adaptation.py tests/test_week4_event_eval.py tests/test_week5_comparison.py tests/test_b1_motion.py tests/test_v71_science.py tests/test_camera_tracker_isolation.py
& $p -m pytest -q --tb=short tests/test_email_dispatch.py tests/test_notifications.py tests/test_telegram_location_alerts.py tests/test_week7_telegram.py tests/test_week7_database.py tests/test_week7_dashboard.py
& $p -m pytest -q -rs --tb=short
```

Các lệnh trên trả 0 ở lần chạy cuối. Import Transformers thiếu tqdm trước khi cài riêng. pip check ban đầu báo thiếu coloredlogs và flatbuffers của ORT, cài riêng cùng humanfriendly và pyreadline3 rồi kiểm tra lại trả No broken requirements found. [Phiên bản](windows-py311.lock).

## Render, demo và parity

```powershell
& $p "$a/render.py"
& $p -m scripts.record_fixture_demo --server "$d/v6_staging_3643d511/mediamtx/mediamtx.exe" --chrome 'C:/Program Files/Google/Chrome/Application/chrome.exe' --output ../v72demo2
ffmpeg -loglevel error -i ../v72demo2/demo.mp4 -vf "drawtext=fontfile='C\:/Windows/Fonts/segoeuib.ttf':text='Gọi Reconnect lúc 01.52':x=930:y=27:fontcolor=white:fontsize=21:box=1:boxcolor=0x8b3719:boxborderw=7:enable='between(t,112,140)'" -threads 4 -c:v libx264 -preset fast -crf 23 -pix_fmt yuv420p -movflags +faststart ../v72caption2.mp4
ffmpeg -loglevel error -xerror -i ../v72caption2.mp4 -f null -
$env:PYTHONPATH="$(Resolve-Path ../v71-native);$d/v6_cuda_3643d511;$d/v6_backends_3643d511;$(Resolve-Path ../v7deps);$(Resolve-Path ../v7more)"
$env:PATH="$d/v6_cuda_3643d511/torch/lib;"+$env:PATH
& $p "$a/batch4.py" ../v72b4
```

Các lệnh cuối exit 0. Trước render, PowerPoint mở PPTX read-only không hiện cửa sổ. ExportAsFixedFormat trả lỗi kiểu COM (exit 1), dùng SaveAs với định dạng PDF 32 vào ../v72slides.pdf, exit 0. PyMuPDF 1.26.3 render toàn bộ trang. Video thử đầu không phục hồi sau khi hết số lần retry, xử lý bằng lệnh reconnect minh bạch. Không thay tham số service. Exit 0 của batch4 nghĩa là hoàn tất đo, xem verdict từng cấu hình.

## Đóng gói

git status -sb, git diff --cached --stat, git diff --cached --check và kiểm mẫu bí mật trước commit. python reports/audits/final_closure_v7_2/index.py dùng Git index. Chỉ push HEAD:refs/heads/integration/firewatch-final-closure-20261218, xác minh git ls-remote origin và API GitHub Actions. Chỉ mục tham chiếu parent để tránh tự tham chiếu SHA commit.
