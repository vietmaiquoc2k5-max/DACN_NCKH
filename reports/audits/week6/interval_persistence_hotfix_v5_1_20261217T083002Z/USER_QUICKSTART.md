# Ground Truth Studio · Hotfix V5.1

Mở Studio từ PowerShell:

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1
```

1. Mở http://127.0.0.1:8501 và chọn **Negative Review → Toàn bộ video** nếu video đã có quyết định trong draft.
2. Chọn video và bấm **Mở / tiếp tục phiên review**. Chọn nhãn theo quan sát của bạn.
3. Đến frame đầu, bấm **Mark Start**. Đến frame cuối, bấm **Mark End**. Bấm **Add Event** và kiểm tra dòng nhãn, onset và offset xuất hiện trong danh sách.
4. Lặp lại với từng interval. Với **VN_NEG_44**, thêm riêng FIRE và SMOKE nếu đúng với quan sát. Với **VN_NEG_45**, đối chiếu khoảng SMOKE 36–46 giây trên nguồn trước khi chọn frame.
5. **Save Draft** lưu bản nháp. Có thể làm mới trang, mở lại và đối chiếu danh sách interval. **Submit Review** là thao tác riêng do reviewer thực hiện sau khi đã kiểm tra nội dung và điền bằng chứng, xác nhận cần thiết.
6. Nếu nút lưu hoặc submit đang khóa vì còn mốc, hoàn tất **Add Event** hoặc **Cập nhật interval**. Dùng **Bỏ mốc chưa thêm** để bỏ các mốc đang chọn. Các event đã có trong danh sách vẫn được giữ.
