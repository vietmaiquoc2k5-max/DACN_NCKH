# FireWatch · Các blocker Tuần 6 còn mở

**03/12/2026, UTC+7 · Nghiệm thu BLOCKED.** Workspace `D:\DACN_NCKH`, nhánh `fix-4`, HEAD `ebf228043e1b7049821c0fbbd5acc35f032df123`. Đã đối chiếu SHA của artifact baseline rồi đọc lại kết quả native CPU, measured lock wait, hồi quy và cấu hình GPU từ log gốc. Gate receipt và input có SHA khớp lượt tái kiểm trước, với **0/5 positive, 0/13 negative, 0/18.000 s**, `phase_3_eligible=false`. Thay đổi của lượt này nằm trong báo cáo và run bằng chứng mới. [Đối chiếu baseline](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/baseline_reconciliation.json)

## 1. CRLF · Blocked bởi quyền của Git for Windows

| Subtest | Bước thất bại | Kiểm byte độc lập |
| --- | --- | --- |
| `core.autocrlf=false` | `git clone --shared --no-checkout` exit 128. MSYS `sh.exe` báo `couldn't create signal pipe, Win32 error 5`. | Checkout từ index cô lập exit 0, 35 CRLF, SHA đúng. [Command, stdout/stderr](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_false.json) |
| `core.autocrlf=true` | Cùng lệnh và lỗi signal pipe, exit 128. | Checkout từ index cô lập exit 0, 35 CRLF, SHA đúng. [Command, stdout/stderr](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_true.json) |

