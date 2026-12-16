# Giai đoạn 3 · Review candidate lỗi M0

Chạy từ thư mục repository.

```powershell
.\.venv\Scripts\python.exe -B -m scripts.week6.inspect_m0_candidate --list
.\.venv\Scripts\python.exe -B -m scripts.week6.inspect_m0_candidate --case ERR_006
.\.venv\Scripts\python.exe -B -m scripts.week6.inspect_m0_candidate --case ERR_006 --play
```

`--case` in vị trí video, PTS/frame, prediction, confidence, đường dẫn ảnh bằng chứng và SHA nguồn đã đối chiếu. `--play` mở ngữ cảnh ±5 giây quanh PTS bằng ffplay nếu đã có. Đây là preview. Mở nguồn đầy đủ nếu cần quyết định từ ngữ cảnh dài hơn. Với PTS HOLD, điều phối viên phải xác định frame/PTS đúng trước khi phân loại.

Dùng [hàng đợi](ERROR_REVIEW_QUEUE.csv) và [38 case PTS HOLD](ERROR_PTS_HOLD_QUEUE.csv). Cột `historical_14_mismatch_subset` đánh dấu 14 case từng lệch frame/PTS. V5 có phạm vi HOLD rộng hơn. Tập Test dùng cho hậu kiểm và không tham gia tuning.

Điều phối viên giữ manifest pin nguyên vẹn và phát bản review private theo SOP đi kèm catalog. Hai reviewer chấm độc lập, có evidence, quyết định, cause và timestamp UTC. Bất đồng chuyển adjudicator. CLI này chỉ đọc evidence. Dùng bản CSV đã adjudicate làm receipt bàn giao, rồi kiểm tra integrity bằng validator hiện hành.

```powershell
.\.venv\Scripts\python.exe -B -m scripts.week6.validate_failure_catalog --manifest "<completed-private-review.csv>" --negative-manifest data/negative_videos_manifest.json --expected-checkpoint-sha256 f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6 --output-json "<new-validation-receipt.json>"
```

Kết quả `VALID_INTEGRITY` chỉ cho biết dữ liệu qua kiểm tra cấu trúc/provenance. Kiểm tra riêng `acceptance_status` và `human_verified` trong receipt.
