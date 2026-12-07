# Thu hồi hiện vật FireWatch ngày 07/12/2026

Base closure `700e564c737dfede65606960620106450c213d88`. Đối chiếu với `main@a829ced69072afc1dc66171016bc53e725fa9771` và `audit/week6-human-review-20261206@e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d`. Main kế thừa closure và có 9 commit bổ sung.

## Kiểm kê và phạm vi công bố

| Nguồn | Tệp vật lý | Byte |
|---|---:|---:|
| DACN_NCKH | 134.846 | 34.532.836.052 |
| DACN_NCKH_week8_closure | 35.877 | 2.206.448.985 |
| DACN_NCKH_week8_final | 36.129 | 2.251.018.593 |
| DACN_NCKH_week8_rc | 35.639 | 2.147.888.478 |
| datasets/DFire_official_raw | 12 | 1.172.997 |
| Tham chiếu metadata khác thuộc datasets | 2 | 293.211 |
| week4_private_human_review | 12.734 | 27.214.432 |
| single_reviewer_hotfix | 4 | 19.472 |
| FIREWATCH_PRIVATE_ARCHIVE | 19 | 107.035.172 |

Số đếm gồm bản sao vật lý ở các checkout, sau khi loại dependency, cache, profile và cây test tạm. Có 388 dòng được tính SHA-256 và 228 bản sao trùng hash, tương ứng 196.274.502 B. Có 12 dòng mang nhãn `DUPLICATE` sau khi ưu tiên nhãn đã tồn tại trên GitHub. Kiểm kê review riêng dựa vào metadata.

Inventory chi tiết ở `DACN_NCKH/.tools/artifact-recovery-20261207/ARTIFACT_RECOVERY_INVENTORY.local.csv`, SHA-256 `8d1e7d1159478ae1e1e5ea75be20c90346824b5bf2eb123955cd00e74480a5c5`. [Manifest Git](ARTIFACT_RECOVERY_MANIFEST.csv) có 41 mục trọng yếu, với hash nguồn, hash đích và biến đổi nếu có. `IN_RECOVERY_TREE` xác nhận hiện vật có trong cùng cây Git với manifest. Thuộc tính Git trong `recovered/` giữ nguyên byte của JSON, JSONL và CSV khi checkout trên các hệ điều hành.

## Tác động khoa học

| Mục tiêu | Bằng chứng kiểm chứng hoặc khôi phục | Kết luận |
|---|---|---|
| MT1 | D-Fire khớp theo basename với danh sách tác giả 17.221 train và 4.306 test, không giao nhau. Mirror có 14.122 train, 3.099 val và 4.306 test. VN có 3.121 dòng trên 143 ID video, 0 ID xuất hiện ở hai split, 1.361 cờ đã review. | `PARTIAL`. Digest OneDrive trực tiếp, quyền footage VN và kiểm chéo 10% chưa được xác minh. |
| MT2 | Năm lượt đo thuộc hai detector đã truy được trên GitHub. | `PARTIAL`. Chưa tìm thấy lượt thực thi YOLOv8s, YOLO11s, RT-DETR đủ bằng chứng trong phạm vi kiểm kê. |
| MT3 | Đã đối chiếu raw exposure, gate và OP lịch sử. Gate ghi 0/5 sự kiện dương tính đồng thuận, 0/13 video âm tính được xác nhận và 0 giờ admissible. | `BLOCKED`, `phase_3_eligible=false`, OP `PROVISIONAL`. FAR chính thức chưa xác định. |
| MT4 | Hai biên nhận và hai bảng theo epoch thuộc đợt CPU `execution_20261116`. Freeze seed 42: 30/30 epoch, hash best/last khớp. Full fine-tune seed 42: 10/30, snapshot `RUNNING`, last khớp receipt, best chưa có quyết định chọn. M0 khớp checkpoint YOLOv8n seed 42 đã track. | `PARTIAL`. Đợt CPU có 0 mẫu test đủ điều kiện. Pilot GPU là đợt riêng. Các checkpoint GPU handoff và Strategy C đúng SHA chưa tìm được. |
| MT5 | 12/12 hash khớp ledger closure. Bổ sung bản nguyên byte của hai receipt benchmark, receipt soak và 238 mẫu telemetry. Hai log hồi quy lịch sử được chuyển mã và che đường dẫn gốc, giữ kết quả. | `PARTIAL`. Soak 7.200,384 giây và 781 test đạt áp dụng cho runtime lịch sử `cd404ea4`. Kết quả bàn giao 789 và 61 test đạt đã có tại closure. Docker và video demo còn mở. |

[Tổng hợp truy nguyên](recovered/scientific_provenance_summary.json) · [Cache đánh giá detector](../../../docs/benchmark_eval_cache.json) · [Soak](recovered/mt5/soak_7200.json) · [Hồi quy bàn giao](HANDOVER_REGRESSION.json) · [Giấy phép D-Fire](https://github.com/gaia-solutions-on-demand/DFireDataset/blob/master/LICENSE)

## Kho nội bộ và phần giữ lại

ZIP ONNX có 10.548.205 B và SHA-256 `ccfd2c3f19d9c1ff70554406578dda09785904ac51e231500594f2ece664fa25`. Cả 5 mục ZIP khớp kích thước, SHA-256 và CRC. Các tên mục nằm dưới thư mục gốc hợp lệ, đã kiểm path traversal và symlink. Binary ONNX 416 có 12.157.476 B và SHA-256 `4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18` ở cả ZIP và thư mục. Phạm vi `INTERNAL_PROJECT_MEMBERS_ONLY`. Sau khi được cấp đúng binary, chạy `python scripts/export_verified_onnx.py --verify-only <file>` trên máy nhận. Xác minh máy nhận và chuyển Drive còn chờ.

Kho V6 và restore-test đối chiếu khớp 6/6 mục, gồm DB, log vận hành và video đầu vào. Phạm vi chia sẻ còn `PENDING_HUMAN_APPROVAL`. Việc kiểm kho dùng đọc và băm theo luồng. Video demo 180–300 giây chưa tìm thấy trong các nguồn đã rà. Raw run `run_20261129_cbb0ad36` chưa tìm thấy. Nhánh audit công khai mang run ID khác. Telegram `DEFERRED_BY_USER`. [Biên nhận phân phối ONNX](ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json) · [Storage manifest](APPROVED_STORAGE_MANIFEST.csv) · [Nhánh audit](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/tree/e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d/runs/week6_human_review_audit_20261206_ebf22804)

Inventory có 195.047 mục `HOLD_PRIVATE`, 18 mục `HOLD_LICENSE` và 57 mục trên 50 MiB cần quyết định lưu trữ, gồm các mục đang giữ theo quyền. Gói recovery dùng Git thông thường cho các biên nhận nhỏ. [Giới hạn GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
