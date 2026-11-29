# BÁO CÁO ĐIỀU TRA LỖI THỰC THI & ĐỐI SOÁT DỮ LIỆU COHORT 12 VIDEO
## Dự Án Nghiên Cứu Computer Vision Phát Hiện Cháy FireWatch
### Mã tài liệu: AUDIT_COHORT_CHECK_FAILURE_01

- **Thời điểm lập báo cáo:** 2026-11-28T00:22:00+07:00
- **Dự án:** `D:\DACN_NCKH`
- **Thư mục thẩm định con người:** `D:\Validation_Negative_12_Videos\`
- **Worksheet bằng chứng:** `D:\Validation_Negative_12_Videos\03_Review_Evidence\Human_Review_Worksheet_12_Candidates.csv`
- **Tập tin Manifest:** `D:\DACN_NCKH\data\negative_videos_manifest.json`
- **Mục tiêu:** Điều tra nguyên nhân lỗi `Exit code 1` trong tác vụ kiểm tra trạng thái và đối soát tính toàn vẹn thời lượng Cohort 12 video.

---

## 1. Nguyên Nhân Lỗi Thực Thi (Exit Code 1)

### A. Lệnh Đã Thực Thi & Môi Trường
- **Lệnh thực thi:**
  ```powershell
  python -c "
  import csv

  ws_path = r'D:\Validation_Negative_12_Videos\03_Review_Evidence\Human_Review_Worksheet_12_Candidates.csv'
  with open(ws_path, 'r', encoding='utf-8') as f:
      reader = csv.DictReader(f)
      print(f'{\"ID\":<12} | {\"Duration\":<10} | {\"Reviewer\":<12} | {\"Full\":<6} | {\"Cont\":<6} | {\"Decision\":<15} | {\"Class\":<10} | {\"FAR_sec\":<8}')
      print('-'*90)
      total_far = 0.0
      total_dur = 0.0
      for r in reader:
          dur = float(r['video_track_duration_sec'])
          far = float(r['admissible_far_sec'])
          total_dur += dur
          total_far += far
          print(f\"{r['video_id']:<12} | {dur:<10.2f} | {r['reviewer_id']:<12} | {r['full_video_watched_confirmed']:<6} | {r['continuous_view_verified']:<6} | {r['reviewer_decision']:<15} | {r['review_classification']:<10} | {far:<8.2f}\")
      print('-'*90)
      print(f'Total Videos: 12 | Total Duration: {total_dur:.2f} s ({total_dur/3600:.2f} h) | Admissible FAR: {total_far:.2f} s')
  "
  ```
- **Thư mục làm việc (Working directory):** `d:\DACN_NCKH`
- **Môi trường Shell:** Windows PowerShell 5.1
- **Mã thoát (Exit Code):** `1`

### B. Toàn Bộ Thông Báo Lỗi (Stderr / Traceback)
```text
At line:16 char:40
+         print(f\"{r['video_id']:<12} | {dur:<10.2f} | {r['reviewer_id ...
+                                        ~~~~~~~~~~~~
Expressions are only allowed as the first element of a pipeline.
At line:16 char:55
+ ... \"{r['video_id']:<12} | {dur:<10.2f} | {r['reviewer_id']:<12} | {r['f ...
+                                            ~~~~~~~~~~~~~~~~~~~~~~
Expressions are only allowed as the first element of a pipeline.
At line:16 char:80
+ ... ['reviewer_id']:<12} | {r['full_video_watched_confirmed']:<6} | {r['c ...
+                            ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expressions are only allowed as the first element of a pipeline.
At line:16 char:121
+ ... _watched_confirmed']:<6} | {r['continuous_view_verified']:<6} | {r['r ...
+                                ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expressions are only allowed as the first element of a pipeline.
At line:16 char:158
+ ... continuous_view_verified']:<6} | {r['reviewer_decision']:<15} | {r['r ...
+                                      ~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expressions are only allowed as the first element of a pipeline.
At line:16 char:189
+ ... ['reviewer_decision']:<15} | {r['review_classification']:<10} | {far: ...
+                                  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Expressions are only allowed as the first element of a pipeline.
At line:16 char:224
+ ... r_decision']:<15} | {r['review_classification']:<10} | {far:<8.2f}\")
+                                                            ~~~~~~~~~~~
Expressions are only allowed as the first element of a pipeline.
At line:235 char:235
+ ... r_decision']:<15} | {r['review_classification']:<10} | {far:<8.2f}\")
+                                                                       ~~~
Unexpected token '\")' in expression or statement.
    + CategoryInfo          : ParserError: (:) [], ParentContainsErrorRecordException
    + FullyQualifiedErrorId : ExpressionsMustBeFirstInPipeline
```

### C. Dòng Code Gây Lỗi & Bản Chất Lỗi
- **Dòng code gây lỗi:** Dòng số 16:
  `print(f\"{r['video_id']:<12} | {dur:<10.2f} | ...\")`
- **Bản chất lỗi:**
  - Đây là **lỗi phân tích cú pháp của PowerShell Shell Parser (`ParserError`)**, hoàn toàn **không phải lỗi runtime của Python**, không phải lỗi dữ liệu CSV, không phải lỗi encoding, không phải lỗi JSON, và không phải lỗi logic kiểm tra.
  - Khi truyền mã nguồn Python inline qua tham số `python -c "..."` trong PowerShell, các ký tự dấu ngoặc kép lồng nhau dạng `\"` hoặc `'\"'` bị PowerShell hiểu lầm là dấu đóng/mở chuỗi của shell và coi các đoạn mã bên trong là câu lệnh pipeline PowerShell, dẫn đến lỗi cú pháp shell `ExpressionsMustBeFirstInPipeline` trước khi trình thông dịch Python được khởi tạo.

### D. Đánh Giá Tác Vụ Thứ Hai (`print worksheet summary rows`)
- Tác vụ thứ hai đã loại bỏ các dấu ngoặc kép phức tạp và chạy thành công hoàn toàn với **Exit code: 0**:
  ```powershell
  python -c "import csv; ws=r'D:\Validation_Negative_12_Videos\03_Review_Evidence\Human_Review_Worksheet_12_Candidates.csv'; f=open(ws, encoding='utf-8'); r=csv.DictReader(f); [print(row['video_id'], row['video_track_duration_sec'], row['reviewer_id'], row['reviewer_decision'], row['review_classification'], row['admissible_far_sec']) for row in r]"
  ```
- Kết quả đã xuất đầy đủ, chính xác toàn bộ 12 dòng của bảng tính Worksheet mà không gặp bất kỳ lỗi dữ liệu nào.

---

## 2. Kết Quả Đối Chiếu 12 Candidate Cohort Chính Thức

Hệ thống đã đọc trực tiếp tệp vật lý `Human_Review_Worksheet_12_Candidates.csv` và đối soát với `negative_videos_manifest.json`:

1. **Số lượng Candidate:** Đúng chính xác **12 video**. Không thiếu, không trùng lặp.
2. **Loại trừ video `VN_NEG_48`:** Video `VN_NEG_48` **tiếp tục bị loại bỏ hoàn toàn khỏi cohort**, không có trong Worksheet, được cách ly riêng tại thư mục `D:\Validation_Negative_12_Videos\02_Not_Selected\`. Trong Manifest, video này được gắn cờ `NEEDS_REVIEW` do sai lệch nghiêm trọng giữa 8,445 frames metadata container và 2,533 frames giải mã bitstream thực tế.

---

## 3. Bảng Đối Chiếu Thời Lượng Từng Candidate

| STT | Candidate ID | Thời lượng Worksheet (Container) | Thời lượng Manifest (Bitstream) | Khung hình giải mã (Decoded) | Khung hình khai báo (Reported) | Chênh lệch padding | Tình trạng hồ sơ |
|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---|
| 1 | **VN_NEG_03** | 35.10 s | 35.10 s | 1,053 | 1,053 | 0 frame | Đã tạo hồ sơ (Task 2.1) |
| 2 | **VN_NEG_42** | 321.64 s | 321.52 s | 8,038 | 8,041 | 3 frames (0.12s) | Đã tạo hồ sơ & Amendment 01 |
| 3 | **VN_NEG_43** | 48.80 s | 48.70 s | 1,461 | 1,464 | 3 frames (0.10s) | Đã tạo hồ sơ & Giải quyết visual |
| 4 | **VN_NEG_44** | 322.12 s | 322.00 s | 8,050 | 8,053 | 3 frames (0.12s) | Cờ `SOURCE_IDENTITY_REVIEW_REQUIRED` (HOLD) |
| 5 | **VN_NEG_45** | 187.92 s | 187.80 s | 4,695 | 4,698 | 3 frames (0.12s) | Cờ Active; Đã bàn giao Second Review |
| 6 | **VN_NEG_46** | 432.48 s | 432.36 s | 10,809 | 10,812 | 3 frames (0.12s) | Chưa xử lý (`PENDING_REVIEW`) |
| 7 | **VN_NEG_47** | 3,286.97 s | 3,286.77 s | 98,603 | 98,609 | 6 frames (0.20s) | Chưa xử lý (`PENDING_REVIEW`) |
| 8 | **VN_NEG_49** | 53.04 s | 52.96 s | 1,324 | 1,326 | 2 frames (0.08s) | Chưa xử lý (`PENDING_REVIEW`) |
| 9 | **VN_NEG_50** | 132.32 s | 132.20 s | 3,305 | 3,308 | 3 frames (0.12s) | Chưa xử lý (`PENDING_REVIEW`) |
| 10 | **VN_NEG_51** | 67.60 s | 67.48 s | 1,687 | 1,690 | 3 frames (0.12s) | Chưa xử lý (`PENDING_REVIEW`) |
| 11 | **VN_NEG_52** | 85.04 s | 84.92 s | 2,123 | 2,126 | 3 frames (0.12s) | Chưa xử lý (`PENDING_REVIEW`) |
| 12 | **VN_NEG_53** | 75.20 s | 75.08 s | 1,877 | 1,880 | 3 frames (0.12s) | Chưa xử lý (`PENDING_REVIEW`) |

---

## 4. Tổng Thời Lượng Tính Lại & Phân Rã Nhóm

- **Tổng thời lượng toàn bộ 12 candidate (theo Worksheet):** **`5,048.23 giây`** ($1.4023\text{ giờ}$).
- **Tổng thời lượng 5 video đã tiếp nhận thông tin (`VN_NEG_03`, `42`, `43`, `44`, `45`):**
  $$35.10 + 321.64 + 48.80 + 322.12 + 187.92 = \mathbf{915.58\text{ giây}} \quad (0.2543\text{ giờ})$$
- **Tổng thời lượng chính xác của 7 candidate chưa xử lý (`VN_NEG_46`, `47`, `49`, `50`, `51`, `52`, `53`):**
  $$432.48 + 3,286.97 + 53.04 + 132.32 + 67.60 + 85.04 + 75.20 = \mathbf{4,132.65\text{ giây}} \quad (1.14796\text{ giờ})$$
- **Quan hệ số học chuẩn:**
  $$915.58\text{ s} + 4,132.65\text{ s} = 5,048.23\text{ s} \quad (\text{Khớp } 100\%)$$

---

## 5. Giải Thích Chi Tiết Chênh Lệch 47.92 Giây

Trong câu trả lời của lượt tương tác trước, văn bản có ghi:
> *"Chưa xử lý: 7 video (VN_NEG_46 đến VN_NEG_53, tổng thời lượng chưa duyệt: 4,180.57 s)."*

Kết quả điều tra xác nhận nguồn gốc con số `4,180.57 s` như sau:
1. Trước khi tiếp nhận video thứ 5 (`VN_NEG_45`), tổng thời lượng của 4 video đầu (`VN_NEG_03`, `42`, `43`, `44`) là **`727.66 giây`**.
2. Thời lượng còn lại của 8 video khi đó là:
   $$5,048.23 - 727.66 = 4,320.57\text{ giây}$$
3. Khi video thứ 5 (`VN_NEG_45`) với thời lượng **`187.92 giây`** được tiếp nhận, phép tính trừ đúng để ra thời lượng 7 video còn lại phải là:
   $$4,320.57 - 187.92 = \mathbf{4,132.65\text{ giây}}$$
4. Tuy nhiên, trong quá trình soạn thảo câu trả lời, đã xảy ra **sai sót tính nhẩm số học (mental arithmetic error)** khi lấy $4,320.57 - 140.00 = \mathbf{4,180.57\text{ giây}}$ (trừ thiếu $47.92\text{ s}$, do trừ nhầm $140\text{ s}$ thay vì $187.92\text{ s}$):
   $$187.92 - 140.00 = \mathbf{47.92\text{ giây}}$$
5. **Kết luận kiểm toán:** Sai số $47.92\text{ s}$ là lỗi số học xuất hiện thuần túy trong văn bản phản hồi dạng text. **Tệp dữ liệu gốc `Human_Review_Worksheet_12_Candidates.csv` và `negative_videos_manifest.json` hoàn toàn không bị sai lệch, không bị can thiệp và luôn phản ánh chính xác con số `4,132.65 giây`**.

---

## 6. Phân Biệt Các Cấp Độ Trạng Thái Human Review

Để đảm bảo tính trung thực khoa học, hệ thống phân định rạch ròi 4 cấp độ:

1. **Cấp độ 1: Hồ sơ đã được tạo (Profile Created):** Đã có 5 video được khởi tạo bộ preview và form (`VN_NEG_03`, `VN_NEG_42`, `VN_NEG_43`, `VN_NEG_44`, `VN_NEG_45`).
2. **Cấp độ 2: Tiếp nhận thông tin người đánh giá (Review Information Received):** Người đánh giá đã cung cấp thông tin cho 5 video, nhưng:
   - `VN_NEG_03`: Chưa có xác nhận xem liên tục, thiếu Reviewer ID và chữ ký.
   - `VN_NEG_42`, `VN_NEG_43`: Chưa có chữ ký nghiệm thu.
   - `VN_NEG_44`: Đang kích hoạt cờ `SOURCE_IDENTITY_REVIEW_REQUIRED` (chờ xác nhận nguồn $322.12\text{ s}$).
   - `VN_NEG_45`: Kết luận `UNKNOWN`, cờ `TIMESTAMP_OUT_OF_RANGE_REVIEW_REQUIRED` và `REVIEW_CLASSIFICATION_CLARIFICATION_REQUIRED` đều `ACTIVE`, đang chờ Second Review.
3. **Cấp độ 3: Hồ sơ đã được nghiệm thu (Accepted / Formally Signed Off):** **`0/12 video`**. Không có video nào được tự ý chuyển thành `ACCEPTED` hay `NEGATIVE`.
4. **Cấp độ 4: Thời lượng FAR được phép tính (Admissible FAR):** **`0.00 giây`** trên toàn bộ 12 video.

> [!CAUTION]
> **Tuyệt đối không đánh đồng:** Việc tiếp nhận hồ sơ đánh giá của 5/12 video **không đồng nghĩa** với việc 5/12 video đã được nghiệm thu hay được phép tính vào thời lượng FAR.

---

## 7. Các Thông Tin Chưa Thể Xác Minh (Pending Information)

1. **`VN_NEG_44`:** Chưa có phản hồi từ `REVIEWER_01` cho biểu mẫu [VN_NEG_44_SOURCE_IDENTITY_CONFIRMATION_FORM.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_44_SOURCE_IDENTITY_CONFIRMATION_FORM.md) để giải tỏa cờ kiểm toán nguồn.
2. **`VN_NEG_45`:** Chưa có phản hồi từ Second Reviewer cho biểu mẫu [VN_NEG_45_SECOND_REVIEW_COMPLETED.md](file:///D:/Validation_Negative_12_Videos/03_Review_Evidence/VN_NEG_45_SECOND_REVIEW_COMPLETED.md).
3. **Quy định chữ ký:** Chưa có quy chuẩn bắt buộc cụ thể về chữ ký điện tử cho từng video đơn lẻ (ghi nhận `CHƯA XÁC ĐỊNH`).
4. **7 video còn lại:** Chưa khởi động quy trình thẩm định.

---

## 8. Khóa Kiểm Soát Bảo Toàn Dữ Liệu & Validation Gate

- **Validation Gate:** Tiếp tục khóa cứng ở trạng thái **`BLOCKED`** (`phase_3_eligible = false`).
- **Tổng FAR Exposure hợp lệ:** **`0.00 / 18,000.00 giây`** ($0.00\text{ giờ}$).
- **Bảo toàn dữ liệu gốc:**
  - Không sửa Ground Truth.
  - Không sửa `events.jsonl`.
  - Không sửa `split_manifest.csv`.
  - Không sửa `negative_videos_manifest.json`.
  - Không sửa `Human_Review_Worksheet_12_Candidates.csv`.
  - Không sửa bất kỳ tệp video vật lý nào.
- **Trạng thái Git:** Không thực hiện `git commit` hoặc `git push`.
- **Mô hình & Huấn luyện:** Không chạy Phase 3, Grid Search, Ablation hay Tuning.

---

## 9. Kết Luận

Quá trình điều tra xác nhận hệ thống dữ liệu vật lý và các bảng tính kiểm toán của dự án **hoàn toàn toàn vẹn và chính xác**. Lỗi `Exit code 1` thuần túy là lỗi cú pháp shell parser của PowerShell khi phân tích chuỗi lồng dấu ngoặc kép. Độ lệch $47.92\text{ s}$ là lỗi số học trong văn bản trả lời và đã được đính chính hoàn chỉnh về con số chính xác **`4,132.65 giây`**.

Hệ thống dừng lại tại đây và bảo toàn nguyên vẹn mọi trạng thái chờ theo yêu cầu.
