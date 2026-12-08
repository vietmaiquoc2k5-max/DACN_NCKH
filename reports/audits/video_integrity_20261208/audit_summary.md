# FIREWATCH — VIDEO INTEGRITY AUDIT & MT1 BLOCKER INVESTIGATION

- **Run ID:** `integrity_followup_20261208_223713`
- **Thời gian audit:** `2026-12-08T22:37:13+07:00` (hoàn tất `22:43+07:00`)
- **Repository:** `D:/DACN_NCKH`
- **Branch hiện tại (Read-Only):** `week6/technical-closure-20261208`
- **HEAD SHA:** `b5cb5e3d9091668e70c5fb3692fe8e31091faabc`
- **Xác nhận chỉ đọc:** Không sửa repository, không commit/push/merge/checkout, không sửa/ghi đè/remux video gốc (`SHA-256 trước == SHA-256 sau` cho cả 3 video).

---

## 1. Xác Thực File & SHA-256 (`file_hashes.csv`)

| File | Kích thước (bytes) | SHA-256 trước & sau audit | Khớp `firewatch_video_metadata.csv` | Khớp `negative_videos_manifest.json` |
|---|---:|---|---|---|
| `VN_NEG_10.mp4` | `291.944.941` | `3ED5B015393CE74D1DA992DECE66CE4A4B7ABCD4B77CE5D3D23264794C4EACBE` | `True` (`before==after: True`) | `True` |
| `VN_NEG_48.mp4` | `48.545.679` | `D1D098B094D507ACF1247A25AF855D8EE2CD518CB27363F282B774DE31354942` | `True` (`before==after: True`) | `True` |
| `VN_POS_28.mp4` | `17.181.663` | `6A5ECA4C5A59DF3A142725F74EF4F316BBAF985AC95471C8F828431359EAE21B` | `True` (`before==after: True`) | `N/A` (POS) |

---

## 2. Container & Stream (`stream_container_summary.csv`)

- **Container & Encoder chung:** Cả 3 file đều là Fragmented MP4 (`mov,mp4,m4a,3gp,3g2,mj2`, `major_brand=isom`, `encoder=Lavf60.3.100`, `handler_name=ISO Media file produced by Google Inc.`), có **2 stream** (`0:v H.264 High avc1 1920x1080 yuv420p has_b_frames=1` và `1:a AAC 44100 Hz`).

| Video | Container Duration | Video Duration | Audio Duration | `Container - Video` | Cấu trúc Box MP4 cuối & Truncation Box |
|---|---:|---:|---:|---:|---|
| `VN_NEG_10.mp4` | `497.225578s` | `443.075967s` | `497.225578s` | `+54.149611s` | Kết thúc bằng `...moof,mdat,mfra` (trọn vẹn) |
| `VN_NEG_48.mp4` | `281.505624s` | `86.566667s` | `281.505624s` | `+194.938957s` | **`moof` cuối (`pos=44152997`) có `size=0` (chưa patch), `trun` audio `size=0`**, bên trong chứa `mdat` (`44187645`) + `mfra` (`48544581`) |
| `VN_POS_28.mp4` | `320.538367s` | `33.866667s` | `320.538367s` | `+286.671700s` | **`moof` cuối (`pos=12063429`) có `size=0` (chưa patch), `trun` audio `size=0`**, bên trong chứa `mdat` (`12113357`) + `mfra` (`17181249`) |

---

## 3. Packet, Timestamp & Kiểm Chứng B-Frame (`packet_timing_summary.csv`)

| Video | Video Packets | Audio Packets | Keyframes | DTS Mono Violations | Packet PTS Non-Mono (`has_b_frames=1`) | Sorted PTS Gap Min/Max | `AVCC` Corrupt Packets |
|---|---:|---:|---:|---:|---:|---|---|
| `VN_NEG_10.mp4` | `26.558` | `21.413` (`audio -xerror = 0`) | `81` | `0` | `6.092` (bình thường do B-frame) | `0.016683 / 0.016684s` (100% CFR, `0` dup) | **`1/26558`** (`pkt#26557` @ `dts=443.059s`) |
| `VN_NEG_48.mp4` | `2.597` | `12.122` (`audio -xerror = 3199971767`) | `26` | `0` | `641` (bình thường do B-frame) | `0.033333 / 0.033334s` (100% CFR, `0` dup) | **`63/2597`** (`pkt#2534..2596` @ `dts>=84.467s`) |
| `VN_POS_28.mp4` | `1.016` | `13.803` (`audio -xerror = 3199971767`) | `8` | `0` | `243` (bình thường do B-frame) | `0.033333 / 0.033334s` (100% CFR, `0` dup) | **`25/1016`** (`pkt#991..1015` @ `dts>=33.033s`) |

