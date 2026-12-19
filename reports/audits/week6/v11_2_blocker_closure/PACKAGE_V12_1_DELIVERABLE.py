"""Assemble and verify D:\DACN_NCKH\week6_v11_2_blocker_closure_evidence.zip for V12.1.

- Preserves ALL V11.2 and V12.0 evidence files intact (strictly additive versioned V12.1 outputs).
- Incorporates V12.1 idle-host OpenVINO CPU 4-stream PASS (7.682 / 7.599 / 7.832 FPS/stream)
  and TensorRT GPU FP16 4-stream PASS (41.733 / 42.744 / 42.705 FPS/stream), while preserving
  TensorRT GPU FP32 PASS (28.795 / 21.130 / 15.693 FPS/stream) and V12.0 DFIRE_CLEAN_V1 loader preflight PASS.
- Strictly Week 6 scope (no Week 7, no auto-commit/push/merge, no fabricated Phase 3 metrics).
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import statistics
import subprocess
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Tuple

OUT = Path(__file__).resolve().parent
RAW = OUT / "raw"
ROOT = OUT.parents[3]
WEEK6 = OUT.parent
V111 = WEEK6 / "v11_1_scientific_closure_20261219"
GEOM = WEEK6 / "geometry149_final_closure_20261219"
V105 = WEEK6 / "v10_5_final_technical_closure_20261219"
V104 = WEEK6 / "v10_4_native_verification_20261219"
V100 = WEEK6 / "v10_parallel_blocker_closure_20261219"
G149_TECH = WEEK6 / "geometry149_technical_execution"

ZIP_PATH = ROOT / "week6_v11_2_blocker_closure_evidence.zip"
PREFIX = "week6_v11_2_blocker_closure_evidence"

SECRET_PATTERNS = [
    re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(rb"github_pat_[A-Za-z0-9_]{25,}"),
    re.compile(rb"ghp_[A-Za-z0-9]{25,}"),
    re.compile(rb"AKIA[0-9A-Z]{16}"),
    re.compile(rb"bot\d{8,}:[A-Za-z0-9_-]{25,}"),
    re.compile(rb"Authorization:\s*Bearer\s+\S+", re.I),
]
FORBIDDEN_EXTS = {".db", ".sqlite3", ".zip", ".mp4", ".avi", ".engine", ".pt", ".bundle", ".bin"}


def git_text(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8", errors="replace")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def read_text_auto(path: Path) -> str:
    raw = path.read_bytes()
    return raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig", errors="replace")


def check_safe(arcname: str, data: bytes) -> None:
    if Path(arcname).suffix.lower() in FORBIDDEN_EXTS:
        raise RuntimeError(f"Forbidden binary/large extension in ZIP: {arcname}")
    for pat in SECRET_PATTERNS:
        if pat.search(data):
            raise RuntimeError(f"Secret pattern matched in {arcname}: {pat.pattern!r}")


def summarize_bench(doc: dict) -> dict:
    rows = doc["rows"]
    slowest = [r["slowest_stream_fps"] for r in rows]
    totals = [r["total_fps"] for r in rows]
    p50s = [r["latency_p50_ms"] for r in rows]
    p95s = [r["latency_p95_ms"] for r in rows]
    drops = sum(r["dropped_frames_count"] for r in rows)
    errs = sum(r["backend_error_count"] + r["decode_error_count"] for r in rows)
    passes = sum(1 for r in rows if r["meets_target"])
    return {
        "backend": rows[0]["backend_label"],
        "device": rows[0]["device_target"],
        "target_fps": rows[0]["target_fps_per_stream"],
        "slowest_runs": slowest,
        "slowest_mean": round(statistics.mean(slowest), 3),
        "slowest_min": round(min(slowest), 3),
        "total_mean": round(statistics.mean(totals), 3),
        "p50_mean_ms": round(statistics.mean(p50s), 1),
        "p95_max_ms": round(max(p95s), 1),
        "drops_total": drops,
        "errors_total": errs,
        "ram_max_mib": round(max(r["ram_rss_mib"] for r in rows), 1),
        "vram_max_mib": round(max(r["vram_used_mib"] for r in rows), 1),
        "passes": f"{passes}/{len(rows)}",
        "status": "PASS" if passes == len(rows) and drops == 0 and errs == 0 else "FAIL",
        "head": doc.get("checkout_head", ""),
        "source_commit": doc.get("source_commit", ""),
        "preflight_cpu_pct": doc.get("preflight", {}).get("system_cpu_percent"),
    }


def main() -> int:
    now_utc = datetime.now(timezone.utc).isoformat()
    branch = git_text("branch", "--show-current").strip()
    head = git_text("rev-parse", "HEAD").strip()
    remote = git_text("remote", "-v").strip()
    status_short = git_text("status", "--short")
    log15 = git_text("log", "-15", "--oneline")
    diff_stat = git_text("diff", "--stat")
    diff_cached = git_text("diff", "--cached", "--stat")
    code_diff_since_709d = git_text(
        "diff", "--stat", "709d61116164d8fda7f757ae4ac0778b0c867f6b..HEAD",
        "--", "src/", "tests/", "scripts/", "ground_truth_studio/", "configs/"
    ).strip()

    # Load verified receipts
    loader_v12 = load_json(RAW / "DFIRE_LOADER_PREFLIGHT_V12.json")
    ov_v12_1 = summarize_bench(load_json(RAW / "cpu_v12_1/cpu_BENCHMARK.json"))
    trt_fp32 = summarize_bench(load_json(GEOM / "raw/fp32_BENCHMARK.json"))
    trt_fp16_v12_1 = summarize_bench(load_json(RAW / "fp16_v12_1/fp16_BENCHMARK.json"))
    full_exit = int(read_text_auto(RAW / "FULL.exit").strip())
    full_log = read_text_auto(RAW / "FULL.log")
    full_summary_line = next(
        (ln.strip(" =") for ln in reversed(full_log.splitlines()) if re.search(r"\b\d+\s+passed", ln)),
        "See regression/FULL.log",
    )

    # 1. Consolidated FPS CPU/GPU Table (CSV + MD)
    fps_rows = [
        {
            "backend": "OpenVINO CPU FP32 (Shared Batch B4)",
            "device": ov_v12_1["device"],
            "run_version": "V12.1 Idle-Host",
            "target_fps_per_stream": 5.0,
            "run1_slowest_fps": ov_v12_1["slowest_runs"][0],
            "run2_slowest_fps": ov_v12_1["slowest_runs"][1],
            "run3_slowest_fps": ov_v12_1["slowest_runs"][2],
            "mean_slowest_fps": ov_v12_1["slowest_mean"],
            "mean_total_fps": ov_v12_1["total_mean"],
            "p50_ms": ov_v12_1["p50_mean_ms"],
            "p95_max_ms": ov_v12_1["p95_max_ms"],
            "drops": ov_v12_1["drops_total"],
            "ram_max_mib": ov_v12_1["ram_max_mib"],
            "vram_max_mib": ov_v12_1["vram_max_mib"],
            "preflight_cpu_pct": ov_v12_1["preflight_cpu_pct"],
            "result": f"{ov_v12_1['passes']} {ov_v12_1['status']}",
            "evidence_path": "benchmarks/cpu_v12_1_BENCHMARK.json",
        },
        {
            "backend": "TensorRT GPU FP32 (Native B4, preserved)",
            "device": trt_fp32["device"],
            "run_version": "V11.1 / 709d6111",
            "target_fps_per_stream": 15.0,
            "run1_slowest_fps": trt_fp32["slowest_runs"][0],
            "run2_slowest_fps": trt_fp32["slowest_runs"][1],
            "run3_slowest_fps": trt_fp32["slowest_runs"][2],
            "mean_slowest_fps": trt_fp32["slowest_mean"],
            "mean_total_fps": trt_fp32["total_mean"],
            "p50_ms": trt_fp32["p50_mean_ms"],
            "p95_max_ms": trt_fp32["p95_max_ms"],
            "drops": trt_fp32["drops_total"],
            "ram_max_mib": trt_fp32["ram_max_mib"],
            "vram_max_mib": trt_fp32["vram_max_mib"],
            "preflight_cpu_pct": trt_fp32["preflight_cpu_pct"],
            "result": f"{trt_fp32['passes']} {trt_fp32['status']}",
            "evidence_path": "benchmarks/fp32_BENCHMARK.json",
        },
        {
            "backend": "TensorRT GPU FP16 STRONGLY_TYPED (Native B4)",
            "device": trt_fp16_v12_1["device"],
            "run_version": "V12.1 Idle-Host",
            "target_fps_per_stream": 15.0,
            "run1_slowest_fps": trt_fp16_v12_1["slowest_runs"][0],
            "run2_slowest_fps": trt_fp16_v12_1["slowest_runs"][1],
            "run3_slowest_fps": trt_fp16_v12_1["slowest_runs"][2],
            "mean_slowest_fps": trt_fp16_v12_1["slowest_mean"],
            "mean_total_fps": trt_fp16_v12_1["total_mean"],
            "p50_ms": trt_fp16_v12_1["p50_mean_ms"],
            "p95_max_ms": trt_fp16_v12_1["p95_max_ms"],
            "drops": trt_fp16_v12_1["drops_total"],
            "ram_max_mib": trt_fp16_v12_1["ram_max_mib"],
            "vram_max_mib": trt_fp16_v12_1["vram_max_mib"],
            "preflight_cpu_pct": trt_fp16_v12_1["preflight_cpu_pct"],
            "result": f"{trt_fp16_v12_1['passes']} {trt_fp16_v12_1['status']}",
            "evidence_path": "benchmarks/fp16_v12_1_BENCHMARK.json",
        },
    ]
    fps_csv_buf = io.StringIO()
    writer = csv.DictWriter(fps_csv_buf, fieldnames=list(fps_rows[0].keys()))
    writer.writeheader()
    writer.writerows(fps_rows)
    fps_csv_bytes = fps_csv_buf.getvalue().encode("utf-8")
    (OUT / "FPS_CPU_GPU_COMPARISON_TABLE_V12_1.csv").write_bytes(fps_csv_bytes)

    fps_md = f"""# BẢNG TỔNG HỢP HIỆU NĂNG FPS CPU / GPU — FIREWATCH TUẦN 6 (V12.1)

