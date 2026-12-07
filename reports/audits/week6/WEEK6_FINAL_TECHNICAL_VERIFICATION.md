# FireWatch · Xác minh kỹ thuật cuối Tuần 6

**03/12/2026, UTC+7 · Nghiệm thu Tuần 6 vẫn BLOCKED.** Ca named-pipe đã sửa ở test harness và chạy đạt với hai tiến trình thật. ONNX Runtime CPU đạt **2,29–2,58 FPS/luồng**, OpenVINO CPU đạt **2,94–3,30 FPS/luồng** trên bốn AVI. Cả hai dưới ngưỡng 5 FPS/luồng ở lần đo hiện hành. GPU native thiếu provider/device phù hợp. [Run xác minh](../../../runs/week6_final_technical/verify_20261203_ebf22804/export_and_gate_evidence.json)

## 1. Phạm vi và hiện trạng Git

Workspace `D:\DACN_NCKH`, nhánh `fix-4`, HEAD `ebf228043e1b7049821c0fbbd5acc35f032df123`, ahead 7/behind 1 theo cache `origin/fix-4`. Các sửa runner ablation, event metrics và test tương ứng, cùng hồ sơ blocker closure, đã có trước lượt xác minh này. Lượt này thêm test harness đa tiến trình portable, profiler lock/threads cho benchmark PyTorch, runner benchmark native và evidence dưới `runs/week6_final_technical/verify_20261203_ebf22804`.

Đã kiểm `git diff --check` exit 0 và parse Python cho cả ba file thay đổi. Patch tracked chỉ gồm test Studio và PyTorch profiler của lượt này. [Patch](../../../runs/week6_final_technical/verify_20261203_ebf22804/technical_diff.patch) · [Kiểm syntax](../../../runs/week6_final_technical/verify_20261203_ebf22804/source_parse.log)

| Hạng mục | Trạng thái hiện hành |
| --- | --- |
| Named-pipe fixture | **IMPLEMENTED · TESTED · VERIFIED** trên Windows hiện hành. CAS của SQLite giữ một winner và một conflict. |
| Export, hash, dạng tensor, parity lưu sẵn | **VERIFIED**. Điểm parity trong bảng dùng 96 frame có sẵn được tính lại từ raw. |
| ONNX/OpenVINO CPU | **TESTED · VERIFIED** về phép đo benchmark; ngưỡng 5 FPS/luồng chưa đạt. |
| ONNX/OpenVINO GPU | **BLOCKED · NOT_RUN**. Không có CUDAExecutionProvider cho ORT và OpenVINO chỉ báo CPU. |
| OpenSSH cohort | **BLOCKED · NOT_RUN** ở bước thực thi chữ ký. |
| Phase 3, scientific ablation, khóa OP | **NOT_RUN**. |

## 2. Windows named pipe và concurrent draft

