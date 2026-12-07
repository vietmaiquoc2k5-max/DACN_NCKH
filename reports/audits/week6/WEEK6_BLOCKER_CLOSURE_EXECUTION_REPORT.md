# FireWatch · Thực thi xử lý blocker Tuần 6

**Ngày 03/12/2026, UTC+7 · Nghiệm thu khoa học BLOCKED.** Kiểm tra lại Gate trong bộ nhớ cho **0/5 positive consensus, 0/13 negative verified và 0/18.000 giây FAR admissible**. Đã lập hồ sơ theo ID, xác minh byte và liên kết PTS trong các receipt, bàn giao phiếu trống cho hai reviewer, sửa guard/resume/output và kiểm thử K/N/day-night bằng timeline tổng hợp. Phép đo CPU PyTorch mới xác định thời gian chờ lượt inference chiếm phần lớn độ trễ, và GPU/ONNX/OpenVINO trong audit trước là bằng chứng lịch sử. [Gate kiểm lại](../../../runs/week6_blocker_closure/evidence_20261203_ebf22804/gate_readonly_recheck.json) · [Audit baseline](WEEK6_CURRENT_STATUS_AND_USER_ACTION_CHECKLIST.md)

## 1. Git và phạm vi

| Mục | Trạng thái |
| --- | --- |
| Workspace | `D:\DACN_NCKH`, nhánh `fix-4`, HEAD `ebf228043e1b7049821c0fbbd5acc35f032df123`. Ahead 7 / behind 1 theo cache `origin/fix-4`. |
| Trước sửa | Index trống. `scripts/run_week6_ablation.py` và `tests/test_week6_ablation_execution_guard.py` đã có sửa unstaged (72 dòng thêm, 17 dòng bỏ). `reports/audits/` và `witch fix-4` đã có file untracked. |
| Diff | Patch tracked so với HEAD gồm cả hai sửa sẵn có. Các nguồn mới nằm trong các mục kỹ thuật dưới đây. `git diff --check` exit 0. [Patch](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/tracked_diff.patch) |
| Dữ liệu bảo vệ | Receipt Gate, GT JSONL, manifest âm tính, split, handoff và protocol khớp SHA đã ghi trước đó. So sánh trước/sau lần kiểm Gate trong bộ nhớ khớp cả sáu. Không thực hiện thao tác thay đổi Git ref. [SHA và verdict](../../../runs/week6_blocker_closure/evidence_20261203_ebf22804/gate_readonly_recheck.json) |

## 2. Evidence inventory theo ID

| Gói | Số lượng trực tiếp kiểm | Đầu ra |
| --- | ---: | --- |
| Positive validation | 5 event, 4 video. SHA khớp cả 5 dòng và 170 frame phân biệt có dòng liên kết trong split manifest; hồ sơ theo event có 225 dòng tham chiếu vì POS_08 có hai event chung video. | [Positive theo ID](blocker_closure_evidence_20261203/positive_events_coordinator.csv) · [Frame và nhãn liên quan nếu có](blocker_closure_evidence_20261203/positive_related_frames.csv) |
| Negative validation | 13 clip SHA khớp; 12 có decode/PTS metadata receipt khớp SHA. VN_NEG_48 có lỗi truncated đã ghi trong Gate, ví trí kết thúc đầy đủ **NOT_VERIFIED**. | [Negative theo ID](blocker_closure_evidence_20261203/negative_videos_coordinator.csv) |
| D-Fire sai khác | 26/14.956 dòng handoff ảnh sai SHA ở lần đọc trực tiếp, gồm 21 Train và 5 Val. | [26 hàng và SHA kỳ vọng/thực tế](blocker_closure_evidence_20261203/dfire_handoff_sha_reconciliation.csv) |
| D-Fire trùng byte | 2.547 nhóm Train/Val, có SHA và đầy đủ đường dẫn mỗi nhóm, không thấy nhóm exact giao Test. | [2.547 nhóm theo ID](blocker_closure_evidence_20261203/dfire_physical_train_val_byte_groups.csv) |
| Error catalog | 60 case trên 17 nguồn archive, SHA video khớp từng dòng và 60/60 SHA ảnh preview khớp. | [Catalog theo ID](blocker_closure_evidence_20261203/error_candidates_coordinator.csv) · [Cross-check PTS](blocker_closure_evidence_20261203/error_pts_receipt_crosscheck.csv) |

