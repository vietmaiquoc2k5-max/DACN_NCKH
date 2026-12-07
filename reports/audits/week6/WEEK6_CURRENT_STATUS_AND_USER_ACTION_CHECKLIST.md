# FireWatch · Kiểm toán tiến độ và nghiệm thu Tuần 6

**03/12/2026, UTC+7 · Kết luận nghiệm thu khoa học: BLOCKED.** Kiểm trên `D:\DACN_NCKH`, nhánh `fix-4`, HEAD `ebf228043e1b7049821c0fbbd5acc35f032df123` và hai thay đổi tracked sẵn có. Nguồn tiêu chí là [đề cương NCKH](../../../DeCuong_NCKH_PhatHienChay_Camera.docx), [protocol Tuần 6](../../../configs/experiments/week6_protocol.yaml) và các hạng mục kỹ thuật được yêu cầu trong brief.

## 1. Tóm tắt

- **0 PASS / 5 PARTIAL / 2 FAIL / 7 BLOCKED / 0 NOT_RUN trên 14 hạng mục kỹ thuật** ở mục 4. Mỗi dòng có một kết quả chính, các phép đo con chưa chạy được ghi riêng. Mẫu số là 10 dòng của audit sprint cộng 4 kiểm tra được yêu cầu riêng về hồi quy, resume/atomic, evaluator và coverage. Các PASS kỹ thuật con gồm xuất ONNX/OpenVINO, parity trên AVI và GPU đạt ≥15 FPS/luồng trên AVI. Chưa có tiêu chí tổng hợp nào trong 14 dòng được nghiệm thu trọn vẹn.
- Kiểm lại Gate trong bộ nhớ trên đầu vào hiện hành cho **0/5 positive consensus, 0/13 âm tính verified, 0/18.000 giây FAR admissible**. `phase_3_eligible=false`. OP **PROVISIONAL / UNLOCKED**. Phase 3 và ablation khoa học **NOT_RUN**. [Receipt](../../../runs/audits/week6/validation_gate_result.json) · [Validator](../../../scripts/validate_week6_gate.py)
- Benchmark CPU OpenVINO đã từng đạt **5,623–5,625 FPS/luồng**, nhưng lượt tái lập cùng runner đạt **3,850–4,073 FPS/luồng**. GPU đạt **15,142–15,271 FPS/luồng** ở lượt tái lập. Đây là bốn tệp AVI. [Lượt đầu](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/performance_retry.jsonl) · [Lượt tái lập](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/performance.jsonl)
- **74 test PASS** trong lượt tập trung. Lượt có kiểm chữ ký cohort kết thúc **35 passed, 20 setup errors** vì `ssh-keygen` trả 255; chưa có kết quả integration chữ ký ở phiên này. Full-suite của sprint cũng exit 1. [Test cohort](../../../tests/test_week6_cohort.py) · [Log full-suite](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/post_fix_full.log)

## 2. Git và worktree

Đã đọc `git status --short --branch`, `git branch -avv`, `git remote -v`, `git worktree list --porcelain`, `git log`, staged/unstaged và untracked của từng worktree. Origin là `https://github.com/vietmaiquoc2k5-max/DACN_NCKH.git` cho cả fetch và push. Index của workspace chính trống. Hai file unstaged là `scripts/run_week6_ablation.py` và `tests/test_week6_ablation_execution_guard.py` (72 dòng thêm, 17 dòng bỏ). Trước khi tạo báo cáo có 10 file untracked, gồm chín báo cáo trong `reports/audits` và `witch fix-4`.

| Worktree | Branch / HEAD | Staged, unstaged, untracked ban đầu |
| --- | --- | --- |
| `D:/DACN_NCKH` | `fix-4` · `ebf22804` | 0 / 2 / 10 |
| `%TEMP%/FirewatchFinalSprint_4bc2d225c24a4e2f98253fe9c98332fc/qa` | detached · `0275afeb` | 0 / 1 báo cáo RTSP / 0 |
| `%TEMP%/FireWatchWeek6P1Audit_20261130` | detached · `0275afeb` | 0 / 2 runner và test guard / 4 model-input và event metrics |
| `%TEMP%/FireWatchWeek6P1Safeguards` | `hardening/week6-p1-fail-closed` · `0275afeb` | 0 / 2 runner và test guard / 4 model-input và event metrics |
| `D:/DACN_NCKH_PUBLISH_WEEK6` | `publish/week6-hardening` · `1d9807b2` | 0 / 0 / 0 · behind 24 so với upstream |
| `D:/DACN_NCKH_RELEASE_WEEK6` | `release/week6-engineering-selective` · `dd46fc22` | 0 / 0 / 0 · trùng upstream |
| `D:/DACN_NCKH_RELEASE_WEEK6_COMPLETE` | `release/week6-complete-selective` · `0275afeb` | 9 staged gồm guard, cohort, model input, event metrics và test / 0 / 0 |
| `D:/FIREWATCH_WEEK6_CLEAN_20261129` | `recovery/week6-clean-20261129` · `0275afeb` | Staged cấu hình và runner Week 6, gồm RT-DETR, B2, RTSP, replay và review; unstaged `.gitattributes`, `scripts/run_week6_ablation.py`; 7 untracked gồm 3 tài liệu và 4 file UI/catalog review |

Các local branch ngoài worktree gồm `backup/week6-before-large-file-recovery-20261129` tại `1589253b`, `main` tại `2f768050` (behind 59) và `swarm-inference-op-139c783e` tại `c95907f6`. Lịch sử gần nhất của workspace theo thứ tự là `ebf22804` (preflight cohort, metrics, model inputs), `81ba629b` (merge lịch sử fix-4), `0275afeb` (engineering checkpoint), `1589253b` (decode audit), `cbb0ad36` (camera manager và audit), `73c60ce6` (hồ sơ second review), `93cecfe6` (reaudit) và `49e62b2e` (worksheet âm tính).

