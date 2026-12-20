# Đối chiếu nguồn của năm technical hold

Quét thêm kho audit và nghiên cứu hợp lệ tìm thấy 110 bản cùng tên trong các đường dẫn `pytest_*` / `test_*`, 22 bản mỗi ID. Các mẫu chứng minh đều 37 byte và có SHA khác nguồn catalog. Toàn bộ bản sao phát hiện tại `D:\FireWatch_Audit` cho năm ID thuộc fixture. Không có bản thay thế thực được xác minh trong các thư mục đã khảo sát.

| Video | Bằng chứng hiện có | Xử lý |
| --- | --- | --- |
| VN_NEG_44/45/49 | FFmpeg exit 0 nhưng có Late SEI; strict EOF chưa đạt | Giữ HOLD. Cần decoder xác minh đầy đủ count/PTS/EOF trên cùng SHA hoặc nguồn gốc sạch |
| VN_NEG_47 | Count và timeline timeout, cũng có Late SEI | Giữ HOLD. Tăng timeout riêng không giải quyết được cảnh báo |
| VN_NEG_48 | Full decode nonzero và lỗi NAL/picture | Giữ HOLD. Tìm bản gốc sạch từ người quản lý nguồn, rồi đối chiếu mới SHA và PTS |

Ledger lịch sử có **60** nguồn, tổng **19.044,435984 giây**. Hợp với cohort chính thức thành **61 dòng** vì VN_NEG_48 chỉ có trong cohort hiện hành. Cả **48 nguồn ngoài cohort** còn bản khớp hash; **2** nguồn có head SUBMITTED trong Studio. Chưa có bằng chứng đủ về nguồn tự quay, rights, split và độc lập vật lý để thêm các nguồn này. Trước khi đề nghị quay mới, hoàn tất đối soát và đề xuất cohort từ dữ liệu hiện có. Exposure được nghiệm thu hiện tại **0 giây**, thiếu **18.000 giây** theo Gate; **1.197,36 giây** EOF kỹ thuật hiện có chưa được cộng.

