# Lưu trữ và khôi phục sáu hiện vật ưu tiên

**PENDING_HUMAN_APPROVAL.** V6 có biên nhận restore kỹ thuật local bên dưới. Chủ dữ liệu chưa duyệt kho đích dài hạn. Sáu tệp hiện có trong RC và GitHub main/RC; hai bản Git/checkout không phải archive hạn chế. Không dùng Git public làm nơi khôi phục mặc định.

1. Chủ dữ liệu chọn kho có kiểm soát truy cập theo nhóm và log, mã hóa khi lưu/truyền, versioning hoặc retention lock, backup độc lập, người quản lý và ngày hết hạn. Chỉ cấp reviewer được phép. Không gửi qua tệp đính kèm, chat hoặc dịch vụ chia sẻ công khai.
2. Archiver đúng quyền lưu từng object theo alias trong [manifest](APPROVED_STORAGE_MANIFEST.csv), giữ bytes gốc và path tương đối. Ghi object ID/version, SHA-256, size, phân quyền, người chép và thời gian. Với SQLite, giữ đúng DB snapshot đã băm. Nếu xuất DB live mới thì dùng SQLite backup nhất quán và đăng ký thành artifact khác.
3. Người xác minh độc lập lấy bản sao từ kho đã duyệt vào vùng riêng. Dùng `Get-FileHash -Algorithm SHA256 -LiteralPath <restored-file>` và so byte count, SHA-256 theo CSV. Kiểm SQLite chỉ schema/quick_check trên bản copy, kiểm video mở metadata bằng ffprobe mà không phát tán khung. Luôn giữ source SHA, version, split/GT manifest và nguồn event ở hệ thống quyền hạn chế.
4. Khi phục hồi, dựng đúng path dưới thư mục staging không đồng bộ công khai. Kiểm không ghi đè bản khác hash, không stage file private. Với log, cung cấp bản đã che cho reviewer, giữ raw không đổi. Với media, không tái mã hóa bản provenance. Bản demo được làm mờ phải có hash và tên khác.
5. Ghi hai chữ ký duyệt kho và quyền công bố theo từng object. Chỉ sau đó mới chuyển trạng thái archive và đánh giá đề xuất gỡ khỏi index. Nếu restore sai SHA hoặc quyền chưa xác nhận thì giữ nguyên nguồn và chặn bước tiếp. Tham chiếu [chính sách lưu giữ](../../../docs/storage/ARTIFACT_RETENTION_POLICY.md).

## V6 • Kiểm khôi phục đã chạy

Kho local fixed NTFS, ngoài mọi worktree đã đăng ký. Kiểm tổ tiên không có reparse point, không thuộc sync root đã biết hoặc share Windows không quản trị. ACL chỉ tài khoản chạy và SYSTEM. Bản local không chứng minh backup offsite hoặc phê duyệt custody dài hạn. Không ghi đè phiên bản.

Run W8V6-3643d511-1a436694. Cả sáu bản gốc, bản archive và bản restore ở thư mục restore-test riêng có kích thước và SHA-256 giống nhau. Biên nhận lưu trong kho hạn chế theo manifest. Chưa có phê duyệt công bố hoặc quyền untrack. Hai thư mục vẫn được giữ để chủ dữ liệu kiểm lại.
