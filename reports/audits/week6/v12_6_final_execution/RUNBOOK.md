# Vận hành V12.6

## Ground Truth Studio

Mở phiên đang chạy tại http://127.0.0.1:8514. Dùng đúng tài khoản và thao tác trong `HUMAN_ACTIONS_REMAINING_ONLY.md`. Giữ các draft và submission hiện hữu. Máy chủ Studio hiện tại tiếp tục phục vụ, chưa nạp cấu hình production mới.

Với PTS, điều phối lấy 38 case từ ledger V11.2 và bảng native readback V12.5. Công cụ `scripts/week6/provision_trust_root.py prepare-pts-approval` nhận `--ledger`, `--case` lặp lại và `--output`. Chỉ người giữ vai trò `pts_approver` ký payload do họ xác nhận. Kiểm tra envelope bằng `verify-pts-approval` với pin root chuyển qua kênh riêng, đúng ledger và cùng danh sách case. Admin cấu hình `GT_M0_PTS_POLICY` và `GT_M0_PTS_POLICY_SHA256` từ hạ tầng vận hành đã phê duyệt, sau đó mở **Điều phối PTS M0** → **Xác minh và nhập receipt PTS**. Lấy audit theo case và ledger trong kho PTS riêng. Test vẫn audit-only.

Với M0, dùng lại 22 submission đã khóa. Chỉ mở hàng đợi thiếu reviewer độc lập sau khi case có native PTS và release đúng scope. Nếu yêu cầu 50 lỗi non-Test, 41 case hiện tại chỉ đủ tối đa 41 lỗi. Chỉ chuẩn bị nguồn ứng viên bổ sung từ Train hoặc Validation đã được duyệt quyền, dùng checkpoint và protocol được pin, bảo toàn SHA/PTS/frame và đưa vào hàng đợi độc lập. Mỗi ứng viên còn cần quyết định FP/FN và phân xử theo quy trình.

## Scientific Gate và trace

Điều phối đăng ký public key và role thật trong trust root production. Giữ private key ngoài workspace. Chủ dự án ký authoritative Validation scope có media, native timelines, exact events, negative cohort, manifest, checkpoints, config và `event_plan`. Người cấp permit ký `phase3_evaluation` khóa đúng scope. Sau đó tạo operator config bằng `scripts/week6/provision_trust_root.py prepare-operator` với pin root/scope có nguồn độc lập và đường dẫn cho từng input.

Cấu hình experiment JSON chứa `native_trace_capture` với `class_mapping` lớp 0 SMOKE và lớp 1 FIRE, `device` chỉ định, `decode_timeout_sec`, `confidence_floor`, `nms_iou` và object `bytetrack` khớp cấu hình đã duyệt. Plan khóa sample FPS, các biến thể image size/confidence/K/N, matching/cooldown và bằng chứng day/night. Biến thể dùng chung raw/track stream trong cùng image size và floor đã pin.

```powershell
& '.\.venv\Scripts\python.exe' -B scripts/run_week6_event_validation.py select-op --operator-scope $ValidationOperator --trace-output $ValidationTrace --output $ValidationLock
```

`--trace-output` ghi artifact đầy đủ trước khi chấm và kết quả khóa chứa SHA-256 của trace. Khi scope đã pin `event_frames`, bỏ tùy chọn này để dùng đúng trace có sẵn. Các hành động `capture`, `ablation`, `evaluate` và `plot` dùng cùng bộ xác minh. Máy chạy phải có FFmpeg/FFprobe hỗ trợ `showinfo` với duration theo tick như phiên bản đã thử.

Test cần operator độc lập schema `firewatch-independent-test-operator-v1`, cùng trust root và artifact `split_registry` có các nguồn Train/Validation/Test, source SHA-256, physical group và xác nhận provenance. Test scope pin `op_lock`, SHA-256 của Validation scope trước đó trong `validation_scope_payload_sha256`, checkpoint/config chung, Test manifest, plan chỉ đúng một biến thể khóa, media/timeline và chứng cứ A/B của Test. Người cấp permit dùng operation `phase3_independent_test`. Runner soát khóa và registry trước khi đọc video Test.

```powershell
& '.\.venv\Scripts\python.exe' -B scripts/run_week6_independent_test.py evaluate --validation-operator $ValidationOperator --test-operator $TestOperator --trace-output $TestTrace --output $TestResult
& '.\.venv\Scripts\python.exe' -B scripts/run_week6_independent_test.py plot --validation-operator $ValidationOperator --test-operator $TestOperator --report $TestResult --report-sha256 $TestResultSha256 --output $FARDelayPlot
```

Các biến PowerShell trong ví dụ là đường dẫn và SHA từ hồ sơ đã được cấp quyền. Hiện production thiếu authoritative scope và permit. Chỉ kết quả fixture được chạy.

## B2

Cấu hình đề xuất cho một run tái lập dùng MobileNetV3-Small, seed 42, input 224, AdamW, batch 32, learning rate 0,001, 15 epoch CPU. Chuẩn bị manifest Train/Val đã duyệt và file ImageNet MobileNetV3-Small ban đầu đã pin. Training guard khóa operation `baseline_b2_mobilenetv3`, dataset root, tham số, manifest, initial weights và output riêng. B2 preflight kiểm tra hash từng ảnh/label, membership và đối chiếu pixel SHA đã ghi trong manifest giữa Train và Val. Loader không mở Test split.

```powershell
& '.\.venv\Scripts\python.exe' -B baselines/train_b2.py --dfire $ApprovedDfireRoot --dataset-manifest $ApprovedDfireManifest --initial-weights $ApprovedMobileNetWeights --epochs 15 --batch 32 --lr 0.001 --device cpu --seed 42 --output $NewB2Checkpoint
```

Chỉ dùng lệnh khi production training permit, source rights và dataset scope đã phê duyệt. Chưa có checkpoint B2 đạt điều kiện và chưa huấn luyện B2 chính thức.
