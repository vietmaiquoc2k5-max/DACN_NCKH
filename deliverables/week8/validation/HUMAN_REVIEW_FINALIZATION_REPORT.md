# FireWatch — Human Review Finalization & Data Rights Report

- **Source CSV:** `D:\workspace\DACN_NCKH\.tools\firewatch-final-human-review.local.csv` (SHA-256 `eeb7f2aac976e6cc27aab7cb4f67839943a5ba6511d280d16acaa48060e34c5b`, unmodified)
- **Receipt:** [HUMAN_REVIEW_FINALIZATION_RECEIPT.json](HUMAN_REVIEW_FINALIZATION_RECEIPT.json)
- **Candidate Pairs Covered:** `2,373` pairs represented by `39` validation frames (`FW-001`..`FW-039`, group `REVIEW-GROUP-01`: `testpos03.819` vs `posVideo7.876`)

## 1. Dual Independent Human Review Audit

| Reviewer | Cases Submitted | Missing | `SAME_SOURCE` | `SAME_SCENE` | `NEAR_DUPLICATE` | `DISTINCT` | `UNCERTAIN` | Non-empty `evidence_ref` | Non-empty `reason` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `reviewer_a` | 39 / 39 | 0 | 39 | 0 | 0 | 0 | 0 | 4 / 39 | 0 / 39 |
| `reviewer_b` | 39 / 39 | 0 | 39 | 0 | 0 | 0 | 0 | 0 / 39 | 0 / 39 |

- **Dual-Reviewer Consensus:** `39 / 39` agreed `SAME_SOURCE`, `0` disagreements, `0` `UNCERTAIN`.
- **Note on Audit Metadata:** Both reviewers completed all `39/39` case IDs with UTC timestamps (`2026-12-08T11:13Z–11:18Z`), while `evidence_ref` was populated on `4/39` (`reviewer_a`) / `0/39` (`reviewer_b`) and `reason` was `0/39`. Per policy, missing text fields were **not** auto-filled.

## 2. Leakage Verdict & Proposed Cohort Adjustment

- **Leakage Status:** `CONFIRMED_TRAIN_VAL_LEAKAGE` — all `39` validation frames (`testpos03.819`) in `FireSmokeLabeler` are confirmed `SAME_SOURCE` with training source `posVideo7.876`.
- **Proposed Action (Awaiting User Approval):** Exclude the `39` `testpos03.819` validation frames from any `FireSmokeLabeler` validation cohort (`split_changes_applied = 0`; no locked split was modified).

## 3. Data Rights Posture

- **D-Fire:** Prioritized for baseline training (`CC0 1.0` per author repository; third-party image provenance check documented in `REPRODUCIBLE_TRAINING_PROTOCOL.md`).
- **VN (`vn_dataset`):** `RIGHTS_UNVERIFIED` — excluded from official baseline training until footage rights are verified.
- **FireSmokeLabeler:** `RIGHTS_UNVERIFIED` — excluded from official baseline training.
