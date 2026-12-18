# FireWatch V7 · Báo cáo tích hợp ngày 18/12/2026

**PARTIAL. Scientific Gate BLOCKED. OP PROVISIONAL. Phase 3 chưa đủ điều kiện.** Không huấn luyện, đánh giá Test chính thức, tự xác minh GT, gửi cảnh báo thật hay merge vào main.

| Nội dung | Bằng chứng | Kết luận |
|---|---|---|
| Phạm vi Git | [Nhánh](BRANCH_RECONCILIATION.md), [commit](COMMIT_INTEGRATION_MATRIX.csv) | 8 nhánh ban đầu, base cdb403f8a04036c33702c6ac0b8f73de0d707e0b. Tích hợp chọn lọc runtime V2.3, giữ riêng cohort và lịch sử review. |
| Tệp cục bộ | [Inventory](WORKSPACE_INVENTORY.csv), [ngoài Git](EXTERNAL_ARTIFACTS.csv) | 14 checkout/bản sao FireWatch được khảo sát, 29.117 tệp có SHA, 8.743 liên kết ngoài Git. |
| GT và OP | [Kiểm tra khoa học](SCIENTIFIC_INTEGRITY_REPORT.md), [Gate](GATE.json) | Chặn tự nâng trạng thái. Lần sạch thiếu ba tệp riêng. Kiểm tra lại với tệp cục bộ xác nhận provenance VALID nhưng vẫn 0/5 sự kiện đồng thuận, 0/13 video âm được duyệt và 0/18.000 giây hợp lệ. FAR không xác định. |
| Hồi quy | [Kết quả](REGRESSION_REPORT.md), [CI mã cuối](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/50220642791) | Pytest 892 đạt, 9 bỏ qua, 83 subtest đạt. Unittest 391 lượt với 3 bỏ qua. Bốn test RTSP tùy chọn đạt ở lần chạy riêng. |
| Tuần 1–6 | [Đối chiếu](WEEK_READINESS.md), [60 cấu hình](EXECUTION_MATRIX.csv), [replay](EVENT_REPLAY.md) | Chưa đủ thực nghiệm MT1–MT4. Kiểm tra kỹ thuật [14 ca PTS](PTS_REPLAY.csv) khớp chính xác, vẫn HOLD. Chưa chứng nhận 50 lỗi. |
| MT5 | [Runtime](RUNTIME.md), [CPU](CPU.json), [CUDA](SOAK.json) | Staging RTSP tổng hợp 4 nguồn, luồng chậm nhất 12,139 FPS CPU và 23,516 FPS GPU. Coverage 40,46% và 78,55%. Soak 7.200,172 s, reconnect thủ công 1,75 s, 0 lỗi inference, 0 timeout. |
| Tuần 8 | [Bộ bàn giao](../../../deliverables/week8/README.md), [việc cần người](HUMAN_ACTION_REQUIRED.md) | Dùng lại bản IEEE 6 trang và 11 slide. Chưa duyệt toàn bộ số liệu lịch sử, chưa có video demo được xác nhận hoặc chữ ký. |

## Giới hạn

Kiểm kê có chọn lọc, không sao chép toàn bộ frame, môi trường, dữ liệu riêng hoặc các kho ngoài dự án. 19.596 bản trùng theo nội dung. 181 tệp có source SHA khác checkout cần đối chiếu trước tái sử dụng. Trường trống biểu thị chưa biết. Đường dẫn nhạy cảm được thay bằng mã cục bộ. Hai bản sao fix4-clean có thay đổi staged từ trước, không can thiệp. Không đề xuất tự động nhập các thay đổi của người dùng. Những báo cáo cũ chưa đối soát đầy đủ với raw artifact không được dùng làm kết luận mới.

Nguồn chạy staging c3bc813cb7979af326df898c1e525b0bcf0c00af. Mã sau cùng 14036aa2c0a1bfc1ccf71c179aa52814bdaaadea bổ sung runner offline và test, không thay runtime. Bản ghi soak được push tại [75535aca](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/75535acaf628afc554adf2c22bca7a04bdd9dcc9). Kiểm tra bằng git diff c3bc813c HEAD -- src scripts/profile_firewatch_v2.py. Các số liệu FPS trên là thông lượng inference, không chứng minh recall sự kiện, độ trễ phát hiện hay nhận cảnh báo. Chưa chạy lại toàn bộ parity, Compose end-to-end và training. Độ lệch ORT CUDA lịch sử vượt ngưỡng. Không có bằng chứng TensorRT native. Không dùng launcher cũ để cấp quyền khoa học.

Xem [ma trận](FINAL_ACCEPTANCE_MATRIX.csv), [lệnh](COMMANDS_AND_EXIT_CODES.md), [chỉ mục GitHub](GITHUB_EVIDENCE_INDEX.json) và [SHA-256](ARTIFACT_SHA256SUMS.txt). Hash công bố theo byte Git blob, không theo bản Windows tự đổi LF sang CRLF. Chỉ mục dùng SHA cố định cho bằng chứng đã commit, liên kết nhánh cho tệp tổng kết cùng commit. Chạy git show HEAD:đường_dẫn để đọc byte gốc.
