"""Local human data review store for FireWatch near-duplicate and data-rights auditing."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import threading
import time
from typing import Any, Dict, List, Optional, Tuple
import uuid

EXPECTED_DEFAULT_CSV_SHA256 = "eeb7f2aac976e6cc27aab7cb4f67839943a5ba6511d280d16acaa48060e34c5b"
DEFAULT_LOCAL_CSV_PATH = Path(__file__).resolve().parents[1] / ".tools" / "firewatch-final-human-review.local.csv"

ALLOWED_DECISIONS: Tuple[str, ...] = (
    "SAME_SOURCE",
    "SAME_SCENE",
    "NEAR_DUPLICATE",
    "DISTINCT",
    "UNCERTAIN",
)
ALLOWED_RIGHTS_STATUSES: Tuple[str, ...] = (
    "PENDING",
    "APPROVED",
    "RESTRICTED",
    "REJECTED",
)
DEFAULT_DATASETS: Tuple[str, ...] = ("D-Fire", "VN", "FireSmokeLabeler")

_FILE_LOCKS_GUARD = threading.Lock()
_FILE_LOCKS: Dict[str, threading.RLock] = {}


def _lock_for(path: Path) -> threading.RLock:
    # Resolving an existing file can hold a Windows handle during another writer's replace.
    key = os.path.normcase(str(path.parent.resolve() / path.name))
    with _FILE_LOCKS_GUARD:
        if key not in _FILE_LOCKS:
            _FILE_LOCKS[key] = threading.RLock()
        return _FILE_LOCKS[key]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _sanitize_id(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_.-]+", "_", str(value or "").strip())
    if not cleaned:
        raise ValueError("Identifier cannot be empty")
    return cleaned


def safe_resolve_path(root: Path, rel_or_abs: str) -> Tuple[Optional[Path], str]:
    """Resolve a path strictly inside root, rejecting traversal and outside paths."""
    raw = str(rel_or_abs or "").strip()
    if not raw or "\x00" in raw:
        return None, "INVALID_PATH"
    try:
        root_resolved = root.resolve()
        candidate = Path(raw)
        if not candidate.is_absolute():
            candidate = root_resolved / candidate
        resolved = candidate.resolve()
        resolved.relative_to(root_resolved)
    except Exception:
        return None, "INVALID_PATH"
    if not resolved.is_file():
        return resolved, "MISSING_IMAGE"
    return resolved, "OK"


def verify_file_sha256(path: Path, expected_sha256: str) -> Tuple[bool, str]:
    actual = sha256_file(path)
    expected = str(expected_sha256 or "").strip().lower()
    if not expected:
        return True, actual
    return actual == expected, actual


def _atomic_write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.{uuid.uuid4().hex}.tmp"
    try:
        tmp.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        for attempt in range(6):
            try:
                os.replace(tmp, path)
                return
            except PermissionError:
                if os.name != "nt" or attempt == 5:
                    raise
                time.sleep(0.01 * 2**attempt)
    finally:
        tmp.unlink(missing_ok=True)


def _read_json_locked(path: Path, default: Any) -> Any:
    with _lock_for(path):
        if not path.is_file():
            return default
        return json.loads(path.read_text(encoding="utf-8"))


@dataclass(frozen=True)
class ReviewCase:
    """Immutable row loaded from the read-only source review CSV."""

    case_id: str
    provisional_group_id: str
    validation_source_hint: str
    train_source_hint: str
    validation_frame_id: str
    closest_train_frame_id: str
    validation_image: str
    validation_sha256: str
    closest_train_image: str
    train_sha256: str
    matched_training_frames: str
    phash_distance: str
    dhash_distance: str
    color_intersection: str
    human_status: str
    raw: Dict[str, str]


class HumanDataReviewStore:
    """Thread-safe local storage for independent dual human review, adjudication, and data rights."""

    def __init__(
        self,
        source_csv: Path,
        state_dir: Path,
        repo_root: Path,
        *,
        expected_csv_sha256: Optional[str] = None,
    ):
        self.source_csv = Path(source_csv).resolve()
        self.state_dir = Path(state_dir).resolve()
        self.repo_root = Path(repo_root).resolve()
        if not self.source_csv.is_file():
            raise FileNotFoundError(f"Source review CSV not found: {self.source_csv}")

        self.source_csv_sha256 = sha256_file(self.source_csv)
        if expected_csv_sha256 and self.source_csv_sha256 != expected_csv_sha256.strip().lower():
            raise ValueError(
                f"Source CSV SHA-256 mismatch: expected {expected_csv_sha256.lower()}, "
                f"found {self.source_csv_sha256}"
            )

        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.cases: List[ReviewCase] = self._load_cases()
        self.cases_by_id: Dict[str, ReviewCase] = {c.case_id: c for c in self.cases}

    def _load_cases(self) -> List[ReviewCase]:
        cases: List[ReviewCase] = []
        with self.source_csv.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                cid = str(row.get("case_id") or "").strip()
                if not cid:
                    continue
                cases.append(
                    ReviewCase(
                        case_id=cid,
                        provisional_group_id=str(row.get("provisional_group_id") or "").strip(),
                        validation_source_hint=str(row.get("validation_source_hint") or "").strip(),
                        train_source_hint=str(row.get("train_source_hint") or "").strip(),
                        validation_frame_id=str(row.get("validation_frame_id") or "").strip(),
                        closest_train_frame_id=str(row.get("closest_train_frame_id") or "").strip(),
                        validation_image=str(row.get("validation_image") or "").strip(),
                        validation_sha256=str(row.get("validation_sha256") or "").strip().lower(),
                        closest_train_image=str(row.get("closest_train_image") or "").strip(),
                        train_sha256=str(row.get("train_sha256") or "").strip().lower(),
                        matched_training_frames=str(row.get("matched_training_frames") or "").strip(),
                        phash_distance=str(row.get("phash_distance") or "").strip(),
                        dhash_distance=str(row.get("dhash_distance") or "").strip(),
                        color_intersection=str(row.get("color_intersection") or "").strip(),
                        human_status=str(row.get("human_status") or "PENDING").strip(),
                        raw=dict(row),
                    )
                )
        return cases

    @staticmethod
    def _estimate_timestamp_sec(frame_id_str: str, fps: float = 30.0) -> Optional[float]:
        try:
            fid = int(frame_id_str)
            return round(fid / max(1.0, fps), 2)
        except (TypeError, ValueError):
            return None

    def _inspect_image(self, rel_path: str, expected_sha: str) -> Dict[str, Any]:
        resolved, status = safe_resolve_path(self.repo_root, rel_path)
        actual_sha = None
        if status == "OK" and resolved is not None:
            matches, actual_sha = verify_file_sha256(resolved, expected_sha)
            if not matches:
                status = "SHA_MISMATCH"
        return {
            "requested_path": rel_path,
            "resolved_path": str(resolved) if resolved is not None else None,
            "status": status,
            "expected_sha256": expected_sha,
            "actual_sha256": actual_sha,
        }

    def _find_candidate_train_frames(self, case: ReviewCase, limit: int = 24) -> List[Dict[str, Any]]:
        train_info, status = safe_resolve_path(self.repo_root, case.closest_train_image)
        if train_info is None:
            return []
        parent = train_info.parent
        if not parent.is_dir() or not case.train_source_hint:
            return []
        prefix = case.train_source_hint
        matches = sorted(parent.glob(f"{prefix}*"))[:limit]
        out: List[Dict[str, Any]] = []
        for p in matches:
            try:
                rel = str(p.relative_to(self.repo_root)).replace("\\", "/")
            except ValueError:
                rel = str(p)
            out.append({"path": str(p), "rel_path": rel, "name": p.name})
        return out

    def _find_source_video(self, source_hint: str) -> Optional[str]:
        hint = str(source_hint or "").strip()
        if not hint:
            return None
        exts = (".mp4", ".avi", ".mov", ".mkv")
        search_dirs = [
            self.repo_root / "datasets",
            self.repo_root / "videovietnam",
            self.repo_root / "FireSmokeLabeler",
        ]
        for base in search_dirs:
            if not base.is_dir():
                continue
            for ext in exts:
                for match in base.rglob(f"*{hint}*{ext}"):
                    if match.is_file():
                        return str(match)
        return None

    def inspect_case_media(self, case_id: str) -> Dict[str, Any]:
        if case_id not in self.cases_by_id:
            raise KeyError(f"Unknown case_id: {case_id}")
        case = self.cases_by_id[case_id]
        val_media = self._inspect_image(case.validation_image, case.validation_sha256)
        train_media = self._inspect_image(case.closest_train_image, case.train_sha256)
        return {
            "case": case,
            "validation": val_media,
            "train": train_media,
            "validation_timestamp_est_sec": self._estimate_timestamp_sec(case.validation_frame_id),
            "train_timestamp_est_sec": self._estimate_timestamp_sec(case.closest_train_frame_id),
            "candidate_train_frames": self._find_candidate_train_frames(case),
            "validation_video_path": self._find_source_video(case.validation_source_hint),
            "train_video_path": self._find_source_video(case.train_source_hint),
        }

    def reviewer_file(self, reviewer: str) -> Path:
        return self.state_dir / f"reviewer_{_sanitize_id(reviewer)}.json"

    def get_reviewer_decisions(self, reviewer: str) -> Dict[str, Dict[str, Any]]:
        path = self.reviewer_file(reviewer)
        data = _read_json_locked(path, {"reviewer": reviewer, "decisions": {}})
        return dict(data.get("decisions", {}))

    def save_decision(
        self,
        *,
        case_id: str,
        reviewer: str,
        decision: str,
        source_video_ids: str = "",
        confirmed_scene_group: str = "",
        evidence_ref: str = "",
        reason: str = "",
        allow_update: bool = True,
    ) -> Dict[str, Any]:
        if case_id not in self.cases_by_id:
            raise KeyError(f"Unknown case_id: {case_id}")
        rev_clean = _sanitize_id(reviewer)
        if decision not in ALLOWED_DECISIONS:
            raise ValueError(f"Invalid decision '{decision}'; allowed: {ALLOWED_DECISIONS}")

        path = self.reviewer_file(rev_clean)
        with _lock_for(path):
            data = (
                json.loads(path.read_text(encoding="utf-8"))
                if path.is_file()
                else {"reviewer": reviewer.strip(), "source_csv_sha256": self.source_csv_sha256, "decisions": {}}
            )
            decisions = data.setdefault("decisions", {})
            existing = decisions.get(case_id)
            if existing is not None and not allow_update:
                raise ValueError(f"Duplicate submission for case_id={case_id} by reviewer={rev_clean}")

            revision = int(existing.get("revision", 0)) + 1 if existing else 1
            record = {
                "case_id": case_id,
                "reviewer": reviewer.strip(),
                "decision": decision,
                "source_video_ids": str(source_video_ids or "").strip(),
                "confirmed_scene_group": str(confirmed_scene_group or "").strip(),
                "evidence_ref": str(evidence_ref or "").strip(),
                "reason": str(reason or "").strip(),
                "reviewed_at_utc": utc_now_iso(),
                "revision": revision,
                "status": "PENDING" if decision == "UNCERTAIN" else "REVIEWED",
                "source_csv_sha256": self.source_csv_sha256,
            }
            decisions[case_id] = record
            _atomic_write_json(path, data)
            return dict(record)

    def get_progress(self, reviewer: str) -> Dict[str, int]:
        decisions = self.get_reviewer_decisions(reviewer)
        total = len(self.cases)
        reviewed = sum(
            1
            for c in self.cases
            if c.case_id in decisions and decisions[c.case_id].get("decision") != "UNCERTAIN"
        )
        uncertain = sum(
            1
            for c in self.cases
            if c.case_id in decisions and decisions[c.case_id].get("decision") == "UNCERTAIN"
        )
        pending = total - reviewed
        return {
            "total_cases": total,
            "reviewed_cases": reviewed,
            "uncertain_cases": uncertain,
            "pending_cases": pending,
        }

    def get_resume_index(self, reviewer: str) -> int:
        decisions = self.get_reviewer_decisions(reviewer)
        for idx, c in enumerate(self.cases):
            rec = decisions.get(c.case_id)
            if rec is None or rec.get("decision") == "UNCERTAIN":
                return idx
        return 0

    def get_adjudication_comparison(
        self,
        case_id: str,
        reviewer_a: str,
        reviewer_b: str,
    ) -> Dict[str, Any]:
        if case_id not in self.cases_by_id:
            raise KeyError(f"Unknown case_id: {case_id}")
        if _sanitize_id(reviewer_a) == _sanitize_id(reviewer_b):
            raise ValueError("Two distinct reviewers are required for adjudication")
        dec_a = self.get_reviewer_decisions(reviewer_a).get(case_id)
        dec_b = self.get_reviewer_decisions(reviewer_b).get(case_id)
        if dec_a is None or dec_b is None:
            raise PermissionError(
                "Both independent reviewers must submit decisions before viewing comparison"
            )
        da = dec_a["decision"]
        db = dec_b["decision"]
        if da == "UNCERTAIN" or db == "UNCERTAIN":
            comp_status = "PENDING_UNCERTAIN"
        elif da == db:
            comp_status = "AGREED"
        else:
            comp_status = "DISAGREED"
        return {
            "case_id": case_id,
            "reviewer_a": dec_a,
            "reviewer_b": dec_b,
            "comparison_status": comp_status,
        }

    def list_ready_adjudications(self, reviewer_a: str, reviewer_b: str) -> List[Dict[str, Any]]:
        if _sanitize_id(reviewer_a) == _sanitize_id(reviewer_b):
            return []
        decs_a = self.get_reviewer_decisions(reviewer_a)
        decs_b = self.get_reviewer_decisions(reviewer_b)
        ready: List[Dict[str, Any]] = []
        for c in self.cases:
            if c.case_id in decs_a and c.case_id in decs_b:
                ready.append(self.get_adjudication_comparison(c.case_id, reviewer_a, reviewer_b))
        return ready

    @property
    def adjudication_file(self) -> Path:
        return self.state_dir / "adjudications.json"

    def get_adjudications(self) -> Dict[str, Dict[str, Any]]:
        data = _read_json_locked(self.adjudication_file, {"adjudications": {}})
        return dict(data.get("adjudications", {}))

    def save_adjudication(
        self,
        *,
        case_id: str,
        adjudicator: str,
        reviewer_a: str,
        reviewer_b: str,
        final_decision: str,
        source_video_ids: str = "",
        confirmed_scene_group: str = "",
        evidence_ref: str = "",
        reason: str = "",
    ) -> Dict[str, Any]:
        comp = self.get_adjudication_comparison(case_id, reviewer_a, reviewer_b)
        adj_clean = _sanitize_id(adjudicator)
        if final_decision not in ALLOWED_DECISIONS:
            raise ValueError(f"Invalid final_decision: {final_decision}")
        if final_decision != "UNCERTAIN" and (not str(reason).strip() or not str(evidence_ref).strip()):
            raise ValueError("Resolved adjudication requires non-empty reason and evidence_ref")

        with _lock_for(self.adjudication_file):
            data = (
                json.loads(self.adjudication_file.read_text(encoding="utf-8"))
                if self.adjudication_file.is_file()
                else {"source_csv_sha256": self.source_csv_sha256, "adjudications": {}}
            )
            record = {
                "case_id": case_id,
                "adjudicator": adj_clean,
                "reviewer_a": reviewer_a,
                "reviewer_b": reviewer_b,
                "reviewer_a_decision": comp["reviewer_a"]["decision"],
                "reviewer_b_decision": comp["reviewer_b"]["decision"],
                "comparison_status": comp["comparison_status"],
                "final_decision": final_decision,
                "adjudication_status": "PENDING" if final_decision == "UNCERTAIN" else "RESOLVED",
                "source_video_ids": str(source_video_ids or "").strip(),
                "confirmed_scene_group": str(confirmed_scene_group or "").strip(),
                "evidence_ref": str(evidence_ref or "").strip(),
                "reason": str(reason or "").strip(),
                "adjudicated_at_utc": utc_now_iso(),
                "source_csv_sha256": self.source_csv_sha256,
            }
            data.setdefault("adjudications", {})[case_id] = record
            _atomic_write_json(self.adjudication_file, data)
            return dict(record)

    @property
    def data_rights_file(self) -> Path:
        return self.state_dir / "data_rights_register.json"

    def load_data_rights(self) -> List[Dict[str, str]]:
        default_entries = [
            {
                "dataset": ds,
                "source_url": "",
                "owner_or_provider": "",
                "license": "",
                "research_permission": "",
                "training_permission": "",
                "redistribution_permission": "",
                "evidence_ref": "",
                "review_status": "PENDING",
                "updated_at_utc": "",
            }
            for ds in DEFAULT_DATASETS
        ]
        data = _read_json_locked(self.data_rights_file, {"entries": default_entries})
        return list(data.get("entries", default_entries))

    def save_data_rights_entry(self, entry: Dict[str, str]) -> Dict[str, str]:
        dataset = str(entry.get("dataset") or "").strip()
        if not dataset:
            raise ValueError("Dataset name is required")
        status = str(entry.get("review_status") or "PENDING").strip().upper()
        if status not in ALLOWED_RIGHTS_STATUSES:
            raise ValueError(f"Invalid review_status: {status}")
        if status == "APPROVED" and (
            not str(entry.get("evidence_ref") or "").strip()
            or not str(entry.get("license") or "").strip()
        ):
            raise ValueError("Cannot mark data rights APPROVED without license and evidence_ref")

        cleaned = {
            "dataset": dataset,
            "source_url": str(entry.get("source_url") or "").strip(),
            "owner_or_provider": str(entry.get("owner_or_provider") or "").strip(),
            "license": str(entry.get("license") or "").strip(),
            "research_permission": str(entry.get("research_permission") or "").strip(),
            "training_permission": str(entry.get("training_permission") or "").strip(),
            "redistribution_permission": str(entry.get("redistribution_permission") or "").strip(),
            "evidence_ref": str(entry.get("evidence_ref") or "").strip(),
            "review_status": status,
            "updated_at_utc": utc_now_iso(),
        }
        with _lock_for(self.data_rights_file):
            entries = self.load_data_rights()
            replaced = False
            for idx, item in enumerate(entries):
                if item.get("dataset") == dataset:
                    entries[idx] = cleaned
                    replaced = True
                    break
            if not replaced:
                entries.append(cleaned)
            _atomic_write_json(self.data_rights_file, {"entries": entries})
            return cleaned

    def export_reviewer_results(self, reviewer: str, out_dir: Path) -> Dict[str, Path]:
        out_dir = Path(out_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        rev_clean = _sanitize_id(reviewer)
        decisions = self.get_reviewer_decisions(rev_clean)
        rows = [decisions[c.case_id] for c in self.cases if c.case_id in decisions]

        csv_path = out_dir / f"reviewer_{rev_clean}_decisions.csv"
        json_path = out_dir / f"reviewer_{rev_clean}_decisions.json"
        fields = [
            "case_id",
            "reviewer",
            "decision",
            "source_video_ids",
            "confirmed_scene_group",
            "evidence_ref",
            "reason",
            "reviewed_at_utc",
            "revision",
            "status",
            "source_csv_sha256",
        ]
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for r in rows:
                writer.writerow({k: r.get(k, "") for k in fields})
        _atomic_write_json(
            json_path,
            {
                "reviewer": reviewer,
                "source_csv_sha256": self.source_csv_sha256,
                "progress": self.get_progress(rev_clean),
                "decisions": rows,
            },
        )
        return {"csv": csv_path, "json": json_path}

    def export_adjudications(self, out_dir: Path) -> Dict[str, Path]:
        out_dir = Path(out_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        adjs = self.get_adjudications()
        rows = [adjs[c.case_id] for c in self.cases if c.case_id in adjs]
        csv_path = out_dir / "adjudications_export.csv"
        json_path = out_dir / "adjudications_export.json"
        fields = [
            "case_id",
            "adjudicator",
            "reviewer_a",
            "reviewer_b",
            "reviewer_a_decision",
            "reviewer_b_decision",
            "comparison_status",
            "final_decision",
            "adjudication_status",
            "source_video_ids",
            "confirmed_scene_group",
            "evidence_ref",
            "reason",
            "adjudicated_at_utc",
            "source_csv_sha256",
        ]
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for r in rows:
                writer.writerow({k: r.get(k, "") for k in fields})
        _atomic_write_json(
            json_path,
            {"source_csv_sha256": self.source_csv_sha256, "adjudications": rows},
        )
        return {"csv": csv_path, "json": json_path}

    def export_data_rights(self, out_dir: Path) -> Dict[str, Path]:
        out_dir = Path(out_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        entries = self.load_data_rights()
        csv_path = out_dir / "data_rights_register.csv"
        json_path = out_dir / "data_rights_register.json"
        fields = [
            "dataset",
            "source_url",
            "owner_or_provider",
            "license",
            "research_permission",
            "training_permission",
            "redistribution_permission",
            "evidence_ref",
            "review_status",
            "updated_at_utc",
        ]
        with csv_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            for r in entries:
                writer.writerow({k: r.get(k, "") for k in fields})
        _atomic_write_json(json_path, {"entries": entries})
        return {"csv": csv_path, "json": json_path}
