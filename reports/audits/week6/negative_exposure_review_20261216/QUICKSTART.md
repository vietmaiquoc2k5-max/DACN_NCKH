# Bàn giao Giai đoạn 2 · Negative Exposure Review

Mở PowerShell tại thư mục dự án và dùng tài khoản Studio đã cấp.

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

1. Mở **Negative Review → Draft âm tính của tôi**. Studio đưa các draft của chính tài khoản khớp SHA vào danh sách, theo thời lượng kỹ thuật từ dài xuống ngắn. Nhấn **Mở / tiếp tục phiên review** để giữ bản nháp đã có. Draft có lửa, khói hoặc chưa chắc chắn nằm trong **Ứng viên kỹ thuật**, cùng nhãn từ tài khoản của bạn để xử lý riêng.
2. Chuyển sang **Chưa có quyết định của tôi** cho các nguồn mới, sắp theo thời lượng kỹ thuật. Đối chiếu SHA khi mở video. Trong cùng lượt xem, ghi **Ánh sáng trong video** bằng DAY, NIGHT, MIXED hoặc UNKNOWN và chọn **Tình huống gây nhiễu chính**. Có thể để trống và lưu tiếp khi chưa đủ bằng chứng.
3. Ghi nhận lửa, khói hoặc khoảng chưa chắc chắn bằng các frame onset/offset có PTS nguồn. Chọn quyết định semantic, điền evidence reference và tick xác nhận xem hết nguồn hoặc độc lập theo đúng thực tế. **Save Draft** lưu revision. **Submit Review** khóa quyết định và metadata của revision.
4. Reviewer thứ hai dùng tài khoản riêng. **Single Reviewer Export** xuất receipt cá nhân vào thư mục private. Điều phối viên dùng **Adjudication** và **Export Report** cho gói có hai review. File riêng `negative_review_context.json` lưu ánh sáng, tình huống và các mốc PTS của nguồn tương ứng với revision. Signed interval ledger và coverage ghép cặp cần được xác minh riêng khi đưa vào Gate.

## Đọc tiến độ

- **Đã xem và lưu của tôi** cộng một lần mỗi source SHA có quyết định, evidence reference và xác nhận xem hết nguồn trong hàng đợi kỹ thuật. Có thể gồm draft và nguồn có hazard.
- **Đã Submit âm tính** là tổng kỹ thuật có quyết định âm tính của tài khoản đã Submit. Đây là tiến độ provisional của một reviewer.
- **Gate theo receipt Recovery V1** ghi exposure được nghiệm thu và số giờ còn thiếu từ receipt đã commit. Việc lưu draft và submit trong Studio không sửa receipt này.

[Hàng đợi đầy đủ](NEGATIVE_EXPOSURE_REVIEW_QUEUE.csv) · [Tổng hợp và SHA đầu vào](QUEUE_SUMMARY.json) · [Đề xuất cohort](COHORT_AMENDMENT_PROPOSAL.md)
