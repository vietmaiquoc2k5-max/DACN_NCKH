# Hoàn thiện FireWatch Tuần 8

[Kết quả V8](#v8--tích-hợp-cuối-ngày-03122026) · [Biên nhận triển khai](validation/FINAL_DEPLOYMENT_RECEIPT.json)

## Hồ sơ lịch sử V3–V6

**PARTIAL**, run `W8V3-20261130-7d6cb0ac`. Checkout `fix-4@0275afeb5456428fe88ea9ca71021404f7ad8a67`. Candidate thực tế `7d6cb0ac38006d9028e0ce0fdc85c8297f766916` chứa lịch sử cả main và fix-4. Dùng lại báo cáo, registry, card, slide, giấy nghiệm thu, hai bản đọc cũ và readiness. Không thực hiện lại broad audit.

- [Kiểm kê và ma trận bàn giao](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/WEEK8_DELIVERABLE_GAP_REPORT.md), [manifest commit đề xuất](RELEASE_FILE_MANIFEST.csv).
- [Bản thảo IEEEtran tiếng Anh 6 trang](IEEE_MANUSCRIPT.pdf), [nguồn](IEEE_MANUSCRIPT.tex) và [kiểm tra định dạng](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/deliverables/week8/validation/IEEE_COMPLIANCE_REPORT.md).
- [Review hợp nhất](validation/INTEGRATION_CANDIDATE_REPORT.md) và [receipt test](validation/REGRESSION_RESULTS.json).
- [Đăng ký bằng chứng](EVIDENCE_REGISTRY.md) và [báo cáo khoa học](FINAL_SCIENTIFIC_REPORT.md).

Gate BLOCKED, OP PROVISIONAL, Phase 3 bị chặn. Bằng chứng lịch sử MT4 seed 42 và MT5 file local giữ nguyên phạm vi. Lượt V3 chưa xác nhận video 3–5 phút hoặc chữ ký. Candidate có media, DB và log cần phân loại trước phát hành.

Đã parse AST 47 blob Python đổi tại SHA ứng viên, render 8 slide và biên dịch IEEEtran 6 trang. [CI ứng viên](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/46396331397) kết thúc success. Log discovery ghi 390 tests, 387 đạt, 3 skip. Bước audit riêng ghi 66 đạt, không cộng hai tập vì có thể trùng. Regression pytest local còn NOT_RUN. Trạng thái, SHA, lệnh, thời gian và phạm vi ghi trong JSON.

**Phân công.** Lê Minh Thiên đối chiếu số liệu detector/MT4 và nguồn raw, xác nhận affiliation, đọc bản IEEE và duyệt quyền checkpoint. Mai Quốc Việt xác nhận GT/timeline và quyền video, thực hiện candidate regression trên môi trường đã duyệt, diễn tập và ghi video/receipt điện thoại khi được cấp nguồn. ThS. Nguyễn Hữu Trung xác nhận phạm vi nghiệm thu và quyền phát hành.

**Việc kỹ thuật tiếp theo.** Tạo worktree đúng SHA và chạy targeted tests sau phê duyệt, ưu tiên stop/reconnect, tracker isolation, matching, fail-closed gate, thay đổi vị trí và SQLite. Đưa ca API/Telegram vào pha mock khi dependency tương thích. Sau đó staging riêng nếu được cấp quyền.

Commit đề xuất: `docs(week8): finalize research deliverables and acceptance evidence`. Chỉ chọn các dòng PROPOSE_REVIEW trong manifest sau review, cân nhắc đưa manifest kèm theo. Không đưa model, dữ liệu private, graph cache, database, log thô, media chưa có quyền hoặc PDF nội bộ cũ vào commit công bố.

## Cập nhật V4

[Hồ sơ ứng viên](RELEASE_CANDIDATE_REPORT.md) ghi provenance CI tree trùng ứng viên, pytest targeted 210 đạt, suite gốc 740 đạt / 1 lỗi fixture và suite sau sửa 741 đạt / 5 skip / 4 deselect. Smoke fixture exit 0. Audit xác nhận private key trong lịch sử công khai và phạm vi công bố còn chặn.

## V5

[Đóng sự cố và phát hành](SECURITY_AND_RELEASE_CLOSURE_REPORT.md) cập nhật refs, bản archive chờ duyệt và các mục MT5. Vẫn giữ bản IEEE đã kiểm, demo chờ quay và chữ ký chờ duyệt.

## V6

Xem [trạng thái đóng và phát hành](SECURITY_AND_RELEASE_CLOSURE_REPORT.md). Đã chạy staging TLS, RTSP mô phỏng, ONNX parity, benchmark CUDA/CPU và Telegram mock. Đã xuất DOCX/PPTX. Soak chưa có kết quả cuối tại snapshot. Chưa có receipt trên điện thoại. Không chạy Phase 3. Không chạy lại regression V4 để thay số lịch sử.

## V8 — tích hợp cuối ngày 03/12/2026

**PARTIAL.** Worktree biệt lập D:/workspace/DACN_NCKH_week8_final, nhánh week8/final-integration, HEAD ecd122bb78457f517f8189c6a81011d122296990. Git remote xác nhận RC 53bf2002a06680c3696dad063b892d287c8a5935, release dd46fc22fbbcfd810353b4ea7de45abe1afdd769 và không còn ref fix-4. Ref publish/week6-hardening tại 7d6cb0ac38006d9028e0ce0fdc85c8297f766916. Tại snapshot khi tạo nhánh, main có 12 commit riêng và RC có 3. Kiểm lại GitHub sau phép đo: main tại 5b0034aea227a8832ee8b84840d3a8f70a3d34b0, đi trước SHA đã kiểm 2 commit. Các tệp cùng được sửa gồm src/camera_manager.py, src/detector.py, tests/test_week7_camera.py. Giữ HEAD của worktree đã đo và cần review diff rồi kiểm lại tại SHA tích hợp mới. Patch ứng dụng SHA-256 a0eec8933ae5c69afb19f03701d920a491aa4f439947f0f653fd4510a93620c5. [Biên nhận triển khai](validation/FINAL_DEPLOYMENT_RECEIPT.json).

Giữ nguồn main cho preview, UI, temporal, EXE và ablation guard sau đối chiếu diff và test. Chuyển có chọn lọc fixture, quy tắc ignore và hồ sơ RC. Scheduler FIFO lưu ticket, tối đa 16 lượt chờ, timeout 80 ms, giữ khóa detector 4 ms cho preview/đổi model và giữ tracker/verifier theo camera. Chỉ tính pacing sau kết quả suy luận hoàn tất. Thiết lập camera, lớp, checkpoint và ngưỡng khoa học giữ nguyên.

### Benchmark kỹ thuật

RTSP loopback H.264 mô phỏng 320×240, nguồn 30 FPS, giới hạn capture 24 FPS, RTX 3060 Laptop FP16, imgsz 416, một lượt 12 giây, warm-up 3 giây. Các cột camera là FPS suy luận hoàn tất. Latency lời gọi detector và mẫu capture-to-result có phạm vi riêng trong biên nhận.

| Cấu hình | Giây | CAM-10 | CAM-11 | CAM-12 | CAM-13 | Tổng FPS | Thấp nhất | BUSY | Rate limit | Drops |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Trước | 12.22 | 23.73 | 15.87 | 19.80 | 15.55 | 74.94 | 15.55 | 248 | 0 | 250 |
| Sau | 12.20 | 15.00 | 16.72 | 21.72 | 21.81 | 75.26 | 15.00 | 0 | 246 | 244 |

| Bốn luồng RTSP mô phỏng | Native GPU FP16 | ONNX CPU chính thức |
|---|---:|---:|
| Nguồn 30 FPS | 16.91–17.41 FPS | 10.70–11.04 FPS |
| Nguồn 15 FPS | 13.04–13.10 FPS | 11.04–11.07 FPS |

Mỗi ô là dải FPS của luồng chậm nhất qua ba lượt đầy đủ và liên tục. Cột CPU ở tải 15 FPS lấy ba lượt chạy lại.

Detector BUSY giảm về 0, trong khi lượt bị pacing tăng và FPS luồng chậm nhất giảm trong cửa sổ ngắn. Kết quả chưa xác nhận cải thiện tải bền vững. Ma trận RTSP/model-only mới dùng 1/2/4 luồng, tải 15/30 FPS, warm-up 30 giây, đo ít nhất 60 giây, ba lượt và không chạy song song. Tại snapshot có 76 cửa sổ dài đã ghi. Trạng thái RTSP COMPLETED, model-only COMPLETED; ngưỡng GPU TARGET_NOT_MET_AT_TESTED_WORKLOAD.

| Run | Tải FPS | Luồng | Lượt | Tổng FPS trung bình ± SD | FPS luồng chậm nhất trung bình ± SD | FPS thấp nhất mọi lượt |
|---|---:|---:|---:|---:|---:|---:|
| v8_rtsp_final | 30 | 4 | 3 | 69.34 ± 0.65 | 15.35 ± 0.12 | 15.23 |
| v8_rtsp_final | 30 | 2 | 3 | 43.06 ± 0.70 | 16.12 ± 1.57 | 15.08 |
| v8_rtsp_final | 30 | 1 | 3 | 26.66 ± 1.00 | 26.66 ± 1.00 | 25.51 |
| v8_rtsp_final | 15 | 4 | 3 | 38.90 ± 2.38 | 7.72 ± 0.14 | 7.57 |
| v8_rtsp_final | 15 | 2 | 3 | 23.56 ± 1.68 | 10.66 ± 2.57 | 7.71 |
| v8_rtsp_final | 15 | 1 | 3 | 11.81 ± 0.22 | 11.81 ± 0.22 | 11.56 |

| Run | Tải FPS | Luồng | Lượt | Tổng FPS trung bình ± SD | FPS luồng chậm nhất trung bình ± SD | FPS thấp nhất mọi lượt |
|---|---:|---:|---:|---:|---:|---:|
| v8_rtsp_pacing_final | 30 | 4 | 3 | 69.14 ± 1.07 | 17.20 ± 0.26 | 16.91 |
| v8_rtsp_pacing_final | 30 | 2 | 3 | 49.14 ± 1.25 | 24.45 ± 0.64 | 23.86 |
| v8_rtsp_pacing_final | 30 | 1 | 3 | 27.90 ± 0.15 | 27.90 ± 0.15 | 27.73 |
| v8_rtsp_pacing_final | 15 | 4 | 3 | 52.40 ± 0.17 | 13.06 ± 0.03 | 13.04 |
| v8_rtsp_pacing_final | 15 | 2 | 3 | 27.29 ± 0.23 | 13.62 ± 0.14 | 13.53 |
| v8_rtsp_pacing_final | 15 | 1 | 3 | 14.15 ± 0.11 | 14.15 ± 0.11 | 14.05 |

Mốc pacing bổ sung NATIVE_PIPELINE_FINISHED. Bản đầu giữ giá trị so sánh vì 15 FPS đầu vào ghi nhận pacing bỏ nhiều frame cả khi detector BUSY bằng 0. Bản sửa tiếp theo giữ frame mới nhất đến slot suy luận và chạy lại protocol trước khi dùng làm cấu hình cuối. Probe 15 FPS sau sửa ghi luồng chậm nhất 13.03 FPS trong 15.12 giây và chỉ dùng để định hướng ma trận. Ở ba lượt 4 luồng với tải 15, capture thực ghi 14,91–14,94 FPS/luồng, với 1.313 lần pacing bỏ frame, detector BUSY và admission skip đều 0. Dải model-only cùng cấu hình là 14,72–15,00 FPS hiển thị sau làm tròn. Dữ kiện này định vị phần thiếu trong pipeline RTSP và cho thấy ingress của fixture 15 FPS chưa đạt 15 tuyệt đối. Giữ nguyên ngưỡng đề cương. Theo dõi theo run ID và hash trong [bảng đo](validation/MULTICAMERA_PERFORMANCE_RESULTS.csv) và biên nhận. Tích hợp ONNX CPU opt-in có trạng thái OFFICIAL_PATH_VERIFIED. Chạy native mặc định giữ PyTorch. Batch 2/4, TensorRT và OpenVINO chưa được đưa vào runtime. Parity CPU giữa checkpoint gốc và ONNX export V6 dùng ảnh USGS Public Domain và ảnh âm tính tổng hợp, trạng thái PASS_FIXTURE_SCOPE. Ma trận CPU export staging COMPLETED, kết quả MEETS_OFFICIAL_CPU_PATH_IN_STAGING. Đường chạy chọn theo biên nhận tích hợp và giữ provider CPU duy nhất. So sánh raw parity dùng cùng tensor 416×416. Chạy pip install -r requirements-onnx.txt trong môi trường Python riêng. Chọn export ONNX đã kiểm hash bằng FIREWATCH_MODEL_PATH trỏ tới tệp .onnx, giữ imgsz 416. Đường chọn này dùng CPUExecutionProvider tường minh và từ chối tệp sai hash. Lượt thứ hai ở tải 15 FPS với bốn luồng dừng lấy mẫu sau 43,12 giây. Sự kiện Windows ghi nhận host ngủ/đánh thức trong cùng lượt. Raw gốc vẫn lưu và mang cờ INVALID_HOST_SLEEP. Lượt gián đoạn được loại khỏi tính ngưỡng. Lượt CPU đo lại COMPLETED.

### Soak

V6 NOT_VERIFIED. Supervisor ~1.302 giây, tiến trình đo ~1.299 giây, exit 1073807364 (0x40010004, DBG_TERMINATE_PROCESS). Thiếu stability summary và dấu vết xác định tiến trình hay công cụ đã phát lệnh kết thúc. [Bảng NTSTATUS của Microsoft](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-erref/596a1078-e883-4972-9bbc-49e60bebca55). Khôi phục 1.036 hàng telemetry, cửa sổ lấy mẫu 1.291,38 giây, RAM đỉnh 624.123.904 byte, không có VRAM do CPU. Quá trình con đã dừng theo supervisor, cleanup bên trong ứng dụng chưa xác minh. Không phát hiện mẫu lỗi SQLite trong phần log còn lại. Publisher CAM-10 đã dừng/khởi động lại một lần. Soak V8 7.200 giây xếp sau ma trận. Trạng thái COMPLETED. Biên nhận riêng lưu thời gian thực, reconnect, SQLite quick check và cleanup khi kết thúc.  Log ghi 7160 dòng khớp lỗi hoặc cảnh báo giải mã H.264 và 0 dòng khớp mẫu lỗi SQLite tại snapshot. Dòng log có thể trùng cùng một frame. Root cause của lỗi giải mã chờ đối chiếu file nguồn và RTSP.

| Camera | FPS quan sát | p50/p95 ms lấy mẫu | Queue tối đa | Tăng bộ đếm drops | Mẫu reconnect |
|---|---:|---:|---:|---:|---:|
| CAM-10 | 8.40 | 47.00/78.00 | 1 | 8362 | 2 |
| CAM-11 | 10.58 | 31.00/94.00 | 1 | 5664 | 0 |
| CAM-12 | 8.71 | 47.00/78.00 | 1 | 8032 | 0 |
| CAM-13 | 6.37 | 47.00/78.15 | 1 | 11079 | 0 |

**Soak V8 đã đủ thời lượng.** Đo 7200.26 giây, exit 0, SQLite quick_check ok, bốn worker và RTSP server đã dừng. Tổng 81.80 FPS, luồng chậm nhất 20.42 FPS, RSS đỉnh 1867.3 MiB, VRAM đỉnh 752 MiB theo nvidia-smi. Latency capture-to-result dùng mẫu theo giây. Bộ đếm drops là delta theo pipeline.

| Camera | FPS | p50/p95 capture-to-result ms | Queue tối đa | Drops | Mẫu reconnect |
|---|---:|---:|---:|---:|---:|
| CAM-10 | 20.45 | 31.00/63.00 | 1 | 66273 | 7 |
| CAM-11 | 20.42 | 31.00/63.00 | 1 | 66663 | 0 |
| CAM-12 | 20.47 | 31.00/63.00 | 1 | 66306 | 0 |
| CAM-13 | 20.46 | 31.00/63.00 | 1 | 66356 | 0 |

Kiểm giải mã trực tiếp FFmpeg với -xerror đạt 4/4 clip nguồn. Với kết quả này, lỗi quan sát trong soak còn nằm trong phạm vi chuỗi phát lại, RTSP hoặc decoder dùng khi chạy. Chưa xác định được công đoạn gây lỗi. Kiểm capture-only sau các phép đo (production_options 0 dòng log, exit 0. without_nobuffer 0 dòng log, exit 0). Hai cấu hình đều giải mã được và chưa tái hiện được lỗi trong bài capture-only ngắn. Chưa đủ bằng chứng xác định nguyên nhân của lỗi trong soak toàn pipeline.

### Hồi quy và đóng gói

- Targeted exit 0, 123 test đạt. Full lượt đầu exit 2, 10 lỗi thu thập từ hai fixture không có trên đường dẫn import; lượt chạy lại với thư mục tests trong PYTHONPATH exit 0, 770 đạt, 5 skip, 4 deselect với marker được ghi. Xem log và hash trong biên nhận. Camera Connect, UI refresh và 1/4/9, cách ly tracker, reconnect/disconnect, SQLite, Telegram mock và gate fail-closed nằm trong phạm vi test; batch mapping backend chưa có runtime kiểm. Lượt xác minh pacing bổ sung pacing_red exit 1, 1 failed in 4.60s. pacing_targeted exit 0, 14 passed in 5.32s. pacing_final_targeted exit 0, 124 passed, 1 warning in 30.19s. pacing_final_full exit 0, 771 passed, 5 skipped, 4 deselected, 1 warning in 196.87s (0:03:16). Năm skip ghi do thiếu dataset local, quyền tạo symlink hoặc checkpoint Week 5 chưa chuyển. Bốn deselect theo phạm vi hardware, external_service hoặc stability.
- EXE bản official_onnx_opt_in_source_default_pytorch_smoke chạy script dự án. Runtime VERIFIED_LOOPBACK_DASHBOARD, HTTP 200, 41 bản tin delta, script True, SQLite riêng True, cleanup True. Trạng thái kiểm trước/sau pacing tách theo run. Tiêu chí camera thật và gửi ảnh tới điện thoại chưa xác minh.
- Docker BLOCKED theo xác nhận của ngài. Không có CLI Docker/Podman/nerdctl trên PATH và các dịch vụ tương ứng không xuất hiện. WSL trả E_ACCESSDENIED trong sandbox; kiểm lại ngoài sandbox exit 0 và danh sách distro rỗng. YAML Compose parse được. Dockerfile probe cổng API 8000, còn web_app.py tạo API khi phiên Streamlit khởi tạo station. Cần engine để chạy kịch bản startup trước/sau phiên UI và phân biệt health của dashboard với health của API.
- Git ignore 58/58. Thêm 28 quy tắc local-only và phục hồi allowlist đúng path regression.log. Có 3.937 tệp tracked khớp ignore nền, gồm cả hiện vật khoa học được theo dõi. Sáu hiện vật trong biên nhận V6 còn tracked và có archive/restore kỹ thuật. Duyệt quyền công bố, untrack và retirement khóa MediaMTX cũ ngoài staging còn chờ.

### Hồ sơ và nghiệm thu

Đã kiểm PDF báo cáo 2 trang, DOCX mở được, PDF IEEE 6 trang và PPTX 9 slide. Xem [manifest tệp đề xuất](RELEASE_FILE_MANIFEST.csv), [registry](EVIDENCE_REGISTRY.json), [hướng dẫn tái lập](README.md) và [hồ sơ ký duyệt](SUPERVISOR_ACCEPTANCE.md). Demo PENDING_RECORDING, chờ footage có quyền và ghi thực tế 3–5 phút. Chứng thư staging trong biên nhận V6 hết hạn 07/12/2026 lúc 18:44:48 giờ Việt Nam. Kiểm và cấp lại trước demo nếu hết hạn hoặc môi trường đã đổi.

MT1 và MT2 PARTIAL. MT3 PROVISIONAL với FAR chính thức undefined. MT4 pilot một seed chưa đạt mục tiêu theo đề cương. MT5 PARTIAL, giữ nguyên GPU ≥15 FPS/luồng, CPU ≥5 FPS/luồng và ảnh tới điện thoại ≤5 giây. Gate BLOCKED, phase_3_eligible=false; không chạy Phase 3.

Các tệp đề xuất kỹ thuật gồm .gitignore, src/camera_manager.py, src/inference_admission.py, tests/test_inference_admission.py, tests/test_week7_camera.py, tests/test_scientific_validation_integrity.py và tests/test_week6_model_inputs.py. src/detector.py, src/onnx_cpu_model.py, tests/test_onnx_cpu_backend.py và requirements-onnx.txt cho ONNX CPU opt-in. Tệp hồ sơ có SHA-256 và phạm vi xét duyệt theo manifest. Chưa stage, commit, push, merge, xóa hoặc untrack trong V8.

## Final Integration Closure (Nhánh `week8/final-integration-closure`)

- **Base & Provenance:** Tích hợp `origin/main` (`5b0034ae`) và `week8/final-integration` (`4dab524f`, khớp `application_patch_sha256` `a0eec893...` trong `FINAL_DEPLOYMENT_RECEIPT.json`) trên worktree riêng `D:/workspace/DACN_NCKH_week8_closure`, `tested_sha = b8309c891855db2647cf06e2cc2a5a4c2845ffd2`, `closure_diff_sha256 = 29ec79ebf14b4a1205ee5394e53cf521ffe93f88259b4229ed8f42b863fc700a`, `checkpoint_sha256 = b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f`.
- **Scheduler thống nhất:** `InferenceAdmission` (`src/inference_admission.py`, hỗ trợ `cancel_event`) được tích hợp trực tiếp vào `SharedFireSmokeDetector.acquire_inference_slot` / `release_inference_slot` (`src/detector.py`), kết hợp start-to-start pacing và guard chống cảnh báo sau Disconnect trong `CameraStreamWorker._infer_loop` (`src/camera_manager.py`). Không còn hai scheduler chồng chéo.
- **Regression cuối cùng (CUDA + ONNX overlay):**
  - Targeted (`46 passed, 1 skipped, 0 failed, 0 errors`, exit `0`): `test_missing_dependencies_reported_accurately` đã mock có kiểm soát cả `MISSING_PACKAGE` và `AVAILABLE`.
  - Broad suite (`781 passed, 5 skipped, 4 deselected, 0 failed, 0 errors`, exit `0`).
- **Điều tra & khắc phục H.264:**
  - Root cause: `CameraStreamWorker._run_loop` gọi `time.sleep(remain)` / `time.sleep(0.0005)` cả trên luồng RTSP trực tiếp; với timer ~15.6 ms của Windows, tốc độ đọc tụt xuống `29.70–29.71 FPS` so với nguồn `30.00 FPS`, làm tràn `writeQueueSize=512` của MediaMTX sau ~10 phút (`7.020` sự kiện `reader is too slow`, `30.046` frame bị loại bỏ và `7.270` dòng `[h264]` trong soak V8).
  - Sửa đổi (`src/camera_manager.py`): chỉ áp dụng sleep pacing khi `is_file=True`; luồng trực tiếp đọc ngay ở `cap.read()` không tăng buffer và không tắt log. Đối chứng sau sửa: `capture_fps = 29.99–30.01 FPS`, `0` lỗi H.264, `0` slow-reader discards.
- **Benchmark 4 RTSP sau sửa (30s warm-up, 60s đo, 3 lượt, chống Windows Sleep):**
  - **GPU FP16 (RTX 3060 Laptop):** 30 FPS đạt tổng `83.40–83.95 FPS` (TB `83.60`), luồng chậm nhất `20.74–20.97 FPS` (đạt chỉ tiêu `>= 15 FPS/luồng`), `lat_p50 = 10.07 ms`, `lat_p95 = 16.66 ms`, `busy = 0`; 15 FPS đạt tổng `51.47–51.50 FPS`, luồng chậm nhất `12.85–12.87 FPS`.
  - **ONNX CPU (`CPUExecutionProvider`, `imgsz=416`):** 30 FPS đạt tổng `42.62–42.89 FPS` (TB `42.71`), luồng chậm nhất `10.65–10.72 FPS`; 15 FPS đạt tổng `43.01–43.42 FPS` (TB `43.17`), luồng chậm nhất `10.74–10.86 FPS` (đều đạt chỉ tiêu `>= 5 FPS/luồng`).
- **Soak cuối cùng (`soak_7200`):** `COMPLETED` sau `7200.38s` (`sample_max_gap_s = 1.56s`), tổng `84.31 FPS`, luồng chậm nhất `21.04 FPS`, `0` dòng lỗi H.264, `0` MediaMTX slow-reader, `0` frame bị MediaMTX loại bỏ, `queue_max = 1`, RSS đỉnh `1.918.947.328` bytes, VRAM đỉnh `433 MiB`, reconnect `cam1` (`9` mẫu tại `300.98s..308.05s`), `sqlite_quick_check = ok`, `worker_cleanup_ok = true`.
- **Trạng thái cổng & blocker:** Giữ nguyên `Gate BLOCKED`, `phase_3_eligible=false`, `OP PROVISIONAL`, `official_far = null`, `Docker BLOCKED`, `Demo PENDING_RECORDING`, Telegram phone receipt chưa có từ thiết bị thật, retirement khóa MediaMTX và chữ ký GVHD chờ xác nhận. Chi tiết tại [CLOSURE_INTEGRATION_RECEIPT.json](validation/CLOSURE_INTEGRATION_RECEIPT.json) và [CLOSURE_BENCHMARK_RESULTS.csv](validation/CLOSURE_BENCHMARK_RESULTS.csv).
