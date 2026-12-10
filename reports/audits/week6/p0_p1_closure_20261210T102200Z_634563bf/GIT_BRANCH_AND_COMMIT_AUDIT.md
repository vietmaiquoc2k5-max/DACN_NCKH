# Git Branch & Commit Audit

- **Run ID:** `week6_p0_p1_closure_20261210T102200Z_634563bf`
- **Repository:** `https://github.com/vietmaiquoc2k5-max/DACN_NCKH` (`origin`)
- **Workspace Active Branch / HEAD:** `fix/week6-eof-auditor-closure-20261208` at `634563bfda03fab08ad61f78ff5e038177b9d67f` (working tree clean before/during audit)
- **Status:** `VERIFIED` (direct `git fetch origin --prune`, `git rev-parse`, `git merge-base`, `git rev-list`)
- **Commands & Exit Codes:**
  - `git fetch origin --prune` -> `exit 0`
  - `git rev-parse HEAD origin/main origin/fix/week6-eof-auditor-closure-20261208 origin/audit/week6-human-review-20261206 origin/optimization/firewatch-v2 origin/week6/technical-closure-20261208` -> `exit 0`
  - `git merge-base` / `git rev-list --left-right --count` -> `exit 0`

## 1. Live Verified Branch Matrix (vs `origin/main` `469992308dae646d37ae2036fb9741ec5338d02e`)

| Branch | Verified HEAD SHA | Merge-Base vs `origin/main` | Behind `origin/main` | Ahead of `origin/main` | Scope / Notes |
|---|---|---|---:|---:|---|
| `origin/main` | `469992308dae646d37ae2036fb9741ec5338d02e` | `469992308dae646d37ae2036fb9741ec5338d02e` | `0` | `0` | Merged `audit/week6-human-review-20261206` (`1e4dddee`); **lacks** Linux OpenCV/webcam CI fix -> CI run `48039929536` `failure` |
| `origin/fix/week6-eof-auditor-closure-20261208` *(HEAD)* | `634563bfda03fab08ad61f78ff5e038177b9d67f` | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `20` | `36` | EOF auditor closure + Gate/ablation/export hardening + Codex audit packs (`+15` commits `3fb01797..634563bf` on top of `43492525`); CI run `48517860650` `success` |
| `origin/audit/week6-human-review-20261206` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `e1a48f2a4e7cb922f0e37fb5abbabcc825489d2d` | `28` | `0` | Already merged in `main`; holds 60-case blind worksheets (`reviewer_1_blind_worksheet.csv`, `reviewer_2_blind_worksheet.csv`, `adjudication_master_template.csv`) |
| `origin/optimization/firewatch-v2` *(UPDATED)* | `2938ba1a790cd396c14768165defae556a407c63` | `5bebec60323445f3970b367fc8889eb4d314c1d0` | `7` | `15` | **Advanced `+6` commits past prior `b33072b1`** (`7a8577ff..2938ba1a`): V2.3 CUDA micro-batching + V1.3/V1.4 D-Fire training-readiness cohort/near-dup guards |
| `origin/week6/technical-closure-20261208` | `3c22e125d2786d1590feb8918c1c9d0e1740ff29` | `3f9ee7d8858c18059e56915224c8f3715382bdb3` | `20` | `23` | Earlier Week 6 technical closure snapshot (`fix/week6` extends this lineage + Linux CI & forensic packs) |

## 2. Recent Commits Verified on Active Branches
- **Recent on `fix/week6-eof-auditor-closure-20261208` (`634563bf`):**
  - `634563bf`: `audit(week6): publish post-forensic blocker closure review`
  - `d881c6b6`: `audit(week6): publish video forensic acceptance evidence`
  - `a127fd78`: `audit(week6): publish human review forensic evidence`
  - `ae30901a`: `audit(week6): publish blocker execution v2 evidence`
  - `5b81e5e2`: `audit(week6): publish final blocker closure evidence`
  - `6e13ea0b`: `audit(week6): publish evidence rerun summary`
- **Recent `+6` commits on `origin/optimization/firewatch-v2` beyond `b33072b1` (`2938ba1a`):**
  - `2938ba1a`: `docs(training): link V1.4 cohort options and regression in receipt`
  - `a85ba56f`: `docs(training): add V1.4 cohort resolution options A/B and mock execution evidence`
  - `5c424403`: `chore(training): add mock execution pipeline contract and V1.4 tests`
  - `aecdd265`: `docs(training): record V1.3 frozen-source evidence and near-dup cluster summary`
  - `a613cad5`: `chore(training): fail-closed missing manifest in drift guard and mock in dry-run tests`
  - `7a8577ff`: `chore(training): freeze V1.3 source for near-dup clustering, working copy, and drift guard`

## 3. Integration & Cherry-Pick Guidance (No Merge/Rebase Performed)
- Do **NOT** blindly `git merge` branches: `fix/week6` (`634563bf`) contains Linux CI fixes (`f6cfc893`/`9aa21e6e`) missing from `main`, while `main` (`46999230`) contains merged `audit/week6-human-review-20261206` blind worksheets, and `optimization/firewatch-v2` (`2938ba1a`) contains V2.3 micro-batching + V1.4 D-Fire cohort guards.
- Integration requires selective engineering integration once P0 human review / MT2 training decisions are locked.
