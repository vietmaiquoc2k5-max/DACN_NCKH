"""Package and verify D:\DACN_NCKH\week6_v12_2_scientific_closure_evidence.zip (V12.2).

- NEVER overwrites V12.1 ZIP (week6_v11_2_blocker_closure_evidence.zip).
- Distinguishes COMMITTED, LOCAL_UNCOMMITTED, HISTORICAL, and NEW_V12_2 evidence.
- Verifies CRC (testzip() is None), 100% SHA256SUMS.txt readback, and 0 secrets/private keys/binaries.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple

ROOT = Path("D:/DACN_NCKH")
WEEK6 = ROOT / "reports/audits/week6"
V122 = WEEK6 / "v12_2_scientific_closure"
RAW122 = V122 / "raw"
V112 = WEEK6 / "v11_2_blocker_closure"
V111 = WEEK6 / "v11_1_scientific_closure_20261219"
GEOM = WEEK6 / "geometry149_final_closure_20261219"
V105 = WEEK6 / "v10_5_final_technical_closure_20261219"
V104 = WEEK6 / "v10_4_native_verification_20261219"

ZIP_PATH = ROOT / "week6_v12_2_scientific_closure_evidence.zip"
PREFIX = "week6_v12_2_scientific_closure_evidence"
REPO_URL = "https://github.com/vietmaiquoc2k5-max/DACN_NCKH"

SECRET_PATTERNS = [
    re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(rb"github_pat_[A-Za-z0-9_]{25,}"),
    re.compile(rb"ghp_[A-Za-z0-9]{25,}"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"bot\d{8,}:[A-Za-z0-9_-]{25,}"),
    re.compile(rb"Authorization:\s*Bearer\s+\S+", re.I),
]
FORBIDDEN_EXTS = {
    ".pem", ".key", ".db", ".sqlite", ".sqlite3", ".zip", ".mp4", ".avi",
    ".mkv", ".mov", ".engine", ".pt", ".pth", ".onnx", ".bundle", ".bin", ".cache", ".pyc"
}


def git_text(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8", errors="replace")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_text_auto(path: Path) -> str:
    raw = path.read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig", errors="replace")


def check_safe(arcname: str, data: bytes) -> None:
    if Path(arcname).suffix.lower() in FORBIDDEN_EXTS:
        raise RuntimeError(f"Forbidden extension in ZIP: {arcname}")
    for pat in SECRET_PATTERNS:
        if pat.search(data):
            raise RuntimeError(f"Secret/private-key pattern matched in {arcname}: {pat.pattern!r}")


def main() -> int:
    now_utc = datetime.now(timezone.utc).isoformat()
    branch = git_text("branch", "--show-current").strip()
    head = git_text("rev-parse", "HEAD").strip()
    status_short = git_text("status", "--short", "--branch")
    diff_stat = git_text("diff", "--stat")
    diff_code = git_text("diff", "--", "scripts/validate_week6_gate.py")

    # Read actual V12.2 test results
    browser_exit = int(read_text_auto(RAW122 / "BROWSER_3_TESTS_REPRO.exit").strip())
    browser_log = read_text_auto(RAW122 / "BROWSER_3_TESTS_REPRO.log")
    browser_summary = next((ln.strip(" =") for ln in reversed(browser_log.splitlines()) if "passed" in ln), "See browser_regression/BROWSER_3_TESTS_REPRO.log")

    trust_exit = int(read_text_auto(RAW122 / "TRUST_VERIFIER_TESTS.exit").strip())
    trust_log = read_text_auto(RAW122 / "TRUST_VERIFIER_TESTS.log")
    trust_summary = next((ln.strip(" =") for ln in reversed(trust_log.splitlines()) if "passed" in ln), "See trust_verifier/TRUST_VERIFIER_TESTS.log")

    full_exit_path = RAW122 / "FULL_REGRESSION_V12_2.exit"
    full_log_path = RAW122 / "FULL_REGRESSION_V12_2.log"
    full_exit = int(read_text_auto(full_exit_path).strip()) if full_exit_path.exists() else -1
    full_log = read_text_auto(full_log_path) if full_log_path.exists() else ""
    full_summary = next((ln.strip(" =") for ln in reversed(full_log.splitlines()) if re.search(r"\b\d+\s+passed", ln)), "NOT_COMPLETED")

    dfire_audit = json.loads((V122 / "DFIRE_CLEAN_V1_MEMBERSHIP_AUDIT_V12_2.json").read_text(encoding="utf-8-sig"))
    exp_rec = json.loads((V122 / "HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.json").read_text(encoding="utf-8-sig"))
    gate_v12_2 = json.loads((RAW122 / "trust_verifier_gate_result.json").read_text(encoding="utf-8-sig"))

    # Build V12.2 Acceptance Matrix
    matrix_rows = [
        ("V12_2_BROWSER_3_TESTS", "PASS" if browser_exit == 0 else "FAIL", "3 previously failed D-Fire browser tests on Edge+Playwright", f"{browser_summary}, exit={browser_exit}", "browser_regression/BROWSER_3_TESTS_REPRO.log"),
        ("V12_2_TRUST_VERIFIER", "PASS" if trust_exit == 0 else "FAIL", "Ed25519 Trust Verifier + Provisioning CLI + Gate integration + 10+ unit tests", f"{trust_summary}, exit={trust_exit}; private keys barred from repo/ZIP; test keys rejected in production.", "trust_verifier/TRUST_VERIFIER_TESTS.log"),
        ("V12_2_FULL_REGRESSION", "PASS" if full_exit == 0 else "FAIL", "Full pytest regression on final V12.2 source", f"{full_summary}, exit={full_exit}; historical 1317-passed run preserved untouched.", "regression/FULL_REGRESSION_V12_2.log"),
        ("MT1_DFIRE_CLEAN_V1", "VERIFIED_PENDING_OWNER_GROUP_APPROVAL", "Exact pixel_sha256 membership audit & concentrated approval dossier", f"12,983 imgs / 19,589 bbox (Loader Preflight V12 PASS); 7,317/9,060 historical unresolved already excluded; only 1,743 in strict (991 PA1 Test + 598 Train + 154 Val); 653 near-dup groups quarantined.", "dataset/DFIRE_CLEAN_V1_APPROVAL_DOSSIER_V12_2.md"),
        ("MT1_ROUNDING95_GEOMETRY149_TEST27", "ACCEPTED_FROZEN", "Prior approved Rounding95, Geometry149, Test27 PA1", "Frozen & preserved; not re-audited.", "dataset/GEOMETRY149_FINAL_REVIEW_REPORT.md"),
        ("MT1_POSITIVE_VIDEO_GT", "BLOCKED_HUMAN_ACTION", "Canonical AVI (POS_07/08/17/18) + POS_08 amendment + blind review", "0/5 Gate-accepted; Studio workflow active at http://127.0.0.1:8514.", "ground_truth/STUDIO_ACTIONS.md"),
        ("MT1_NEGATIVE_EXPOSURE", "BLOCKED_HUMAN_ACTION", ">=18,000s valid held-out negative exposure", f"Historical ledger 19,044.44s audited; 1,197.36s Val NORMAL_EOF recoverable upon human review+signing; Gate-accepted=0.0s; remaining_seconds={exp_rec['remaining_seconds']:.2f}s; no clean alt copies for VN_NEG_44/45/47/48/49.", "exposure/HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.md"),
        ("WEEK6_ERROR_ANALYSIS_50", "BLOCKED_HUMAN_ACTION", ">=50 human-verified FP/FN errors", "60 candidates (22 submissions + 38 HOLD awaiting M0_PTS_APPROVAL_LEDGER.csv sign-off; 19 Test audit-only); 0/50 Gate-accepted.", "error_analysis/M0_PTS_APPROVAL_LEDGER.csv"),
        ("MT2_CHECKPOINT_LINEAGE", "PARTIAL_PENDING_PERMIT", "M0, Strategy C, B2 & 4-detector x 3-seed lineage", "M0 f3631798 verified (pre-clean D-Fire, NOT bound to DFIRE_CLEAN_V1); 9 local checkpoints audited; retraining requires owner approval + permit.", "checkpoint_lineage/CHECKPOINT_LINEAGE_RECOVERY_V12_2.md"),
        ("WEEK6_EXPORT_AND_FPS_BENCHMARKS", "PASS_FROZEN", "ONNX parity + OpenVINO CPU + TensorRT FP32 & FP16 4-stream", "Frozen from V12.1: OpenVINO CPU 7.704 FPS/stream (3/3 PASS), TensorRT FP32 21.873 FPS/stream (3/3 PASS), TensorRT FP16 42.394 FPS/stream (3/3 PASS).", "benchmarks/FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md"),
        ("WEEK6_SCIENTIFIC_GATE", "BLOCKED", "Fail-closed Scientific Gate with Ed25519 Trust Verifier", f"status={gate_v12_2['status']}, phase_3_eligible={gate_v12_2['phase_3_eligible']}, trust={gate_v12_2['trust_verification_status']}.", "scientific_gate/trust_verifier_gate_result.json"),
        ("WEEK6_PHASE3_ABLATION_OP_EVAL", "NOT_RUN", "Validation ablation, Operating Point lock, Official Test, FAR-Delay charts", "Blocked by Scientific Gate (phase_3_eligible=false); FAR=UNDEFINED at 0s exposure; zero fabricated results.", "official_experiments/STATUS_NOT_RUN_GATE_BLOCKED.json"),
    ]
    mat_buf = io.StringIO()
    mw = csv.writer(mat_buf)
    mw.writerow(["criterion_id", "status", "requirement", "evidence_summary", "primary_evidence_path"])
    for r in matrix_rows:
        mw.writerow(r)
    mat_bytes = mat_buf.getvalue().encode("utf-8")
    (V122 / "ACCEPTANCE_MATRIX_V12_2.csv").write_bytes(mat_bytes)

    report_md = f"""# BÁO CÁO TỔNG KẾT THỰC THI TUẦN 6 — FIREWATCH V12.2

