# Đính chính V8_EXECUTIVE_REPORT.md, dòng 15–19

Bản gốc SHA-256: 90df773118dc37281f5ad2612614c4eceb0d580ee7d551ad78c343da784f4b5c. Phần dưới được dựng lại theo PUBLICATION_VERIFICATION_RECEIPT.json, PUBLICATION_GATE_RECEIPT.json và FULL_REGRESSION_REPORT.md của V8.

## Đối soát trước xuất bản

Đối chiếu inventory bằng thống kê độc lập cho cùng 2.547 nhóm SHA Train–Val và cùng số nhóm pixel. Tính lại SHA-256 của hai database, hai checkpoint và tám nguồn positive; tất cả khớp V8 trước xuất bản.

Gate chạy lại với năm input có SHA khớp V8. Process exit 0, verdict khoa học BLOCKED, phase_3_eligible=false, 0/5 positive, 0/13 negative và còn thiếu đúng 18.000 giây. Kết quả test V8 được đối chiếu theo SHA source. Full regression còn năm lỗi Windows WinError 1314. Gói xuất bản chỉ chứa báo cáo, source và test liên quan.
