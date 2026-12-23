> **V7.1** · [Kết luận và bằng chứng](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/22b04818ce70c1990c3ec1a74b6f3bd82169c439/reports/audits/final_closure_v7_1/FINAL_V7_1_REPORT.md) · [Tổng kết](FINAL_SCIENTIFIC_REPORT.pdf) · [IEEE](IEEE_MANUSCRIPT.pdf) · [Slide](DEFENSE_PRESENTATION.pptx). Gate khoa học BLOCKED. WEEK8_COMPLETION_REPORT, IEEE_PAPER_DRAFT và manifest phát hành cũ thuộc các mốc lịch sử. Dùng checksum trong thư mục V7.1 cho các tệp cập nhật.

# FireWatch — Bàn giao Tuần 8

## Gói bàn giao nội bộ Tuần 8

Nhánh nguồn `week8/final-integration-closure`, base `f07ce6838dfe420ce11df3a881add24dbf56e491`. Bản hoàn thiện là working tree trên base này và chưa có commit riêng. Ghi SHA thực tế của commit khi được duyệt trước khi ghi hình hoặc bàn giao. Các mốc V3, V8 và closure bên dưới là lịch sử.

1. Cài môi trường, xác minh SHA-256 model và chạy dashboard theo [README](../../README.md).
2. Mở **Quản lý camera**, nhập chỉ số thiết bị webcam hoặc gán nguồn file/RTSP được duyệt. Lưu cấu hình rồi bấm **Kết nối** ở màn hình giám sát. Dùng một DB staging mới.
3. Kiểm [biên nhận test bản hoàn thiện](validation/HANDOVER_REGRESSION.json), [manifest](RELEASE_FILE_MANIFEST.csv) và [quy tắc đối chiếu](validation/REPRODUCIBILITY_MANIFEST.md).
4. Chuẩn bị [video bảo vệ](DEMO_VIDEO_PLAN.md) và [phiếu GVHD](SUPERVISOR_ACCEPTANCE.md). Duyệt quyền sử dụng học liệu trước khi chia sẻ.

`cd404ea4ff53fe6e0b9187ae1ac61168c1811839` là runtime quy chiếu cho benchmark/soak lịch sử. `1fb3ce73b31b7e07bb74cf6663431b2718498f78` là SHA của receipt CI cục bộ lịch sử. Xem receipt tương ứng khi trích số. Scientific Gate `BLOCKED`, OP `PROVISIONAL`, FAR chính thức chưa xác định, Telegram `DEFERRED_BY_USER`, Docker `BLOCKED_ENVIRONMENT`.

Bản bàn giao nội bộ chuẩn bị ngày 30/11/2026 cho mốc 07–13/12/2026. Baseline kỹ thuật `fix-4@0275afeb5456428fe88ea9ca71021404f7ad8a67`. Trạng thái khoa học **PARTIAL**. Đọc [sổ bằng chứng](EVIDENCE_REGISTRY.md), [báo cáo](FINAL_SCIENTIFIC_REPORT.md) và [phiếu nghiệm thu](SUPERVISOR_ACCEPTANCE.md).

- [Bản thảo tiếng Anh IEEEtran 6 trang](IEEE_MANUSCRIPT.pdf), [nguồn LaTeX](IEEE_MANUSCRIPT.tex) và [kiểm tra biên dịch](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/IEEE_COMPLIANCE_REPORT.md). Bản đọc nội bộ tiếng Việt [PDF](IEEE_PAPER_DRAFT.pdf) và [HTML](IEEE_PAPER_DRAFT.html) được lưu để đối chiếu.
- [Slide bảo vệ](DEFENSE_PRESENTATION.html) và [kịch bản quay demo](DEMO_VIDEO_PLAN.md).
- [Kế hoạch tích hợp](INTEGRATION_PLAN.md), [model card](MODEL_CARD.md) và [dataset card](DATASET_CARD.md).
- [Readiness và kiểm chứng môi trường](validation/SKILL_READINESS_REPORT.md).
- [Báo cáo hoàn thiện V3](WEEK8_COMPLETION_REPORT.md), [kiểm kê bàn giao](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/WEEK8_DELIVERABLE_GAP_REPORT.md), [review ứng viên](validation/INTEGRATION_CANDIDATE_REPORT.md) và [manifest phát hành](RELEASE_FILE_MANIFEST.csv).

## Tái lập tại máy đã có môi trường

```powershell
git status -sb
git rev-parse HEAD
.venv/Scripts/python.exe --version
.venv/Scripts/python.exe -m pip check
Get-FileHash best.pt -Algorithm SHA256
.venv/Scripts/python.exe -m streamlit run web_app.py --server.address 127.0.0.1
```