---

## 4. Kết Quả Hai Phép Giải Mã FFmpeg Độc Lập (`decode_full_nonfatal.csv` & `decode_failfast.csv`)

| Video | Pass A (Non-Fatal, không `-xerror`) Exit | Pass A Frames | Pass A Lỗi NAL/Decode trong stderr | Pass B (Fail-Fast `-xerror`) Exit | Pass B Frames trước abort | Lỗi đầu tiên |
|---|---:|---:|---|---:|---:|---|
| `VN_NEG_10.mp4` | `0` | `26.557` | `2` Invalid NAL, `1` missing pic, `1` split, `2` decoding err | `3199971767` (`-1094995529`) | `26.556` | `Invalid NAL unit size (7937 > 7149)` |
| `VN_NEG_48.mp4` | `0` | `2.534` | `126` Invalid NAL, `63` missing pic, `63` split, `48` decoding err | `3199971767` (`-1094995529`) | `2.533` | `Invalid NAL unit size (4356936 > 211708)` |
| `VN_POS_28.mp4` | `0` | `991` | `50` Invalid NAL, `25` missing pic, `25` split, `12` decoding err | `3199971767` (`-1094995529`) | `990` | `Invalid NAL unit size (5067892 > 91498)` |

*Kết luận tiêu chuẩn mục 7:* Dù Pass A trả `exit_code = 0`, stderr chứa lỗi giải mã nghiêm trọng và mất packet cuối; Pass B (`-xerror`) thất bại `-1094995529`. Cả 3 video giữ trạng thái **`DECODE_FAILED`** (tuyệt đối không đánh dấu `DECODE_VERIFIED`).

---

## 5. Frame Count Tham Chiếu (`frame_count_summary.csv`)

| Video | Video Packets | Decoded Non-Fatal | Decoded Fail-Fast | Ước lượng `vstream_dur * avg_fps` | Ước lượng `container_dur * avg_fps` | Độ lệch so với `container_dur * fps` |
|---|---:|---:|---:|---:|---:|---:|
| `VN_NEG_10.mp4` | `26.558` | `26.557` | `26.556` | `26.558,0` | `29.803,73` | `-3.246,73` (`54.15s` cuối chỉ có audio + `1` packet video cụt) |
| `VN_NEG_48.mp4` | `2.597` | `2.534` | `2.533` | `2.597,0` | `8.445,17` | `-5.911,17` (`194.94s` cuối chỉ có audio + `63` packet tail lệch offset `moof`) |
| `VN_POS_28.mp4` | `1.016` | `991` | `990` | `1.016,0` | `9.616,15` | `-8.625,15` (`286.67s` cuối chỉ có audio + `25` packet tail lệch offset `moof`) |

---

## 6. Root Cause Đã Xác Minh Bằng Chứng (`error_classification.csv`)

