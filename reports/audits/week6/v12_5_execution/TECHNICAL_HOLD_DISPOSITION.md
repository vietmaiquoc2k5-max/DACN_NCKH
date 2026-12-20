# Đối chiếu 5 ca technical HOLD

FFprobe kiểm kê packet và FFmpeg phần mềm đọc toàn bộ timeline tại SHA đã ghim. Kết quả NVDEC là đối chiếu độc lập về số frame và terminal progress.

| Nguồn | FFmpeg phần mềm và FFprobe | NVDEC | Hành động |
| --- | --- | --- | --- |
| VN_NEG_44 | 8.050 frame và packet, PTS liên tục, decode exit 0 | 8.050 frame, đến cuối | Điều phối đối chiếu với receipt cũ có Late SEI và chuyển cho người có thẩm quyền xác nhận nguồn. |
| VN_NEG_45 | 4.695 frame và packet, PTS liên tục, decode exit 0 | 4.695 frame, đến cuối | Giữ nguyên review và receipt đã có. Xác nhận xử lý Late SEI theo protocol. |
| VN_NEG_47 | 98.603 frame và packet, PTS liên tục, 3.286,766667 giây, decode exit 0 | Timeout | Chuyển receipt phần mềm có đủ coverage để xét HOLD. Nguyên nhân của timeout NVDEC và lần chạy lịch sử chưa được xác định. |
| VN_NEG_48 | 2.533 frame so với 2.597 packet, lỗi NAL/missing picture | 2.529 frame, lỗi decode | Người quản lý nguồn cung cấp bản gốc sạch có provenance. Chưa có bản thay thế được xác minh. |
| VN_NEG_49 | 1.324 frame và packet, PTS liên tục, decode exit 0 | 1.324 frame, đến cuối | Điều phối đối chiếu với receipt cũ có Late SEI và xác nhận nguồn theo protocol. |

Kết quả 44/45/49 xác nhận hai decoder đọc cùng số frame của file đã ghim. So sánh frame count và timeline hiện có chưa xác minh nguyên vẹn nội dung so với một master độc lập. Giữ nguyên HOLD của cả năm ca cho đến khi có đủ bằng chứng chấp thuận theo protocol. Các ca có nội dung không phải negative hoặc có bất đồng vẫn cần quyết định khoa học tương ứng trước khi tính exposure.

Xem `NEGATIVE_SOURCE_TECHNICAL_RESULTS.csv`, `raw/negative_singlepass/` và `raw/INDEPENDENT_DECODER_RESULTS.json` để truy xuất SHA, PTS, verdict và thông báo decode.
