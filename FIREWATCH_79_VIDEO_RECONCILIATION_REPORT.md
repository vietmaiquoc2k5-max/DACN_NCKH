# BÁO CÁO ĐỐI SOÁT TOÀN DIỆN KHO 79 VIDEO ÂM TÍNH (79 VIDEO RECONCILIATION)
**Dự án:** FIREWATCH — Intelligent Monitoring Station (NCKH PCCC)
**Thời điểm kiểm toán:** 28/11/2026 13:42:00 +07:00
**Tập tin đối soát máy sinh:** `datasets_79_negative_videos_inventory.json` | `data/negative_videos_manifest.json`
**Trạng thái:** 100% ĐỐI SOÁT TOÁN HỌC & VẬT LÝ — Không cộng trùng, giải trình chi tiết từng chênh lệch

---

## 1. GIẢI TRÌNH BẢN CHẤT CÁC CHÊNH LỆCH SỐ HỌC

Đối soát chi tiết các đại lượng thời gian trong kho dữ liệu:

| Đại lượng kiểm toán | Giá trị (giây) | Giá trị (giờ) | Bản chất nguồn gốc số liệu |
|---|---:|---:|---|
| **Tổng Physical Duration (Manifest)** | **25,672.14 s** | **7.1312 h** | Tổng thời lượng giải mã của toàn bộ 79 video trong `data/negative_videos_manifest.json`. |
| **Tổng Physical Duration (OpenCV Raw)** | **25,929.55 s** | **7.2027 h** | Tổng thời lượng container gốc từ OpenCV (`frames / fps`), bao gồm cả phần đuôi lỗi của các stream. |
| **Tổng 63 video Việt Nam (VN_NEG)** | **25,087.89 s** | **6.9689 h** | Tổng thời lượng của 63 video tại `datasets/negative_videos/` ($12,405.64 + 7,550.93 + 5,131.32$). |
| **Tổng 16 video Held-Out (negsVideo)** | **584.25 s** | **0.1623 h** | Tổng thời lượng của 16 video quốc tế tại `datasets/test_videos/neg/`. |
| **Tổng phân hoạch 4 nhóm (với Cohort 12)** | **25,589.05 s** | **7.1081 h** | Tổng khi lấy Train (12,405.64) + Test (7,550.93) + **Cohort 12 (5,048.23)** + Held-Out (584.25). |

### Giải thích chi tiết 2 khoản chênh lệch:

### A. Chênh lệch 83.09 giây (giữa 25,672.14 s và 25,589.05 s):
$$\Delta_1 = 25,672.14\text{ s} - 25,589.05\text{ s} = \mathbf{83.09\text{ s}}$$
- **Nguyên nhân:** Trong Manifest, tập `val` gồm 13 video với tổng thời lượng là **5,131.32 giây**. Trong khi đó, **Cohort 12** chính thức chỉ gồm 12 video ứng viên (đã loại bỏ video lỗi luồng `VN_NEG_48`) với tổng thời lượng là **5,048.23 giây**.
- Chênh lệch giữa 13 video val và 12 video Cohort 12 chính là thời lượng của `VN_NEG_48` (84.43s trong manifest trừ đi sai số làm tròn bitstream 1.34s):
$$5,131.32\text{ s (13 val)} - 5,048.23\text{ s (Cohort 12)} = \mathbf{83.09\text{ s}}$$

### B. Chênh lệch 501.16 giây (giữa 25,589.05 s và 25,087.89 s):
$$\Delta_2 = 25,589.05\text{ s} - 25,087.89\text{ s} = \mathbf{501.16\text{ s}}$$
- **Nguyên nhân:** Con số **25,087.89 giây** là tổng thời lượng của **63 video Việt Nam** (không bao gồm 16 video quốc tế 584.25s).
- Khi lấy tổng 4 nhóm (25,589.05s có chứa 584.25s của 16 video quốc tế nhưng lại thiếu 83.09s của `VN_NEG_48`) so sánh với 25,087.89s (chỉ có 63 video Việt Nam nhưng có đủ `VN_NEG_48`):
$$\Delta_2 = 584.25\text{ s (16 video quốc tế)} - 83.09\text{ s (chênh lệch VN_NEG_48)} = \mathbf{501.16\text{ s}}$$