Trước sửa, test chính xác `tests/test_gt_studio_annotations.py::TestStudioAnnotations::test_two_actual_processes_cannot_overwrite_each_other` tái hiện **exit 1**, `PermissionError [WinError 5]`. Stack đi qua `multiprocessing.Queue()` → `connection.Pipe(duplex=False)` → `_winapi.CreateFile`. Lỗi xảy ra trong tiến trình pytest khi dựng IPC, trước khi gọi `Process.start()`. Phân loại là quyền named pipe của host đối với test harness. Code sản phẩm chịu trách nhiệm xử lý xung đột là `ReviewRepository.save`, dùng `UPDATE … WHERE id=? AND user_id=? AND revision=? AND status='DRAFT'`, kiểm row count và ghi audit trong cùng giao dịch. [Log trước sửa](../../../runs/week6_final_technical/verify_20261203_ebf22804/named_pipe_before.log) · [CAS thật](../../../ground_truth_studio/review_repository.py#L228)

Đã thay IPC trong test bằng hai subprocess Python và barrier `ready/start` qua file trong private temp directory của fixture. Hai worker đọc cùng revision, đợi parent thả barrier và gọi repository thật lên cùng SQLite. Test giữ điều kiện có đúng một `saved`, một `conflict`, hai exit 0; thêm kiểm revision cuối bằng 1 và payload thuộc worker thắng. Worker chết hoặc không tới barrier làm test fail rõ ràng. Không đổi ACL, logic xác thực, mã sản phẩm hay tiêu chí chấp nhận. Portable theo cơ chế subprocess và filesystem; bằng chứng thực thi hiện hành là Windows. [Test sửa](../../../tests/test_gt_studio_annotations.py) · [Log sau sửa, exit 0](../../../runs/week6_final_technical/verify_20261203_ebf22804/named_pipe_after.log)

```powershell
.\.venv\Scripts\python.exe -B -m pytest -q --tb=short -p no:cacheprovider tests/test_gt_studio_annotations.py::TestStudioAnnotations::test_two_actual_processes_cannot_overwrite_each_other
```

## 3. Export, parity và benchmark thật

Checkpoint M0 trực tiếp khớp SHA256 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`. Chín tệp export B1/B2/B4 đang có khớp các manifest; B4 ONNX qua checker, opset 17. ONNX và IR B4 được đọc trực tiếp, cùng FP32 input `[4,3,640,640]` và output `[4,6,8400]`. Letterbox 640 vuông, BGR→RGB/NCHW và chia 255; class `0=SMOKE`, `1=FIRE`; confidence 0,35, NMS class-aware IoU 0,70, `max_det=25`. [Export manifest](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/model_exports.json) · [B1/B2](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/batch_exports.json) · [Runtime](../../../scripts/week6/benchmark_exported_runtime.py)

Đã tính lại parity từ raw của lần export có sẵn. Mỗi cấu hình ORT B4, OpenVINO B4 và OpenVINO B1/4 requests có **96/96** cặp stream/frame và **61/61** detection khớp. Điều kiện báo cáo gồm IoU ≥0,98, confidence delta ≤0,01 và giới hạn raw coordinate/score 0,1/0,0001. Max delta B4 ORT 0,005257 / 3,76e−6; B4 OpenVINO 0,005264 / 5,72e−6. Phiên này kiểm lại các byte, shape và các hàng parity lưu sẵn. [Raw parity](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/cross_backend_parity.jsonl) · [Đối chiếu lại](../../../runs/week6_final_technical/verify_20261203_ebf22804/export_and_gate_evidence.json)

**Môi trường đo:** Ryzen 5 7535HS, 6C/12T, RAM 15,31 GiB, Windows build 26300, Python 3.10.11, PyTorch 2.5.1+cu121 dùng hỗ trợ NMS, OpenCV 5.0.0, ONNX 1.17.0, ORT 1.20.1, OpenVINO 2024.6.0. Hai CPU backend chạy B4 FP32 với 8 runtime threads. Mỗi round đọc tuần tự một frame mỗi AVI, kiểm chỉ số frame liên tiếp. 12 warm-up, model-only input prepacked đo ≥3 giây; end-to-end 2 lượt ≥12 giây. RSS, CPU và RAM là snapshot cuối lượt. Latency end-to-end trong bảng lấy trung bình percentile của bốn luồng; raw có từng luồng.

| Backend, lượt | FPS tổng | FPS từng luồng | p50 / p95 ms | CPU system / RAM system / RSS |
| --- | ---: | --- | --- | --- |
| ORT CPU model-only | 11,31 | Batch 4 prepacked | 356,4 / 379,4 | 94,7% / 88,1% / 852 MiB |
| ORT CPU end-to-end 1 | 9,17 | 2,294 ×4 | 420,6 / 523,8 | 91,0% / 88,3% / 855 MiB |
| ORT CPU end-to-end 2 | 10,32 | 2,581 ×4 | 355,9 / 482,0 | 88,7% / 88,2% / 855 MiB |
| OpenVINO CPU model-only | 13,31 | Batch 4 prepacked | 272,5 / 425,2 | 90,1% / 86,2% / 717 MiB |
| OpenVINO CPU end-to-end 1 | 11,77 | 2,942 ×4 | 294,2 / 492,6 | 84,0% / 86,3% / 720 MiB |
| OpenVINO CPU end-to-end 2 | 13,22 | 3,304 ×4 | 274,8 / 380,2 | 81,3% / 86,8% / 720 MiB |
| ORT GPU | **BLOCKED** | — | — | CPU/Azure providers hiện có, thiếu CUDA. |
| OpenVINO GPU | **BLOCKED** | — | — | `Core.available_devices=["CPU"]`. |

Application backlog 0, in-flight tối đa 4, skip frame 0 trên tất cả lượt file native. Batch wait p50 là 7,15–7,98 ms (ORT) và 6,16–6,83 ms (OpenVINO); forward p50 337,86–400,03 ms và 256,81–277,12 ms. Network queue/drop nằm ngoài phạm vi đo. Cả hai GPU probe exit 3 trước khi chạy model. `nvidia-smi` xác nhận RTX 4050 Laptop, driver 617.42, 6.141 MiB. ORT không nạp CUDA provider; OpenVINO có DLL Intel GPU plugin trong gói cục bộ nhưng không liệt kê GPU tương thích. Native CPU dùng provider/target CPU được chỉ định; các số trên là inference thật trong run, không lấy từ ABI smoke. [ORT CPU raw](../../../runs/week6_final_technical/verify_20261203_ebf22804/ort_cpu/native_profile.jsonl) · [OpenVINO CPU raw](../../../runs/week6_final_technical/verify_20261203_ebf22804/openvino_cpu/native_profile.jsonl) · [ORT GPU probe](../../../runs/week6_final_technical/verify_20261203_ebf22804/ort_gpu/native_profile.jsonl) · [OpenVINO GPU probe](../../../runs/week6_final_technical/verify_20261203_ebf22804/openvino_gpu/native_profile.jsonl)

```powershell
$run = 'runs/week6_final_technical/verify_20261203_ebf22804'
foreach ($pair in @('ort_cpu','openvino_cpu','ort_gpu','openvino_gpu')) {
    $backend, $device = $pair.Split('_')
    .\.venv\Scripts\python.exe -B -m scripts.week6.benchmark_exported_runtime --backend $backend --device $device --threads 8 --seconds 12 --model-seconds 3 --repeats 2 --warmup 12 --output "$run/$pair"
}
```

`--output` yêu cầu đường dẫn mới để bảo toàn hồ sơ đã ghi; dùng một `$run` mới khi tái chạy. Command và exit từng case được lưu cạnh log. 

## 4. CPU bottleneck và phạm vi UI

Runner PyTorch control giữ B1 FP32, cùng M0 và bốn AVI, input 640, warm-up 12 mỗi nguồn, 2 lượt 12 giây, FFmpeg và OpenCV 1 thread. Đã đo trực tiếp thời gian chờ lock forward, thay vì lấy phần dư từ tổng latency. Candidate chỉ chỉnh intra-op Torch thread count từ 4 xuống 2. Sampling và xử lý mỗi frame giống nhau; không đổi production defaults. [Profiler](../../../scripts/benchmark_week6_runtime.py)

| PyTorch CPU | Model-only FPS tổng, 2 lượt | File FPS tổng, 2 lượt | File FPS luồng chậm nhất | File p50 / p95 ms, 2 lượt |
| --- | --- | --- | --- | --- |
| 4 Torch threads, control | 4,524 / 5,802 | 5,925 / 4,783 | 1,452 / 1,159 | 684,1 / 760,3 · 729,6 / 1.365,8 |
| 2 Torch threads, candidate | 4,508 / 4,321 | 4,973 / 4,671 | 1,214 / 1,143 | 821,4 / 870,4 · 820,8 / 1.066,2 |

**Bottleneck đã đo là contention tại shared model forward lock.** Control 4 threads có p50 chờ lock **497,6–532,3 ms**, forward **170,1–181,2 ms**, acquisition/decode **1,0–1,1 ms**, preprocess **6,8–7,2 ms**, NMS/postprocess **2,7–2,9 ms**. Candidate 2 threads có p50 chờ lock **601,7–603,7 ms** và forward **204,5–209,1 ms**. CPU system snapshot giảm từ 95,3–97,1% xuống 73,0–79,9%, nhưng FPS file trung bình tổng giảm từ **5,354 xuống 4,822** (khoảng 10%). Giữ 4 threads làm control và chưa áp dụng 2 threads để đạt FPS. Luồng đọc đồng bộ không tạo application queue riêng; raw giữ queue backlog null, đo lock wait riêng và ghi drop file 0. [Control raw](../../../runs/week6_final_technical/verify_20261203_ebf22804/pytorch_t4/week6_benchmark_raw_logs.jsonl) · [Candidate raw](../../../runs/week6_final_technical/verify_20261203_ebf22804/pytorch_t2/week6_benchmark_raw_logs.jsonl)

**Serialization/UI đo tách riêng.** Trên 30 frame liên tiếp mỗi AVI sau 12 warm-up, encoder production với display width 420 và JPEG quality 72 mất p50 **0,520–0,685 ms**, p95 **0,726–1,036 ms** cho JPEG/base64, resize p50 **0,005–0,312 ms**. Headless Streamlit AppTest chạy đúng các hàm render bốn tile với ảnh đã encode cho p50/p95 **6,88/7,93 ms** trong hàm, **32,04/46,19 ms** mỗi full AppTest rerun sau warm-up. Đo này không tính browser paint, WebSocket, camera live và vòng đời app production. Các chi phí đo được nhỏ hơn chờ lock và không nằm trong FPS file pipeline. [Probe UI](../../../runs/week6_final_technical/verify_20261203_ebf22804/profile_ui_encoding.py) · [Raw UI](../../../runs/week6_final_technical/verify_20261203_ebf22804/ui_profile.json)

```powershell
foreach ($threads in @(4,2)) {
    .\.venv\Scripts\python.exe -B scripts/benchmark_week6_runtime.py --output "$run/pytorch_t$threads" --seconds 12 --repeats 2 --warmup 12 --devices cpu --streams 4 --torch-threads $threads
}
$env:PYTHONPATH = '.'
.\.venv\Scripts\python.exe -B "$run/profile_ui_encoding.py" "$run/ui_profile.json"
```

Tạo trước thư mục output PyTorch mới cho mỗi case. PyTorch control, candidate và UI đều exit 0. [Lệnh control](../../../runs/week6_final_technical/verify_20261203_ebf22804/pytorch_t4.command.txt) · [Lệnh candidate](../../../runs/week6_final_technical/verify_20261203_ebf22804/pytorch_t2.command.txt) · [Lệnh UI](../../../runs/week6_final_technical/verify_20261203_ebf22804/ui.command.txt)

## 5. OpenSSH cohort signature

**BLOCKED / NOT_RUN.** Inspect fixture cho thấy 20 ca đều phụ thuộc `signed(tmp_path)`, cần OpenSSH Ed25519 và các lệnh `ssh-keygen -Y sign` / `-Y verify` trên một host được phép chạy fixture cô lập. `ssh-keygen` hiện diện trong Windows OpenSSH và help có cả hai subcommand. Audit trước ghi 255 tại lúc tạo key fixture; phiên này chỉ kiểm help và collection (**20 collected, exit 0**). Bộ ca bao gồm SHA/phạm vi bị đổi, duplicate signature, role sai, timestamp/PTS, overlap và đường dẫn ngoài root. [Capability probe](../../../runs/week6_final_technical/verify_20261203_ebf22804/ssh_capability.json) · [Lệnh collect](../../../runs/week6_final_technical/verify_20261203_ebf22804/signature_collect.receipt.json) · [Tên ca](../../../runs/week6_final_technical/verify_20261203_ebf22804/signature_collect.log) · [Verifier](../../../src/week6_cohort.py)

Research owner cần cấp quyền rõ ràng để QA chạy fixture Ed25519 tạm trên host riêng có subprocess và temp directory hoạt động. Với nghiên cứu thật, cần hai public key Ed25519 khác nhau được bổ nhiệm cho `cohort-data-owner` và `cohort-research-coordinator`, SHA của `allowed_signers` pin qua kênh độc lập, manifest và approval pin byte, hai chữ ký detached của chính các signer trên cùng approval với namespace `firewatch-week6-negative-cohort-v1`. Private keys được giữ bởi signer. Cần registry split, quyền nguồn, PTS decode và hồ sơ review thật trước khi verifier tính exposure. [Authority matrix](TRUST_POLICY_V1_AUTHORITY_MATRIX.md)

## 6. Hồi quy và artifact

| Phạm vi | Kết quả | Exit và bằng chứng |
| --- | --- | --- |
| Ca named-pipe chính xác | Trước sửa 1 failed; sau sửa 1 passed | 1 → 0. [Trước](../../../runs/week6_final_technical/verify_20261203_ebf22804/named_pipe_before.log) · [Sau](../../../runs/week6_final_technical/verify_20261203_ebf22804/named_pipe_after.log) |
| Studio tập trung | **20 passed**, gồm concurrency thật, independence và integrity | 0. [Lệnh và receipt](../../../runs/week6_final_technical/verify_20261203_ebf22804/studio_focused.receipt.json) · [Log](../../../runs/week6_final_technical/verify_20261203_ebf22804/studio_focused.log) |
| Tích hợp Studio/camera | **39 passed, 1 skipped**, ca VFR cần FFmpeg/ffprobe | 0. [Lệnh và receipt](../../../runs/week6_final_technical/verify_20261203_ebf22804/studio_camera_integration.receipt.json) · [Log](../../../runs/week6_final_technical/verify_20261203_ebf22804/studio_camera_integration.log) |
| Cohort OpenSSH | **20 collected, 20 NOT_RUN** | 0 chỉ cho collection. [Receipt](../../../runs/week6_final_technical/verify_20261203_ebf22804/signature_collect.receipt.json) |
| Hồi quy rộng ngoài cohort chữ ký | **620 passed, 2 failed subtests, 10 skipped, 78 subtests passed**. Ca concurrent draft thật đạt trong lượt này. | **1**, hoàn tất trong 299,80 s theo pytest. [Lệnh và receipt](../../../runs/week6_final_technical/verify_20261203_ebf22804/full_available.receipt.json) · [Log](../../../runs/week6_final_technical/verify_20261203_ebf22804/full_available.log) |

Hai lỗi thuộc cùng test `TestFix4EvidenceGates::test_clean_checkout_preserves_crlf_in_both_git_modes`, với `core_autocrlf=false` và `true`. Tái hiện riêng đúng bước clone local vào thư mục tạm mới, **git exit 128**, Git for Windows MSYS `sh.exe` lỗi tạo signal pipe, **Win32 error 5**. Cả hai subtest dừng trước bước kiểm byte CRLF của checkout. Cần host cho phép signal pipe để chạy tiêu chí này. [Lệnh và stderr Git clone](../../../runs/week6_final_technical/verify_20261203_ebf22804/git_clone_probe.json)

Toàn bộ 10 skip thuộc các ca cần FFmpeg/ffprobe qua PATH: một ca VFR ở `test_gt_studio_video.py`; bốn ca ở `test_preannotation_studio.py`; một ca packet PTS/DTS ở `test_video_audit_and_consistency.py`; bốn ca actual decode/corrupt/resume ở `test_video_audit_v2.py`. Tên từng ca và nguyên nhân nằm trong log verbose và pytest short summary. [Tất cả skip và fail](../../../runs/week6_final_technical/verify_20261203_ebf22804/full_available.log)

**Full regression acceptance BLOCKED** vì lỗi fixture Git, codec skips và OpenSSH chưa thực thi. Lệnh của lượt khả dụng là:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -ra --tb=short -p no:cacheprovider -v tests/ --ignore=tests/test_week6_cohort.py
```

Đã chạy nhóm thực sự liên quan thay vì tái chạy riêng cả bộ 129 test của phiên trước.

[Manifest SHA256 các artifact của phiên](../../../runs/week6_final_technical/verify_20261203_ebf22804/artifact_sha256.tsv) ghi hash raw benchmark, log, exit receipt, phép kiểm Gate, test diff và báo cáo này. SHA của checkpoint, từng export và các AVI nằm trong metadata JSONL; SHA GT/Gate/split/handoff/protocol nằm trong hồ sơ đối chiếu Gate.

## 7. Blocker còn lại và nghiệm thu

1. **P0 · User và reviewer** bàn giao POS gốc, đối chiếu các mốc vượt duration và hoàn thành 5/5 consensus. Hoàn tất review video âm và ≥18.000 giây exposure có inference coverage đã xác minh. [Hồ sơ review](WEEK6_BLOCKER_CLOSURE_EXECUTION_REPORT.md)
2. **P0 · Data owner/Research owner** truy nguồn 26 D-Fire mismatch, xử lý evidence exact/near/source/scene và chốt split independence; phê duyệt Trust Policy, quyền ký và evaluator chính thức. [D-Fire ledger](blocker_closure_evidence_20261203/dfire_handoff_sha_reconciliation.csv) · [Trust Policy](TRUST_POLICY_V1_DESIGN.md)
3. **P1 · Môi trường đo và QA** cấp native GPU provider phù hợp và host CPU có thể chạy benchmark tách tải. So sánh mô hình/CPU theo cùng protocol và chỉ chốt ≥5/≥15 FPS/luồng bằng số đo hợp lệ. Bằng chứng hiện hành xác nhận hai native CPU backend dưới 5. Cần host được phép thực thi SSH integration, Git for Windows signal pipe và đủ FFmpeg/ffprobe cho các fixture có yêu cầu.
4. **P0 · Chủ nhiệm** đối chiếu ≥4 detector và tiêu chí MT2–MT4/MT5, rồi duyệt Gate theo phạm vi khoa học. Kiểm lại Gate trong bộ nhớ đạt technical provenance `VALID`, kết luận vẫn `BLOCKED`, `phase_3_eligible=false`, **0/5**, **0/13**, **0/18.000 giây**. So SHA trước/sau cho receipt và toàn bộ input kiểm Gate khớp. OP `PROVISIONAL / UNLOCKED`. Phase 3 và ablation khoa học giữ **NOT_RUN**. [Gate recheck](../../../runs/week6_final_technical/verify_20261203_ebf22804/gate_recheck.json) · [SHA bảo vệ](../../../runs/week6_final_technical/verify_20261203_ebf22804/export_and_gate_evidence.json)
