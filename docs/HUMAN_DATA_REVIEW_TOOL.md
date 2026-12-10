# FireWatch — Human Data Review Tool

Local Streamlit tool for independent dual-reviewer verification of the 39 FireWatch near-duplicate candidate cases (`firewatch-final-human-review.local.csv`) and dataset usage rights registration.

- **Tool Entrypoint:** [tools/human_data_review_app.py](../tools/human_data_review_app.py)
- **Core Store & Validation:** [src/human_data_review.py](../src/human_data_review.py)
- **Tests:** [tests/test_human_data_review.py](../tests/test_human_data_review.py)

## Run Command (Local Only)

```powershell
D:\workspace\DACN_NCKH_week8_final\.venv\Scripts\python.exe -m streamlit run tools\human_data_review_app.py
```

Optional environment overrides:
- `FIREWATCH_HUMAN_REVIEW_CSV`: path to the read-only source CSV (defaults to `D:\workspace\DACN_NCKH\.tools\firewatch-final-human-review.local.csv`, verified SHA-256 `eeb7f2aac976e6cc27aab7cb4f67839943a5ba6511d280d16acaa48060e34c5b`).
- `FIREWATCH_HUMAN_REVIEW_STATE_DIR`: directory for local reviewer JSONs, adjudications, data rights register, and exports (defaults to `.tools/human_data_review_state`, never committed to Git).

## Key Guarantees

1. **Read-Only Source CSV:** All decisions are written atomically to per-reviewer JSON files under `state_dir`. The source CSV is never modified.
2. **Independent Dual Review:** Tab 1 isolates each reviewer (`reviewer_<id>.json`). Reviewer A cannot view Reviewer B's decisions until BOTH distinct reviewers have submitted for a case in Tab 2 (`Adjudication & Export`).
3. **Integrity & Path Confinement:** Image paths are confined inside `repo_root` (`INVALID_PATH` on traversal/outside paths, `MISSING_IMAGE` on missing files) and verified against `validation_sha256` / `train_sha256` (`SHA_MISMATCH` on hash mismatch).
4. **UNCERTAIN Handling:** Cases marked `UNCERTAIN` remain counted in `pending_cases` (both per reviewer and in adjudication).
5. **Data Rights Register (`DATA RIGHTS` tab):** Starts blank/`PENDING` for `D-Fire`, `VN`, and `FireSmokeLabeler`. Never auto-fills license or permission claims without explicit human evidence (`APPROVED` requires non-empty `license` and `evidence_ref`).
6. **Governance Constraints:** Does not run AI inference, does not modify Ground Truth or Train/Val/Test splits, does not open the Scientific Gate (`BLOCKED`), and does not upload private images or videos.