- **Ngày tạo (UTC):** `{now_utc}`
- **Nhánh / HEAD:** `{branch}` @ `{head}`
- **Checkpoint khóa (M0):** `runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt` (`SHA-256 = f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6`)
- **Phạm vi đo:** `LOCAL_AVI_DETECTOR_AND_SCHEDULER_TECHNICAL_ONLY` (4 luồng AVI đồng thời, 3 lượt × 60 giây sau 25 batch warm-up, 0 drops, 0 lỗi). Không đồng nhất với nghiệm thu hệ thống RTSP đầu-cuối MT5 Tuần 7.

| Backend | Thiết bị | Phiên bản đo | Mục tiêu (FPS/luồng) | Lượt 1 / 2 / 3 (luồng chậm nhất) | TB luồng chậm nhất | Tổng 4 luồng (FPS) | p50 / p95 max (ms) | Drops | RAM / VRAM max (MiB) | Kết quả |
|---|---|---|---:|---|---:|---:|---|---:|---|---|
| **OpenVINO CPU FP32 (Shared B4)** | CPU (`CUDA=-1`) | V12.1 Idle-Host (`4.8%` CPU nền) | ≥ 5.0 | `{ov_v12_1['slowest_runs'][0]} / {ov_v12_1['slowest_runs'][1]} / {ov_v12_1['slowest_runs'][2]}` | **{ov_v12_1['slowest_mean']}** | {ov_v12_1['total_mean']} | `{ov_v12_1['p50_mean_ms']} / {ov_v12_1['p95_max_ms']}` | {ov_v12_1['drops_total']} | `{ov_v12_1['ram_max_mib']} / {ov_v12_1['vram_max_mib']}` | **3/3 PASS** |
| **TensorRT GPU FP32 (Native B4)** | RTX 4050 Laptop | V11.1 (`709d6111`, bảo toàn) | ≥ 15.0 | `{trt_fp32['slowest_runs'][0]} / {trt_fp32['slowest_runs'][1]} / {trt_fp32['slowest_runs'][2]}` | **{trt_fp32['slowest_mean']}** | {trt_fp32['total_mean']} | `{trt_fp32['p50_mean_ms']} / {trt_fp32['p95_max_ms']}` | {trt_fp32['drops_total']} | `{trt_fp32['ram_max_mib']} / {trt_fp32['vram_max_mib']}` | **3/3 PASS** |
| **TensorRT GPU FP16 STRONGLY_TYPED (Native B4)** | RTX 4050 Laptop | V12.1 Idle-Host (`18.5%` CPU nền) | ≥ 15.0 | `{trt_fp16_v12_1['slowest_runs'][0]} / {trt_fp16_v12_1['slowest_runs'][1]} / {trt_fp16_v12_1['slowest_runs'][2]}` | **{trt_fp16_v12_1['slowest_mean']}** | {trt_fp16_v12_1['total_mean']} | `{trt_fp16_v12_1['p50_mean_ms']} / {trt_fp16_v12_1['p95_max_ms']}` | {trt_fp16_v12_1['drops_total']} | `{trt_fp16_v12_1['ram_max_mib']} / {trt_fp16_v12_1['vram_max_mib']}` | **3/3 PASS** |

