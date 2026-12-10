# FireWatch D-Fire Training Readiness & Preflight Hardening V1.0 Report

**Date (UTC):** 2026-12-10  
**Branch:** `optimization/firewatch-v2`  
**Base Source SHA:** `1c80687ec22a41f5c0b4559f9b912b202341e780`  
**Training Authorized:** `FALSE` (`--dry-run` / `--preflight-only` only; zero `model.train()` calls)

---

## 1. Executive Summary

Hardened preflight, dataset integrity, split/leakage, parent checkpoint provenance, persistent artifact storage, fail-closed execution guard, resource estimation, resume validation, and seed-metric aggregation have been implemented in `src/dfire_training_readiness.py` and `scripts/train_dfire_official.py`.

Running the fail-closed physical preflight against `handoff/week5/manifests/clean_dfire_manifest.json` (`8ff32812724981b59d0f37d9d65a6260531eb3ed2c9c646a8046d1df2a0c6bc6`) and `D:\workspace\DACN_NCKH\datasets\dfire_author_linked_kaggle_v1\data` caught **26 physical `IMAGE_SHA256_MISMATCH` discrepancies** (21 in `train/images/WEB*.jpg`, 5 in `val/images/WEB*.jpg`) that the legacy pilot script missed because it did not recompute physical SHA-256 hashes. Consequently, `preflight_passed` is **`false`** (fail-closed) until those 26 manifest-vs-disk mismatches are audited and resolved under a new approved manifest revision.

---

## 2. Verified Checks Summary

| Check | Status | Key Evidence |
| --- | --- | --- |
| **Dataset Integrity (Task A)** | `FAIL` | 14,956 rows checked (`train=12409`, `val=2547`); `missing_label_sha_in_manifest=0`; **26 `IMAGE_SHA256_MISMATCH`** (`21` train, `5` val `WEB*.jpg` files). |
| **Split & Leakage (Task B)** | `PASS` | Reserved Test verified (`4,306` images); `train_val_sha_overlap=0`, `train_test_sha_overlap=0`, `val_test_sha_overlap=0`, `source_group_overlap=0`, `scene_group_overlap=0`, intra-split duplicates `0`. |
| **Human Review & FireSmokeLabeler (Task C)** | `ISOLATION_PROPOSED` | Two reviewers confirmed `39/39` `SAME_SOURCE` (`posVideo7.876` vs `testpos03.819`, 0 disagreement). Full source-group counts on disk: `110` train frames (`posVideo7.876*`) and `65` val frames (`testpos03.819*`). Proposal: quarantine all 175 frames in any future VN/FireSmokeLabeler cohort revision. Neither VN nor FireSmokeLabeler is in the D-Fire training cohort. |
| **Parent Checkpoints (Task D)** | `VERIFIED_OFFICIAL_PARENT` | `yolov8n.pt`: `6,549,796` bytes, SHA-256 `f59b3d833e2ff32e194b5bb8e08d211dc7c5bdf144b90d2c8412c47ccfc83b36`; `yolo11n.pt`: `5,613,764` bytes, SHA-256 `0ebbc80d4a7680d14987a577cd21342b65ecfd94632bd9a8da63ae6417644ee1`. Legacy `best.pt` (`b9163379...`) explicitly forbidden and unchanged. |
| **Persistent Storage (Task E)** | `HARDENED` | Configured root `D:\workspace\FIREWATCH_TRAINING_ARTIFACTS\runs\<run_id>\...`; rejects paths inside `%TEMP%` and duplicate `run_id`. |
| **Execution Guard (Task F)** | `FAIL_CLOSED` | Defaults to `--dry-run`; `--execute` blocked without `APPROVED` JSON matching `config_sha256` and `preflight_passed=True`. |
| **Environment Readiness (Task H)** | `WARN_DEPENDENCY_MISMATCH` | Python `3.11.9`, CUDA `12.6` (`NVIDIA GeForce RTX 3060 Laptop GPU`, `torch 2.7.1+cu126`). `pip check` exited `1` (`humanfriendly 10.0 requires pyreadline3, which is not installed.`), and runtime `numpy==2.4.6` conflicts with `requirements-training.txt` (`numpy>=1.24.0,<2.0.0`). |
| **Resource Estimate (Task I)** | `SUFFICIENT_DISK` | 6 runs × 50 epochs (`save_period=1`) = `312` checkpoints (`~5.46 GB`); `D:` has `133.34 GB` free. Historical pilot temp dir is gone (`PILOT_ARTIFACT_NOT_RECOVERABLE`); historical reference cites `~30.35 h` total. |

---

## 3. Remaining Blockers Before Any Official Training Authorization

1. **Dataset SHA-256 Mismatch (26 files):** Re-audit the 26 `WEB*.jpg` files in `D:\workspace\DACN_NCKH\datasets\dfire_author_linked_kaggle_v1\data` whose physical SHA-256 differs from `clean_dfire_manifest.json` (`8ff32812...`). Do not bypass hash checks.
2. **Dependency Alignment:** Resolve `pip check` (`pyreadline3` for `humanfriendly`) and reconcile `numpy==2.4.6` vs `requirements-training.txt` (`numpy<2.0.0`).
3. **Human Sign-Off:** Obtain signed approval JSON from `configs/training/dfire_approval_template.json` matching `config_sha256` before unlocking `--execute`.
4. **Scientific Gate:** Remains `BLOCKED` (`phase_3_eligible=false`, `OP=PROVISIONAL`, `MT5=PARTIAL`, `Telegram=DEFERRED_BY_USER`).

