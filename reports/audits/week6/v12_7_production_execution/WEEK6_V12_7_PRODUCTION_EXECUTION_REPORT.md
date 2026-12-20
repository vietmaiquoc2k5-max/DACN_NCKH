# FireWatch Week 6 V12.7

Source đã publication và remote tại lần kiểm tra đều là `12904b48cd1c3df16748de9d8e44537004672f4b`. Sửa B2 V12.7 và hồ sơ này chưa commit.

| Hạng mục | Trạng thái | Bằng chứng |
| --- | --- | --- |
| Published V12.2–V12.6 | VERIFIED | 62 V12.6 ZIP entries match Git bytes; 61 hashes; remote HEAD matches |
| Existing Studio | PARTIAL | HTTP 200; production process source/pins unverified; no restart |
| POS_08 amendment | PENDING_HUMAN | Inspect HUMAN_PROGRESS_RECEIPT.json before requesting any duplicate submission |
| Negative exposure | BLOCKED | 15 exclusions retained; 33 owner work items; 0 s newly eligible or admitted |
| Technical HOLD | PENDING_HUMAN | 4 source dossiers prepared; VN_NEG_48 requires the clean master |
| PTS import | PENDING_HUMAN | Unsigned, pinned checklist for 38 cases prepared; production roles and receipt needed |
| Error Catalog | BLOCKED | 22 M0 cases submitted; no new verified FP/FN or authorized mining |
| D-Fire | PENDING_HUMAN | 257-group authority dossier preserved; no new rights approvals |
| B2 input preflight | PASS | 9.037 Train + 1.793 Validation images and labels checked; initial MobileNetV3-Small weights verified and synthetic forward ran; official training NOT_RUN |
| Official experiment | NOT_RUN | Missing independently pinned authority scope and applicable production permits |
| Scientific Gate | BLOCKED | phase_3_eligible=false; 0 of 18,000 seconds eligible |
| Targeted | PASS | 50 passed in 33.39s, exit 0 |
| Full | PASS | 1339 passed, 15 skipped, 1 warning, 83 subtests passed in 384.25s (0:06:24), exit 0 |
| Browser | INHERITED | V12.6 10/10; no Studio/browser code changed |

48 nguồn ngoài cohort có 13997.549317 giây đạt kỹ thuật từ V12.6. 15 nguồn đã khớp Train/Test (7920.167867 giây) được giữ ngoài đề xuất. 33 nguồn còn lại (6077.381450 giây) có hàng đợi xác minh quyền, nhóm nguồn vật lý và split. Các SHA không tự chứng minh độc lập vật lý.

Trong cohort hiện hành, 1197.36 giây đạt kỹ thuật trước khi xét bốn hồ sơ HOLD. Bốn nguồn HOLD thêm 3849.526667 giây bằng chứng decode độc lập về bước kỹ thuật. Số này không phải thời lượng âm tính mới. VN_NEG_48 vẫn cần master sạch. Scientific Gate chấp nhận 0/18.000 giây. Phần cần thu mới chỉ tính sau khi các nguồn có thể khôi phục được quyết định, nên shortfall Gate hiện tại là 5 giờ.

Đọc ổn định kho Studio ghi nhận 32 submission và 32 submission khớp audit revision/payload. Fingerprint toàn kho Studio đã thay đổi kể từ V12.6. Đối chiếu riêng các review head đã ghi trong hồ sơ ở `HUMAN_PROGRESS_RECEIPT.json`. Kho M0 không thay đổi theo lần đọc cuối.

B2 preflight lần đầu vấp khác bố cục đường dẫn đã materialize. Trainer hỗ trợ cả hai bố cục; xác minh ảnh/nhãn Train/Val và membership vẫn bắt buộc, bộ Test không được mở. Raw log của các lượt lỗi được giữ lại. V12.6 ZIP bảo toàn checksum.