Lệnh Streamlit dành cho diễn tập kỹ thuật trên bản checkout sandbox riêng vì constructor dùng `alerts.db` và `best.pt` theo thư mục chạy. Dùng một video được duyệt đã làm mờ. Chọn ô camera, gán nguồn, bấm nút kết nối/bắt đầu, quan sát trạng thái rồi dừng. Dùng hồ sơ mạng cô lập và không cấu hình đích gửi thật cho demo. Giao diện desktop có điểm vào `app.py`. Tham khảo [hướng dẫn gốc](../../HUONG_DAN_CHAY.md).

Ghi SHA commit, checkpoint SHA-256, phiên bản Python/torch/Ultralytics, hệ điều hành, thiết bị, số luồng, codec/độ phân giải, thời lượng, log và exit code vào thư mục run riêng. `requirements.txt` dùng khoảng phiên bản nên cần bản kê phiên bản chính xác được duyệt trước khi tái lập trên máy khác. Kiểm tra ánh xạ lớp từ metadata checkpoint và YAML. GPU và CPU phải báo riêng theo backend và phạm vi.

Kiểm tra các test đơn vị liên quan theo nhánh đã pin trước khi thử trực tiếp. Test kỹ thuật và demo không có giá trị thay cho khóa OP, test chính thức, bằng chứng RTSP hoặc biên nhận Telegram đầu-cuối.

## Cài đặt và triển khai staging sau phê duyệt

Pin candidate `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` và dùng môi trường riêng. Từ checkout ứng viên, kiểm `requirements.txt`, `requirements-dev.txt`, `Dockerfile`, `docker-compose.yml` và `docs/WEEK7_DEPLOYMENT.md` cùng revision. Cấp môi trường Python có runtime đã duyệt, cài dependencies được pin cho backend cần đo, chạy `python -m pip check`, lưu `python -m pip freeze` cùng receipt. Với test, xem [lệnh và quyền cần có](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/TEST_ENVIRONMENT_REPORT.md).

Trước khi mở dashboard chỉ bind localhost, dùng DB staging riêng và notifier mock. Cấu hình secret qua môi trường, allowlist RTSP chỉ chứa host được cấp và xác minh bind API thực tế. Với Docker, kiểm `docker compose config --quiet` trên env staging khi CLI và cấu hình được cấp, rồi mới quyết định khởi động. Quản trị sao lưu DB trước migration và kiểm sự kiện cũ trước/sau. Gate khoa học vẫn theo biên nhận E02.

## Kiểm chứng V4

Mở [hồ sơ RC](RELEASE_CANDIDATE_REPORT.md) và [môi trường cô lập](validation/RC_TEST_ENVIRONMENT.md). Gate/OP/pilot raw mà registry đánh dấu cục bộ vẫn ở kho gốc D:/workspace/DACN_NCKH hoặc kho hạn chế, chưa sao sang RC. Đọc lại qua máy có quyền và đối chiếu SHA-256 registry. Dùng loopback và fixtures được cấp trước chạy staging.

## V5 • Bàn giao có kiểm soát

Xem [trạng thái đóng sự cố và phát hành](SECURITY_AND_RELEASE_CLOSURE_REPORT.md), [ma trận quyền công bố](validation/PUBLICATION_DECISION_MATRIX.csv) và [checklist MT5](validation/DEPLOYMENT_ACCEPTANCE_CHECKLIST.md). PR #4 đã merge vào main. Stage, publish và archive chưa được phê duyệt.

## V6 • Hiện vật và kiểm chứng

[Báo cáo DOCX](FINAL_SCIENTIFIC_REPORT.docx), [slide PPTX có ghi chú](DEFENSE_PRESENTATION.pptx), [receipt V6](validation/V6_STAGING_EXECUTION_RECEIPT.json), [kết quả MT5 staging](validation/DEPLOYMENT_ACCEPTANCE_CHECKLIST.md). Archive local đã kiểm khôi phục 6/6, chưa duyệt công bố. Chỉ truy cập các đường dẫn staging/receipt nếu có quyền máy local.

## V8 • Tái lập và phạm vi số đo