| Ref | Cache cục bộ | Kết quả truy vấn GitHub ngày audit |
| --- | --- | --- |
| `origin/main` và `origin/HEAD` | `ecd122bb` | main trùng cache |
| `origin/publish/week6-hardening` | `7d6cb0ac` | Trùng cache |
| `origin/release/week6-engineering-selective` | `dd46fc22` | Trùng cache |
| `origin/week8/rc-7d6cb0ac` | `53bf2002` | Trùng cache, chỉ đối chiếu ref |
| `origin/fix-4` | `80ccf6ae` | Không có trong danh sách nhánh trả về, truy vấn theo tên không giải được |
| `origin/fix` | `280cd633` | Không có trong danh sách nhánh trả về, truy vấn theo tên không giải được |
| `origin/week4-scientific-validation` | `aa0a1457` | Không có trong danh sách nhánh trả về, truy vấn theo tên không giải được |

`git ls-remote --heads origin` exit 1 vì proxy cục bộ không kết nối được. Cột GitHub dùng connector chỉ đọc. Ahead 7 / behind 1 của `fix-4` tính với ref cache, merge-base giữa HEAD và `origin/main` là `0275afeb`. Bản `main` chứa Dockerfile/Compose và release guard; runner ablation và model-input ở HEAD hai cây có diff. Các file staged của worktree recovery là bằng chứng có mã triển khai tại đó, chưa đủ để ghi nhận đã tích hợp trong workspace hiện hành. Gate receipt đọc được ở workspace chính và không được track ở đây. [Nhánh GitHub](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/branches) · [Commit main](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/ecd122bb78457f517f8189c6a81011d122296990)

## 3. MT1–MT5

| Mục | Kết quả | Bằng chứng và phạm vi |
| --- | --- | --- |
| MT1 · Dataset và GT | **PARTIAL** | VN legacy có 3.121 frame (1.868/623/630), 1.222 frame có bbox, 786 ảnh VN trong handoff có cờ lineage. Có 80 ID dương trong catalog và 79 tệp âm trong inventory đã đối chiếu SHA, gồm âm bị truncated `VN_NEG_10/48` và alias dương `VN_POS_50/51`. Chưa xác minh được số video dương độc lập đủ quyền/GT để chốt ≥20, số frame gán tay đủ lineage để chốt ≥1.000, tỷ lệ kiểm chéo 10%, hoặc tổng giờ âm khó/dễ hợp lệ theo nguồn. 35 event trong GT protocol gồm 11 cross-verified và 24 pending, riêng Validation 0/5 consensus. Inventory vật lý và manifest ghi thời lượng theo cách khác nhau (`actual_hours=7,1312`, `valid_untruncated_hours=6,9846` trong manifest âm; protocol ghi 7,2026 giờ). Gate dùng **0,0000 giờ eligible**. Metadata tệp có ID, đường dẫn/source batch, SHA, FPS, frame count và duration; PTS/reviewer phải nối receipt và worksheet. D-Fire vật lý có 2.547 group exact SHA Train–Val; handoff kiểm riêng không có nhóm exact xuyên split nhưng 26 SHA handoff bất nhất (21 Train, 5 Val). VN legacy không có exact hoặc video ID xuyên split trong phép kiểm lịch sử. Near-duplicate, cùng camera/cảnh và quyền nguồn vẫn **NOT_VERIFIED**. [Audit dataset và CSV raw](../../../runs/week6_master_completion/master_20261129_cbb0ad36/04_FIREWATCH_DATASET_COMPLETION_REPORT.md) · [Inventory video](../../../runs/audits/week6/negative_video_inventory.csv) · [Manifest âm](../../../data/negative_videos_manifest.json) |
| MT2 · Detector | **PARTIAL** | Có checkpoint, `args.yaml` và log 50 epoch cho 5 run thuộc 2 detector: YOLOv8n seed 42/123/456, YOLO11n seed 123/456. Thiếu YOLO11n seed thứ ba và tối thiểu hai cấu hình detector bổ sung trong phạm vi đề cương. RT-DETR-R18 mới có scaffold trong recovery worktree, chưa có run train/eval đủ provenance. Báo cáo Test lịch sử YOLOv8n 3 seed cho mAP50 **76,74 ±0,19%**, mAP50–95 **43,61 ±0,68%**, P **76,62 ±1,38%**, R **69,49 ±0,52%**; Smoke AP50 **83,09 ±0,40%**, P/R **80,74/77,37%**; Fire AP50 **70,39 ±0,56%**, P/R **72,50/61,60%**. YOLO11n Test 2 seed mAP50 **76,83 ±0,08%**, mAP50–95 **44,34 ±0,15%**, Smoke/Fire AP50 **84,35/69,30%**. Bảng nguồn có P/R từng lớp, split, mAP50–95 tổng và latency theo seed; AP50–95 riêng từng lớp và bằng chứng Test tái lập ở HEAD **NOT_VERIFIED**. Latency model-loop lịch sử Test YOLOv8n 4,13–5,45 ms, YOLO11n 2,76 ms. B1 heuristic màu/chuyển động báo macro-F1 0,0015 trên 210 VN Test ảnh và 17,6 FPS ảnh; B2 MobileNetV3-Small phân loại 200 frame D-Fire Test báo macro-F1 26,91% và 72,8 FPS CPU, bbox mAP không áp dụng. [Checkpoint/config/run ID](../../../runs/week6_master_completion/master_20261129_cbb0ad36/MT2_MODEL_EVIDENCE.md) · [Kết quả detector](../../../docs/benchmark_detectors_dfire.md) · [B1](../../../docs/baseline_b1_report.md) · [B2](../../../docs/baseline_b2_report.md) |
| MT3 · Temporal và OP | **BLOCKED** | Baseline và TemporalVerifier có code; event pairing, matching, coverage null có test. Chưa có phép so scientific admissible cùng checkpoint, source SHA, sample PTS, event matching, vùng quan sát và independent GT. FAR/h, Event Precision/Recall/F1 và Mean Delay nghiệm thu đều **null/undefined** ở audit này. OP `0,35, k=3, N=8` **PROVISIONAL**; chưa thấy receipt chọn trên Validation và khóa trước Test. Mục tiêu đề cương FAR giảm ≥50%, recall giảm ≤5 pp và delay trung bình ≤10 giây. [Metrics](../../../src/week6_event_metrics.py) · [Protocol](../../../configs/experiments/week6_protocol.yaml) · [Evaluator thăm dò](../../../scripts/evaluate_week4_final_scientific.py) |
| MT4 · Domain adaptation | **FAIL** ở pilot | A full fine-tune **−0,12 / −4,02 pp**, B freeze backbone **−0,54 / −2,60 pp**, C freeze + replay **+1,58 / −3,05 pp** (VN Val/D-Fire Val mAP50 so với M0). Chung YOLOv8n M0, seed 42, 30 epoch, 640, SGD; A thay đổi 135/162 state keys backbone, B/C 0/162; mỗi nhánh 102 key tham số neck/head thay đổi. C dùng 147 D-Fire Train / 732 ảnh tổng (20,08%). VN Val 201 ảnh, D-Fire Val 2.547 ảnh; Test VN 630 ảnh nằm ngoài pilot. Cả ba hụt mục tiêu +5 pp VN và giảm ≤2 pp D-Fire. Independent Test và đánh giá lại video **NOT_VERIFIED / NOT_RUN trong audit**. [Tensor audit](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/mt4_tensor_audit.json) · [Checkpoint/config](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/mt4_checkpoint_audit.json) |
| MT5 · System | **PARTIAL** | Camera manager, timeout, reconnect, worker và lưu SQLite/dashboard có code; kiểm camera worker/tracker theo fixture có log. File benchmark có CPU/GPU và tài nguyên, đạt GPU ở cả hai lượt và CPU dao động dưới/trên ngưỡng. RTSP thật được chứng minh **0 nguồn** trong preflight lịch sử; audit hiện tại không thấy cấu hình hoặc biến nguồn tương ứng, số camera có thể cấp ngoài môi trường **NOT_VERIFIED**. MediaMTX, RTSP thật, thời gian ảnh Telegram/email đến điện thoại ≤5 s và soak ≥2 giờ chưa có receipt nghiệm thu. Dockerfile/Compose có ở main remote, build/soak chưa xác minh. Audit đầy đủ các điểm này theo yêu cầu; đề cương đặt RTSP mock, Docker và soak vào Tuần 7. [Camera manager](../../../src/camera_manager.py) · [SQLite/alert](../../../alert_manager.py) · [Dashboard](../../../web_app.py) · [RTSP](../../../docs/multicamera_rtsp_benchmark_report.md) · [Test tích hợp](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/targeted_integration.log) |

