# Reproducibility & Artifact Recovery Manifest (Week 8 Closure)

## Gói hiện tại và kiểm tra manifest

- Source base đã xác minh: `f07ce6838dfe420ce11df3a881add24dbf56e491`. Ứng viên ở working tree, chưa có candidate/release commit SHA. Bản tài liệu xuất ở working tree có SHA-256 riêng trong manifest.
- Runtime benchmark/soak lịch sử: `cd404ea4ff53fe6e0b9187ae1ac61168c1811839`. CI cục bộ lịch sử: `1fb3ce73b31b7e07bb74cf6663431b2718498f78`. Bản sửa hiện tại đối chiếu [receipt mới](HANDOVER_REGRESSION.json).
- [Manifest](../RELEASE_FILE_MANIFEST.csv) liệt kê các tệp hồ sơ được chọn để **review nội bộ** và các mục giữ lại phục vụ đối chiếu. Hồ sơ lịch sử Telegram giữ trong Git và được loại khỏi gói hiện tại theo `DEFERRED_BY_USER`. Quyền phân phối được xét theo từng hiện vật.
- `worktree_sha256` băm đúng byte tệp trên máy dựng. `git_blob_sha256` băm byte Git clean từ tệp nguồn, dùng cùng cấu hình/thuộc tính Git của đường dẫn. Các tệp văn bản có thể khác LF/CRLF. Cặp cột `base_blob_*` băm blob đọc bằng `git cat-file blob <base>:<path>` và để trống cho tệp mới. Cột `source_revision_context` phân biệt tệp lấy từ base và tệp ở working tree. Sau khi commit, phải đối chiếu lại `git_blob_sha256` với blob của SHA được bàn giao.
- Tệp manifest tự loại khỏi danh sách hash. Binary ONNX và log gốc ngoài Git được cấp riêng khi có quyền, qua hash trong receipt. Log [targeted](regression/targeted.txt) và [hồi quy rộng](regression/broad.txt) trong Git giữ nguyên kết quả chạy và đã che đường dẫn gốc của máy kiểm thử. Gói hiện tại không kèm footage, DB vận hành, bí mật hoặc kho binary cá nhân.

Trong phiên này, `scripts/export_verified_onnx.py --verify-only` đã nạp thành công bản 416 byte-for-byte đã xác minh tại máy chuẩn bị. Gói ZIP trong kho hạn chế và triển khai trên máy nhận chưa được xác minh. Cấu hình Compose cho smoke PyTorch/ONNX nằm trong [README](../../../README.md); Docker vẫn `BLOCKED_ENVIRONMENT`.

Branch: `week8/final-integration-closure` (base `main@5b0034aea227a8832ee8b84840d3a8f70a3d34b0`).
This manifest documents exact model artifacts, local storage permissions, cross-machine recovery procedures, locked CPU/GPU dependencies, and clean-environment verification without modifying the original benchmark virtual environments.

---

## 1. Source & Export Artifacts

| Artifact | Location | Tracked in Git | Size (bytes) | SHA-256 |
|---|---|---|---:|---|
| PyTorch checkpoint (`best.pt`) | `best.pt` (repo root) | Yes | `6,229,802` | `b91633799ceb052c814b4f8b77a37efc9a40f002d528df97d74463585fa4f28f` |
| ONNX CPU export (`firewatch-best-416.onnx`) | `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1\firewatch-best-416.onnx` (sao lưu từ `D:\workspace\DACN_NCKH_week8_rc\temp_pytest\v6_export_runs_3643d511\firewatch-best-416.onnx`) | **No** (`.gitignore` ignores `*.onnx`; lưu trữ phân phối nội bộ) | `12,157,476` | `4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18` |

### NTFS Permissions & Sharing Status (`firewatch-best-416.onnx`)
Checked via `icacls "D:\workspace\DACN_NCKH_week8_rc\temp_pytest\v6_export_runs_3643d511\firewatch-best-416.onnx"`:
- `BUILTIN\Administrators:(I)(F)`
- `NT AUTHORITY\SYSTEM:(I)(F)`
- `NT AUTHORITY\Authenticated Users:(I)(M)`
- `BUILTIN\Users:(I)(RX)`
- Status: Local-only staging export outside the closure worktree, readable by local users, **not** pushed to GitHub.

---

## 2. Cross-Machine Recovery & Verification Procedure

