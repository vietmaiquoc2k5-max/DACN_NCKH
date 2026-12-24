# FireWatch — Human Actions Required (2026-12-24)

Only actions that require human authority, independent reviewers, credentials, or Git publication approval are listed below.

## 1. Git Synchronization & Publication Approval (Immediate)

1. **Fast-forward local `main` to `origin/main` (`862c2b74`):**
   - Local `main` (`a47d2070`) is currently 9 commits behind `origin/main` (`862c2b74`). Approve pulling/fast-forwarding `main` before committing new reports if you want them on top of `862c2b74`.
2. **Approve committing & pushing `reports/audits/antigravity_continuation_20261224/`** (see `COMMIT_CANDIDATES.md`).
3. **Decide whether to open a selective integration branch** from `origin/main` to bring in the verified Week 6 OpenVINO/TensorRT native backends and Studio PTS R2 closure from `week6/technical-closure-20261208@6bde974f`.

## 2. Scientific Gate Unblocking (MT1 / MT2 / MT3 / MT4 / Error Catalog)

Execute on the Week 6 Studio worktree (`D:\DACN_NCKH_WEEK6`, branch `week6/technical-closure-20261208@6bde974f`):

1. **Positive Ground Truth (`0/5` → `5/5` eligible):**
   - Provide admissible native V2 intervals and official V2 approval for `VAL_POS_07_FIRE`, `VAL_POS_08_FIRE`, `VAL_POS_17_SMOKE`, `VAL_POS_18_SMOKE`.
   - Confirm independent reviewer evidence for `VAL_POS_08_SMOKE` (preserving existing locked V1 reviews and audit IDs `#235`, `#289`, `#296`, `#298`).
2. **Negative Exposure (`0 s` → `≥ 18,000 s` eligible):**
   - Supply owner references for the 3 priority negative sources plus rights, privacy, physical source/session, split isolation, and canonical receipts.
3. **Error Catalog (`0/50` → `≥ 50` verified):**
   - Complete independent human error review & adjudication on the 34 PTS-released M0 cases + remaining non-Test cases (retain holds on `ERR_038`, `ERR_040`, `ERR_044`, `ERR_052` until resolved).
4. **Checkpoint Provenance & Rights:**
   - Record protocol-compliant owner disposition for `M0` (`HOLD_NO_TRAINING_SOURCE_COMMIT`) and `Strategy C` (`OWNER_REVIEW_EMBEDDED_HEAD_CLEAN_TREE_EVIDENCE_MISSING`).
   - Sign rights/independence disposition for the 257 D-Fire near-duplicate groups and approve the 10% VN cross-check audit sample.
5. **Sign Scientific Scope & Scoped Training/Eval Permit:**
   - Once preflight passes, sign the scientific scope in Studio and issue scoped permits to unlock Phase 3 (official 3-seed MT2, MT3 Val OP lock + ablations + Test, MT4 3 DA strategies + video re-eval).

## 3. Optional Field MT5 Verification

- If you want to promote MT5 from `PASS_STAGING` to full field `PASS`:
  1. Provide a dedicated Telegram bot token & chat ID in local `.env` (never commit) and time a real alert photo delivery to a phone (`≤ 5 s` target).
  2. Run a live RTSP camera & field GPS check and record the timing/observation receipt.
