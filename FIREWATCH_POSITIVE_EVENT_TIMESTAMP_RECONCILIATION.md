# FireWatch — Đối soát timestamp sự kiện dương tính

**Phiên** 29/11/2026, Asia/Jakarta · `fix-4` · `cbb0ad362633f6fb0c117695a9a9d3458e8487de`

**Kết luận.** Ba điểm kết thúc vượt biên trên các tệp SHA-256 đã pin. Phân loại kỹ thuật `INVALID_TIMESTAMP` chỉ áp dụng cho timeline của tệp hiện hành. Cả năm hồ sơ nghiên cứu tiếp tục `PENDING_HUMAN_CONFIRMATION`. Không chuyển trạng thái trong dữ liệu chính thức. 0/5 sự kiện có đồng thuận.

## Nguồn và hệ thời gian

Worksheet `runs/audits/week6/validation_gt_review_worksheet.csv` là CSV, không có sheet. Dòng dưới đây tính header là dòng 1. Bốn video thuộc `val` trong split manifest và khớp hash của worksheet, catalog preannotation, cùng mapping ID/nhãn/camera ở dòng JSONL. Các sự kiện được lấy theo ID worksheet, không suy từ tên video.

| ID | Nguồn dưới `datasets/negative_videos/` | SHA-256 | Byte | Container / video (s) | Video time base | FPS danh nghĩa / trung bình | Mẫu `stsz` / frame giải mã |
|---|---|---|---:|---:|---|---:|---:|
| POS_07 | `VN_POS_07.mp4` | `60d119f204a1da65f641e46d5774c5452711e0d1d0f5977fe41622a6ff5339e7` | 15.932.651 | 73,956 / 73,880 | 1/12800 | 25 / 25 | 1.847 / 1.847 |
| POS_08 | `VN_POS_08.mp4` | `ecdccc494555a09ae60bedfd4fe67100be90446316fe083a914ac4ff4a654870` | 4.299.924 | 10,736800 / 10,706089 | 1/90000 | 30 / 29,982938 | 321 / 321 |
| POS_17 | `VN_POS_17.mp4` | `12b0557237d1f68acf667f8574011b4ff542d3241305fd4efab8d06bf541408e` | 307.904.523 | 1500,474 / 1500,440 | 1/12800 | 25 / 25 | 37.511 / 37.511 |
| POS_18 | `VN_POS_18.mp4` | `beb07e78c7e95e21530f6b64018ef6538935b4d1b9709ed0bb108e558eea303f` | 900.457.975 | 4425,050 / 4425,000 | 1/15360 | 30 / 30 | 132.750 / 132.750 |

FFmpeg CLI chạy `-copyts -xerror -map 0:v:0 -vf showinfo=checksum=0 -fps_mode passthrough -f null -` và thoát 0 trên 4 tệp. `-fflags +genpts` được bật để FFmpeg xử lý trường hợp thiếu timestamp. PTS quan sát được đối chiếu với bảng mẫu và time base MP4. Container start và first video presentation PTS đều bằng 0,000 s. Stream duration lấy từ `mdhd`, container duration từ `mvhd`. `ffprobe` không có trong môi trường.

| ID | First PTS ticks | Last PTS ticks | Last PTS (s) | Duration frame cuối | Video edit list |
|---|---:|---:|---:|---:|---|
| POS_07 | 0 | 945152 | 73,840000 | 512 ticks, 0,040000 s | media time 512 ticks, 0,040000 s |
| POS_08 | 0 | 960550 | 10,672778 | 2998 ticks, 0,033311 s | Không có edit list video |
| POS_17 | 0 | 19205120 | 1500,400000 | 512 ticks, 0,040000 s | media time 512 ticks, 0,040000 s |
| POS_18 | 0 | 67967488 | 4424,966667 | 512 ticks, 0,033333 s | media time 512 ticks, 0,033333 s |

POS_18 có chỉ số `showinfo n` cuối là 132.749 tính từ 0. Parser dòng log bắt 132.749 dòng và bỏ sót một dòng ở giữa, thể hiện qua một khoảng 1024 ticks trong chuỗi bắt được. Bảng mẫu và ledger preannotation theo đúng SHA đều có 132.750. Một lượt giải mã kiểm chứng độc lập bằng FFmpeg CUDA với bộ đếm `-progress pipe:1` trả 132.750 frame, mã 0. [JSON PTS](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_positive_pts_raw.json) · [Kiểm chứng CUDA POS_18](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_pos18_count_crosscheck.json) · [Metadata atom](runs/benchmarks/week6_scientific_acceptance/run_20261129_cbb0ad36/week6_positive_container_metadata.json) · [Preannotation](data/vn_pos_preannotation_split_manifest.csv)

