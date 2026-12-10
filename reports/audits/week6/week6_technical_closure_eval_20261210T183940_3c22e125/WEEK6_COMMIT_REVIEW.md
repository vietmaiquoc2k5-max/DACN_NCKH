# WEEK 6 COMMIT REVIEW — `week6/technical-closure-20261208`

- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH`
- **Audited Branch & HEAD:** `week6/technical-closure-20261208` @ `3c22e125d2786d1590feb8918c1c9d0e1740ff29`
- **Merge Base with `origin/main` (`469992308dae646d37ae2036fb9741ec5338d02e`):** `3f9ee7d8858c18059e56915224c8f3715382bdb3` (`23 ahead / 20 behind`)
- **Peer Branches Referenced (Read-Only):**
  - `origin/fix/week6-eof-auditor-closure-20261208`: `639eb06a7e251ec6e1be937b66222d2b7e055e9a` (`38 ahead / 20 behind`)
  - `origin/optimization/firewatch-v2`: `3a7241d62fda82d15134a04feb5ef69c6f4c62b5` (`18 ahead / 7 behind`)

---

## 1. Phân loại toàn bộ `23` commits trên `week6/technical-closure-20261208` (từ `3f9ee7d8..3c22e125`)

| SHA | Nhóm chức năng | Loại thay đổi | Trạng thái trên `3c22e125` | Ghi chú kiểm toán |
|---|---|---|---|---|
| `e44d85e4` | Đồng bộ file từ `fix-4` | Code + Tests + Docs + **Junk/Patch** | Đã có (`sync`) | Kéo theo tệp rác `witch fix-4`, `-remote --heads origin` (`58e245fe...`) và `sec_*.patch` (`7,242` dòng) |
| `bf51f2c6` | Acceptance audit report (Dec 7) | Report only | Historical doc | Audit trước khi có các receipt Dec 8 |
| `5d9010b0` | P0/P1/P2 execution plan | Report only | Historical doc | Kế hoạch thực thi |
| `0db76436` | Master audit & task breakdown | Report only | Historical doc | Phân rã nhiệm vụ |
| `6666364b` | Recovery audit report | Report only | Historical doc | Tổng hợp rà soát |
| `4e57f04a` | Blocker closure / risk register | Report only | Historical doc | Sổ rủi ro lịch sử |
| `0e7d53e4` | Completion audit & checklists | Report only | Historical doc | Checklist hành động |
| `60d6304b` | Full gap audit & roadmap (`sync/fix4` tip) | Report only | Historical doc | Mốc sync cuối cùng trước Week 6 closure |
| `de755fcc` | Fail-closed regression checks (`Gate`) | **Tests** | `IMPLEMENTED` / `TESTED` | Test kiểm tra reviewer, SHA, split, EOF, PTS, `FAR=UNDEFINED` khi `exposure=0` |
| `ec6656eb` | M0 failure catalog validator + receipt | **Code + Tests + Receipt** | `IMPLEMENTED` / `TESTED` / `VERIFIED` | `validate_failure_catalog.py` + `failure_catalog_validation_20261208.json` |
| `55941296` | Chuẩn hóa MT2 D-Fire test eval + receipt | **Code + Receipt** | `IMPLEMENTED` / `VERIFIED` | `eval_mt2_standardized.py` + `mt2_standardized_eval_20261208.json` |
| `55604b3c` | Fresh ONNX/OpenVINO parity & benchmark | **Code + Receipt** | `IMPLEMENTED` / `VERIFIED` (CPU) | `run_export_parity_and_bench.py` + parity/runtime receipts (`55941296` SHA ghi nhận trong receipt) |
| `3012dee6` | Legacy lock fallback & guard `fastapi` | **Code + Tests** | `IMPLEMENTED` / `TESTED` | Fix admission lock & optional `fastapi` test guard |
| `ed2acb5f` | Release unopened `VideoCapture` & POSIX `CAP_ANY` | **Code + Tests** | `IMPLEMENTED` / `TESTED` | Sửa `src/camera_manager.py` & `test_webcam_capture_regression.py` |
| `87f8db30` | Full regression ledger (`110/110` targeted, `1,030/1,041` broad) | Receipt + Docs | `VERIFIED` (`PARTIAL` broad) | Ghi nhận 11 failures Windows (WinError symlink/open-handle) |
| `2d277c30` | Final Week 6 technical closure report (Dec 8) | Report only | Historical doc | Báo cáo tổng kết ngày 08/12 |
| `b5cb5e3d` | Strict scientific audit & per-video blocker | Report only | Historical doc | Báo cáo blocker từng video |
| `e4cfd5a0` | Inventory/metadata + fMP4 forensics | Artifacts + Report | `VERIFIED` (`VN_NEG_10/48`, `VN_POS_28`) | Ghi `firewatch_video_metadata.csv` & bằng chứng lỗi fMP4/AVCC |
| `0651856e` | Final blocker closure V2 audit | Report only | Historical doc | Báo cáo đối chiếu V2 |
| `a852bcc1` | Week 6 P0 blocker verification deliverables | Report only | **Điểm rẽ nhánh** | Commit chung cuối cùng trước khi `technical-closure` và `fix/week6` tách nhánh |
| `6780fa43` | Full Decode report (`174 OK / 3 ERROR`) | Report only | Historical doc | Tài liệu 177-video CMD (chưa có per-file log) |
| `2f1cd2c2` | Week 6 acceptance and evidence audit | Report only | Historical doc | `WEEK6_ACCEPTANCE_AUDIT_20261210.md` |
| `3c22e125` | **Week 6 closure audit V4 (`HEAD` hiện tại)** | Report only | Latest tip | `WEEK6_COMPLETE_CLOSURE_AUDIT_V4_20261210.md` |

---

## 2. Khoảng trống Code so với nhánh anh em (`fix/week6-eof-auditor-closure-20261208` @ `639eb06a`)

Kiểm tra `git log -- scripts/audit_negative_video_technical_integrity.py` ngay trên `3c22e125` cho thấy file EOF auditor trên `week6/technical-closure-20261208` dừng ở commit **`36e25c5b`** (tổ tiên cũ trước merge base). Nghĩa là `week6/technical-closure-20261208` (`3c22e125`) **CHƯA CÓ**:
1. **`43492525` & `68ed5b9d`**: Bản vá EOF auditor đóng 7/7 lỗi P1 của Audit V4 (missing tool fallback, `ffprobe` exit-0 + `stderr`, native frame presentation `pts_monotonic`, duration vs container padding, tail seek index verification, strict `--no-probe` schema v2, review SHA bắt buộc) + 20 synthetic/behavioral tests.
2. **`f6cfc893`**: Hardening webcam capture + ghim `.gitattributes` CRLF cho `configs/experiments/` (tránh hỏng hash khi checkout Linux).
3. **`eb813a6c` & `dba26bed`**: Khắc phục 11 failures Windows ở `test_validation_gate.py` thành capability skips hợp lệ và tách `-m private_catalog` khỏi CI Linux chung.
4. **Rủi ro xung đột khi tích hợp `main` (`46999230`):** Cả `main`, `3c22e125`/`639eb06a` và `optimization/firewatch-v2` (`3a7241d6`) đều đụng `src/camera_manager.py`, và nhánh `3c22e125` thiếu `src/video_upload.py` của `main`. Không được merge nguyên nhánh `3c22e125` vào `main`.