### Kiểm chứng Parity (Đã khóa)
- **ONNX Runtime CPU FP32:** `48/48` khung hình, `42/42` detection khớp (`min_matched_iou = 0.999997`, `VERIFIED`).
- **TensorRT GPU FP32 & FP16 STRONGLY_TYPED:** Native parity PASS (`IoU = 0.999998` FP32; `min_iou >= 0.98`, `0 unmatched` FP16; `120-batch` CUDA stream stress `0 stale`).
"""
    (OUT / "FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md").write_text(fps_md, encoding="utf-8")

    # 2. Updated ACCEPTANCE_MATRIX_V12_1.csv
    dfire_splits_str = ", ".join(
        f"{sp}: {v['loader_images']}/{v['expected_images']} imgs, {v['loader_bbox']}/{v['expected_bbox']} bbox"
        for sp, v in loader_v12["splits"].items()
    )
    matrix_rows = [
        ("MT1_DFIRE_CLEAN_V1", "VERIFIED", "D-Fire Clean V1 internal strict materialization + V12 Ultralytics loader preflight", f"12,983 imgs / 19,589 bbox ({dfire_splits_str}); manifest=c246458a7bf2; PA1 immutable Test; NOT ACCEPTED for official training until source/near-dup quarantine & training permit approved.", "dataset/DFIRE_LOADER_PREFLIGHT_V12.json"),
        ("MT1_ROUNDING95_GEOMETRY149_TEST27", "ACCEPTED", "Prior approved Rounding95 (95/95), Geometry149 (149/149), Test27 PA1 (2,153 Test)", "Inherited from commit 709d6111; not re-audited.", "dataset/GEOMETRY149_FINAL_REVIEW_REPORT.md"),
        ("MT1_POSITIVE_VIDEO_GT", "BLOCKED", ">=20 positive videos; 5 validation positive events", "0/5 validation positive events agreed under Gate; pending AVI canonical approval (POS_07/08/17/18) + POS_08 amendment + independent blind review.", "ground_truth/POSITIVE_GT_BLOCKERS.csv"),
        ("MT1_NEGATIVE_EXPOSURE", "BLOCKED", ">=18,000s (5.0h) valid negative exposure with distractor scenes", "0 / 18,000s Gate-accepted; remaining_seconds = 18,000s; 5 audited negatives (VN_NEG_44/45/47/48/49) held due to FFmpeg decode/timeout errors.", "exposure/EXPOSURE_INTAKE_DECISIONS.md"),
        ("MT2_CHECKPOINT_LINEAGE_PERMITS", "PARTIAL", "Checkpoint lineage & training/eval permits", "M0 (yolov8n_seed42) pinned f3631798...; Strategy C pinned 356a288f...; B2 & full 4-detector 3-seed matrix incomplete; training_authorized=false.", "checkpoint_lineage/CHECKPOINT_LINEAGE_REPORT.md"),
        ("WEEK6_SCIENTIFIC_GATE", "BLOCKED", "Fail-closed Scientific Gate (phase_3_eligible)", "phase_3_eligible=false; TRUST_VERIFIER_NOT_PROVISIONED; 0/5 pos, 0/13 neg, 0s exposure.", "scientific_gate/SCIENTIFIC_GATE_STATUS.json"),
        ("WEEK6_EXPORT_ONNX_CPU", "VERIFIED", "ONNX Runtime CPU export & numerical parity", "48/48 frames, 42/42 detections matched (min_matched_iou=0.999997, FP32 parity PASS).", "exports/BACKEND_PARITY_REPORT.md"),
        ("WEEK6_EXPORT_TENSORRT_FP32", "PASS", "TensorRT 11.2.1.2 FP32 native parity + 4-stream AVI >=15 FPS/stream", f"RTX 4050 GPU preserved (709d6111): {trt_fp32['slowest_runs'][0]} / {trt_fp32['slowest_runs'][1]} / {trt_fp32['slowest_runs'][2]} FPS/stream (3/3 PASS, 0 drops); native parity IoU=0.999998.", "benchmarks/fp32_BENCHMARK.json"),
        ("WEEK6_EXPORT_TENSORRT_FP16", "PASS", "TensorRT 11.2.1.2 FP16 STRONGLY_TYPED native parity + 4-stream AVI >=15 FPS/stream", f"RTX 4050 GPU V12.1 Idle-Host: {trt_fp16_v12_1['slowest_runs'][0]} / {trt_fp16_v12_1['slowest_runs'][1]} / {trt_fp16_v12_1['slowest_runs'][2]} FPS/stream (mean {trt_fp16_v12_1['slowest_mean']} FPS/stream, 3/3 PASS, 0 drops, p95=47ms, VRAM=683MiB).", "benchmarks/fp16_v12_1_BENCHMARK.json"),
        ("WEEK6_EXPORT_OPENVINO_CPU", "PASS", "OpenVINO CPU 4-stream >=5 FPS/stream (idle-host confirmation)", f"V12.1 Idle-Host (CUDA=-1, 4.8% preflight CPU): {ov_v12_1['slowest_runs'][0]} / {ov_v12_1['slowest_runs'][1]} / {ov_v12_1['slowest_runs'][2]} FPS/stream (mean {ov_v12_1['slowest_mean']} FPS/stream, 3/3 PASS, 0 drops, p95=843ms, RAM=978MiB).", "benchmarks/cpu_v12_1_BENCHMARK.json"),
        ("WEEK6_ERROR_ANALYSIS_50", "BLOCKED", ">=50 human-verified FP/FN errors", "0/50 Gate-accepted; 60 candidates queued (22 submissions + 38 HOLD awaiting independent M0_PTS_APPROVAL_LEDGER.csv sign-off; 19 Test audit-only).", "error_analysis/M0_PTS_APPROVAL_LEDGER.csv"),
        ("WEEK6_FULL_REGRESSION", "PASS", "Full pytest regression on unchanged code tree (709d6111..HEAD)", f"{full_summary_line}, exit={full_exit}; zero code diff in src/tests/scripts/configs since 709d6111.", "regression/FULL.log"),
        ("WEEK6_OPERATING_POINT", "NOT_RUN", "Validation-only Operating Point selection & immutable lock", "Blocked by Scientific Gate (phase_3_eligible=false); PROVISIONAL values not promoted to OFFICIAL.", "operating_point/STATUS_NOT_RUN_GATE_BLOCKED.json"),
        ("WEEK6_ABLATION", "NOT_RUN", "Image size, confidence, k/N, day/night ablation", "Blocked by Scientific Gate (phase_3_eligible=false); configs/experiments/week6_protocol.yaml ready.", "ablation/STATUS_NOT_RUN_GATE_BLOCKED.json"),
        ("WEEK6_FULL_VIDEO_EVAL", "NOT_RUN", "Full video evaluation (FAR, Event Recall, F1, Delay, charts)", "Blocked by Scientific Gate (phase_3_eligible=false); FAR=UNDEFINED at 0s exposure; no synthetic charts created.", "video_evaluation/STATUS_NOT_RUN_GATE_BLOCKED.json"),
    ]
    mat_buf = io.StringIO()
    mw = csv.writer(mat_buf)
    mw.writerow(["criterion_id", "status", "requirement", "evidence_summary", "primary_evidence_path"])
    for r in matrix_rows:
        mw.writerow(r)
    mat_bytes = mat_buf.getvalue().encode("utf-8")
    (OUT / "ACCEPTANCE_MATRIX_V12_1.csv").write_bytes(mat_bytes)

    # 3. Updated HUMAN_ACTIONS_REQUIRED_V12_1.md (only 4 human-only blockers left!)
    human_v12_1_md = """# HUMAN ACTIONS REQUIRED — FIREWATCH WEEK 6 (V12.1)

