# FireWatch Week 6 · V6 Git & CI Audit (`week6_closure_v6_20261212T010847Z`)

**Status:** PASS (Preflight Verified)

## 1. Repository & Branch State (Verified Before V6 Code Edits)

| Item | Verified Value |
|---|---|
| Repository Remote (`origin`) | `https://github.com/vietmaiquoc2k5-max/DACN_NCKH` |
| Active Branch | `week6/technical-closure-20261208` |
| V5 Local HEAD (Start of V6) | `ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99` (`fix(week6): correct async benchmark accounting and record V5 evidence`) |
| `origin/week6/technical-closure-20261208` | `ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99` (Synchronized) |
| `origin/main` | `469992308dae646d37ae2036fb9741ec5338d02e` |
| Merge-base (`origin/main` vs HEAD) | `3f9ee7d8858c18059e56915224c8f3715382bdb3` |
| Ahead / Behind (`origin/main...HEAD`) | Ahead `32`, Behind `20` |
| Working Tree Before V6 | Clean (`## week6/technical-closure-20261208...origin/week6/technical-closure-20261208`, 0 modified, 0 untracked) |

## 2. GitHub Actions CI Run `48750991692` (Reference V5 Run)

- **Workflow URL:** https://github.com/vietmaiquoc2k5-max/DACN_NCKH/actions/runs/48750991692
- **Head Branch / SHA:** `week6/technical-closure-20261208` / `ad1a92f926b9cc3c7a003ab6f33d1b71d73b9a99`
- **Overall Status / Conclusion:** `completed` / `success` (`created_at: 2026-12-11T09:06:48Z`)
- **Job `149866409725` (`test`, `ubuntu-latest`):**
  - Steps 1–5 (`Set up job`, `Checkout code`, `Set up Python 3.10`, `Install FFmpeg`, `Install dependencies`): `completed/success`
  - Step 6 (`Run Video Audit & Poisson CI Unit Tests`): `completed/success`
  - Step 7 (`Run Temporal Verifier & Event Eval Unit Tests`): `completed/success`
  - Step 8 (`Run Pytest Suite (Scheduler, Detector, ONNX, Camera, API)`): `completed/success`
  - Step 9 (`Run Week 6 EOF, Parity, and Guard Suite`): `completed/success`
  - Steps 17–19 (Cleanup/Complete): `completed/success`
- **Access Note:** Anonymous REST endpoint `/actions/runs/{id}/jobs` exposes step-level status/conclusion; raw console stdout zip (`/logs`) requires authenticated/admin PAT (not fetched). Local execution of CI Steps 6–9 and broad suite on Windows was recorded cleanly into `raw/ci_step*.log` and `raw/broad_pytest.log`.

## 3. V5 Delta Summary Inspected (`37fc9b38..ad1a92f9`)

- V5 modified `scripts/week6/run_export_parity_and_bench.py`, `tests/test_week6_export_parity_unit.py`, `scripts/verify_week7_rtsp_metrics.py`, and `scripts/train_benchmarks.py`, and archived `reports/audits/week6/week6_closure_v5_20261211T082124Z/`.
- No unauthorized modifications to `datasets/`, GT manifests, reviewer records, or historical checkpoints were introduced.
