# Kiểm toán FireWatch Tuần 6 V4.0

**Quyết định: BLOCKED.** Tuần 6 chưa đủ bằng chứng để nghiệm thu. Đợt kiểm toán dừng ở bước kiểm tra Git theo mục 12 của V4.0 vì nhánh EOF chứa hai tệp bất thường chưa xác định được nguồn tạo. Chưa đủ điều kiện tích hợp vào `main` hoặc chuyển sang Phase 3.

## Snapshot Git

Repository `vietmaiquoc2k5-max/DACN_NCKH`. Working tree sạch tại thời điểm kiểm toán. Các ref dưới đây được đọc từ Git cục bộ trước khi tạo báo cáo này.

| Ref | SHA |
|---|---|
| `HEAD` và `fix/week6-eof-auditor-closure-20261208` | `43492525a849d37f2e32014cc3b4796532b88e47` |
| `main` | `2f768050edb8e5bbd062ff20747df1df2673de51` |
| `origin/main` lưu cục bộ | `469992308dae646d37ae2036fb9741ec5338d02e` |
| `fix-4` | `ac2ad282caa8b79a755cd6994070ce93821b2e95` |
| `week6/technical-closure-20261208` | `a852bcc15b9cb60c10395612632583601d239816` |
| `origin/audit/week6-human-review-20261206` lưu cục bộ | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` |

| Mốc so sánh | Merge base của nhánh EOF | Hơn / kém | Tệp trong diff ba chấm |
|---|---|---:|---:|
| `main` cục bộ | `2f768050edb8e5bbd062ff20747df1df2673de51` | 110 / 0 | 6.926 |
| `origin/main` lưu cục bộ | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | 21 / 20 | 203 |

`git ls-remote` trả mã `128` do lỗi kết nối qua proxy. HEAD trực tiếp trên GitHub chưa được xác minh.

Commit EOF sửa `scripts/audit_negative_video_technical_integrity.py`, `tests/test_negative_video_audit.py` và `docs/NEGATIVE_VIDEO_AUDIT_GUIDE.md`. Commit này thêm `deliverables/week6/week6_eof_auditor_closure_receipt_20261209.json` và `reports/WEEK6_EOF_AUDITOR_CLOSURE_REPORT_20261209.md`.

## Ma trận nghiệm thu

| Hạng mục | Trạng thái | Bằng chứng còn thiếu |
|---|---|---|
| MT1 — Dataset, GT và exposure | BLOCKED | Hồ sơ reviewer, split theo video, provenance và exposure hợp lệ. |
| MT2 — Detector, seed và metrics | Chưa xác minh | Có commit `55941296` về đánh giá D-Fire. Cần truy vết split, checkpoint, seed và kết quả thô. |
| MT3 — FAR, recall và delay | BLOCKED | Chưa xác nhận Gate đủ điều kiện và OP được chọn trên Val rồi khóa trước Test. |
| MT4 — Fine-tune, freeze và replay | Chưa xác minh | Ba cấu hình, tỷ lệ replay, seed và kết quả Test độc lập. |
| MT5 — Export và runtime | Chưa xác minh | Có commit `55604b3c` về export và benchmark. Cần xác minh parity, backend thực tế và FPS từng luồng. |
| Regression | Chưa xác minh trong V4.0 | Receipt có trong commit EOF. Cần đối chiếu lệnh, mã thoát, log gốc, checkout dùng khi chạy và 11 lỗi broad regression. |
| EOF audit | PARTIAL | Đã xác minh commit và danh mục tệp. Cần đọc logic, kiểm tra khả năng tái lập và truy vết `VN_NEG_10`, `VN_NEG_48`, `VN_POS_28`. |

## Blocker `FW6-P0-01`

Hai tệp `-remote --heads origin` và `witch fix-4` cùng trỏ tới blob `cc43a196718b20bde3e52dddb86941e01832615a`. `git log --all --full-history --diff-filter=A` ghi nhận chúng được thêm trong `ac2ad282caa8b79a755cd6994070ce93821b2e95` và xuất hiện trong lịch sử nhánh EOF qua `e44d85e46a36de2374e3b872f5c54e8142ded856`. `git ls-tree` không tìm thấy hai đường dẫn ở `origin/main` lưu cục bộ. Git xác định được commit đưa tệp vào. Nguồn tạo và mục đích của tệp vẫn chưa rõ.

**HUMAN** xác nhận nguồn tạo và mục đích, hoặc quyết định loại hai đường dẫn khỏi phạm vi tích hợp. **CODEX** kiểm tra lại diff ứng viên và đối chiếu với quyết định đó trước khi đánh giá khả năng tích hợp.

Phát hiện **1 blocker P0**. P1 và P2 chưa được kiểm đếm.

## Scientific Gate và regression

Positive consensus, negative verified, exposure hours và `phase_3_eligible` chưa được xác minh trong V4.0. Chưa truy vết được hồ sơ review của 39 frame trong lượt này. Báo cáo không ghi nhận exposure cho ba video đang chờ thẩm định. FAR chưa thể báo cáo. Khi exposure hợp lệ bằng 0, FAR là **UNDEFINED**.

Không chạy pytest trong lượt kiểm toán V4.0. Các kết quả 46, 77, 233 và broad regression là số liệu ghi trong [receipt, mục `test_runs`](../../../deliverables/week6/week6_eof_auditor_closure_receipt_20261209.json). Provenance của từng lượt, mã thoát và nguyên nhân từng ca lỗi cần được đối chiếu trước khi nghiệm thu.

## Điều kiện tiếp tục

- Người dùng xác nhận nguồn gốc hoặc phạm vi loại trừ hai tệp. Người dùng cung cấp hồ sơ reviewer và dữ liệu nguồn nếu các hồ sơ này chưa nằm trong commit.
- Trong phiên chỉ đọc, Codex kiểm tra lại ref GitHub, đối chiếu diff và log, truy vết Scientific Gate và hoàn thành ma trận.
- Nếu cần chạy lại regression, dùng checkout cô lập trong phiên có quyền ghi. Lưu lệnh, SHA checkout, phiên bản môi trường, mã thoát và log gốc.
