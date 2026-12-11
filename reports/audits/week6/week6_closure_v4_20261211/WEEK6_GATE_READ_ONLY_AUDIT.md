# WEEK 6 SCIENTIFIC GATE & MT4 READ-ONLY AUDIT (`week6_closure_v4_20261211`)

- **Thời điểm chạy Read-Only Gate:** `2026-12-11T07:20:34.228879+00:00` (`.\.venv\Scripts\python.exe -B -m scripts.validate_week6_gate`, `exit 0`, log `v4_gate_cmd.log`)
- **Output Raw Receipt:** `D:\FireWatch_Audit\week6_closure_v4_20261211\gate_audit\validation_gate_result.json`
- **Trạng thái cổng Scientific Gate:** **`BLOCKED`**
- **Phase 3 / MT3 Eligibility (`phase_3_eligible`):** **`false`**
- **Operating Point hiện tại:** **`PROVISIONAL`** (`FAR = UNDEFINED` do mẫu số exposure hợp lệ = `0.0 giờ`)

---

## 1. Chi tiết 4 trụ cột Gate & Provenance
1. **Positive Events (`0 / 5 agreed`):** 5 sự kiện (`VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_08_SMOKE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE`) đều đang `PENDING_REVIEW` chờ Annotator 2; còn xung đột timeline/file giữa `events.jsonl` (`POS_07` offset `80.28s`, `POS_08` offset `25.80s` trên AVI cũ) với MP4 hiện tại. Không tự sửa/cắt timestamp.
2. **Negative Validation Cohort (`0 / 13 verified`, `0.0 / 5.0 giờ`):**
   - Tất cả 13 clip khớp SHA-256 trên đĩa (`HASH_MATCH`), tổng thời lượng thô `5,329.73s` (`1.4805 giờ`), nhưng `13/13` đều `PENDING_HUMAN_REVIEW` và mang trạng thái kỹ thuật cũ `PASS_OPENCV_PROBE_UNVERIFIED_EOF` (hoặc `VN_NEG_48` `281.5s` `FAIL_TRUNCATED_STREAM` bị hỏng luồng).
   - Thiếu hụt exposure hợp lệ: **`5.0 giờ` (`18,000.0s`)**. Kể cả sau khi con người xem 12 clip sạch còn lại (~`1.40h`), vẫn thiếu **>= 3.60 giờ** video âm sạch Validation không rò rỉ Train/Test.
3. **Provenance Artifacts (`provenance_gate.status = VALID`):** Khớp 5 artifact gốc tại `a65b343a`: `events.jsonl` (`8c6f30bb...`), `split_manifest.csv` (`2e7567b1...`), `validation_gt_review_worksheet.csv` (`470e6110...`), `validation_negative_review_manifest.csv` (`1a060fdc...`), `far_exposure_reconciliation.json` (`34c4116f...`).
4. **Policy Blockers còn khóa cứng trong `ValidationGateAuditor`:**
   - `APPROVED_TRUST_ROOT_AND_REVIEW_SIGNATURE_POLICY_NOT_INTEGRATED`
   - `PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED`
   - `POSITIVE_SIGNED_REVIEW_ATTESTATIONS_NOT_VERIFIED`
5. **Ablation Guard (`run_week6_ablation.py --dry-run`):** `exit 0` (`9` runs dry-run), khóa fail-closed khi `phase_3_eligible=false` hoặc `--split test`.

---

## 2. Audit Protocol MT4 (Read-Only, Không Train)
- **Nguồn kiểm tra:** `docs/WEEK5_DOMAIN_ADAPTATION_REPORT.md`, `src/domain_adaptation/train_da.py`, `src/domain_adaptation/eval_da.py`.
- **Cấu hình Pilot Seed 42 (`M0 = yolov8n_seed42/weights/best.pt`, `f3631798...`, 30 epochs, batch=8, imgsz=640, 585 VN Train + 147 D-Fire Replay):**
  - **Chiến lược A (Full fine-tune, `11f460c7...`):** VN Val `0.4760` (`-0.12 pp`), D-Fire Val `0.7986` (`-4.02 pp` forgetting) → **`FAIL`**
  - **Chiến lược B (Freeze 10 backbone layers, `0fa658c2...`):** VN Val `0.4719` (`-0.54 pp`), D-Fire Val `0.8127` (`-2.60 pp`) → **`FAIL`**
  - **Chiến lược C (Freeze + 20% D-Fire Replay, `356a288f...`):** VN Val `0.4930` (**`+1.58 pp` < `+5.0 pp`**), D-Fire Val `0.8083` (**`-3.05 pp` vượt quá giới hạn `-2.0 pp`**) → **`FAIL`**
- **Thiếu sót bắt buộc cho MT4:** Seeds `123` và `456` **`NOT_RUN`**; đánh giá chính thức trên **Independent Test (`data_vn.yaml split='test'`, `data_dfire.yaml split='test'`) `NOT_RUN`**. Lưu ý code `train_da.py` mặc định `--weights best.pt`, khi chạy thật phải truyền tường minh checkpoint `M0` (`f3631798...`) sau khi Gate mở.