Các CSV ghi đường dẫn, SHA gốc và quan sát, membership, metadata codec/frame/FPS theo dữ liệu hiện có, PTS hoặc nguồn receipt, lý do chờ và việc cần làm. Trường timestamp quay gốc thiếu được ghi `NOT_PROVIDED`. Mốc PTS, frame count decode và duration được nối bằng receipt hiện có trên cùng byte. Phiên này kiểm trực tiếp bằng OpenCV và chạy **33/33 probe FFmpeg có frame PTS** trên 17 clip, gồm đầu tệp và gần cuối 16 clip có duration decoded. Với VN_NEG_48 chỉ probe đầu; verdict truncated vẫn có hiệu lực. Probe giới hạn hai frame/lần và không chứng minh full decode hay coverage. [Tóm tắt kiểm kê và SHA input](blocker_closure_evidence_20261203/evidence_summary.json) · [PTS probe, command và exit từng lượt](blocker_closure_evidence_20261203/cohort_native_pts_probes.json)

## 3. Hồ sơ human review

| ID điều phối | Mốc hiện có trên hồ sơ | Việc reviewer cần làm |
| --- | --- | --- |
| P01 · POS_07 FIRE | 0,10–80,28 s; pinned video 73,88 s | Thu bản nguồn hoặc lịch sử cắt, xử lý mốc vượt 6,40 s, xác định lại PTS độc lập. |
| P02 · POS_08 FIRE | 0,40–25,80 s; pinned video 10,706089 s | Thu bản nguồn/lịch sử cắt; xác nhận riêng khoảng FIRE. |
| P03 · POS_08 SMOKE | 8,80–25,80 s; dùng chung clip với P02 | Xác nhận khoảng SMOKE riêng, phân xử endpoint vượt 15,093911 s. |
| P04 · POS_17 SMOKE | 0,40–20,10 s | Xác nhận lớp và onset/offset độc lập trên clip pin. |
| P05 · POS_18 SMOKE | 11,20–70,10 s | Xác nhận lớp và onset/offset độc lập trên clip pin. |
| VN_NEG_03 | 13,80 s vùng trắng/xám | Xác minh bụi hay khói; bổ sung xác nhận xem liên tục. |
| VN_NEG_42 / 43 | Đèn xe / sương mù theo hồ sơ | Xác nhận amendment và nguồn; hoàn tất attestation riêng. |
| VN_NEG_44 | HOLD, 322,12 s container | Đối chiếu file đúng SHA, camera/cảnh với nguồn gốc; chuyển điều phối khi danh tính nguồn còn mâu thuẫn. |
| VN_NEG_45 | HOLD, 187,92 s; ghi chú cũ 04:10–06:20 | Reviewer thứ hai xem độc lập; xác định ghi chú ngoài phạm vi thuộc phiên hoặc tệp nào. |
| VN_NEG_46 / 47 / 49 / 50 / 51 / 52 / 53 | PENDING | Xem toàn bộ clip, phân loại nhiễu, ghi mốc nghi vấn và khoảng đủ/không đủ điều kiện. |
| VN_NEG_48 | Truncated, 281,50 s theo container | Gửi clip gốc nguyên vẹn hoặc nguồn thay thế có quyền. Việc xét membership do Research owner thực hiện riêng. |
| ERR_001–ERR_060 | PTS và episode liên kết trong CSV | Mở đúng source theo SHA và PTS, xem bằng chứng GT độc lập, xác định FP/FN hoặc UNCERTAIN và ghi căn cứ. |

**Cách giao phiếu.** Điều phối viên giữ các CSV `*_coordinator` và phần timeline trên. Gửi [phiếu A](blocker_closure_evidence_20261203/reviewer_A_blank.csv) và [phiếu B](blocker_closure_evidence_20261203/reviewer_B_blank.csv) riêng, mỗi phiếu có 77 dòng. Giữ ID, SHA và PTS tham chiếu. Dùng hai bản sao mới khi điền. Với video có hai dòng positive liên tiếp, ghi theo thứ tự quan sát của sự kiện trên timeline. Trường người duyệt điền gồm `FIRE/SMOKE/NORMAL/UNCERTAIN`, giây bắt đầu/kết thúc theo timeline tệp pin, frame index, bbox pixel `[x1,y1,x2,y2]` nếu có, ID, thời điểm ISO 8601 có offset, attestation độc lập, kiểm tra đúng nguồn, căn cứ và ghi chú. Phiếu âm cần xác nhận xem toàn nguồn. Phần phân tích khó/dễ, khoảng loại và lỗi FP/FN chi tiết có thể đính kèm trong evidence reference.

