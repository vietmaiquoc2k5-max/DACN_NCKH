# FireWatch Week 6 · V6 Failure Catalog Audit (Read-Only) (`week6_closure_v6_20261212T010847Z`)

**Status:** **BLOCKED** (`VALID_INTEGRITY` on manifest/media SHA checks, `acceptance_status = BLOCKED` due to `0/50` human-verified reviews and `14` PTS holds preserved untouched).

## 1. Read-Only Validator Run ([raw/catalog.json](raw/catalog.json))

Executed `.venv/Scripts/python.exe -B -m scripts.week6.validate_failure_catalog` cleanly with exit `0`:
- **Manifest:** `runs/week6_m0_error_catalog_20261206_ebf22804/human_review_manifest.csv` (`SHA-256 = f90ff33a6213c18e0bd84b1a457ad19ff38bc3e38331c17eac3ff4d49c66682d`)
- **Pinned M0 Checkpoint Expected & Observed:** `f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6` (`checkpoint_shas_observed` matches 100%)
- **Total Candidates / On-Disk Images:** `60 / 60` (`violations_count = 0`)
- **Split Distribution:** `train: 40`, `val: 1`, `test: 19` (reserved for retrospective error analysis)
- **Prediction Distribution:** `FIRE: 30`, `SMOKE: 30`
- **Human Verification Progress:** `human_verified = 0`, `pending_human_review = 60`, `min_verified_target = 50`, `shortfall_to_target = 50`

## 2. Preserved Holds & Human Review Forms

- All `14` historical PTS holds (`ERR_027`, `ERR_029`, `ERR_031`, `ERR_033`, `ERR_037`, `ERR_039`, `ERR_041`, `ERR_048`, `ERR_049`, `ERR_051`, `ERR_054`, `ERR_055`, `ERR_056`, `ERR_057`) remain held pending independent source PTS/timeline reconciliation.
- Zero AI labels assigned; all statuses remain `PENDING_HUMAN_REVIEW`. Independent human Reviewers A and B must complete blind review worksheets (`reports/audits/week6/week6_closure_v5_20261211T082124Z/FAILURE_CATALOG_REVIEWER_A_V5.csv`, `FAILURE_CATALOG_REVIEWER_B_V5.csv`) using the HTML contact sheet and pinned source clips (`±5s` context).
