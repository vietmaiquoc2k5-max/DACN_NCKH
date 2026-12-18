# FireWatch · Scientific Recovery V9

Nhánh week6/technical-closure-20261208 · source 96ee19434da344484dea632539fc2ad38b1be549. Remote đã được xác minh cùng SHA. Scientific Gate **BLOCKED**, **phase_3_eligible=false**, 0/5 positive, 0/13 negative. Thiếu đúng **18.000 giây** exposure. FAR chưa xác định.

## Remediation đã chạy

- Kiểm lại 24.074 ảnh và nhãn. Cây author-linked Kaggle khớp toàn bộ byte, tên và split hiện tại. Arc tải lịch sử không còn ở vị trí ghi nhận. Nguyên nhân xuất hiện 2.547 nhóm trùng Train–Val vẫn NOT_ESTABLISHED.
- Dry-run giữ nguyên source và Test, tạo manifest ứng viên Train 17.221, Val 2.153, Test 2.153. Không còn giao nhau exact/pixel trong manifest. 512 nhóm pHash vẫn cắt qua split ứng viên. 427 ảnh có nhãn vượt biên theo kiểm tra chặt; 253 vượt hơn một pixel. Materializer đã kiểm bằng fixture. Cần duyệt cách xử lý nhãn, nguồn và A02 trước build đầy đủ. Kế hoạch đã được tái tạo cùng hash trên source cuối.
- Đối soát toàn bộ 5.312 replay entries. 501 entry khớp byte held-out; preview giữ 467 theo ceil(1.868/4), seed 42. Đây là danh sách thử nghiệm từ input địa phương chưa được duyệt. Không suy ra Strategy C từng dùng input này.
- VN_POS_51 còn thiếu provenance nguồn vật lý. Bốn AVI positive đạt NORMAL_EOF và khớp byte review. Năm SUBMITTED khớp owner audit, revision, frame và native PTS. POS_08 FIRE lịch sử, SMOKE head hiện hành. Quyền sử dụng, cách ly Val và quyết định source chuẩn chưa được duyệt. Không chuyển interval AVI sang MP4.
- M0 YOLOv8n seed 42, Strategy C và SQLite khớp hash. Xác minh 44 sessions, 38 heads, 32 SUBMITTED, 227 audit rows, 64 revisions M0. Historical training commit và dataset pin chưa phục hồi.
- Intake mới chạy fixture đến PENDING_SOURCE_APPROVAL và 0 giây official. Không có nguồn thật mới được thu. Strict EOF hiện có giới hạn kỹ thuật 1.197,36 giây. VN_NEG_48 vẫn DECODE_ERROR; bốn nguồn khác vẫn NEEDS_REVIEW. A/B đủ điều kiện 0; 10 bất đồng chờ người có thẩm quyền. Production trust chưa được cấp.
- Adapter cũ tạo lại 15 hồ sơ candidate, tất cả vẫn bị loại khỏi exposure. Official Gate chạy mới, process exit 0 và verdict BLOCKED. Không có thay đổi official manifest, split, annotation, checkpoint hoặc Gate policy.

## Chất lượng và bàn giao

- Targeted final **98 passed in 35.27s**, exit 0. Trust fixture native **29 passed, 1 skipped in 10.06s**, exit 0. Full native **5 failed, 1246 passed, 9 skipped, 1 warning, 83 subtests passed in 322.67s (0:05:22)**, exit 1. Lưu cả lỗi thiết lập sandbox và lỗi còn lại.
- Xác nhận V8 có lỗi chuyển ASCII ở ba dòng, tái hiện nguyên nhân và cung cấp erratum riêng với SHA của bản gốc.
- Chưa có luồng amendment chuyên biệt cho POS_08, tích hợp Studio tự nhận nguồn mới hoặc guard huấn luyện mới ở legacy entry point. Những phần này còn phụ thuộc phê duyệt khoa học và thiết kế quyền vận hành.
- Xem PROJECT_OWNER_APPROVAL_CHECKLIST.md để duyệt theo từng việc. A16 đã được phê duyệt cho gói bằng chứng. A01–A15 vẫn là các quyết định khoa học và vận hành riêng.

## Kiểm tra xuất bản
Validator được chạy lại bằng năm đầu vào chính thức có cùng SHA-256. Process exit 0, BLOCKED, phase_3_eligible=false, 0/5 positive và 0/13 negative, thiếu 18.000 giây. Trạng thái build DRY_RUN, thư mục dataset ứng viên chưa tạo. Dataset, Test, SQLite, checkpoint và manifest chính thức đối chiếu khớp. Ba manifest công bố là metadata rút gọn, có hash riêng và giữ toàn bộ số hàng; không dùng thay input đã pin của materializer.
