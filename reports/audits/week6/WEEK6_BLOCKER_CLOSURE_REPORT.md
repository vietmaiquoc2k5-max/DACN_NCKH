# FireWatch · Xác minh đóng blocker Tuần 6

**03/12/2026, UTC+7 · Nghiệm thu BLOCKED.** Workspace `D:\DACN_NCKH`, nhánh `fix-4`, HEAD `ebf228043e1b7049821c0fbbd5acc35f032df123`. Đã đối chiếu **59/59** artifact được pin trong báo cáo trước, gồm chính báo cáo, lệnh, log, raw benchmark và exit codes. Các input bảo vệ khớp baseline. Gate receipt giữ `phase_3_eligible=false`, **0/5 positive consensus**, **0/13 negative verified** và **0/18.000 giây exposure hợp lệ**. [Snapshot Git và kiểm SHA trước khi chạy](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/provenance_before.json)

## 1. Kết quả và trách nhiệm

| Mục | Severity | Trạng thái | Căn cứ và điều kiện đóng |
| --- | --- | --- | --- |
| Checkout CRLF gốc | P1 | **TESTED · FAIL**, nghiệm thu **BLOCKED** | Hai chế độ `core.autocrlf` phụ thuộc clone qua shell Git for Windows. Host QA cần cho phép IPC của MSYS, sau đó chạy nguyên test để đủ assertion và exit 0. |
| Byte CRLF và SHA | P1 | **VERIFIED** ở phép chẩn đoán | Index cô lập kiểm byte của cùng HEAD, gồm cả hai mode. Điều kiện chấp nhận test checkout gốc vẫn mở. |
| FIFO | P1 | **IMPLEMENTED · TESTED · PARTIAL**, ngưỡng CPU **FAIL** | Kiểm trên cùng M0 và bốn AVI. Luồng chậm nhất tốt nhất của FIFO đạt 0,962 FPS, dưới ngưỡng 5 FPS/luồng. |
| GPU native | P1 | Probe **TESTED**, inference **BLOCKED · NOT_RUN** | Cần CUDA EP dùng được cho ORT hoặc thiết bị GPU được plugin OpenVINO nhận diện. |
| OpenSSH | P0 | Collection **TESTED**; thực thi ký **BLOCKED · NOT_RUN** | Cần quyền QA chạy fixture ký trên host cô lập. |
| Hồi quy | P1 | Kết quả theo từng nhóm ở mục 6 | Full suite đòi host đủ điều kiện và exit 0. |
| Nghiệm thu tổng thể | P0 | **BLOCKED** | Các bằng chứng kỹ thuật dưới đây chưa giải quyết thẩm định GT, exposure, tính độc lập dataset hay quyền phê duyệt Gate. |

## 2. CRLF và quyền signal pipe

