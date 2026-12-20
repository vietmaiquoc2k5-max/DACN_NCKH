# Hướng Dẫn Thẩm Định Độc Lập Dữ Liệu Video Âm Tính (Negative Ground Truth Protocol)

## 1. Mục Đích
Thẩm định tính chất âm tính độc lập (Ground Truth) cho 79 luồng video giám sát thực tế nhằm đảm bảo tính khoa học tuyệt đối khi đo lường Tỷ Lệ Báo Động Giả (False Alarm Rate - FAR).

## 2. Nguyên Tắc Bắt Buộc
1. **Độc lập hoàn toàn với AI:** Người thẩm định (Annotator) chỉ quan sát trực quan tệp video nguồn gốc, tuyệt đối không được xem trước kết quả dự đoán (bounding boxes / alert timestamps) của mô hình YOLO hay ByteTrack.
2. **Quy tắc 2 Thẩm Định Viên Độc Lập (Dual-Annotator Consensus):**
   - Annotator 01 và Annotator 02 gán nhãn độc lập.
   - Trạng thái `VERIFIED_NEGATIVE` chỉ được công nhận khi cả hai Annotator đều đồng thuận rằng toàn bộ luồng video không chứa khói cháy hoặc lửa thật và đáp ứng các tiêu chí âm tính của protocol.
3. **Phân Loại Nhãn Semantics:**
   - `VERIFIED_NEGATIVE`: Đã xem toàn bộ video và xác nhận không có khói cháy, lửa hoặc đoạn nghi vấn chưa giải quyết. Có thể có nhiễu âm tính đã xác định theo protocol.
   - `CONTAINS_FIRE`: Có ngọn lửa thật (ghi rõ mốc giây bắt đầu và kết thúc).
   - `CONTAINS_SMOKE`: Có khói cháy thật (ghi rõ mốc giây).
   - `UNCERTAIN`: Hình ảnh mờ, khuất tầm nhìn, nghi ngờ cần hội chẩn (Adjudication).
   - `PENDING_REVIEW`: Đang chờ thẩm định viên xem xét.
4. **Xử Lý Nhiễu Quang Học (Nhiễu Không Phải Cháy):**
   - Đèn xe, ánh hoàng hôn, đèn pha rọi, bóng nước phản chiếu, hơi nước công nghiệp, bụi mù, tia lửa hàn điện... phải được ghi nhận rõ là CẢNH NHIỄU ÂM TÍNH (Hard Negatives), không được gán nhãn cháy.

## 3. Khí thải phương tiện giao thông

**Phiên bản `vehicle-exhaust-v1.0`.** Chủ dự án phê duyệt trong cuộc trao đổi ChatGPT ngày 20/12/2026 và nêu lại quy tắc trong yêu cầu FireWatch V14.8. Áp dụng nhất quán cho toàn bộ dataset, trên mọi split, khi gán nhãn mới, hoàn tất bản nháp hoặc xem xét lại theo quy trình được phép.

| Quan sát xác nhận được | Cách gán nhãn |
| --- | --- |
| Khí thải thông thường từ ống xả xe máy, ô tô, xe buýt hoặc phương tiện khác, không có dấu hiệu cháy bất thường | Ghi là nhiễu âm tính (hard negative). Ghi nguồn khí thải và các khoảng thời gian quan sát trong ghi chú. Trong Negative Review, dùng `OTHER` ở **Tình huống gây nhiễu chính**. Không tạo event `FIRE` hoặc `SMOKE` cho các đoạn khí thải thông thường. |
| Khói phát sinh do phương tiện bị cháy | Tạo event `SMOKE` với onset/offset trên frame nguồn. Ở cấp video âm tính, chọn `CONTAINS_SMOKE` nếu chỉ có khói cháy. |
| Lửa phát sinh do phương tiện bị cháy | Tạo event `FIRE` với onset/offset trên frame nguồn. Chọn `CONTAINS_FIRE` ở cấp video âm tính và ghi riêng event `SMOKE` nếu có khói cháy. |
| Chưa xác định được nguồn khói hoặc chưa phân biệt được khí thải thông thường với khói cháy | Giữ `UNCERTAIN` và mô tả lý do cùng mốc quan sát. Nếu xác định được biên trên frame nguồn, có thể ghi khoảng `UNCERTAIN`. |

Chỉ chọn `VERIFIED_NEGATIVE` ở cấp video sau khi xem hết nguồn và xác nhận toàn bộ video đủ tiêu chí âm tính. Trong Studio, quyết định này yêu cầu `events` và `uncertain_intervals` đều rỗng. Hai reviewer vẫn đánh giá độc lập theo quy trình hiện hành.

Các review đã khóa và trạng thái `HOLD` được bảo toàn. Chuyển trường hợp có bằng chứng cho thấy cách phân loại có thể bị ảnh hưởng đến người có thẩm quyền theo quy trình xem xét lại hoặc phân xử. Việc áp dụng quy tắc không tự đổi split, cohort, exposure hoặc kết quả Scientific Gate.
