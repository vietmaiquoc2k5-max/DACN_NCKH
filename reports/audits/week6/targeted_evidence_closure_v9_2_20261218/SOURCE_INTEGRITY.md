# Kiểm tra nguồn V9.1

Năm tệp được kiểm trước khi sửa V9.2. SHA của working copy khớp TEST_RECEIPT.json và trường source_sha256. Byte của Git index (đọc :path) khớp publication blob tại 6be02cc69cdd96e7e27d06b229049caa041a82b1 và trường publication_source_sha256. Với cả năm tệp, chỉ cần CRLF → LF là byte khớp hoàn toàn. Số CRLF và bốn fingerprint của từng tệp nằm trong BASELINE_SOURCE_INTEGRITY.json.

Khi kiểm tra từ Git blob hoặc git archive, dùng publication_source_sha256. Khi đối soát lượt kiểm thử ghi trên working tree, dùng source_sha256 và so lại sau chuẩn hóa. Không ghi đè manifest lịch sử. Regression V9.2 là lượt riêng trên source mới.
