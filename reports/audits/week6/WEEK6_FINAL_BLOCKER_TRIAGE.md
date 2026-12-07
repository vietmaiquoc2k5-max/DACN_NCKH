# FireWatch · Triage blocker cuối Tuần 6

**03/12/2026, UTC+7 · Nghiệm thu BLOCKED.** Workspace `D:\DACN_NCKH`, nhánh `fix-4`, HEAD `ebf228043e1b7049821c0fbbd5acc35f032df123`. Đã kiểm trực tiếp **77/77** artifact của báo cáo nguồn, gồm báo cáo, raw benchmark, lệnh, log và exit codes. Bắt đầu với 39 paths staged từ trước và một báo cáo QA untracked. Snapshot Git lưu SHA của staged diff và các input bảo vệ. Gate receipt ghi `phase_3_eligible=false`, **0/5 positive consensus**, **0/13 negative verified** và **0/18.000 giây exposure hợp lệ**. [Snapshot và kết quả SHA trước khi chạy](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/provenance_before.json)

## 1. Timeout chuyển 9→4 camera

**Root cause VERIFIED trên ca tái hiện thực tế.** Observer gọi nguyên test nhóm trên host hiện hành, ghi camera, stack của reader/infer thread, chủ khóa, số waiter và snapshot tài nguyên. Khi chuyển từ 9 xuống 4, CAM-05 nhận stop event và reader đã thoát, nhưng `_stop` hết hạn sau **5,110 giây** vì infer thread còn sống trong `SharedFireSmokeDetector.detect_frame()` → `infer_lock.acquire()`. CAM-05 đã chờ **5,328 giây**, CAM-04 giữ khóa **625 ms**, tổng số waiter của detector là **8**, gồm cả camera đang dừng và camera còn hoạt động. CAM-05 đã đọc 1 frame và đã đưa frame 1 vào đường inference. CPU hệ thống **92,3%**, RAM hệ thống **96,5%**, RSS tiến trình khoảng **1.452 MiB** ở snapshot lỗi. `mailbox_event=true` là tín hiệu của mailbox latest-frame. `waiter_count=8` đo số caller đang chờ khóa, không phải số phần tử trong FIFO production. Capture thread đã thoát tại thời điểm timeout này. [Witness 9→4](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/camera_9_to_4_root_witness.json) · [Trace toàn lượt](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lifecycle_observed.jsonl)

Observer lần đầu tái hiện `test_04_switch_from_9_to_4_cameras` và timeout trong cleanup. Một test khác dùng thread giả còn làm logger lỗi serialize `MagicMock`. Đó là lỗi của công cụ ghi trace. Hồ sơ gốc được giữ để truy dấu. Observer lần sau chỉ lấy ident và stack từ thread thật. [Lệnh observer](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lifecycle_observed.command.txt) · [Pytest trước sửa](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lifecycle_observed.stdout.log)

