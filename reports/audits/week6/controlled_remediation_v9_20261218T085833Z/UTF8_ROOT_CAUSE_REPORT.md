# Nguyên nhân lỗi tiếng Việt trong V8

Bản Git khóa của V8_EXECUTIVE_REPORT.md có **79 dấu hỏi thay ký tự** tại các dòng 15, 17 và 19. UTF-8 strict vẫn đọc được vì dấu hỏi là ký tự ASCII hợp lệ. Đây là mất dữ liệu trong blob, không chỉ là vấn đề hiển thị. Không có U+FFFD.

Probe cùng đường dẫn PowerShell vào Python tái hiện đầu vào “Đối soát trước xuất bản” biến thành “??i so?t tr??c xu?t b?n”. PowerShell báo OutputEncoding mặc định là us-ascii. Đặt OutputEncoding thành UTF-8 trước khi pipe giữ đúng byte. V9 ghi UTF-8 tường minh và test JSON/CSV round-trip. Erratum giữ nguyên SHA blob lịch sử và diễn đạt lại từ receipt đã commit.