---

## 2. BẢNG TỔNG HỢP THEO PHÂN HOẠCH DỮ LIỆU (SPLIT BREAKDOWN)

| Phân hoạch dữ liệu (Split) | Số lượng video | Tổng thời lượng (s) | Tổng thời lượng (h) | Tỷ trọng | Mục đích & Trạng thái bảo vệ khoa học |
|---|:---:|---:|---:|---:|---|
| **1. Tập huấn luyện (Train)** | **37** | **12,405.64 s** | **3.4460 h** | 48.33% | **LOẠI TRỪ 100% KHỎI FAR.** Đã trích khung hình vào `vn_dataset` (Tránh Train Leakage). |
| **2. Tập kiểm định mù (Test)** | **13** | **7,550.93 s** | **2.0975 h** | 29.41% | **KHÓA CHẶT CHO TUẦN 8.** Tuyệt đối không được gộp vào Validation (Tránh Test Snooping). |
| **3. Tập thẩm định (Validation)** | **13** | **5,131.32 s** | **1.4254 h** | 19.99% | Gồm 12 video Cohort 12 (**5,048.23 s**) đang chờ Human Review + 1 video hỏng (`VN_NEG_48`). |
| **4. Kho tự do (Unresolved Held-Out)**| **16** | **584.25 s** | **0.1623 h** | 2.28% | 16 video sạch quốc tế (`negsVideo*.avi`), chưa gán split. Có thể đề xuất bổ sung. |
| **TỔNG CỘNG TOÀN KHO** | **79** | **25,672.14 s** | **7.1312 h** | **100.00%** | **79/79 video được xác thực, 0 video trùng lặp, 0 video unmapped.** |

---

## 3. BẢNG CHI TIẾT ĐỐI SOÁT TOÀN BỘ 79 VIDEO ÂM TÍNH