## Đối soát từng sự kiện

**Phần này dành cho phụ trách dữ liệu/adjudicator.** Không gửi bảng mốc Annotator 01 cho Annotator 02 trước khi nộp chấm độc lập.

| Sự kiện | Dòng CSV / JSONL | Nhãn | Onset–offset gốc (s) | Vượt biên theo container start (s) | Vượt theo video start (s) | Vượt theo absolute displayed PTS endpoint (s) | Kết luận kỹ thuật |
|---|---:|---|---|---:|---:|---:|---|
| `VAL_POS_07_FIRE` | 2 / 11 | FIRE | 0,10–80,28 | 6,324000 | 6,400000 | 6,400000 | `INVALID_TIMESTAMP` trên tệp pin |
| `VAL_POS_08_FIRE` | 3 / 12 | FIRE | 0,40–25,80 | 15,063200 | 15,093911 | 15,093911 | `INVALID_TIMESTAMP` trên tệp pin |
| `VAL_POS_08_SMOKE` | 4 / 13 | SMOKE | 8,80–25,80 | 15,063200 | 15,093911 | 15,093911 | `INVALID_TIMESTAMP` trên tệp pin |
| `VAL_POS_17_SMOKE` | 5 / 27 | SMOKE | 0,40–20,10 | 0 | 0 | 0 | `SUPPORTED` về biên, chờ đánh giá nội dung |
| `VAL_POS_18_SMOKE` | 6 / 28 | SMOKE | 11,20–70,10 | 0 | 0 | 0 | `SUPPORTED` về biên, chờ đánh giá nội dung |

Điểm cuối PTS là last PTS cộng thời lượng frame cuối. So với PTS của riêng frame cuối, mức vượt lần lượt là 6,440000 s và 15,127222 s. Nếu chuyển POS_07 sang media time trước edit list, 0,040 s hiệu chỉnh cũng không giải thích phần vượt. Timeline video gốc trước bản pin là `UNVERIFIED` cho cả 5 sự kiện, vì thiếu tệp bố mẹ đã pin SHA và ánh xạ offset/timestamp. Không có phép đo mức vượt trên timeline chưa xác định.

| Giả thuyết | Kết quả |
|---|---|
| Nhầm tệp hiện tại | SHA cả bốn tệp khớp worksheet và preannotation. Nhầm tệp từng dùng khi Annotator 01 đánh giá vẫn `UNVERIFIED`. |
| Sai đơn vị | JSONL dùng `start_sec`/`end_sec`. Diễn giải số dưới dạng ms hoặc frame sẽ cho các giá trị khác, nhưng không có provenance ủng hộ. POS_07 và POS_08 có offset phân số nên không phải frame index nguyên chuẩn. |
| Lệch timezone | Mốc là giây tương đối của video, không phải giờ trong ngày. Không có cơ sở hiệu chỉnh UTC+07:00. |
| Clip offset / cắt / chuyển mã | Edit list quan sát được chỉ khoảng 0,033–0,040 s trên các track có edit. Container H.264/AAC và orientation trong POS_08 không chứng minh media nguồn trước đó hoặc lịch sử cắt/chuyển mã. |
| Sai metadata / VFR | Atom và PTS đồng thuận trong giới hạn phép đo. POS_08 có stts đổi bước và FPS trung bình khoảng 29,98. Chênh giữa movie và video chỉ khoảng 0,031 s, trong khi sai lệch hơn 15 s. |
| Sai thao tác nhập | Có thể kiểm tra lại nhật ký phiên hoặc tài liệu gốc. Hiện `UNVERIFIED`. |

## Checklist xác nhận

- [ ] Phụ trách dữ liệu xác định tệp Annotator 01 đã xem, cùng SHA, nguồn bố mẹ và phép ánh xạ clip/timeline nếu có.
- [ ] Xác nhận đơn vị và hệ thời gian của hồ sơ gốc, sau đó xử lý sai lệch mà vẫn bảo toàn lịch sử.
- [ ] Cấp worksheet chấm mù và tệp đã pin để Annotator 02 xem độc lập. Yêu cầu ID, thời điểm, mốc quan sát, attest và bằng chứng.
- [ ] Adjudicator xử lý bất đồng, xác nhận biên của cả hai người rồi bàn giao lại cho Validation Gate.

Chưa có căn cứ để rút các sự kiện ra khỏi mẫu số đánh giá hoặc áp dụng mốc thay thế. Các tính toán sự kiện phụ thuộc tập này tiếp tục bị chặn.