Test gốc clone local bằng `git clone --shared --no-checkout`, checkout các tệp pin từ HEAD theo `core.autocrlf=false/true`, rồi kiểm **35 cặp CRLF** và SHA256 `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3`. Test gốc mới tái hiện **hai subtest FAIL, exit 1**. Mỗi clone chẩn đoán exit **128** trước khi tới checkout. Lượt trước báo lỗi tạo signal pipe. Lượt này cả hai clone và một lệnh độc lập `sh.exe -c "exit 0"` đều báo `CreateFileMapping … Win32 error 5` khi MSYS khởi tạo, với exit **256** cho shell trực tiếp. Bằng chứng khoanh vùng lỗi quyền IPC của môi trường chạy Git/MSYS, trước mọi assertion CRLF. [Test gốc](../../../tests/test_fix4_evidence_gates.py#L24) · [Shell độc lập và stderr](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/host_capabilities.json) · [Test gốc chạy lại](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/crlf_original.stdout.log)

Phép chẩn đoán dùng repo mới dưới run evidence, đọc Git objects qua alternates và materialize đúng snapshot HEAD bằng `read-tree` + `checkout-index`. Cả hai mode đều exit **0**, cho **35 CRLF và đúng SHA**. Đây là kiểm tra độc lập cho byte/attribute. Test gốc và tiêu chí được giữ nguyên. [Mode false, lệnh và stdout/stderr từng bước](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/crlf_false.json) · [Mode true](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/crlf_true.json)

## 3. FIFO và contention

Production chia sẻ một detector giữa nhiều camera. Detector giữ shared lock trong `predict` và nhả qua `finally`; mỗi worker giữ tracker, feature extractor và temporal verifier riêng. Capture production dùng mailbox khung hình mới nhất. Benchmark này giữ pipeline tệp tuần tự và cùng mã prototype lần trước, vì vậy số đo queue/drop chỉ áp dụng cho bốn AVI. [Detector](../../../src/detector.py#L154) · [Camera worker](../../../src/camera_manager.py#L584)

Cả hai chuỗi ABBA và BAAB dùng Ryzen 5 7535HS, M0 SHA `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, cùng bốn AVI pin SHA, CPU FP32, B1, 640, 4 Torch threads, một OpenCV/FFmpeg thread mỗi luồng, warm-up 12 frame/luồng và cửa sổ ≥12 giây. Confidence 0,35 và IoU NMS 0,70. Control dùng shared forward lock. FIFO giới hạn queue và giữ tối đa một request đang chờ hoặc chạy mỗi camera. [Lệnh ABBA](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/lock_fifo.command.txt) · [Lệnh BAAB](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/lock_fifo_reverse.command.txt)

Cả hai chuỗi exit 0. p50/p95 trong bảng là trung bình percentile của bốn luồng. Queue depth là giá trị lớn nhất quan sát ngay sau enqueue, không áp dụng cho control shared lock. CPU/RAM là snapshot hệ thống cuối lượt.

| Lượt | Mode | FPS từng luồng | Chậm nhất / tổng FPS | End-to-end p50 / p95 ms | Lock hoặc queue wait p50 / p95 ms | Queue / drop | CPU / RAM % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ABBA 1 | Lock | 1,000 / 0,941 / 0,960 / 0,979 | 0,941 / 3,879 | 1.051 / 1.190 | 768 / 873 | — / 0 | 89,8 / 94,5 |
| ABBA 2 | FIFO | 0,979 / 0,962 / 0,999 / 1,024 | 0,962 / 3,964 | 986 / 1.308 | 716 / 967 | 3 / 0 | 94,2 / 94,7 |
| ABBA 3 | FIFO | 1,002 / 0,959 / 0,981 / 1,019 | 0,959 / 3,961 | 1.018 / 1.205 | 745 / 886 | 3 / 0 | 93,9 / 94,6 |
| ABBA 4 | Lock | 0,913 / 0,928 / 0,949 / 1,053 | 0,913 / 3,843 | 1.013 / 1.364 | 728 / 1.041 | — / 0 | 94,7 / 94,5 |
| BAAB 1 | FIFO | 0,625 / 0,643 / 0,682 / 0,663 | 0,625 / 2,612 | 1.477 / 2.129 | 1.075 / 1.583 | 3 / 0 | 96,3 / 93,8 |
| BAAB 2 | Lock | 0,951 / 1,001 / 0,981 / 0,975 | 0,951 / 3,908 | 1.011 / 1.295 | 734 / 947 | — / 0 | 94,5 / 94,2 |
| BAAB 3 | Lock | 0,971 / 1,005 / 0,995 / 0,947 | 0,947 / 3,919 | 1.032 / 1.177 | 763 / 870 | — / 0 | 95,0 / 94,3 |
| BAAB 4 | FIFO | 0,722 / 0,752 / 0,699 / 0,732 | 0,699 / 2,905 | 1.411 / 1.811 | 1.025 / 1.349 | 4 / 0 | 96,9 / 94,1 |

Median FPS **tổng** của lượt mới là **3,894 lock và 3,433 FIFO**, giảm khoảng **11,8%** với FIFO. Baseline đã pin trước đó cho **2,970 lock và 3,638 FIFO**. Kết quả thay đổi giữa các lượt, với tải hệ thống được ghi trong bảng. Thời gian chờ p50 là 728–768 ms cho lock và 716–1.075 ms cho FIFO. FIFO còn phải chờ model nối tiếp, nên chưa có lợi ích FPS tái lập và chưa đủ căn cứ thay scheduler production. Luồng chậm nhất của FIFO trong các lượt mới nằm trong **0,625–0,962 FPS**. Runner đối soát mỗi frame xử lý với một request, báo 0 drop file. Per-stream CSV có p50/p95 riêng, lock hold, forward, CPU process và RSS. [Raw ABBA](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/lock_fifo.jsonl) · [Raw BAAB](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/lock_fifo_reverse.jsonl) · [Per-stream CSV](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/per_stream_benchmark.csv) · [Kiểm cấu hình và SHA upstream](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/benchmark_summary.json)

Replay 4 frame liên tiếp trên mỗi nguồn xác minh **16/16** input, raw output và NMS giống hệt giữa hai scheduler, với tổng 11 detection. Phép so sánh exit **0**. Trước khi cân nhắc triển khai, cần đo lại trên host tách tải, giữ một chủ sở hữu model, một tracker/temporal state cho mỗi camera và kiểm FIFO, backpressure, vòng đời job khi reconnect. [Lệnh replay](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/scheduler_witness.command.txt) · [Kết quả](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/scheduler_witness.json)

## 4. GPU native

Driver **617.42** nhận RTX 4050 Laptop, **6.141 MiB**, compute capability **8.9**. Torch **2.5.1+cu121** nhận thiết bị CUDA, chứng minh driver và thiết bị khả dụng cho cấu hình Torch này. ORT **1.20.1** trong runtime pin chỉ có `AzureExecutionProvider` và `CPUExecutionProvider`. Không tìm thấy DLL CUDA EP trong hai cây runtime kiểm tra. OpenVINO **2024.6.0** có DLL Intel GPU plugin nhưng chỉ liệt kê **CPU**. Cả hai probe native exit **3** trước inference. [Probe host](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/host_capabilities.json) · [ORT](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/ort_gpu/native_profile.jsonl) · [OpenVINO](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/openvino_gpu/native_profile.jsonl)

Điều kiện đóng là ORT có CUDA EP cùng DLL CUDA/cuDNN phù hợp với build và log inference thực tế trên GPU. Cần cấu hình runtime cô lập để probe import bản GPU thay đúng path vendor CPU đang được ưu tiên. Với OpenVINO, cần thiết bị và driver tương thích với plugin, danh sách phải hiện GPU và receipt phải xác nhận execution GPU. Chưa có số FPS GPU native để đối chiếu ngưỡng 15 FPS/luồng.

## 5. OpenSSH

Các ca phụ thuộc `signed(tmp_path)` tạo key Ed25519 tạm và chạy `ssh-keygen -Y sign` / `-Y verify`. Host QA cần được cấp quyền rõ ràng cho fixture, subprocess/temp file hoạt động và hỗ trợ symlink cho ca tương ứng. Trust policy thật thuộc Research owner, với hai public key Ed25519 riêng cho data owner và research coordinator, SHA policy được pin độc lập và chữ ký detached do đúng signer cấp. [Fixture](../../../tests/test_week6_cohort.py#L20) · [Verifier](../../../src/week6_cohort.py#L84)

**20 ca collected, exit 0 cho collection.** Fixture ký **NOT_RUN** vì chưa có quyền và host cô lập được duyệt. [Lệnh và exit](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/ssh_collect.receipt.json) · [Danh sách node ID](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/ssh_collect.stdout.log)

Lệnh chuẩn bị cho host đã được cấp phép, chạy từ root của checkout cô lập:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -ra -v --tb=short -p no:cacheprovider tests/test_week6_cohort.py
```

## 6. Hồi quy và bàn giao

| Nhóm | Kết quả | Lệnh và bằng chứng |
| --- | --- | --- |
| Test CRLF gốc | **FAIL**, hai subtest mode lỗi, exit 1. | [Lệnh/exit](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/crlf_original.receipt.json) · [Stdout](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/crlf_original.stdout.log) · [Stderr](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/crlf_original.stderr.log) |
| CRLF và scientific guard | **FAIL**, 19 passed, 2 subtest fail, 8 subtests passed, 0 skipped. Exit 1. | [Lệnh/exit](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/guard_regression.receipt.json) · [Stdout](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/guard_regression.stdout.log) · [Stderr](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/guard_regression.stderr.log) |
| Camera/tracker nhóm đầu | **FAIL**, 31 passed, 1 failed, 0 skipped. Exit 1. Ca chuyển 9→4 camera timeout khi dừng worker. | [Lệnh/exit](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_integration.receipt.json) · [Stdout](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_integration.stdout.log) · [Stderr](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_integration.stderr.log) |
| Retry riêng ca 9→4 | **PASS** phạm vi retry, 1 passed, exit 0. Kết quả FAIL nhóm đầu vẫn còn trong hồ sơ. | [Lệnh](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_9_to_4_retry.command.txt) · [Exit](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_9_to_4_retry.exit.txt) · [Stdout](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_9_to_4_retry.stdout.log) |
| Retry cùng nhóm với quan sát shutdown | **PASS** phạm vi retry, 32 passed, 0 skipped, exit 0. | [Lệnh](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_integration_trace.command.txt) · [Exit](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_integration_trace.exit.txt) · [Stdout](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_integration_trace.stdout.log) · [Stderr](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/camera_integration_trace.stderr.log) |
| OpenSSH | Collection **PASS**, 20 collected, exit 0. Fixture ký **NOT_RUN**. | [Receipt](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/ssh_collect.receipt.json) |
| Full suite | **NOT_RUN** trong phiên. Host chưa đủ điều kiện CRLF, FFmpeg/ffprobe và OpenSSH. | [Probe PATH và host](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/host_capabilities.json) |

**Lifecycle camera 9→4 — P1, PARTIAL.** Failure đầu đi qua `set_active_camera_selection` → `CameraStreamWorker._stop`, phát sinh `Camera shutdown timed out; retained thread handles for safe retry`. Code hiện hành đợi thread capture tối đa 3 giây và inference tối đa 5 giây, rồi ném lỗi nếu còn thread thật đang sống. Tác động là chuyển topology không hoàn tất trong lượt đó. Observer chỉ ghi stack và ném lại chính exception nếu xuất hiện. Retry nhóm đã đạt nên chưa có stack tại failure để phân biệt capture với inference lock. Test, timeout và mã sản phẩm được giữ nguyên. QA cần kiểm lại chuyển 9→4 trên host tải đại diện và thu stack ngay khi timeout tái hiện. [Shutdown](../../../src/camera_manager.py#L459) · [Đổi topology](../../../src/camera_manager.py#L1191) · [Observer](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/trace_shutdown_regression.py)

### Việc cần trước khi nghiệm thu

- **QA:** chạy nguyên ca CRLF trên host hỗ trợ IPC MSYS, cấp FFmpeg/ffprobe qua PATH và quyền chạy fixture OpenSSH cô lập. Chạy full suite sau khi đủ điều kiện, giữ log và exit code.
- **MLOps:** cấp CUDA EP hoặc môi trường OpenVINO GPU tương thích để chứng minh thiết bị thật thực thi. Đo scheduler trên host tách tải và ghi coverage/drops trước khi cân nhắc đổi production.
- **Research owner và reviewers:** hoàn tất positive consensus, negative verification và **18.000 giây exposure có inference coverage**. Truy nguồn 26 SHA D-Fire lệch, xác nhận split independence và phê duyệt Trust Policy/Gate. Phase 3 và scientific ablation **NOT_RUN**.

### Bằng chứng cuối phiên

[Snapshot Git và SHA sau khi chạy](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/provenance_after.json) xác nhận HEAD, nhánh, index và tập thay đổi staged/unstaged giữ nguyên. Có **39 paths** staged từ trước. Working tree có thêm report này. Gate receipt, GT, split và các input bảo vệ cùng SHA trước/sau. [Manifest SHA256 của run mới](../../../runs/week6_blocker_closure_report/closure_20261203_ebf22804/artifact_sha256.tsv) gồm lệnh, exit codes, stdout/stderr, raw benchmark, environment và báo cáo.
