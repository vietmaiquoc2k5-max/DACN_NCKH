# Toàn vẹn D-Fire sau xuất nhãn

**PASS trong phạm vi 271 ca thuộc luồng kiểm định này.** Đã kiểm SHA-256 của 542 file nguồn (271 ảnh, 271 nhãn), khớp manifest trước và sau khi xuất. 149 tệp nhãn dẫn xuất đọc lại khớp payload đã xác nhận, class `0/1`, số lượng bbox và geometry hợp lệ. Tệp Test trong lớp nhãn dẫn xuất là 0. Không đóng gói ảnh gốc, video, database hoặc checkpoint vào bằng chứng.

| Bằng chứng | Phạm vi |
| --- | --- |
| `DATASET_EXPORT_RECEIPT.json` và `GEOMETRY149_REVIEW_LEDGER.csv` | Hash source/export, revision, quyết định, số bbox, class và kết quả hình học |
| `ROUNDING95_PRESERVATION.csv` | 95/95 hash nhãn và revision đã duyệt khớp receipt lịch sử, không xuất lại nhóm làm tròn |
| `TEST27_LOCK_RECEIPT.csv` và `TEST27_POLICY_DECISION.md` | 27/27 cặp hash gốc khớp, không có revision hoặc nhãn xuất Test, quyết định PA1 |
| `SQLITE_BACKUP_RECEIPT.json` | Snapshot SQLite toàn vẹn. Hash DB gốc giữ nguyên trong backup và export |

Lớp nhãn dẫn xuất được lưu ngoài cây `datasets/dfire`. Manifest ứng viên, tập Test và các nguồn gốc giữ nguyên. Materialization toàn bộ `dfire_clean_v1` và huấn luyện là `NOT_RUN`. PA1 và Geometry149 đã có bằng chứng. Nghiệm thu dataset sạch vẫn cần manifest được chủ dự án phê duyệt, đối soát lineage nguồn/nhóm trùng còn mở và preflight dataloader trên phiên bản materialize riêng trước khi cân nhắc training permit.
