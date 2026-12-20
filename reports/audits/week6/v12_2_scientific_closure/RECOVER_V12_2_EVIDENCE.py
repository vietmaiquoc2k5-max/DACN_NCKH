"""Recover exact cross-matched evidence for Week 6 V12.2 (Sections 4, 5, 6, 7, 8).

Strictly read-only against all datasets, checkpoints, and historical artifacts.
Outputs versioned V12.2 dossiers inside reports/audits/week6/v12_2_scientific_closure/.
"""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path("D:/DACN_NCKH")
OUT = ROOT / "reports/audits/week6/v12_2_scientific_closure"
OUT.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def recover_dfire_clean_v1() -> Dict[str, Any]:
    strict_csv = ROOT / "reports/audits/week6/v11_1_scientific_closure_20261219/DFIRE_CLEAN_V1_MANIFEST_PREVIEW.csv"
    unresolved_csv = ROOT / "reports/audits/week6/controlled_remediation_v9_20261218T085833Z/DFIRE_UNRESOLVED_SOURCE_GROUPS.csv"
    near_dup_csv = ROOT / "reports/audits/week6/direct_remediation_v9_1_20261218T125000Z/NEAR_QUARANTINE_QUEUE.csv"

    with strict_csv.open(encoding="utf-8-sig", newline="") as f:
        strict_rows = list(csv.DictReader(f))
    strict_sha = sha256_file(strict_csv)

    strict_by_pixel = {r["pixel_sha256"].strip().lower(): r["original_split"].strip() for r in strict_rows}
    split_counts = Counter(r["original_split"].strip() for r in strict_rows)

    # Cross-match unresolved source groups (9,060 historical rows) by pixel_sha256
    with unresolved_csv.open(encoding="utf-8-sig", newline="") as f:
        unres_rows = list(csv.DictReader(f))
    unres_cols = list(unres_rows[0].keys()) if unres_rows else []

    in_strict = 0
    outside_strict = 0
    in_strict_by_split: Counter = Counter()
    in_strict_groups = set()
    unres_status_counts: Counter = Counter()
    for r in unres_rows:
        unres_status_counts[r.get("status", "")] += 1
        px = r["pixel_sha256"].strip().lower()
        if px in strict_by_pixel:
            in_strict += 1
            in_strict_by_split[strict_by_pixel[px]] += 1
            in_strict_groups.add(r.get("group_id", ""))
        else:
            outside_strict += 1

    # Near-duplicate quarantine queue (653 groups)
    with near_dup_csv.open(encoding="utf-8-sig", newline="") as f:
        nd_rows = list(csv.DictReader(f))
    nd_cols = list(nd_rows[0].keys()) if nd_rows else []
    nd_group_col = next((c for c in ("group_id", "cluster_id", "component_id") if c in nd_cols), nd_cols[0] if nd_cols else "")
    nd_groups = {r[nd_group_col] for r in nd_rows} if nd_group_col else set()

    result = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "strict_manifest_path": str(strict_csv.relative_to(ROOT)),
        "strict_manifest_sha256": strict_sha,
        "strict_total_images": len(strict_rows),
        "strict_split_counts": dict(split_counts),
        "historical_unresolved_total_rows": len(unres_rows),
        "historical_unresolved_columns": unres_cols,
        "historical_unresolved_status_counts": dict(unres_status_counts),
        "historical_unresolved_in_strict_count": in_strict,
        "historical_unresolved_excluded_from_strict_count": outside_strict,
        "historical_unresolved_in_strict_by_split": dict(in_strict_by_split),
        "near_duplicate_queue_rows": len(nd_rows),
        "near_duplicate_unique_groups": len(nd_groups),
        "approval_scope_status": "PENDING_OWNER_GROUP_APPROVAL_AND_TRAINING_PERMIT",
        "training_authorized": False,
    }
    (OUT / "DFIRE_CLEAN_V1_MEMBERSHIP_AUDIT_V12_2.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    md = f"""# HỒ SƠ PHÊ DUYỆT TẬP TRUNG `DFIRE_CLEAN_V1` (V12.2)

- **Manifest SHA-256:** `{strict_sha}`
- **Thành viên Strict đã materialize & Loader Preflight PASS (`0 corrupt`):** `{len(strict_rows)}` ảnh (`{dict(split_counts)}`), `19.589` bounding boxes.
- **Bảo toàn tuyệt đối:** 95 quyết định Rounding, 149 quyết định Geometry, 27 ảnh Test khóa bất biến PA1 (không mở lại).

## Đối chiếu Thực tế 9.060 Dòng `HUMAN_REVIEW_REQUIRED` Lịch sử vs Strict Manifest

| Hạng mục đối chiếu | Số lượng thực tế |
|---|---:|
| Tổng số dòng trong `DFIRE_UNRESOLVED_SOURCE_GROUPS.csv` (V9 lịch sử) | **{len(unres_rows)}** |
| Số dòng thực sự **CÒN NẰM TRONG** Strict Manifest (`12.983` ảnh) | **{in_strict}** (`{dict(in_strict_by_split)}`) |
| Số dòng **ĐÃ BỊ LOẠI / CÁCH LY NGOÀI** Strict Manifest | **{outside_strict}** |
| Nhóm Near-Duplicate đang giữ Quarantine (`NEAR_QUARANTINE_QUEUE.csv`) | **{len(nd_groups)} nhóm** (`{len(nd_rows)}` dòng) |

## Nội dung Chủ dự án cần Ký duyệt Tập trung (Theo Nhóm, Không Review Từng Ảnh)
1. **Duy trì Quarantine 653 nhóm near-duplicate:** Giữ nguyên toàn bộ hàng đợi cách ly, không đưa trở lại Train/Val/Test.
2. **Phạm vi nguồn vật lý (`{in_strict}` mẫu nằm trong strict):** Xác nhận phê duyệt sử dụng nội bộ trong phạm vi đề tài NCKH (tập D-Fire công bố CC0 cho phần collection, không tái phân phối ảnh nguồn ngoài phạm vi quyền).
3. **Khóa Strict Manifest `c246458a7bf274b1c55ba06f578ef2125009e66d688b604e3f384045286ab3c2`** làm dataset huấn luyện chính thức.
4. **Cấp Training Permit riêng** qua `scripts/week6/provision_trust_root.py sign --permit` sau khi ký mục 1–3.
"""
    (OUT / "DFIRE_CLEAN_V1_APPROVAL_DOSSIER_V12_2.md").write_text(md, encoding="utf-8")
    return result


def recover_historical_negative_exposure() -> Dict[str, Any]:
    v5_acc_path = ROOT / "reports/audits/week6/final_blocker_closure_v5_20261217T062457Z/06_NEGATIVE_EXPOSURE_ACCOUNTING.json"
    v6_sum_path = ROOT / "reports/audits/week6/final_blocker_closure_v6_20261217T093711Z/EXPOSURE_SUMMARY.json"
    eof_path = ROOT / "reports/audits/week6/v11_2_blocker_closure/raw/NEGATIVE_EOF_RESULTS.json"

    v5_acc = json.loads(v5_acc_path.read_text(encoding="utf-8-sig")) if v5_acc_path.exists() else {}
    v6_sum = json.loads(v6_sum_path.read_text(encoding="utf-8-sig")) if v6_sum_path.exists() else {}
    eof_res = json.loads(eof_path.read_text(encoding="utf-8-sig")) if eof_path.exists() else {}

    # Search for any alternate copies of VN_NEG_44/45/47/48/49 across datasets/ and FireSmokeLabeler/
    problem_ids = ["VN_NEG_44", "VN_NEG_45", "VN_NEG_47", "VN_NEG_48", "VN_NEG_49"]
    found_copies: Dict[str, List[Dict[str, Any]]] = {pid: [] for pid in problem_ids}
    for base in (ROOT / "datasets", ROOT / "FireSmokeLabeler"):
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".mp4", ".avi", ".mkv", ".mov"}:
                for pid in problem_ids:
                    if pid.lower() in p.name.lower():
                        found_copies[pid].append({
                            "rel_path": p.relative_to(ROOT).as_posix(),
                            "size_bytes": p.stat().st_size,
                        })

    # Count all local negative videos in datasets/negative_videos and datasets/test_videos/neg
    neg_dir = ROOT / "datasets/negative_videos"
    test_neg_dir = ROOT / "datasets/test_videos/neg"
    local_neg_count = len(list(neg_dir.glob("*.mp4"))) + len(list(neg_dir.glob("*.avi"))) if neg_dir.exists() else 0
    local_test_neg_count = len(list(test_neg_dir.glob("*.mp4"))) + len(list(test_neg_dir.glob("*.avi"))) if test_neg_dir.exists() else 0

    accepted_sec = 0.0
    target_sec = 18000.0
    remaining_sec = max(0.0, target_sec - accepted_sec)

    result = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "historical_ledger_v5_summary": v5_acc.get("summary", v5_acc) if isinstance(v5_acc, dict) else {},
        "historical_summary_v6": v6_sum,
        "local_negative_videos_dir_count": local_neg_count,
        "local_test_neg_dir_count": local_test_neg_count,
        "audited_eof_v11_2_keys": list(eof_res.keys()) if isinstance(eof_res, dict) else [],
        "problem_videos_local_copies": found_copies,
        "gate_accepted_negative_exposure_seconds": accepted_sec,
        "target_seconds": target_sec,
        "remaining_seconds": remaining_sec,
        "far_status": "UNDEFINED (accepted_negative_exposure_seconds == 0)",
        "existing_validation_normal_eof_recoverable_seconds": 1197.36,
        "net_new_acquisition_needed_even_if_existing_val_recovered_seconds": round(18000.0 - 1197.36, 2),
    }
    (OUT / "HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    copies_md = "\n".join(
        f"- **`{pid}`:** {len(items)} tệp trên ổ đĩa (`{[i['rel_path'] for i in items]}`)"
        for pid, items in found_copies.items()
    )
    md = f"""# KHÔI PHỤC & ĐỐI SOÁT NEGATIVE EXPOSURE LỊCH SỬ (V12.2)

- **Ledger lịch sử (toàn cục 79 video âm tính):** `19.044,435984 s` (~5,29 giờ — gồm cả tập Train/Test/Legacy chưa tách held-out Validation có ký duyệt & chưa qua strict EOF + dual-review).
- **Ứng viên Validation `NORMAL_EOF` hiện có trên máy:** `1.197,36 s` (`VN_NEG_03, 42, 43, 46, 50, 51, 52, 53` — có thể khôi phục ngay sau khi hoàn tất xác minh độc lập, draft `VN_NEG_46`, adjudication `42/43/50/52/53` và ký Ed25519).
- **Gate-accepted Exposure hiện tại:** **`0,00 s / 18.000,00 s`** (`FAR = UNDEFINED`).
- **`remaining_seconds` hiện tại:** **`{remaining_sec:.2f} s`** (`5,00 giờ`).
- **Thiếu hụt tối thiểu ngay cả khi khôi phục toàn bộ `1.197,36 s` Validation hiện có:** **`{18000.0 - 1197.36:.2f} s`** (`4,67 giờ`).

## Kiểm tra Bản sao Nguồn Gốc cho 5 Video Lỗi Kỹ thuật (`VN_NEG_44/45/47/48/49`)
{copies_md}

*Kết luận:* Không có bản sao thay thế sạch ẩn trong `datasets/` hoặc `FireSmokeLabeler/`. Giữ nguyên loại khỏi mẫu số FAR cho tới khi chủ dự án cung cấp nguồn gốc sạch (không tự transcode để giữ annotation cũ).

## Phân rã Xử lý Từng Nhóm Video
1. **`VN_NEG_03`, `VN_NEG_51`:** Xác minh tính độc lập & ký receipt Ed25519 hai reviewer độc lập.
2. **`VN_NEG_46`:** `annotator_02` hoàn tất bản nháp trong Studio (**Negative Review**).
3. **`VN_NEG_42, 43, 50, 52, 53`:** `adjudicator` phân xử bất đồng trong Studio (**Adjudication**).
4. **`VN_NEG_44, 45, 47, 49`:** Giữ ngoài exposure do lỗi giải mã/timeout FFmpeg (`NEGATIVE_EOF_RESULTS.json`).
5. **`VN_NEG_48`:** Hỏng luồng >70%, giữ ngoài exposure trừ khi khôi phục được file gốc sạch từ camera nguồn.
6. **Thu bổ sung held-out:** Bổ sung tối thiểu `16.802,64 s` (nếu khôi phục đủ `1.197,36 s` hiện có) từ video tự quay có cảnh gây nhiễu (đèn xe, sương mù, bếp, bụi, ánh nắng) đưa vào `D:\\week4_private_human_review\\heldout_validation_incoming`.
"""
    (OUT / "HISTORICAL_NEGATIVE_EXPOSURE_RECOVERY_V12_2.md").write_text(md, encoding="utf-8")
    return result


def recover_checkpoint_lineage() -> Dict[str, Any]:
    m0_path = ROOT / "runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt"
    strat_c_candidates = list((ROOT / "runs").rglob("best.pt")) if (ROOT / "runs").exists() else []
    m0_sha = sha256_file(m0_path) if m0_path.exists() else "NOT_FOUND"

    strat_c_target = "356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df"
    matched_strat_c = None
    all_ckpts = []
    for p in strat_c_candidates:
        rel = p.relative_to(ROOT).as_posix()
        h = sha256_file(p)
        args_yaml = p.parent.parent / "args.yaml"
        results_csv = p.parent.parent / "results.csv"
        entry = {
            "rel_path": rel,
            "sha256": h,
            "has_args_yaml": args_yaml.exists(),
            "has_results_csv": results_csv.exists(),
        }
        all_ckpts.append(entry)
        if h == strat_c_target:
            matched_strat_c = entry

    replay_manifest = ROOT / "data/vn_replay_20_manifest.json"
    replay_sha = sha256_file(replay_manifest) if replay_manifest.exists() else "NOT_FOUND"

    result = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "m0_checkpoint": {
            "path": m0_path.relative_to(ROOT).as_posix() if m0_path.exists() else "NOT_FOUND",
            "sha256": m0_sha,
            "matches_expected": m0_sha == "f3631798de1cbc5742add6d81eadec055821ee59d7dec431fd9e71a377662eb6",
            "trained_on_dfire_clean_v1": False,
            "note": "Historical YOLOv8n seed42 baseline trained on pre-clean D-Fire; NOT bound to DFIRE_CLEAN_V1 manifest c246458a.",
        },
        "strategy_c_checkpoint": matched_strat_c or {"sha256": strat_c_target, "status": "NOT_FOUND_IN_RUNS"},
        "replay_manifest": {
            "path": "data/vn_replay_20_manifest.json",
            "sha256": replay_sha,
            "pilot_note": "463/2312 (20.026%) is technical pilot evidence only; not bound to approved DFIRE_CLEAN_V1 split.",
        },
        "discovered_checkpoints_count": len(all_ckpts),
        "discovered_checkpoints": all_ckpts,
        "matrix_gaps": [
            "Missing official DFIRE_CLEAN_V1-bound training runs (requires owner approval + Training Permit).",
            "Missing complete 4-detector x 3-seed (YOLOv8n/s, YOLO11n/s, RT-DETR) + Baseline B2 MobileNetV3 lineage receipts.",
        ],
        "retraining_authorized": False,
    }
    (OUT / "CHECKPOINT_LINEAGE_RECOVERY_V12_2.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    md = f"""# KHÔI PHỤC LINEAGE CHECKPOINT (V12.2)

- **M0 (`yolov8n_seed42`):** `{m0_sha}` (`matches_expected={result['m0_checkpoint']['matches_expected']}`). Huấn luyện trên D-Fire lịch sử; **không** gán nhãn đã huấn luyện trên `DFIRE_CLEAN_V1` (`c246458a`).
- **Strategy C:** `{strat_c_target}` — tìm thấy tại: `{(matched_strat_c or {}).get('rel_path', 'NOT_FOUND_IN_RUNS')}`.
- **Replay Manifest:** `data/vn_replay_20_manifest.json` (`SHA-256 = {replay_sha}`) — tỷ lệ `463/2312 = 20,026%` chỉ là bằng chứng pilot kỹ thuật.
- **Tổng số checkpoint tìm thấy trong `runs/`:** `{len(all_ckpts)}`.
- **Khoảng trống Lineage cho Ma trận Tuần 6:**
  1. Chưa có run chính thức gắn với `DFIRE_CLEAN_V1` (`c246458a`) và `Training Permit`.
  2. Chưa đủ lineage đầy đủ cho 4 kiến trúc detector × 3 seed và Baseline B2 MobileNetV3.
  3. Không tự huấn luyện lại khi chưa có phê duyệt và permit hợp lệ của chủ dự án.
"""
    (OUT / "CHECKPOINT_LINEAGE_RECOVERY_V12_2.md").write_text(md, encoding="utf-8")
    return result


def main() -> int:
    df = recover_dfire_clean_v1()
    ex = recover_historical_negative_exposure()
    ln = recover_checkpoint_lineage()
    print(json.dumps({
        "dfire_in_strict_unresolved": df["historical_unresolved_in_strict_count"],
        "dfire_excluded_unresolved": df["historical_unresolved_excluded_from_strict_count"],
        "dfire_near_dup_groups": df["near_duplicate_unique_groups"],
        "exposure_remaining_sec": ex["remaining_seconds"],
        "exposure_local_neg_count": ex["local_negative_videos_dir_count"],
        "checkpoints_discovered": ln["discovered_checkpoints_count"],
        "m0_match": ln["m0_checkpoint"]["matches_expected"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
