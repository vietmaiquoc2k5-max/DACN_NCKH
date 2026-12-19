# Geometry149 — chốt quyết định đã lưu

Nguồn là snapshot riêng của `dfire_bbox_review.sqlite3`, sao lưu bằng SQLite online backup từ kết nối `mode=ro` và `query_only`. `PRAGMA integrity_check` trả `ok`. Hash file review đang dùng giữ nguyên trước và sau backup và sau lúc xuất. File SQLite nằm ở `D:\DACN_NCKH\.tools\geometry149_final_private_20261219\dfire_bbox_review.sqlite3`, ngoài Git và ZIP. Xem `SQLITE_BACKUP_RECEIPT.json`.

| Nhóm | CONFIRM | REJECT | UNCERTAIN | Draft hoặc chưa làm | Revision hiện có |
| --- | ---: | ---: | ---: | ---: | ---: |
| Geometry Train | 149 | 0 | 0 | 0 | 149 |
| Rounding Train/Validation | 95 | 0 | 0 | 0 | 182 |
| Test khóa theo PA1 | 0 | 0 | 0 | 27 chỉ đọc | 0 |

149 ca Geometry đều là revision 1, có attestation và ghi lý do. Snapshot có một tài khoản review, xác minh vai trò `annotator_02` từ catalog tài khoản bằng truy vấn chỉ đọc, dùng bí danh `bbox_reviewer_01` trong evidence. `REVISION_HASH_LEDGER.csv` có 331 revision, timestamp và SHA-256 payload. Ghi chú, thông tin xác thực và database không nằm trong gói chia sẻ.

Nguồn Geometry có 585 bbox, 196 bbox vượt biên. Payload đã xác nhận có 585 bbox, gồm 399 FIRE (`1`) và 186 SMOKE (`0`), 0 bbox vượt biên và 0 ảnh đổi histogram lớp. Có 148 ảnh khớp đa tập tọa độ của đề xuất clipping đã pin. Một ảnh, `train/images/AoF04861.jpg`, có tọa độ khác clipping, vẫn giữ 6 bbox và cùng histogram lớp. Con số một ảnh mô tả khác biệt payload và đề xuất. Schema SQLite không ghi thao tác vẽ cụ thể của reviewer.

Đã xuất 149 tệp YOLO trong `derived_yolo_labels/train/labels/` từ payload CONFIRM, dùng serializer của Studio và đọc lại từng box để kiểm tra giữ tọa độ. `GEOMETRY149_REVIEW_LEDGER.csv` liên kết từng quyết định, pin ảnh/nhãn gốc và hash nhãn xuất. Đây là lớp nhãn dẫn xuất cho các ảnh đã được reviewer chấp nhận.

95 nhãn làm tròn giữ đủ revision hiện hành và hash nhãn tuần tự hóa so với receipt trước, gồm 53 head duyệt lô. Snapshot chứa đủ 182 revision làm tròn như mốc cũ. Bản sao lịch sử chứa 182 payload chưa được dùng để đối chiếu từng byte, nên bằng chứng bảo toàn dựa trên số revision, head, hash nhãn hiện hành và pin nguồn. Không phát sinh revision mới trong kho review từ tác vụ này.
