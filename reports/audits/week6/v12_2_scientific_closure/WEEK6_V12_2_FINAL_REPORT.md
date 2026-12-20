# BÁO CÁO TỔNG KẾT THỰC THI TUẦN 6 — FIREWATCH V12.2

- **Thời điểm tạo (UTC):** `2026-12-19T19:00:58.112551+00:00`
- **Nhánh Git:** `week6/technical-closure-20261208` | **Baseline Commit:** `59bc2c9f8899de53619621224968b0f34d61fc30` (https://github.com/vietmaiquoc2k5-max/DACN_NCKH/commit/59bc2c9f8899de53619621224968b0f34d61fc30)
- **Trạng thái Publication:** `UNCOMMITTED` (chờ chủ dự án phê duyệt commit & push; không tự merge `main`/`fix-4`; không triển khai Tuần 7).

## 1. Các Blocker Kỹ thuật Đã Đóng Dứt điểm trong V12.2

1. **3 Browser Tests trong `SKIPPED_TEST_DISPOSITION.csv` (`FAILED` → `3/3 PASSED`):**
   - Chạy thực tế trên Edge + Playwright (`raw/BROWSER_3_TESTS_REPRO.log`, `exit 0`): **`3 passed, 29 deselected in 124.23s (0:02:04)`**.
2. **Triển khai Đầy đủ Ed25519 Trust Verifier & Provisioning CLI:**
   - Core verifier fail-closed: `src/trust_verifier.py` (Trust Root schema, role-based public key registry, key ID & Ed25519 signature verification, payload SHA-256, reviewer independence, canonical source / adjudication / exposure receipt validation, permit scope & revocation, test-key rejection in production).
   - CLI cấp phát/ký/thu hồi khóa: `scripts/week6/provision_trust_root.py` (tự động từ chối ghi private key vào trong repo).
   - Tích hợp `--trust-root` / `--signed-bundle` vào `scripts/validate_week6_gate.py`.
   - Unit tests (`tests/test_week6_trust_verifier.py` + `tests/test_week6_gate_fail_closed.py`): **`34 passed in 4.88s`** (`exit 0`).
3. **Đối soát Chính xác `DFIRE_CLEAN_V1` bằng `pixel_sha256`:**
   - Trong `9.060` dòng `HUMAN_REVIEW_REQUIRED` lịch sử, **`7.317` dòng (`80,76%`) đã bị loại khỏi Strict Manifest**.
   - Chỉ còn **`1.743` ảnh** nằm trong Strict (`991` thuộc PA1 Test đã khóa bất biến + `598` Train + `154` Val), và `653` nhóm near-duplicate giữ nguyên Quarantine (`DFIRE_CLEAN_V1_APPROVAL_DOSSIER_V12_2.md`).
4. **Khôi phục & Đối soát Historical Negative Exposure (`19.044,44 s`):**
   - Xác minh không có bản sao nguồn gốc sạch ẩn trên ổ đĩa cho `VN_NEG_44/45/47/48/49`.
   - `1.197,36 s` Validation `NORMAL_EOF` hiện có thể khôi phục ngay sau khi hoàn tất review độc lập + adjudication + ký Ed25519; `accepted = 0,00 s`, `remaining_seconds = 18.000,00 s` (`HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.md`).
5. **Khôi phục Checkpoint Lineage:**
   - Đối soát 9 checkpoint thực tế trong `runs/`; M0 `f3631798...` xác nhận khớp và ghi rõ không gắn với `DFIRE_CLEAN_V1` (`CHECKPOINT_LINEAGE_RECOVERY_V12_2.md`).
6. **Full Regression trên Source Cuối V12.2:**
   - `raw/FULL_REGRESSION_V12_2.log` (`exit 1`): **`1 failed, 1336 passed, 17 skipped, 1 warning, 81 subtests passed in 475.11s (0:07:55)`** (bảo toàn nguyên vẹn lịch sử `1317 passed` của V11.2/V12.0).

## 2. Trạng thái Scientific Gate & Phase 3
- **Scientific Gate (chạy trên Trust Verifier V12.2):** **`BLOCKED`** (`phase_3_eligible = False`, `TRUST_VERIFIER_NOT_PROVISIONED`).
- **Phase 3 (Ablation, Operating Point, Official Test, FAR–Delay charts):** Giữ nguyên **`NOT_RUN`** (không tạo dữ liệu giả).
- **Hướng dẫn thao tác con người & lệnh cấp khóa:** Xem `TRUST_ROOT_PROVISIONING_COMMANDS.md` và `HUMAN_ACTIONS_REQUIRED_V12_1.md`.