## 4. Ma trận kỹ thuật Tuần 6

`IMPLEMENTED` ghi nhận code, `TESTED` ghi nhận test đã chạy, `VERIFIED` ghi nhận kiểm tra chứng cứ trực tiếp và `ACCEPTED` đòi nghiệm thu có thẩm quyền. `PASS`, `PARTIAL`, `FAIL`, `BLOCKED`, `NOT_RUN` là kết quả tương ứng với phạm vi từng hàng. `NOT_VERIFIED` áp dụng khi thiếu chứng cứ kiểm lại, `PROVISIONAL` áp dụng OP chưa khóa.

| ID | Hạng mục | Kết quả | Code, test, artifact |
| --- | --- | --- | --- |
| W6-01 | Image size 416/640/960 | **BLOCKED** | Image runner **IMPLEMENTED**, config **VERIFIED**, phép đo khoa học **NOT_RUN**. [Config](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/ablation_image_size.json) |
| W6-02 | Confidence 0,25/0,35/0,50 | **BLOCKED** | Image runner **IMPLEMENTED**, config **VERIFIED**, phép đo khoa học **NOT_RUN**. [Config](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/ablation_confidence.json) |
| W6-03 | K/N 2/8, 3/8, 4/10 | **BLOCKED** | Guard trục event **TESTED**; event runner tích hợp ở branch đích **NOT_VERIFIED**; phép đo **NOT_RUN**. [Config](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/ablation_k_n.json) |
| W6-04 | Day/night | **BLOCKED** | Hai strata đã cấu hình, cần day/night nguồn, GT và exposure riêng. Event runner chính thức **NOT_VERIFIED**, phép đo **NOT_RUN**. [Config](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/ablation_day_night.json) |
| W6-05 | Export 3 backend | **PARTIAL** | ONNX opset 17 và OpenVINO FP32 static B1/B2/B4 có tệp và receipt **PASS**. TensorRT **BLOCKED** do thiếu SDK/runtime xác minh, engine **NOT_RUN**. [Model exports](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/model_exports.json) · [Batches](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/batch_exports.json) |
| W6-06 | Preprocess, NMS, shape, class mapping, parity | **PARTIAL** | M0 input `B×3×640×640`, output `B×6×8400`. Letterbox, BGR→RGB, /255, class 0 Smoke/1 Fire; conf 0,35 và NMS class-wise IoU 0,70. ORT B4, OpenVINO B4/B1: **PASS** 96/96 frame, 61/61 detection; matching IoU ≥0,98 và delta confidence ≤0,01; max delta raw coordinate ≤0,005265, score ≤5,73e−6. Fixture thử lọc confidence, hộp nhỏ, khác lớp và output rỗng. TensorRT parity **NOT_RUN**. [Parity raw](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/cross_backend_parity.jsonl) · [Fixture](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/synthetic_parity.json) |
| W6-07 | Benchmark CPU/GPU tái lập ngưỡng | **FAIL** | Hai run cùng SHA runner, M0, bốn AVI, imgsz 640, Windows/Ryzen 5 7535HS/RTX 4050, 12 warm-up, 2 lượt ≥12 giây, có hash cấu hình và môi trường. GPU **PASS** cả bốn lượt. CPU B1 bốn request qua ngưỡng hai lượt đầu và dưới ngưỡng cả hai lượt tái lập. Exit 0 của benchmark xác nhận hoàn tất đo. [Môi trường](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/environment.json) · [Lượt tái lập](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/performance.jsonl) |
| W6-08 | FPS, latency, queue/drop và tài nguyên | **PARTIAL** | Raw có model-only và file pipeline, FPS tổng/từng luồng, p50/p95, CPU/process, RSS/RAM và mẫu GPU/VRAM. Lượt đầu GPU tổng 62,56/66,93 FPS, chậm nhất 15,64/16,73 và p50/p95 khoảng 49/63 và 46/57 ms. CPU B1 tổng 22,49/22,50, chậm nhất 5,623/5,625 và p50/p95 khoảng 166/197 và 165/203 ms. Lượt tái lập GPU tổng 61,09/60,57, CPU B1 15,40/16,29. Model-only lượt đầu GPU 170,55, CPU B1 25,06 FPS tổng. Backlog file 0, in-flight tối đa 4, skip file 0. Network queue/drop/reconnect **NOT_RUN**, các trường ngoài phạm vi là null. [Raw lần đầu](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/performance_retry.jsonl) · [Raw tái lập](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/performance.jsonl) |
| W6-09 | ≥50 lỗi phân loại và xác minh | **BLOCKED** | 60 ứng viên reviewable, 17 nguồn, **0 reviewed / 0 scientifically verified**. 60 xung đột checkpoint claim (archive M0, manifest preview Strategy C). Có SHA/PTS/episode cho đối chiếu nguồn; hình preview thiếu xác minh frame-to-checkpoint. Tập hiện thiên FP, cần FN nếu audit lỗi bỏ sót chưa đủ. [Summary](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/error_review_summary.json) · [Phiếu từng case](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/error_review_form.csv) |
| W6-10 | Reproducibility của artifact | **PARTIAL** | Manifest run gốc khớp **69/70** evidence và **7/7** protected input. Hash mà manifest pin cho wrapper khớp bản `.original.ps1`; wrapper hiện hành có hash khác và có receipt lượt tái lập thành công. Cần manifest mới pin đúng bản wrapper và raw của lần tái lập. [Manifest](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/artifact_manifest.json) · [Receipt tái lập](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/reproduction_receipts.jsonl) |
| W6-11 | Hồi quy đầy đủ | **FAIL** | Audit hiện hành 74 passed, exit 0 cho 7 module; lệnh có cohort 35 passed, 20 setup errors, exit 1, `ssh-keygen` exit 255. Full run lịch sử mới nhất kiểm được: 585 passed, 1 failed, 10 skipped, 1 deselected, 78 subtests passed, exit 1. Fail ở named pipe Windows `WinError 5`; 10 skip do FFmpeg/ffprobe; ca clone Git CRLF bị deselect. [Log gốc](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/post_fix_full.log) |
| W6-12 | Resume cache và atomic output | **PARTIAL** | Guard working copy pin mode, protocol, checkpoint, data YAML, Gate và config từng hàng, có test invalidation và cập nhật matrix ở dry-run. Chưa bind byte của membership và ảnh/nhãn qua YAML. JSON `write_text` và CSV `open(..., 'w')` ghi tuần tự trực tiếp, thiếu cơ chế commit nguyên tử cho cặp tệp. [Runner](../../../scripts/run_week6_ablation.py) · [Test](../../../tests/test_week6_ablation_execution_guard.py) |
| W6-13 | Trust boundary evaluator | **BLOCKED** | Evaluator Week 4 ghi scope exploratory và `official_acceptance=false`. Guard image kiểm cờ, hash và input provenance, chưa chứng minh quyền ký độc lập, authorization ở mọi entry point hoặc allowlist official evaluator. Cohort preflight chỉ xác minh theo context/cấu hình được cấp. [Legacy evaluator](../../../scripts/evaluate_week4_final_scientific.py) · [Gate guard](../../../scripts/run_week6_ablation.py) · [Trust Policy](TRUST_POLICY_V1_DESIGN.md) |
| W6-14 | Coverage semantics của Recall/FAR | **BLOCKED** | Null denominator **TESTED**, matching paired frame và valid GT **TESTED**. `score_events` nhận exposure do caller cấp; frame keys trùng chưa chứng minh vùng inference hợp lệ. Chưa có interval ledger chính thức cho common coverage có source SHA, PTS, cadence, gaps/drop/reconnect, matching và biên event. [Code](../../../src/week6_event_metrics.py) · [Test](../../../tests/test_week6_event_metrics.py) · [Policy TP-11](TRUST_POLICY_V1_REQUIREMENTS.csv) |

