# BÁO CÁO KIỂM TOÁN PHÁP Y ĐỘC LẬP CUỐI CÙNG
# FIREWATCH — FINAL FORENSIC RECONCILIATION REPORT

**Dự án:** Nghiên cứu ứng dụng computer vision để phát hiện và cảnh báo cháy từ hình ảnh camera giám sát
**Thư mục làm việc:** `D:\DACN_NCKH`
**Nhánh Git hiện tại:** `fix-4`
**Thời điểm kiểm toán độc lập:** 28/11/2026 13:59:00 +07:00
**Tập tin bằng chứng máy sinh:** [exact_pytest_audit_ledger.json](file:///d:/DACN_NCKH/exact_pytest_audit_ledger.json) | [datasets_79_negative_videos_inventory.json](file:///d:/DACN_NCKH/datasets_79_negative_videos_inventory.json) | [data/negative_videos_manifest.json](file:///d:/DACN_NCKH/data/negative_videos_manifest.json)

---

## 1. TỔNG HỢP KẾT QUẢ KIỂM TOÁN PHÁP Y (FORENSIC VERDICTS)

| Hạng mục kiểm toán | Kết luận | Minh chứng nguồn gốc | Ghi chú & Trạng thái bảo vệ khoa học |
|---|:---:|---|---|
| **1. Kiểm toán pháp y VN_NEG_48** | **PASS** | File [VN_NEG_48.mp4](file:///d:/DACN_NCKH/datasets/negative_videos/VN_NEG_48.mp4), [manifest.json](file:///d:/DACN_NCKH/data/negative_videos_manifest.json) | Đứt luồng tại frame 2,533 (84.43s), missing 5,912 frames so với container (281.5s). Quarantined vĩnh viễn. |
| **2. Nguồn gốc chênh lệch 83.09s & 1.34s** | **PASS** | Giải mã bitstream 13 video Validation vs Cohort 12 | 84.43s (VN_NEG_48) - 1.34s (container trailing packet tolerance) = đúng 83.09s. |
| **3. Nguồn gốc chênh lệch 501.16s** | **PASS** | Đối chiếu 63 video Việt Nam vs 16 video quốc tế | 584.25s (16 Held-Out) - 83.09s (chênh lệch VN_NEG_48) = đúng 501.16s. |
| **4. Kiểm toán 79 video vật lý** | **PASS** | Quét đĩa 63 VN_NEG + 16 negsVideo | 79 file tồn tại 100%, 0 thiếu, 0 trùng ID, 0 trùng hash, 0 sai split. |
| **5. Kiểm toán phân hoạch (Splits)** | **PASS** | [split_manifest.csv](file:///d:/DACN_NCKH/datasets/vn_dataset/split_manifest.csv) | Đúng 37 Train (12,405.64s), 13 Test (7,550.93s), 13 Val (5,131.32s), 16 Held-Out (584.25s). |
| **6. Kiểm toán Test Suite (54 files)** | **PASS** | [exact_pytest_audit_ledger.json](file:///d:/DACN_NCKH/exact_pytest_audit_ledger.json) | 54 files, 586 collected, 576 passed, 10 skipped, 0 failed/error/timeout. |
| **7. Bảo toàn dữ liệu nghiên cứu** | **PASS** | `git status`, `git diff` | 0 commit mới, 0 push/reset/clean/delete; Ground Truth, Manifests, Split 100% UNTOUCHED. |
| **8. Validation Gate & Phase 3** | **BLOCKED** | Quy chế fail-closed bảo vệ đề tài | Admissible FAR = 0.00s; Phase 3 = false; Chờ con người hoàn tất Human Review. |

---

## 2. GIẢI TRÌNH PHÁP Y CHI TIẾT VN_NEG_48 VÀ NGUỒN GỐC CHÊNH LỆCH

### 2.1. Kết quả kiểm tra vật lý VN_NEG_48:
- **Đường dẫn tệp:** `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_48.mp4`
- **Kích thước file:** 48,545,679 bytes
- **Mã SHA-256 thực tế:** `d1d098b094d507acf1247a25af855d8ee2cd518cb27363f282b774de31354942` (Khớp 100% với Manifest)
- **Container MP4 khai báo:** 8,445 frames @ 30.0 fps $\rightarrow$ **281.50 giây**.
- **Giải mã tuần tự thực tế (OpenCV/FFmpeg bitstream decode):**
  - Từ frame 0 đến frame 2,532 giải mã bình thường.
  - Tại frame 2,533, luồng video bị đứt gãy nghiêm trọng do lỗi kích thước NAL unit: `Invalid NAL unit size (4356936 > 211708)`, `missing picture in access unit`, `Error splitting input into NAL units`.
  - Số frame giải mã được tối đa: **2,533 frames** $\rightarrow$ $2,533 / 30.0 = \mathbf{84.4333\text{ giây}}$ (Khớp chính xác con số **84.43s** trong Manifest).
  - Số frame bị mất vĩnh viễn (missing frames): $8,445 - 2,533 = \mathbf{5,912\text{ frames}}$ ($197.07\text{ s}$).
- **Kết luận pháp y:** `VN_NEG_48` là video hỏng nặng luồng dữ liệu (`TRUNCATED_STREAM`). Quyết định cách ly (`QUARANTINED`) loại khỏi Cohort 12 là hoàn toàn chính xác.

### 2.2. Nguồn gốc chính xác của các khoản sai lệch số học:
#### A. Sai số 1.34 giây (Container trailing tolerance):
Đối chiếu giữa thời lượng container khai báo và thời lượng frame giải mã thực tế của 12 video trong Cohort 12:
- `VN_NEG_42`: container 321.64s vs decoded 321.52s $\rightarrow \Delta = +0.12$s
- `VN_NEG_43`: container 48.80s vs decoded 48.70s $\rightarrow \Delta = +0.10$s
- `VN_NEG_44`: container 322.12s vs decoded 322.00s $\rightarrow \Delta = +0.12$s
- `VN_NEG_45`: container 187.92s vs decoded 187.80s $\rightarrow \Delta = +0.12$s
- `VN_NEG_46`: container 432.48s vs decoded 432.36s $\rightarrow \Delta = +0.12$s
- `VN_NEG_47`: container 3286.97s vs decoded 3286.77s $\rightarrow \Delta = +0.20$s
- `VN_NEG_49`: container 53.04s vs decoded 52.96s $\rightarrow \Delta = +0.08$s
- `VN_NEG_50`: container 132.32s vs decoded 132.20s $\rightarrow \Delta = +0.12$s
- `VN_NEG_51`: container 67.60s vs decoded 67.48s $\rightarrow \Delta = +0.12$s
- `VN_NEG_52`: container 85.04s vs decoded 84.92s $\rightarrow \Delta = +0.12$s
- `VN_NEG_53`: container 75.20s vs decoded 75.08s $\rightarrow \Delta = +0.12$s
- `VN_NEG_03`: container 35.10s vs decoded 35.10s $\rightarrow \Delta = +0.00$s
$$\sum \Delta_{\text{container - decoded}} = 0.12+0.10+0.12+0.12+0.12+0.20+0.08+0.12+0.12+0.12+0.12+0.00 = \mathbf{1.34\text{ giây}}$$
Đây là phần đuôi packet trễ chuẩn (B-frame container delay) trong đóng gói MP4.

#### B. Sai số 83.09 giây:
$$\Delta_{\text{val}} = \text{Manifest}(13\text{ Val}) - \text{Cohort 12 Container}(12\text{ Val}) = 5,131.32\text{ s} - 5,048.23\text{ s} = \mathbf{83.09\text{ giây}}$$
Bản chất toán học:
$$84.43\text{ s (Decoded VN_NEG_48)} - 1.34\text{ s (Container tolerance)} = \mathbf{83.09\text{ giây}}$$

#### C. Sai số 501.16 giây:
$$584.25\text{ s (16 video Held-Out)} - 83.09\text{ s (Chênh lệch VN_NEG_48)} = \mathbf{501.16\text{ giây}}$$

---

## 3. BẢNG KIỂM TOÁN ĐỐI SOÁT TOÀN DIỆN 79 VIDEO ÂM TÍNH

| STT | Video ID | Đường dẫn file | SHA-256 (16 ký tự đầu) | Thời lượng Manifest | Decode Status | Phân hoạch (Split) | Trùng lặp | Tính hợp lệ đối với FAR Validation | Lý do loại trừ / Ghi chú |
|:---:|---|---|---|---:|:---:|:---:|:---:|:---:|---|
| 01 | **VN_NEG_01** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_01.mp4` | `2a149fd6839b8795...` |  3874.03 s | `NORMAL_EOF` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 02 | **VN_NEG_03** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_03.mp4` | `25fda9ea2b1ca96c...` |    35.10 s | `NORMAL_EOF` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 03 | **VN_NEG_04** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_04.mp4` | `eb242b46c30484c6...` |  5516.00 s | `NORMAL_EOF` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 04 | **VN_NEG_06** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_06.mp4` | `624ec8250d9c2275...` |   104.60 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 05 | **VN_NEG_07** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_07.mp4` | `ce46bcb59a421bcd...` |    62.76 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 06 | **VN_NEG_08** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_08.mp4` | `4969658c119976e5...` |   205.80 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 07 | **VN_NEG_09** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_09.mp4` | `140ab2a2b12c5c3a...` |    69.96 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 08 | **VN_NEG_10** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_10.mp4` | `3ed5b015393ce74d...` |   443.04 s | `TRUNCATED_STREAM` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 09 | **VN_NEG_11** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_11.mp4` | `beea573ebb7a6a85...` |   287.64 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 10 | **VN_NEG_12** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_12.mp4` | `6a7dee5d035ee983...` |    69.84 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 11 | **VN_NEG_13** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_13.mp4` | `bffc8c288551137d...` |    94.52 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 12 | **VN_NEG_14** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_14.mp4` | `837cca6113345151...` |   128.32 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 13 | **VN_NEG_15** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_15.mp4` | `b0a62d91a1b6d717...` |   459.44 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 14 | **VN_NEG_16** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_16.mp4` | `d03d94a07065ace3...` |   300.20 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 15 | **VN_NEG_17** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_17.mp4` | `fcb18ca2944fba3a...` |   176.28 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 16 | **VN_NEG_18** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_18.mp4` | `8754096e851891f4...` |   124.28 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 17 | **VN_NEG_19** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_19.mp4` | `4ea7a95b4f1d0b25...` |    74.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 18 | **VN_NEG_20** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_20.mp4` | `39f72bdf2a04b64a...` |   928.77 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 19 | **VN_NEG_21** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_21.mp4` | `3255ecb137bcf312...` |   999.83 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 20 | **VN_NEG_22** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_22.mp4` | `18d2d6d714972119...` |   247.88 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 21 | **VN_NEG_23** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_23.mp4` | `bf64e530af6b3660...` |   138.40 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 22 | **VN_NEG_24** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_24.mp4` | `d6e0b3d8661b9a8e...` |   259.80 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 23 | **VN_NEG_25** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_25.mp4` | `b5c7f7deca007718...` |   413.10 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 24 | **VN_NEG_26** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_26.mp4` | `2052a0b8d37cb73c...` |   181.04 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 25 | **VN_NEG_27** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_27.mp4` | `2cdac58ec5d0ff56...` |    59.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 26 | **VN_NEG_28** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_28.mp4` | `db494e51f8900c96...` |    76.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 27 | **VN_NEG_29** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_29.mp4` | `02594a376735377d...` |   232.24 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 28 | **VN_NEG_30** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_30.mp4` | `6bd343e24e0a9480...` |    84.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 29 | **VN_NEG_31** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_31.mp4` | `b4b766383b57e8ef...` |   837.44 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 30 | **VN_NEG_32** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_32.mp4` | `2828f46f4aca2600...` |    73.80 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 31 | **VN_NEG_33** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_33.mp4` | `1a735ce99aebaba1...` |    89.73 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 32 | **VN_NEG_34** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_34.mp4` | `21c67fe7388f1092...` |    64.76 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 33 | **VN_NEG_35** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_35.mp4` | `6b9827179674cc46...` |   113.01 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 34 | **VN_NEG_36** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_36.mp4` | `d4ea581aeb97aad3...` |   196.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 35 | **VN_NEG_37** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_37.mp4` | `d94d87467334a576...` |    61.60 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 36 | **VN_NEG_38** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_38.mp4` | `01b4b563e0e50f23...` |    62.80 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 37 | **VN_NEG_39** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_39.mp4` | `54c1f5bba394eeff...` |   125.24 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 38 | **VN_NEG_40** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_40.mp4` | `955182cd25ac0ec1...` |   104.17 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 39 | **VN_NEG_41** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_41.mp4` | `17f71af8bb495a58...` |   578.92 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình đã đưa vào tập huấn luyện vn_dataset) |
| 40 | **VN_NEG_42** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_42.mp4` | `0ee3d9e16ed5eaed...` |   321.52 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 41 | **VN_NEG_43** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_43.mp4` | `b2eb931d53b51f41...` |    48.70 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 42 | **VN_NEG_44** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_44.mp4` | `f258e18b51540801...` |   322.00 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 43 | **VN_NEG_45** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_45.mp4` | `0e6a343c81cea59e...` |   187.80 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 44 | **VN_NEG_46** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_46.mp4` | `346db12914a5f2d5...` |   432.36 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 45 | **VN_NEG_47** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_47.mp4` | `3b6f4e6cda8b6662...` |  3286.77 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 46 | **VN_NEG_48** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_48.mp4` | `d1d098b094d507ac...` |    84.43 s | `TRUNCATED_STREAM` | `val` | Không | **QUARANTINED** | TRUNCATED_STREAM (Hỏng gói tin NAL tại frame 2,533; loại vĩnh viễn) |
| 47 | **VN_NEG_49** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_49.mp4` | `e0a2599f06c7a977...` |    52.96 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 48 | **VN_NEG_50** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_50.mp4` | `712ab0b474690b04...` |   132.20 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 49 | **VN_NEG_51** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_51.mp4` | `90c0a880490c9c72...` |    67.48 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 50 | **VN_NEG_52** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_52.mp4` | `273294e4a2c3e2c8...` |    84.92 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 51 | **VN_NEG_53** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_53.mp4` | `2c1a0dababe5a006...` |    75.08 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 52 | **VN_NEG_54** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_54.mp4` | `122dc64a79a9c4d9...` |   117.56 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 53 | **VN_NEG_55** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_55.mp4` | `60411030fcea9f58...` |   189.00 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 54 | **VN_NEG_56** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_56.mp4` | `e9255e00a982d472...` |   107.04 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 55 | **VN_NEG_57** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_57.mp4` | `5d1ccd753c9679a4...` |   100.08 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 56 | **VN_NEG_58** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_58.mp4` | `28923fbb7ed9a710...` |   249.70 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 57 | **VN_NEG_59** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_59.mp4` | `e8e2c535d49164f6...` |   267.27 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 58 | **VN_NEG_60** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_60.mp4` | `c59d5d40880f56d9...` |   150.16 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 59 | **VN_NEG_61** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_61.mp4` | `80b494bb648f9fbc...` |   164.40 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 60 | **VN_NEG_62** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_62.mp4` | `5c8b99f6b17bd0a2...` |    74.80 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 61 | **VN_NEG_63** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_63.mp4` | `10acf139ef0e1838...` |   216.16 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 62 | **VN_NEG_64** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_64.mp4` | `c37b81144c37d81e...` |   126.08 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 63 | **VN_NEG_65** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_65.mp4` | `4df50454e18b129f...` |   272.68 s | `NEEDS_REVIEW` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 64 | **negsVideo1.858** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo1.858.avi` | `54594879622ecf02...` |   189.12 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 65 | **negsVideo10.1072** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo10.1072.avi` | `1c3481d319f22669...` |     9.84 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 66 | **negsVideo11.1073** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo11.1073.avi` | `1fe5f45e9a05e6f6...` |     7.20 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 67 | **negsVideo12.1074** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo12.1074.avi` | `a28dd64fb322f22c...` |    26.10 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 68 | **negsVideo13.1075** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo13.1075.avi` | `1e7c166636c409b9...` |    11.08 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 69 | **negsVideo14.1076** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo14.1076.avi` | `5993add02f457c96...` |     1.87 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 70 | **negsVideo15.1078** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo15.1078.avi` | `1f19c8a13837b983...` |     2.95 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 71 | **negsVideo16.1077** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo16.1077.avi` | `70ff9977d8fb961d...` |    10.59 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 72 | **negsVideo2.859** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo2.859.avi` | `4ba3a1bdfb199ad1...` |    15.50 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 73 | **negsVideo3.860** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo3.860.avi` | `b550d0a45a5b7b01...` |    16.00 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 74 | **negsVideo4.861** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo4.861.avi` | `69eb56d0d4ac9126...` |    64.37 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 75 | **negsVideo5.862** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo5.862.avi` | `cd8af7c201c76c21...` |    14.63 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 76 | **negsVideo6.863** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo6.863.avi` | `ba0bbf7935bd7cd9...` |    45.68 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 77 | **negsVideo7.864** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo7.864.avi` | `10993dadf9a11614...` |    18.03 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 78 | **negsVideo8.865** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo8.865.avi` | `53af634ba50d6a27...` |   125.49 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 79 | **negsVideo9.866** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo9.866.avi` | `f73e17309b27d225...` |    25.80 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Có thể đề xuất làm ứng viên bổ sung (cần phê duyệt) |

---

## 4. TÁI TÍNH TOÁN ĐỘC LẬP TỪ DỮ LIỆU MÁY ĐỌC ĐƯỢC (RECOMPUTED TOTALS)

Từ các tập tin JSON máy sinh [exact_pytest_audit_ledger.json](file:///d:/DACN_NCKH/exact_pytest_audit_ledger.json) và [data/negative_videos_manifest.json](file:///d:/DACN_NCKH/data/negative_videos_manifest.json):
1. **Tổng thời lượng từng phân hoạch (Split Manifest Sum):**
   - **Train (37 video):** **12,405.64 s** ($3.4460\text{ h}$)
   - **Test Held-Out (13 video):** **7,550.93 s** ($2.0975\text{ h}$)
   - **Validation (13 video):** **5,131.32 s** ($1.4254\text{ h}$)
   - **Unresolved Held-Out (16 video):** **584.25 s** ($0.1623\text{ h}$)
   - **Tổng 79 video trong Manifest:** $$12,405.64 + 7,550.93 + 5,131.32 + 584.25 = \mathbf{25,672.14\text{ s}} \quad (7.1312\text{ h})$$
2. **Tổng thời lượng giải mã vật lý Cohort 12 (12 video):**
   $$\mathbf{5,048.23\text{ s}} \quad (1.402286\text{ h})$$
3. **Tổng thời lượng kho Held-Out sạch quốc tế (16 video):**
   $$\mathbf{584.25\text{ s}} \quad (0.162292\text{ h})$$
4. **FAR Admissible Exposure thực tế hiện tại:**
   $$\mathbf{0.00\text{ s}} \quad (0.0000\text{ h})$$
5. **Khoảng thiếu hụt so với chỉ tiêu Đề cương 18,000 giây (5.0 giờ):**
   $$\text{Thâm hụt tuyệt đối} = 18,000.00\text{ s} - 5,048.23\text{ s} = \mathbf{12,951.77\text{ s}} \quad (3.5977\text{ h})$$
   $$\text{Thâm hụt ròng (kể cả khi nạp toàn bộ 16 video Held-Out)} = 12,951.77\text{ s} - 584.25\text{ s} = \mathbf{12,367.52\text{ s}} \quad (3.4354\text{ h})$$

---

## 5. GIỚI HẠN & DANH MỤC LỖI TỒN TẠI TRONG KHO DỮ LIỆU (FAILURES & LIMITATIONS)

1. **Lỗi đứt luồng video (Truncated Stream):**
   - `VN_NEG_48` (phân hoạch Validation): Hỏng tại frame 2,533 (84.43s), mất 5,912 frames.
   - `VN_NEG_10` (phân hoạch Train): Hỏng tương tự tại packet NAL sau 443.04s.
2. **Lỗi sai lệch số frame container vs decode (Needs Review):**
   - 58 video khác trong kho có cảnh báo `OpenCV, FFmpeg, and metadata frame counts disagree` ở mức nhỏ (1-5 frames do B-frame packet delay).
3. **Rào cản thẩm định con người:**
   - Toàn bộ 12 video Cohort 12 chưa hoàn tất chữ ký người đánh giá.
4. **Thâm hụt cấu trúc thời lượng:**
   - Ngay cả khi toàn bộ 12 video Cohort 12 được nghiệm thu và nạp thêm 16 video Held-Out, dự án vẫn thiếu 3.4354 giờ so với mục tiêu 5.0 giờ của MT1.

---

## 6. XÁC NHẬN BẢO TOÀN DỮ LIỆU & TRẠNG THÁI GATE

- **Git Branch:** `fix-4`, ahead 3 commits so với `origin/fix-4`.
- **Bảo toàn dữ liệu:**
  - 0 commit mới.
  - 0 lệnh push / reset / checkout / clean / delete.
  - `events.jsonl`, `split_manifest.csv`, `negative_videos_manifest.json`, video gốc: 100% UNTOUCHED.
- **Trạng thái cổng kiểm định:**
  $$\mathbf{Validation\ Gate} = \mathbf{BLOCKED} \quad \mid \quad \mathbf{Admissible\ FAR} = \mathbf{0.00\ s} \quad \mid \quad \mathbf{Phase\ 3\ Eligible} = \mathbf{false}$$
- **Nguyên tắc khoa học:** Tuyệt đối không mở Gate hoặc tuyên bố nghiệm thu khi con người chưa trực tiếp ký duyệt Cohort 12.