# Operator scope, ký review và phê duyệt PTS

Runner ảnh Validation nhận `--phase3-approved --operator-scope <operator.json>`. Đường chạy này xác minh lại trust, scope, bundle và permit bằng Scientific Gate ngay trước khi chạy. `--gate-result` đơn lẻ vẫn fail-closed. Các input trực tiếp `experiment_config`, `checkpoint:strategy_c`, `ablation_plan`, `validation_data_yaml`, `ground_truth_events` phải khớp đường dẫn xác minh. Runner đọc snapshot Validation dạng CSV strict với cặp `images/val`, `labels/val` và hash từng ảnh/nhãn. Snapshot vận hành phải được bảo vệ khỏi ghi đồng thời; dùng bản riêng có cache label được tạo từ chính lượt chạy, không dùng cache không xác minh ở lần khởi đầu. Runner này chỉ bao phủ ablation ảnh, chưa thực thi event axes hoặc video evaluation.

## Quản trị

Tiếp tục provision public-key policy theo quy trình V12.3. Trust root và scope đã ký do quản trị cung cấp qua kênh độc lập; không lấy pin từ bundle. Với đầy đủ receipt, tạo cấu hình cục bộ:

```powershell
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py prepare-operator `
 --trust-root $Root --root-sha256 $RootPin --scope $Scope --scope-sha256 $ScopePin `
 --bundle $Bundle --output $Operator @NamedInputs
```

`@NamedInputs` chứa các cặp `--input`, `NAME=PATH` cho artifact và nguồn/timeline đã pin. Lệnh chỉ chuẩn bị cấu hình; runner vẫn phải qua xác minh trực tiếp. Không tạo private key hoặc permit bằng Codex.

## Reviewer

Tải **Tải bản review để ký độc lập** của chính mình. Chuẩn bị payload theo nguồn đã duyệt:

```powershell
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py prepare-review `
 --trust-root $Root --root-sha256 $RootPin --scope $Scope --scope-sha256 $ScopePin `
 --statement $OwnLockedExport --timeline $PinnedTimeline --attest-independent --output $Payload
```

Với positive, thêm `--event-id <approved-id> --review-event-id <local-event-uuid>`. Lệnh kiểm tra frame ordinal/PTS và bật blind attestation khi chính người reviewer yêu cầu. Với negative, lệnh chỉ nhận lượt khóa đã xác nhận xem đầy đủ và decision VERIFIED_NEGATIVE với events/uncertain rỗng. Trường hợp chỉ có khoảng đủ điều kiện hoặc bất đồng cần adjudication đúng scope. Chủ review soát payload, rồi dùng CLI `sign` với key, actor và role của mình. V12.4 yêu cầu reviewer actor/slot và SHA của statement trong receipt; xuất và ký lại receipt định dạng cũ nếu cần, giữ nguyên review gốc.

## Người phê duyệt PTS

```powershell
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py prepare-pts-approval `
 --ledger $Ledger --case $ApprovedCase --output $Payload
# Chính người có role pts_approver dùng lệnh sign đã có
& '.\.venv\Scripts\python.exe' -B scripts/week6/provision_trust_root.py verify-pts-approval `
 --trust-root $Root --root-sha256 $RootPin --ledger $Ledger --receipt $SignedReceipt
```

Thêm `--case` lặp lại cho các ca được duyệt. Receipt chỉ đúng với SHA ledger và danh sách case đã ký. CLI xác minh và in kết quả, không cập nhật Studio, không tự mở HOLD hay ký thay reviewer.