**Đối chiếu.** [Công cụ compare](../../../scripts/week6/compare_review_forms.py) đối chiếu ID/SHA/path, chặn reviewer trùng, kiểm định dạng thời gian, tách mục thiếu và mục bất đồng. Khi có khác biệt về lớp, biên hoặc bbox, điều phối xác nhận bằng chứng hoặc gửi adjudicator. Kết quả giống nhau chỉ ghi `MATCHING_ENTRIES`. Lượt kiểm trên hai phiếu trống cho **77 INCOMPLETE**, exit 0. [Triage phiếu trống](blocker_closure_evidence_20261203/blank_review_triage.json)

Chạy lệnh sau khi điều phối nhận hai bản đã điền. Biến `$reviewA`, `$reviewB` trỏ tới bản thu được, `$newTriage` là đường dẫn mới.

```powershell
$template = 'reports/audits/week6/blocker_closure_evidence_20261203/reviewer_A_blank.csv'
& .\.venv\Scripts\python.exe -B -m scripts.week6.compare_review_forms --template $template --review-a $reviewA --review-b $reviewB --output $newTriage
```

## 4. D-Fire SHA reconciliation và loader

- **VERIFIED phạm vi vật lý.** `data_dfire.yaml` trỏ đến `datasets/dfire/{train,val,test}/images`. Audit enumerated bằng danh sách định dạng của Ultralytics rồi băm trực tiếp **17.221 Train, 4.700 Val, 2.153 Test**. Có 2.547 nhóm SHA giao Train–Val. Kết quả này đo trùng byte theo thư mục mà YAML trỏ tới. [YAML](../../../data_dfire.yaml) · [Ledger](blocker_closure_evidence_20261203/dfire_physical_train_val_byte_groups.csv)
- **FAIL 26 ảnh handoff.** Manifest handoff Train/Val tham chiếu `datasets/dfire_author_linked_kaggle_v1/data`; 26 ảnh lệch SHA pin, 0 nhóm byte giao split ở handoff đã kiểm. Đối chiếu thêm đường dẫn tương ứng trong cây D-Fire vật lý ở `physical_DFire_bytes_for_mismatch_rows`. Đã tính fingerprint loader Val của pilot Week 5 trên **201** ảnh và nhãn mapped; việc này tách khỏi danh sách frame vật lý. [SHA ledger](blocker_closure_evidence_20261203/dfire_handoff_sha_reconciliation.csv) · [Loader và so sánh hai cây](../../../runs/week6_blocker_closure/evidence_20261203_ebf22804/source_scope.json)
- **NOT_VERIFIED về source/scene leakage.** Không thấy ID video VN lặp giữa các split trong manifest. Không thấy source SHA hoặc scene key đã khai báo đi qua split trong các manifest kiểm. Handoff D-Fire có **0/14.956 dòng** mang source-video SHA và các khóa source/scene của manifest clean chủ yếu mô tả từng ảnh. Cần raw provenance, camera/cảnh và near-duplicate assessment của nguồn; giữ nguyên split và membership. [Đối chiếu phạm vi](../../../runs/week6_blocker_closure/evidence_20261203_ebf22804/source_scope.json)
- Đã mở trực tiếp header một ảnh đại diện cho từng nhóm byte và 26 ảnh mismatch để ghi format, kích thước, mode và role người xác minh. Hai ledger ghi rõ trạng thái thiếu source-video/PTS của ảnh tĩnh. [Metadata 2.547 nhóm](blocker_closure_evidence_20261203/dfire_physical_group_image_metadata.csv) · [Metadata 26 ảnh](blocker_closure_evidence_20261203/dfire_handoff_mismatch_image_metadata.csv)

## 5. Error catalog provenance

**VERIFIED trong phạm vi kỹ thuật.** 60/60 tick/time-base của case nối được tới frame trong cửa sổ decode đã lưu, SHA nguồn và SHA preview khớp. Kho chứa prediction pin M0, còn manifest legacy preview gắn Strategy C ở 60/60 dòng. Tệp preview khớp SHA vẫn thiếu chứng cứ mapping chính xác frame/checkpoint. Vị trí archive ghi 40 Train, 19 Test, 1 Val; giữ các phạm vi đó trong CSV, bảo vệ Test khỏi tuning và báo lỗi theo membership đã duyệt. **0 human-reviewed case**; scope khoa học và quota ≥50 lỗi vẫn **BLOCKED**. [Archive PTS](../../../runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/error_pts_raw.json) · [CSV provenance](blocker_closure_evidence_20261203/error_pts_receipt_crosscheck.csv)

