# Tái lập theo phạm vi phê duyệt

## Trước Gate

Từ gốc repo với Python 3.11, tạo môi trường riêng. [Lock](windows-py311.lock) phản ánh phiên bản hiệu lực Windows cho regression và R18. ORT GPU parity dùng môi trường tách biệt theo [lệnh](COMMANDS_AND_EXIT_CODES.md). Không trộn numpy của lock với ràng buộc legacy requirements-training.txt.

```powershell
py -3.11 -m venv ..\fw72
$p='..\fw72\Scripts\python.exe'
& $p -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu126
& $p -m pip install -r reports/audits/final_closure_v7_2/windows-py311.lock
& $p -m pip check
$w='../r18-parent'
New-Item -ItemType Directory -Path $w -ErrorAction Stop
foreach ($f in 'config.json','model.safetensors','preprocessor_config.json') {
  curl.exe -fLsS "https://huggingface.co/PekingU/rtdetr_r18vd/resolve/ac77a11ff0170a41b771c03264987f8ce2b0d753/$f" -o "$w/$f"
  Get-FileHash "$w/$f"
}
& $p -m scripts.rtdetr_r18 smoke --weights $w
```

CPU có thể chọn --device cpu với build torch CPU tương thích. Chưa kiểm chứng thời gian CPU của R18. Lock lấy từ môi trường đang hoạt động, chưa thử cài sạch. Không chạy training bằng dữ liệu ngoài phạm vi được cấp.

## Sau phê duyệt riêng cho từng thí nghiệm

1. Đối chiếu manifest đã ký, nhóm video/nguồn, quyền, raw/pixel và quyết định near-duplicate, nhãn, Test niêm phong và hash input. Ghi SHA nguồn sạch, môi trường, GPU, run ID, đầu ra mới. Operator cấp FIREWATCH_TRAINING_PERMIT và FIREWATCH_TRAINING_PERMIT_SHA256 theo src/training_guard.py. Mỗi thao tác và seed cần đúng scope. Không tự tạo permit.
2. Chạy từng detector ở 640 với seed 42, 123, 456. Xem [baseline](https://github.com/vietmaiquoc2k5-max/DACN_NCKH/blob/8f66b2fa24265a4bd31d9cac1802459843f4b099/reports/audits/final_closure_v7_2/BASELINE_READINESS.md). R18 cần thư mục train và val có images/labels YOLO. Ví dụ lệnh cho một permit, với biến đường dẫn lấy từ hồ sơ đã ký.
```powershell
& $p -m scripts.rtdetr_r18 train --weights $w --data $approvedRoot --seed 42 --output $run
& $p -m scripts.rtdetr_r18 eval --weights $w --data $approvedRoot --seed 42 --checkpoint $selected --output $evaluation
```
Resume dùng train --checkpoint với cùng scope, permit resume=true và epoch tiếp theo chưa ghi. eval cũng yêu cầu permit có checkpoint. Ghi mean ± SD theo cùng giao thức. Không lấy FPS model thay FPS camera.
3. Với MT3 so sánh cùng video, tracker riêng, mask thời gian hợp lệ, coverage và cùng quy tắc nhóm box thành cảnh báo. Dùng src/event_eval.py ghép một-một theo onset, tính TP, FP, FN, P/R/F1 và delay trên cặp ghép. FAR = số cảnh báo giả trên giờ âm hợp lệ và CI Poisson exact 95%. Exposure bằng 0 thì FAR và CI undefined. Chọn trên validation khi đủ điều kiện, khóa hash OP, code, model, Test và epoch trước mở Test có phép. Không dùng lại tệp OFFICIAL lịch sử. Kiểm giảm FAR ≥50% khi baseline >0, giảm Recall ≤0,05 và delay trung bình ≤10 s.
4. Với MT4 đối chiếu ba chiến lược từ cùng M0. Kiểm tensor backbone và BN không đổi, head/neck cập nhật, replay đúng mẫu số, seed và ngân sách. Dùng scripts/compare_week5_runs.py và verify_video_comparison. Báo ΔVN và ΔD-Fire theo điểm phần trăm cùng baseline và cùng split. Cần ≥+5 và ≥−2 tương ứng. Kiểm lại theo sự kiện video với OP khóa.
5. Chỉ chạy scripts/run_week6_ablation.py và scripts/extract_week6_error_cases.py sau Gate theo configs/experiments/week6_protocol.yaml. Thay riêng imgsz, conf, K/N và phân tầng ngày/đêm có metadata. Giữ ID cũ, không tự xác nhận lỗi. Chỉ bên có thẩm quyền mới mở Test theo giao thức sau khi khóa toàn bộ lựa chọn. Lưu log, seed, receipt, hash và kết quả âm tính.