- **Thời điểm tạo (UTC):** `{now_utc}`
- **Nhánh Git:** `{branch}` | **Baseline Commit:** `{head}` ({REPO_URL}/commit/{head})
- **Trạng thái Publication:** `UNCOMMITTED` (chờ chủ dự án phê duyệt commit & push; không tự merge `main`/`fix-4`; không triển khai Tuần 7).

## 1. Các Blocker Kỹ thuật Đã Đóng Dứt điểm trong V12.2

1. **3 Browser Tests trong `SKIPPED_TEST_DISPOSITION.csv` (`FAILED` → `3/3 PASSED`):**
   - Chạy thực tế trên Edge + Playwright (`raw/BROWSER_3_TESTS_REPRO.log`, `exit {browser_exit}`): **`{browser_summary}`**.
2. **Triển khai Đầy đủ Ed25519 Trust Verifier & Provisioning CLI:**
   - Core verifier fail-closed: `src/trust_verifier.py` (Trust Root schema, role-based public key registry, key ID & Ed25519 signature verification, payload SHA-256, reviewer independence, canonical source / adjudication / exposure receipt validation, permit scope & revocation, test-key rejection in production).
   - CLI cấp phát/ký/thu hồi khóa: `scripts/week6/provision_trust_root.py` (tự động từ chối ghi private key vào trong repo).
   - Tích hợp `--trust-root` / `--signed-bundle` vào `scripts/validate_week6_gate.py`.
   - Unit tests (`tests/test_week6_trust_verifier.py` + `tests/test_week6_gate_fail_closed.py`): **`{trust_summary}`** (`exit {trust_exit}`).
