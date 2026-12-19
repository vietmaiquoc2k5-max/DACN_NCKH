# V9.2.3 — Tiến độ trực quan và đối chiếu số bbox

Kiểm toán read-only trên source `bf37a1760548a6f37d7bf05053578c3ab10fb2b6`. Snapshot SQLite ngày 18-12-2026 lúc 16:50:49 UTC. Cả 53 revision của lô `47fb1115-18cd-4a01-8408-83ec147fd15e` hiện là head `CONFIRM` của đúng ảnh. SHA-256 nguồn, nhãn và đề xuất cùng revision, phạm vi và thời gian khớp biên nhận sau lô. 85 revision trước đó khớp từng trường. SQLite hiện có 141 revision, gồm ba thao tác `UNCERTAIN` mới. Bản sao SQLite riêng qua `integrity_check` và khớp toàn bộ dòng hiện hành.

| Trạng thái của 95 ảnh theo reviewer | Số ảnh |
| --- | ---: |
| Đã xác nhận | 55 |
| Bản nháp trong hàng đợi trực quan | 32 |
| Chưa có revision trong hàng đợi trực quan | 5 |
| Đã lưu quyết định Chưa chắc chắn, cần xem lại | 3 |
| Bị chặn vì thiếu nguồn hoặc provenance | 0 |

Yêu cầu tham chiếu 38 ảnh còn lại. Ở snapshot thực tế, **37 ảnh** còn trong hàng đợi trực quan và **3 ảnh** ở mục **Chưa chắc chắn**. Bảng CSV kiểm cả 40 ảnh chưa có quyết định xác nhận. Dòng **Đã quyết định 58/95** trong màn hình tổng cộng 55 đã xác nhận và 3 chưa chắc chắn.

## Ý nghĩa từng số trên giao diện

- `0 Khói / 1 Lửa` ở `ground_truth_studio/dfire_page.py:234` là chú giải tĩnh cho mã lớp YOLO. UI không chạy phép đếm trong dòng này. Cách trình bày có thể bị đọc nhầm thành thống kê lớp.
- **Số box đang xem** ở `dfire_page.py:259` dùng `len(current)`, đếm toàn bộ bbox trong lớp phủ đang chỉnh. Nó không lọc theo lỗi hình học và không cộng các nét đứt của nhãn gốc. `bbox_canvas/index.html:52` vẽ lớp phủ hiện hành, còn dòng 54 vẽ riêng lớp phủ gốc.
- **Vượt biên tối đa** là mức vượt biên của nguồn trong manifest, đơn vị pixel. Đây là khoảng cách lớn nhất, không phải số bbox vượt biên.
- Quan sát thụ động trên tab Studio đang mở cho thấy `WEB04008.jpg` có **8 box đang xem**, dù cùng lúc có chú giải `0 Khói / 1 Lửa`. Đối chiếu nguồn và bản nháp revision 1 cho thấy **2 Khói + 6 Lửa**, trong đó **2 box Lửa của nhãn gốc** vượt biên. Hai lớp phủ có thể chồng lên nhau.

## Phân biệt vấn đề phần mềm và kiểm định nội dung

| Phạm vi | Nhãn gốc và lớp phủ chỉnh sửa mặc định | Box vi phạm trong nhãn gốc |
| --- | --- | --- |
| 37 ảnh trong hàng đợi trực quan | 43 Khói + 103 Lửa = 146 | 19 Khói + 20 Lửa = 39 |
| 3 ảnh Chưa chắc chắn | 3 Khói + 7 Lửa = 10 | 1 Khói + 2 Lửa = 3 |

Lớp phủ mặc định được tái tạo từ code đã commit và revision đã lưu. Với ảnh có revision, Studio nạp bbox của revision đó. Năm ảnh còn lại nạp đề xuất V9.1. Đối chiếu từng ảnh có trong `VISUAL_QUEUE_BBOX_AUDIT.csv`. Quan sát trình duyệt trực tiếp chỉ áp dụng cho `WEB04008.jpg`; bảng đối chiếu không bao gồm thao tác canvas chưa lưu.

35/37 ảnh trong hàng đợi trực quan qua kiểm tra hình học của nút **Xác nhận**. Ba ảnh **Chưa chắc chắn** cũng qua kiểm tra này. Đây là xác minh định dạng và biên, còn lớp đối tượng và chất lượng bao vùng vẫn thuộc quyết định reviewer.

Hai bản nháp `WEB04188.jpg` và `WEB05110.jpg` có tọa độ đã lưu nằm trong biên. Tuy nhiên `bbox_service.py:49` ghi tâm và kích thước với chín chữ số thập phân; đưa chuỗi đó qua trình kiểm tra biên chính xác ở `dfire_review.py:287` làm cạnh dưới hoặc cạnh trên vượt lần lượt **2,195 × 10⁻⁷ px** và **1,8 × 10⁻⁷ px**. Đã tái hiện bằng hàm V9.2.3 trên bản sao, không bấm xác nhận. Đây là lỗi làm tròn khi serialize; chưa có bằng chứng hai bản nháp cần vẽ lại chỉ vì lần xác minh này. Xem `SERIALIZATION_EDGE_CASES.csv`.

Hoạt động chỉ gồm kiểm toán và công bố bằng chứng. Phạm vi dữ liệu là 95 ảnh làm tròn, sử dụng code V9.2.3. Lần kiểm thử này gọi lại trình xác thực bbox trên dữ liệu snapshot và đọc thụ động tab hiện có.
