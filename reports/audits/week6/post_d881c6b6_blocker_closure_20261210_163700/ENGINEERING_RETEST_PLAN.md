
# Engineering retest plan · d881c6b6

Dùng PowerShell từ thư mục gốc repo. Tạo đường dẫn mới và dùng Python trong venv hiện có. Các lệnh sau là lệnh retest, chưa chạy trong lượt audit ngoại trừ targeted.

    $auditRoot = Join-Path $env:TEMP ('FireWatch_Week6_retest_' + (Get-Date -Format 'yyyyMMdd_HHmmss'))
    New-Item -ItemType Directory -Path $auditRoot -ErrorAction Stop | Out-Null

## Gate và review

Chạy precheck sau khi có worksheet/attestation hợp lệ. Trạng thái Gate là kết luận khoa học; exit code 0 chỉ xác nhận công cụ thực thi.

    .\.venv\Scripts\python.exe -B -m scripts.validate_week6_validation_reviews --output-dir "$auditRoot/review-precheck"
    .\.venv\Scripts\python.exe -B -m scripts.validate_week6_gate --output-dir "$auditRoot/gate"

Với M0, trước hết đối chiếu manifest hai-reviewer với frame/checkpoint hashes. Validator legacy có schema riêng; dùng manifest đối chiếu đã duyệt để chạy kiểm tra bổ sung:

    .\.venv\Scripts\python.exe -B -m scripts.validate_week6_error_reviews --manifest "$approvedM0AdaptedManifest" --output "$auditRoot/error-review.json"

## Regression

    .\.venv\Scripts\python.exe -B -m pytest -q -ra -p no:cacheprovider --basetemp "$auditRoot/targeted" tests/test_negative_video_audit.py tests/test_week6_m0_catalog_rebuild.py tests/test_week6_gate_fail_closed.py tests/test_week6_manifest_hash_parity.py tests/test_week6_ablation_execution_guard.py tests/test_week6_export_evidence.py tests/test_week6_export_safety.py tests/test_onnx_cpu_backend.py tests/test_validation_gate.py
    .\.venv\Scripts\python.exe -B -m pytest -q -ra -m "not private_catalog" -p no:cacheprovider --basetemp "$auditRoot/full"
    .\.venv\Scripts\python.exe -B -m pytest -q -ra -m private_catalog -p no:cacheprovider --basetemp "$auditRoot/private-catalog"
    .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --basetemp "$auditRoot/ablation-guard" tests/test_week6_ablation_execution_guard.py

Mẫu Gate BLOCKED cần giữ fail-closed. Chỉ triển khai OP selection ở Val, khóa OP trước Test sau khi Gate được duyệt. K/N/day-night scientific cần runner, nguồn GT và day/night labels có provenance. Hiện chỉ retest guard, không chạy thí nghiệm.

## Export và runtime

Kiểm lại M0 SHA f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6. So hai backend khi cùng config/checkpoint/export/input tensor, ghi raw tensors, preprocessing, NMS, I/O shapes, class map và provider thực thi. Giữ model-only, file end-to-end và RTSP thành các scope riêng. Mỗi scope cần per-stream FPS, slowest, p50/p95, queue/drop, CPU/GPU/RAM/VRAM và frame accounting.

    .\.venv\Scripts\python.exe -B -m scripts.week6.run_export_parity_and_bench --checkpoint runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt --work-dir "$auditRoot/export-work" --export-receipt "$auditRoot/export.json" --bench-receipt "$auditRoot/export-bench.json" --imgsz 640 --duration 6 --repeats 2
    .\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_local_pipeline --output "$auditRoot/app-cpu.json" --device cpu --streams 4 --seconds 6 --repeats 2 --warmup-frames 8
    .\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_local_pipeline --output "$auditRoot/app-gpu.json" --device cuda:0 --streams 4 --seconds 6 --repeats 2 --warmup-frames 8
    .\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_exported_runtime --backend ort --device cpu --output "$auditRoot/ort-cpu" --threads 8 --seconds 12 --model-seconds 3 --repeats 2 --warmup 12
    .\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_exported_runtime --backend openvino --device cpu --output "$auditRoot/ov-cpu" --threads 8 --seconds 12 --model-seconds 3 --repeats 2 --warmup 12

OpenVINO GPU cần GPU plugin/device hỗ trợ và xác minh compile thực tế. TensorRT cần runtime/plugin native và kiểm tra version tương thích. Lệnh trtexec dưới đây chỉ build engine; phải bổ sung raw parity harness TensorRT trên đúng 48 tensor và xác minh không fallback.

    .\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_exported_runtime --backend openvino --device gpu --output "$auditRoot/ov-gpu" --threads 8 --seconds 12 --model-seconds 3 --repeats 2 --warmup 12
    trtexec --version
    trtexec --onnx="$auditRoot/export-work/m0_fp32_b1_fresh.onnx" --fp16 --saveEngine="$auditRoot/m0_fp16.plan" --skipInference

Sau khi có quyền và cấu hình bốn input vật lý, đặt các camera env references và allowlist trên máy được phép. Không in URI hoặc credential vào receipt. Đo giao ảnh tới điện thoại bằng timestamp capture và chứng cứ recipient, riêng khỏi latency inference.

    .\.venv\Scripts\python.exe -B -m scripts.benchmark_week7_stability --duration-seconds 7200 --source env:CAMERA_RTSP_CAM01 --source env:CAMERA_RTSP_CAM02 --source env:CAMERA_RTSP_CAM03 --source env:CAMERA_RTSP_CAM04 --output-dir "$auditRoot/rtsp-soak"