Để đối chiếu mẫu số 10 của sprint cũ, W6-01–10 hiện gồm **0 PASS, 4 PARTIAL, 1 FAIL, 5 BLOCKED**. Thay đổi chính nằm ở W6-07 vì đã đọc thêm lượt tái lập.

## 5. Gate và governance

| Kiểm soát | Kết quả và bằng chứng |
| --- | --- |
| Technical integrity | **VERIFIED** trong phạm vi Gate hiện hành: provenance `VALID`, 7 protected inputs khớp manifest sprint. Receipt trên đĩa ghi thời điểm 21/11; phép kiểm trong bộ nhớ ngày 03/12 chạy lại từ worksheet, events, negative manifest, split và FAR reconciliation, cho cùng verdict. [Gate thật](../../../runs/audits/week6/validation_gate_result.json) |
| Human-reviewed GT | **BLOCKED**: 5 positive pending, 0 disputed trong receipt. Cohort 12 có 0/12 ký nghiệm thu. Gate đếm 13 ứng viên, 0 verified, có một lỗi kỹ thuật ở VN_NEG_48. [Phiếu positive](../../../runs/audits/week6/validation_gt_review_worksheet.csv) · [Phiếu negative](../../../runs/audits/week6/validation_negative_review_manifest.csv) |
| Negative exposure | **BLOCKED**: 0/18.000 s. Cohort 12 có 5.046,89 s decoded và 5.048,23 s container. Nếu 12/12 được duyệt, độc lập và bao phủ inference đầy đủ, vẫn thiếu ít nhất **12.953,11 s theo decoded (~3,60 h)**. 14.839,69 s của nguồn held-out có provenance chưa xác minh. [ISOBMFF/FAR](../../../FIREWATCH_ISOBMFF_AND_FAR_FINAL_RECONCILIATION.md) · [Receipt decode](../../../cohort12_ffmpeg_decode_audit.json) |
| Validation/Test disjoint và coverage | **NOT_VERIFIED** ở cấp scientific. Check ID/hash exact có evidence theo catalog. Cần proof camera/source/scene/near-duplicate và run receipt chung cho baseline/temporal. [Audit dataset](../../../runs/week6_master_completion/master_20261129_cbb0ad36/04_FIREWATCH_DATASET_COMPLETION_REPORT.md) |
| Trust Policy v1 | **PARTIAL**. Có thiết kế, threat model, 19 yêu cầu và authority matrix. Có kiểm signer/byte ở cohort preflight, chưa xác minh trust root được bổ nhiệm độc lập, signer role thật, thu hồi, hay người phê duyệt scientific acceptance. [Thiết kế](TRUST_POLICY_V1_DESIGN.md) · [Authority matrix](TRUST_POLICY_V1_AUTHORITY_MATRIX.md) · [Code](../../../src/week6_cohort.py) |
| Scientific eligibility và quyền chạy | **BLOCKED**. Research owner phải ký phạm vi/authorization sau khi review, approved membership và coverage pass. `phase_3_eligible=false`; Phase 3 **NOT_RUN**; OP **PROVISIONAL**. [Protocol](../../../configs/experiments/week6_protocol.yaml) · [Handoff](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/HUMAN_HANDOFF.md) |