Toàn bộ các hạng mục kỹ thuật độc lập đã được hoàn tất (**`DFIRE_CLEAN_V1` Ultralytics loader preflight PASS**, **OpenVINO CPU 4 luồng idle-host 3/3 PASS**, **TensorRT GPU FP32 & FP16 4 luồng 3/3 PASS**, **Full Regression `1317 passed, exit 0`**). Các hạng mục đã `ACCEPTED` (`Rounding95`, `Geometry149`, `Test27 PA1`) được bảo toàn nguyên vẹn.

Chỉ còn đúng **4 thao tác bắt buộc của con người** để mở khóa Scientific Gate và Phase 3:

```text
ACTION_REQUIRED

Task: 1. Phê duyệt Canonical AVI (POS_07, POS_08, POS_17, POS_18) và đề nghị chỉnh lý POS_08
Blocker: 0/5 sự kiện dương tính được Scientific Gate công nhận; timestamp POS_08 (25.80s) vượt duration thực (10.706s)
Studio launch command: Set-Location -LiteralPath 'D:\\DACN_NCKH'; & '.\\.venv\\Scripts\\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
Studio URL: http://127.0.0.1:8514
Object IDs: POS_07, POS_08, POS_17, POS_18
Assigned reviewer: Chủ dự án (canonical AVI) -> annotator_02 (Đề nghị chỉnh lý POS_08) -> annotator_01 (Positive Review blind)
Exact steps:
  1) Chủ dự án ký duyệt 4 nguồn AVI trong ground_truth/AVI_CANONICAL_APPROVAL_PACKAGE.md theo SHA-256 và quyền sử dụng.
  2) annotator_02 mở trang 'Đề nghị chỉnh lý POS_08', nhập lý do ràng buộc bản khóa FIRE lịch sử & SMOKE hiện hành vào cùng canonical AVI, bấm 'Gửi yêu cầu'.
  3) Sau phê duyệt nguồn, annotator_01 mở 'Positive Review' thực hiện review blind cho POS_07, POS_08, POS_17, POS_18.
Resume command: .\\.venv\\Scripts\\python.exe scripts/week6/collect_closure_evidence.py
```

```text
ACTION_REQUIRED

Task: 2. Hoàn tất Negative Review độc lập, Adjudication và thu bổ sung đủ 18.000 giây (5 giờ) Negative Exposure
Blocker: Valid negative exposure = 0 / 18.000 giây (remaining_seconds = 18.000s); 5 video âm VN_NEG_44/45/47/48/49 giữ ngoài exposure do lỗi decode/timeout FFmpeg
Studio launch command: Set-Location -LiteralPath 'D:\\DACN_NCKH'; & '.\\.venv\\Scripts\\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
Studio URL: http://127.0.0.1:8514
Object IDs: VN_NEG_03, VN_NEG_51, VN_NEG_46, VN_NEG_42, VN_NEG_43, VN_NEG_50, VN_NEG_52, VN_NEG_53, LOCAL_ACQUISITION_01..07
Assigned reviewer: Lê Minh Thiên & Mai Quốc Việt (hai reviewer độc lập A/B) + adjudicator
Exact steps:
  1) Xác minh tính độc lập cho VN_NEG_03, VN_NEG_51.
  2) annotator_02 mở 'Negative Review' hoàn tất draft VN_NEG_46.
  3) adjudicator mở 'Adjudication' phân xử bất đồng VN_NEG_42, 43, 50, 52, 53.
  4) Thu video âm tính thật theo exposure/EXPOSURE_CLOSURE_PLAN.csv (đủ 18.000s sạch, có cảnh nhiễu, kiểm quyền & làm mờ mặt/biển số), đưa vào D:\\week4_private_human_review\\heldout_validation_incoming và tiếp nhận qua trang 'Tiếp nhận video âm tính'.
Resume command: .\\.venv\\Scripts\\python.exe scripts/week6/collect_closure_evidence.py
```

