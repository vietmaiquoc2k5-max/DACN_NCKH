# Bảo mật và phạm vi PR #4 — W8V4-20261130-7d6cb0ac

**BLOCKED cho phát hành. CRITICAL: private key MediaMTX trong lịch sử công khai.** Git xác thực blob auto.key tại commit cfb69aac có header private key. Commit này là tổ tiên của cả origin/main và ứng viên công khai. Tệp bị xóa trong 2354f627 và không còn ở HEAD, nhưng lịch sử vẫn giữ blob. Không phát hành hoặc dùng lại khóa/chứng thư cũ. Thu hồi nếu có thể, thay khóa và chứng thư trên mọi dịch vụ từng dùng chúng, rồi báo quản trị viên xem xét xử lý lịch sử theo quy trình riêng. Giá trị khóa không được in, sao chép vào báo cáo hoặc thay đổi lịch sử.

Git diff --name-status -z origin/main...origin/publish/week6-hardening exit 0, git diff --stat cùng phạm vi exit 0. Phạm vi local đầy đủ: **6,535** tệp. Chốt SHA 7d6cb0ac38006d9028e0ce0fdc85c8297f766916. Dòng stat: 6535 files changed, 2974557 insertions(+), 34 deletions(-). [PR scope CSV](PR_FILE_SCOPE_MANIFEST.csv).

| Loại | Số tệp |
|---|---:|
| CONFIGURATION | 1607 |
| DATASET | 13 |
| DOCUMENTATION | 97 |
| GENERATED_ARTIFACT | 3355 |
| GROUND_TRUTH | 13 |
| LOG | 498 |
| OTHER_REVIEW | 800 |
| SOURCE | 105 |
| TEST | 47 |

## Đang có trên GitHub

| Path | Byte trong checkout | Trạng thái |
|---|---:|---|
| uploads/VN_POS_07.mp4 | 15,932,651 | Trong cây GitHub ứng viên và cần duyệt |
| uploads/VN_POS_10.mp4 | 25,978,922 | Trong cây GitHub ứng viên và cần duyệt |
| runs/benchmarks/week7/rtsp_phase2.db | 45,056 | Trong cây GitHub ứng viên và cần duyệt |
| runs/benchmarks/week7/rtsp_phase2_metrics.db | 53,248 | Trong cây GitHub ứng viên và cần duyệt |
| telegram_test_error.txt | 4,048 | Trong cây GitHub ứng viên và cần duyệt |
| telegram_test_result.txt | 145,420 | Trong cây GitHub ứng viên và cần duyệt |

Video có trong cây công khai ứng viên. Bằng chứng quyền/PII chưa được xác nhận, cần chủ dữ liệu duyệt và lập phương án giảm phơi nhiễm. Chỉ kiểm tên/metadata, không có xác nhận footage đã khử định danh. SQLite mở read-only immutable; kiểm schema, không đọc giá trị bản ghi: runs/benchmarks/week7/rtsp_phase2.db: 6 bảng, cột có tên liên quan camera/nguồn/vị trí/ảnh=True; runs/benchmarks/week7/rtsp_phase2_metrics.db: 6 bảng, cột có tên liên quan camera/nguồn/vị trí/ảnh=True. Tên cột chỉ cảnh báo phạm vi privacy, không chứng minh có GPS/private URI thực tế.

Quét 6,240 tệp văn bản thay đổi còn ở candidate, giới hạn 1 MiB mỗi tệp. 1 ứng viên pattern, gồm cả fixture/example; bảng [match đã che](PUBLICATION_REDACTED_MATCHES.csv) chỉ có path, dòng và loại. Hai Telegram log ưu tiên có 0 match pattern trong lượt quét này. Pattern không chứng minh toàn bộ tập sạch; các match giả định chưa được nâng thành credential thật, ngoài private key lịch sử đã xác định ở trên. Không đưa raw DB, media hoặc logs vào commit tài liệu.

Đối chiếu match duy nhất trực tiếp trong blob HEAD: docs/multicamera_rtsp_benchmark_report.md dòng 25 dùng trường credential đã mask, không phải mật khẩu đọc được. Hai video, hai DB và hai Telegram log ưu tiên đã tracked ở cả main lẫn candidate, nên không hiện trong diff PR 6.535 tệp. Đây là phơi nhiễm hiện hữu ngoài diff.