## 6. Blocker theo mức độ

| ID | Độ ưu tiên | Nguyên nhân và bị chặn |
| --- | --- | --- |
| B1 | P0 | Positive 0/5 consensus, 3 annotation vượt endpoint PTS của tệp pin. Chặn GT chính thức, event Recall/delay, OP. [Handoff](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/HUMAN_HANDOFF.md) |
| B2 | P0 | Negative 0/13, còn HOLD và clip truncated, 0/18.000 s admissible. Chặn FAR, benchmark khoa học và Phase 3. [Receipt](../../../runs/audits/week6/validation_gate_result.json) |
| B3 | P0 | Thiếu trust root, signer authority, phê duyệt official evaluator, membership và coverage. Chặn scientific eligibility và quyền chạy. [Trust Policy](TRUST_POLICY_V1_DESIGN.md) |
| B4 | P0 | 26 D-Fire SHA lệch, 2.547 exact overlap vật lý, chưa có bằng chứng disjoint nguồn/cảnh và đủ lineage VN. Chặn chốt dữ liệu MT1/2/4 và independent Test MT3. [Audit dataset](../../../runs/week6_master_completion/master_20261129_cbb0ad36/04_FIREWATCH_DATASET_COMPLETION_REPORT.md) |
| B5 | P1 | 0/60 ứng viên lỗi được duyệt, 60 xung đột checkpoint claim. Chặn deliverable ≥50 lỗi. [Catalog](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/error_review_summary.json) |
| B6 | P1 | CPU dưới 5 FPS/luồng ở tái lập, TensorRT thiếu runtime, RTSP thật thiếu nguồn được cấp. Chặn xác nhận hiệu năng MT5 và backend parity đầy đủ. [Benchmark](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/performance.jsonl) |
| B7 | P1 | Full suite exit 1, OpenSSH fixture setup fail và output resume chưa atomic. Chặn xác nhận hồi quy và tái lập. [Log](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/post_fix_full.log) · [Runner](../../../scripts/run_week6_ablation.py) |
| B8 | P2 | Wrapper lệch manifest và artifact quan trọng nằm ngoài Git của workspace. Chặn handoff tái lập từ một nguồn có pin. [Manifest](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/artifact_manifest.json) |

## 7. Checklist hành động

### A. Dữ liệu cần cung cấp

| ID / Trạng thái | Chủ trì | Input → output | Tiêu chí hoàn thành / phụ thuộc |
| --- | --- | --- | --- |
| A01 · P0 · **BLOCKED** | User | Video âm tự quay, clip thay thế VN_NEG_48, danh sách camera/cảnh, khoảng thời gian gốc/timezone, quyền riêng tư và sử dụng; metadata khó/dễ, yếu tố nhiễu, ngày/đêm → catalog và tệp gốc, SHA256, FPS/frame count, duration/PTS, split đề xuất | Đủ ≥18.000 s đủ điều kiện sau review và coverage. Có thể đặt mục tiêu thu tối thiểu ~3,60 h bổ sung nếu cả 12 clip hiện có qua mọi kiểm tra; thiếu thực tế 5 h. Chặn B2/W6-01–04/W6-14. |
| A02 · P0 · **BLOCKED** | User | Video dương nguồn công khai có quyền sử dụng; clip gốc và lịch sử cắt của POS_07/08/17/18; VN bbox và lịch sử người gán/kiểm chéo → tệp pin SHA, catalog video/ảnh, GT lineage, danh sách frame cần kiểm chéo | Tính được ≥20 video dương độc lập, ≥1.000 frame VN gán nhãn, ≥10% kiểm chéo trên mẫu số đã chốt. Chặn MT1, B1/B4. |
| A03 · P0 · **BLOCKED** | User | Bản D-Fire chính thức, split upstream và dữ liệu gốc cho 26 hàng lệch → tệp nguồn, quyền đọc và ledger Expected/Observed SHA + nguồn, split, scene | Có quyết định provenance cho toàn bộ 26 hàng và 2.547 group trùng. Chặn B4, MT2/4. [Danh sách 26](../../../runs/week6_master_completion/master_20261129_cbb0ad36/dfire_26_sha_discrepancies.csv) |
| A04 · P1 · **BLOCKED** | User | Quyền đọc archive prediction, video đúng SHA và PTS cho 17 nguồn → gói review mở được cho đủ 60 case; bổ sung case FN từ phép đánh giá được phép nếu cần | Reviewer truy về clip đúng, frame nguồn, checkpoint và độc lập GT cho ≥50 lỗi phân biệt. Chặn W6-09. [Phiếu case](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/error_review_form.csv) |

### B. Human review

| ID / Trạng thái | Chủ trì | Input → output | Tiêu chí hoàn thành / phụ thuộc |
| --- | --- | --- | --- |
| H01 · P0 · **BLOCKED** | Reviewer | Hai reviewers nhận clip pin SHA và phiếu A/B riêng. Điều phối giữ timeline; thu class, onset/offset trên PTS, phạm vi và chữ ký của mỗi người → 5 consensus record hoặc adjudication | 5/5 hợp lệ theo protocol, bằng chứng độc lập, khóa phiếu trước đối chiếu. Chặn B1, Gate, OP. [Phiếu A](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/positive_blind_A.csv) · [Phiếu B](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/positive_blind_B.csv) |
| H02 · P0 · **BLOCKED** | Reviewer | Xem toàn bộ 12 clip theo SHA và clip mới/thay thế. Ghi xem liên tục, reviewer ID, ngày giờ, class/nhiễu khó-dễ, intervals hợp lệ/loại và bằng chứng → review ledger đã xác thực | Phân xử `VN_NEG_03` khoảng 13,80 s (bụi/khói, xác nhận xem liên tục), `42/43` hoàn tất attestation, `44` xác nhận đúng nguồn, `45` second reviewer độc lập, `46/47/49/50/51/52/53` xem toàn bộ; `48` loại do truncated. Chặn B2. [Progress](../../../HUMAN_REVIEW_PROGRESS.md) · [Form negative](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/negative_review_form.csv) |
| H03 · P0 · **BLOCKED** | Reviewer | Danh sách frame VN và video disputed từ A02 → ledger kiểm chéo bbox/lớp/source/PTS và quyết định trọng tài | Tỷ lệ kiểm chéo ≥10% theo đề cương, có ID và lineage từng frame, báo số đồng thuận và phạm vi. Chặn MT1, B4. [Đề cương](../../../DeCuong_NCKH_PhatHienChay_Camera.docx) |
| H04 · P1 · **BLOCKED** | Reviewer | Case ID/timestamp từ form 60 dòng và archive, đối chiếu GT/failure type, nguồn/hash/PTS/episode/checkpoint → nhãn VERIFIED/REJECTED/INCONCLUSIVE, bằng chứng và người duyệt | ≥50 case khác nhau được xác minh, đối chiếu hai người theo gói handoff, xử lý claim M0/Strategy C và kiểm phạm vi FP/FN. Chặn W6-09. [Handoff](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/HUMAN_HANDOFF.md) |

