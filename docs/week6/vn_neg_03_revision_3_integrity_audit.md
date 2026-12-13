# Tuần 6 — Đối soát toàn vẹn Revision 3 của VN_NEG_03

**VERIFIED trên database đã kiểm tra.** `VN_NEG_03` vẫn ở `DRAFT`, Revision 3 và là head của slot `annotator_01`. SHA-256 theo định dạng audit khớp với lần lưu Revision 3 trước commit bản sửa. Cấu hình của tiến trình Studio đang chạy **NOT VERIFIED**.

## Baseline và bản ghi

| Hạng mục | Bằng chứng |
| --- | --- |
| Nhánh | `week6/technical-closure-20261208` |
| HEAD khi thực hiện audit | `e9fc8233c10ed1ac2d25efbf3d31ad9661692928` |
| Commit bản sửa | `070ec028d3df117430b82b1e6bd6a73777a47378` · `2026-12-13 13:37:15 +07:00` |
| SQLite đã kiểm tra | `D:\week4_private_human_review\ground_truth_studio.sqlite3`, đường dẫn mặc định từ cấu hình repo. |
| Video ID | `VN_NEG_03` |
| Review ID | `f84b1fa1-23f5-4ea3-a6b8-f5235544dd31` |
| Owner và slot | Tài khoản đã đăng ký `reviewer01`, role và slot cùng là `annotator_01`. |
| Review head | Cùng ID với bản ghi trên. Truy vấn video trả đúng một hàng review. |
| Revision và status | `3`, `DRAFT` |
| Payload đã lưu | `VERIFIED_NEGATIVE`, evidence reference khớp `FULL_VIDEO_REVIEW_VN_NEG_03`, có ghi chú, 0 events và 0 uncertain intervals. |
| SHA-256 của JSON lưu trong SQLite | `ad0b3fbb124cb7692a3cea91d463e1ac897d5f2577d58a6e26645eb9b88c049c` |
| SHA-256 theo định dạng audit | `8a849b46103638c1f045aaeaf5510a641d5df5c06cb2720b01ef12504d61afe0` |

Hai hash payload dùng hai cách biểu diễn. Hash thứ nhất đọc chuỗi JSON của cột `payload` ở UTF-8. Hash audit giải mã JSON rồi mã hóa lại bằng `json.dumps(payload, sort_keys=True)` theo cách repository tạo hash. [Cấu hình private directory](../../ground_truth_studio/config.py#L24) · [Cách lưu audit hash](../../ground_truth_studio/review_repository.py#L228)

## Audit trail

Các action dưới đây cùng ngày `2026-12-13` (+07:00) và đều khớp owner của review. Cả ba `SAVE_DRAFT` ghi cùng SHA-256 theo định dạng audit ở trên. Không có `SUBMIT_REVIEW` hoặc action khởi tạo lượt A/B cho review ID này.

| Thời điểm (+07:00) | Action | Revision |
| --- | --- | --- |
| `12:50:00.287239` | `START_DRAFT` | — |
| `13:06:59.603121` | `SAVE_DRAFT` | `1` |
| `13:11:10.348653` | `SAVE_DRAFT` | `2` |
| `13:12:34.376749` | `SAVE_DRAFT` | `3` |

## Bằng chứng chỉ đọc

- File được giữ bằng Windows handle `FileAccess.Read` và `FileShare.Read` để chặn ghi đồng thời. WAL, SHM và rollback journal đều vắng mặt trước và sau truy vấn.
- SQLite dùng `mode=ro&immutable=1`, xác nhận `query_only=1` và chỉ cho phép `SELECT`/`READ` qua authorizer. `total_changes=0`, truy vấn thoát với mã `0`.
- SHA-256 toàn file trước và sau đều là `db630516fe024194e399aae80d5e4aebc6de0916935c7498f3d86757e7719db7`. Last-write timestamp giữ nguyên ở `2026-12-13T06:59:41.0953928Z`.
- Audit không chạy UI, không khởi tạo repository và không xuất nội dung ghi chú hay JSON payload đầy đủ.

## Đánh giá resume

Fixture sau bản sửa xác nhận mở và resume một draft giữ nguyên revision, payload và hash. Trên database thật, hash hiện tại khớp lần lưu Revision 3 trước bản sửa. Diff bản sửa chỉ thay đường mở draft hiện có và khởi tạo session state. [Báo cáo test sau sửa](studio_post_fix_evidence_audit.md) · [Đường resume](../../ground_truth_studio/app.py#L128)

Trước khi resume, xác nhận tiến trình Studio chạy mã có commit `070ec028` và trỏ tới database trong bảng. Đăng nhập bằng `reviewer01`, vào **Negative Review → VN_NEG_03 → Mở / tiếp tục phiên review**, rồi kiểm tra màn hình hiển thị `DRAFT · Revision 3`. Nút **Mở lượt độc lập trắng A/B** là thao tác riêng có thể tạo lượt mới.
