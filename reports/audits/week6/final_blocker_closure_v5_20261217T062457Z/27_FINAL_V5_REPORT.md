# FireWatch · Bàn giao kỹ thuật V5

Nhánh `week6/technical-closure-20261208`, local HEAD và remote HEAD tại preflight cùng là `c9dddf389309c5630775792d7b8017a90170a4d0`. Baseline A3 `b2af5d2aeabb5cf0bdaf6f243651748c6d00c7ec`. Source fingerprint, kết quả chạy và checksum tệp nằm trong [manifest](25_RUN_MANIFEST.json). [Phạm vi Git](02_GIT_BASELINE_AND_SCOPE.md)

| Phần | Trạng thái | Kết quả |
|---|---|---|
| Backup và bảo toàn | VERIFIED | Hai backup SQLite nhất quán và phục hồi được. 19 phiên GT và 64 revision M0 trước/sau; nội dung review đối chiếu khớp. |
| M0 review | PROVISIONAL | 22 SUBMITTED, draft `ERR_044` rev 3, 37 HOLD không có review, 0 NO_HOLD đang chờ submit. 21 nhận định FP, 1 uncertain (`ERR_006`), 0 TP, 0 lỗi độc lập VERIFIED. |
| Negative review | PARTIAL | 11 SUBMITTED, 4 DRAFT. Thay đổi từ V4 ở VN_NEG_01, 44, 45, 47, 49. Thiếu interval ở 44/45. Không có cặp reviewer độc lập hoặc adjudication. |
| Exposure | BLOCKED | 19.044,435984 giây candidate có hash khớp và receipt EOF lịch sử. 8.921,120001 giây đã có review đối chiếu, 0 giây consensus/eligible, thiếu 18.000 giây. FAR `null`. |
| PTS | PARTIAL | 38/38 có mapping kỹ thuật, 0 đủ điều kiện chuyển trạng thái theo ledger hiện hành, 38 chờ duyệt và vẫn HOLD. `ERR_044` có native PTS 42,040 s. |
| Bbox, duplicate và capacity | PARTIAL | 60 ca thiếu bbox gốc, thu hồi 0 và tái tạo 0 do cấu hình replay chưa xác định. 1.770 cặp đã đối chiếu, 0 duplicate chính xác, chưa có căn cứ gộp event. 59 đề xuất Train riêng; còn thiếu 50 lỗi VERIFIED. |
| Studio | IMPLEMENTED / TESTED | Giữ revision theo tab, reload có chủ đích khi xung đột, xác nhận revision sau lưu, đếm trạng thái và Next eligible. Median catalog 6,79 → 4,79 ms, lọc 31,12 → 24,76 ms; mở chứng cứ chưa nhanh hơn. |
| Regression | PARTIAL | Studio 62 passed. Khoa học 132 passed, 1 skipped. Full 1.209 passed, 5 failed do WinError 1314, 5 skipped, 0 setup errors, exit 1. [Báo cáo kiểm thử](21_REGRESSION_REPORT.md) |
| Scientific Gate | BLOCKED | Validator hiện hành ghi 0/5 positive agreement, 0/13 negative verified. Trust verifier và provenance có chữ ký còn thiếu. `phase_3_eligible=false`. |

PTS reconciliation là bằng chứng kỹ thuật cho mốc vị trí. Review gốc vẫn gắn với evidence và revision đã lưu. Chỉ áp dụng timestamp mới qua ledger được duyệt độc lập; chủ draft ERR_044 rà ngữ cảnh đã hiệu chỉnh. Việc đánh giá các ca đã submit chuyển sang reviewer thứ hai.

[Hành động theo ID](23_USER_ACTIONS_REQUIRED.md) · [Ma trận 14 yêu cầu](22_WEEK6_REQUIREMENTS_MATRIX.csv) · [Đề xuất commit](26_COMMIT_PROPOSAL.md)