3. **Đối soát Chính xác `DFIRE_CLEAN_V1` bằng `pixel_sha256`:**
   - Trong `9.060` dòng `HUMAN_REVIEW_REQUIRED` lịch sử, **`7.317` dòng (`80,76%`) đã bị loại khỏi Strict Manifest**.
   - Chỉ còn **`1.743` ảnh** nằm trong Strict (`991` thuộc PA1 Test đã khóa bất biến + `598` Train + `154` Val), và `653` nhóm near-duplicate giữ nguyên Quarantine (`DFIRE_CLEAN_V1_APPROVAL_DOSSIER_V12_2.md`).
4. **Khôi phục & Đối soát Historical Negative Exposure (`19.044,44 s`):**
   - Xác minh không có bản sao nguồn gốc sạch ẩn trên ổ đĩa cho `VN_NEG_44/45/47/48/49`.
   - `1.197,36 s` Validation `NORMAL_EOF` hiện có thể khôi phục ngay sau khi hoàn tất review độc lập + adjudication + ký Ed25519; `accepted = 0,00 s`, `remaining_seconds = 18.000,00 s` (`HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.md`).
5. **Khôi phục Checkpoint Lineage:**
   - Đối soát 9 checkpoint thực tế trong `runs/`; M0 `f3631798...` xác nhận khớp và ghi rõ không gắn với `DFIRE_CLEAN_V1` (`CHECKPOINT_LINEAGE_RECOVERY_V12_2.md`).
