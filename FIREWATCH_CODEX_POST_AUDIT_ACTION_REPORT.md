# FireWatch — Báo cáo bổ sung sau kiểm toán

**Thời điểm** 29/11/2026, khoảng 01:13–01:17, Asia/Jakarta (UTC+07:00)\
**Repository** `D:\DACN_NCKH` · `fix-4` · HEAD `cbb0ad362633f6fb0c117695a9a9d3458e8487de`

## Kết luận

- **Validation Gate `BLOCKED`, `phase_3_eligible=false`.** Chạy lại logic gate trên đầu vào hiện tại và chặn xuất tệp trong tiến trình. Gate ghi 0/5 sự kiện dương tính đồng thuận, 0/13 âm tính được xác nhận, 1 lỗi kỹ thuật, 0/18.000 giây FAR hợp lệ. Provenance `VALID` theo phép kiểm tồn tại và băm tệp của auditor. [Kiểm toán trước](docs/archive/audits/FIREWATCH_CODEX_FULL_PROGRESS_AUDIT.md) · [Gate](scripts/validate_week6_gate.py)
- **Phát hiện mới ở tập dương tính.** Ba sự kiện trên POS_07/POS_08 có offset Annotator 01 ngoài thời lượng tệp worksheet. Các tệp đều khớp SHA-256 và giải mã đủ, nên cần phụ trách dữ liệu và adjudicator đối chiếu timeline hoặc provenance trước khi dùng cho đồng thuận.
- **Đối soát âm tính hoàn tất ở cấp tệp.** Đã băm lại 79 video với tổng hơn 7,83 GB, kiểm chứng ba đường dẫn của Cohort 12 và tái lập lỗi kỹ thuật của VN_NEG_48. Tập 79 video không có khóa SHA trùng nhau. Thời lượng probe và nguồn gán split chưa đủ để công nhận cho FAR.
- **AppTest import và render mẫu thành công**, collection 586 case. 34 test đạt là kết quả thực thi của phiên trước. Chưa chạy full suite, chưa sửa code hoặc thực hiện thí nghiệm mới.

## 1. Đối soát nguồn Cohort 12

Mỗi ô nguồn ghi **tên tệp · SHA-256 · byte · duration giây**. Ghép tên tệp với đường dẫn đầu bảng để tra chính xác. Duration được đo dưới dạng `CAP_PROP_FRAME_COUNT/FPS` của OpenCV, là thời lượng danh nghĩa. Thời lượng giải mã của tập theo manifest đã được kiểm tra ở báo cáo trước và là 5.046,89 giây. SHA-256 của tệp review ngoài repo và tệp tại đường dẫn manifest khớp nhau 12/12. SHA khai báo và kích thước khai báo trong manifest khớp dữ liệu trên đĩa 12/12.

| Video | Đường dẫn manifest `datasets/negative_videos/` | Thư mục review `D:/Validation_Negative_12_Videos/01_Candidates_12/` | Thư mục ứng viên repo `Validation_Negative_12_Videos/01_Candidates_12/` | Tình trạng review |
|---|---|---|---|---|
| VN_NEG_03 | `VN_NEG_03.mp4` · `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` · 18.492.935 · 35,10 | `VN_NEG_03.mp4` · `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` · 18.492.935 · 35,10 | `VN_NEG_03.mp4.mp4` · `e1238cefd2820fe8cf423bd4dd8fc7d16cb1c5a4520eed636536c86bd62cbe1a` · 29.750.604 · 225,36 | `PENDING_REVIEW` |
| VN_NEG_42 | `VN_NEG_42.mp4` · `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` · 72.738.585 · 321,64 | `VN_NEG_42.mp4` · `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` · 72.738.585 · 321,64 | `VN_NEG_42..mp4` · `6dc8bc35953409c7b4789748f869ec707fb228d73695720451ebb318b41fbf02` · 37.581.593 · 297,13 | `PENDING_REVIEW` |
| VN_NEG_43 | `VN_NEG_43.mp4` · `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` · 9.560.179 · 48,80 | `VN_NEG_43.mp4` · `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` · 9.560.179 · 48,80 | `VN_NEG_43.mp4` · `8d310e0c4cf5208eb14e54be2ec78fb9cab1bc78bcb0f9022e3c4bfbc86d4bd0` · 170.670.945 · 52,65 | `PENDING_REVIEW` |
| VN_NEG_44 | `VN_NEG_44.mp4` · `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` · 115.469.312 · 322,12 | `VN_NEG_44.mp4` · `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` · 115.469.312 · 322,12 | `VN_NEG_44.mp4.mp4` · `88c6c18fb61aa5602d91a80abd889fc7e7b9881ab84bfb9e23950cbc553eda71` · 199.795.634 · 421,73 | `HOLD` |
| VN_NEG_45 | `VN_NEG_45.mp4` · `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` · 45.808.826 · 187,92 | `VN_NEG_45.mp4` · `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` · 45.808.826 · 187,92 | `VN_NEG_45.mp4.mp4` · `d1e74f3255d11efa053e394a455c6c76b159b8723e79bc3609af4ae4ae45ad50` · 161.862.886 · 383,23 | `HOLD` |
| VN_NEG_46 | `VN_NEG_46.mp4` · `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` · 212.990.089 · 432,48 | `VN_NEG_46.mp4` · `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` · 212.990.089 · 432,48 | `VN_NEG_46.mp4.mp4` · `34701550aa53e4b930d3478b293367d84df2603bee19dac887666b7272c9dcb0` · 11.102.127 · 56,58 | `PENDING_REVIEW` |
| VN_NEG_47 | `VN_NEG_47.mp4` · `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` · 438.220.610 · 3.286,97 | `VN_NEG_47.mp4` · `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` · 438.220.610 · 3.286,97 | `VN_NEG_47.mp4.mp4` · `5c8a0013902a5dd9af1967d4f207b8209166e8a67bab1e514dff90ff5bfc0ea2` · 38.960.515 · 92,66 | `PENDING_REVIEW` |
| VN_NEG_49 | `VN_NEG_49.mp4` · `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` · 18.447.363 · 53,04 | `VN_NEG_49.mp4` · `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` · 18.447.363 · 53,04 | `VN_NEG_49.mp4.webm` · `0781b63a889d6cdf7e2d2c15b04ffe382b29b932eb31deb2548ffbf07613c443` · 167.413.969 · 106,08 | `PENDING_REVIEW` |
| VN_NEG_50 | `VN_NEG_50.mp4` · `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` · 21.542.566 · 132,32 | `VN_NEG_50.mp4` · `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` · 21.542.566 · 132,32 | `VN_NEG_50.mp4.mp4` · `e41f153db64e3fbdc0001206ea8c197ac8e7ba8de9f89cd040e26283119d571b` · 69.348.321 · 252,14 | `PENDING_REVIEW` |
| VN_NEG_51 | `VN_NEG_51.mp4` · `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` · 11.846.562 · 67,60 | `VN_NEG_51.mp4` · `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` · 11.846.562 · 67,60 | `VN_NEG_51.mp4` · `5f6685a89dff25bf0051383f8fc9e210213417bf0c76240e26ed378e5b05ed0a` · 40.395.219 · 98,26 | `PENDING_REVIEW` |
| VN_NEG_52 | `VN_NEG_52.mp4` · `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` · 17.710.352 · 85,04 | `VN_NEG_52.mp4` · `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` · 17.710.352 · 85,04 | `VN_NEG_52.mp4.mp4` · `770ad3434a12b6c5fea83a3898d0905f136ff53f1b4d6479e5e0194c633f61c1` · 12.679.409 · 70,36 | `PENDING_REVIEW` |
| VN_NEG_53 | `VN_NEG_53.mp4` · `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` · 15.985.721 · 75,20 | `VN_NEG_53.mp4` · `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` · 15.985.721 · 75,20 | `VN_NEG_53.mp4.mp4` · `4ddcb25fbc90873d8da40e0ecd72f660733d8a0d672441c6d016dbebd06a178b` · 11.314.677 · 93,98 | `PENDING_REVIEW` |