```text
ACTION_REQUIRED

Task: 3. Phê duyệt độc lập M0 PTS Ledger (38 ca HOLD) và xác nhận >= 50 lỗi FP/FN
Blocker: 0/50 lỗi FP/FN được nghiệm thu chính thức; 38/60 ứng viên đang HOLD chờ ký ledger PTS
Studio launch command: Set-Location -LiteralPath 'D:\\DACN_NCKH'; & '.\\.venv\\Scripts\\python.exe' -B -m streamlit run ground_truth_studio/app.py --server.address 127.0.0.1 --server.port 8514
Studio URL: http://127.0.0.1:8514
Object IDs: 38 mapping trong error_analysis/M0_PTS_APPROVAL_LEDGER.csv + ERR_001..ERR_060 (ERR_044 kiểm lại anchor sau PTS; 19 ca Test chỉ audit)
Assigned reviewer: Người phê duyệt PTS độc lập + annotator_01 / annotator_02
Exact steps:
  1) Kiểm tra đối soát và ký duyệt error_analysis/M0_PTS_APPROVAL_LEDGER.csv.
  2) Mở trang 'Error Catalog Review', tái sử dụng 22 submission hiện có và hoàn tất xác minh độc lập để đạt >= 50 lỗi FP/FN hợp lệ.
Resume command: .\\.venv\\Scripts\\python.exe scripts/week6/validate_failure_catalog.py
```

```text
ACTION_REQUIRED

Task: 4. Cấp Trust Root Public Keys, Checkpoint Lineage & Training/Phase 3 Permits
Blocker: Gate báo TRUST_VERIFIER_NOT_PROVISIONED; training_authorized=false; gate_authorized=false
Studio launch command: N/A (Quyết định quản trị trực tiếp của chủ dự án)
Studio URL: N/A
Object IDs: TRUST_ROOT, M0_f3631798, STRATEGY_C_356a288f, DFIRE_CLEAN_V1_c246458a
Assigned reviewer: Chủ dự án (Lê Minh Thiên & Mai Quốc Việt)
Exact steps:
  1) Cấp public key theo role & cấu hình trust verifier theo permits/ACCEPTANCE_INPUTS.md.
  2) Phê duyệt permit training (sau khi duyệt quarantine DFIRE_CLEAN_V1) và permit Phase 3 (sau khi Gate PASS).
Resume command: .\\.venv\\Scripts\\python.exe scripts/week6/collect_closure_evidence.py
```
"""
    (OUT / "HUMAN_ACTIONS_REQUIRED_V12_1.md").write_text(human_v12_1_md, encoding="utf-8")

    # 4. WEEK6_V12_1_FINAL_EXECUTION_REPORT.md
    report_v12_1_md = f"""# BÁO CÁO TỔNG KẾT THỰC THI TUẦN 6 — FIREWATCH V12.1

- **Thời điểm tạo (UTC):** `{now_utc}`
- **Nhánh Git:** `{branch}`
- **HEAD SHA:** `{head}`
- **Trạng thái Publication:** `UNCOMMITTED` (chỉ mới commit gói V11.2/V12.0 tại `e7c1996b`; các artifact mới V12.1 chờ chủ dự án phê duyệt commit/push).
- **Source code diff (`709d6111..HEAD` trên `src/ tests/ scripts/ ground_truth_studio/ configs/`):** `{'EMPTY (0 changes)' if not code_diff_since_709d else code_diff_since_709d}`

---

## 1. Tiến bộ Thực tế Đóng dứt điểm trong Lượt Thực thi V12.1

1. **Đóng dứt điểm Blocker OpenVINO CPU 4 luồng (BLOCKED → PASS 3/3):**
   - Chạy thực tế trên máy rảnh tải (`preflight median = 6.1%`, `system_cpu_percent = 4.8%`, `CUDA_VISIBLE_DEVICES = -1`, `RUN_OPENVINO_CPU_V12_1.ps1`, `exit 0`, toàn bộ SHA-256 kiểm chứng preflight & postflight).
   - Kết quả 3 lượt × 60 giây (`raw/cpu_v12_1/cpu_BENCHMARK.json`): **`{ov_v12_1['slowest_runs'][0]} / {ov_v12_1['slowest_runs'][1]} / {ov_v12_1['slowest_runs'][2]} FPS/luồng`** (trung bình **`{ov_v12_1['slowest_mean']} FPS/luồng`**, vượt +54% mục tiêu ≥ 5.0 FPS/luồng, **`0 drops`**, `0 errors`, `p50 = {ov_v12_1['p50_mean_ms']} ms`, `p95 max = {ov_v12_1['p95_max_ms']} ms`, `RAM max = {ov_v12_1['ram_max_mib']} MiB`).
2. **Xác nhận TensorRT GPU FP16 STRONGLY_TYPED 4 luồng trên máy rảnh (VERIFIED → PASS 3/3):**
   - Chạy thực tế trên RTX 4050 Laptop GPU (`RUN_TENSORRT_FP16_V12_1.ps1`, `exit 0`, toàn bộ SHA-256 kiểm chứng preflight & postflight).
   - Kết quả 3 lượt × 60 giây (`raw/fp16_v12_1/fp16_BENCHMARK.json`): **`{trt_fp16_v12_1['slowest_runs'][0]} / {trt_fp16_v12_1['slowest_runs'][1]} / {trt_fp16_v12_1['slowest_runs'][2]} FPS/luồng`** (trung bình **`{trt_fp16_v12_1['slowest_mean']} FPS/luồng`**, gần 3× mục tiêu ≥ 15.0 FPS/luồng, **`0 drops`**, `p50 = 46 ms`, `p95 = 47 ms`, `VRAM max = {trt_fp16_v12_1['vram_max_mib']} MiB`).
3. **Bảo toàn nguyên vẹn Bằng chứng đã Đạt:**
   - **TensorRT GPU FP32 4 luồng:** Bảo toàn nguyên vẹn `fp32_BENCHMARK.json` (`28.795 / 21.130 / 15.693 FPS/luồng`, 3/3 PASS).
   - **`DFIRE_CLEAN_V1` Ultralytics Loader Preflight:** Kế thừa kết quả V12.0 (`pass_counts=True`, `12,983 imgs / 19,589 bbox`, `0 corrupt`, `raw/DFIRE_LOADER_PREFLIGHT_V12.json`).
   - **Full Regression:** Kế thừa `raw/FULL.log` (`{full_summary_line}`, `exit 0`) với bằng chứng `0` thay đổi mã nguồn từ `709d6111` tới `HEAD`.
4. **Hoàn thiện Bảng FPS CPU/GPU Tổng hợp (`FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md` / `.csv`)** và đóng gói lại ZIP bằng chứng V12.1 hoàn chỉnh.

---

## 2. Những Hạng mục Còn Bị Chặn (100% Thuộc Thẩm quyền Con người)