## 6. Technical changes

| Việc | Kết quả kiểm | Bằng chứng và giới hạn |
| --- | --- | --- |
| Resume provenance | **TESTED** | Pin checkpoint, protocol, GT, Gate, YAML, split, backend versions/code và byte từng ảnh/nhãn Validation có trong membership loader. Danh sách hoặc file đổi làm fingerprint đổi, kể cả label đổi khi YAML giữ nguyên. Kiểm lại đầu vào trước khi publish. Legacy output thiếu fingerprint mới cần thư mục mới; ảnh hưởng cache nội bộ của Ultralytics trong một lượt inference thực vẫn cần integration test sau khi được cấp phép. [I/O](../../../src/week6_ablation_io.py) · [Runner](../../../scripts/run_week6_ablation.py) |
| Atomic JSON/CSV | **TESTED** | UUID generation, lưu hai tệp bất biến, fsync, chỉ sau đó replace một marker có SHA cả cặp. Test ngắt trước publish giữ được generation trước. Hai lần ghi song song có thể chọn generation xuất bản sau cho marker; cả hai cặp kết quả đã ghi đầy đủ được giữ riêng. [Test](../../../tests/test_week6_ablation_execution_guard.py) |
| FAR/Recall khi thiếu coverage | **TESTED** | So sánh paired yêu cầu coverage chung đầy đủ từ ledger đã được caller xác minh; thiếu frames, GT hữu hiệu hay coverage cho mẫu số liên quan trả null. Có test gap/negative-only. Hiện dùng điều kiện complete-coverage bảo thủ cho runner kỹ thuật; cách chấm partial coverage, kiểm proof authority và loại source overlap vẫn cần protocol owner. [Metrics](../../../src/week6_event_metrics.py) · [Tests](../../../tests/test_week6_event_metrics.py) |
| K/N và day/night | **TESTED** | Runner chỉ chứa timeline tổng hợp nội bộ, có K/N 2/8, 3/8, 4/10. Temporal recall lần lượt 1/1/0 trên fixture. Stratum ngày thiếu negative denominator, đêm thiếu positive GT, trả null tương ứng. [Runner](../../../scripts/week6/synthetic_event_ablation.py) · [Raw JSON](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/synthetic.json) |
| Receipt scope | **TESTED** với fixture | Fail-closed với cờ Gate, artifact tên trùng, SHA stale, path sai và scope khác. Scope chạy ảnh ràng buộc purpose, Val, checkpoint, protocol, YAML, membership, evaluator và plan. Chưa có execution-scope receipt thật đã được Research owner phê duyệt; kiểm hash và phạm vi kỹ thuật chưa xác minh trust root/signer authority. [Guard](../../../scripts/run_week6_ablation.py) · [Trust policy](TRUST_POLICY_V1_DESIGN.md) |
| Công cụ intake/review | **VERIFIED phạm vi đọc** | Tạo CSV mới bằng `x`, chứng thực SHA source, frame metadata và các nhóm trùng; kiểm wrapper đối chiếu trên phiếu trống. [Collector](../../../scripts/week6/collect_closure_evidence.py) · [Compare](../../../scripts/week6/compare_review_forms.py) |

## 7. Test commands, exit codes và logs

Chạy tại root bằng `.venv\Scripts\python.exe -B -m pytest -ra --tb=short -p no:cacheprovider` với các module trong file lệnh từng nhóm.