**Bản sửa IMPLEMENTED.** Worker camera truyền `stop_event` vào detector. Trong lúc đợi shared lock, detector kiểm stop mỗi tối đa 50 ms và kiểm thêm sau khi lấy được lock, trước khi gọi model. Request đang đợi của camera đã dừng có thể thoát và `finally` trả lock nếu đã lấy. Request của camera còn hoạt động tiếp tục chờ và chạy. Inference đã vào model vẫn hoàn tất theo cơ chế shutdown hiện có. Tracker/temporal state riêng, threshold, giới hạn join và cơ chế giữ handle khi backend thật sự chưa dừng tiếp tục dùng logic hiện hành. [Detector](../../../src/detector.py#L169) · [Camera worker](../../../src/camera_manager.py#L615)

**Trước/sau VERIFIED.** Test kiểm soát giữ shared lock trong khi hai camera cùng chờ. Trước sửa `retired.stop()` timeout, **exit 1**. Sau sửa camera đã dừng thoát khi lock vẫn bị giữ. Khi mở lock, chỉ frame của camera còn hoạt động gọi model, **exit 0**. Lượt integration thật sau sửa **33 passed**, gồm 9→4 và ca bắt buộc giữ handle nếu backend còn sống. Chuyển 9→4 thành công sau **234 ms** trong trace. Hai stop còn thread sống lúc vào observer, CAM-05 và CAM-07, mỗi stop hoàn tất **47 ms**, cả reader và infer thread đều đã thoát. Bốn camera giữ lại là CAM-01 đến CAM-04. Trong hai snapshot đó, CPU hệ thống **78,4%**, RAM **96,9%**. Ca 9→4 và ca giữ handle đều đạt thêm ở lượt chạy không gắn observer, exit 0. [Test hồi quy mới](../../../tests/test_camera_tracker_isolation.py#L54) · [Trước sửa](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/queued_stop_before.stdout.log) · [Sau sửa](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/queued_stop_after.stdout.log) · [Trace sau sửa](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lifecycle_after.jsonl)

## 2. Shared lock và FIFO

Chạy lại ABBA và BAAB với cùng hai runner có SHA đã đối chiếu. Checkpoint M0 `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`, bốn AVI pin SHA, CPU FP32 batch 1, 640, 4 Torch threads, FFmpeg/OpenCV mỗi loại 1 thread, warm-up 12 frame/camera và mỗi lần đo tối thiểu 12 giây. Confidence 0,35, NMS IoU 0,70. Một request chưa xong mỗi camera, không đẩy frame cũ ra khỏi queue. Tất cả tracker và temporal state thuộc từng camera. Lượt đo đánh giá pipeline trên tệp local. [Lệnh ABBA](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lock_fifo.command.txt) · [Lệnh BAAB](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lock_fifo_reverse.command.txt)

Cả hai chuỗi exit 0. Latency và wait là trung bình p50/p95 của bốn camera. Độ sâu FIFO lấy mẫu ngay sau enqueue. CPU/RAM là snapshot hệ thống cuối lượt. CSV lưu đủ percentile và tài nguyên theo luồng, gồm lock hold, model forward, CPU tiến trình và RSS.

| Lượt | Mode | FPS camera 1 / 2 / 3 / 4 | FPS chậm nhất / tổng | E2E p50 / p95 ms | Lock/queue wait p50 / p95 ms | Queue / drop | CPU / RAM % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ABBA 1 | Lock | 0,841 / 0,859 / 0,815 / 0,878 | 0,815 / 3,394 | 1.102 / 1.585 | 806 / 1.176 | — / 0 | 95,3 / 90,5 |
| ABBA 2 | FIFO | 0,899 / 0,917 / 0,959 / 0,936 | 0,899 / 3,710 | 1.098 / 1.262 | 789 / 942 | 3 / 0 | 95,0 / 90,8 |
| ABBA 3 | FIFO | 0,959 / 0,980 / 0,926 / 0,944 | 0,926 / 3,809 | 1.033 / 1.381 | 750 / 1.025 | 3 / 0 | 94,9 / 91,0 |
| ABBA 4 | Lock | 1,037 / 1,080 / 1,059 / 1,010 | 1,010 / 4,186 | 960 / 1.114 | 701 / 831 | — / 0 | 94,9 / 91,6 |
| BAAB 1 | FIFO | 0,971 / 0,953 / 0,910 / 0,935 | 0,910 / 3,769 | 1.097 / 1.197 | 802 / 889 | 3 / 0 | 95,7 / 91,8 |
| BAAB 2 | Lock | 0,872 / 0,853 / 0,809 / 0,829 | 0,809 / 3,363 | 1.185 / 1.512 | 868 / 1.121 | — / 0 | 94,6 / 92,0 |
| BAAB 3 | Lock | 1,076 / 1,059 / 1,038 / 1,017 | 1,017 / 4,190 | 951 / 1.093 | 697 / 825 | — / 0 | 94,7 / 92,0 |
| BAAB 4 | FIFO | 1,009 / 1,026 / 0,985 / 1,045 | 0,985 / 4,065 | 983 / 1.214 | 723 / 905 | 3 / 0 | 94,4 / 92,0 |

Median FPS tổng **3,790 lock / 3,789 FIFO**. Khoảng min–max **3,363–4,190 / 3,710–4,065**, độ lệch chuẩn mẫu **0,468 / 0,157 FPS** và IQR inclusive **0,801 / 0,118 FPS**, với bốn lượt mỗi mode. FIFO ổn định hơn trong lượt này nhưng không tái lập lợi ích throughput. So với báo cáo trước (`3,894 / 3,433`), dấu thay đổi phụ thuộc lượt đo. FIFO có camera chậm nhất **0,899–0,985 FPS**, dưới ngưỡng 5 FPS/luồng. Mỗi frame runner xử lý khớp một request, drop báo 0 trong phạm vi tệp. Replay đối chiếu **16/16 input, raw output và NMS** khớp tuyệt đối, tổng 11 detections, exit 0. Shared lock vẫn là cấu hình production. FIFO giữ trạng thái prototype **IMPLEMENTED · TESTED · PARTIAL**. [Raw ABBA](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lock_fifo.jsonl) · [Raw BAAB](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lock_fifo_reverse.jsonl) · [CSV theo camera](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/per_stream_benchmark.csv) · [Replay](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/scheduler_witness.json)

## 3. GPU native, CRLF và OpenSSH

**GPU BLOCKED · inference NOT_RUN.** Probe driver thấy RTX 4050 Laptop, driver **617.42**, VRAM **6.141 MiB**, capability **8.9**. Probe native trên export pin thấy ORT chỉ công bố Azure/CPU execution providers, OpenVINO chỉ liệt kê CPU. Cả hai exit **3** trước inference. Để đóng ORT cần bản runtime có CUDA EP cùng CUDA/cuDNN tương thích trong môi trường được phép và cấu hình import ưu tiên runtime đó. Để đóng OpenVINO GPU cần thiết bị và plugin/driver được host nhận diện. Cần lưu receipt chạy inference trên GPU thực cho backend tương ứng. Không có thay đổi driver, runtime hay fallback đo GPU trong phiên. [Host probe](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/host_prerequisites.json) · [ORT](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/ort_gpu/native_profile.jsonl) · [OpenVINO](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/openvino_gpu/native_profile.jsonl)

**CRLF TESTED · FAIL trên host hiện tại.** Test gốc vẫn dùng `git clone --shared --no-checkout`, rồi kiểm 35 CRLF cùng SHA256 `8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3` ở hai `core.autocrlf`. Cả hai dừng ở clone exit 128 trước assertion, pytest exit **1**. Probe trực tiếp MSYS shell stderr xác nhận lỗi `CreateFileMapping … Win32 error 5`. Bằng chứng index cô lập kỳ trước đã xác minh byte và SHA, được pin SHA trong provenance hiện tại. QA cần host Git/MSYS được phép tạo IPC và chạy đúng lệnh gốc. [Test gốc](../../../tests/test_fix4_evidence_gates.py#L24) · [Lệnh](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/crlf_original.command.txt) · [Log hiện tại](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/crlf_original.stdout.log) · [Đối chiếu kỳ trước](WEEK6_BLOCKER_CLOSURE_REPORT.md)

**OpenSSH.** Fixture cần host QA cô lập được phép tạo key Ed25519 tạm, `ssh-keygen -Y sign`/`-Y verify`, subprocess/temp files và symlink. Bản trust policy thật, role signer và chữ ký detached phải đến từ chủ thể có thẩm quyền. Lệnh dưới đây dành cho host đã được cấp quyền, tại root checkout:

```powershell
.\.venv\Scripts\python.exe -B -m pytest -ra -v --tb=short -p no:cacheprovider tests/test_week6_cohort.py
```

Collection **PASS** phạm vi thu thập, 20 ca, exit **0**. Fixture ký **BLOCKED · NOT_RUN** do chưa có quyền rõ ràng và host cô lập. [Lệnh thu thập](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/ssh_collect.command.txt) · [20 node IDs](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/ssh_collect.stdout.log)

## 4. Hồi quy và nghiệm thu

| Hạng mục | Trạng thái | Kết quả |
| --- | --- | --- |
| Camera 9→4 | **IMPLEMENTED · TESTED · VERIFIED** | Root cause quan sát trực tiếp. Ca kiểm soát FAIL trước, PASS sau. Ca 9→4 và giữ handle khi backend đang kẹt đều đạt ở lượt plain. |
| Camera observer trước sửa | **FAIL**, exit 1 | 30 passed, 2 failed, 1 error. Ca 9→4 và cleanup thất bại do timeout. Test giữ handle gặp lỗi logger `MagicMock` ở observer đầu. |
| Camera integration | **PASS** phạm vi targeted | Sau sửa 33 passed, 0 fail, 0 skip, exit 0. Lượt plain 2 passed, exit 0. [Lệnh và trace](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lifecycle_after.command.txt) · [Integration log](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lifecycle_after.stdout.log) · [Plain log](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/lifecycle_plain.stdout.log) |
| FIFO và MT5 CPU | **PARTIAL · FAIL ngưỡng FPS** | Prototype giữ đúng output trong witness. Tất cả FPS/luồng dưới 5. |
| GPU native | **BLOCKED · NOT_RUN** | Probes exit 3, chưa có provider/device thực thi yêu cầu. |
| CRLF | **FAIL · BLOCKED** | Hai subtest, lỗi môi trường trước assertion. Test gốc giữ nguyên. |
| OpenSSH | **BLOCKED · NOT_RUN** | 20 collected, chờ quyền thực thi fixture ký. |
| Full suite | **NOT_RUN** | Host chưa đáp ứng IPC Git/MSYS, FFmpeg/ffprobe và quyền fixture ký. Chưa có kết quả full suite hiện hành để đề xuất PASS. |

**Việc cần tiếp tục.** QA cần host được cấp phép chạy Git/MSYS IPC, FFmpeg/ffprobe và fixture OpenSSH cô lập. MLOps cần môi trường native GPU được cấp phép và kiểm MT5 từng camera theo ngưỡng 15 GPU / 5 CPU. Research owner và reviewer cần xử lý GT, negative cohort, exposure có coverage, D-Fire provenance và phê duyệt Gate. Phase 3 và ablation khoa học giữ **NOT_RUN**.

**Bằng chứng cuối phiên.** HEAD, nhánh và SHA staged diff của 39 paths cũ khớp đầu phiên. Unstaged diff mới gồm hai file camera/detector và ca hồi quy bổ sung. `git diff --check` exit 0. Toàn bộ 77 artifact nguồn vẫn khớp SHA cuối phiên. Gate receipt, GT, split và các input bảo vệ được đối chiếu cùng byte trước/sau. Lượt ghi lại snapshot cùng tên bị chế độ chỉ tạo mới từ chối, nên lần xác minh cuối dùng tên mới và exit 0. [Snapshot cuối](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/provenance_after_verified.json) · [Patch](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/camera_shutdown_fix.patch) · [Manifest SHA256, lệnh, raw log và exit](../../../runs/week6_final_blocker_triage/triage_20261203_ebf22804/artifact_sha256.tsv)
