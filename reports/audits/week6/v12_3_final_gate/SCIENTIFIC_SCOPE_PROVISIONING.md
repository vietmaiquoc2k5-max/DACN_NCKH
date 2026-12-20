# Provision scope Scientific Gate

Chủ dự án ký scope `firewatch-scientific-scope-v1` bằng khóa đã đăng ký role `project_owner`. Admin cung cấp riêng SHA-256 byte của scope đã ký và trust root, lấy từ kênh quản trị tin cậy. Không lấy pin từ submitted bundle. Mỗi thay đổi root hoặc revocation cần tái pin và ký scope tương ứng. Private key do từng người giữ ngoài repository.

- Scope payload gồm `schema`, `split=validation`, `trust_root_sha256`, `positive_events`, `negative_cohort`, `media`, `artifacts`. Production yêu cầu đúng năm positive ID của đề cương. Positive ID trỏ tới video, label và `intervals_pts`. Negative cohort liệt kê các nguồn được đưa vào nghiệm thu, với `physical_source_group`, `split_isolated=true` đã được kiểm chứng và `eligible_windows_pts`. Nguồn có hold vẫn để trong ledger kỹ thuật ngoài tập nghiệm thu.
- `media` bind `source_sha256` và `timeline_sha256` theo video ID. Timeline JSON chiết xuất từ receipt decode có `source_sha256`, `frame_pts` nguyên tăng nghiêm ngặt, `end_pts` loại trừ và `time_base=[numerator,denominator]`. Với mỗi video, nhà vận hành đưa file gốc và file timeline đã ghim. `artifacts` chứa ít nhất `dataset_manifest`, `experiment_config`, `checkpoint:m0`, `checkpoint:strategy_c` và có thể ghim thêm đầu vào protocol. Dùng tên artifact nhất quán với các input CLI.
- Bundle tham chiếu `scope_payload_sha256` đã ký, gồm `canonical_sources`, `positive_reviews`, `negative_reviews` và `phase3_permit`. Review pair ký từng `video_id`, `source_sha256`, `timeline_sha256`, `scope_payload_sha256`, `event_id` (null cho âm), review ID/revision, `blind_attestation`, `full_view_attestation`, decision và khoảng tick native. Khi bất đồng cần chữ ký của adjudicator độc lập, gắn hash cả hai payload, đúng source và chỉ trong phạm vi cả hai reviewer đã xem. Canonical receipt cần quyền, privacy, NORMAL_EOF và timeline đối chiếu được.
- Permit ký scope payload hash, `operation=phase3_evaluation`, `split=validation`, Strategy C checkpoint hash, dataset manifest hash, config hash, ID và ngày hết hạn. Các input artifact đọc và đối chiếu hash trong lượt Gate. Runner legacy vẫn từ chối dùng một Gate JSON đơn lẻ để chạy chính thức.

Mỗi nhóm nguồn vật lý âm chỉ có một đại diện trong scope này. Khi có nhiều tệp từ cùng nguồn, người quản lý cohort cần xác minh timeline chung trước khi đề xuất phiên bản scope hỗ trợ nhiều tệp mà vẫn tránh đếm trùng. Tái sử dụng cùng public key dưới nhiều key ID bị từ chối ở đường xác minh có scope.

```powershell
Set-Location -LiteralPath 'D:\DACN_NCKH'
& '.\.venv\Scripts\python.exe' -B scripts/validate_week6_gate.py `
 --trust-root $TrustedRootFile --trust-root-sha256 $AdminPinnedRootSha `
 --scientific-scope $OwnerSignedScopeFile --scientific-scope-sha256 $AdminPinnedScopeSha `
 --signed-bundle $SubmittedBundle --output-dir $NewReceiptFolder @OperatorGateInputArgs
```

`$OperatorGateInputArgs` là danh sách cặp `'--gate-input', 'NAME=PATH'`, gồm từng artifact scope và mọi `source:<video_id>`, `timeline:<video_id>`. Các pin và đường dẫn do nhà vận hành đưa qua kênh được cấp quyền. Chỉ dùng receipt mới khi tập canonical, cohort và lineage được phê duyệt.

