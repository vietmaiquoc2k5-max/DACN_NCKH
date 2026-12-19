# HUMAN ACTIONS REQUIRED — FIREWATCH WEEK 6 (V12.1)

Toàn bộ các hạng mục kỹ thuật độc lập đã được hoàn tất (**`DFIRE_CLEAN_V1` Ultralytics loader preflight PASS**, **OpenVINO CPU 4 luồng idle-host 3/3 PASS**, **TensorRT GPU FP32 & FP16 4 luồng 3/3 PASS**, **Full Regression `1317 passed, exit 0`**). Các hạng mục đã `ACCEPTED` (`Rounding95`, `Geometry149`, `Test27 PA1`) được bảo toàn nguyên vẹn.

Chỉ còn đúng **4 thao tác bắt buộc của con người** để mở khóa Scientific Gate và Phase 3:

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
Resume command: .\.venv\Scripts\python.exe scripts/week6/collect_closure_evidence.py
```

```text
ACTION_REQUIRED

Task: 2. Hoàn tất Negative Review độc lập, Adjudication và thu bổ sung đủ 18.000 giây (5 giờ) Negative Exposure
Blocker: Valid negative exposure = 0 / 18.000 giây (remaining_seconds = 18.000s); 5 video âm VN_NEG_44/45/47/48/49 giữ ngoài exposure do lỗi decode/timeout FFmpeg
Studio launch command: Set-Location -LiteralPath 'D:\DACN_NCKH'; & '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
Studio URL: http://127.0.0.1:8514
Object IDs: VN_NEG_03, VN_NEG_51, VN_NEG_46, VN_NEG_42, VN_NEG_43, VN_NEG_50, VN_NEG_52, VN_NEG_53, LOCAL_ACQUISITION_01..07
Assigned reviewer: Lê Minh Thiên & Mai Quốc Việt (hai reviewer độc lập A/B) + adjudicator
Exact steps:
  1) Xác minh tính độc lập cho VN_NEG_03, VN_NEG_51.
  2) annotator_02 mở 'Negative Review' hoàn tất draft VN_NEG_46.
  3) adjudicator mở 'Adjudication' phân xử bất đồng VN_NEG_42, 43, 50, 52, 53.
  4) Thu video âm tính thật theo exposure/EXPOSURE_CLOSURE_PLAN.csv (đủ 18.000s sạch, có cảnh nhiễu, kiểm quyền & làm mờ mặt/biển số), đưa vào D:\week4_private_human_review\heldout_validation_incoming và tiếp nhận qua trang 'Tiếp nhận video âm tính'.
Resume command: .\.venv\Scripts\python.exe scripts/week6/collect_closure_evidence.py
```

```text
ACTION_REQUIRED

Task: 3. Phê duyệt độc lập M0 PTS Ledger (38 ca HOLD) và xác nhận >= 50 lỗi FP/FN
Blocker: 0/50 lỗi FP/FN được nghiệm thu chính thức; 38/60 ứng viên đang HOLD chờ ký ledger PTS
Studio launch command: Set-Location -LiteralPath 'D:\DACN_NCKH'; & '.\.venv\Scripts\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
Studio URL: http://127.0.0.1:8514
Object IDs: 38 mapping trong error_analysis/M0_PTS_APPROVAL_LEDGER.csv + ERR_001..ERR_060 (ERR_044 kiểm lại anchor sau PTS; 19 ca Test chỉ audit)
Assigned reviewer: Người phê duyệt PTS độc lập + annotator_01 / annotator_02
Exact steps:
  1) Kiểm tra đối soát và ký duyệt error_analysis/M0_PTS_APPROVAL_LEDGER.csv.
  2) Mở trang 'Error Catalog Review', tái sử dụng 22 submission hiện có và hoàn tất xác minh độc lập để đạt >= 50 lỗi FP/FN hợp lệ.
Resume command: .\.venv\Scripts\python.exe scripts/week6/validate_failure_catalog.py
```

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
Resume command: .\.venv\Scripts\python.exe scripts/week6/collect_closure_evidence.py
```
