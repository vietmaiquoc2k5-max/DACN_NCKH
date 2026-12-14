"""Fail-closed validator for Week 6 Failure Catalog & Blind Human Review Manifest.

Prevents self-promotion of unverified candidates, enforces dual-reviewer
independent human sign-off, verifies checkpoint/video/image SHA-256 provenance,
and summarizes taxonomy & split coverage without mutating research artifacts.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

HEX_SHA256 = re.compile(r"^[0-9a-f]{64}$", re.IGNORECASE)

BANNED_REVIEWER_IDS = {
    "", "ai", "agent", "anti", "anti_agent", "assistant", "auto", "automated",
    "bot", "codex", "gpt", "gemini", "claude", "llm", "model", "none", "null",
    "pending", "script", "system", "tbd", "unknown", "unspecified", "anonymous",
}

APPROVED_DECISIONS = {"FP", "FN", "TP", "AMBIGUOUS"}
ARCHIVED_DECISION_ALIASES = {"CONFIRMED_FP": "FP", "INCONCLUSIVE": "AMBIGUOUS"}

APPROVED_TAXONOMY = {
    "SMOKE_CONFUSION",
    "FIRE_CONFUSION",
    "LIGHTING",
    "REFLECTION",
    "FOG_STEAM_DUST",
    "CAMERA_MOVEMENT",
    "OCCLUSION",
    "SMALL_OBJECT",
    "MOTION_BLUR",
    "NIGHT_SCENE",
    "DOMAIN_SHIFT",
    "DECODE_TIMESTAMP",
    "TRACKING",
    "TEMPORAL_VERIFIER",
    "OTHER_DOCUMENTED",
}

# Preserve the SOP's detailed causes when comparing the two reviews. Group
# them only for reporting once the cause has been agreed or adjudicated.
ARCHIVED_CAUSE_GROUPS = {
    "VEHICLE_LIGHT": "LIGHTING",
    "LED_DISPLAY": "LIGHTING",
    "SUNSET_OR_SUNRISE": "LIGHTING",
    "DUST_OR_HAZE": "FOG_STEAM_DUST",
    "STEAM": "FOG_STEAM_DUST",
    "CLOUD_OR_FOG": "FOG_STEAM_DUST",
    "BRIGHT_OBJECT": "BRIGHT_OBJECT",
    "CAMERA_ARTIFACT": "CAMERA_ARTIFACT",
    "TRUE_FIRE_OR_SMOKE": "TRUE_FIRE_OR_SMOKE",
    "UNKNOWN": "OTHER_DOCUMENTED",
    "OTHER": "OTHER_DOCUMENTED",
}

TRUTHY_ATTESTATIONS = {"true", "yes", "1"}

REQUIRED_MANIFEST_COLUMNS = {
    "case_id",
    "video_id",
    "split_at_archive",
    "source_video_path",
    "source_video_sha256",
    "pts_seconds",
    "evidence_frame_path",
    "evidence_frame_sha256",
    "prediction",
    "checkpoint_sha256",
    "reviewer_status",
    "reviewer_1_id",
    "reviewer_1_decision",
    "reviewer_1_cause",
    "reviewer_1_timestamp_utc",
    "reviewer_1_full_video_context_viewed",
    "reviewer_2_id",
    "reviewer_2_decision",
    "reviewer_2_cause",
    "reviewer_2_timestamp_utc",
    "reviewer_2_full_video_context_viewed",
}


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _valid_iso_with_tz(raw: str) -> bool:
    text = (raw or "").strip()
    if not text:
        return False
    try:
        dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return False
    return dt.utcoffset() is not None


def _is_valid_human_reviewer(reviewer_id: str) -> bool:
    norm = (reviewer_id or "").strip().lower()
    if not norm or norm in BANNED_REVIEWER_IDS:
        return False
    if any(tok in norm for tok in ("agent", "bot", "gpt", "claude", "gemini", "codex", "auto_")):
        return False
    return len(norm) >= 3


def _normalize_decision(raw: str | None) -> str:
    decision = (raw or "").strip().upper()
    return ARCHIVED_DECISION_ALIASES.get(decision, decision)


def _valid_cause(cause: str, notes: str | None) -> bool:
    if cause in {"UNKNOWN", "OTHER"}:
        return bool((notes or "").strip())
    return cause in APPROVED_TAXONOMY or cause in ARCHIVED_CAUSE_GROUPS


def validate_failure_catalog_manifest(
    manifest_csv: Path,
    root: Path,
    expected_checkpoint_sha256: str | None = None,
    negative_manifest_json: Path | None = None,
    min_verified_target: int = 50,
    verify_files_on_disk: bool = True,
) -> dict[str, Any]:
    """Audit a blind-review failure catalog CSV and enforce anti-self-promotion."""
    root = root.resolve()
    violations: list[dict[str, str]] = []

    if not manifest_csv.is_file():
        return {
            "status": "ERROR",
            "acceptance_status": "BLOCKED",
            "violations": [{"case_id": "*", "code": "MANIFEST_NOT_FOUND", "detail": str(manifest_csv)}],
        }

    neg_by_id: dict[str, dict[str, Any]] = {}
    if negative_manifest_json is not None and negative_manifest_json.is_file():
        payload = json.loads(negative_manifest_json.read_text(encoding="utf-8"))
        for entry in payload.get("videos", []):
            if isinstance(entry, dict) and entry.get("video_id"):
                neg_by_id[str(entry["video_id"])] = entry

    with manifest_csv.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        cols = set(reader.fieldnames or [])
        missing_cols = sorted(REQUIRED_MANIFEST_COLUMNS - cols)
        if missing_cols:
            return {
                "status": "ERROR",
                "acceptance_status": "BLOCKED",
                "violations": [{
                    "case_id": "*",
                    "code": "MISSING_REQUIRED_COLUMNS",
                    "detail": ",".join(missing_cols),
                }],
            }
        rows = list(reader)

    seen_cases: set[str] = set()
    checkpoint_shas: set[str] = set()
    split_counts: Counter[str] = Counter()
    prediction_counts: Counter[str] = Counter()
    decision_counts: Counter[str] = Counter()
    taxonomy_counts: Counter[str] = Counter()

    verified_count = 0
    pending_count = 0
    extracted_existing_count = 0

    for row in rows:
        cid = (row.get("case_id") or "").strip()
        if not cid:
            violations.append({"case_id": "<empty>", "code": "EMPTY_CASE_ID", "detail": "Missing case_id"})
            continue
        if cid in seen_cases:
            violations.append({"case_id": cid, "code": "DUPLICATE_CASE_ID", "detail": cid})
        seen_cases.add(cid)

        split = (row.get("split_at_archive") or "unknown").strip().lower()
        split_counts[split] += 1

        pred_raw = (row.get("prediction") or "").strip().upper()
        if pred_raw.startswith("FIRE"):
            prediction_counts["FIRE"] += 1
        elif pred_raw.startswith("SMOKE"):
            prediction_counts["SMOKE"] += 1
        else:
            prediction_counts["OTHER"] += 1

        ckpt_sha = (row.get("checkpoint_sha256") or "").strip().lower()
        if not HEX_SHA256.fullmatch(ckpt_sha):
            violations.append({"case_id": cid, "code": "INVALID_CHECKPOINT_SHA", "detail": ckpt_sha})
        else:
            checkpoint_shas.add(ckpt_sha)
            if expected_checkpoint_sha256 and ckpt_sha != expected_checkpoint_sha256.lower():
                violations.append({
                    "case_id": cid,
                    "code": "CHECKPOINT_SHA_MISMATCH",
                    "detail": f"expected={expected_checkpoint_sha256.lower()} actual={ckpt_sha}",
                })

        vid = (row.get("video_id") or "").strip()
        src_sha = (row.get("source_video_sha256") or "").strip().lower()
        if not HEX_SHA256.fullmatch(src_sha):
            violations.append({"case_id": cid, "code": "INVALID_SOURCE_VIDEO_SHA", "detail": src_sha})
        elif vid in neg_by_id:
            manifest_vid_sha = str(neg_by_id[vid].get("sha256", "")).lower()
            if manifest_vid_sha and src_sha != manifest_vid_sha:
                violations.append({
                    "case_id": cid,
                    "code": "SOURCE_VIDEO_SHA_MISMATCH",
                    "detail": f"video={vid} manifest={manifest_vid_sha} row={src_sha}",
                })

        try:
            pts = float((row.get("pts_seconds") or "").strip())
            if not math.isfinite(pts) or pts < 0:
                raise ValueError("invalid PTS")
            if vid in neg_by_id:
                dur = neg_by_id[vid].get("duration_seconds")
                if dur is not None and float(dur) > 0 and pts > float(dur):
                    violations.append({
                        "case_id": cid,
                        "code": "PTS_EXCEEDS_DURATION",
                        "detail": f"pts={pts} > duration={dur}",
                    })
        except ValueError:
            violations.append({"case_id": cid, "code": "INVALID_PTS", "detail": str(row.get("pts_seconds"))})

        ev_rel = (row.get("evidence_frame_path") or "").strip()
        ev_sha = (row.get("evidence_frame_sha256") or "").strip().lower()
        if not HEX_SHA256.fullmatch(ev_sha):
            violations.append({"case_id": cid, "code": "INVALID_EVIDENCE_SHA", "detail": ev_sha})
        if verify_files_on_disk:
            ev_path = (root / ev_rel).resolve()
            if ev_rel and ev_path.is_file():
                extracted_existing_count += 1
                actual_ev_sha = _sha256_file(ev_path)
                if HEX_SHA256.fullmatch(ev_sha) and actual_ev_sha != ev_sha:
                    violations.append({
                        "case_id": cid,
                        "code": "EVIDENCE_IMAGE_SHA_MISMATCH",
                        "detail": f"expected={ev_sha} actual={actual_ev_sha}",
                    })
            else:
                violations.append({"case_id": cid, "code": "EVIDENCE_IMAGE_MISSING", "detail": ev_rel})

        status = (row.get("reviewer_status") or "").strip().upper()
        if status == "PENDING_REVIEW":
            pending_count += 1
            continue

        if status != "VERIFIED":
            violations.append({"case_id": cid, "code": "UNSUPPORTED_REVIEWER_STATUS", "detail": status})
            continue

        # Anti-self-promotion checks for any row claiming VERIFIED
        r1 = (row.get("reviewer_1_id") or "").strip()
        r2 = (row.get("reviewer_2_id") or "").strip()
        d1 = _normalize_decision(row.get("reviewer_1_decision"))
        d2 = _normalize_decision(row.get("reviewer_2_decision"))
        c1 = (row.get("reviewer_1_cause") or "").strip().upper()
        c2 = (row.get("reviewer_2_cause") or "").strip().upper()
        t1 = (row.get("reviewer_1_timestamp_utc") or "").strip()
        t2 = (row.get("reviewer_2_timestamp_utc") or "").strip()
        a1 = (row.get("reviewer_1_full_video_context_viewed") or "").strip().lower()
        a2 = (row.get("reviewer_2_full_video_context_viewed") or "").strip().lower()

        row_errors: list[str] = []
        if not _is_valid_human_reviewer(r1):
            row_errors.append(f"invalid_reviewer_1:{r1!r}")
        if not _is_valid_human_reviewer(r2):
            row_errors.append(f"invalid_reviewer_2:{r2!r}")
        if r1 and r2 and r1.lower() == r2.lower():
            row_errors.append("duplicate_reviewer_1_and_2")
        if d1 not in APPROVED_DECISIONS or d2 not in APPROVED_DECISIONS:
            row_errors.append(f"invalid_decision:{d1}/{d2}")
        if not _valid_cause(c1, row.get("reviewer_1_notes")) or not _valid_cause(c2, row.get("reviewer_2_notes")):
            row_errors.append(f"invalid_taxonomy:{c1}/{c2}")
        if not _valid_iso_with_tz(t1) or not _valid_iso_with_tz(t2):
            row_errors.append("missing_or_naive_timestamp")
        if a1 not in TRUTHY_ATTESTATIONS or a2 not in TRUTHY_ATTESTATIONS:
            row_errors.append("missing_full_video_attestation")

        final_decision = d1
        final_cause = c1
        if d1 != d2 or c1 != c2:
            adj_id = (row.get("adjudicator_id") or "").strip()
            adj_dec = _normalize_decision(row.get("adjudicated_decision"))
            adj_cause = (row.get("adjudicated_cause") or "").strip().upper()
            adj_ts = (row.get("adjudicated_timestamp_utc") or "").strip()
            if (
                not _is_valid_human_reviewer(adj_id)
                or adj_id.lower() in {r1.lower(), r2.lower()}
                or adj_dec not in APPROVED_DECISIONS
                or not _valid_iso_with_tz(adj_ts)
            ):
                row_errors.append("unresolved_disagreement_requires_independent_adjudicator")
            else:
                final_decision = adj_dec
            if c1 != c2 or adj_cause:
                if _valid_cause(adj_cause, row.get("adjudication_notes")):
                    final_cause = adj_cause
                else:
                    row_errors.append("missing_or_invalid_adjudicated_cause")

        if row_errors:
            violations.append({
                "case_id": cid,
                "code": "SELF_PROMOTION_OR_INCOMPLETE_REVIEW",
                "detail": "; ".join(row_errors),
            })
        else:
            verified_count += 1
            decision_counts[final_decision] += 1
            taxonomy_counts[ARCHIVED_CAUSE_GROUPS.get(final_cause, final_cause)] += 1

    if len(checkpoint_shas) > 1:
        violations.append({
            "case_id": "*",
            "code": "MIXED_CHECKPOINT_PROVENANCE",
            "detail": ",".join(sorted(checkpoint_shas)),
        })

    integrity_ok = len(violations) == 0
    acceptance_status = "PASS" if (integrity_ok and verified_count >= min_verified_target) else "BLOCKED"

    return {
        "status": "VALID_INTEGRITY" if integrity_ok else "INTEGRITY_VIOLATION",
        "acceptance_status": acceptance_status,
        "manifest_path": str(manifest_csv),
        "manifest_sha256": _sha256_file(manifest_csv),
        "counts": {
            "total_candidates": len(rows),
            "extracted_existing_on_disk": extracted_existing_count,
            "human_verified": verified_count,
            "pending_human_review": pending_count,
            "min_verified_target": min_verified_target,
            "shortfall_to_target": max(0, min_verified_target - verified_count),
            "violations_count": len(violations),
        },
        "checkpoint_shas_observed": sorted(checkpoint_shas),
        "split_distribution": dict(sorted(split_counts.items())),
        "prediction_class_distribution": dict(sorted(prediction_counts.items())),
        "verified_decision_distribution": dict(sorted(decision_counts.items())),
        "verified_taxonomy_distribution": dict(sorted(taxonomy_counts.items())),
        "violations": violations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Fail-closed validator for Week 6 Failure Catalog.")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--expected-checkpoint-sha256", type=str, default=None)
    parser.add_argument("--negative-manifest", type=Path, default=None)
    parser.add_argument("--min-verified", type=int, default=50)
    parser.add_argument("--output-json", type=Path, default=None)
    args = parser.parse_args(argv)

    report = validate_failure_catalog_manifest(
        manifest_csv=args.manifest,
        root=args.root,
        expected_checkpoint_sha256=args.expected_checkpoint_sha256,
        negative_manifest_json=args.negative_manifest,
        min_verified_target=args.min_verified,
    )
    rendered = json.dumps(report, indent=2, ensure_ascii=False)
    if args.output_json is not None:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if report["status"] == "VALID_INTEGRITY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
