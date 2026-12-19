# Task B — Ground Truth & Negative Exposure Blocker Resolution (V10.0)

- **Source Commit:** `a6d94e4850a2b7b98f7b62ae86b2fe81dfd2e102` (đối chiếu từ `dc45de4f`, `2c4a3f50`)
- **Scientific Gate Status:** `BLOCKED` (`phase_3_eligible=false`) — giữ nguyên fail-closed; không tự chuyển `PENDING`/`HOLD` thành `ACCEPTED`.
- **Trạng thái Task B:** `PARTIAL` (đã tách bạch hoàn toàn lỗi kỹ thuật vs. bất đồng nội dung, đối chiếu toàn bộ phiên review đã `SUBMITTED` để tái sử dụng tối đa; phần còn lại là phê duyệt nguồn canonical, phân xử và thu thập exposure mới).

## 1. Positive Cohort (5 sự kiện trên 4 video Validation)

| Event ID | Video | Nguồn AVI khớp pin (`NORMAL_EOF`) | Thời lượng AVI vs. MP4 | Review hiện có (tái sử dụng) | Blocker & Hành động tối thiểu |
| --- | --- | --- | --- | --- | --- |
| `VAL_POS_07_FIRE` | `POS_07` | `posVideo5.874.avi` (`80.2802s`, `30000/1001` fps, `2406` frames) | AVI `80.28s` vs. MP4 `73.88s` (`UNRESOLVED`) | Reviewer B `SUBMITTED` (rev 2, native PTS & frame ordinal khớp) | Chủ dự án duyệt AVI canonical; Reviewer A submit blind review trên AVI (tái sử dụng bản khóa B) |
| `VAL_POS_08_FIRE` | `POS_08` | `posVideo6.875.avi` (`25.80s`, `10/1` fps, `258` frames) | AVI `25.80s` vs. MP4 `10.71s` (`UNRESOLVED`) | Reviewer B `SUBMITTED` (khóa lịch sử rev 2, không phải current head) | Chủ dự án duyệt AVI canonical + chốt amendment `FIRE`/`SMOKE`; Reviewer A submit blind |
| `VAL_POS_08_SMOKE` | `POS_08` | `posVideo6.875.avi` (`25.80s`, `10/1` fps, `258` frames) | AVI `25.80s` vs. MP4 `10.71s` (`UNRESOLVED`) | Reviewer B `SUBMITTED` (current head rev 2, native PTS khớp) | Chủ dự án duyệt AVI canonical + chốt amendment; Reviewer A submit blind |
| `VAL_POS_17_SMOKE` | `POS_17` | `testpos06.822.avi` (`20.10s`, `10/1` fps, `201` frames) | AVI `20.10s` vs. MP4 `1500.44s` (`UNRESOLVED`) | Reviewer B `SUBMITTED` (current head rev 2, native PTS khớp) | Chủ dự án duyệt AVI canonical; Reviewer A submit blind |
| `VAL_POS_18_SMOKE` | `POS_18` | `testpos07.823.avi` (`70.10s`, `10/1` fps, `701` frames) | AVI `70.10s` vs. MP4 `4425.00s` (`UNRESOLVED`) | Reviewer B `SUBMITTED` (current head rev 2, native PTS khớp) | Chủ dự án duyệt AVI canonical; Reviewer A submit blind |

- **Kết luận AVI vs. MP4:** Không có ánh xạ timestamp hợp lệ giữa AVI và MP4 vì 4 cặp file có độ dài, FPS và nội dung hoàn toàn khác nhau. Toàn bộ 5 sự kiện và 5 bản khóa `SUBMITTED` đều khớp tuyệt đối với **AVI** (`NORMAL_EOF`, native PTS xác minh bằng ffprobe).

## 2. Negative Cohort (13 video chính thức) & Tính lại Exposure

| Phân loại kỹ thuật (FFmpeg/FFprobe) | Số video | Video IDs | Thời lượng kỹ thuật (s) | Trạng thái review & tái sử dụng |
| --- | :---: | --- | ---: | --- |
| `NORMAL_EOF` (đồng thuận quan sát A+B) | 2 | `VN_NEG_03`, `VN_NEG_51` | `102.58` | Tái sử dụng cả A & B; chỉ cần tích hợp trust root + chữ ký attestation |
| `NORMAL_EOF` (bất đồng nội dung A vs. B) | 5 | `VN_NEG_42`, `VN_NEG_43`, `VN_NEG_50`, `VN_NEG_52`, `VN_NEG_53` | `662.42` | Tái sử dụng cả A & B đã `SUBMITTED`; chỉ cần **Adjudicator** phân xử (không review lại từ đầu) |
| `NORMAL_EOF` (B đang DRAFT) | 1 | `VN_NEG_46` | `432.36` | A đã `SUBMITTED`; B chốt/submit `DRAFT` hoặc Adjudicator xử lý khóa lịch sử |
| `NEEDS_REVIEW` (lỗi FFmpeg decoder/probe) | 4 | `VN_NEG_44`, `VN_NEG_45`, `VN_NEG_47`, `VN_NEG_49` | `0.00` | Lỗi kỹ thuật luồng; cần nguồn sạch thay thế hoặc cách ly (quarantine) |
| `DECODE_ERROR` (lỗi AVCC/NAL) | 1 | `VN_NEG_48` | `0.00` | Lỗi giải mã nghiêm trọng; cần cách ly hoặc thay nguồn |
| **Tổng cohort kỹ thuật đủ điều kiện (`NORMAL_EOF`)** | **8/13** | — | **`1,197.36 s` (`0.3326 h`)** | **Official Admissible hiện tại = `0.00 s` (`0.00 h`)** |

- **Thiếu hụt Exposure bắt buộc (`MT1` = 5,0 giờ = `18.000 s`):**
  - Ngay cả khi toàn bộ 8 video `NORMAL_EOF` hoàn tất phân xử và ký duyệt (`1.197,36 s`), vẫn còn thiếu **`16.802,64 s` (`4,6674 giờ`)**.
  - Do `admissible_exposure = 0.0 s`, giá trị `FAR` chính thức là **`UNDEFINED`** (không phải `0`).
  - Kế hoạch bù đắp exposure held-out giữ nguyên theo `EXPOSURE_CLOSURE_PLAN.csv` (`390` phút thô trên 7 bối cảnh độc lập).

Chi tiết từng ca cần người dùng xử lý xem tại `HUMAN_REVIEW_REMAINING.csv` (`18` dòng = `5` positive events + `13` official negative videos).