**Nguồn chuẩn có thẩm quyền chờ xác nhận.** Bảng chứng minh nhận dạng byte và vị trí tham chiếu trong manifest. Quyết định chuẩn hóa đường dẫn, chấp nhận nguồn và gắn hồ sơ Human Review với SHA thuộc phụ trách dữ liệu. Worksheet review ngoài repo có 12 mục `PENDING_REVIEW`, 0 chữ ký đã xác thực. VN_NEG_44 và VN_NEG_45 tiếp tục `HOLD`; trường quyết định của hai hồ sơ vẫn `PENDING_REVIEW`.

- **VN_NEG_44.** Tệp ứng viên trong repo dài 421,73 giây ở 30 FPS, trùng thời lượng/FPS của bản tải lên khác từng nêu trong hồ sơ nghi vấn. Đây là manh mối cho thủ tục xác minh. Không có bằng chứng người thẩm định thực sự đã xem đúng SHA nào. [Hồ sơ nguồn VN_NEG_44](VN_NEG_44_SOURCE_IDENTITY_CONFIRMATION_STATUS.md)
- **VN_NEG_45.** Tệp đã pin trong worksheet dài danh nghĩa 187,92 giây. Tệp ứng viên cùng ID dài 383,23 giây. Việc đó không giải quyết nguồn gốc các timestamp ngoài dải. Hồ sơ vẫn cần xác minh nguồn và Reviewer 02 độc lập. [Hồ sơ VN_NEG_45](docs/archive/video-review/VN_NEG_45_SECOND_REVIEW_AUDIT_REPORT.md)
- Tệp cùng ID khác SHA không được kế thừa Human Review. Tất cả video của bảng đang đóng góp 0 giây FAR.

## 2. Chuẩn bị dữ liệu Validation

| Phạm vi | Số tệp | Giây khai báo manifest | Giây probe CAP/FPS | FAR Validation được phép hiện tại |
|---|---:|---:|---:|---:|
| Train | 37 | 12.405,64 | 12.463,39 | 0 |
| Validation | 13 | 5.131,32 | 5.329,73 | 0 |
| Test | 13 | 7.550,93 | 7.552,17 | 0 |
| Held-Out chưa có split | 16 | 584,25 | 584,27 | 0 |

- Đối chiếu từng ID theo [manifest âm tính](data/negative_videos_manifest.json) với [split ảnh VN](datasets/vn_dataset/split_manifest.csv). Tất cả 79 đường dẫn mở được để probe và 79 SHA/kích thước khớp khai báo. Không có ID ở nhiều split. Không có SHA giống nhau giữa 79 nguồn inventory, hoặc giữa 12 ứng viên khác bản trong repo và 79 nguồn inventory. Bản review ngoài repo là 12 bản trùng byte đã biết với các dòng manifest tương ứng. SHA-256 không phát hiện clip gần giống, bản encode khác hoặc trùng cảnh.
- Manifest ghi `SURVEILLANCE_NEGATIVE_BATCH` cho 79 mục. Đây là nhãn nguồn hiện có. Nguồn tự quay, cảnh gây nhiễu và độc lập cảnh/camera cần người phụ trách xác nhận trước nghiệm thu MT1. Phép đối chiếu này giữ nguyên Train/Test, 16 Held-Out và các trạng thái review.
- 60 video lệch hơn 0,015 giây giữa giá trị khai báo và probe. Hai cột dùng nguồn thời lượng khác nhau. Riêng VN_NEG_48, 281,50 giây là metadata và 84,43 giây là phần đầu ra OpenCV, cả hai đóng góp 0 giây FAR. [Báo cáo lỗi riêng VN_NEG_48](docs/archive/audits/FIREWATCH_VN_NEG_48_TECHNICAL_FAILURE_REPORT.md)
- VN_NEG_10 ở Train. Manifest lịch sử ghi `TRUNCATED_STREAM`, còn integrity ledger ghi `NORMAL_EOF` cho cùng SHA. Phiên này kiểm SHA và metadata của VN_NEG_10. Trạng thái giải mã của hai sổ chưa được phân xử, quyền tham gia FAR vẫn là 0.
- Validation có 13 dòng nhưng chỉ 12 tệp có bằng chứng giải mã đầy đủ đã xác nhận trong kiểm toán trước. Shortfall hiện tại **18.000 giây**. Nếu duyệt đủ 12 và các tệp được chấp nhận đủ chuẩn MT1, cần thêm **12.953,11 giây**. Train/Test luôn tách khỏi mẫu số Validation. Held-Out tiếp tục cách ly cho đến khi có phê duyệt.

## 3. Chuẩn bị chấm độc lập sự kiện dương tính

Cả 5 hàng worksheet khớp ID, nhãn và camera với dòng JSONL đã chỉ định. Bốn tệp nguồn khớp SHA-256 của worksheet. Chúng thuộc Validation theo split hiện tại. Mỗi trường quyết định người chấm 02 đang `PENDING_REVIEW`, chưa có định danh/timestamp, và hai attest đều `FALSE`.