1. Đối chiếu HEAD và patch trong [biên nhận triển khai](validation/FINAL_DEPLOYMENT_RECEIPT.json). Dùng môi trường Python 3.11 biệt lập. Trên Windows thêm thư mục tests và gốc repo vào PYTHONPATH khi chạy full pytest để fixture import ổn định.
2. Chạy python -m pytest -q -ra -m "not hardware and not external_service and not stability". Targeted command, log và hash ghi trong biên nhận. Kiểm thử services thực chỉ thực hiện ở staging được duyệt.
3. Chạy powershell -NoProfile -File scripts/build_firewatch_exe.ps1 trên môi trường .venv biệt lập và chạy EXE qua phiên dashboard loopback. Sau đó dùng Docker engine được cấp cho docker compose config và docker compose build. Khởi động Compose bằng docker compose up -d, mở dashboard loopback trên 8501 để tạo phiên Streamlit, rồi kiểm GET /health trên 8000 và trạng thái health của container. Đo trước và sau mở phiên để kiểm hành vi startup, vì mã chỉ tạo API khi station khởi tạo trong phiên UI. Dùng DB mới, checkpoint read-only và cấu hình Telegram tắt. [Vòng đời phiên Streamlit](https://docs.streamlit.io/get-started/fundamentals/summary).
4. Đối với bộ đo cục bộ, dùng harness có hash trong receipt, FFmpeg với H.264 320×240, MediaMTX loopback, checkpoint đúng hash, RTX 3060 Laptop, PyTorch 2.7.1+cu126 và FP16, imgsz 416. Dùng các mode full, model-only, soak theo thứ tự và run ID khác nhau trong thư mục runs/benchmarks/week8_v8. Mode soak dùng 4 luồng và 7.200 giây sau warm-up. Mỗi lượt ma trận 30 giây warm-up và ≥60 giây đo, mỗi workload lặp ba lần. Không chạy workload cạnh tranh.
5. Chạy pip install -r requirements-onnx.txt trong môi trường Python riêng. Chọn export ONNX đã kiểm hash bằng FIREWATCH_MODEL_PATH trỏ tới tệp .onnx, giữ imgsz 416. Đường chọn này dùng CPUExecutionProvider tường minh và từ chối tệp sai hash.
6. Đọc [CSV tổng hợp](validation/MULTICAMERA_PERFORMANCE_RESULTS.csv) cùng raw được định vị bằng hash trong biên nhận. Các bản raw loopback, DB và clip sinh trong staging không thuộc gói công bố. Biên nhận MT5 vẫn PARTIAL. Duyệt quyền footage, parity, backend, soak và Telegram thật trước công bố.

## Final Integration Closure

- Bản tích hợp cuối trên nhánh `week8/final-integration-closure` (`b8309c89` + bản sửa H.264/regression) lưu tại [CLOSURE_INTEGRATION_RECEIPT.json](validation/CLOSURE_INTEGRATION_RECEIPT.json), [CLOSURE_BENCHMARK_RESULTS.csv](validation/CLOSURE_BENCHMARK_RESULTS.csv), và bản làm sạch V8 tại [WEEK8_V8_SANITIZED_BENCHMARKS.csv](validation/WEEK8_V8_SANITIZED_BENCHMARKS.csv).
- Đã hoàn tất regression (`781 passed, 0 failed`), khắc phục lỗi slow-reader H.264 (`0` lỗi trong soak `7.200,38s`), và đo lại 4 RTSP GPU (`20.74–20.97 FPS`) / ONNX CPU (`10.65–10.86 FPS`).
- **Phân phối nội bộ ONNX CPU (`firewatch-best-416.onnx`):** Binary chuẩn (`12,157,476` B, SHA-256 `4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18`) được sao lưu tại thư mục lưu trữ nội bộ `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1\` (không commit trực tiếp `.onnx` lên Git, không công khai). Biên nhận khôi phục & inference `CPUExecutionProvider` lưu tại [ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json](validation/ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json); kiểm tra lại bằng `python scripts/export_verified_onnx.py --verify-only <path>`.
- **Docker & Tích hợp cuối (`week8/final-release-candidate` từ `main@a829ced6`):** Tích hợp recovery (`aff9439b`, `3aacd2ed`) và Docker ONNX CPU staging (`b6b34856`, `PASS_STAGING_SYNTHETIC_RTSP`, [DOCKER_ONNX_STAGING_RECEIPT.json](validation/DOCKER_ONNX_STAGING_RECEIPT.json)). Benchmark 4-RTSP ONNX CPU trong Docker cap 12 FPS đạt `9.727–10.044 FPS` chậm nhất ([DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json](validation/DOCKER_ONNX_CPU_BENCHMARK_RECEIPT.json)).
- Giữ nguyên trạng thái: `Gate BLOCKED`, `phase_3_eligible=false`, `OP PROVISIONAL`, `official_far = null`, `MT5 PARTIAL`, `Demo PENDING_RECORDING`, và `Telegram DEFERRED_BY_USER`.
