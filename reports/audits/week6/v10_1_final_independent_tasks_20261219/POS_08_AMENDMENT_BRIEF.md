# Hồ sơ Tách riêng — Đề nghị Chỉnh lý (Amendment) `POS_08`

- **Video ID:** `POS_08`
- **Nguồn AVI ứng viên canonical:** `datasets/test_videos/pos/posVideo6.875.avi` (`SHA-256: 94bd37ea4a952fab0d76028c199607d0f42c2b58df312ab53bea5954599e7912`, `25.80s`, `10/1` fps, `258` frames, `NORMAL_EOF`).
- **Vấn đề cần chỉnh lý riêng:**
  - `VAL_POS_08_FIRE` (`0.4–25.8s`): có bản khóa `SUBMITTED` rev 2 khớp frame ordinal & native PTS trên AVI, **nhưng không phải current head** (`locked_matching_event_is_current = False`).
  - `VAL_POS_08_SMOKE` (`8.8–25.8s`): là **current head** rev 2 `SUBMITTED` khớp frame ordinal & native PTS trên AVI.
  - Reviewer A hiện ở trạng thái `DRAFT`.
- **Cách xử lý chuẩn trong Annotation Studio (đã tích hợp sẵn trong `ground_truth_studio/app.py`):**
  1. Mở Studio (`.\.venv\Scripts\python.exe -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514`).
  2. Vào trang **Đề nghị chỉnh lý POS_08** để ghi lý do xem xét đồng thời hai sự kiện `FIRE` và `SMOKE` trên đúng nguồn AVI (không tạo nhãn/Submit giả).
  3. Theo dõi phê duyệt tại trang **Theo dõi chỉnh lý POS_08** trước khi Reviewer A submit lượt độc lập.