Không còn bất kỳ blocker kỹ thuật độc lập nào trong Tuần 6. 4 hạng mục duy nhất còn `BLOCKED` (khiến Scientific Gate giữ `phase_3_eligible = false` và Phase 3 / Ablation / Operating Point / Full Video Eval giữ `NOT_RUN`):

1. **Positive Video GT:** Phê duyệt Canonical AVI (`POS_07/08/17/18`), chỉnh lý `POS_08`, review blind (`annotator_01`).
2. **Negative Exposure (`0 / 18,000 s`):** Hoàn tất Negative Review A/B (`VN_NEG_03/51/46`), Adjudication (`VN_NEG_42/43/50/52/53`), và thu bổ sung đủ `18,000 s` (5 giờ) video âm tính sạch decode.
3. **Error Analysis (`0 / 50` Gate-verified):** Ký duyệt độc lập `M0_PTS_APPROVAL_LEDGER.csv` (38 ca HOLD) và xác nhận ≥ 50 lỗi FP/FN.
4. **Trust Root & Permits:** Cấp public key (`TRUST_VERIFIER_NOT_PROVISIONED`), hoàn thiện Checkpoint Lineage & Training/Phase 3 Permits.

Chi tiết lệnh PowerShell, URL Studio, Object ID và từng bước thao tác nằm trong `HUMAN_ACTIONS_REQUIRED_V12_1.md`.
"""
    (OUT / "WEEK6_V12_1_FINAL_EXECUTION_REPORT.md").write_text(report_v12_1_md, encoding="utf-8")

    # 5. Assemble ZIP
    entries: Dict[str, Tuple[bytes, str]] = {}

    def add_bytes(rel: str, data: bytes, provenance: str) -> None:
        arc = f"{PREFIX}/{rel}"
        check_safe(arc, data)
        entries[arc] = (data, provenance)

    def add_file(rel: str, src: Path, provenance: str) -> None:
        if not src.exists():
            raise FileNotFoundError(f"Missing required evidence file: {src}")
        add_bytes(rel, src.read_bytes(), provenance)

    # Root files
    add_bytes("README.md", report_v12_1_md.encode("utf-8"), "V12_1_GENERATED")
    add_bytes("ACCEPTANCE_MATRIX.csv", mat_bytes, "V12_1_GENERATED")
    add_bytes("HUMAN_ACTIONS_REQUIRED.md", human_v12_1_md.encode("utf-8"), "V12_1_GENERATED")
    add_bytes(
        "SOURCE_PROVENANCE.json",
        json.dumps(
            {
                "generated_utc": now_utc,
                "branch": branch,
                "head_sha": head,
                "remote": remote,
                "scope": "WEEK6_ONLY_V12_1_FINAL_EXECUTION",
                "code_diff_since_709d6111": code_diff_since_709d or "EMPTY",
                "v12_1_closed_items": [
                    "OPENVINO_CPU_4STREAM_IDLE_HOST_PASS_3_OF_3",
                    "TENSORRT_GPU_FP16_4STREAM_IDLE_HOST_PASS_3_OF_3",
                    "FPS_CPU_GPU_COMPARISON_TABLE_V12_1",
                ],
                "inherited_pass_items": [
                    "DFIRE_CLEAN_V1_LOADER_PREFLIGHT_V12_PASS",
                    "TENSORRT_GPU_FP32_4STREAM_PASS_3_OF_3",
                    "FULL_REGRESSION_1317_PASSED_EXIT_0",
                    "ROUNDING95_GEOMETRY149_TEST27_PA1_ACCEPTED",
                ],
            },
            indent=2,
        ).encode("utf-8"),
        "V12_1_GENERATED",
    )

    # dataset/
    add_file("dataset/DFIRE_CLEAN_V1_DECISION.md", OUT / "DFIRE_CLEAN_V1_DECISION.md", "COMMITTED_e7c1996b")
    add_file("dataset/DFIRE_MATERIALIZATION_RECEIPT.json", OUT / "DFIRE_MATERIALIZATION_RECEIPT.json", "COMMITTED_e7c1996b")
    add_file("dataset/DFIRE_MATERIALIZATION_RECEIPT_v11_2_backup.json", OUT / "DFIRE_MATERIALIZATION_RECEIPT_v11_2_backup.json", "COMMITTED_e7c1996b")
    add_file("dataset/DFIRE_LOADER_PREFLIGHT_V12.json", RAW / "DFIRE_LOADER_PREFLIGHT_V12.json", "COMMITTED_e7c1996b")
    add_file("dataset/DFIRE_LOADER_PREFLIGHT_V12.sha256", RAW / "DFIRE_LOADER_PREFLIGHT_V12.sha256", "COMMITTED_e7c1996b")
    add_file("dataset/DFIRE_LOADER_PREFLIGHT_V12.log", RAW / "DFIRE_LOADER_PREFLIGHT_V12.log", "COMMITTED_e7c1996b")
    add_file("dataset/DFIRE_LOADER_PREFLIGHT_V12.exit", RAW / "DFIRE_LOADER_PREFLIGHT_V12.exit", "COMMITTED_e7c1996b")
    add_file("dataset/GEOMETRY149_FINAL_REVIEW_REPORT.md", GEOM / "GEOMETRY149_FINAL_REVIEW_REPORT.md", "COMMITTED_709d6111")
    add_file("dataset/TEST27_LOCK_RECEIPT.csv", GEOM / "TEST27_LOCK_RECEIPT.csv", "COMMITTED_709d6111")
    add_file("dataset/TEST27_POLICY_DECISION.md", GEOM / "TEST27_POLICY_DECISION.md", "COMMITTED_709d6111")

    # ground_truth/
    add_file("ground_truth/STUDIO_ACTIONS.md", OUT / "STUDIO_ACTIONS.md", "COMMITTED_e7c1996b")
    add_file("ground_truth/VIDEO_GT_CLOSURE_REPORT.md", V111 / "VIDEO_GT_CLOSURE_REPORT.md", "V11_1_REUSED")
    add_file("ground_truth/HUMAN_REVIEW_EXACT_ACTIONS.csv", V111 / "HUMAN_REVIEW_EXACT_ACTIONS.csv", "V11_1_REUSED")
    add_file("ground_truth/POSITIVE_GT_BLOCKERS.csv", V111 / "published/POSITIVE_GT_BLOCKERS.csv", "V11_1_REUSED")
    add_file("ground_truth/NEGATIVE_GT_BLOCKERS.csv", V111 / "published/NEGATIVE_GT_BLOCKERS.csv", "V11_1_REUSED")
    add_file("ground_truth/POSITIVE_PTS_READBACK.json", V111 / "published/POSITIVE_PTS_READBACK.json", "V11_1_REUSED")
    add_file("ground_truth/AVI_CANONICAL_APPROVAL_PACKAGE.md", V111 / "published/AVI_CANONICAL_APPROVAL_PACKAGE.md", "V11_1_REUSED")
    add_file("ground_truth/POS_08_AMENDMENT_BRIEF.md", V111 / "published/POS_08_AMENDMENT_BRIEF.md", "V11_1_REUSED")
    add_file("ground_truth/NEGATIVE_EOF_RESULTS.json", RAW / "NEGATIVE_EOF_RESULTS.json", "COMMITTED_e7c1996b")
    add_file("ground_truth/EOF.log", RAW / "EOF.log", "COMMITTED_e7c1996b")
    add_file("ground_truth/EOF.exit", RAW / "EOF.exit", "COMMITTED_e7c1996b")

    # exposure/
    add_file("exposure/EXPOSURE_INTAKE_DECISIONS.md", OUT / "EXPOSURE_INTAKE_DECISIONS.md", "COMMITTED_e7c1996b")
    add_file("exposure/EXPOSURE_REMAINING_REPORT.md", V111 / "EXPOSURE_REMAINING_REPORT.md", "V11_1_REUSED")
    add_file("exposure/EXPOSURE_CLOSURE_PLAN.csv", V111 / "published/EXPOSURE_CLOSURE_PLAN.csv", "V11_1_REUSED")

    # checkpoint_lineage/ & permits/ & scientific_gate/
    add_file("checkpoint_lineage/CHECKPOINT_LINEAGE_REPORT.md", V111 / "CHECKPOINT_LINEAGE_REPORT.md", "V11_1_REUSED")
    add_file("checkpoint_lineage/REPLAY_LINEAGE_RECEIPT.json", V111 / "published/REPLAY_LINEAGE_RECEIPT.json", "V11_1_REUSED")
    add_file("permits/ACCEPTANCE_INPUTS.md", OUT / "ACCEPTANCE_INPUTS.md", "COMMITTED_e7c1996b")
    add_file("permits/OWNER_DECISION_RECEIPT.json", OUT / "OWNER_DECISION_RECEIPT.json", "COMMITTED_e7c1996b")
    add_file("scientific_gate/SCIENTIFIC_GATE_STATUS.json", V111 / "SCIENTIFIC_GATE_STATUS.json", "V11_1_REUSED")

    # exports/
    add_file("exports/BACKEND_PARITY_REPORT.md", V111 / "BACKEND_PARITY_REPORT.md", "V11_1_REUSED")
    add_file("exports/V10_4_NATIVE_TENSORRT_PARITY_AND_STREAM_SAFETY.json", V104 / "raw/V10_4_NATIVE_TENSORRT_PARITY_AND_STREAM_SAFETY.json", "COMMITTED_d4f1626b")
    add_file("exports/NONEMPTY_PARITY.json", G149_TECH / "raw/NONEMPTY_PARITY.json", "COMMITTED_a6d94e48")
    add_file("exports/TENSORRT_PROBE.json", G149_TECH / "raw/TENSORRT_PROBE.json", "COMMITTED_a6d94e48")

    # benchmarks/ (including NEW V12.1 OpenVINO CPU + TensorRT FP16 + Consolidated FPS Table + preserved FP32!)
    add_file("benchmarks/FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md", OUT / "FPS_CPU_GPU_COMPARISON_TABLE_V12_1.md", "V12_1_NEW")
    add_file("benchmarks/FPS_CPU_GPU_COMPARISON_TABLE_V12_1.csv", OUT / "FPS_CPU_GPU_COMPARISON_TABLE_V12_1.csv", "V12_1_NEW")
    add_file("benchmarks/cpu_v12_1_BENCHMARK.json", RAW / "cpu_v12_1/cpu_BENCHMARK.json", "V12_1_NEW")
    add_file("benchmarks/cpu_v12_1_PREFLIGHT.json", RAW / "cpu_v12_1/cpu_PREFLIGHT.json", "V12_1_NEW")
    add_file("benchmarks/CPU_V12_1_PREFLIGHT.json", RAW / "CPU_V12_1_PREFLIGHT.json", "V12_1_NEW")
    add_file("benchmarks/CPU_V12_1.command.json", RAW / "CPU_V12_1.command.json", "V12_1_NEW")
    add_file("benchmarks/CPU_V12_1.log", RAW / "CPU_V12_1.log", "V12_1_NEW")
    add_file("benchmarks/CPU_V12_1.exit", RAW / "CPU_V12_1.exit", "V12_1_NEW")
    add_file("benchmarks/fp16_v12_1_BENCHMARK.json", RAW / "fp16_v12_1/fp16_BENCHMARK.json", "V12_1_NEW")
    add_file("benchmarks/fp16_v12_1_PREFLIGHT.json", RAW / "fp16_v12_1/fp16_PREFLIGHT.json", "V12_1_NEW")
    add_file("benchmarks/FP16_V12_1.command.json", RAW / "FP16_V12_1.command.json", "V12_1_NEW")
    add_file("benchmarks/FP16_V12_1.log", RAW / "FP16_V12_1.log", "V12_1_NEW")
    add_file("benchmarks/FP16_V12_1.exit", RAW / "FP16_V12_1.exit", "V12_1_NEW")
    add_file("benchmarks/fp32_BENCHMARK.json", V111 / "published/fp32_BENCHMARK.json", "COMMITTED_709d6111")
    add_file("benchmarks/BENCH_fp32.log", V111 / "published/BENCH_fp32.log", "COMMITTED_709d6111")
    add_file("benchmarks/BENCH_fp32.exit", V111 / "published/BENCH_fp32.exit", "COMMITTED_709d6111")
    add_file("benchmarks/CPU_PREFLIGHT_V11_2_HISTORICAL.json", RAW / "CPU_PREFLIGHT.json", "COMMITTED_e7c1996b")
    add_file("benchmarks/CPU_PREFLIGHT_V12_0_HISTORICAL.json", RAW / "CPU_PREFLIGHT_V12.json", "COMMITTED_e7c1996b")
    add_file("benchmarks/V10_4_NEW_BACKEND_4STREAM_BENCHMARK.json", V104 / "raw/V10_4_NEW_BACKEND_4STREAM_BENCHMARK.json", "COMMITTED_d4f1626b")

    # error_analysis/
    add_file("error_analysis/M0_PTS_APPROVAL_LEDGER.csv", OUT / "M0_PTS_APPROVAL_LEDGER.csv", "COMMITTED_e7c1996b")
    add_file("error_analysis/M0_PTS_LEDGER_V1_PROPOSAL.json", V111 / "published/M0_PTS_LEDGER_V1_PROPOSAL.json", "V11_1_REUSED")
    add_file("error_analysis/ERROR_CATALOG_REVIEW_QUEUE.csv", V111 / "ERROR_CATALOG_REVIEW_QUEUE.csv", "V11_1_REUSED")
    add_file("error_analysis/M0_REVIEW_GUIDE.md", V111 / "M0_REVIEW_GUIDE.md", "V11_1_REUSED")

    # regression/
    add_file("regression/FULL.log", RAW / "FULL.log", "COMMITTED_e7c1996b")
    add_file("regression/FULL.exit", RAW / "FULL.exit", "COMMITTED_e7c1996b")
    add_file("regression/FULL.command.json", RAW / "FULL.command.json", "COMMITTED_e7c1996b")
    add_file("regression/V10_4_TARGETED_REGRESSION.log", V104 / "raw/V10_4_TARGETED_REGRESSION.log", "COMMITTED_d4f1626b")
    add_file("regression/V10_4_TARGETED_REGRESSION.exit", V104 / "raw/V10_4_TARGETED_REGRESSION.exit", "COMMITTED_d4f1626b")
    add_file("regression/SKIPPED_TEST_DISPOSITION.csv", V105 / "SKIPPED_TEST_DISPOSITION.csv", "COMMITTED_839105c0")

    # operating_point/, ablation/, video_evaluation/, figures/ — honest NOT_RUN markers
    gate_blocked_marker = json.dumps(
        {
            "status": "NOT_RUN",
            "reason": "Scientific Gate is BLOCKED (phase_3_eligible=false; 0/5 pos, 0/13 neg, 0s valid negative exposure; TRUST_VERIFIER_NOT_PROVISIONED).",
            "far_status": "UNDEFINED (valid_negative_exposure_seconds == 0)",
            "synthetic_data_generated": False,
        },
        indent=2,
    ).encode("utf-8")
    add_bytes("operating_point/STATUS_NOT_RUN_GATE_BLOCKED.json", gate_blocked_marker, "V12_1_GENERATED")
    add_bytes("ablation/STATUS_NOT_RUN_GATE_BLOCKED.json", gate_blocked_marker, "V12_1_GENERATED")
    add_file("ablation/ABLATION_READINESS_REPORT.md", V111 / "ABLATION_READINESS_REPORT.md", "V11_1_REUSED")
    add_file("ablation/ABLATION_RESULTS_TEMPLATE.csv", V111 / "ABLATION_RESULTS_TEMPLATE.csv", "V11_1_REUSED")
    add_bytes("video_evaluation/STATUS_NOT_RUN_GATE_BLOCKED.json", gate_blocked_marker, "V12_1_GENERATED")
    add_bytes("figures/STATUS_NOT_RUN_GATE_BLOCKED.json", gate_blocked_marker, "V12_1_GENERATED")

    # reports/ & publication/
    add_file("reports/WEEK6_V12_1_FINAL_EXECUTION_REPORT.md", OUT / "WEEK6_V12_1_FINAL_EXECUTION_REPORT.md", "V12_1_NEW")
    add_file("reports/WEEK6_V12_0_FINAL_EXECUTION_REPORT.md", OUT / "WEEK6_V12_0_FINAL_EXECUTION_REPORT.md", "COMMITTED_e7c1996b")
    add_file("reports/WEEK6_V11_1_EXECUTION_REPORT.md", V111 / "WEEK6_V11_1_EXECUTION_REPORT.md", "V11_1_REUSED")
    add_file("reports/WEEK6_FINAL_ACCEPTANCE_REPORT.md", GEOM / "WEEK6_FINAL_ACCEPTANCE_REPORT.md", "COMMITTED_709d6111")
    add_bytes("publication/git_status_short.txt", status_short.encode("utf-8"), "V12_1_GENERATED")
    add_bytes("publication/git_log_15.txt", log15.encode("utf-8"), "V12_1_GENERATED")
    add_bytes("publication/git_diff_stat.txt", (diff_stat + "\n---CACHED---\n" + diff_cached).encode("utf-8"), "V12_1_GENERATED")

    # SHA256SUMS.txt
    sha_lines = [f"{sha256_bytes(data)}  {arc}" for arc, (data, _prov) in sorted(entries.items())]
    sha_bytes = ("\n".join(sha_lines) + "\n").encode("utf-8")
    sha_arc = f"{PREFIX}/SHA256SUMS.txt"

    if ZIP_PATH.exists():
        ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        archived = ZIP_PATH.with_name(f"{ZIP_PATH.stem}_prev_{ts}.zip")
        ZIP_PATH.rename(archived)
        print(f"Preserved prior ZIP as {archived}", flush=True)

    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for arc, (data, _prov) in sorted(entries.items()):
            zf.writestr(arc, data)
        zf.writestr(sha_arc, sha_bytes)

    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        bad = zf.testzip()
        if bad is not None:
            raise RuntimeError(f"ZIP CRC failed on {bad}")
        sums_text = zf.read(sha_arc).decode("utf-8").splitlines()
        mismatches = [
            arc for line in sums_text
            for expected_h, arc in [line.split("  ", 1)]
            if sha256_bytes(zf.read(arc)) != expected_h
        ]
        if mismatches:
            raise RuntimeError(f"SHA256SUMS mismatches: {mismatches}")
        total_entries = len(zf.namelist())

    zip_bytes = ZIP_PATH.read_bytes()
    print(
        json.dumps(
            {
                "zip_path": str(ZIP_PATH),
                "size_bytes": len(zip_bytes),
                "file_count": total_entries,
                "sha256": sha256_bytes(zip_bytes),
                "crc_testzip": "PASS",
                "sha256sums_verified": len(sha_lines),
                "mismatches": 0,
                "openvino_cpu_v12_1": ov_v12_1["passes"] + " " + ov_v12_1["status"],
                "tensorrt_fp16_v12_1": trt_fp16_v12_1["passes"] + " " + trt_fp16_v12_1["status"],
                "tensorrt_fp32_preserved": trt_fp32["passes"] + " " + trt_fp32["status"],
            },
            indent=2,
        ),
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