| Event ID | Tệp worksheet | SHA-256 kiểm lại | Nhãn | Dòng JSONL | Video probe / container (s) | Kiểm tra biên Annotator 01 |
|---|---|---|---|---:|---:|---|
| `VAL_POS_07_FIRE` | `datasets/negative_videos/VN_POS_07.mp4` | `60d119f204a1da65f641e46d5774c5452711e0d1d0f5977fe41622a6ff5339e7` | FIRE | 11 | 73,88 / 73,96 | Offset vượt thời lượng, cần xử lý |
| `VAL_POS_08_FIRE` | `datasets/negative_videos/VN_POS_08.mp4` | `ecdccc494555a09ae60bedfd4fe67100be90446316fe083a914ac4ff4a654870` | FIRE | 12 | 10,71 / 10,74 | Offset vượt thời lượng, cần xử lý |
| `VAL_POS_08_SMOKE` | `datasets/negative_videos/VN_POS_08.mp4` | `ecdccc494555a09ae60bedfd4fe67100be90446316fe083a914ac4ff4a654870` | SMOKE | 13 | 10,71 / 10,74 | Offset vượt thời lượng, cần xử lý |
| `VAL_POS_17_SMOKE` | `datasets/negative_videos/VN_POS_17.mp4` | `12b0557237d1f68acf667f8574011b4ff542d3241305fd4efab8d06bf541408e` | SMOKE | 27 | 1.500,44 / 1.500,47 | Trong phạm vi theo metadata |
| `VAL_POS_18_SMOKE` | `datasets/negative_videos/VN_POS_18.mp4` | `beb07e78c7e95e21530f6b64018ef6538935b4d1b9709ed0bb108e558eea303f` | SMOKE | 28 | 4.425,00 / 4.425,05 | Trong phạm vi theo metadata |

**Bằng chứng kiểm toán dành cho phụ trách dữ liệu và adjudicator.** FFmpeg `-xerror` giải mã hết POS_07 và POS_08, lần lượt 1.847 và 321 frame, tới khoảng 73,88 s và 10,70 s. POS_17/POS_18 chỉ probe metadata trong phiên này. Với ba hàng ngoài biên, phép so sánh vẫn thất bại khi dùng duration container hoặc nới 0,5 giây. Đối chiếu catalog/preannotation cho POS_07/08 cũng ghi đúng hash và thời lượng ngắn. Cần người phụ trách làm rõ nguồn/video và hệ thời gian của annotation đời trước. Gate hiện short-circuit khi worksheet còn pending và chỉ so biên cho mốc Annotator 02 khi có submission, nên dòng “0 invalid” của gate không bao phủ lỗi mốc Annotator 01. [Worksheet chấm mù](runs/audits/week6/validation_gt_review_worksheet.csv) · [JSONL dành cho đối soát](data/ground_truth/events.jsonl) · [Preannotation manifest](data/vn_pos_preannotation_split_manifest.csv)

### Checklist có thể bàn giao cho Annotator 02

- [ ] Nhận file và SHA đã được phụ trách xác nhận, cùng event ID/nhãn đích từ worksheet chấm mù. Với POS_07 và POS_08, xác nhận timeline do phụ trách dữ liệu cung cấp trước khi dùng kết quả cho đối chiếu.
- [ ] Ghi reviewer ID khác Annotator 01 và thời gian review ISO 8601. Xem toàn bộ video đã xác nhận và ghi nhận việc đánh giá độc lập.
- [ ] Dùng mốc của chính tệp đang xem, ghi onset/offset quan sát được và bằng chứng. Nếu không thể quyết định hoặc phát hiện vấn đề nguồn/hệ thời gian, ghi rõ vướng mắc.
- [ ] Nộp kết quả độc lập, không mở mốc của Annotator 01 hoặc dự đoán mô hình. Sau khi nộp, adjudicator xử lý bất đồng và giữ lịch sử đối chiếu theo SOP.

## 4. Lỗi thư mục tạm và kế hoạch kiểm thử

**Nguyên nhân đã xác định.** Streamlit 1.65.0 khởi tạo `TMP_DIR = tempfile.TemporaryDirectory()` ở cấp module trong `streamlit.testing.v1.app_test` dòng 120. Pytest import `AppTest` từ `tests/test_gt_studio_ui.py` ngay khi collection. Cơ chế chặn ghi tuyệt đối của phiên audit trước từ chối cả lượt Python dò thư mục tạm, dẫn tới `FileNotFoundError: No usable temporary directory found`. Lỗi xảy ra trước khi chạy fixture và trước app. Hai lệnh smoke phiên này đã import thành công và render mẫu AppTest trung tính bằng thư mục tạm OS có thể ghi. Pytest collection hoàn tất **586 cases, 0 lỗi collection**. Phiên hiện tại chưa chạy các test case dự án.

| Lần kiểm | Collection | Execution |
|---|---|---|
| Audit trước, có chặn ghi | 585 cases và 1 lỗi import UI | 34 passed, 0 failed, 0 skipped, 0 errors ở lượt chạy nhóm riêng |
| Bổ sung, cấp thư mục tạm hệ điều hành | 586 cases, 0 lỗi collection | Import và render mẫu thành công. Chưa chạy full suite hoặc test UI nghiên cứu |

**Phương án đề xuất** là dùng thư mục tạm riêng có quyền ghi bên ngoài repo, đặt `TEMP`, `TMP`, `TMPDIR` ở tiến trình con trước khi nhập pytest/Streamlit và kiểm tra khả năng tạo thư mục trước collection. Nếu cần siết giám sát ghi, chỉ cho phép root tạm đó, tiếp tục bảo vệ vùng dữ liệu/checkout dự án. CI có thể kiểm tra import AppTest hoặc báo lỗi thư mục tạm rõ ràng tại đầu job. Việc chuyển import vào thân test chỉ dời lỗi sang execution, và không cần chỉnh mã trong `site-packages` hay app để khắc phục ràng buộc này.

1. Sau khi duyệt cách triển khai, chạy smoke đường dẫn tạm, import, và `python -B -m pytest -s -p no:cacheprovider --collect-only -q tests`. Đối chiếu 586 case tại HEAD này và 0 lỗi collection.
2. Chạy `tests/test_gt_studio_ui.py` với fixture Studio sinh trong temp riêng. Xác nhận mở nguồn, điều hướng frame, draft và export, rồi chạy các test Studio về recovery, integrity, independence và adjudication. Dữ liệu fixture phải được tách khỏi dữ liệu review thật.
3. Rà test có side effect trước run toàn bộ. `tests/test_fix4_evidence_gates.py::TestFix4EvidenceGates::test_clean_checkout_preserves_crlf_in_both_git_modes` gọi `git clone` và `git checkout` thực, dù chạy trong thư mục tạm. Với ràng buộc hiện tại, bỏ case này khỏi lượt được phép bằng `--deselect` và báo rõ số deselected. Một lượt full không lọc cần phê duyệt riêng về checkout. Giữ cấm huấn luyện/tuning/Phase 3 và chỉ chạy các test phù hợp ràng buộc này.