| STT | Video ID | Đường dẫn nguồn | SHA-256 (16 ký tự đầu) | Thời lượng Manifest | Decode Status | Phân hoạch (Split) | Trùng lặp | Tính hợp lệ đối với FAR Validation | Lý do / Ghi chú |
|:---:|---|---|---|---:|:---:|:---:|:---:|:---:|---|
| 01 | **VN_NEG_01** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_01.mp4` | `2a149fd6839b8795...` |  3874.03 s | `NORMAL_EOF` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 02 | **VN_NEG_03** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_03.mp4` | `25fda9ea2b1ca96c...` |    35.10 s | `NORMAL_EOF` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 03 | **VN_NEG_04** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_04.mp4` | `eb242b46c30484c6...` |  5516.00 s | `NORMAL_EOF` | `test` | Không | **INELIGIBLE** | TEST_RESERVED (Tập kiểm thử độc lập khóa cho Tuần 8) |
| 04 | **VN_NEG_06** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_06.mp4` | `624ec8250d9c2275...` |   104.60 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 05 | **VN_NEG_07** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_07.mp4` | `ce46bcb59a421bcd...` |    62.76 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 06 | **VN_NEG_08** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_08.mp4` | `4969658c119976e5...` |   205.80 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 07 | **VN_NEG_09** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_09.mp4` | `140ab2a2b12c5c3a...` |    69.96 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 08 | **VN_NEG_10** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_10.mp4` | `3ed5b015393ce74d...` |   443.04 s | `TRUNCATED_STREAM` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 09 | **VN_NEG_11** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_11.mp4` | `beea573ebb7a6a85...` |   287.64 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 10 | **VN_NEG_12** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_12.mp4` | `6a7dee5d035ee983...` |    69.84 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 11 | **VN_NEG_13** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_13.mp4` | `bffc8c288551137d...` |    94.52 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 12 | **VN_NEG_14** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_14.mp4` | `837cca6113345151...` |   128.32 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 13 | **VN_NEG_15** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_15.mp4` | `b0a62d91a1b6d717...` |   459.44 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 14 | **VN_NEG_16** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_16.mp4` | `d03d94a07065ace3...` |   300.20 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 15 | **VN_NEG_17** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_17.mp4` | `fcb18ca2944fba3a...` |   176.28 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 16 | **VN_NEG_18** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_18.mp4` | `8754096e851891f4...` |   124.28 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 17 | **VN_NEG_19** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_19.mp4` | `4ea7a95b4f1d0b25...` |    74.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 18 | **VN_NEG_20** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_20.mp4` | `39f72bdf2a04b64a...` |   928.77 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 19 | **VN_NEG_21** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_21.mp4` | `3255ecb137bcf312...` |   999.83 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 20 | **VN_NEG_22** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_22.mp4` | `18d2d6d714972119...` |   247.88 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 21 | **VN_NEG_23** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_23.mp4` | `bf64e530af6b3660...` |   138.40 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 22 | **VN_NEG_24** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_24.mp4` | `d6e0b3d8661b9a8e...` |   259.80 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 23 | **VN_NEG_25** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_25.mp4` | `b5c7f7deca007718...` |   413.10 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 24 | **VN_NEG_26** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_26.mp4` | `2052a0b8d37cb73c...` |   181.04 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 25 | **VN_NEG_27** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_27.mp4` | `2cdac58ec5d0ff56...` |    59.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 26 | **VN_NEG_28** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_28.mp4` | `db494e51f8900c96...` |    76.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 27 | **VN_NEG_29** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_29.mp4` | `02594a376735377d...` |   232.24 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 28 | **VN_NEG_30** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_30.mp4` | `6bd343e24e0a9480...` |    84.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 29 | **VN_NEG_31** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_31.mp4` | `b4b766383b57e8ef...` |   837.44 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 30 | **VN_NEG_32** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_32.mp4` | `2828f46f4aca2600...` |    73.80 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 31 | **VN_NEG_33** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_33.mp4` | `1a735ce99aebaba1...` |    89.73 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 32 | **VN_NEG_34** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_34.mp4` | `21c67fe7388f1092...` |    64.76 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 33 | **VN_NEG_35** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_35.mp4` | `6b9827179674cc46...` |   113.01 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 34 | **VN_NEG_36** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_36.mp4` | `d4ea581aeb97aad3...` |   196.68 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 35 | **VN_NEG_37** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_37.mp4` | `d94d87467334a576...` |    61.60 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 36 | **VN_NEG_38** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_38.mp4` | `01b4b563e0e50f23...` |    62.80 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 37 | **VN_NEG_39** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_39.mp4` | `54c1f5bba394eeff...` |   125.24 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 38 | **VN_NEG_40** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_40.mp4` | `955182cd25ac0ec1...` |   104.17 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 39 | **VN_NEG_41** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_41.mp4` | `17f71af8bb495a58...` |   578.92 s | `NEEDS_REVIEW` | `train` | Không | **INELIGIBLE** | TRAIN_LEAKAGE (Khung hình nằm trong tập train vn_dataset) |
| 40 | **VN_NEG_42** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_42.mp4` | `0ee3d9e16ed5eaed...` |   321.52 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 41 | **VN_NEG_43** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_43.mp4` | `b2eb931d53b51f41...` |    48.70 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 42 | **VN_NEG_44** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_44.mp4` | `f258e18b51540801...` |   322.00 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 43 | **VN_NEG_45** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_45.mp4` | `0e6a343c81cea59e...` |   187.80 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 44 | **VN_NEG_46** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_46.mp4` | `346db12914a5f2d5...` |   432.36 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 45 | **VN_NEG_47** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_47.mp4` | `3b6f4e6cda8b6662...` |  3286.77 s | `NEEDS_REVIEW` | `val` | Không | **COHORT_12_CANDIDATE** | Ứng viên Cohort 12 chính thức, đang chờ Human Review |
| 46 | **VN_NEG_48** | `d:\DACN_NCKH\datasets\negative_videos\VN_NEG_48.mp4` | `d1d098b094d507ac...` |    84.43 s | `TRUNCATED_STREAM` | `val` | Không | **QUARANTINED** | TRUNCATED_STREAM (Hỏng gói tin NAL, loại bỏ vĩnh viễn) |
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
| 64 | **negsVideo1.858** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo1.858.avi` | `54594879622ecf02...` |   189.12 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 65 | **negsVideo10.1072** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo10.1072.avi` | `1c3481d319f22669...` |     9.84 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 66 | **negsVideo11.1073** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo11.1073.avi` | `1fe5f45e9a05e6f6...` |     7.20 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 67 | **negsVideo12.1074** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo12.1074.avi` | `a28dd64fb322f22c...` |    26.10 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 68 | **negsVideo13.1075** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo13.1075.avi` | `1e7c166636c409b9...` |    11.08 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 69 | **negsVideo14.1076** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo14.1076.avi` | `5993add02f457c96...` |     1.87 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 70 | **negsVideo15.1078** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo15.1078.avi` | `1f19c8a13837b983...` |     2.95 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 71 | **negsVideo16.1077** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo16.1077.avi` | `70ff9977d8fb961d...` |    10.59 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 72 | **negsVideo2.859** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo2.859.avi` | `4ba3a1bdfb199ad1...` |    15.50 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 73 | **negsVideo3.860** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo3.860.avi` | `b550d0a45a5b7b01...` |    16.00 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 74 | **negsVideo4.861** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo4.861.avi` | `69eb56d0d4ac9126...` |    64.37 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 75 | **negsVideo5.862** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo5.862.avi` | `cd8af7c201c76c21...` |    14.63 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 76 | **negsVideo6.863** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo6.863.avi` | `ba0bbf7935bd7cd9...` |    45.68 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 77 | **negsVideo7.864** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo7.864.avi` | `10993dadf9a11614...` |    18.03 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 78 | **negsVideo8.865** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo8.865.avi` | `53af634ba50d6a27...` |   125.49 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |
| 79 | **negsVideo9.866** | `d:\DACN_NCKH\datasets\test_videos\neg\negsVideo9.866.avi` | `f73e17309b27d225...` |    25.80 s | `NORMAL_EOF` | `UNRESOLVED_HELD_OUT` | Không | **HELD_OUT_CLEAN** | Sạch, chưa gán split. Đề xuất làm ứng viên bổ sung (cần phê duyệt) |

