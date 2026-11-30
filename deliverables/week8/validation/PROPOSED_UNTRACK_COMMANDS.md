# Lệnh dự thảo — chưa chạy

Chỉ xem xét sau duyệt từng mục CSV và xác nhận kho lưu trữ. Lệnh thực hiện từ worktree ứng viên, gỡ khỏi index nhưng giữ tệp cục bộ. Quy tắc ignore không xóa public history.

```powershell
git rm --cached -- 'runs/benchmarks/week7/rtsp_phase2.db'
git rm --cached -- 'runs/benchmarks/week7/rtsp_phase2_metrics.db'
git rm --cached -- 'telegram_test_error.txt'
git rm --cached -- 'telegram_test_result.txt'
git rm --cached -- 'uploads/VN_POS_07.mp4'
git rm --cached -- 'uploads/VN_POS_10.mp4'
```
