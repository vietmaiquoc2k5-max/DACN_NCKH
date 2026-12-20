# FireWatch V7.2 · Bàn giao kỹ thuật

**PARTIAL · Scientific Gate BLOCKED · phase_3_eligible=false · Operating Point PROVISIONAL**

[Ma trận MT1–MT5](FINAL_ACCEPTANCE_MATRIX.csv) · [Tuần 1–8](WEEK_1_TO_8_STATUS.md) · [Điều kiện còn thiếu](REMAINING_BLOCKERS.md) · [Video 03:10](DEMO.mp4)

Trên integration/firewatch-final-closure-20261218, mốc ban đầu 9fb6902157b1bc61a1aa210264f8bb2b11663d8d trùng remote. Đã kiểm tra 9 worktree và [19 commit Tuần 6](BRANCH_RECONCILIATION.md) đến fa705cf6. Không merge, không chỉnh nhánh khác hoặc GT. Bộ bằng chứng trước có 52 blob Git khớp checksum. Kết quả staging giữ nguyên phạm vi phiên đo gốc.

## Kết quả chính

1. **Dữ liệu.** [Ma trận](ARTIFACT_PROVENANCE_MATRIX.csv) có 8.924 tham chiếu khớp kích thước và SHA-256. Nhóm 181 SOURCE_MISMATCH khác revision checkout, kể cả khi là tổ tiên. Nhóm ngoài gồm 8.733 MISSING_RUN_RECEIPT và 10 BYTE_MATCH_ONLY có khai báo chưa đủ xác nhận. Không có VERIFIED_PROVENANCE từ phép đối chiếu này. MISSING_ARTIFACT áp dụng riêng cho strategy_c_best.pt cục bộ. HUMAN_APPROVAL_REQUIRED cho quyền và quyết định nguồn. [Hai fix4-clean](FIX4.log) đều có 29.045 mục D đã stage, không thay index.
2. **Leakage.** [Quét ảnh](SPLITS.json) đọc 21.527 D-Fire và 3.121 VN, không có lỗi decode hay cặp raw/pixel trùng xuyên split. 143 video trong manifest VN không có ID xuất hiện ở hai split. dHash tìm 132.670 cặp D-Fire nội bộ, 241 VN và 274 chéo kho cần đối chiếu theo nhóm. Đây là bộ gốc cục bộ, không phải kết luận về DFIRE_CLEAN_V1, độc lập camera hoặc quyền. Không dùng Test để chọn model. Không chuyển các cặp này thành phiếu mới.
3. **MT2–MT4.** [R18](RTDETR_R18_READINESS.md) đã kiểm trọng số và smoke CUDA. [Baseline và replay](BASELINE_READINESS.md) nêu hai cách tính 20% và checkpoint thiếu liên kết. Exposure hợp lệ bằng 0 nên FAR và CI undefined. Không suy sự kiện từ box đơn lẻ. Không chạy official training, chọn người thắng hay khóa OP.
4. **Export.** [Batch 4](PRODUCTION_PARITY_REPORT.md) tắt TF32 đạt cả ba thuật toán trên fixture FP32, bật TF32 thất bại dù 43/43 detection khớp. B1 vẫn vượt sai số ở EXHAUSTIVE và HEURISTIC khi tắt TF32. [TensorRT](TENSORRT_REPORT.md) có bằng chứng nhánh khác trên RTX 4050. Không đổi production.
5. **Hệ thống.** [Staging](SYSTEM_ACCEPTANCE_REPORT.md) giữ soak 7.200,140 s, GPU chậm nhất 22,876 FPS, coverage 76,88%. Bổ sung lệnh SMTP độc lập có mock test và [bản ghi Chrome](DEMO_READINESS.md) bốn RTSP tổng hợp, box giả lập, SQLite thật và phục hồi có lệnh Reconnect. Không gửi cảnh báo thật.
6. **Hồi quy.** [932 đạt, 6 bỏ qua](REGRESSION_REPORT.md), 1 cảnh báo. Không cộng test chồng lặp. [Lệnh](COMMANDS_AND_EXIT_CODES.md), [thay đổi](SOURCE_CHANGE_MATRIX.csv), [runbook](POST_GATE_EXPERIMENT_RUNBOOK.md), [index](GITHUB_EVIDENCE_INDEX.json) và [SHA-256](ARTIFACT_SHA256SUMS.txt).

## Phụ lục cập nhật tài liệu bảo vệ

[Báo cáo khoa học 7 trang](../../../deliverables/week8/FINAL_SCIENTIFIC_REPORT.pdf) · [IEEE 6 trang](../../../deliverables/week8/IEEE_MANUSCRIPT.pdf) · [12 slide](../../../deliverables/week8/DEFENSE_PRESENTATION.pptx). Giữ bản nguồn V7.1 làm mốc bảo toàn kết quả. Khi trình bày dùng phụ lục này thay các nhận định cũ về thiếu runner R18, batch 4, TensorRT ở nhánh khác và tình trạng ghi hình. Không chuyển số đo fixture sang kết quả nghiên cứu.

[Render thực tế](RENDER.json) từ PDF và PowerPoint xuất PDF có 25 trang, không phát hiện từ vượt khung trang hoặc ký tự thay thế. Xem [báo cáo](FINAL_SCIENTIFIC_REPORT.jpg), [bài báo](IEEE_MANUSCRIPT.jpg), [slide](v72slides.jpg). Quan sát ảnh tổng quan không thấy vỡ bố cục lớn. Không đảm bảo mọi glyph, bảng hoặc vùng chồng chữ ở mọi thiết bị. Cần phê duyệt phát hành riêng.