`src/onnx_cpu_model.py` enforces strict byte-level integrity (`VERIFIED_EXPORT_SIZE = 12_157_476` and `VERIFIED_EXPORT_SHA256 = "4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18"`) and will refuse fallback if bytes differ.

Empirical test of `scripts/export_verified_onnx.py` on `best.pt`:
- `--verify-only` on `D:\workspace\DACN_NCKH_week8_rc\temp_pytest\v6_export_runs_3643d511\firewatch-best-416.onnx`:
  - `bytes = 12157476`, `matches_verified_sha256 = true`, `providers = ["CPUExecutionProvider"]`, `names = {"0": "smoke", "1": "fire"}`.
- Fresh `--export --weights best.pt` (`torch.onnx.export(..., opset_version=17, dynamo=False, input_names=["images"], output_names=["predictions"])`):
  - Produced `12,098,368` bytes, SHA-256 `1d3f2ff1fdfd3dd0e43ba2f57102c6d9ac4d8f1f5b0dc941de8bb1f0fd7259a2` (`byte_identical_to_verified = false`).
  - **Implication:** Re-exporting from `best.pt` on another machine produces a functionally equivalent ONNX graph (opset 17, `images [1,3,416,416]` -> `predictions [1,6,3549]`), **but is not byte-identical** to the staging-verified binary due to TorchScript/ONNX serialization differences.

### Recommended Recovery Steps on Another Machine
1. **Option A (Approved Internal Binary Package — Required for `OnnxCpuModel` without modifying `VERIFIED_EXPORT_SHA256`):**
   - Obtain the internal package `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1\` or ZIP `D:\workspace\FIREWATCH_PRIVATE_ARCHIVE\firewatch-onnx-416-internal-v1.zip` (`10,548,205` B, SHA-256 `ccfd2c3f19d9c1ff70554406578dda09785904ac51e231500594f2ece664fa25`, `drive_uploaded: false`, `cross_machine_verified: false`; internal project members only, never commit `.onnx`/`.zip` to Git or publish publicly).
   - Verify integrity and `CPUExecutionProvider` inference (see [ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json](ONNX_ARTIFACT_DISTRIBUTION_RECEIPT.json)):
     ```bash
     python verify_onnx_package.py
     python scripts/export_verified_onnx.py --verify-only /path/to/firewatch-best-416.onnx
     ```
2. **Option B (Re-export from Tracked `best.pt`):**
   - Export from the tracked `best.pt` checkpoint:
     ```bash
     python scripts/export_verified_onnx.py --export --weights best.pt --output firewatch-best-416.onnx
     ```
   - Note that `OnnxCpuModel` will reject the newly exported file unless its new SHA-256 and parity are explicitly audited and pinned.

---

## 3. Dependency Locking & `setuptools` Conflict Resolution

### Observed Conflict in Existing Overlay Environment
- In `D:/workspace/DACN_NCKH_week8_final/.venv`, `pip check` reported:
  `torch 2.15.0 has requirement setuptools>=77.0.3, but you have setuptools 65.5.0.`
- Original benchmark environments (`D:/workspace/DACN_NCKH/.venv` and `D:/workspace/DACN_NCKH_week8_final/.venv`) were **left untouched**.

### Locked Specifications
- **ONNX CPU & CI (`requirements-onnx.txt`):**
  - `onnxruntime==1.23.2`
  - `ultralytics==8.4.198`
  - `setuptools>=77.0.3`
- **Verified GPU Benchmark Stack (`D:/workspace/DACN_NCKH/.venv`, `pip check`: `No broken requirements found.`):**
  - `torch==2.15.0`
  - `torchvision==0.29.2`
  - `ultralytics==8.4.198`
  - `setuptools==84.2.1`
  - `numpy==2.4.6`
  - `opencv-python==5.0.0.93`
  - `lap==0.5.13`
  - `streamlit==1.66.1`

### Clean-Environment Verification
- Tested in a temporary isolated Python 3.11.9 venv (`%TEMP%\fw_clean_repro_venv`, deleted after verification):
  - Installed `pip==26.3`, `setuptools==84.2.1` (`setuptools>=77.0.3`), `pytest==9.2.0`, `onnxruntime==1.23.2`.
  - `pip check` result: `No broken requirements found.` (exit code `0`).
- `.github/workflows/ci.yml` updated to install `"setuptools>=77.0.3"`, `requirements.txt`, `requirements-onnx.txt`, and run `pip check` prior to test execution.

