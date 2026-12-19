# HUMAN ACTIONS REQUIRED — FIREWATCH WEEK 6 (V12.0)

Mọi hạng mục đã `ACCEPTED` hợp lệ (`Rounding95`, `Geometry149`, `Test27 PA1`) được kế thừa nguyên vẹn và **không** yêu cầu review lại. Dưới đây là đúng các thao tác con người còn thiếu để mở khóa Scientific Gate, CPU idle-host và Phase 3.

---

```text
ACTION_REQUIRED

Task: 1. Phê duyệt Canonical AVI (POS_07, POS_08, POS_17, POS_18) và đề nghị chỉnh lý POS_08
Blocker: 0/5 sự kiện dương tính được Scientific Gate công nhận; timestamp POS_08 (25.80s) vượt duration thực (10.706s)
Studio launch command: Set-Location -LiteralPath 'D:\DACN_NCKH'; & '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
Studio URL: http://127.0.0.1:8514
Object IDs: POS_07, POS_08, POS_17, POS_18
Assigned reviewer: Chủ dự án (canonical AVI) -> annotator_02 (Đề nghị chỉnh lý POS_08) -> annotator_01 (Positive Review blind)
Exact steps:
  1) Chủ dự án ký duyệt 4 nguồn AVI trong ground_truth/AVI_CANONICAL_APPROVAL_PACKAGE.md theo SHA-256 và quyền sử dụng.
  2) annotator_02 mở trang 'Đề nghị chỉnh lý POS_08', nhập lý do ràng buộc bản khóa FIRE lịch sử & SMOKE hiện hành vào cùng canonical AVI, bấm 'Gửi yêu cầu'.
  3) Sau phê duyệt nguồn, annotator_01 mở 'Positive Review' thực hiện review blind cho POS_07, POS_08, POS_17, POS_18.
Recommended decision: Phê duyệt 4 AVI canonical; giữ cả hai revision POS_08 qua amendment (không clamp timestamp).
Reason: Bảo toàn lịch sử review, đúng protocol khoa học và đảm bảo nguồn video có SHA-256 truy nguyên.
Expected receipt: Signed canonical AVI approval receipt + POS_08 amendment record + Reviewer A/B blind submissions.
Resume command: .\.venv\Scripts\python.exe scripts/week6/collect_closure_evidence.py
```

---

```text
ACTION_REQUIRED

Task: 2. Hoàn tất Negative Review độc lập, Adjudication và thu bổ sung đủ 18.000 giây (5 giờ) Negative Exposure
Blocker: Valid negative exposure = 0 / 18.000 giây (remaining_seconds = 18.000s); 5 video âm VN_NEG_44/45/47/48/49 có lỗi giải mã/timeout FFmpeg
Studio launch command: Set-Location -LiteralPath 'D:\DACN_NCKH'; & '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
Studio URL: http://127.0.0.1:8514
Object IDs: VN_NEG_03, VN_NEG_51, VN_NEG_46, VN_NEG_42, VN_NEG_43, VN_NEG_50, VN_NEG_52, VN_NEG_53, LOCAL_ACQUISITION_01..07
Assigned reviewer: Lê Minh Thiên & Mai Quốc Việt (hai reviewer độc lập A/B) + adjudicator
Exact steps:
  1) Xác minh tính độc lập cho VN_NEG_03, VN_NEG_51.
  2) annotator_02 mở 'Negative Review' hoàn tất draft VN_NEG_46.
  3) adjudicator mở 'Adjudication' phân xử bất đồng VN_NEG_42, 43, 50, 52, 53.
  4) Thu video âm tính thật theo exposure/EXPOSURE_CLOSURE_PLAN.csv (đủ 18.000s sạch, có cảnh nhiễu, đã kiểm tra quyền & làm mờ mặt/biển số), đưa vào D:\week4_private_human_review\heldout_validation_incoming và tiếp nhận qua trang 'Tiếp nhận video âm tính'.
Recommended decision: Giữ ngoài exposure 5 file lỗi decode (VN_NEG_44/45/47/48/49); bổ sung nguồn held-out mới sạch decode.
Reason: Protocol cấm tính thời lượng từ stream lỗi decode hoặc video lặp/tổng hợp.
Expected receipt: Signed negative review A/B receipts + adjudication receipts + >=18,000s audited exposure ledger.
Resume command: .\.venv\Scripts\python.exe scripts/week6/collect_closure_evidence.py
```

---

