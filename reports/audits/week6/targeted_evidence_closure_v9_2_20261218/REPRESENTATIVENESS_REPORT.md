# Tính đại diện của ứng viên nghiêm ngặt

Thống kê tính trên nhãn gốc theo inventory đã khóa. Tệp DFIRE_COVERAGE_COMPARISON.csv chứa số box Fire và Smoke, kích thước theo tỷ lệ diện tích ảnh (<1%, 1–<10%, ≥10%), số đối tượng mỗi ảnh, nhóm Fire/Smoke/Fire+Smoke/background và nhóm tiền tố nguồn. Box vượt biên được đếm riêng. Số đo là đặc tính dữ liệu thô trước khi reviewer xử lý bbox.

| Split | Số ảnh cũ → ứng viên | Background | Chỉ Fire | Chỉ Smoke | Fire + Smoke |
| --- | --- | --- | --- | --- | --- |
| Train | 17.221 → 9.037 | 7.833 → 3.595 | 944 → 442 | 4.681 → 2.426 | 3.763 → 2.574 |
| Val | 4.700 → 1.793 | 2.074 → 642 | 259 → 105 | 1.288 → 512 | 1.079 → 534 |
| Test | 2.153 → 2.153 | 1.002 → 1.002 | 110 → 110 | 593 → 593 | 448 → 448 |

Tỷ trọng AoF theo tiền tố giảm từ 39,04% xuống 13,08% ở Train và từ 32,66% xuống 8,09% ở Val. Tỷ trọng ảnh background của Val giảm từ 44,13% xuống 35,81%, còn Fire + Smoke tăng từ 22,96% lên 29,78%. Box chiếm ít hơn 1% diện tích giảm từ 9.483 xuống 5.594 ở Train và từ 2.590 xuống 1.152 ở Val. Đây là thay đổi đáng kể về nguồn và phân bố cảnh báo, nên chưa đủ cơ sở kết luận ứng viên đại diện cho dữ liệu cũ.

AoF, WEB và PublicDataset là tiền tố nhận diện nhóm, chưa xác định từng camera hoặc giấy phép. Không có metadata hợp lệ để phân loại loại cảnh hoặc ngày/đêm. Giữ các mục này ở trạng thái chưa xác minh. Test chỉ dùng để kiểm chứng bảo toàn và kiểm soát leakage, không dùng điểm số hay phân bố Test để chọn mẫu Train.

## Phương án xem xét phục hồi tập mẫu

Có 82 mẫu trong 76 nhóm mà ứng viên bị giữ qua thành phần liên thông pHash nhưng chưa thấy cạnh trực tiếp với pixel đang được giữ ở split đối diện. Loại khỏi hàng đợi phục hồi mọi thành phần có Test. Một số đầu mối có thể còn vướng quy tắc archive holdout độc lập.

1. Bắt đầu từ nguồn camera/clip gốc cho các cụm Train/Val, đối chiếu checksum, frame/PTS, đoạn tái mã hóa và đích phát hành của archive.
2. Chỉ tách thành phần khi có đủ căn cứ rằng các tiểu nhóm thực sự khác nguồn. Một ảnh chỉ được đưa trở lại đúng split dự kiến sau khi kiểm exact/pixel, kiểm cạnh trực tiếp, kiểm nhóm nguồn và kiểm archive holdout.
3. Xem tác động lên Train/Val theo lớp, background, phân bố kích thước và nguồn. Ưu tiên xác minh các tiểu nhóm bổ sung bằng chứng camera AoF. Giữ Test khóa và không đưa số đo Test vào lựa chọn.
4. Xuất manifest ứng viên mới cùng lý do cho từng tiểu nhóm được khôi phục. Chờ chủ dự án phê duyệt riêng trước khi dùng phương án mới hoặc materialize.

Danh sách 82 đầu mối là kết quả sàng lọc kỹ thuật. Chưa có mẫu nào được tự động khôi phục hoặc xác nhận nguồn chỉ dựa trên pHash.
