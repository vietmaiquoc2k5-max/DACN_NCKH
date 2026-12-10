# Regression trên HEAD

| Check | Kết quả |
| --- | --- |
| Hosted CI `48491325950` | PASS. 1.095 passed, 8 skipped, 10 deselected. |
| Targeted local catalog và gate | Exit 0. 22 passed in 2.13s |
| Scientific Gate CLI | Exit 0. Validator trả `BLOCKED`. |

CI hosted chạy trên đúng `6e13ea0b16e7ef8944ec0d5448d33b1d0083ab78`. Bộ private M0 catalog cần artifact local. Lượt riêng kiểm tra catalog và gate vì checkout hosted thiếu đầu vào đó. Full local pytest và benchmark cùng cấu hình không chạy lại. Hai bài review và PTS gần đây được tái kiểm tra SHA bằng chứng trên checkout hiện tại.

`command_receipts.json` có argv, cwd, thời gian bắt đầu/kết thúc, exit code, stdout và stderr cho các lượt local. Đường dẫn home được thay bằng nhãn để tránh đóng gói thông tin nhận dạng máy. SHA của raw log được ghi trong receipt. GitHub run lưu log các bước hosted. SHA của raw log hosted là `be8b7a4db4b1b631a78a71125d9a7e7078a4b689cf7eaa7db3fa438d4fc5b8cb`.

Các skip hosted gồm tập D-Fire/VN, Strategy C thiếu trên runner và test RTSP/hardware opt-in. Mười bài M0 catalog được tách thành lane local có artifact nguồn.