```text
ACTION_REQUIRED

Task: 3. Phê duyệt độc lập M0 PTS Ledger (38 ca HOLD) và xác nhận >= 50 lỗi FP/FN
Blocker: 0/50 lỗi FP/FN được nghiệm thu chính thức; 38/60 ứng viên đang HOLD chờ ký ledger PTS
Studio launch command: Set-Location -LiteralPath 'D:\DACN_NCKH'; & '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
Studio URL: http://127.0.0.1:8514
Object IDs: 38 mapping trong error_analysis/M0_PTS_APPROVAL_LEDGER.csv + ERR_001..ERR_060 (lưu ý ERR_044 kiểm lại anchor sau PTS; 19 ca Test chỉ audit)
Assigned reviewer: Người phê duyệt PTS độc lập + annotator_01 / annotator_02
Exact steps:
  1) Kiểm tra đối soát và ký duyệt error_analysis/M0_PTS_APPROVAL_LEDGER.csv.
  2) Mở trang 'Error Catalog Review', tái sử dụng 22 submission hiện có và hoàn tất xác minh độc lập để đạt >= 50 lỗi FP/FN hợp lệ.
Recommended decision: Ký duyệt từng mapping PTS hợp lệ trong ledger; tách riêng 19 ca Test chỉ dùng để audit.
Reason: Đảm bảo đủ chỉ tiêu >=50 lỗi đã xác minh theo đề cương mà không rò rỉ dữ liệu Test.
Expected receipt: Signed M0_PTS_APPROVAL_LEDGER receipt + >=50 verified error records.
Resume command: .\.venv\Scripts\python.exe scripts/week6/validate_failure_catalog.py
```

---

```text
ACTION_REQUIRED

Task: 4. Cấp Trust Root Public Keys, Checkpoint Lineage & Training/Phase 3 Permits
Blocker: Gate báo TRUST_VERIFIER_NOT_PROVISIONED; training_authorized=false; gate_authorized=false
Studio launch command: N/A (Quyết định quản trị trực tiếp của chủ dự án)
Studio URL: N/A
Object IDs: TRUST_ROOT, M0_f3631798, STRATEGY_C_356a288f, DFIRE_CLEAN_V1_c246458a
Assigned reviewer: Chủ dự án (Lê Minh Thiên & Mai Quốc Việt)
Exact steps:
  1) Cấp public key theo role & cấu hình trust verifier theo permits/ACCEPTANCE_INPUTS.md.
  2) Phê duyệt permit training (sau khi duyệt quarantine DFIRE_CLEAN_V1) và permit Phase 3 (sau khi Gate PASS).
Recommended decision: Giữ fail-closed cho tới khi đủ chữ ký thực và permit bind đúng SHA-256.
Reason: Đảm bảo tính toàn vẹn khoa học và khả năng tái lập.
Expected receipt: Provisioned trust verifier receipt + signed training/Phase 3 permit JSON.
Resume command: .\.venv\Scripts\python.exe scripts/week6/collect_closure_evidence.py
```

---

```text
ACTION_REQUIRED

Task: 5. Đo xác nhận lại OpenVINO CPU 4 luồng trên máy rảnh tải (Idle Host)
Blocker: Preflight CPU hiện tại 40.3% (trước đó 75.25%, fczf.exe / FC Online chiếm >50% CPU) và xung nhịp CPU bị ghim 2496 MHz
Studio launch command: N/A (PowerShell)
Studio URL: N/A
Object IDs: OPENVINO_CPU_FP32_B4_IDLE_HOST
Assigned reviewer: Chủ dự án
Exact steps:
  1) Thoát hẳn FC Online (fczf.exe) và các ứng dụng nặng (Discord/Chrome), chuyển Windows Power Mode sang Best Performance, đợi tải CPU nền < 15%.
  2) Chạy lệnh đo độc lập bên dưới.
Recommended decision: Chỉ nghiệm thu OpenVINO CPU >=5 FPS/luồng trên bản V11.2/V12 khi tải nền < 15%.
Reason: Loại trừ nhiễu do tiến trình ngoài dự án (V10.0 máy rảnh đã đạt 6.813 FPS/luồng).
Expected receipt: raw/cpu/cpu_BENCHMARK.json với 3/3 lượt slowest_stream_fps >= 5.0 và CPU.exit = 0.
Resume command: powershell -ExecutionPolicy Bypass -File reports/audits/week6/v11_2_blocker_closure/RUN_OPENVINO_CPU.ps1
```