**Timeline cho điều phối viên H01.** Các mốc hiện có là `VAL_POS_07_FIRE` 0,10–80,28 s với tệp dài 73,88 s, `VAL_POS_08_FIRE` 0,40–25,80 s và `VAL_POS_08_SMOKE` 8,80–25,80 s với tệp dài 10,706089 s. Ba record cần đối chiếu bản gốc/cắt, PTS và phân xử biên. `VAL_POS_17_SMOKE` 0,40–20,10 s và `VAL_POS_18_SMOKE` 11,20–70,10 s cần xác nhận lớp và mốc độc lập. Với H02, VN_NEG_45 có ghi chú 04:10–06:20 vượt file 03:07,92; hồ sơ mang tên `COMPLETED` vẫn là mẫu trống. [Timeline và source](../../../FIREWATCH_POSITIVE_EVENT_TIMESTAMP_RECONCILIATION.md) · [VN_NEG_45](../../../VN_NEG_45_POST_AMENDMENT_RECONCILIATION_REPORT.md) · [Mẫu second review](../../../VN_NEG_45_SECOND_REVIEW_COMPLETED.md)

### C. Quyền truy cập và thiết bị

| ID / Trạng thái | Chủ trì | Input → output | Tiêu chí hoàn thành / phụ thuộc |
| --- | --- | --- | --- |
| E01 · P1 · **BLOCKED** | User | Quyền dùng ≥4 camera/RTSP, MediaMTX trên mạng staging được cấp, cấu hình nguồn và máy đo → danh sách nguồn định danh và quyền chạy | Cả 4 luồng truy cập liên tục, phân biệt mock/RTSP thật, chạy reconnect/drop/timeout khi được cho phép. Mở B6 và evidence MT5. [RTSP preflight](../../../docs/multicamera_rtsp_benchmark_report.md) |
| E02 · P1 · **BLOCKED** | User | Host CPU/GPU, quyền OpenSSH/named pipe/localhost, FFmpeg/ffprobe, CUDA/TensorRT SDK, runtime DLL và trtexec đúng nền tảng → môi trường benchmark/staging có version và smoke receipts | Chạy được OpenSSH fixtures, ffprobe, ORT/OpenVINO/TensorRT và Docker nếu kiểm phần triển khai. Mở W6-05/06/07/11. [Môi trường sprint](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/environment.json) |
| E03 · P1 · **BLOCKED** | User | Telegram bot/email staging và điện thoại nhận thử được cấp quyền; secrets qua kênh được phép → log UTC/monotonic xác nhận và nhận ảnh | Đo được từ lúc xác nhận đến lúc ảnh xuất hiện, đối chiếu SQLite/event ID, đánh giá ngưỡng ≤5 s. Mở evidence MT5. [Alert manager](../../../alert_manager.py) |

### D. Quyết định và phê duyệt

| ID / Trạng thái | Chủ trì | Input → output | Tiêu chí hoàn thành / phụ thuộc |
| --- | --- | --- | --- |
| G01 · P0 · **BLOCKED** | Research owner | Trust Policy v1, danh sách reviewer/signer/data owner → policy có phiên bản, root pin độc lập, scope, vai trò, hết hạn/thu hồi và phê duyệt có thẩm quyền | Xác minh chữ ký của các vai trò được cấp trên đúng byte và đúng scope, audit trail độc lập. Chặn B3, Gate. [Authority matrix](TRUST_POLICY_V1_AUTHORITY_MATRIX.md) |
| G02 · P0 · **BLOCKED** | Research owner | A01–A03, H01–H03, disjoint proof, official evaluator đề xuất → release membership đã ký cho Train/Validation/Test, evaluator allowlist và policy bảo vệ Test | Pin manifest, source/capture range, SHA, near-duplicate, loader membership và byte decoder/PTS. Giải quyết B4 trước khi phê duyệt. [Trust requirements](TRUST_POLICY_V1_REQUIREMENTS.csv) |
| G03 · P0 · **BLOCKED** | Research owner | Coverage policy, event matching, cadence/gaps, ranh giới event, luật chọn/phá hòa OP trên Validation, acceptance scope → protocol đã ký, Gate receipt chính thức, quyết định quyền chạy Phase 3 | Cùng nguồn/checkpoint/PTS và vùng exposure chung; Gate đủ positive, negative và 5 h; quyền chạy rõ ràng; lock OP trước Test. Chặn W6-01–04, W6-13/14 và MT3. [Protocol](../../../configs/experiments/week6_protocol.yaml) · [TP-11](TRUST_POLICY_V1_REQUIREMENTS.csv) |

### E. Phần kỹ thuật đã có bằng chứng

**PASS trên phạm vi đã đo.** User không cần tự export lại ONNX/OpenVINO, tự dựng kết quả parity 96 frame hoặc gõ lại fixture để đóng các tiểu mục kỹ thuật này. Các file và receipt tồn tại, phép kiểm manifest đã xác minh byte của evidence tương ứng. [Export](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/model_exports.json) · [Parity](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/cross_backend_parity.jsonl)

## 8. Việc Codex có thể làm độc lập ở phiên tiếp theo

