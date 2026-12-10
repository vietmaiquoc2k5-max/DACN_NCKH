# WEEK 6 SCIENTIFIC GATE & P0 HUMAN REVIEW AUDIT

- **HEAD kiểm toán:** `1ded2028640750f20ece560c75c38929c622b0ff` (`fix/week6-eof-auditor-closure-20261208`)
- **Trạng thái Gate (`gate/validation_gate_result.json`):** **`BLOCKED`** (`phase_3_eligible = false`)
- **Official FAR / MT3 Operating Point:** **`FAR = UNDEFINED`** (do exposure hợp lệ = `0.0h`, nghiêm cấm ghi `0`); **`OP (conf=0.35, k=3, N=8) = PROVISIONAL / UNLOCKED`**

---

## 1. Validation Positive Events (`0/5` agreed) — Đối chiếu nguồn POS_07 / POS_08 / POS_17 / POS_18

Từ bằng chứng đối chiếu `reports/audits/week6/p0_p1_closure_20261210T102200Z_634563bf/POS_07_POS_08_FORENSIC.csv`:

| Event ID | Video ID (Worksheet) | File gắn trên Worksheet (`SHA-256`) | Thời lượng bound (`stream / container`) | File GT thực tế trong `events.jsonl` (`SHA-256`) | Offset trong `events.jsonl` | Độ lệch (`overrun`) | Root Cause đã chứng minh | Trạng thái |
|---|---|---|---|---|---|---:|---|---|
| `VAL_POS_07_FIRE` | `POS_07` | `datasets/negative_videos/VN_POS_07.mp4` (`60d119f204a1...`) | `73.8800s / 73.9556s` | `datasets/test_videos/pos/posVideo5.874.avi` (`dd0461b4fc58...`, `80.28s`) | `0.1s – 80.28s` (dòng 11) | **+6.40s** | **WORKSHEET_ID_COLLISION** (khác cảnh vật, khác orientation/codec, `video_dataset_list.csv` trỏ AVI) | `HOLD_DO_NOT_CLAMP` / `0/2` reviewer |
| `VAL_POS_08_FIRE` | `POS_08` | `datasets/negative_videos/VN_POS_08.mp4` (`ecdccc494555...`) [GPS đã ẩn] | `10.7061s / 10.7368s` | `datasets/test_videos/pos/posVideo6.875.avi` (`94bd37ea4a95...`, `25.80s`) | `0.4s – 25.80s` (dòng 12) | **+15.093911s** | **WORKSHEET_ID_COLLISION** (bác bỏ giả thuyết lệch đồng hồ/cắt video vì khác cảnh hoàn toàn) | `HOLD_DO_NOT_CLAMP` / `0/2` reviewer |
| `VAL_POS_08_SMOKE` | `POS_08` | `datasets/negative_videos/VN_POS_08.mp4` (`ecdccc494555...`) [GPS đã ẩn] | `10.7061s / 10.7368s` | `datasets/test_videos/pos/posVideo6.875.avi` (`94bd37ea4a95...`, `25.80s`) | `8.8s – 25.80s` (dòng 13) | **+15.093911s** | **WORKSHEET_ID_COLLISION** | `HOLD_DO_NOT_CLAMP` / `0/2` reviewer |
| `VAL_POS_17_SMOKE` | `POS_17` | `datasets/negative_videos/VN_POS_17.mp4` (`12b0557237d1...`) | `1500.4400s / 1500.4735s` | `datasets/test_videos/pos/testpos06.822.avi` (`fb28263a6215...`, `20.10s`) | `0.4s – 20.10s` (dòng 27) | `0` (bị che bởi clip dài) | **WORKSHEET_ID_COLLISION_NO_OVERRUN** (cùng lỗi gán nhầm AVI vs VN_POS MP4) | `HOLD` / `0/2` reviewer |
| `VAL_POS_18_SMOKE` | `POS_18` | `datasets/negative_videos/VN_POS_18.mp4` (`beb07e78c7e9...`) | `4425.0000s / 4425.0500s` | `datasets/test_videos/pos/testpos07.823.avi` (`f6d26e5c3a95...`, `70.10s`) | `11.2s – 70.10s` (dòng 28) | `0` (bị che bởi clip dài) | **WORKSHEET_ID_COLLISION_NO_OVERRUN** | `HOLD` / `0/2` reviewer |

> **Ràng buộc bắt buộc:** Tuyệt đối không cắt/clamp timestamp `80.28s` hay `25.80s`. Chủ dự án phải chọn khôi phục binding AVI gốc hoặc gán nhãn người thật mới hoàn toàn trên `VN_POS_{07,08,17,18}.mp4` rồi lấy chữ ký độc lập của 2 người.

---

## 2. Validation Negative Cohort 13 Video (`0/13` verified, `0.0 / 5.0h` admissible)

Từ `NEGATIVE_VIDEO_FULL_AUDIT.csv` (chạy live bằng bản auditor hardened `634563bf`, SHA trước/sau audit khớp 100% ở tất cả 13 file):