## 5. Audit YOLO, MT4 và ablation

**Năm YOLO run.** Đã đọc `args.yaml`, kiểm tra 50 epoch liên tiếp trong `results.csv` và băm `weights/best.pt` trực tiếp cho từng run dưới `runs/detect/runs/benchmarks/`. Cấu hình chung dùng `data_dfire.yaml`, imgsz 640, batch 8, device 0. Seed trong args khớp tên. Cột metric là hàng có mAP50 cao nhất của log training. Mốc epoch gắn với checkpoint best không được suy ra từ tên `best.pt`. Cả năm thư mục hiện không có `weights/last.pt`.

| Run | Epoch thực tế | Epoch đỉnh mAP50 trong log | Precision | Recall | mAP50 | mAP50–95 | SHA-256 best.pt |
|---|---:|---:|---:|---:|---:|---:|---|
| `yolov8n_seed42` | 50 | 50 | 0,76440 | 0,69134 | 0,76363 | 0,42947 | `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` |
| `yolov8n_seed123` | 50 | 49 | 0,77847 | 0,70047 | 0,76904 | 0,44194 | `620061ff1be61e550bb19430873b007efa2c863e4003cb3781b7b11003ca68cb` |
| `yolov8n_seed456` | 50 | 47 | 0,76140 | 0,69771 | 0,76445 | 0,43925 | `4b01af752a09f96404c07a147824a34a965820f0ebe202d4513042059ba18208` |
| `yolo11n_seed123` | 50 | 49 | 0,77240 | 0,68341 | 0,76361 | 0,43983 | `f3381f9b42a550f5238826d912913b633a2d7c5a78efbead1b42c69c5f468c49` |
| `yolo11n_seed456` | 50 | 50 | 0,75285 | 0,69881 | 0,76314 | 0,43995 | `0b96d6fc7aaad682644c72a09b57b8f83bbc7cca274d54559487241f24e2413a` |

**Ba pilot MT4.** Cùng YOLOv8n seed 42, SGD, imgsz 640, batch 8, LR 0,01 và 30 epoch thực tế. Mỗi run có 30 dòng CSV, 30 mục history, receipt `TRAINED`, best và last. SHA của last khớp receipt, SHA best khớp bản bàn giao. SHA protocol khớp `handoff/week5/protocol.json`, SHA dataset khớp `handoff/week5/dataset_manifest.json`, và baseline khớp YOLOv8n seed 42. Với freeze/replay, receipt ghi cùng hash backbone trước và sau. Replay có 147/732 lượt trình bày ảnh D-Fire mỗi epoch, tức 20,08%. [Protocol](handoff/week5/protocol.json) · [Bảng đánh giá](runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/comparison.csv)

| Pilot | Epoch | Freeze | VN + D-Fire mỗi epoch | VN Val mAP50 (delta) | D-Fire Val mAP50 (delta) | SHA-256 best bàn giao |
|---|---:|---|---|---:|---:|---|
| `full_finetune` | 30 | 0 backbone | 585 + 0 | 47,60% (-0,12 điểm) | 79,86% (-4,02 điểm) | `11f460c7bc1408c3da9bd99fb9299da3d7b78c80ac3a36161b39a9652339050b` |
| `freeze_backbone` | 30 | 10 | 585 + 0 | 47,19% (-0,54 điểm) | 81,27% (-2,60 điểm) | `0fa658c2f041175b36bf33f2fcf59c055b1c19a12e057baf3d079ce4c70546cc` |
| `replay_20_percent` | 30 | 10 | 585 + 147 | 49,30% (1,58 điểm) | 80,83% (-3,05 điểm) | `356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df` |

Baseline là **47,72% VN Val / 83,88% D-Fire Val**. Full và freeze đều giảm VN. Replay cao nhất trong ba pilot nhưng cách ngưỡng tăng VN **3,42 điểm**, và mức mất D-Fire vượt giới hạn **1,05 điểm**. Replay giảm mức quên so với full fine-tune, còn freeze có mức quên thấp nhất trong các pilot nhưng vẫn vượt 2 điểm. Đây là lý do định lượng khiến MT4 chưa đạt. Các pilot chỉ có một seed và 585 ảnh VN train được ghi trong receipt. Log cho thấy điểm đỉnh VN mAP50 ở epoch 2/3/4 theo thứ tự full/freeze/replay. Những dữ liệu này mô tả độ nhạy của pilot và giới hạn khái quát, không chứng minh nguyên nhân nhân quả hay hiệu quả trên Test.

**Tuần 6 chưa có ablation thực đo.** CSV và JSON đều có 9 mục `DRY_RUN`, 7 hash cấu hình phân biệt, 9 trạng thái event `BLOCKED` và 0 mục có metric. Trường `total_completed_runs=9` đếm mục plan đã ghi. Runner kiểm split và hash checkpoint nhưng chưa dùng trạng thái gate tổng hợp để chặn nhánh nạp model. Phiên này chỉ đọc artifact. [Ledger CSV](runs/benchmarks/week6_ablation/ablation_results.csv) · [Ledger JSON](runs/benchmarks/week6_ablation/ablation_results.json) · [Runner](scripts/run_week6_ablation.py)

## 6. Việc tiếp theo và điều kiện PASS

| Ưu tiên | Trách nhiệm | Việc cần làm |
|---|---|---|
| P0 | **HUMAN REQUIRED** | Chốt nguồn/path/SHA cho Cohort 12 và ảnh hưởng của chênh lệch giữa hai thư mục. Xác minh tệp thực sự đã xem cho 44 và 45, giữ HOLD cho đến khi có bằng chứng. Hoàn tất xác nhận âm tính trên đúng SHA. |
| P0 | **HUMAN REQUIRED** | Đối chiếu nguồn và timeline POS_07/POS_08. Tổ chức chấm mù 5 mục, xử lý bất đồng và ghi provenance. Phê duyệt cách loại hoặc thay VN_NEG_48 bằng nguồn đủ điều kiện, thu đủ Validation độc lập và bảo toàn Test/Held-Out. |
| P1 | **AUTO sau khi được phê duyệt** | Kiểm tra hash, decode, near-duplicate và split trên danh sách đã chốt. Đề xuất auditor lấy membership đã duyệt, xác thực SHA của nguồn dương và biên thời gian cả hai annotator, loại tệp kỹ thuật khỏi mẫu số, và chặn runner khi gate chưa PASS. |
| P1 | **AUTO sau khi được phê duyệt** | Thiết lập temp cô lập và chạy bộ test được phép theo kế hoạch. Kiểm kê riêng kết quả chưa chạy/deselected và mọi test cần môi trường thật. |
| P2 | **AUTO sau khi đủ điều kiện** | Chỉ sau khi có chứng nhận gate PASS mới áp dụng quy trình Phase 3 được duyệt. Giữ Operating Point OFFICIAL theo hồ sơ hiện hành. |