| ID / Hiện trạng | Chủ trì | Input → output | Tiêu chí hoàn thành / task phụ thuộc |
| --- | --- | --- | --- |
| C01 · **PARTIAL** | Codex | Diff HEAD/main/release, guard và resume fixture → bind SHA của manifest và ảnh/nhãn, xuất JSON/CSV bằng staging và commit marker | Đổi dữ liệu dưới YAML làm mất hiệu lực cache; lỗi I/O, gián đoạn và hai tiến trình đồng thời bảo toàn bộ kết quả hoàn chỉnh. Đóng W6-12. |
| C02 · **PARTIAL** | Codex | Fixture event, thiết kế Trust Policy và staged recovery → runner event K/N/day-night, interval ledger, guard official evaluator và test tổng hợp | Null khi thiếu coverage; khoảng giao baseline/temporal loại gap/drop; receipt sai role/scope, evaluator ngoài allowlist và stale artifact đều bị từ chối. Mở W6-03/04/13/14 sau G01–G03. |
| C03 · **FAIL** | Codex | Wrapper và raw bốn AVI, thông tin tải/môi trường → receipt benchmark có pin đầy đủ và log hồi quy mới | CPU ≥5 và GPU ≥15 FPS/luồng trên mọi lượt được chấp nhận, có p50/p95 và tài nguyên; full suite exit 0, ca tích hợp cần thiết chạy. Đóng W6-07/10/11, cần E02 nếu môi trường hiện hành thiếu quyền. |
| C04 · **PARTIAL** | Codex | Catalog, media pin, ledger D-Fire/VN và phiếu lỗi → ledger sai khác SHA/PTS/near-duplicate và gói review | Mỗi case truy về ID, SHA, PTS và nguồn; ledger nêu nhóm exact, near, source/scene cần xử lý. Cung cấp bằng chứng cho G02 và H04. |
| C05 · **NOT_RUN** | Codex | Runner recovery, E01–E03 và endpoint được phép → đo TensorRT, RTSP và nhận ảnh staging | Engine deserialize/parity; có receipt riêng cho mock và camera thật, disconnect/reconnect, shutdown, network queue/drop và thời gian ảnh tới. Script benchmark legacy chỉ dò cấu hình và trả LIVE_RTSP_MEASUREMENT_NOT_IMPLEMENTED; runner recovery cần tích hợp trước khi đo. [Runner legacy](../../../scripts/benchmark_multicamera_scientific.py) |

## 9. Thứ tự đóng blocker

1. Làm song song A01–A03, G01 và chuẩn bị G02/G03. Reviewers xử lý H01–H03 theo quyền được cấp. Codex có thể chuẩn bị ledger C04 và fixture C01/C02 khi bắt đầu công việc kỹ thuật.
2. Đóng B1/B2/B4 bằng consensus, review âm, clip thay thế, đủ 18.000 s và proof disjoint/membership. G02 ký đúng bộ tệp được loader dùng. Giữ Test seal trước khi chọn OP.
3. G03 phê duyệt coverage/evaluator và quyết định quyền chạy. Khi Gate cho phép và Research owner cấp quyền, chạy ablation và chọn OP trên Validation, khóa OP có SHA/timestamp, sau đó mới thực hiện Test độc lập. Gói Tuần 6 cần bảng theo cấu hình, biểu đồ FAR–delay và kết quả ngày/đêm.
4. C03 và H04 triển khai song song với xử lý dữ liệu. MT2/4 cần release dataset đã duyệt để đo lại, đủ seed, hai delta MT4 và kiểm video. Hoàn tất catalog ≥50 lỗi, bổ sung FN từ nguồn đánh giá hợp lệ nếu cần. C05 phục vụ xác nhận triển khai MT5 theo scope đề cương.

## 10. Lệnh kiểm và các bước tiếp theo

Chạy từ D:\DACN_NCKH. Lượt pytest tập trung bên dưới đã chạy với PYTHONDONTWRITEBYTECODE=1, tương đương cờ -B.

~~~powershell
git --no-optional-locks status --short --branch
git branch -avv
git remote -v
git worktree list --porcelain
git log -8 --oneline
git diff --cached --name-status
git diff --name-status
git ls-files --others --exclude-standard

$py = '.\.venv\Scripts\python.exe'
& $py -B -m pytest -q -p no:cacheprovider tests/test_week6_ablation_execution_guard.py tests/test_week6_event_metrics.py tests/test_week6_model_inputs.py tests/test_week6_validation_verification.py tests/test_week6_phase2.py tests/test_week6_infrastructure.py tests/test_week6_recovery_readiness.py --tb=short
Get-FileHash -Algorithm SHA256 runs/audits/week6/validation_gate_result.json,data/ground_truth/events.jsonl,data/negative_videos_manifest.json,datasets/vn_dataset/split_manifest.csv
~~~

Phép kiểm Gate trong audit gọi ValidationGateAuditor với các input mặc định và vô hiệu hóa hai writer trong bộ nhớ. Nếu cần lưu receipt kiểm tra mới, chỉ định thư mục mới. Exit 0 biểu thị chạy xong validator; đọc verdict và phase_3_eligible từ JSON.

~~~powershell
$auditOut = Join-Path (Get-Location) ('runs/audits/week6_recheck_' + [guid]::NewGuid().ToString('N'))
& $py -B scripts/validate_week6_gate.py --output-dir $auditOut
Get-Content (Join-Path $auditOut 'validation_gate_result.json') -Raw | ConvertFrom-Json | Select-Object validation_gate_status,phase_3_eligible,summary_metrics,active_blockers
~~~

Lệnh cho phiên kỹ thuật tiếp theo sau khi kiểm wrapper và cấp môi trường. Wrapper tạo run mới cho export, AVI benchmark, fixture parity và gói config/review. Cohort verifier cần context thật đã bàn giao. Test chữ ký cần host được phép tạo fixture OpenSSH tổng hợp.

~~~powershell
$run = 'runs/week6_finalization/week6_final_20261130_113259_308_81ba629b'
Get-FileHash "$run/reproduce_technical.ps1","$run/reproduce_technical.original.ps1"
& "$run/reproduce_technical.ps1"
& $py -B -m pytest -q -ra --tb=short -p no:cacheprovider tests/test_week6_cohort.py
& $py -B -m pytest -ra --tb=short -p no:cacheprovider tests/