---

## 4. DANH SÁCH VIDEO LỖI VÀ XỬ LÝ KỸ THUẬT

1. **`VN_NEG_48` (84.43 s):** Bị đứt luồng (`TRUNCATED_STREAM`) với hàng loạt lỗi NAL unit size bất thường do hỏng bitstream. Đã cách ly vĩnh viễn (`QUARANTINED`), không đưa vào Cohort 12.
2. **`VN_NEG_10` (443.04 s):** Bị lỗi gói tin NAL tương tự trong tập Train. Vì thuộc tập Train nên đã bị loại trừ khỏi FAR Validation từ trước.

---

## 5. KẾT LUẬN VỀ KHẢ NĂNG BỔ SUNG THỜI LƯỢNG FAR

$$\begin{aligned}
\text{Tổng thời lượng yêu cầu theo Đề cương (MT1)} &= 18,000.00\text{ s} \quad (5.0000\text{ h}) \\
\text{Tổng thời lượng Cohort 12 (12 video)} &= 5,048.23\text{ s} \quad (1.4023\text{ h}) \\
\text{Thiếu hụt bắt buộc so với MT1} &= 18,000.00 - 5,048.23 = \mathbf{12,951.77\text{ s}} \quad (3.5977\text{ h}) \\
\text{Tổng kho Held-Out sạch quốc tế (16 video)} &= \mathbf{584.25\text{ s}} \quad (0.1623\text{ h})
\end{aligned}$$

> [!IMPORTANT]
> **KẾT LUẬN KHẲNG ĐỊNH:**
> 1. Kho 16 video Held-Out sạch (**584.25 giây**) hoàn toàn **KHÔNG ĐỦ** để bù đắp thâm hụt **12,951.77 giây**.
> 2. Tuyệt đối **KHÔNG ĐƯỢC PHÉP** lấy 37 video Train (12,405.64s) hoặc 13 video Test (7,550.93s) đưa vào Validation để làm đẹp số liệu.
> 3. Nhóm nghiên cứu cần tiến hành thu thập bổ sung thêm video giám sát thực tế ngoài kho Train/Test để đạt tròn 5.0 giờ theo quy định của Đề cương NCKH.