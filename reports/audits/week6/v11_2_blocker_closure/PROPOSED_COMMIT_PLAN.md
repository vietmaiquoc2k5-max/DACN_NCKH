# PROPOSED COMMIT PLAN FOR PROJECT OWNER APPROVAL (V12.0)

- **Branch:** `week6/technical-closure-20261208`
- **Base HEAD:** `709d61116164d8fda7f757ae4ac0778b0c867f6b`
- **Status:** NOT COMMITTED, NOT PUSHED (chờ chủ dự án kiểm tra diff và phê duyệt).

## 1. Danh sách Tệp Đề Xuất Commit (Evidence & Scripts trong `reports/audits/week6/v11_2_blocker_closure/`)
- `reports/audits/week6/v11_2_blocker_closure/ACCEPTANCE_INPUTS.md`
- `reports/audits/week6/v11_2_blocker_closure/DFIRE_CLEAN_V1_DECISION.md`
- `reports/audits/week6/v11_2_blocker_closure/DFIRE_MATERIALIZATION_RECEIPT.json` (nguyên bản V11.2)
- `reports/audits/week6/v11_2_blocker_closure/DFIRE_MATERIALIZATION_RECEIPT_v11_2_backup.json` (bản sao lưu đối chiếu SHA-256)
- `reports/audits/week6/v11_2_blocker_closure/EXPOSURE_INTAKE_DECISIONS.md`
- `reports/audits/week6/v11_2_blocker_closure/INPUT_EVIDENCE.json`
- `reports/audits/week6/v11_2_blocker_closure/M0_PTS_APPROVAL_LEDGER.csv`
- `reports/audits/week6/v11_2_blocker_closure/MATERIALIZE_DFIRE.py`
- `reports/audits/week6/v11_2_blocker_closure/OWNER_DECISION_RECEIPT.json`
- `reports/audits/week6/v11_2_blocker_closure/PACKAGE_V11_2.py`
- `reports/audits/week6/v11_2_blocker_closure/PACKAGE_V12_0_DELIVERABLE.py`
- `reports/audits/week6/v11_2_blocker_closure/RUN_DFIRE_LOADER_PREFLIGHT_V12.py`
- `reports/audits/week6/v11_2_blocker_closure/RUN_OPENVINO_CPU.ps1`
- `reports/audits/week6/v11_2_blocker_closure/STUDIO_ACTIONS.md`
- `reports/audits/week6/v11_2_blocker_closure/VERIFY_NEGATIVE_EOF.py`
- `reports/audits/week6/v11_2_blocker_closure/WEEK6_V12_0_FINAL_EXECUTION_REPORT.md`
- `reports/audits/week6/v11_2_blocker_closure/raw/*.json`, `*.log`, `*.exit`, `*.sha256` (loại trừ `DFIRE_OPEN_GROUPS.csv` 2.69 MB nếu muốn nhẹ, hoặc giữ nếu cần audit đầy đủ).

## 2. Danh sách Artifact KHÔNG NÊN Track vào Git
- `D:\DACN_NCKH\.tools\datasets\dfire_clean_v1\` (dataset materialized 25.966 tệp)
- `D:\DACN_NCKH\.tools\v12_ultralytics_cfg_*\` (cấu hình tạm Ultralytics)
- `D:\DACN_NCKH\week6_v11_2_blocker_closure_evidence.zip` (đã gitignore `*.zip`)
- Mọi file `.pt`, `.engine`, `.onnx`, `.bin`, `.mp4`, `.avi`, `.sqlite3`, `.cache`, `.bundle`, secret/key.

## 3. Proposed Commit Message (Phản ánh trung thực còn blocker khoa học — KHÔNG dùng chữ "complete")
```text
docs(week6): record V11.2/V12.0 DFIRE_CLEAN_V1 loader preflight, full regression PASS, EOF diagnostics, and remaining Gate blockers
```

## 4. Các lệnh Commit Đề xuất (Chủ dự án tự chạy sau khi kiểm tra)
```powershell
Set-Location D:\DACN_NCKH
git status --short
git add reports/audits/week6/v11_2_blocker_closure/
git diff --cached --stat
git commit -m "docs(week6): record V11.2/V12.0 DFIRE_CLEAN_V1 loader preflight, full regression PASS, EOF diagnostics, and remaining Gate blockers"
```