# Đặt biến từ hồ sơ thật được Research owner bàn giao.
& $py -B -m scripts.week6.check_negative_cohort --research-root $researchRoot --signed-context $signedContext

# Chọn đầu ra mới và dùng manifest đã qua human review.
& $py -B scripts/validate_week6_error_reviews.py --manifest $reviewedErrorManifest --output $newValidationJson
~~~

Phase 3 **NOT_RUN**. Entry point và cấu hình cho ablation event và Test cần được duyệt trước khi có lệnh nghiệm thu. [Ablation package](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/ABLATION_EXECUTION_PACKAGE.md)

## 11. Evidence, run ID và mã thoát

| Evidence | SHA256 |
| --- | --- |
| runs/audits/week6/validation_gate_result.json | ccffb8a251e5d9b2f95a3b1a553d77c887c03e672df35042b6af87d3f2a2a61c |
| runs/audits/week6/validation_gt_review_worksheet.csv | 470e6110d784e90bf7a9eb537e9fa9709bf52eb8a673d5ebbf0d27759f8b8c2c |
| runs/audits/week6/validation_negative_review_manifest.csv | 1a060fdc6beabfc86ebd36520d9c384ebb92b75a867f82ff0f1a7a6c41773979 |
| runs/audits/week6/far_exposure_reconciliation.json | 34c4116f5960b8797d308e238a030a7318b38d2e1aa4e03dc6a2232d48db83a1 |
| data/ground_truth/events.jsonl | 8c6f30bbd057d5b5ae453feb64eb010387c2087ab9350ccea922ba04325bf7c3 |
| data/negative_videos_manifest.json | 5ba1855d624f65339f60fcd741ed2edc874ac5e327529a0d2c99c8460592ef23 |
| datasets/vn_dataset/split_manifest.csv | 2e7567b16d0aa378bb700a52fbc18e025440bb8131083422baa908a86f7c5fd4 |
| configs/experiments/week6_protocol.yaml | 25f1a8386505336a8dfe4b18cd1e950f5133e4e6b890c1d79e3d79a855d273ba |
| M0 · runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt | f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6 |
| Strategy C · runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/checkpoints/strategy_c_best.pt | 356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df |
| Run week6_final_20261130_113259_308_81ba629b · artifact_manifest.json | 28072a2fee5a7a1904e35164a6d2f73c702114fb394c8bc3f39cf7eede226368 |
| Run gốc · performance_retry.jsonl | 0d2483060e7dd8b807ef4a36e73f9d098824d702e136f4fa8abe222cbde50d35 |
| Run gốc · cross_backend_parity.jsonl | bae7df20a705aca855ad25eb7b3c8bb84e98fab6ffc1b03a0de8cf2dfd44cdfa |
| Cả hai benchmark · benchmark_sprint.py | 2b32a712da73aa0096a550c4f0d192a7569f4fcc2101d407ed6fbcb2dcdb8dc7 |
| Run week6_final_20261130_115218_331_81ba629b · performance.jsonl | c42259eccae091ed49514b9f71066b294f65ad310abaf46d73dbc559bb488da7 |
| Run tái lập · reproduction_receipts.jsonl | e70690d1bf3aa4d21f03a14b3349de22fec41170d90a637f7405bfb4d7e2985d |
| Run gốc · wrapper hiện hành / wrapper tại manifest và bản original | 62c21c60d9571d9d773038ad496f28aa244567b1cc93f9b6265a1d68297237fc / d8cef1c48af47668435b60602d0d7bec2697554f85deecf302861c27d641c5da |

| Lượt kiểm | Exit / kết quả |
| --- | --- |
| Audit hiện hành · Gate trong bộ nhớ | **0**, BLOCKED, provenance VALID, 0/5, 0/13, 0/18.000 s. |
| Audit hiện hành · pytest 7 module | **0**, 74 passed trong 32,35 s. |
| Audit hiện hành · pytest guard, cohort, event metrics, model inputs | **1**, 35 passed, 20 setup errors trong 13,06 s; ssh-keygen trả 255 khi thiết lập fixture. |
| Sprint gốc · export/performance | Lần đầu **1** do thiếu ABI receipt / đọc metadata, retry **0/0**. [Export](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/export_retry_console.log) · [Performance](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/performance_retry_console.log) |
| Run week6_final_20261130_115003_587_81ba629b | Receipt runtime exit_code=null; thiếu các stage sau. [Receipt](../../../runs/week6_finalization/week6_final_20261130_115003_587_81ba629b/reproduction_receipts.jsonl) |
| Run week6_final_20261130_115218_331_81ba629b | Bảy stage exit **0**, gồm export, performance, parity, gói ablation, gói review và focused test 9 passed. CPU hụt ngưỡng ở raw performance. [Receipt](../../../runs/week6_finalization/week6_final_20261130_115218_331_81ba629b/reproduction_receipts.jsonl) |
| Full-suite lịch sử · post-fix | **1**, 585 pass/1 fail/10 skip/1 deselect. [Log](../../../runs/week6_finalization/week6_final_20261130_113259_308_81ba629b/post_fix_full.log) |

## 12. Kết luận chưa xác minh

- **NOT_VERIFIED:** quyền nguồn, số video dương đủ chuẩn, tỷ lệ kiểm chéo 10%, số giờ âm hợp lệ theo khó/dễ, independence theo camera/cảnh và trust root production. [Audit dataset](../../../runs/week6_master_completion/master_20261129_cbb0ad36/04_FIREWATCH_DATASET_COMPLETION_REPORT.md) · [Trust Policy](TRUST_POLICY_V1_DESIGN.md)
- **NOT_VERIFIED:** RT-DETR đã train/eval đủ provenance, YOLO11n seed thứ ba, MT4 independent Test, MT3 official evaluator/coverage/OP lock, xác minh chữ ký cohort và full regression tại HEAD. [MT2](../../../runs/week6_master_completion/master_20261129_cbb0ad36/MT2_MODEL_EVIDENCE.md) · [Cohort test](../../../tests/test_week6_cohort.py) · [Guard](../../../scripts/run_week6_ablation.py)
- **NOT_RUN trong audit:** Phase 3, scientific ablation, Test khoa học, export mới, training, camera network, alert delivery và Docker soak. Benchmark và export trong báo cáo dùng raw artifact có sẵn. Thay đổi trong workspace giới hạn ở báo cáo này.