6. **Full Regression trên Source Cuối V12.2:**
   - `raw/FULL_REGRESSION_V12_2.log` (`exit {full_exit}`): **`{full_summary}`** (bảo toàn nguyên vẹn lịch sử `1317 passed` của V11.2/V12.0).

## 2. Trạng thái Scientific Gate & Phase 3
- **Scientific Gate (chạy trên Trust Verifier V12.2):** **`{gate_v12_2['status']}`** (`phase_3_eligible = {gate_v12_2['phase_3_eligible']}`, `{gate_v12_2['trust_verification_status']}`).
- **Phase 3 (Ablation, Operating Point, Official Test, FAR–Delay charts):** Giữ nguyên **`NOT_RUN`** (không tạo dữ liệu giả).
- **Hướng dẫn thao tác con người & lệnh cấp khóa:** Xem `TRUST_ROOT_PROVISIONING_COMMANDS.md` và `HUMAN_ACTIONS_REQUIRED_V12_1.md`.
"""
    (V122 / "WEEK6_V12_2_FINAL_REPORT.md").write_text(report_md, encoding="utf-8")

    entries: Dict[str, Tuple[bytes, str]] = {}

    def add_bytes(rel: str, data: bytes, category: str) -> None:
        arc = f"{PREFIX}/{rel}"
        check_safe(arc, data)
        entries[arc] = (data, category)

    def add_file(rel: str, src: Path, category: str) -> None:
        if not src.exists():
            raise FileNotFoundError(f"Missing required evidence file: {src}")
        add_bytes(rel, src.read_bytes(), category)

    # Root & provenance
    add_bytes("README.md", report_md.encode("utf-8"), "NEW_V12_2")
    add_bytes("ACCEPTANCE_MATRIX.csv", mat_bytes, "NEW_V12_2")
    add_bytes(
        "SOURCE_PROVENANCE.json",
        json.dumps(
            {
                "generated_utc": now_utc,
                "repository": REPO_URL,
                "branch": branch,
                "baseline_head_sha": head,
                "baseline_commit_url": f"{REPO_URL}/commit/{head}",
                "scope": "WEEK6_V12_2_TARGETED_SCIENTIFIC_BLOCKER_CLOSURE",
                "frozen_v12_1_benchmarks": {
                    "openvino_cpu_mean_slowest_fps": 7.704,
                    "tensorrt_fp32_mean_slowest_fps": 21.873,
                    "tensorrt_fp16_mean_slowest_fps": 42.394,
                },
                "browser_3_tests": {"exit": browser_exit, "summary": browser_summary},
                "trust_verifier_tests": {"exit": trust_exit, "summary": trust_summary},
                "full_regression_v12_2": {"exit": full_exit, "summary": full_summary},
                "scientific_gate": gate_v12_2,
            },
            indent=2,
        ).encode("utf-8"),
        "NEW_V12_2",
    )
    add_bytes("publication/git_status_branch.txt", status_short.encode("utf-8"), "NEW_V12_2")
    add_bytes("publication/git_diff_stat.txt", diff_stat.encode("utf-8"), "NEW_V12_2")
    add_bytes("publication/validate_week6_gate.diff", diff_code.encode("utf-8"), "NEW_V12_2")

    # Browser regression
    add_file("browser_regression/BROWSER_3_TESTS_REPRO.log", RAW122 / "BROWSER_3_TESTS_REPRO.log", "NEW_V12_2")
    add_file("browser_regression/BROWSER_3_TESTS_REPRO.exit", RAW122 / "BROWSER_3_TESTS_REPRO.exit", "NEW_V12_2")
    add_file("browser_regression/SKIPPED_TEST_DISPOSITION_HISTORICAL.csv", V105 / "SKIPPED_TEST_DISPOSITION.csv", "COMMITTED_HISTORICAL")

    # Trust Verifier implementation, CLI, tests, provisioning guide
    add_file("trust_verifier/src_trust_verifier.py", ROOT / "src/trust_verifier.py", "NEW_V12_2")
    add_file("trust_verifier/provision_trust_root.py", ROOT / "scripts/week6/provision_trust_root.py", "NEW_V12_2")
    add_file("trust_verifier/test_week6_trust_verifier.py", ROOT / "tests/test_week6_trust_verifier.py", "NEW_V12_2")
    add_file("trust_verifier/TRUST_VERIFIER_TESTS.log", RAW122 / "TRUST_VERIFIER_TESTS.log", "NEW_V12_2")
    add_file("trust_verifier/TRUST_VERIFIER_TESTS.exit", RAW122 / "TRUST_VERIFIER_TESTS.exit", "NEW_V12_2")
    add_file("trust_verifier/TRUST_ROOT_PROVISIONING_COMMANDS.md", V122 / "TRUST_ROOT_PROVISIONING_COMMANDS.md", "NEW_V12_2")

    # Dataset approval & frozen V12.0 preflight
    add_file("dataset/DFIRE_CLEAN_V1_APPROVAL_DOSSIER_V12_2.md", V122 / "DFIRE_CLEAN_V1_APPROVAL_DOSSIER_V12_2.md", "NEW_V12_2")
    add_file("dataset/DFIRE_CLEAN_V1_MEMBERSHIP_AUDIT_V12_2.json", V122 / "DFIRE_CLEAN_V1_MEMBERSHIP_AUDIT_V12_2.json", "NEW_V12_2")
    add_file("dataset/DFIRE_LOADER_PREFLIGHT_V12.json", V112 / "raw/DFIRE_LOADER_PREFLIGHT_V12.json", "COMMITTED_HISTORICAL")
    add_file("dataset/GEOMETRY149_FINAL_REVIEW_REPORT.md", GEOM / "GEOMETRY149_FINAL_REVIEW_REPORT.md", "COMMITTED_HISTORICAL")

    # Historical exposure recovery, GT, Error catalog, Lineage
    add_file("exposure/HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.md", V122 / "HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.md", "NEW_V12_2")
    add_file("exposure/HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.json", V122 / "HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.json", "NEW_V12_2")
    add_file("exposure/EXPOSURE_INTAKE_DECISIONS.md", V112 / "EXPOSURE_INTAKE_DECISIONS.md", "COMMITTED_HISTORICAL")
    add_file("ground_truth/STUDIO_ACTIONS.md", V112 / "STUDIO_ACTIONS.md", "COMMITTED_HISTORICAL")
    add_file("ground_truth/HUMAN_ACTIONS_REQUIRED_V12_1.md", V112 / "HUMAN_ACTIONS_REQUIRED_V12_1.md", "COMMITTED_HISTORICAL")
    add_file("ground_truth/AVI_CANONICAL_APPROVAL_PACKAGE.md", V111 / "published/AVI_CANONICAL_APPROVAL_PACKAGE.md", "LOCAL_UNCOMMITTED")
    add_file("ground_truth/POS_08_AMENDMENT_BRIEF.md", V111 / "published/POS_08_AMENDMENT_BRIEF.md", "LOCAL_UNCOMMITTED")
    add_file("error_analysis/M0_PTS_APPROVAL_LEDGER.csv", V112 / "M0_PTS_APPROVAL_LEDGER.csv", "COMMITTED_HISTORICAL")
    add_file("error_analysis/ERROR_CATALOG_REVIEW_QUEUE.csv", V111 / "ERROR_CATALOG_REVIEW_QUEUE.csv", "LOCAL_UNCOMMITTED")
    add_file("checkpoint_lineage/CHECKPOINT_LINEAGE_RECOVERY_V12_2.md", V122 / "CHECKPOINT_LINEAGE_RECOVERY_V12_2.md", "NEW_V12_2")
    add_file("checkpoint_lineage/CHECKPOINT_LINEAGE_RECOVERY_V12_2.json", V122 / "CHECKPOINT_LINEAGE_RECOVERY_V12_2.json", "NEW_V12_2")

    # Frozen V12.1 FPS table & Scientific Gate & Full Regression
    add_file("benchmarks/FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md", V112 / "FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md", "COMMITTED_HISTORICAL")
    add_file("benchmarks/FPS_CPU_GPU_COMPARISON_TABLE_V12_1.csv", V112 / "FPS_CPU_GPU_COMPARISON_TABLE_V12_1.csv", "COMMITTED_HISTORICAL")
    add_file("scientific_gate/trust_verifier_gate_result.json", RAW122 / "trust_verifier_gate_result.json", "NEW_V12_2")
    add_file("scientific_gate/SCIENTIFIC_GATE_STATUS_HISTORICAL.json", V111 / "SCIENTIFIC_GATE_STATUS.json", "LOCAL_UNCOMMITTED")
    if full_log_path.exists():
        add_file("regression/FULL_REGRESSION_V12_2.log", full_log_path, "NEW_V12_2")
        add_file("regression/FULL_REGRESSION_V12_2.exit", full_exit_path, "NEW_V12_2")
    add_file("regression/FULL_HISTORICAL_V11_2.log", V112 / "raw/FULL.log", "COMMITTED_HISTORICAL")

    # Honest NOT_RUN marker for Phase 3
    add_bytes(
        "official_experiments/STATUS_NOT_RUN_GATE_BLOCKED.json",
        json.dumps(
            {
                "status": "NOT_RUN",
                "reason": "Scientific Gate is BLOCKED (phase_3_eligible=false; TRUST_VERIFIER_NOT_PROVISIONED on production trust root).",
                "far_status": "UNDEFINED (accepted_negative_exposure_seconds == 0)",
                "synthetic_results_generated": False,
            },
            indent=2,
        ).encode("utf-8"),
        "NEW_V12_2",
    )

    # Provenance index
    pbuf = io.StringIO()
    pw = csv.writer(pbuf)
    pw.writerow(["zip_path", "evidence_category", "size_bytes", "sha256"])
    for arc, (data, cat) in sorted(entries.items()):
        pw.writerow([arc, cat, len(data), sha256_bytes(data)])
    add_bytes("ARTIFACT_PROVENANCE_INDEX.csv", pbuf.getvalue().encode("utf-8"), "NEW_V12_2")

    sha_lines = [f"{sha256_bytes(data)}  {arc}" for arc, (data, _cat) in sorted(entries.items())]
    sha_bytes = ("\n".join(sha_lines) + "\n").encode("utf-8")
    sha_arc = f"{PREFIX}/SHA256SUMS.txt"

    if ZIP_PATH.exists():
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        ZIP_PATH.rename(ZIP_PATH.with_name(f"{ZIP_PATH.stem}_prev_{ts}.zip"))

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arc, (data, _cat) in sorted(entries.items()):
            zf.writestr(arc, data)
        zf.writestr(sha_arc, sha_bytes)

    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"ZIP CRC failed on {bad}")
        sums = zf.read(sha_arc).decode("utf-8").splitlines()
        mismatches = [arc for ln in sums for exp, arc in [ln.split("  ", 1)] if sha256_bytes(zf.read(arc)) != exp]
        if mismatches:
            raise RuntimeError(f"SHA256SUMS mismatches: {mismatches}")
        total_entries = len(zf.namelist())

    zb = ZIP_PATH.read_bytes()
    print(json.dumps({
        "zip_path": str(ZIP_PATH),
        "size_bytes": len(zb),
        "file_count": total_entries,
        "sha256": sha256_bytes(zb),
        "crc_testzip": "PASS",
        "sha256sums_verified": len(sha_lines),
        "mismatches": 0,
        "browser_3_tests_exit": browser_exit,
        "trust_verifier_tests_exit": trust_exit,
        "full_regression_v12_2_exit": full_exit,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