Lỗi xảy ra trước `git checkout -c core.autocrlf=…` và trước assertion của test. Phép chẩn đoán dùng `git init`, `read-tree HEAD` với object store đọc qua alternates, rồi `checkout-index` trong thư mục bằng chứng mới. Cả hai chế độ cho `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3`. Bằng chứng hiện tại xác định blocker ở quyền tạo signal pipe; test gốc vẫn chạy nguyên trạng và vẫn exit 1. QA cần host được phép chạy Git for Windows clone local và thực hiện lại cả hai subtest. [Test gốc](../../../tests/test_fix4_evidence_gates.py#L24) · [Lệnh pytest](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_pytest.command.txt) · [Log pytest](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_pytest.stdout.log)

## 2. Inference lock · Chưa đủ bằng chứng để đổi scheduler production

**Truy vết production.** Camera manager cấp cùng một detector cho các camera worker; từng worker có ByteTrack, feature extractor và TemporalVerifier riêng. Capture cập nhật `latest_raw_bgr` dưới lock riêng của camera và báo qua `infer_event`. Worker lấy snapshot rồi nhả lock camera trước khi gọi `detect_frame(..., non_blocking=False)`. Detector giữ shared lock quanh `model.predict`, gồm preprocessing/forward/NMS trong predictor Ultralytics, và nhả qua `finally`. Chuyển box sang CPU/numpy, cập nhật tracker/temporal và xuất JPEG nằm ngoài shared lock. Nạp và warm-up model cũng dùng lock này. Mailbox latest-frame hiện có khả năng gộp thông báo khi infer chậm; nó không phải FIFO và phép đo dưới đây không định lượng số frame production bị gộp. [Camera capture và infer loop](../../../src/camera_manager.py#L584) · [Detector lock](../../../src/detector.py#L154) · [Tracker của worker](../../../src/camera_manager.py#L328)

**So sánh kỹ thuật.** Prototype dùng một worker sở hữu model, queue giới hạn 4 và tối đa một job đang chờ/đang xử lý mỗi camera. Camera đợi kết quả đúng thứ tự, giữ trạng thái từng stream trong pipeline gọi. Control dùng shared forward lock; candidate có cùng một model FP32, batch 1, cùng M0 SHA `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, bốn AVI khớp SHA lần trước, Ryzen 5 7535HS, Python/PyTorch giống baseline, 640, 4 Torch threads, một OpenCV/FFmpeg thread mỗi luồng, warm-up 12 và cửa sổ ≥12 giây. Thử đảo thứ tự giữa hai lượt để quan sát ảnh hưởng tải theo thời gian. Benchmark đo từ đọc file tới temporal trên từng luồng, không có UI, RTSP hoặc alert. [Runner thử nghiệm](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/compare_inference_scheduling.py) · [Command](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/lock_fifo.command.txt) · [Raw ABBA](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/lock_fifo.jsonl)

Latency dưới đây là trung bình p50/p95 của bốn luồng. Đợi lock và đợi queue được đo ở hai điểm vào khác nhau theo scheduler; `hold` đo từ khi lấy lock đến khi nhả. Inference là thời gian model forward, không gộp thời gian chờ.

| Lượt | Scheduler | FPS từng luồng | FPS tổng | End-to-end p50 / p95 ms | Wait p50 / p95 ms | Lock hold p50 / p95 ms | Forward p50 / p95 ms |
| --- | --- | --- | ---: | --- | --- | --- | --- |
| A1 | Lock | 0,884 / 0,903 / 0,848 / 0,866 | 3,501 | 971 / 1.990 | 706 / 1.491 lock | 245 / 548 | 245 / 548 |
| B1 | FIFO | 0,879 / 0,897 / 0,937 / 0,915 | 3,628 | 1.140 / 1.253 | 830 / 933 queue | — | 280 / 330 |
| B2 | FIFO | 0,947 / 0,916 / 0,893 / 0,892 | 3,648 | 1.085 / 1.334 | 798 / 983 queue | — | 273 / 364 |
| A2 | Lock | 0,353 / 0,319 / 0,371 / 0,332 | 1,375 | 2.944 / 3.618 | 2.161 / 2.893 lock | 765 / 1.162 | 765 / 1.160 |
| B3 | FIFO | 0,977 / 0,958 / 0,939 / 0,997 | 3,870 | 1.060 / 1.129 | 770 / 839 queue | — | 264 / 303 |
| A3 | Lock | 0,658 / 0,636 / 0,619 / 0,605 | 2,519 | 1.566 / 2.170 | 1.137 / 1.608 lock | 371 / 566 | 371 / 566 |
| A4 | Lock | 0,868 / 0,849 / 0,885 / 0,819 | 3,421 | 1.216 / 1.346 | 879 / 1.009 lock | 294 / 369 | 294 / 369 |
| B4 | FIFO | 0,758 / 0,742 / 0,718 / 0,700 | 2,918 | 1.272 / 2.189 | 933 / 1.643 queue | — | 308 / 595 |

Cả hai chuỗi ABBA và BAAB exit 0. CPU hệ thống cuối lượt 94,1–98,3%, RAM 91,8–96,2%, RSS 535–605 MiB. Mỗi frame runner xử lý có đúng một request; số drop báo 0 và sampled backlog FIFO tối đa 3. Phép đo không bao gồm network/capture drop. Median FPS **tổng** là **2,970 lock và 3,638 FIFO** trên bốn lượt mỗi bên. Các khoảng kết quả chồng lấp, cả bốn camera chậm đồng thời ở A2; vẫn cần đo trên host ít biến động để xác nhận lợi ích. FIFO chuyển thời gian đợi lock thành thời gian xếp hàng model, chưa đạt 5 FPS/luồng. Probe 16 frame liên tiếp ghép đúng nguồn, **16/16 raw output và post-NMS trùng chính xác**, tổng 11 detections. Lần probe đầu exit 1 do helper dùng sai tên trường box, retry sửa helper exit 0. [Raw BAAB](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/lock_fifo_reverse.jsonl) · [Lệnh BAAB](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/lock_fifo_reverse.command.txt) · [Probe raw](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/scheduler_witness_retry.json) · [Log lỗi helper](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/scheduler_witness.stderr.log)

**Điều kiện để đưa worker vào production.** Một chủ sở hữu model nhận job có `camera_id`, frame sequence/timestamp, model generation và config; load/warm-up cũng thực hiện ở owner khi drain generation cũ. Mỗi camera nhận kết quả đúng phiên và áp dụng tracker/temporal tại worker riêng. Queue có bound, backpressure rõ ràng và đo ít nhất số enqueue/completed, depth, wait, lỗi và frame continuity; khi nguồn live không chấp nhận backpressure, báo ảnh hưởng coverage thay vì cộng exposure hoặc âm thầm đổi sampling. Tái lập với máy đo riêng và cùng backend trước khi chấp nhận thay đổi. FIFO đơn model vẫn làm inference nối tiếp.

## 3. GPU native · BLOCKED

**Đã tái kiểm trên máy hiện tại.** `nvidia-smi` exit 0 nhận RTX 4050 Laptop, driver **617.42**, VRAM **6.141 MiB**, compute capability **8.9**. ORT **1.20.1** chỉ công bố `AzureExecutionProvider` và `CPUExecutionProvider`, thiếu `CUDAExecutionProvider`. OpenVINO **2024.6.0** báo `Core.available_devices=["CPU"]`. Torch wheel có CUDA 12.1 không cấp EP cho ORT hoặc GPU device cho OpenVINO. Hai lệnh native GPU đều exit **3** trước inference. CPU native trong baseline đã xác minh **ORT 2,29–2,58** và **OpenVINO 2,94–3,30 FPS/luồng**, vẫn dưới ngưỡng. [Driver và compute capability](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/environment_receipts.json) · [ORT probe](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/ort_gpu/native_profile.jsonl) · [OpenVINO probe](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/openvino_gpu/native_profile.jsonl)

**Cần chủ máy cấp môi trường.** ORT cần gói có CUDA EP cùng DLL CUDA/cuDNN phù hợp với build; OpenVINO cần thiết bị GPU được plugin hỗ trợ và driver khiến `Core.available_devices` liệt kê GPU. Chạy lại từng backend trên target cụ thể và xác nhận thiết bị thực thi. GPU FPS của phiên này **NOT_RUN**.

## 4. OpenSSH · 20 ca execution NOT_RUN

Đã đọc toàn bộ fixture và các ca về signature/byte binding, role, thiếu binary/timeout, identity, duplicate SHA, source overlap, forged PTS/interval và symlink/traversal. Tất cả phụ thuộc `signed(tmp_path)`, dùng key Ed25519 tạm, `ssh-keygen -Y sign` / `-Y verify` và hai role cố định. OpenSSH trên máy báo có hai subcommand. Lượt này `--collect-only` cho 20 ca; cần quyền rõ ràng và host cô lập trước khi cho fixture tạo key và chữ ký thử. Host phải cho phép temp file, subprocess và symlink fixture. [20 node ID](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/ssh_collect.stdout.log) · [Fixture](../../../tests/test_week6_cohort.py#L20)

Production trust cần Research owner cấp hai public key khác nhau cho `cohort-data-owner` và `cohort-research-coordinator`, pin SHA policy độc lập và hai detached signature trên cùng approval bytes, namespace `firewatch-week6-negative-cohort-v1`. Reviewer và signer thật xử lý các chứng cứ nguồn, membership và PTS. [Verifier](../../../src/week6_cohort.py#L84)

## 5. Hồi quy và điều kiện nghiệm thu còn mở

| Phạm vi | Kết quả | Bằng chứng |
| --- | --- | --- |
| Test CRLF riêng | 1 test, 2 subtest fail; exit 1 | [Stdout](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_pytest.stdout.log) · [Stderr](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_pytest.stderr.log) |
| Nhóm CRLF / scientific guard | 19 passed, 2 subtest fail, 0 skip; exit 1 | [Command/exit](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_regression.receipt.json) · [Stdout](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_regression.stdout.log) · [Stderr](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/crlf_regression.stderr.log) |
| Camera/tracker isolation và recovery integration | **32 passed, 0 fail, 0 skip; exit 0** | [Command/exit](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/camera_integration.receipt.json) · [Stdout](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/camera_integration.stdout.log) · [Stderr](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/camera_integration.stderr.log) |
| OpenSSH | 20 collected, execution BLOCKED; exit 0 cho collect | [Command/exit](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/ssh_collect.receipt.json) |
| Full regression | **BLOCKED**. Host vẫn tái hiện signal-pipe và thiếu `ffprobe`, scope ký chưa được cấp. Baseline đã xác minh 620 pass / 2 CRLF subtest fail / 10 FFmpeg/ffprobe skip, exit 1; full suite lượt này **NOT_RUN** | [Baseline log](../../../runs/week6_final_technical/verify_20261203_ebf22804/full_available.log) · [Baseline mã thoát](../../../runs/week6_final_technical/verify_20261203_ebf22804/full_available.receipt.json) |

Phía nghiên cứu vẫn cần đủ 5/5 positive consensus, xác minh negative cohort và ít nhất 18.000 s exposure có inference coverage, truy nguồn 26 SHA D-Fire lệch, kiểm tính độc lập split và phê duyệt của Research owner. Gate và OP giữ nguyên; Phase 3 và scientific ablation **NOT_RUN**. [Checklist người duyệt và D-Fire](WEEK6_BLOCKER_CLOSURE_EXECUTION_REPORT.md)

[Manifest SHA256 cho bằng chứng phiên này](../../../runs/week6_remaining_blockers/blockers_20261203_ebf22804/artifact_sha256.tsv) gồm raw benchmark, exit/command/stdout/stderr, probe GPU và đối chiếu CRLF.