| Nhóm | Passed / failed / skipped | Exit | Lệnh và log |
| --- | --- | ---: | --- |
| Guard, generation, membership | 10 / 0 / 0 | 0 | [Lệnh](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/ablation.command.txt) · [Log](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/ablation.log) |
| Event metrics, synthetic runner, model inputs | 30 / 0 / 0 | 0 | [Lệnh](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/events.command.txt) · [Log](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/events.log) |
| Validation, phase2, infrastructure, recovery | 39 / 0 / 0 | 0 | [Lệnh](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/gate.command.txt) · [Log](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/gate.log) |
| Camera, tracker và domain adaptation | 50 / 0 / 0 | 0 | [Lệnh](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/runtime.command.txt) · [Log](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/runtime.log) |
| Hồi quy rộng ngoài nhóm OpenSSH | 600 / 1 / 10 trước timeout; 19/630 mục chưa có dòng kết quả | 124 | `test_two_actual_processes_cannot_overwrite_each_other` fail, trùng ID ca từng gặp lỗi named pipe trong log cũ; lượt mới hết giờ trước khi in traceback cuối. 10 ca codec/FFmpeg/ffprobe skip; trạng thái từng ca có trong log. [Lệnh/timeout](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/broader_suite_receipt.json) · [Log](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/broader_suite.log) |
| Tái kiểm ca named pipe | 0 / 1 / 0, **BLOCKED BY ENVIRONMENT** | 1 | `multiprocessing.Queue` gọi `_winapi.CreateFile` bị `WinError 5` trước khi kiểm concurrency. [Lệnh](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/named_pipe.command.txt) · [Traceback](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/named_pipe.log) |
| OpenSSH cohort | 20 test collected; execution **BLOCKED / NOT_RUN** | 0 collect-only | Máy có `ssh-keygen.exe`. Fixture cần tạo key và chữ ký tổng hợp. Phiên này chỉ collect; lỗi setup 255 thuộc audit trước. Cần Research owner cấp host và quyền chạy fixture ký cô lập. [Lệnh](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/cohort_collect.command.txt) · [Danh sách test](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/cohort_collect.log) |
| Intake, Gate và review triage | Collector, cross-check receipt/Gate và đối chiếu phiếu trống hoàn tất | 0 / 0 / 0 | [Lệnh intake](../../../runs/week6_blocker_closure/evidence_20261203_ebf22804/command.txt) · [Lệnh kiểm thêm](../../../runs/week6_blocker_closure/evidence_20261203_ebf22804/extra.command.txt) · [Lệnh đối chiếu](../../../runs/week6_blocker_closure/regression_20261203_ebf22804/review.command.txt) |

**Tổng tập trung 129 passed qua bốn nhóm lệnh.** Full regression **chưa PASS**: lượt hồi quy rộng timeout và nhóm OpenSSH chỉ được collect.

## 8. CPU profiling

**Run `closure_20261203_ebf22804_cpu_pytorch` exit 0.** Windows build 26300, AMD Ryzen 5 7535HS, 6C/12T, 15,31 GiB RAM. Python 3.10.11, PyTorch 2.5.1+cu121 chạy CPU FP32, Ultralytics 8.4.190, OpenCV 5.0.0. M0 SHA `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`; SHA bốn AVI được lưu ở profile. Input 640, batch 1, 4 Torch threads, 1 OpenCV thread và 1 FFmpeg decode thread/luồng, 12 warm-up mỗi luồng, 2 lượt tối thiểu 12 s. Đây là runner đo batch 1 trên các video tệp của repo. Benchmark batch phối hợp OpenVINO lịch sử có kiến trúc scheduling khác.

| Chế độ / Lượt | FPS tổng | FPS từng luồng | p50/p95 (ms) | CPU system/process; RAM system/RSS |
| --- | ---: | --- | --- | --- |
| Model-only 1 | 4,080 | 4,080 | 235,3 / 317,2 | 92,0% / 325,9%; 93,2% / 484 MiB |
| Model-only 2 | 5,360 | 5,360 | 179,6 / 227,1 | 85,5% / 376,8%; 93,2% / 491 MiB |
| End-to-end 1 | 4,615 | 1,184 / 1,160 / 1,146 / 1,125 | 870,6 / 972,7 | 97,0% / 515,6%; 90,5% / 637 MiB |
| End-to-end 2 | 3,952 | 0,994 / 1,022 / 0,977 / 0,959 | 989,7 / 1.305,3 | 98,3% / 405,4%; 90,8% / 641 MiB |