**PASS khoa học.** Đủ 5 sự kiện được hai người đối chiếu độc lập trên đúng nguồn, với khoảng thời gian hợp lệ, attest và xác thực đã ghi. Bộ âm tính Validation phân lớp rõ, decode đủ, reviewer xác nhận đúng SHA và verdict, có ít nhất **18.000 giây hợp lệ**, kèm provenance nguồn/split và danh sách loại trừ. Train, Test và Held-Out chưa phê duyệt không tham gia mẫu số.

**PASS của bản code hiện hành.** `scripts/validate_week6_gate.py` yêu cầu positive `PASSED` (5 agreed và không lỗi), negative `PASSED` (≥10 verified, đủ 13 ID hardcode và không lỗi), exposure ≥18.000 giây và provenance `VALID`. Tuy nhiên giữ VN_NEG_48 gây lỗi kỹ thuật, bỏ ID này gây lỗi thiếu ID, và nguồn mới ngoài whitelist có thể bị từ chối. Cần thay hợp đồng cohort theo danh sách được phê duyệt trước khi dùng kết quả PASS cho giai đoạn sau. Phase 3 đòi `validation_gate_status=PASSED` và `phase_3_eligible=true`. Không có thẩm định, đổi split, sửa video, thay đổi code hoặc Git trong phiên này.

## Phụ lục — Inventory âm tính 79 nguồn

<details>
<summary>Mở bảng SHA, kích thước, split và thời lượng từng nguồn</summary>

Mọi đường dẫn bên dưới lấy từ manifest. Thời lượng hiện tại dùng probe CAP/FPS, không cộng vào FAR. Status là khai báo từ manifest lịch sử, riêng 48 đã tái lập lỗi riêng trong phiên này.

