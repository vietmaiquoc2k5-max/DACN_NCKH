# FireWatch – Cài môi trường và chạy web trên Windows

**Lần đầu** chạy `cai_dat_moi_truong.bat`, đợi cài thành công rồi chạy `chay_giao_dien_web.bat`.

**Những lần sau** chỉ cần nhấp đúp `chay_giao_dien_web.bat` và mở [FireWatch trên máy này](http://127.0.0.1:8501).

## 1. Chuẩn bị

1. Nếu nhận dự án dưới dạng ZIP, giải nén toàn bộ vào thư mục có quyền ghi. Mở thư mục chứa `firewatch.py`, `web_app.py` và hai tệp `.bat` nêu trên.
2. Kiểm tra có `requirements.txt`, `ground_truth_studio\requirements.txt` và tệp mô hình `best.pt` nằm cạnh `web_app.py`. Nếu thiếu mô hình, lấy đúng tệp từ bộ bàn giao FireWatch để dùng chức năng nhận diện.
3. Cài [Python cho Windows](https://www.python.org/downloads/windows/) bản **64-bit, từ 3.11 trở lên**. Nếu bộ cài có tùy chọn **Add Python to PATH**, hãy tích chọn.
4. Mở lại thư mục dự án trong File Explorer. Gõ `powershell` vào thanh địa chỉ rồi nhấn **Enter**. Chạy lệnh sau để kiểm tra phiên bản Python.

   ```powershell
   python --version
   ```

## 2. Cài thư viện

Kết nối Internet và nhấp đúp **`cai_dat_moi_truong.bat`**. Quá trình tải PyTorch và OpenCV có thể mất vài phút. Khi thấy dòng **`[OK] Cai dat hoan tat.`**, nhấn phím bất kỳ để đóng cửa sổ.

Bộ cài thường dùng thư mục `.venv`. Nếu `.venv` đang dùng Python dưới 3.11, bộ cài giữ nguyên thư mục cũ và tạo `.venv-firewatch`. Tệp chạy web tự chọn môi trường phù hợp. Bạn không cần kích hoạt môi trường bằng tay.

Sau khi cập nhật mã nguồn có thay đổi thư viện, dừng web rồi chạy lại bộ cài.

## 3. Mở và dừng web

1. Nhấp đúp **`chay_giao_dien_web.bat`**. Giữ cửa sổ lệnh mở trong suốt thời gian sử dụng.
2. Chờ trình duyệt mở. Nếu trình duyệt chưa tự mở, truy cập **[http://127.0.0.1:8501](http://127.0.0.1:8501)** trên chính máy chạy FireWatch.
3. Khi thấy bảng điều khiển, mở **Quản lý camera**. Nếu chưa có nguồn, chọn **Thêm camera**, nhập thông tin nguồn rồi chọn **Thêm camera ở trạng thái chờ**.
4. Vào **Giám sát camera**, nhấn **Kết nối** ở camera muốn xem. Kiểm tra hình ảnh có cập nhật liên tục.
5. Để dừng máy chủ, quay lại cửa sổ lệnh và nhấn **Ctrl+C**. Nếu Windows hỏi `Terminate batch job (Y/N)?`, gõ `Y` rồi nhấn **Enter**. Đóng tab trình duyệt vẫn để máy chủ chạy.

## 4. Chạy bằng PowerShell

Nếu muốn dùng dòng lệnh, mở PowerShell tại thư mục dự án như bước 1. Hai lệnh dưới đây tương đương với thao tác nhấp đúp. Chạy từng lệnh và đợi cài đặt thành công trước khi mở web.

```powershell
.\cai_dat_moi_truong.bat
.\chay_giao_dien_web.bat
```

Để chạy web mà không tự mở trình duyệt, dùng lệnh sau thay cho lệnh mở web ở trên.

```powershell
.\chay_firewatch.bat web --headless
```

## 5. Xử lý lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Máy không nhận lệnh `python` hoặc báo phiên bản quá cũ | Kiểm tra Python 3.11+ đã có trong PATH, mở lại PowerShell và chạy `python --version`. |
| Cài đặt dừng ở `[LOI]` | Đọc dòng lỗi ngay phía trên. Nếu tải thư viện bị ngắt, kiểm tra Internet và dung lượng ổ đĩa rồi chạy lại bộ cài. |
| Báo thiếu `argon2` hoặc `ModuleNotFoundError` | Chạy lại `cai_dat_moi_truong.bat` đến khi thấy `[OK]`, sau đó mở bằng `chay_giao_dien_web.bat`. |
| Báo `WinError 10048` hoặc cổng 8501 đang bận | Thử mở địa chỉ web trước. Nếu FireWatch đã chạy, dùng phiên đó hoặc dừng phiên cũ bằng **Ctrl+C** rồi mở lại. |
| Trình duyệt báo từ chối kết nối | Kiểm tra cửa sổ lệnh còn mở và đã hiện địa chỉ web. Nếu cửa sổ tự đóng, chạy tệp từ PowerShell để xem lỗi. |
| Web mở được nhưng webcam chưa có hình | Đóng ứng dụng khác đang dùng webcam, kiểm tra quyền camera trong Windows và chỉ số webcam trong **Quản lý camera**, rồi kết nối lại. |

Xem thêm [README của FireWatch](README.md) nếu cần chạy bộ ứng dụng tích hợp, giao diện desktop hoặc cấu hình Telegram.
