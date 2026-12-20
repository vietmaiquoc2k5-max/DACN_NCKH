# KHÔI PHỤC & ĐỐI SOÁT NEGATIVE EXPOSURE LỊCH SỬ (V12.2)

- **Ledger lịch sử (toàn cục 79 video âm tính):** `19.044,435984 s` (~5,29 giờ — gồm cả tập Train/Test/Legacy chưa tách held-out Validation có ký duyệt & chưa qua strict EOF + dual-review).
- **Ứng viên Validation `NORMAL_EOF` hiện có trên máy:** `1.197,36 s` (`VN_NEG_03, 42, 43, 46, 50, 51, 52, 53` — có thể khôi phục ngay sau khi hoàn tất xác minh độc lập, draft `VN_NEG_46`, adjudication `42/43/50/52/53` và ký Ed25519).
- **Gate-accepted Exposure hiện tại:** **`0,00 s / 18.000,00 s`** (`FAR = UNDEFINED`).
- **`remaining_seconds` hiện tại:** **`18000.00 s`** (`5,00 giờ`).
- **Thiếu hụt tối thiểu ngay cả khi khôi phục toàn bộ `1.197,36 s` Validation hiện có:** **`16802.64 s`** (`4,67 giờ`).

## Kiểm tra Bản sao Nguồn Gốc cho 5 Video Lỗi Kỹ thuật (`VN_NEG_44/45/47/48/49`)
- **`VN_NEG_44`:** 1 tệp trên ổ đĩa (`['datasets/negative_videos/VN_NEG_44.mp4']`)
- **`VN_NEG_45`:** 1 tệp trên ổ đĩa (`['datasets/negative_videos/VN_NEG_45.mp4']`)
- **`VN_NEG_47`:** 1 tệp trên ổ đĩa (`['datasets/negative_videos/VN_NEG_47.mp4']`)
- **`VN_NEG_48`:** 1 tệp trên ổ đĩa (`['datasets/negative_videos/VN_NEG_48.mp4']`)
- **`VN_NEG_49`:** 1 tệp trên ổ đĩa (`['datasets/negative_videos/VN_NEG_49.mp4']`)

*Kết luận:* Không có bản sao thay thế sạch ẩn trong `datasets/` hoặc `FireSmokeLabeler/`. Giữ nguyên loại khỏi mẫu số FAR cho tới khi chủ dự án cung cấp nguồn gốc sạch (không tự transcode để giữ annotation cũ).

## Phân rã Xử lý Từng Nhóm Video
1. **`VN_NEG_03`, `VN_NEG_51`:** Xác minh tính độc lập & ký receipt Ed25519 hai reviewer độc lập.
2. **`VN_NEG_46`:** `annotator_02` hoàn tất bản nháp trong Studio (**Negative Review**).
3. **`VN_NEG_42, 43, 50, 52, 53`:** `adjudicator` phân xử bất đồng trong Studio (**Adjudication**).
4. **`VN_NEG_44, 45, 47, 49`:** Giữ ngoài exposure do lỗi giải mã/timeout FFmpeg (`NEGATIVE_EOF_RESULTS.json`).
5. **`VN_NEG_48`:** Hỏng luồng >70%, giữ ngoài exposure trừ khi khôi phục được file gốc sạch từ camera nguồn.
6. **Thu bổ sung held-out:** Bổ sung tối thiểu `16.802,64 s` (nếu khôi phục đủ `1.197,36 s` hiện có) từ video tự quay có cảnh gây nhiễu (đèn xe, sương mù, bếp, bụi, ánh nắng) đưa vào `D:\week4_private_human_review\heldout_validation_incoming`.