| Video ID | Split | Stream Dur (s) | Container Dur (s) | Manifest vs Decoded Frames | FFmpeg `-xerror` RC / Lỗi | EOF Classification (`634563bf`) | Human Status |
|---|---|---:|---:|---|---|---|---|
| `VN_NEG_03` | `val` | `35.1000` | `35.1000` | `1053 / 1053` | `0` (0 errors) | **`NORMAL_EOF`** | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_42` | `val` | `321.5200` | `321.6364` | `8041 / 8038` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, edit-list frame count diff) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_43` | `val` | `48.7000` | `48.7952` | `1464 / 1461` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +3) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_44` | `val` | `322.0000` | `322.1008` | `8053 / 8050` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +3; hold source identity) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_45` | `val` | `187.8000` | `187.9127` | `4698 / 4695` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +3; hold 2nd review) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_46` | `val` | `432.3600` | `432.4652` | `10812 / 10809` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +3) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_47` | `val` | `3286.7667` | `3286.9805` | `98609 / 98603` (+6) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +6) | `PENDING_HUMAN_REVIEW` |
| **`VN_NEG_48`** | `val` | `84.4333` | `0.0 / 281.5056` | `8445 / 2533` | **`3199971767`** (63 err, AVCC NAL) | **`DECODE_ERROR`** | **`EXCLUDED_DECODE_ERROR_PENDING_REPLACEMENT`** |
| `VN_NEG_49` | `val` | `52.9600` | `53.0512` | `1326 / 1324` (+2) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +2) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_50` | `val` | `132.2000` | `132.3009` | `3308 / 3305` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +3) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_51` | `val` | `67.4800` | `67.5868` | `1690 / 1687` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +3) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_52` | `val` | `84.9200` | `85.0483` | `2126 / 2123` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +3) | `PENDING_HUMAN_REVIEW` |
| `VN_NEG_53` | `val` | `75.0800` | `75.2030` | `1880 / 1877` (+3) | `0` (0 errors) | `UNKNOWN_EOF` (clean decode, diff +3) | `PENDING_HUMAN_REVIEW` |

- **Tổng kết Cohort 13 video:**
  - Tổng thời lượng **12 video decode sạch (`VN_NEG_03` + 11 `VN_NEG_42..53` trừ `48`)** = **`5,046.89 s` (`1.4019 giờ`)** (tính theo video stream duration, KHÔNG tính container duration!).
  - Nếu toàn bộ 12 video sạch được giải quyết lệch manifest `reported_frames` (2–6 frames) và ký full-view review bởi 2 người thật, vẫn còn **thiếu tối thiểu `12,953.11 s` (`3.5981 giờ`)** để đạt chuẩn **`18,000 s` (`5.0 giờ`)** của MT1/MT3 trên Validation. Không được gộp 13 video Test (`2.10h`) hay 37 video Train contaminated vào Validation.

---

## 3. Khảo sát 177-Video CMD & Bằng chứng Dữ liệu MT1
- **CMD batch 177 file (theo báo cáo người dùng trong Audit V4):** Tổng `177`, báo `174 FULL_DECODE_OK`, `3 DECODE_ERROR`. Vì thư mục xuất CSV trên Desktop không tồn tại, **không có file log từng file**; tên 3 video bị lỗi trong đợt CMD này là **`UNKNOWN` / `NOT_VERIFIED`**.
- **Lưu ý toàn vẹn khoa học:** Dù hồ sơ forensic lịch sử đã xác định 3 video lỗi giải mã khớp SHA là `VN_NEG_10.mp4` (`443.076s / 497.2256s`, `26556/29804`), `VN_NEG_48.mp4` (`84.43s / 281.51s`, `2533/8445`) và `VN_POS_28.mp4` (`32.97s / 320.54s`, `990/9616`), **tuyệt đối không được suy diễn đồng nhất 3 ca CMD đó với 3 ca forensic khi chưa chạy lại per-file log có SHA-256.**
- **Metadata CSV vs Đĩa (`178` vs `177`):** Đĩa có `177` MP4 (`88 VN_NEG`, `89 VN_POS`); `firewatch_video_metadata.csv` có `178` hàng vì `VN_POS_51.mp4` ghi trùng SHA với `VN_POS_50.mp4` (cùng thuộc `train`).
- **VN frames (`3,121` frames / `143` video ID):** Chia `1868 / 623 / 630` (`train / val / test`), `0` trùng `video_id` xuyên split, `1,222` nhãn non-empty (`>=1,000` PASS về số lượng), nhưng `0%` signed second-reviewer (`cần >=313 frames`), `3` scene group xuyên split, `333/347 SOURCE_UNVERIFIED`, `176/347 SCENE_UNVERIFIED`.
- **D-Fire physical SHA overlap:** `2,547` nhóm trùng SHA chính xác giữa `train` và `val`; ngoài ra `optimization/firewatch-v2` (`2f9a90ef`) ghi nhận thêm 26 SHA bất nhất và đề xuất `Option B cohort`.

---

## 4. Kết luận Gate (Fail-Closed)
- `APPROVED_TRUST_ROOT_AND_REVIEW_SIGNATURE_POLICY_NOT_INTEGRATED`
- `PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED`
- `POSITIVE_SIGNED_REVIEW_ATTESTATIONS_NOT_VERIFIED`
- **Verdict Gate:** **`BLOCKED` (`phase_3_eligible = false`, `FAR = UNDEFINED`)**.