1. **`VN_NEG_48.mp4` & `VN_POS_28.mp4` — CONFIRMED ROOT CAUSE (2 tầng lỗi kết hợp do quá trình remux/mux `Lavf60.3.100`):**
   - **Tầng 1 (Lỗi đóng gói container fMP4):** Fragment `moof` cuối cùng (`pos=44.152.997` ở `VN_NEG_48` và `pos=12.063.429` ở `VN_POS_28`) để trường kích thước `moof.size = 0` và audio `trun.size = 0` (chưa patch hoàn tất), đồng thời ghi **`trun.data_offset` thiếu đúng `8` byte** — trỏ thẳng vào 8 byte header của box `mdat` (`00 42 7b 48 6d 64 61 74` = `4.356.936` bytes ở `VN_NEG_48`; `00 4d 54 74 6d 64 61 74` = `5.067.892` bytes ở `VN_POS_28`)! Chính con số `4356936` và `5067892` xuất hiện nguyên văn trong log FFmpeg `Invalid NAL unit size`! Thử nghiệm chỉ đọc trong bộ nhớ xác nhận dịch `+8` byte khôi phục toàn vẹn AVCC cho **`62/63` packet (`VN_NEG_48`)** và **`24/25` packet (`VN_POS_28`)**, nhưng đồng thời đẩy các packet AAC audio sau đó lệch theo nên `ffmpeg -xerror -map 0:a:0` cũng hỏng.
   - **Tầng 2 (Thiếu dữ liệu khung hình video cuối cùng + video kết thúc sớm hơn audio):** Sau khi dịch `+8` byte, đúng packet video cuối cùng (`#2596` ở `VN_NEG_48` cần `338.884B > 147.442B`; `#1015` ở `VN_POS_28` cần `25.457B > 4.120B`) vẫn thiếu byte payload trước khi khối AAC audio bắt đầu; và toàn bộ stream video dừng ở `86.57s` / `33.87s` trong khi audio chạy tiếp tới `281.51s` / `320.54s`.
2. **`VN_NEG_10.mp4` — CONFIRMED PARTIAL / SUSPECTED SOURCE MUX TRUNCATION:**
   - Container fMP4 và `moof`/`mfra` hoàn toàn chuẩn, stream AAC (`497.23s`) giải mã sạch `exit=0`.
   - Tuy nhiên video dừng ở `443.08s` (thiếu `54.15s` so với audio) và **chỉ duy nhất packet video cuối `#26557`** (`pos=291.026.498`, `size=7.153B`) khai báo AVCC NAL length = `7.937B > 7.149B` còn lại (`788B` bị mất/cắt ngay trước ranh giới chunk AAC audio tại `291.033.651`).

---

## 7. Ảnh Hưởng Đến MT1 & Scientific Gate

- **Số video dương độc lập theo SHA (`firewatch_video_metadata.csv`):** `89` SHA duy nhất trên `90` dòng `VN_POS_*` (`VN_POS_50 == VN_POS_51` trùng SHA `FE0FF123...`).
- **Số video âm độc lập theo SHA:** `88` SHA duy nhất trên `88` dòng `VN_NEG_*` (`9.0223` giờ metadata); riêng manifest Cohort MT1/MT3 (`data/negative_videos_manifest.json`) gồm `79` video (`7.1312h`).
- **Trạng thái giải mã & Gate (`runs/audits/week6/validation_gate_result.json`, `far_exposure_reconciliation.json`):**
  - **Gate = `BLOCKED`, `phase_3_eligible = false`**: `positive_events_agreed = 0/5`, `negative_videos_verified = 0/13`, **`admissible_far_exposure_hours = 0.0 / 5.0`**.
  - **Cấm dùng metadata container duration (`497.23s`, `281.51s`, `320.54s`) làm exposure/duration:** Nếu tính theo container duration như `video_dataset_list.csv` (`total_frames=29804`, `8445`, `9616`), dữ liệu bị thổi phồng giả tạo thêm `+54.15s`, `+194.94s`, `+286.67s` không có hình ảnh! Hơn nữa, `VN_NEG_10` và `VN_NEG_48` đều **`DECODE_FAILED`** (cả 2 đã ghi `TRUNCATED_STREAM` trong `negative_videos_manifest.json`, nhưng `far_exposure_reconciliation.json` trước đó từng ghi nhầm `VN_NEG_10` là `NORMAL_EOF` cần giữ lưu ý đối soát!).
- **Khung hình VN (`datasets/vn_dataset/split_manifest.csv`, `review_status.csv`):** `3.121` frame thuộc `143` video (`0` video giao split: `train=1.868`, `val=623`, `test=630`), `review_status.csv` ghi `1.361/2.521` cờ `is_reviewed=True`, nhưng `cross_review_10_percent` vẫn `NOT_VERIFIED`.
- **Kết luận MT1:** **`BLOCKED`**.