p50/p95 end-to-end là trung bình các percentile từng luồng, có số liệu riêng trong raw. Queue network không áp dụng; `queue_backlog=null` ở file pipeline, drop quan sát `0` theo vòng đọc tuần tự. Chờ lượt inference p50 **638,4 / 723,6 ms** so với thời gian model forward p50 **218,0 / 240,2 ms**, decode p50 khoảng **1 ms**. `Backend.forward` dùng một lock chung và CPU gần bão hòa. Nút thắt quan sát được là chờ thực thi model, ở runner batch 1 hiện hành. Chỉ tiêu **≥5 FPS/luồng chưa đạt**. [Lệnh chính xác](../../../runs/week6_blocker_closure/closure_20261203_ebf22804_cpu_pytorch/command.txt) · [Hardware/version](../../../runs/week6_blocker_closure/closure_20261203_ebf22804_cpu_pytorch/week6_hardware_profile.json) · [Raw stages](../../../runs/week6_blocker_closure/closure_20261203_ebf22804_cpu_pytorch/week6_benchmark_raw_logs.jsonl) · [Exit](../../../runs/week6_blocker_closure/closure_20261203_ebf22804_cpu_pytorch/exit_code.txt)

Lượt tái lập nhiều backend đầu dừng vì thiếu ABI receipt, exit 1. Lượt kế tiếp ABI smoke **PASS**, exit 0 (ORT 1.20.1/OpenVINO 2024.6.0); phép đo dừng ở guard tài nguyên của runner trước khi ghi kết quả, exit 1. Guard kiểm free disk ≥2 GiB và available RAM ≥1 GiB tại preflight; log hiện chỉ ghi lỗi gộp. Cần một phiên riêng có tài nguyên đủ sau khi load runtime, dùng lại bốn AVI cùng cấu hình đóng gói. [Lượt thiếu ABI](../../../runs/week6_blocker_closure/closure_20261203_ebf22804_01/stderr.log) · [ABI smoke](../../../runs/week6_blocker_closure/closure_20261203_ebf22804_02/runtime_smoke.json) · [Guard tài nguyên và exit](../../../runs/week6_blocker_closure/closure_20261203_ebf22804_02/stderr.log)

## 9. Blockers cần người dùng hoặc Research owner

| Ưu tiên / Người xử lý | Cần giao | Điều kiện đóng |
| --- | --- | --- |
| P0 · User và hai reviewer | Bản gốc/hồ sơ cắt POS_07/08, bốn clip dương pin SHA và hai phiếu độc lập đã điền, biên bản adjudication | 5/5 event có đồng thuận theo đúng PTS/review protocol. |
| P0 · User và hai reviewer | Clip âm được phép dùng, tài liệu nguồn/camera, clip nguyên vẹn thay VN_NEG_48, quyết định HOLD 44/45, ngày/đêm và khó/dễ | Verify từng clip, chỉ cộng exposure được quyền và có coverage. Hiện thiếu 18.000 s; nếu tất cả Cohort 12 pass, ít nhất 12.953,11 s nữa dựa theo decoded 5.046,89 s. |
| P0 · Data owner | 26 bản nguồn D-Fire và dấu vết upstream split/camera/scene cho cả danh sách duplicate | Quyết định cho từng SHA và đánh giá source/scene/near-duplicate riêng, cung cấp manifest chính thức đã duyệt. |
| P0 · Research owner | Trust root có pin độc lập, reviewer/signer credentials thực, official evaluator, coverage và scope receipt được ủy quyền | Xác nhận scientific eligibility và quyền chạy; quyết định phạm vi sau khi đủ dữ liệu. |
| P1 · Reviewer | Mở source clip tại PTS cho 60 case, đối soát GT và xung đột checkpoint | ≥50 ca khác nhau được xác minh, có căn cứ FP/FN hoặc ghi không đủ bằng chứng. |
| P1 · User / Research owner | Host staging cô lập được phép chạy fixture OpenSSH, có ffmpeg/ffprobe, quyền localhost/named pipe/Git checkout tạm, đủ RAM cho CPU backend | Hoàn tất integration và full suite exit 0; đo lặp CPU theo protocol pin. |

## 10. Gate và nghiệm thu

**BLOCKED.** Gate kiểm lại ngày 03/12 từ đúng worksheet và manifest cho provenance **VALID** ở phạm vi byte, vẫn có **5 positive pending, 13 negative pending và 1 lỗi truncated**, exposure 0. Protocol giữ OP **PROVISIONAL / UNLOCKED**. Lượt thực thi dùng test kỹ thuật, metadata và video tệp benchmark. Phase 3 và scientific ablation **NOT_RUN**; các phiếu vẫn để trống, GT, split, membership, receipt Gate và OP giữ nguyên SHA/giá trị. [Gate](../../../runs/week6_blocker_closure/evidence_20261203_ebf22804/gate_readonly_recheck.json) · [Protocol](../../../configs/experiments/week6_protocol.yaml)
