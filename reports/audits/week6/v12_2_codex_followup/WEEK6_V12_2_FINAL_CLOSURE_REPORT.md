# FireWatch Tuần 6 — V12.2 Codex

HEAD local và GitHub được đối chiếu tại `6712714cc8b5078e17577a858578ac6be965ee32` trên `week6/technical-closure-20261208`. Bản sửa hiện **LOCAL_UNCOMMITTED**. Xem `SOURCE.diff` và fingerprint trong `raw/COMMANDS.json`.

| Hạng mục | Kết quả | Bằng chứng |
| --- | --- | --- |
| Browser Edge | PASS | 3 passed in 135.74s (0:02:15), exit 0 |
| Trust verifier and candidate | PASS | 40 passed in 13.94s, exit 0 |
| Full regression | PASS | 1326 passed, 15 skipped, 1 warning, 83 subtests passed in 373.93s (0:06:13), exit 0 |
| D-Fire | VERIFIED | 12983 images, 19589 bboxes. Internal materialization and preflight only |
| Exports / FPS | PASS | OpenVINO CPU 7.704; TensorRT FP32 21.873; TensorRT FP16 42.394 FPS/stream, all 3/3 |
| Scientific Gate | BLOCKED | 0/5 positive, 0 s exposure, phase_3_eligible=false |
| Error catalog | BLOCKED | 0/50 accepted; 22 submissions and 38 PTS HOLD |
| Official experiment | NOT_RUN | No official Operating Point, ablation, FAR or delay results |

## Đã sửa

`src/trust_verifier.py` giữ riêng kết quả kiểm receipt và nghiệm thu khoa học. Gate chỉ báo đếm chẩn đoán khi chưa bind tập sự kiện, timeline/cohort và phạm vi permit từ nguồn đã pin độc lập. Dữ liệu bundle sai kiểu được trả về dưới dạng Gate BLOCKED. `tests/test_week6_trust_verifier.py` kiểm đúng contract này. Giữ nguyên Phase 3 guard và sản phẩm reviewer. Không phát hành trust root hay chữ ký.

Lỗi WinError 5 trong full suite bàn giao thuộc thao tác publish file fixture trên Windows. Ca atomic no-replace đã pass riêng trong log bàn giao. Lượt mới dùng native Windows và fixture riêng. Log lỗi gốc được giữ; xem TARGETED/FULL mới để kết luận.

## Điều kiện khoa học

D-Fire nội bộ có 9.037/1.793/2.153 ảnh theo Train/Validation/Test, manifest SHA-256 `c246458a7bf274b1c55ba06f578ef2125009e66d688b604e3f384045286ab3c2`. Các dòng nguồn lịch sử còn trong strict gồm 598 Train, 154 Validation, 991 Test PA1; 653 nhóm near-duplicate vẫn cách ly. Scientific Gate chỉ ghi nhận 0 giây, thiếu 18.000 giây. Trong ledger lịch sử 19.044,44 giây, có 1.197,36 giây thuộc ứng viên Validation có EOF kỹ thuật; chưa phải exposure đã chấp nhận. Với 0 giây, FAR không xác định.

Studio đang chạy tại http://127.0.0.1:8514 và đã được mở. Vai trò và thao tác cụ thể nằm trong `HUMAN_ACTIONS_REQUIRED.md` và `HUMAN_REVIEW_RESUME_COMMANDS.md`. Giữ ranh giới Tuần 6. Commit và push chờ phê duyệt.