| ID | Split | Đường dẫn | SHA-256 trên đĩa | Byte | Giây manifest | Giây CAP/FPS | Decode status manifest |
|---|---|---|---|---:|---:|---:|---|
| negsVideo1.858 | Held-Out | `datasets/test_videos/neg/negsVideo1.858.avi` | `54594879622ecf02e3137ea536baf1e4dcf0965a5ad695a59ece75c02717b266` | 121.503.204 | 189,12 | 189,13 | `NORMAL_EOF` |
| negsVideo2.859 | Held-Out | `datasets/test_videos/neg/negsVideo2.859.avi` | `4ba3a1bdfb199ad18191d3c306bb476b593fa07c1bdb34b6028c9008c8b2d5df` | 2.418.108 | 15,50 | 15,50 | `NORMAL_EOF` |
| negsVideo3.860 | Held-Out | `datasets/test_videos/neg/negsVideo3.860.avi` | `b550d0a45a5b7b014efb1000eb21a0f674fd9676ddf0c93d5834d7de93a5dd3f` | 2.750.202 | 16,00 | 16,00 | `NORMAL_EOF` |
| negsVideo4.861 | Held-Out | `datasets/test_videos/neg/negsVideo4.861.avi` | `69eb56d0d4ac912626780c1405850380770443aee51d49a244ad11f5ee651286` | 41.530.238 | 64,37 | 64,37 | `NORMAL_EOF` |
| negsVideo5.862 | Held-Out | `datasets/test_videos/neg/negsVideo5.862.avi` | `cd8af7c201c76c2181d13202f3321ff002e5105829808cfcfcda5f7864ed8300` | 9.440.230 | 14,63 | 14,63 | `NORMAL_EOF` |
| negsVideo6.863 | Held-Out | `datasets/test_videos/neg/negsVideo6.863.avi` | `ba0bbf7935bd7cd95e28496cb01bd92a5cc153eeaad44687f2d31d22bad5606c` | 29.264.618 | 45,68 | 45,68 | `NORMAL_EOF` |
| negsVideo7.864 | Held-Out | `datasets/test_videos/neg/negsVideo7.864.avi` | `10993dadf9a1161405df742a0ef573e0671baaf4561ad444ad04015d4bfaef89` | 11.392.390 | 18,03 | 18,03 | `NORMAL_EOF` |
| negsVideo8.865 | Held-Out | `datasets/test_videos/neg/negsVideo8.865.avi` | `53af634ba50d6a27c2e2970ba28f79d5a5fde786f6f25e7025571bed8ed36bd4` | 80.688.520 | 125,49 | 125,49 | `NORMAL_EOF` |
| negsVideo9.866 | Held-Out | `datasets/test_videos/neg/negsVideo9.866.avi` | `f73e17309b27d2252b87cf9134a1fc75f8bad4fa99db5a149839c355e599b21f` | 16.087.732 | 25,80 | 25,80 | `NORMAL_EOF` |
| negsVideo10.1072 | Held-Out | `datasets/test_videos/neg/negsVideo10.1072.avi` | `1c3481d319f2266903c83f560d69db8ea328141b24904483a8ef2c0231eea5a6` | 78.426.924 | 9,84 | 9,84 | `NORMAL_EOF` |
| negsVideo11.1073 | Held-Out | `datasets/test_videos/neg/negsVideo11.1073.avi` | `1fe5f45e9a05e6f6c01a2b7944ed29a58816a28974e9ec3f4502c186ad5e586d` | 41.951.436 | 7,20 | 7,20 | `NORMAL_EOF` |
| negsVideo12.1074 | Held-Out | `datasets/test_videos/neg/negsVideo12.1074.avi` | `a28dd64fb322f22cd31f6c352dc4cfac56b55c402b14907873ba4c22446c6286` | 43.874.304 | 26,10 | 26,11 | `NORMAL_EOF` |
| negsVideo13.1075 | Held-Out | `datasets/test_videos/neg/negsVideo13.1075.avi` | `1e7c166636c409b93a5a37c6d35d06bff5056529c42ac064a735f8bb15306cd5` | 82.618.950 | 11,08 | 11,08 | `NORMAL_EOF` |
| negsVideo14.1076 | Held-Out | `datasets/test_videos/neg/negsVideo14.1076.avi` | `5993add02f457c96d30336e1f2e03fcc0c2a0dc187f9162dfb21fa543645e674` | 13.727.848 | 1,87 | 1,87 | `NORMAL_EOF` |
| negsVideo15.1078 | Held-Out | `datasets/test_videos/neg/negsVideo15.1078.avi` | `1f19c8a13837b983170c093cb16695369cafaef0e88872d6492e5a7b0384b4d4` | 334.089.604 | 2,95 | 2,95 | `NORMAL_EOF` |
| negsVideo16.1077 | Held-Out | `datasets/test_videos/neg/negsVideo16.1077.avi` | `70ff9977d8fb961dc053009d5f8b3f16c5818245916a129300e81b573be2570b` | 23.667.448 | 10,59 | 10,59 | `NORMAL_EOF` |
| VN_NEG_01 | Train | `datasets/negative_videos/VN_NEG_01.mp4` | `2a149fd6839b87956025e11d30743f8bb324f2b6dc8b43162d59bf5e207c874a` | 1.045.063.415 | 3.874,03 | 3.874,03 | `NORMAL_EOF` |
| VN_NEG_03 | Validation | `datasets/negative_videos/VN_NEG_03.mp4` | `25fda9ea2b1ca96ca51b74fa34b6b75e67ffb06daa0fc0cb4f7eeb1f840e6b94` | 18.492.935 | 35,10 | 35,10 | `NORMAL_EOF` |
| VN_NEG_04 | Test | `datasets/negative_videos/VN_NEG_04.mp4` | `eb242b46c30484c60342201d9d1e5c2514af552fc013cd2bba9f605098b423ec` | 952.166.060 | 5.516,00 | 5.516,00 | `NORMAL_EOF` |
| VN_NEG_06 | Train | `datasets/negative_videos/VN_NEG_06.mp4` | `624ec8250d9c227580fc06ffe99ce3b21562070fe9358c47789b9fbb5028a0c1` | 39.409.336 | 104,60 | 104,77 | `NEEDS_REVIEW` |
| VN_NEG_07 | Train | `datasets/negative_videos/VN_NEG_07.mp4` | `ce46bcb59a421bcde16c34f0601ec941da23d74327284ac9d009b94275145281` | 2.872.178 | 62,76 | 62,84 | `NEEDS_REVIEW` |
| VN_NEG_08 | Train | `datasets/negative_videos/VN_NEG_08.mp4` | `4969658c119976e53674cd89e64294cd32255b8921bdcd64b186e2bd4c385648` | 43.825.050 | 205,80 | 205,92 | `NEEDS_REVIEW` |
| VN_NEG_09 | Train | `datasets/negative_videos/VN_NEG_09.mp4` | `140ab2a2b12c5c3a5d2b0b3f8b319e88f2a0eafaea86dec110f7dae45c7c589c` | 19.732.548 | 69,96 | 70,08 | `NEEDS_REVIEW` |
| VN_NEG_10 | Train | `datasets/negative_videos/VN_NEG_10.mp4` | `3ed5b015393ce74d1da992dece66ce4a4b7abcd4b77ce5d3d23264794c4eacbe` | 291.944.941 | 443,04 | 497,23 | `TRUNCATED_STREAM` |
| VN_NEG_11 | Train | `datasets/negative_videos/VN_NEG_11.mp4` | `beea573ebb7a6a856bd40d772530e9bbc5842457c4ed64695793087fed42531c` | 64.644.368 | 287,64 | 287,72 | `NEEDS_REVIEW` |
| VN_NEG_12 | Train | `datasets/negative_videos/VN_NEG_12.mp4` | `6a7dee5d035ee983aab5d811d80c5627f54785edd0e58ca006d7a327d6f6de0a` | 7.199.782 | 69,84 | 69,96 | `NEEDS_REVIEW` |
| VN_NEG_13 | Train | `datasets/negative_videos/VN_NEG_13.mp4` | `bffc8c288551137d8601b20b03af0e259262e6d53fa1072e08079074f716c25b` | 7.052.412 | 94,52 | 94,60 | `NEEDS_REVIEW` |
| VN_NEG_14 | Train | `datasets/negative_videos/VN_NEG_14.mp4` | `837cca6113345151a14c02e69aadd795ba5f2bb9bcc9c2933f25725a272ba545` | 24.999.146 | 128,32 | 128,40 | `NEEDS_REVIEW` |
| VN_NEG_15 | Train | `datasets/negative_videos/VN_NEG_15.mp4` | `b0a62d91a1b6d717ef08944ae143d4426492d52b6ef7bdb868a1a0a031a2e416` | 125.183.715 | 459,44 | 459,52 | `NEEDS_REVIEW` |
| VN_NEG_16 | Train | `datasets/negative_videos/VN_NEG_16.mp4` | `d03d94a07065ace339b25506d56a70eafadc438b717c980bdcbb164a0a9b6748` | 68.502.111 | 300,20 | 300,28 | `NEEDS_REVIEW` |
| VN_NEG_17 | Train | `datasets/negative_videos/VN_NEG_17.mp4` | `fcb18ca2944fba3ad266cee2cc06152abdf0be789573fe16a37f06e4d7a77f65` | 33.859.974 | 176,28 | 176,40 | `NEEDS_REVIEW` |
| VN_NEG_18 | Train | `datasets/negative_videos/VN_NEG_18.mp4` | `8754096e851891f40e6cbc8c6233818f440be8d9c9dd07606d1506da092981ee` | 23.461.770 | 124,28 | 124,40 | `NEEDS_REVIEW` |
| VN_NEG_19 | Train | `datasets/negative_videos/VN_NEG_19.mp4` | `4ea7a95b4f1d0b2560c4c6383b547394975c2aa392ee3f770cb0be3d31961b5a` | 8.120.356 | 74,68 | 74,80 | `NEEDS_REVIEW` |
| VN_NEG_20 | Train | `datasets/negative_videos/VN_NEG_20.mp4` | `39f72bdf2a04b64aa9a418cfc01572fe659ec44566268b5c97ebcf57920946b6` | 656.570.250 | 928,77 | 928,87 | `NEEDS_REVIEW` |
| VN_NEG_21 | Train | `datasets/negative_videos/VN_NEG_21.mp4` | `3255ecb137bcf31295a12829db28616b1b1968e0d0f2edd031c0b2e85a93a72f` | 222.708.458 | 999,83 | 999,97 | `NEEDS_REVIEW` |
| VN_NEG_22 | Train | `datasets/negative_videos/VN_NEG_22.mp4` | `18d2d6d7149721194d271284559f3af859551a95ef1582475a4fcc341820d814` | 21.460.723 | 247,88 | 247,98 | `NEEDS_REVIEW` |
| VN_NEG_23 | Train | `datasets/negative_videos/VN_NEG_23.mp4` | `bf64e530af6b3660a48b2dadaed1daa6d3916f198f3fc47cdc650cf957be2f23` | 38.795.087 | 138,40 | 138,52 | `NEEDS_REVIEW` |
| VN_NEG_24 | Train | `datasets/negative_videos/VN_NEG_24.mp4` | `d6e0b3d8661b9a8e6293798a0f8b8de767174549caf6ef582bb66b3d9f5adbc9` | 68.485.435 | 259,80 | 259,88 | `NEEDS_REVIEW` |
| VN_NEG_25 | Train | `datasets/negative_videos/VN_NEG_25.mp4` | `b5c7f7deca007718b327045e189ad5de0c43a3256a8e33cbd864f52435a6b8fe` | 102.611.401 | 413,10 | 413,20 | `NEEDS_REVIEW` |
| VN_NEG_26 | Train | `datasets/negative_videos/VN_NEG_26.mp4` | `2052a0b8d37cb73c6941ab0eb8b52f0b75d26de99aa59c74b9caa686b8503525` | 38.374.571 | 181,04 | 181,12 | `NEEDS_REVIEW` |
| VN_NEG_27 | Train | `datasets/negative_videos/VN_NEG_27.mp4` | `2cdac58ec5d0ff56d0ca7ee339ba8712fb476cc384c19e38569eeff853c2dac5` | 16.234.254 | 59,68 | 59,80 | `NEEDS_REVIEW` |
| VN_NEG_28 | Train | `datasets/negative_videos/VN_NEG_28.mp4` | `db494e51f8900c965364a297142bc1745413b71319d16916af020e1c5a02d448` | 32.221.854 | 76,68 | 76,76 | `NEEDS_REVIEW` |
| VN_NEG_29 | Train | `datasets/negative_videos/VN_NEG_29.mp4` | `02594a376735377d85b62b4630ee50e4bab0332a76f02dfc25d1a6693c9cc4da` | 62.497.324 | 232,24 | 232,32 | `NEEDS_REVIEW` |
| VN_NEG_30 | Train | `datasets/negative_videos/VN_NEG_30.mp4` | `6bd343e24e0a948011b0058ac6f46b281e677268429d27f7ca8f159024da7bff` | 37.979.206 | 84,68 | 84,78 | `NEEDS_REVIEW` |
| VN_NEG_31 | Train | `datasets/negative_videos/VN_NEG_31.mp4` | `b4b766383b57e8eff74b1479005650345d21978bd511d293d6cd5b134fce42b4` | 617.541.250 | 837,44 | 837,52 | `NEEDS_REVIEW` |
| VN_NEG_32 | Train | `datasets/negative_videos/VN_NEG_32.mp4` | `2828f46f4aca2600082509da8240e407d215f0585fe440833dc84ace831b9f1a` | 35.465.567 | 73,80 | 73,88 | `NEEDS_REVIEW` |
| VN_NEG_33 | Train | `datasets/negative_videos/VN_NEG_33.mp4` | `1a735ce99aebaba1a43bfcf13bcdce6565a1f8f5f9d473d52d1c30aadebf33af` | 32.326.236 | 89,73 | 89,83 | `NEEDS_REVIEW` |
| VN_NEG_34 | Train | `datasets/negative_videos/VN_NEG_34.mp4` | `21c67fe7388f1092ac95683dc37c37ab5eded6bf2f6a337136027f3d287351c8` | 21.971.216 | 64,76 | 64,84 | `NEEDS_REVIEW` |
| VN_NEG_35 | Train | `datasets/negative_videos/VN_NEG_35.mp4` | `6b9827179674cc46d3b07305d8b84c7d69e5efd5a0714d507693592d243cfc4f` | 55.176.341 | 113,01 | 113,15 | `NEEDS_REVIEW` |
| VN_NEG_36 | Train | `datasets/negative_videos/VN_NEG_36.mp4` | `d4ea581aeb97aad33c5d25b38373a09c49d220b71323ba7bcb795ee17cae0013` | 97.949.277 | 196,68 | 196,80 | `NEEDS_REVIEW` |
| VN_NEG_37 | Train | `datasets/negative_videos/VN_NEG_37.mp4` | `d94d87467334a576b07dfbefffeeaf7db13ef76cd4a894f01d82849a99fc7e35` | 11.883.469 | 61,60 | 61,72 | `NEEDS_REVIEW` |
| VN_NEG_38 | Train | `datasets/negative_videos/VN_NEG_38.mp4` | `01b4b563e0e50f23cb999dc7dfa587dabbd86f887b8d7159dcce49abd4eb2644` | 19.087.780 | 62,80 | 62,88 | `NEEDS_REVIEW` |
| VN_NEG_39 | Train | `datasets/negative_videos/VN_NEG_39.mp4` | `54c1f5bba394eeff6a54da50d60bc1c34c2ca4783f00134c96ac43d4a334fedb` | 10.693.982 | 125,24 | 125,32 | `NEEDS_REVIEW` |
| VN_NEG_40 | Train | `datasets/negative_videos/VN_NEG_40.mp4` | `955182cd25ac0ec1601d1e2a65516301d8673c0162b6702eaa8ab118e74a3e98` | 34.317.534 | 104,17 | 104,29 | `NEEDS_REVIEW` |
| VN_NEG_41 | Train | `datasets/negative_videos/VN_NEG_41.mp4` | `17f71af8bb495a586fa530ac92638d74e825242881da412a8a6602fe2ccb3618` | 100.227.019 | 578,92 | 579,00 | `NEEDS_REVIEW` |
| VN_NEG_42 | Validation | `datasets/negative_videos/VN_NEG_42.mp4` | `0ee3d9e16ed5eaedbdbc47afb5f2f3d954e1c154a31ee8f96ffd7c5995655bb6` | 72.738.585 | 321,52 | 321,64 | `NEEDS_REVIEW` |
| VN_NEG_43 | Validation | `datasets/negative_videos/VN_NEG_43.mp4` | `b2eb931d53b51f412a7eb40714d193715399fe486fc4343c6dc3603265607ad4` | 9.560.179 | 48,70 | 48,80 | `NEEDS_REVIEW` |
| VN_NEG_44 | Validation | `datasets/negative_videos/VN_NEG_44.mp4` | `f258e18b51540801e26ac2e8053aa92a34db8c8daf66ae16f965db83d53bcc4e` | 115.469.312 | 322,00 | 322,12 | `NEEDS_REVIEW` |
| VN_NEG_45 | Validation | `datasets/negative_videos/VN_NEG_45.mp4` | `0e6a343c81cea59e54551cee61d30df97d921b9e9c98cf674db91fea57649c28` | 45.808.826 | 187,80 | 187,92 | `NEEDS_REVIEW` |
| VN_NEG_46 | Validation | `datasets/negative_videos/VN_NEG_46.mp4` | `346db12914a5f2d51b8681bd33fb494f6f54e84543f071ac281e674d91f65b22` | 212.990.089 | 432,36 | 432,48 | `NEEDS_REVIEW` |
| VN_NEG_47 | Validation | `datasets/negative_videos/VN_NEG_47.mp4` | `3b6f4e6cda8b6662072408828e020dc9818f76f394a613e5f810b54f120e9bad` | 438.220.610 | 3.286,77 | 3.286,97 | `NEEDS_REVIEW` |
| VN_NEG_48 | Validation | `datasets/negative_videos/VN_NEG_48.mp4` | `d1d098b094d507acf1247a25af855d8ee2cd518cb27363f282b774de31354942` | 48.545.679 | 84,43 | 281,50 | `TRUNCATED_STREAM` |
| VN_NEG_49 | Validation | `datasets/negative_videos/VN_NEG_49.mp4` | `e0a2599f06c7a9774a1ff391b38828e09d36464d58fe8131eb35a27cfaf75b74` | 18.447.363 | 52,96 | 53,04 | `NEEDS_REVIEW` |
| VN_NEG_50 | Validation | `datasets/negative_videos/VN_NEG_50.mp4` | `712ab0b474690b047bca2bfc83c30d405f76374dd0add83259ec45145bc9f361` | 21.542.566 | 132,20 | 132,32 | `NEEDS_REVIEW` |
| VN_NEG_51 | Validation | `datasets/negative_videos/VN_NEG_51.mp4` | `90c0a880490c9c7219c366355ef46603c219db3c8479d070975d5029d8297339` | 11.846.562 | 67,48 | 67,60 | `NEEDS_REVIEW` |
| VN_NEG_52 | Validation | `datasets/negative_videos/VN_NEG_52.mp4` | `273294e4a2c3e2c8ec5902b4c5848e45b7b2a74d3f0079516ac3b68ca44fc160` | 17.710.352 | 84,92 | 85,04 | `NEEDS_REVIEW` |
| VN_NEG_53 | Validation | `datasets/negative_videos/VN_NEG_53.mp4` | `2c1a0dababe5a006d657d40b28ddc526f0d8e21da28027f4fd944594241ffadb` | 15.985.721 | 75,08 | 75,20 | `NEEDS_REVIEW` |
| VN_NEG_54 | Test | `datasets/negative_videos/VN_NEG_54.mp4` | `122dc64a79a9c4d9c806ee9bd5afe85354d0506fe9cc600de5c22863e06fc4a4` | 38.720.567 | 117,56 | 117,64 | `NEEDS_REVIEW` |
| VN_NEG_55 | Test | `datasets/negative_videos/VN_NEG_55.mp4` | `60411030fcea9f58fb9cdec828d705eeac7cdabebf5ca785289a0a691d8a8642` | 56.158.903 | 189,00 | 189,08 | `NEEDS_REVIEW` |
| VN_NEG_56 | Test | `datasets/negative_videos/VN_NEG_56.mp4` | `e9255e00a982d47287f103b306b46ed300ec75c36df45494a4c22566bc8f836c` | 34.970.290 | 107,04 | 107,12 | `NEEDS_REVIEW` |
| VN_NEG_57 | Test | `datasets/negative_videos/VN_NEG_57.mp4` | `5d1ccd753c9679a4b90ed16ef73ce372d4e5c2fbc04cc527adb457467489f895` | 42.916.283 | 100,08 | 100,20 | `NEEDS_REVIEW` |
| VN_NEG_58 | Test | `datasets/negative_videos/VN_NEG_58.mp4` | `28923fbb7ed9a7102bd02f654061eb073599d687fa596803508c8eb9e3ff4273` | 188.710.982 | 249,70 | 249,77 | `NEEDS_REVIEW` |
| VN_NEG_59 | Test | `datasets/negative_videos/VN_NEG_59.mp4` | `e8e2c535d49164f6231c3d6c919f339d3c5fc92cbfea04d62d83eaf1c3564a81` | 177.752.964 | 267,27 | 267,35 | `NEEDS_REVIEW` |
| VN_NEG_60 | Test | `datasets/negative_videos/VN_NEG_60.mp4` | `c59d5d40880f56d98f7fb56bae047cb992b8c502dc2570aa9189ef2e1e483842` | 23.842.841 | 150,16 | 150,36 | `NEEDS_REVIEW` |
| VN_NEG_61 | Test | `datasets/negative_videos/VN_NEG_61.mp4` | `80b494bb648f9fbcfb6c0742da7d0f6f265848a7a1d8e90268e5536b6f079b13` | 8.048.519 | 164,40 | 164,50 | `NEEDS_REVIEW` |
| VN_NEG_62 | Test | `datasets/negative_videos/VN_NEG_62.mp4` | `5c8b99f6b17bd0a24f11fa9b0275fe8f9bf10e9dcff0d161ce890559fe7e4da2` | 9.793.355 | 74,80 | 74,92 | `NEEDS_REVIEW` |
| VN_NEG_63 | Test | `datasets/negative_videos/VN_NEG_63.mp4` | `10acf139ef0e18386cb6a006722b2739f270a297461dbc21301b11dab7e547da` | 46.302.517 | 216,16 | 216,28 | `NEEDS_REVIEW` |
| VN_NEG_64 | Test | `datasets/negative_videos/VN_NEG_64.mp4` | `c37b81144c37d81e94653d469d8819f46b83ed714224c714a394f51ea714afad` | 7.318.051 | 126,08 | 126,16 | `NEEDS_REVIEW` |
| VN_NEG_65 | Test | `datasets/negative_videos/VN_NEG_65.mp4` | `4df50454e18b129f85ec83cdcd1f43941f6e3760fb3dee55a14996a4880f9541` | 125.421.483 | 272,68 | 272,80 | `NEEDS_REVIEW` |

</details>
