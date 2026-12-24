#!/usr/bin/env python3
"""Validation Gate Auditor and Certification Engine for Week 6.

Evaluates the comprehensive readiness of the FireWatch Validation Gate
across 4 mandatory dimensions:
1. Dual-human cross-verification of 5 validation positive events.
2. Technical and human content verification of 13 validation negative videos.
3. Total valid FAR exposure reconciliation against De Cuong NCKH (5.0 hours / 18,000s).
4. Complete scientific provenance and lineage tracking.

Enforces Gate Status logic:
- PASSED: All mandatory criteria met with valid evidence.
- PARTIAL: Partial progress achieved, but insufficient for Phase 3.
- BLOCKED: Active blockers present (e.g. pending reviews, truncated streams, zero exposure).

Generates:
- runs/audits/week6/validation_gate_final_report.md
- runs/audits/week6/validation_gate_result.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import errno
import hashlib
import json
import logging
import math
import os
import re
import stat
import subprocess
import tempfile
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import cv2
import yaml

ROOT = Path(__file__).resolve().parent.parent

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
LOG = logging.getLogger("validation_gate_auditor")

TARGET_POSITIVE_EVENTS = {
    "VAL_POS_07_FIRE": {"video_id": "POS_07", "label": "FIRE", "source_line": 11},
    "VAL_POS_08_FIRE": {"video_id": "POS_08", "label": "FIRE", "source_line": 12},
    "VAL_POS_08_SMOKE": {"video_id": "POS_08", "label": "SMOKE", "source_line": 13},
    "VAL_POS_17_SMOKE": {"video_id": "POS_17", "label": "SMOKE", "source_line": 27},
    "VAL_POS_18_SMOKE": {"video_id": "POS_18", "label": "SMOKE", "source_line": 28},
}

EXPECTED_VAL_NEG_VIDEOS = {
    "VN_NEG_03", "VN_NEG_42", "VN_NEG_43", "VN_NEG_44", "VN_NEG_45",
    "VN_NEG_46", "VN_NEG_47", "VN_NEG_48", "VN_NEG_49", "VN_NEG_50",
    "VN_NEG_51", "VN_NEG_52", "VN_NEG_53"
}

DISALLOWED_REVIEWERS = {
    "", "none", "null", "system", "auto", "script", "bot", "unassigned",
    "n/a", "pending", "annotator_pending", "unknown"
}

SOP_ONSET_TOLERANCE_SEC = 0.5
TARGET_FAR_EXPOSURE_SEC = 18000.0  # 5.0 hours required by De Cuong NCKH


class ValidationInputError(ValueError):
    """Input failure with machine-readable provenance and location."""

    def __init__(self, code: str, path: Path | str, *, row: int | None = None,
                 field: str | None = None, detail: str = "") -> None:
        self.issue = {
            "code": code,
            "file": str(path),
            "row": row,
            "field": field,
            "detail": detail,
        }
        location = f" row={row}" if row is not None else ""
        location += f" field={field}" if field else ""
        super().__init__(f"{code}:{location} {detail}".strip())


def load_approved_dataset_root(repo_root: Path) -> Path:
    """Load the sole configured negative media root; never fall back implicitly."""
    if not isinstance(repo_root, Path):
        raise ValidationInputError(
            "DATASET_ROOT_INVALID", str(repo_root),
            detail="repo_root must be a Path",
        )
    config_path = repo_root / "configs" / "negative_video_ingestion.yaml"
    try:
        resolved_repo = repo_root.resolve(strict=True)
        resolved_config = config_path.resolve(strict=True)
        resolved_config.relative_to(resolved_repo)
        with resolved_config.open("r", encoding="utf-8", errors="strict") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise ValidationInputError("DATASET_ROOT_CONFIG_INVALID", config_path)
            config = yaml.safe_load(stream)
    except FileNotFoundError as exc:
        raise ValidationInputError("DATASET_ROOT_CONFIG_MISSING", config_path) from exc
    except ValidationInputError:
        raise
    except (OSError, RuntimeError, ValueError, UnicodeError, yaml.YAMLError) as exc:
        raise ValidationInputError("DATASET_ROOT_CONFIG_UNREADABLE", config_path, detail=str(exc)) from exc
    storage = config.get("storage") if isinstance(config, dict) else None
    value = storage.get("negative_videos_dir") if isinstance(storage, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValidationInputError("DATASET_ROOT_NOT_CONFIGURED", config_path, field="storage.negative_videos_dir")
    configured = Path(value.strip())
    if configured.is_absolute() or ".." in configured.parts:
        raise ValidationInputError("DATASET_ROOT_INVALID", config_path, field="storage.negative_videos_dir")
    try:
        root = (resolved_repo / configured).resolve(strict=True)
        root.relative_to(resolved_repo)
        is_dir = root.is_dir()
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValidationInputError("DATASET_ROOT_INVALID", config_path,
                                   field="storage.negative_videos_dir", detail=str(exc)) from exc
    if not is_dir:
        raise ValidationInputError("DATASET_ROOT_INVALID", config_path,
                                   field="storage.negative_videos_dir", detail="configured root is not a directory")
    return root


class _NotRegularMediaFileError(OSError):
    """Raised when a media path or opened descriptor is not a regular file."""


class _InvalidMediaRootError(OSError):
    """The approved root could not be validated independently of the media path."""


def _media_platform_name() -> str:
    return os.name


def _supports_dir_fd_open() -> bool:
    return os.open in os.supports_dir_fd


def _classify_media_oserror(exc: OSError, *, default_status: str) -> dict[str, Any]:
    """Map structured OS errno codes to fail-closed media verification results."""
    err_no = getattr(exc, "errno", None)
    if err_no == errno.ELOOP:
        return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
    if err_no == errno.ENOENT:
        return {"status": "MISSING_FILE", "sha256": None, "error": "MISSING_FILE"}
    if err_no in (errno.EACCES, errno.EPERM):
        return {"status": "UNREADABLE_FILE", "sha256": None, "error": "UNREADABLE_FILE"}
    if err_no == errno.EISDIR:
        return {"status": "INVALID_PATH", "sha256": None, "error": "NOT_REGULAR_FILE"}
    if err_no == errno.ENOTDIR:
        return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
    return {"status": default_status, "sha256": None, "error": default_status}


def _is_symlink_or_reparse_point(info: os.stat_result) -> bool:
    """Return True if lstat metadata marks a symlink or Windows NTFS reparse point/junction."""
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    if reparse_flag and (getattr(info, "st_file_attributes", 0) & reparse_flag):
        return True
    if getattr(info, "st_reparse_tag", 0) != 0:
        return True
    return False


def _approved_media_root_identity(root: Path) -> tuple[int, int]:
    try:
        info = os.lstat(os.fspath(root))
    except OSError as exc:
        raise _InvalidMediaRootError(exc.errno, "cannot inspect approved root", os.fspath(root)) from exc
    if _is_symlink_or_reparse_point(info) or not stat.S_ISDIR(info.st_mode):
        raise _InvalidMediaRootError(errno.ENOTDIR, "approved root is not a plain directory", os.fspath(root))
    return info.st_dev, info.st_ino


def _close_fd_safely(fd: int) -> None:
    """Close an OS file descriptor during error cleanup without masking the original error."""
    try:
        os.close(fd)
    except OSError as close_exc:
        if getattr(close_exc, "errno", None) != errno.EBADF:
            LOG.warning("Failed to close media fd %s during cleanup: %s", fd, close_exc)


def _open_media_file(path: Path, approved_root: Path | None = None):
    """Open a media file for binary hashing under Direction 1 (open-time containment + OS boundary).

    Security model distinction:
    - Open-time containment (POSIX): pins ``approved_root`` with
      ``O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC`` and traverses every relative
      path component via ``os.open(..., dir_fd=...)`` with ``O_NOFOLLOW | O_DIRECTORY``
      on intermediate directories and ``O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC`` on the leaf.
      Refuses insecure fallback if ``approved_root``, ``O_NOFOLLOW``, ``O_DIRECTORY``,
      or ``dir_fd`` support is unavailable (raises ``ENOTSUP``).
      Note: ``openat2`` is intentionally not used until syscall behavior is explicitly
      analyzed and kernel-tested; step-by-step ``dir_fd`` traversal blocks leaf and
      parent-directory symlink swaps at syscall time, while concurrent ``rename(2)`` of
      an already-opened intermediate directory is caught before hashing by pre-read
      re-resolution/identity checks.
    - Read-time integrity vs. continuous read-time containment / immutable snapshot:
      once a file descriptor is open, neither ``openat`` nor ``O_NOFOLLOW`` prevents a
      concurrent writer with write/rename privileges in ``approved_root`` from moving a
      directory out during hashing (W3/W4) or performing a same-inode double-rename.
      Continuous read-time containment requires an external OS/filesystem write/rename
      boundary (e.g., dedicated read-only volume/ACL with no concurrent writers; note
      that ``statvfs(ST_RDONLY)`` alone is not sole proof that no writer exists on
      another mount or namespace).
    - Windows (``nt``): lacks POSIX ``dir_fd`` and ``O_NOFOLLOW``; performs best-effort
      ``os.lstat`` checks on ``approved_root``, intermediate directories, and leaf
      before ``os.open(..., O_RDONLY | O_BINARY)`` + ``os.fstat(fd)``. Does NOT provide
      POSIX ``dir_fd``/``O_NOFOLLOW`` or atomic snapshot guarantees.
    - Other platforms: fails closed with ``ENOTSUP`` without falling back.
    """
    platform_name = _media_platform_name()
    raw_path = os.fspath(path)

    if platform_name == "posix":
        o_nofollow = getattr(os, "O_NOFOLLOW", None)
        o_directory = getattr(os, "O_DIRECTORY", None)
        if (approved_root is None
                or o_nofollow is None
                or o_directory is None
                or not _supports_dir_fd_open()):
            raise OSError(
                errno.ENOTSUP,
                "approved_root, O_NOFOLLOW, O_DIRECTORY, and dir_fd support are required "
                "for safe POSIX media open; refusing insecure fallback",
                raw_path,
            )
        rel_parts = path.relative_to(approved_root).parts
        if not rel_parts:
            raise _NotRegularMediaFileError(errno.EISDIR, "target resolves to approved_root", raw_path)
        for part in rel_parts:
            if not part or part in (".", "..") or "/" in part or "\\" in part:
                raise ValueError(f"invalid relative path component: {part!r}")

        o_cloexec = getattr(os, "O_CLOEXEC", 0)
        o_nonblock = getattr(os, "O_NONBLOCK", 0)
        root_flags = os.O_RDONLY | o_directory | o_nofollow | o_cloexec
        dir_flags = os.O_RDONLY | o_directory | o_nofollow | o_cloexec
        leaf_flags = os.O_RDONLY | o_nofollow | o_nonblock | o_cloexec

        cur_fd: int | None = None
        try:
            try:
                cur_fd = os.open(os.fspath(approved_root), root_flags)
                root_info = os.fstat(cur_fd)
            except OSError as exc:
                raise _InvalidMediaRootError(exc.errno, "cannot pin approved root", os.fspath(approved_root)) from exc
            if not stat.S_ISDIR(root_info.st_mode):
                raise _InvalidMediaRootError(errno.ENOTDIR, "approved root is not a directory", os.fspath(approved_root))
            for dirname in rel_parts[:-1]:
                next_fd = os.open(dirname, dir_flags, dir_fd=cur_fd)
                old_fd = cur_fd
                cur_fd = next_fd
                _close_fd_safely(old_fd)
            fd = os.open(rel_parts[-1], leaf_flags, dir_fd=cur_fd)
        finally:
            if cur_fd is not None:
                _close_fd_safely(cur_fd)

    elif platform_name == "nt":
        if approved_root is not None:
            _approved_media_root_identity(approved_root)
            rel_parts = path.relative_to(approved_root).parts
            if not rel_parts:
                raise _NotRegularMediaFileError(errno.EISDIR, "target resolves to approved_root", raw_path)
            probe = approved_root
            for dirname in rel_parts[:-1]:
                probe = probe / dirname
                dir_info = os.lstat(os.fspath(probe))
                if _is_symlink_or_reparse_point(dir_info):
                    raise OSError(errno.ELOOP, "parent directory symbolic link or reparse point refused on media open", os.fspath(probe))
                if not stat.S_ISDIR(dir_info.st_mode):
                    raise OSError(errno.ENOTDIR, "parent path is not a directory", os.fspath(probe))
        link_info = os.lstat(raw_path)
        if _is_symlink_or_reparse_point(link_info):
            raise OSError(errno.ELOOP, "symbolic link or reparse point refused on media open", raw_path)
        if not stat.S_ISREG(link_info.st_mode):
            raise _NotRegularMediaFileError(errno.EINVAL, "not a regular file", raw_path)
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
        fd = os.open(raw_path, flags)

    else:
        raise OSError(
            errno.ENOTSUP,
            f"safe no-follow media open is unsupported on platform '{platform_name}'",
            raw_path,
        )

    stream_fd_owned = False
    try:
        fd_stat = os.fstat(fd)
        if not stat.S_ISREG(fd_stat.st_mode):
            raise _NotRegularMediaFileError(errno.EINVAL, "not a regular file", raw_path)
        stream = os.fdopen(fd, "rb")
        stream_fd_owned = True
        return stream
    except BaseException:
        if not stream_fd_owned:
            _close_fd_safely(fd)
        raise


def _open_negative_manifest(path: Path):
    return path.open("r", encoding="utf-8", errors="strict", newline="")


@contextmanager
def _media_stream_for_hashing(path: Path, approved_root: Path):
    stream = _open_media_file(path, approved_root)
    try:
        yield stream
    except BaseException:
        try:
            stream.close()
        except Exception:
            LOG.warning("Failed to close media stream while handling a verification error: %s", path, exc_info=True)
        raise
    else:
        try:
            stream.close()
        except Exception as exc:
            LOG.warning("Failed to close media stream: %s", path, exc_info=True)
            raise OSError(errno.EIO, "media stream close failed", os.fspath(path)) from exc


def _resolve_media_path(path: Path) -> Path:
    return path.resolve(strict=True)


def _stat_media_path(path: Path) -> os.stat_result:
    return path.stat()


def _sha256_stream(stream) -> str:
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(chunk)
    return digest.hexdigest()


def verify_media_sha256(file_path: str, approved_root: Path,
                        sha_actual: str, sha_expected: str,
                        repo_root: Path | None = None) -> dict[str, Any]:
    """Resolve under one approved root and hash one opened regular-file handle.

    Threat-model boundary (Direction 1 — open-time containment + OS permission boundary):
    - Open-time containment: checks ``approved_root`` symlink/identity and delegates
      opening to ``_open_media_file(resolved, root)`` (POSIX ``dir_fd`` + ``O_NOFOLLOW``
      + ``O_DIRECTORY``; Windows best-effort ``lstat`` + ``os.open``).
    - Read-time integrity (best-effort detection, NOT continuous read-time containment
      or an immutable snapshot): pre/post ``stat``/``fstat``/``resolve`` checks detect
      mutations, root swaps, and single-rename escapes, but cannot prevent an OS writer
      with write/rename permission inside ``approved_root`` from moving a directory
      after pre-read checks (W3/W4) or performing a same-inode double-rename.
      Continuous read-time containment requires OS-level write/rename isolation of
      ``approved_root`` (not merely checking ``statvfs(ST_RDONLY)``).
    """
    if repo_root is None:
        repo_root = ROOT
    if not isinstance(approved_root, Path) or not isinstance(repo_root, Path):
        return {"status": "INVALID_ROOT", "sha256": None, "error": "INVALID_ROOT"}
    try:
        resolved_repo = repo_root.resolve(strict=True)
        root = approved_root.resolve(strict=True)
        root.relative_to(resolved_repo)
        root_identity = _approved_media_root_identity(root)
    except (FileNotFoundError, PermissionError, RuntimeError, OSError, ValueError):
        return {"status": "INVALID_ROOT", "sha256": None, "error": "INVALID_ROOT"}

    if not is_valid_sha256_hex(sha_actual) or not is_valid_sha256_hex(sha_expected):
        return {"status": "INVALID_HASH", "sha256": None, "error": "INVALID_HASH"}
    sha_actual_norm = sha_actual.strip().lower()
    sha_expected_norm = sha_expected.strip().lower()
    if sha_actual_norm != sha_expected_norm:
        return {"status": "HASH_MISMATCH", "sha256": None, "error": "HASH_MISMATCH"}
    if not isinstance(file_path, str) or not file_path.strip():
        return {"status": "MISSING_FILE", "sha256": None, "error": "MISSING_FILE"}

    try:
        requested = Path(file_path.strip())
        if ".." in requested.parts:
            return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
        if requested.is_absolute():
            candidate = requested
        else:
            root_prefix = root.relative_to(resolved_repo).parts
            candidate = (resolved_repo / requested if requested.parts[:len(root_prefix)] == root_prefix
                         else root / requested)
        try:
            candidate.absolute().relative_to(root)
        except ValueError:
            return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
        resolved = _resolve_media_path(candidate)
        resolved.relative_to(root)
        candidate_stat = _stat_media_path(resolved)
    except FileNotFoundError:
        return {"status": "MISSING_FILE", "sha256": None, "error": "MISSING_FILE"}
    except PermissionError:
        return {"status": "UNREADABLE_FILE", "sha256": None, "error": "UNREADABLE_FILE"}
    except RuntimeError:
        return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
    except OSError as exc:
        return _classify_media_oserror(exc, default_status="INVALID_PATH")
    except ValueError:
        return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
    if not stat.S_ISREG(candidate_stat.st_mode):
        return {"status": "INVALID_PATH", "sha256": None, "error": "NOT_REGULAR_FILE"}

    def identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
        return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    try:
        with _media_stream_for_hashing(resolved, root) as stream:
            before = os.fstat(stream.fileno())
            if not stat.S_ISREG(before.st_mode):
                return {"status": "INVALID_PATH", "sha256": None, "error": "NOT_REGULAR_FILE"}
            # Re-verify root identity, containment, and handle identity BEFORE reading any bytes.
            if _approved_media_root_identity(root) != root_identity:
                return {"status": "INVALID_ROOT", "sha256": None, "error": "INVALID_ROOT"}
            resolved_before = _resolve_media_path(resolved)
            candidate_resolved_before = (
                _resolve_media_path(candidate) if candidate != resolved else resolved_before
            )
            try:
                resolved_before.relative_to(root)
                candidate_resolved_before.relative_to(root)
            except ValueError:
                return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
            if (identity(candidate_stat) != identity(before)
                    or resolved_before != resolved
                    or candidate_resolved_before != resolved):
                return {"status": "FILE_CHANGED_DURING_READ", "sha256": None, "error": "FILE_CHANGED_DURING_READ"}
            # Path resolution above can observe a different root than the earlier check.
            if _approved_media_root_identity(root) != root_identity:
                return {"status": "INVALID_ROOT", "sha256": None, "error": "INVALID_ROOT"}
            actual_digest = _sha256_stream(stream)
            after = os.fstat(stream.fileno())
            if _approved_media_root_identity(root) != root_identity:
                return {"status": "INVALID_ROOT", "sha256": None, "error": "INVALID_ROOT"}
            path_after = _stat_media_path(resolved)
            resolved_after = _resolve_media_path(resolved)
            candidate_resolved_after = (
                _resolve_media_path(candidate) if candidate != resolved else resolved_after
            )
    except _InvalidMediaRootError:
        return {"status": "INVALID_ROOT", "sha256": None, "error": "INVALID_ROOT"}
    except _NotRegularMediaFileError:
        return {"status": "INVALID_PATH", "sha256": None, "error": "NOT_REGULAR_FILE"}
    except FileNotFoundError:
        return {"status": "MISSING_FILE", "sha256": None, "error": "MISSING_FILE"}
    except PermissionError:
        return {"status": "UNREADABLE_FILE", "sha256": None, "error": "UNREADABLE_FILE"}
    except RuntimeError:
        return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
    except OSError as exc:
        return _classify_media_oserror(exc, default_status="UNREADABLE_FILE")
    except ValueError:
        return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}

    try:
        resolved_after.relative_to(root)
        candidate_resolved_after.relative_to(root)
    except ValueError:
        return {"status": "INVALID_PATH", "sha256": None, "error": "INVALID_PATH"}
    if (identity(candidate_stat) != identity(before)
            or identity(before) != identity(after)
            or identity(after) != identity(path_after)
            or resolved_after != resolved
            or candidate_resolved_after != resolved):
        return {"status": "FILE_CHANGED_DURING_READ", "sha256": None, "error": "FILE_CHANGED_DURING_READ"}
    if actual_digest != sha_expected_norm or actual_digest != sha_actual_norm:
        return {"status": "HASH_MISMATCH", "sha256": actual_digest, "error": "HASH_MISMATCH"}
    return {"status": "HASH_MATCH", "sha256": actual_digest, "error": None}


def sha256_file(path: Path) -> str:
    """Compute SHA-256 checksum of a file on disk."""
    if not path.exists():
        return "FILE_NOT_FOUND"
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def parse_iso_timestamp(ts_str: str) -> bool:
    """Validate whether a string is a valid ISO 8601 date/timestamp."""
    if not ts_str:
        return False
    clean = ts_str.strip().replace("Z", "+00:00")
    try:
        datetime.datetime.fromisoformat(clean)
        return True
    except ValueError:
        pass
    try:
        datetime.datetime.strptime(clean, "%Y-%m-%d")
        return True
    except ValueError:
        return False


SHA256_HEX_REGEX = re.compile(r"^[0-9a-fA-F]{64}$")


def _is_finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value))
    except (OverflowError, TypeError, ValueError):
        return False


def is_valid_sha256_hex(val: str) -> bool:
    """Validate whether string is a valid 64-character hexadecimal SHA-256 hash."""
    if not val or not isinstance(val, str):
        return False
    return bool(SHA256_HEX_REGEX.match(val.strip()))


def get_video_duration(video_path: Path) -> float:
    """Read physical video duration via OpenCV."""
    if not video_path.exists():
        return 0.0
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return 0.0
    fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
    frames = cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0
    cap.release()
    return (frames / fps) if fps > 0.0 else 0.0


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    """Write JSON data to disk atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_fd, temp_path = tempfile.mkstemp(dir=str(path.parent), prefix="tmp_gate_", suffix=".json")
    try:
        with os.fdopen(temp_fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(temp_path, path)
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


class ValidationGateAuditor:
    """Rigorous audit and certification engine for the Validation Gate."""

    def __init__(
        self,
        gt_worksheet_path: Path,
        events_jsonl_path: Path,
        neg_manifest_path: Path,
        split_manifest_path: Path,
        far_reconciliation_path: Path,
        output_dir: Path,
        dataset_repo_root: Path | None = None,
        decode_receipts_path: Path | None = None,
    ) -> None:
        self.gt_worksheet_path = gt_worksheet_path
        self.events_jsonl_path = events_jsonl_path
        self.neg_manifest_path = neg_manifest_path
        self.split_manifest_path = split_manifest_path
        self.far_reconciliation_path = far_reconciliation_path
        self.output_dir = output_dir
        self.decode_receipts_path = Path(decode_receipts_path) if decode_receipts_path is not None else None
        self.output_dir.mkdir(parents=True, exist_ok=True)

        env_dataset_root = os.environ.get("FIREWATCH_DATASET_ROOT", "").strip()
        if dataset_repo_root is not None:
            self.dataset_repo_root = Path(dataset_repo_root)
        elif env_dataset_root:
            self.dataset_repo_root = Path(env_dataset_root)
        else:
            self.dataset_repo_root = ROOT

        self.dataset_root: Path | None = None
        self.dataset_root_issue: ValidationInputError | None = None
        try:
            self.dataset_root = load_approved_dataset_root(self.dataset_repo_root)
        except ValidationInputError as exc:
            self.dataset_root_issue = exc

    def _resolve_video_path(self, filename: str) -> Path | None:
        dataset_root = getattr(self, "dataset_root", None)
        if not isinstance(dataset_root, Path) or not isinstance(filename, str) or not filename.strip():
            return None
        if ".." in Path(filename).parts:
            return None
        try:
            resolved_root = dataset_root.resolve(strict=True)
            candidate = (resolved_root / filename).resolve(strict=True)
            candidate.relative_to(resolved_root)
            if stat.S_ISREG(candidate.stat().st_mode):
                return candidate
        except (OSError, RuntimeError, TypeError, ValueError):
            return None
        return None

    def _load_annotator_01_events(self) -> dict[tuple[str, str], dict[str, Any]]:
        """Load Annotator 1 ground truth from events.jsonl."""
        mapping: dict[tuple[str, str], dict[str, Any]] = {}
        path = self.events_jsonl_path
        try:
            with path.open("r", encoding="utf-8", errors="strict") as stream:
                for line_no, line in enumerate(stream, start=1):
                    clean = line.strip()
                    if not clean:
                        continue

                    def reject_non_finite(token: str) -> None:
                        raise ValueError(f"non-finite JSON number {token}")

                    try:
                        item = json.loads(clean, parse_constant=reject_non_finite)
                    except (json.JSONDecodeError, ValueError) as exc:
                        raise ValidationInputError("JSONL_INVALID_JSON", path, row=line_no,
                                                   detail=str(exc)) from exc
                    if not isinstance(item, dict):
                        raise ValidationInputError("JSONL_RECORD_NOT_OBJECT", path, row=line_no)

                    vid = item.get("video_id")
                    lbl = item.get("label")
                    if not isinstance(vid, str) or not vid.strip():
                        raise ValidationInputError("JSONL_INVALID_FIELD", path, row=line_no,
                                                   field="video_id", detail="expected non-empty string")
                    if not isinstance(lbl, str) or not lbl.strip():
                        raise ValidationInputError("JSONL_INVALID_FIELD", path, row=line_no,
                                                   field="label", detail="expected non-empty string")
                    if lbl.strip().upper() not in {"FIRE", "SMOKE"}:
                        raise ValidationInputError("JSONL_INVALID_ENUM", path, row=line_no,
                                                   field="label", detail=f"unexpected label {lbl!r}")
                    s1_raw = (item["start_sec_annotator_01"]
                              if "start_sec_annotator_01" in item else item.get("start_sec"))
                    e1_raw = (item["end_sec_annotator_01"]
                              if "end_sec_annotator_01" in item else item.get("end_sec"))
                    if not _is_finite_number(s1_raw):
                        raise ValidationInputError("JSONL_INVALID_NUMBER", path, row=line_no,
                                                   field="start_sec_annotator_01")
                    if not _is_finite_number(e1_raw):
                        raise ValidationInputError("JSONL_INVALID_NUMBER", path, row=line_no,
                                                   field="end_sec_annotator_01")
                    s1, e1 = float(s1_raw), float(e1_raw)
                    if s1 < 0 or e1 <= s1:
                        raise ValidationInputError("JSONL_INVALID_INTERVAL", path, row=line_no,
                                                   field="start_sec_annotator_01/end_sec_annotator_01")
                    confidence = item.get("confidence")
                    if "confidence" in item and not _is_finite_number(confidence):
                        raise ValidationInputError("JSONL_INVALID_NUMBER", path, row=line_no,
                                                   field="confidence")
                    if "annotator_01" in item:
                        ann1 = item["annotator_01"]
                    elif "annotator_id" in item:
                        ann1 = item["annotator_id"]
                    else:
                        ann1 = "annotator_01"
                    if not isinstance(ann1, str) or not ann1.strip():
                        raise ValidationInputError("JSONL_INVALID_FIELD", path, row=line_no,
                                                   field="annotator_01", detail="expected non-empty string")

                    key = (vid.replace("VN_", ""), lbl.upper())
                    if key in mapping:
                        raise ValidationInputError("JSONL_DUPLICATE_EVENT_ID", path, row=line_no,
                                                   field="video_id/label", detail=f"duplicate {key}")
                    mapping[key] = {
                        "line_no": line_no,
                        "video_id": key[0],
                        "label": key[1],
                        "start_sec_annotator_01": s1,
                        "end_sec_annotator_01": e1,
                        "annotator_01": ann1,
                    }
        except ValidationInputError:
            raise
        except FileNotFoundError as exc:
            raise ValidationInputError("JSONL_FILE_MISSING", path) from exc
        except UnicodeError as exc:
            raise ValidationInputError("JSONL_ENCODING_INVALID", path, detail=str(exc)) from exc
        except OSError as exc:
            raise ValidationInputError("JSONL_READ_ERROR", path, detail=str(exc)) from exc
        return mapping

    def _blocked_positive_input(self, issue: ValidationInputError) -> dict[str, Any]:
        return {
            "status": "BLOCKED",
            "blind_intact": False,
            "target_events_count": len(TARGET_POSITIVE_EVENTS),
            "agreed_count": 0,
            "pending_count": len(TARGET_POSITIVE_EVENTS),
            "disputed_count": 0,
            "invalid_count": 0,
            "errors": [str(issue)],
            "input_errors": [issue.issue],
            "records": [],
        }

    def audit_positive_events(self) -> dict[str, Any]:
        """Audit the 5 Validation positive events for double-blind dual-human consensus."""
        try:
            ann1_map = self._load_annotator_01_events()
        except ValidationInputError as exc:
            return self._blocked_positive_input(exc)

        required_columns = {
            "event_id", "video_id", "target_label", "annotator_01_id", "annotator_02_id",
            "annotator_02_start_sec", "annotator_02_end_sec", "annotator_02_decision",
            "attest_full_view", "attest_independent", "review_timestamp",
        }
        reader: csv.DictReader | None = None
        rows: list[tuple[int, dict[str | None, str | list[str] | None]]] = []
        try:
            with self.gt_worksheet_path.open("r", encoding="utf-8", errors="strict", newline="") as stream:
                if hasattr(stream, "fileno") and not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValidationInputError("CSV_READ_ERROR", self.gt_worksheet_path,
                                               detail="worksheet is not a regular file")
                reader = csv.DictReader(stream, strict=True)
                headers = reader.fieldnames
                if not headers or all(not isinstance(h, str) or not h.strip() for h in headers):
                    raise ValidationInputError("CSV_HEADER_MISSING", self.gt_worksheet_path, row=1)
                if any(not isinstance(h, str) or not h.strip() for h in headers):
                    raise ValidationInputError("CSV_INVALID_HEADER", self.gt_worksheet_path, row=1)
                normalized_headers = [h.strip() for h in headers]
                if len(normalized_headers) != len(set(normalized_headers)):
                    raise ValidationInputError("CSV_DUPLICATE_HEADER", self.gt_worksheet_path, row=1)
                missing_columns = sorted(required_columns - set(headers))
                if missing_columns:
                    raise ValidationInputError("CSV_REQUIRED_COLUMN_MISSING", self.gt_worksheet_path,
                                               row=1, field=",".join(missing_columns))
                while True:
                    row_start = reader.line_num + 1
                    try:
                        row = next(reader)
                    except StopIteration:
                        break
                    rows.append((row_start, row))
        except ValidationInputError as exc:
            return self._blocked_positive_input(exc)
        except FileNotFoundError as exc:
            return self._blocked_positive_input(ValidationInputError("CSV_FILE_MISSING", self.gt_worksheet_path))
        except UnicodeError as exc:
            return self._blocked_positive_input(ValidationInputError(
                "CSV_ENCODING_INVALID", self.gt_worksheet_path, detail=str(exc)))
        except csv.Error as exc:
            return self._blocked_positive_input(ValidationInputError(
                "CSV_MALFORMED", self.gt_worksheet_path,
                row=None, detail=str(exc)))
        except OSError as exc:
            return self._blocked_positive_input(ValidationInputError(
                "CSV_READ_ERROR", self.gt_worksheet_path, detail=str(exc)))

        if not rows:
            return self._blocked_positive_input(ValidationInputError(
                "CSV_WORKSHEET_EMPTY", self.gt_worksheet_path, row=2))

        input_errors: list[dict[str, Any]] = []
        seen_input_ids: set[str] = set()
        for row_number, row in rows:
            if not isinstance(row, dict):
                return self._blocked_positive_input(ValidationInputError(
                    "CSV_ROW_INVALID", self.gt_worksheet_path, row=row_number))
            if None in row:
                return self._blocked_positive_input(ValidationInputError(
                    "CSV_EXTRA_FIELDS", self.gt_worksheet_path, row=row_number))
            for field, value in row.items():
                if value is None:
                    return self._blocked_positive_input(ValidationInputError(
                        "CSV_NULL_FIELD", self.gt_worksheet_path, row=row_number, field=field))
                if not isinstance(value, str):
                    return self._blocked_positive_input(ValidationInputError(
                        "CSV_FIELD_TYPE_INVALID", self.gt_worksheet_path, row=row_number, field=field))
            for field in ("event_id", "video_id", "target_label", "annotator_01_id"):
                if not row[field].strip():
                    return self._blocked_positive_input(ValidationInputError(
                        "CSV_REQUIRED_FIELD_EMPTY", self.gt_worksheet_path, row=row_number, field=field))
            if row["target_label"].strip().upper() not in {"FIRE", "SMOKE"}:
                return self._blocked_positive_input(ValidationInputError(
                    "CSV_INVALID_ENUM", self.gt_worksheet_path, row=row_number, field="target_label"))
            event_id = row["event_id"].strip()
            if event_id in seen_input_ids:
                return self._blocked_positive_input(ValidationInputError(
                    "CSV_DUPLICATE_EVENT_ID", self.gt_worksheet_path, row=row_number, field="event_id",
                    detail=event_id))
            seen_input_ids.add(event_id)
            decision = row["annotator_02_decision"].strip().upper()
            for field in ("attest_full_view", "attest_independent"):
                token = row[field].strip().upper()
                if token and token not in {"TRUE", "FALSE", "1", "0", "YES", "NO"}:
                    return self._blocked_positive_input(ValidationInputError(
                        "CSV_INVALID_BOOLEAN", self.gt_worksheet_path, row=row_number, field=field))
            if decision not in ("", "PENDING_REVIEW"):
                for field in ("annotator_02_id", "annotator_02_start_sec", "annotator_02_end_sec", "review_timestamp"):
                    if not row[field].strip():
                        if field in {"annotator_02_start_sec", "annotator_02_end_sec", "review_timestamp"}:
                            input_errors.append(ValidationInputError(
                                "CSV_REQUIRED_FIELD_EMPTY", self.gt_worksheet_path,
                                row=row_number, field=field).issue)
                            continue
                        return self._blocked_positive_input(ValidationInputError(
                            "CSV_REQUIRED_FIELD_EMPTY", self.gt_worksheet_path, row=row_number, field=field))
                for field in ("attest_full_view", "attest_independent"):
                    if not row[field].strip():
                        return self._blocked_positive_input(ValidationInputError(
                            "CSV_REQUIRED_FIELD_EMPTY", self.gt_worksheet_path, row=row_number, field=field))
                for field in ("annotator_02_start_sec", "annotator_02_end_sec"):
                    if not row[field].strip():
                        continue
                    try:
                        number = float(row[field])
                    except (TypeError, ValueError, OverflowError):
                        return self._blocked_positive_input(ValidationInputError(
                            "CSV_INVALID_NUMBER", self.gt_worksheet_path, row=row_number, field=field))
                    if not math.isfinite(number):
                        return self._blocked_positive_input(ValidationInputError(
                            "CSV_INVALID_NUMBER", self.gt_worksheet_path, row=row_number, field=field))
                if row["review_timestamp"].strip() and not parse_iso_timestamp(row["review_timestamp"].strip()):
                    return self._blocked_positive_input(ValidationInputError(
                        "CSV_INVALID_TIMESTAMP", self.gt_worksheet_path, row=row_number,
                        field="review_timestamp"))

        fieldnames = set(headers)

        errors: list[str] = []
        # 1. Blind protocol check
        forbidden_headers = {"start_sec_annotator_01", "end_sec_annotator_01", "start_sec", "end_sec"}
        blind_intact = len(forbidden_headers.intersection(fieldnames)) == 0
        if not blind_intact:
            errors.append("POSITIVE_REVIEW_BLIND_PROTOCOL_BREACH: reviewer worksheet exposes forbidden first-review timing fields")
            input_errors.append(ValidationInputError(
                "BLIND_PROTOCOL_BREACH", self.gt_worksheet_path, row=1,
                field=",".join(sorted(forbidden_headers.intersection(fieldnames)))).issue)

        agreed_count = 0
        pending_count = 0
        disputed_count = 0
        invalid_count = 0
        records: list[dict[str, Any]] = []
        seen_events: set[str] = set()

        for row_number, row in rows:
            eid = row.get("event_id", "").strip()
            vid = row.get("video_id", "").strip().replace("VN_", "")
            lbl = row.get("target_label", "").strip().upper()
            ann1_id = row.get("annotator_01_id", "").strip()
            ann2_id = row.get("annotator_02_id", "").strip()
            decision = row.get("annotator_02_decision", "").strip().upper()
            attest_full = row.get("attest_full_view", "").strip().upper() in ("TRUE", "1", "YES")
            attest_indep = row.get("attest_independent", "").strip().upper() in ("TRUE", "1", "YES")
            ts_str = row.get("review_timestamp", "").strip()
            s2_raw = row.get("annotator_02_start_sec", "").strip()
            e2_raw = row.get("annotator_02_end_sec", "").strip()

            if eid in seen_events:
                errors.append(f"DUPLICATE_EVENT_ID: {eid} appears multiple times")
                continue
            seen_events.add(eid)

            if eid not in TARGET_POSITIVE_EVENTS:
                errors.append(f"UNRECOGNIZED_EVENT_ID: {eid} does not belong to target validation positive events")
                continue

            ann1_info = ann1_map.get((vid, lbl))
            if not ann1_info:
                errors.append(f"MISSING_GROUND_TRUTH_LINE: No Annotator 1 ground truth found for ({vid}, {lbl})")
                continue

            s1 = ann1_info["start_sec_annotator_01"]
            e1 = ann1_info["end_sec_annotator_01"]

            # Physical video duration check
            resolved_vid = self._resolve_video_path(f"VN_{vid}.mp4") or self._resolve_video_path(f"{vid}.mp4")
            phys_duration = get_video_duration(resolved_vid) if resolved_vid else 0.0

            # State check: Pending vs Submitted
            if decision == "PENDING_REVIEW" or not decision:
                pending_count += 1
                records.append({
                    "event_id": eid,
                    "video_id": vid,
                    "label": lbl,
                    "status": "PENDING_REVIEW",
                    "delta_start_sec": None,
                    "annotator_01": ann1_id,
                    "annotator_02": ann2_id,
                    "onset_01": s1,
                    "offset_01": e1,
                    "onset_02": None,
                    "offset_02": None,
                    "notes": "Pending Annotator 2 review"
                })
                continue

            case_errors: list[str] = []

            # Reviewer independence & validity
            if not ann2_id or ann2_id.lower() in DISALLOWED_REVIEWERS:
                case_errors.append(f"Invalid Annotator 2 identity: '{ann2_id}'")
            if ann2_id.lower() == ann1_id.lower():
                case_errors.append(f"Self-verification forbidden: Annotator 2 identical to Annotator 1 ({ann2_id})")

            # Decision validation (support standard and alias decisions)
            valid_decisions = {"CONFIRM_EVENT", "CONFIRMED", "REJECT_EVENT", "REJECTED", "DISPUTE_TIMING"}
            if decision not in valid_decisions:
                case_errors.append(f"Invalid decision '{decision}'. Must be one of {valid_decisions}")
                input_errors.append(ValidationInputError(
                    "CSV_INVALID_ENUM", self.gt_worksheet_path,
                    row=row_number, field="annotator_02_decision", detail=decision,
                ).issue)

            # Attestations & Timestamp
            if not attest_full:
                case_errors.append("Annotator 2 must attest viewing full video (attest_full_view=TRUE)")
            if not attest_indep:
                case_errors.append("Annotator 2 must attest independent review without seeing Annotator 1 timestamps")
            if not parse_iso_timestamp(ts_str):
                case_errors.append(f"Invalid review timestamp '{ts_str}'. Must be ISO 8601")

            # Timestamp parsing & boundaries
            s2: float | None = None
            e2: float | None = None
            try:
                s2 = float(s2_raw)
                e2 = float(e2_raw)
            except ValueError:
                case_errors.append(f"Invalid numeric timestamps: start='{s2_raw}', end='{e2_raw}'")

            if s2 is not None and e2 is not None:
                if s2 < 0.0:
                    case_errors.append(f"Start timestamp negative: {s2}s")
                    input_errors.append(ValidationInputError(
                        "CSV_INVALID_INTERVAL", self.gt_worksheet_path,
                        row=row_number, field="annotator_02_start_sec",
                        detail=f"negative start {s2}",
                    ).issue)
                if s2 >= e2:
                    case_errors.append(f"Start timestamp ({s2}s) >= end timestamp ({e2}s)")
                    input_errors.append(ValidationInputError(
                        "CSV_INVALID_INTERVAL", self.gt_worksheet_path,
                        row=row_number, field="annotator_02_start_sec/annotator_02_end_sec",
                        detail=f"{s2} >= {e2}",
                    ).issue)
                if phys_duration > 0.0:
                    if s2 > phys_duration + 0.5:
                        case_errors.append(f"TIMESTAMP_OUTSIDE_VIDEO_DURATION: start {s2}s > video duration {phys_duration:.2f}s")
                    if e2 > phys_duration + 0.5:
                        case_errors.append(f"TIMESTAMP_OUTSIDE_VIDEO_DURATION: end {e2}s > video duration {phys_duration:.2f}s")

            if case_errors:
                invalid_count += 1
                errors.extend([f"{eid}: {ce}" for ce in case_errors])
                records.append({
                    "event_id": eid,
                    "video_id": vid,
                    "label": lbl,
                    "status": "INVALID_SUBMISSION",
                    "delta_start_sec": None,
                    "annotator_01": ann1_id,
                    "annotator_02": ann2_id,
                    "onset_01": s1,
                    "offset_01": e1,
                    "onset_02": s2,
                    "offset_02": e2,
                    "notes": "; ".join(case_errors)
                })
                continue

            # Reconciliation against SOP tolerance
            delta_start = abs(s1 - (s2 or 0.0))
            if decision == "CONFIRM_EVENT" and delta_start <= SOP_ONSET_TOLERANCE_SEC:
                status = "AGREED_CONSENSUS"
                agreed_count += 1
                notes = f"Consensus achieved: delta_start {delta_start:.2f}s <= {SOP_ONSET_TOLERANCE_SEC}s"
            else:
                status = "DISPUTED_NEEDS_ADJUDICATION"
                disputed_count += 1
                if decision != "CONFIRM_EVENT":
                    notes = f"Event disagreed by Annotator 2 (decision: {decision})"
                else:
                    notes = f"SOP tolerance exceeded: delta_start {delta_start:.2f}s > {SOP_ONSET_TOLERANCE_SEC}s"

            records.append({
                "event_id": eid,
                "video_id": vid,
                "label": lbl,
                "status": status,
                "delta_start_sec": round(delta_start, 2),
                "annotator_01": ann1_id,
                "annotator_02": ann2_id,
                "onset_01": s1,
                "offset_01": e1,
                "onset_02": s2,
                "offset_02": e2,
                "notes": notes
            })

        missing_events = set(TARGET_POSITIVE_EVENTS.keys()) - seen_events
        if missing_events:
            errors.append(f"MISSING_TARGET_EVENTS: Worksheet is missing {sorted(list(missing_events))}")
            input_errors.append(ValidationInputError(
                "TARGET_EVENTS_MISSING", self.gt_worksheet_path, field="event_id",
                detail=",".join(sorted(missing_events))).issue)

        if not blind_intact:
            positive_gate_status = "BLOCKED"
        elif agreed_count == len(TARGET_POSITIVE_EVENTS) and len(errors) == 0:
            positive_gate_status = "PASSED"
        else:
            positive_gate_status = "PARTIAL" if agreed_count > 0 else "BLOCKED"

        return {
            "status": positive_gate_status,
            "blind_intact": blind_intact,
            "target_events_count": len(TARGET_POSITIVE_EVENTS),
            "agreed_count": agreed_count,
            "pending_count": pending_count,
            "disputed_count": disputed_count,
            "invalid_count": invalid_count,
            "errors": errors,
            "input_errors": input_errors,
            "records": records,
        }

    def _blocked_negative_input(self, issue: ValidationInputError) -> dict[str, Any]:
        return {
            "status": "BLOCKED",
            "expected_count": len(EXPECTED_VAL_NEG_VIDEOS),
            "audited_count": 0,
            "verified_count": 0,
            "pending_count": len(EXPECTED_VAL_NEG_VIDEOS),
            "hazard_count": 0,
            "technical_fail_count": 0,
            "total_exposure_sec": 0.0,
            "verified_exposure_sec": 0.0,
            "total_exposure_hours": 0.0,
            "verified_exposure_hours": 0.0,
            "errors": [str(issue)],
            "input_errors": [issue.issue],
            "records": [],
        }

    def audit_negative_videos(self) -> dict[str, Any]:
        """Audit negative videos, converting unexpected validation errors to BLOCKED."""
        try:
            return self._audit_negative_videos()
        except Exception as exc:
            LOG.exception("Unexpected error while validating negative manifest %s", self.neg_manifest_path)
            issue = ValidationInputError(
                "NEGATIVE_VALIDATION_ERROR", self.neg_manifest_path,
                detail=f"{type(exc).__name__}: {exc}",
            )
            return self._blocked_negative_input(issue)

    def _audit_negative_videos(self) -> dict[str, Any]:
        """Audit the 13 Validation negative videos for technical and human verification."""
        if getattr(self, "dataset_root_issue", None) is not None:
            return self._blocked_negative_input(self.dataset_root_issue)
        dataset_root = getattr(self, "dataset_root", None)
        if not isinstance(dataset_root, Path):
            return self._blocked_negative_input(ValidationInputError(
                "DATASET_ROOT_INVALID", self.neg_manifest_path,
                field="dataset_root", detail="approved dataset_root is missing or invalid type",
            ))

        required_columns = {
            "video_id", "filename", "file_path", "file_size_bytes", "sha256_actual",
            "sha256_expected", "sha256_match", "split_provenance", "native_fps",
            "resolution", "reported_frames", "duration_seconds", "decode_status",
            "decode_tool", "technical_verdict", "review_timestamp", "review_notes",
        }
        reader: csv.DictReader | None = None
        rows: list[tuple[int, dict[str | None, str | list[str] | None]]] = []
        try:
            with _open_negative_manifest(self.neg_manifest_path) as stream:
                if hasattr(stream, "fileno") and not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                    raise ValidationInputError(
                        "CSV_READ_ERROR", self.neg_manifest_path,
                        detail="negative manifest is not a regular file",
                    )
                reader = csv.DictReader(stream, strict=True)
                headers = reader.fieldnames
                if not headers or all(not isinstance(h, str) or not h.strip() for h in headers):
                    raise ValidationInputError("CSV_HEADER_MISSING", self.neg_manifest_path, row=1)
                if any(not isinstance(h, str) or not h.strip() for h in headers):
                    raise ValidationInputError("CSV_INVALID_HEADER", self.neg_manifest_path, row=1)
                normalized_headers = [h.strip() for h in headers]
                if len(normalized_headers) != len(set(normalized_headers)):
                    raise ValidationInputError("CSV_DUPLICATE_HEADER", self.neg_manifest_path, row=1)
                missing_columns = sorted(required_columns - set(headers))
                if missing_columns:
                    raise ValidationInputError(
                        "CSV_REQUIRED_COLUMN_MISSING", self.neg_manifest_path,
                        row=1, field=",".join(missing_columns),
                    )
                decision_columns = {"content_decision", "human_content_verdict"}.intersection(headers)
                reviewer_columns = {"reviewer_name", "reviewer_id"}.intersection(headers)
                attestation_columns = {
                    "attest_full_video_viewed", "full_view_attestation"
                }.intersection(headers)
                for label, present in (
                    ("content_decision|human_content_verdict", decision_columns),
                    ("reviewer_name|reviewer_id", reviewer_columns),
                    ("attest_full_video_viewed|full_view_attestation", attestation_columns),
                ):
                    if not present:
                        raise ValidationInputError(
                            "CSV_REQUIRED_COLUMN_MISSING", self.neg_manifest_path,
                            row=1, field=label,
                        )
                while True:
                    row_start = reader.line_num + 1
                    try:
                        row = next(reader)
                    except StopIteration:
                        break
                    rows.append((row_start, row))
        except ValidationInputError as exc:
            return self._blocked_negative_input(exc)
        except FileNotFoundError as exc:
            return self._blocked_negative_input(
                ValidationInputError("CSV_FILE_MISSING", self.neg_manifest_path)
            )
        except PermissionError as exc:
            return self._blocked_negative_input(
                ValidationInputError("CSV_READ_ERROR", self.neg_manifest_path, detail=str(exc))
            )
        except UnicodeError as exc:
            return self._blocked_negative_input(
                ValidationInputError("CSV_ENCODING_INVALID", self.neg_manifest_path, detail=str(exc))
            )
        except csv.Error as exc:
            return self._blocked_negative_input(ValidationInputError(
                "CSV_MALFORMED", self.neg_manifest_path,
                row=None, detail=str(exc),
            ))
        except OSError as exc:
            return self._blocked_negative_input(
                ValidationInputError("CSV_READ_ERROR", self.neg_manifest_path, detail=str(exc))
            )

        if not rows:
            return self._blocked_negative_input(
                ValidationInputError("CSV_WORKSHEET_EMPTY", self.neg_manifest_path, row=2)
            )

        seen_input_vids: set[str] = set()
        seen_input_shas: set[str] = set()
        allowed_decisions = {
            "", "PENDING_HUMAN_REVIEW", "FIRE_PRESENT", "SMOKE_PRESENT", "UNCERTAIN",
            "VERIFIED_NEGATIVE", "VERIFIED_NO_FIRE_SMOKE",
        }
        allowed_decode_statuses = {
            "NORMAL_EOF", "PASS_NORMAL_EOF", "TRUNCATED_STREAM", "DECODE_ERROR",
            "UNKNOWN_EOF", "PROBED_OPENCV_OK_UNVERIFIED_EOF",
        }
        boolean_tokens = {"TRUE", "FALSE", "1", "0", "YES", "NO"}
        bool_fields = ["sha256_match", "attest_full_video_viewed", "full_view_attestation"]
        for row_number, row in rows:
            if not isinstance(row, dict):
                return self._blocked_negative_input(ValidationInputError(
                    "CSV_ROW_INVALID", self.neg_manifest_path, row=row_number
                ))
            if None in row:
                return self._blocked_negative_input(ValidationInputError(
                    "CSV_EXTRA_FIELDS", self.neg_manifest_path, row=row_number
                ))
            for field, value in row.items():
                if value is None:
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_NULL_FIELD", self.neg_manifest_path, row=row_number,
                        field=str(field),
                    ))
                if not isinstance(value, str):
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_FIELD_TYPE_INVALID", self.neg_manifest_path, row=row_number,
                        field=str(field),
                    ))

            required_values = (
                "video_id", "filename", "file_path", "file_size_bytes", "sha256_actual",
                "sha256_expected", "sha256_match", "split_provenance", "native_fps",
                "resolution", "reported_frames", "duration_seconds", "decode_status",
                "decode_tool", "technical_verdict",
            )
            for field in required_values:
                if not row[field].strip():
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_REQUIRED_FIELD_EMPTY", self.neg_manifest_path,
                        row=row_number, field=field,
                    ))

            for field in bool_fields:
                if field in row and row[field].strip().upper() not in boolean_tokens | {""}:
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_INVALID_BOOLEAN", self.neg_manifest_path,
                        row=row_number, field=field,
                    ))

            decision = (row.get("content_decision") or row.get("human_content_verdict") or "").strip().upper()
            alias_decision = (row.get("content_decision") or "").strip().upper()
            alternate_decision = (row.get("human_content_verdict") or "").strip().upper()
            if alias_decision and alternate_decision and alias_decision != alternate_decision:
                return self._blocked_negative_input(ValidationInputError(
                    "CONFLICTING_DECISION_ALIASES", self.neg_manifest_path,
                    row=row_number, field="content_decision/human_content_verdict",
                ))
            if decision not in allowed_decisions:
                return self._blocked_negative_input(ValidationInputError(
                    "CSV_INVALID_ENUM", self.neg_manifest_path, row=row_number,
                    field="content_decision|human_content_verdict",
                ))
            decode_status = row["decode_status"].strip().upper()
            if decode_status not in allowed_decode_statuses:
                return self._blocked_negative_input(ValidationInputError(
                    "CSV_INVALID_ENUM", self.neg_manifest_path, row=row_number,
                    field="decode_status",
                ))

            reviewer = (row.get("reviewer_name") or row.get("reviewer_id") or "").strip()
            reviewer_alias = (row.get("reviewer_name") or "").strip()
            reviewer_alternate = (row.get("reviewer_id") or "").strip()
            if reviewer_alias and reviewer_alternate and reviewer_alias != reviewer_alternate:
                return self._blocked_negative_input(ValidationInputError(
                    "CONFLICTING_REVIEWER_ALIASES", self.neg_manifest_path,
                    row=row_number, field="reviewer_name/reviewer_id",
                ))

            attest_alias = (row.get("attest_full_video_viewed") or "").strip().upper()
            attest_alternate = (row.get("full_view_attestation") or "").strip().upper()
            if attest_alias and attest_alternate:
                true_tokens = {"TRUE", "1", "YES"}
                if (attest_alias in true_tokens) != (attest_alternate in true_tokens):
                    return self._blocked_negative_input(ValidationInputError(
                        "CONFLICTING_ATTESTATION_ALIASES", self.neg_manifest_path,
                        row=row_number, field="attest_full_video_viewed/full_view_attestation",
                    ))

            review_timestamp = row["review_timestamp"].strip()
            if review_timestamp and not parse_iso_timestamp(review_timestamp):
                return self._blocked_negative_input(ValidationInputError(
                    "CSV_INVALID_TIMESTAMP", self.neg_manifest_path,
                    row=row_number, field="review_timestamp",
                ))
            if decision in {"VERIFIED_NEGATIVE", "VERIFIED_NO_FIRE_SMOKE"}:
                if not reviewer:
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_REQUIRED_FIELD_EMPTY", self.neg_manifest_path,
                        row=row_number, field="reviewer_name|reviewer_id",
                    ))
                if not review_timestamp:
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_REQUIRED_FIELD_EMPTY", self.neg_manifest_path,
                        row=row_number, field="review_timestamp",
                    ))
                if not (attest_alias or attest_alternate):
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_REQUIRED_FIELD_EMPTY", self.neg_manifest_path,
                        row=row_number, field="attest_full_video_viewed|full_view_attestation",
                    ))

            try:
                duration = float(row["duration_seconds"])
            except (TypeError, ValueError, OverflowError):
                return self._blocked_negative_input(ValidationInputError(
                    "CSV_INVALID_NUMBER", self.neg_manifest_path,
                    row=row_number, field="duration_seconds",
                ))
            if not math.isfinite(duration) or duration <= 0:
                return self._blocked_negative_input(ValidationInputError(
                    "CSV_INVALID_NUMBER", self.neg_manifest_path,
                    row=row_number, field="duration_seconds",
                    detail="duration must be finite and positive",
                ))

            numeric_fields = {
                "file_size_bytes": (0.0, True),
                "native_fps": (0.0, False),
                "reported_frames": (0.0, True),
            }
            for field, (minimum, require_integer) in numeric_fields.items():
                try:
                    numeric_value = float(row[field])
                except (TypeError, ValueError, OverflowError):
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_INVALID_NUMBER", self.neg_manifest_path,
                        row=row_number, field=field,
                    ))
                if (not math.isfinite(numeric_value) or numeric_value < minimum
                        or (require_integer and not numeric_value.is_integer())):
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_INVALID_NUMBER", self.neg_manifest_path,
                        row=row_number, field=field,
                    ))

            evidence_time = row.get("evidence_timestamp_sec", "").strip()
            if evidence_time:
                try:
                    evidence_time_value = float(evidence_time)
                except (TypeError, ValueError, OverflowError):
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_INVALID_NUMBER", self.neg_manifest_path,
                        row=row_number, field="evidence_timestamp_sec",
                    ))
                if not math.isfinite(evidence_time_value) or evidence_time_value < 0:
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_INVALID_NUMBER", self.neg_manifest_path,
                        row=row_number, field="evidence_timestamp_sec",
                    ))
                if evidence_time_value > duration:
                    return self._blocked_negative_input(ValidationInputError(
                        "CSV_INVALID_INTERVAL", self.neg_manifest_path,
                        row=row_number, field="evidence_timestamp_sec",
                        detail=f"evidence timestamp {evidence_time_value} exceeds duration {duration}",
                    ))

            vid = row["video_id"].strip()
            if vid in seen_input_vids:
                return self._blocked_negative_input(ValidationInputError(
                    "DUPLICATE_VIDEO_ID", self.neg_manifest_path,
                    row=row_number, field="video_id", detail=vid,
                ))
            seen_input_vids.add(vid)
            if vid not in EXPECTED_VAL_NEG_VIDEOS:
                return self._blocked_negative_input(ValidationInputError(
                    "SPLIT_CONTAMINATION", self.neg_manifest_path,
                    row=row_number, field="video_id", detail=vid,
                ))

            split_token = row["split_provenance"].rsplit("::", 1)[-1].strip().lower()
            if split_token not in {"val", "validation"}:
                return self._blocked_negative_input(ValidationInputError(
                    "CSV_INVALID_SPLIT_PROVENANCE", self.neg_manifest_path,
                    row=row_number, field="split_provenance",
                ))

            sha_actual = row["sha256_actual"].strip().lower()
            if is_valid_sha256_hex(sha_actual):
                if sha_actual in seen_input_shas:
                    return self._blocked_negative_input(ValidationInputError(
                        "DUPLICATE_SHA256", self.neg_manifest_path,
                        row=row_number, field="sha256_actual",
                    ))
                seen_input_shas.add(sha_actual)

        missing_vids = EXPECTED_VAL_NEG_VIDEOS - seen_input_vids
        if missing_vids:
            return self._blocked_negative_input(ValidationInputError(
                "MISSING_VALIDATION_VIDEOS", self.neg_manifest_path,
                field="video_id", detail=",".join(sorted(missing_vids)),
            ))

        seen_vids: set[str] = set()
        seen_shas: set[str] = set()
        pending_count = 0
        hazard_count = 0
        technical_pass_count = 0
        technical_fail_count = 0
        errors: list[str] = []
        records: list[dict[str, Any]] = []

        decode_receipts_map: dict[str, dict[str, Any]] = {}
        decode_receipts_bound = False
        if self.decode_receipts_path is not None:
            if not self.decode_receipts_path.exists():
                errors.append(f"DECODE_RECEIPTS_MISSING: {self.decode_receipts_path}")
            else:
                try:
                    raw_rec = json.loads(self.decode_receipts_path.read_text(encoding="utf-8"))
                    vid_list = raw_rec.get("videos") if isinstance(raw_rec, dict) else None
                    if not isinstance(vid_list, list):
                        errors.append("DECODE_RECEIPTS_INVALID_SCHEMA: missing 'videos' list")
                    else:
                        for item in vid_list:
                            if isinstance(item, dict) and item.get("video_id"):
                                decode_receipts_map[str(item["video_id"]).strip()] = item
                        decode_receipts_bound = True
                except Exception as exc:
                    errors.append(f"DECODE_RECEIPTS_UNREADABLE: {exc}")

        total_exposure_sec = 0.0

        for _, row in rows:
            vid = (row.get("video_id") or "").strip()
            fname = (row.get("filename") or "").strip()
            fpath_str = (row.get("file_path") or "").strip()
            sha_actual = (row.get("sha256_actual") or "").strip().lower()
            sha_expected = (row.get("sha256_expected") or "").strip().lower()

            sha_match = False
            sha_verification_status = "INVALID_HASH"
            media_result: dict[str, Any] | None = None
            if not sha_actual:
                sha_match = False
                errors.append(f"MISSING_ACTUAL_SHA256: Video {vid} lacks sha256_actual (MISSING_ACTUAL_HASH)")
            elif not is_valid_sha256_hex(sha_actual):
                sha_match = False
                if len(sha_actual) != 64:
                    errors.append(f"INVALID_ACTUAL_SHA256_FORMAT: Video {vid} sha256_actual length {len(sha_actual)} != 64 (INVALID_HASH_LENGTH)")
                else:
                    errors.append(f"INVALID_ACTUAL_SHA256_FORMAT: Video {vid} sha256_actual contains non-hexadecimal characters (NON_HEX_HASH)")

            if not sha_expected:
                sha_match = False
                errors.append(f"MISSING_EXPECTED_SHA256: Video {vid} lacks sha256_expected (MISSING_EXPECTED_HASH)")
            elif not is_valid_sha256_hex(sha_expected):
                sha_match = False
                if len(sha_expected) != 64:
                    errors.append(f"INVALID_EXPECTED_SHA256_FORMAT: Video {vid} sha256_expected length {len(sha_expected)} != 64 (INVALID_HASH_LENGTH)")
                else:
                    errors.append(f"INVALID_EXPECTED_SHA256_FORMAT: Video {vid} sha256_expected contains non-hexadecimal characters (NON_HEX_HASH)")

            if is_valid_sha256_hex(sha_actual) and is_valid_sha256_hex(sha_expected):
                if sha_actual != sha_expected:
                    sha_verification_status = "HASH_MISMATCH"
                    errors.append(f"SHA256_MISMATCH: Video {vid} actual {sha_actual[:12]} != expected {sha_expected[:12]}")
                elif (row.get("sha256_match") or "").strip().upper() in ("FALSE", "0", "NO"):
                    sha_verification_status = "HASH_MISMATCH"
                    errors.append(f"SHA256_MISMATCH: Video {vid} sha256_match flagged as FALSE")
                else:
                    media_result = verify_media_sha256(
                        fpath_str or fname,
                        self.dataset_root,
                        sha_actual,
                        sha_expected,
                        repo_root=self.dataset_repo_root,
                    )
                    sha_verification_status = media_result["status"]
                    sha_match = sha_verification_status == "HASH_MATCH"
                    if media_result["error"]:
                        errors.append(
                            f"{media_result['error']}: Video {vid} media verification failed "
                            f"({fpath_str or fname})"
                        )

            # Check duplicate hash within cohort
            if sha_actual and is_valid_sha256_hex(sha_actual):
                if sha_actual in seen_shas:
                    errors.append(f"DUPLICATE_SHA256: Video {vid} shares hash {sha_actual[:12]} with another cohort video")
                    sha_match = False
                seen_shas.add(sha_actual)

            c_dec = row.get("content_decision", "").strip().upper()
            h_dec = row.get("human_content_verdict", "").strip().upper()
            if c_dec and h_dec and c_dec != h_dec:
                errors.append(f"CONFLICTING_DECISION_ALIASES: Video {vid} has content_decision='{c_dec}' != human_content_verdict='{h_dec}'")
            decision = (c_dec or h_dec).strip().upper()

            c_rev = row.get("reviewer_name", "").strip()
            h_rev = row.get("reviewer_id", "").strip()
            if c_rev and h_rev and c_rev != h_rev:
                errors.append(f"CONFLICTING_REVIEWER_ALIASES: Video {vid} has reviewer_name='{c_rev}' != reviewer_id='{h_rev}'")
            reviewer = (c_rev or h_rev).strip()

            review_ts = row.get("review_timestamp", "").strip()
            attest_raw = (row.get("attest_full_video_viewed") or row.get("full_view_attestation") or "").strip().upper()
            attest_full = attest_raw in ("TRUE", "1", "YES")
            dur = float(row.get("duration_seconds", 0.0) or 0.0)
            split_provenance = row.get("split_provenance", "").strip()

            total_exposure_sec += dur

            if vid in seen_vids:
                errors.append(f"DUPLICATE_VIDEO_ID: {vid} appears multiple times")
                continue
            seen_vids.add(vid)

            # Split provenance check
            if vid not in EXPECTED_VAL_NEG_VIDEOS:
                errors.append(f"SPLIT_CONTAMINATION: Video {vid} does not belong to Validation split")
                continue

            tech_verdict = row.get("technical_verdict", "").strip()
            decode_status = row.get("decode_status", "").strip().upper()
            pair = (decode_status, tech_verdict)
            receipt_item = decode_receipts_map.get(vid) if decode_receipts_bound else None

            if receipt_item is not None:
                rec_sha = str(receipt_item.get("sha256") or "").strip().lower()
                rec_eof = str(receipt_item.get("eof_classification") or "").strip().upper()
                if not is_valid_sha256_hex(rec_sha) or not sha_match or rec_sha != sha_actual:
                    technical_decode_status = "RECEIPT_SHA_MISMATCH"
                    technical_status = "STRICT_DECODE_RECEIPT_SHA_MISMATCH"
                    technical_fail_count += 1
                    errors.append(f"STRICT_DECODE_RECEIPT_SHA_MISMATCH: Video {vid}")
                elif rec_eof == "NORMAL_EOF" and decode_status != "TRUNCATED_STREAM":
                    technical_decode_status = "NORMAL_EOF"
                    technical_status = "STRICT_DECODE_VERIFIED_AWAITING_TRUST_AND_HUMAN"
                    technical_pass_count += 1
                elif rec_eof in {"TRUNCATED_STREAM", "DECODE_ERROR", "UNKNOWN_EOF"}:
                    technical_decode_status = rec_eof
                    technical_status = f"FAIL_STATUS_{rec_eof}"
                    technical_fail_count += 1
                    errors.append(f"{technical_status}: Video {vid} (strict decode receipt)")
                else:
                    technical_decode_status = "INVALID_RECEIPT_EOF"
                    technical_status = "INVALID_STRICT_DECODE_RECEIPT"
                    technical_fail_count += 1
                    errors.append(f"INVALID_STRICT_DECODE_RECEIPT: Video {vid} ({rec_eof})")
            else:
                # Historical spellings are diagnostic only in the legacy CSV adapter.
                # It cannot authenticate any EOF receipt, including a strict producer's claim.
                if pair == ("NORMAL_EOF", "PASS"):
                    technical_status = "TRUST_VERIFIER_NOT_PROVISIONED"
                elif pair in {
                    ("NORMAL_EOF", "PASS_NORMAL_EOF"),
                    ("PASS_NORMAL_EOF", "PASS_NORMAL_EOF"),
                    ("NORMAL_EOF", "PASS_FFMPEG_VERIFIED"),
                }:
                    technical_status = "STRICT_EOF_RECEIPT_NOT_BOUND"
                elif pair == ("PROBED_OPENCV_OK_UNVERIFIED_EOF", "PASS_OPENCV_PROBE_UNVERIFIED_EOF"):
                    technical_status = "PROBE_OK_EOF_UNVERIFIED"
                elif decode_status in {"TRUNCATED_STREAM", "DECODE_ERROR", "UNKNOWN_EOF"}:
                    technical_status = f"FAIL_STATUS_{decode_status}"
                else:
                    technical_status = "INVALID_STATUS_VERDICT_COMBINATION"

                technical_decode_status = decode_status or "UNVERIFIED"
                technical_fail_count += 1
                errors.append(f"{technical_status}: Video {vid} ({decode_status}/{tech_verdict})")

            if decision == "PENDING_HUMAN_REVIEW" or not decision:
                pending_count += 1
                notes = "Pending human content verification"
            elif decision in ("FIRE_PRESENT", "SMOKE_PRESENT", "UNCERTAIN"):
                hazard_count += 1
                notes = f"Flagged as {decision}; inadmissible as negative exposure"
            elif decision in ("VERIFIED_NEGATIVE", "VERIFIED_NO_FIRE_SMOKE"):
                case_errors: list[str] = []
                if not reviewer or reviewer.lower() in DISALLOWED_REVIEWERS:
                    case_errors.append(f"Invalid reviewer name '{reviewer}'")
                if not parse_iso_timestamp(review_ts):
                    case_errors.append(f"Invalid review timestamp '{review_ts}'")
                if not attest_full:
                    case_errors.append("Reviewer must attest viewing full video (attest_full_video_viewed=TRUE)")
                case_errors.append(f"Technical evidence unverified ({technical_status})")

                errors.extend(f"{vid}: {issue}" for issue in case_errors)
                notes = "; ".join(case_errors)
            else:
                errors.append(f"{vid}: Unrecognized decision '{decision}'")
                notes = f"Unrecognized decision: {decision}"

            records.append({
                "video_id": vid,
                "filename": fname,
                "duration_seconds": round(dur, 2),
                "sha_verification_status": sha_verification_status,
                "verified_media_sha256": media_result["sha256"] if media_result and sha_match else None,
                "technical_verdict": tech_verdict,
                "technical_decode_status": technical_decode_status,
                "technical_evidence_status": technical_status,
                "content_decision": decision,
                "admissible_far": False,
                "notes": notes
            })

        # Legacy CSV cannot prove reviewer authority/independence, signed intervals,
        # or inference coverage. Keep the Gate closed pending approved integration.
        errors.extend([
            "APPROVED_NEGATIVE_COHORT_PROTOCOL_NOT_BOUND: legacy CSV does not verify approved trust root and signed reviewer attestations",
            "SIGNED_ELIGIBLE_INTERVALS_NOT_BOUND: no approved signed interval ledger",
            "INFERENCE_COVERAGE_RECEIPT_NOT_BOUND: no run-bound coverage receipt",
        ])

        return {
            "status": "BLOCKED",
            "receipt_adapter": "LEGACY_NEGATIVE_CSV_WITH_STRICT_DECODE_RECEIPTS" if decode_receipts_bound else "LEGACY_NEGATIVE_CSV_V1",
            "decode_receipts_bound": decode_receipts_bound,
            "decode_receipts_path": str(self.decode_receipts_path) if self.decode_receipts_path else None,
            "expected_count": len(EXPECTED_VAL_NEG_VIDEOS),
            "audited_count": len(rows),
            "verified_count": 0,
            "pending_count": pending_count,
            "hazard_count": hazard_count,
            "technical_pass_count": technical_pass_count,
            "technical_fail_count": technical_fail_count,
            "total_exposure_sec": round(total_exposure_sec, 2),
            "verified_exposure_sec": 0.0,
            "total_exposure_hours": round(total_exposure_sec / 3600.0, 4),
            "verified_exposure_hours": 0.0,
            "errors": errors,
            "input_errors": [],
            "records": records,
        }

    def audit_exposure_and_shortfall(self, val_neg_report: dict[str, Any]) -> dict[str, Any]:
        """Legacy negative reports cannot authenticate the scientific FAR denominator."""
        return {
            "status": "BLOCKED",
            "required_target_sec": TARGET_FAR_EXPOSURE_SEC,
            "required_target_hours": round(TARGET_FAR_EXPOSURE_SEC / 3600.0, 2),
            "admissible_exposure_sec": 0.0,
            "admissible_exposure_hours": 0.0,
            "shortfall_sec": TARGET_FAR_EXPOSURE_SEC,
            "shortfall_hours": round(TARGET_FAR_EXPOSURE_SEC / 3600.0, 4),
            "meets_5h_criterion": False,
        }

    def audit_provenance(self) -> dict[str, Any]:
        """Verify unbroken audit trail and lineage provenance."""
        provenance_records = []
        errors = []

        files_to_check = [
            ("events.jsonl", self.events_jsonl_path),
            ("split_manifest.csv", self.split_manifest_path),
            ("validation_gt_review_worksheet.csv", self.gt_worksheet_path),
            ("validation_negative_review_manifest.csv", self.neg_manifest_path),
            ("far_exposure_reconciliation.json", self.far_reconciliation_path),
        ]

        for label, path in files_to_check:
            exists = path.exists()
            sha = sha256_file(path) if exists else "NOT_FOUND"
            if not exists:
                errors.append(f"PROVENANCE_MISSING_FILE: {label} not found at {path}")
            provenance_records.append({
                "artifact": label,
                "path": str(path),
                "exists": exists,
                "sha256": sha,
            })

        # Git commit HEAD
        git_head = "UNKNOWN"
        try:
            res = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(ROOT), capture_output=True, text=True, timeout=5)
            if res.returncode == 0:
                git_head = res.stdout.strip()
        except Exception:
            pass

        trust_status = "TRUST_VERIFIER_NOT_PROVISIONED"
        if len(errors) > 0:
            prov_status = "INVALID"
        elif trust_status != "VERIFIED":
            prov_status = "UNVERIFIED_TRUST"
        else:
            prov_status = "VALID"

        return {
            "status": prov_status,
            "file_lineage_complete": len(errors) == 0,
            "trust_verification_status": trust_status,
            "dataset_repo_root": str(self.dataset_repo_root),
            "dataset_root": str(self.dataset_root) if self.dataset_root else None,
            "git_commit_head": git_head,
            "script_version": "v1.1.0-scientific-audit",
            "audit_engine": "ValidationGateAuditor",
            "artifacts": provenance_records,
            "errors": errors,
        }

    def run_full_validation_gate(self) -> dict[str, Any]:
        """Execute full validation gate and generate final artifacts."""
        LOG.info("Running full Validation Gate certification...")

        pos_report = self.audit_positive_events()
        neg_report = self.audit_negative_videos()
        exp_report = self.audit_exposure_and_shortfall(neg_report)
        prov_report = self.audit_provenance()

        # Gate Logic: Gate is PASSED ONLY IF all mandatory conditions are satisfied
        blockers: list[str] = []

        if pos_report["status"] != "PASSED":
            blockers.append(
                f"POSITIVE_GROUND_TRUTH_BLOCKED: {pos_report['agreed_count']}/5 events agreed. "
                f"({pos_report['pending_count']} pending, {pos_report['disputed_count']} disputed, "
                f"{pos_report.get('invalid_count', 0)} invalid)."
            )

        if neg_report["status"] != "PASSED":
            blockers.append(
                f"NEGATIVE_VIDEOS_BLOCKED: {neg_report['verified_count']}/13 videos verified. "
                f"({neg_report['pending_count']} pending human review, {neg_report['technical_fail_count']} technical faults)."
            )

        if not exp_report["meets_5h_criterion"]:
            blockers.append(
                f"FAR_EXPOSURE_SHORTFALL: Current valid exposure is {exp_report['admissible_exposure_hours']}h "
                f"({exp_report['admissible_exposure_sec']}s). Shortfall to 5.0h is "
                f"{exp_report['shortfall_hours']}h ({exp_report['shortfall_sec']}s)."
            )

        if prov_report["status"] == "INVALID":
            blockers.append(f"PROVENANCE_INTEGRITY_BROKEN: {len(prov_report['errors'])} provenance defects detected.")
        elif prov_report["status"] == "UNVERIFIED_TRUST":
            blockers.append(
                f"TRUST_VERIFIER_UNPROVISIONED: {prov_report.get('trust_verification_status', 'TRUST_VERIFIER_NOT_PROVISIONED')} "
                f"(file_lineage_complete={prov_report.get('file_lineage_complete', False)}, file_defects=0)."
            )

        # Hashing caller-supplied files alone does not verify these scientific links.
        blockers.extend([
            "APPROVED_TRUST_ROOT_AND_REVIEW_SIGNATURE_POLICY_NOT_INTEGRATED",
            "PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED",
            "POSITIVE_SIGNED_REVIEW_ATTESTATIONS_NOT_VERIFIED",
        ])

        # Determine overall status
        if len(blockers) == 0:
            overall_gate_status = "PASSED"
        elif not any(blocker in blockers for blocker in (
            "APPROVED_TRUST_ROOT_AND_REVIEW_SIGNATURE_POLICY_NOT_INTEGRATED",
            "PHYSICAL_DATASET_SPLIT_AND_CHECKPOINT_LINEAGE_NOT_VERIFIED",
            "POSITIVE_SIGNED_REVIEW_ATTESTATIONS_NOT_VERIFIED",
        )) and (pos_report["agreed_count"] > 0 or neg_report["verified_count"] > 0):
            overall_gate_status = "PARTIAL"
        else:
            overall_gate_status = "BLOCKED"

        result = {
            "validation_gate_status": overall_gate_status,
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "phase_3_eligible": (overall_gate_status == "PASSED"),
            "summary_metrics": {
                "positive_events_agreed": pos_report["agreed_count"],
                "positive_events_target": pos_report["target_events_count"],
                "negative_videos_verified": neg_report["verified_count"],
                "negative_videos_target": neg_report["expected_count"],
                "admissible_far_exposure_hours": exp_report["admissible_exposure_hours"],
                "target_far_exposure_hours": exp_report["required_target_hours"],
                "shortfall_exposure_hours": exp_report["shortfall_hours"],
            },
            "positive_events_gate": pos_report,
            "negative_videos_gate": neg_report,
            "exposure_reconciliation_gate": exp_report,
            "provenance_gate": prov_report,
            "active_blockers": blockers,
        }

        # Write result JSON
        json_path = self.output_dir / "validation_gate_result.json"
        atomic_write_json(json_path, result)

        # Write report MD
        md_path = self.output_dir / "validation_gate_final_report.md"
        self._write_markdown_report(md_path, result)

        LOG.info(
            "Validation Gate evaluation completed. Verdict: %s (Phase 3 Eligible: %s). Saved to %s",
            overall_gate_status, result["phase_3_eligible"], self.output_dir
        )
        return result

    def _write_markdown_report(self, path: Path, data: dict[str, Any]) -> None:
        """Render human-readable Validation Gate final report."""
        status = data["validation_gate_status"]
        metrics = data["summary_metrics"]
        blockers = data["active_blockers"]
        pos = data["positive_events_gate"]
        neg = data["negative_videos_gate"]
        exp = data["exposure_reconciliation_gate"]
        prov = data["provenance_gate"]

        audited_count = int(neg.get("audited_count", 0))
        technical_fail_count = int(neg.get("technical_fail_count", 0))
        technical_pass_count = max(0, audited_count - technical_fail_count)
        admissible_video_count = sum(1 for r in neg.get("records", []) if r.get("admissible_far"))
        admissible_exp_sec = float(exp.get("admissible_exposure_sec", 0.0) or 0.0)
        far_denominator_note = (
            "FAR không xác định khi exposure = 0s (không báo FAR = 0)"
            if admissible_exp_sec <= 0.0
            else f"Mẫu số FAR khả dụng ({admissible_exp_sec:.1f}s)"
        )
        neg_summary_note = (
            f"Kiểm tra KT: {audited_count}/{neg['expected_count']} (đạt KT: {technical_pass_count}); "
            f"con người review: {neg['verified_count']}; đủ ĐK khoa học: {admissible_video_count}."
        )
        prov_summary_note = f"Trạng thái trust/provenance: `{prov.get('trust_verification_status', prov['status'])}`."

        lines = [
            "# BÁO CÁO NGHIỆM THU VÀ ĐÁNH GIÁ CỔNG VALIDATION GATE (TUẦN 6)",
            "## FireWatch – Scientific Verification, Dual Consensus & FAR Exposure Certification",
            "",
            "> **Tiêu chuẩn nghiên cứu:** Đề cương NCKH (Độc lập đánh giá, SOP sai số onset <= 0.5s, >= 5.0 giờ phơi nhiễm âm tính).  ",
            f"> **Thời điểm đối soát:** `{data['timestamp']}`  ",
            f"> **Trạng thái cổng Validation Gate:** **`{status}`**  ",
            f"> **Đủ điều kiện triển khai Phase 3 (Operating Point Selection)?** **`{'ĐỦ ĐIỀU KIỆN (PASSED)' if data['phase_3_eligible'] else 'KHÔNG ĐỦ ĐIỀU KIỆN (BLOCKED)'}`**  ",
            "",
            "---",
            "",
            "## 1. TỔNG HỢP TRẠNG THÁI 4 TRỤ CỘT KIỂM TOÁN (EXECUTIVE SUMMARY)",
            "",
            "| Trụ cột kiểm định | Tiêu chí đạt chuẩn | Hiện trạng thực tế | Trạng thái cổng | Đánh giá khoa học |",
            "| :--- | :--- | :---: | :---: | :--- |",
            f"| **1. Positive Ground Truth** | 5/5 sự kiện đồng thuận hai mắt (<= 0.5s) | **{metrics['positive_events_agreed']}/5 sự kiện** | **`{pos['status']}`** | {pos['pending_count']} sự kiện đang chờ hoàn thiện đồng thuận độc lập. |",
            f"| **2. Negative Content Review** | >= 10/13 video được con người xác nhận sạch | **{metrics['negative_videos_verified']}/13 video** | **`{neg['status']}`** | {neg_summary_note} |",
            f"| **3. FAR Exposure Reconciliation** | Phơi nhiễm hợp lệ >= 5.0 giờ (18.000s) | **{metrics['admissible_far_exposure_hours']} giờ** | **`{exp['status']}`** | Thiếu hụt **{metrics['shortfall_exposure_hours']} giờ** ({exp['shortfall_sec']:.1f}s). {far_denominator_note}. |",
            f"| **4. Provenance & Lineage** | Checksum khớp $100\\%$, không rò rỉ split | **{prov['status']}** | **`{prov['status']}`** | {prov_summary_note} |",
            "",
            "---",
            "",
            "## 2. CHI TIẾT 5 SỰ KIỆN VALIDATION POSITIVE GROUND TRUTH",
            "",
            f"- **Giao thức thẩm định mù đôi (Blind Protocol):** `{'ĐẠT (Không lộ mốc giờ Annotator 1)' if pos['blind_intact'] else 'VI PHẠM'}`",
            f"- **Số sự kiện đạt đồng thuận (`AGREED_CONSENSUS`):** **{pos['agreed_count']} / 5**",
            f"- **Số sự kiện chờ Annotator 2 (`PENDING`):** **{pos['pending_count']} / 5**",
            f"- **Số sự kiện bất đồng (`DISPUTED`):** {pos['disputed_count']} / 5",
            f"- **Số sự kiện không hợp lệ (`INVALID`):** {pos['invalid_count']} / 5",
            "",
            "| Event ID | Video ID | Nhãn | Onset Ann 1 | Onset Ann 2 | $\\Delta start$ | Trạng thái | Ghi chú đối soát |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
        ]

        for r in pos["records"]:
            s1_str = f"{r['onset_01']}s" if r["onset_01"] is not None else "N/A"
            s2_str = f"{r['onset_02']}s" if r["onset_02"] is not None else "CHƯA NỘP"
            d_str = f"{r['delta_start_sec']}s" if r["delta_start_sec"] is not None else "N/A"
            lines.append(
                f"| `{r['event_id']}` | **{r['video_id']}** | `{r['label']}` | "
                f"{s1_str} | {s2_str} | {d_str} | `{r['status']}` | {r['notes']} |"
            )

        lines.extend([
            "",
            "---",
            "",
            "## 3. CHI TIẾT 13 VIDEO VALIDATION ÂM TÍNH",
            "",
            f"- **Tổng số video phân bổ Validation:** {neg['expected_count']} video ({neg['total_exposure_hours']:.2f} giờ)",
            f"- **Video được kiểm tra kỹ thuật (audited):** **{audited_count} / {neg['expected_count']}** (đạt kỹ thuật: **{technical_pass_count}**, lỗi kỹ thuật: **{technical_fail_count}**)",
            f"- **Video được con người review xác nhận âm tính:** **{neg['verified_count']} / {neg['expected_count']}**",
            f"- **Video đủ điều kiện khoa học (admissible FAR):** **{admissible_video_count} / {neg['expected_count']}**",
            f"- **Thời lượng phơi nhiễm thực sự admissible đưa vào mẫu số FAR:** **{exp['admissible_exposure_hours']} giờ** ({exp['admissible_exposure_sec']} s) — {far_denominator_note}",
            "",
            "| Video ID | Tên tệp tin | Thời lượng | Kỹ thuật | Thẩm định nội dung | Mẫu số FAR? | Ghi chú |",
            "| :--- | :--- | :---: | :---: | :---: | :---: | :--- |",
        ])

        for r in neg["records"]:
            tech_display = r.get("technical_decode_status") or r["technical_verdict"]
            if tech_display == "TRUNCATED_STREAM":
                admiss = "LOẠI TRỪ (TRUNCATED_STREAM)"
                row_notes = "Loại trừ khỏi exposure âm tính (lỗi TRUNCATED_STREAM; không yêu cầu xác nhận sạch)"
            else:
                admiss = "ĐỦ ĐIỀU KIỆN" if r["admissible_far"] else "CHƯA ĐỦ ĐIỀU KIỆN"
                row_notes = r["notes"]
            lines.append(
                f"| **{r['video_id']}** | `{r['filename']}` | {r['duration_seconds']}s | "
                f"`{tech_display}` | `{r['content_decision']}` | **{admiss}** | {row_notes} |"
            )

        lines.extend([
            "",
            "---",
            "",
            "## 4. ĐỐI CHIẾU THỜI LƯỢNG PHƠI NHIỄM FAR VÀ MỨC THIẾU HỤT",
            "",
            f"- **Chỉ tiêu Đề cương NCKH:** >= {exp['required_target_hours']} giờ ({exp['required_target_sec']} s).",
            f"- **Thời lượng phơi nhiễm hợp lệ hiện tại:** **{exp['admissible_exposure_hours']} giờ** ({exp['admissible_exposure_sec']} s).",
            f"- **Số giờ còn thiếu:** **{exp['shortfall_hours']} giờ** ({exp['shortfall_sec']} s).",
            "",
            "---",
            "",
            "## 5. BẰNG CHỨNG XUYÊN SUỐT NGUỒN GỐC DỮ LIỆU (PROVENANCE & AUDIT TRAIL)",
            "",
            f"- **Git HEAD Commit SHA:** `{prov['git_commit_head']}`",
            f"- **Phiên bản engine đối soát:** `{prov['script_version']}`",
            "",
            "| Artifact kiểm định | Đường dẫn tệp tin | Tồn tại | Mã băm SHA-256 |",
            "| :--- | :--- | :---: | :--- |",
        ])

        for art in prov["artifacts"]:
            lines.append(
                f"| `{art['artifact']}` | `{art['path']}` | `{art['exists']}` | `{art['sha256'][:16]}...` |"
            )

        lines.extend([
            "",
            "---",
            "",
            "## 6. DANH SÁCH RÀO CẢN BẮT BUỘC ĐANG CHẶN CỔNG VALIDATION GATE",
            "",
        ])

        for idx, b in enumerate(blockers, start=1):
            lines.append(f"{idx}. **{b}**")

        lines.extend([
            "",
            "---",
            "",
            "## 7. KẾT LUẬN CỦA SENIOR RESEARCH VALIDATION ENGINEER",
            "",
            f"1. **Phán quyết cổng Validation:** **`{status}`**.",
            "2. **Điều kiện triển khai Phase 3 (Operating Point Selection):** **TUYỆT ĐỐI CHƯA ĐỦ ĐIỀU KIỆN.**",
            "3. **Lý do khoa học:**",
            "   - Tuyệt đối không được chọn Operating Point trên tập dữ liệu chưa khóa Ground Truth (5 sự kiện Validation dương tính vẫn đang chờ thẩm định viên thứ hai).",
            "   - Mẫu số FAR Validation chưa có giây nào được chứng thực sạch bởi con người (`0.0h / 5.0h`).",
            "   - Video `VN_NEG_48` bị hỏng luồng $70\\%$ và phải tiếp tục loại bỏ.",
            "4. **Hành động bắt buộc để unblock:**",
            "   - Hoàn thành đồng thuận độc lập 5 sự kiện dương tính (V1 `POS_08_SMOKE` + V2 native PTS) trên Ground Truth Studio.",
            "   - Hoàn thiện thẩm định nội dung đối với các video âm tính đạt `NORMAL_EOF` (loại trừ vĩnh viễn video lỗi `TRUNCATED_STREAM` như `VN_NEG_48`, không yêu cầu xác nhận sạch).",
            "   - Thu thập bổ sung video âm tính cảnh gây nhiễu để đạt đủ `>= 18.000s` (5.0 giờ) phơi nhiễm hợp lệ và hoàn thiện provisioning Ed25519 Trust Root."
        ])

        path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gt-worksheet", type=Path, default=ROOT / "runs/audits/week6/validation_gt_review_worksheet.csv")
    parser.add_argument("--events-jsonl", type=Path, default=ROOT / "data/ground_truth/events.jsonl")
    parser.add_argument("--neg-manifest", type=Path, default=ROOT / "runs/audits/week6/validation_negative_review_manifest.csv")
    parser.add_argument("--split-manifest", type=Path, default=ROOT / "datasets/vn_dataset/split_manifest.csv")
    parser.add_argument("--far-recon", type=Path, default=ROOT / "runs/audits/week6/far_exposure_reconciliation.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "runs/audits/week6")
    parser.add_argument(
        "--dataset-root",
        type=Path,
        default=None,
        help="Optional repository root containing datasets/negative_videos (or set FIREWATCH_DATASET_ROOT)",
    )
    parser.add_argument(
        "--decode-receipts",
        type=Path,
        default=None,
        help="Optional STRICT_VIDEO_DECODE_RECEIPTS.json binding FFmpeg/ffprobe EOF verification by SHA-256",
    )
    parser.add_argument("--trust-root", type=Path, default=None, help="Provisioned Ed25519 trust root JSON")
    parser.add_argument("--signed-bundle", type=Path, default=None, help="Signed scientific evidence bundle JSON")
    parser.add_argument("--scientific-scope", type=Path, help="Separately owner-signed scientific scope JSON")
    parser.add_argument("--scientific-scope-sha256", help="Scope file SHA-256 from trusted operator configuration")
    parser.add_argument("--trust-root-sha256", help="Trust root file SHA-256 from trusted operator configuration")
    parser.add_argument("--gate-input", action="append", metavar="NAME=PATH", help="Operator-supplied input file")
    args = parser.parse_args()
    inputs = None
    if args.gate_input is not None:
        inputs = {}
        for value in args.gate_input:
            name, sep, path = value.partition("=")
            if not sep or not name or not path or name in inputs:
                parser.error("--gate-input requires a unique NAME=PATH")
            inputs[name] = Path(path)

    try:
        if any(value is not None for value in (args.trust_root, args.signed_bundle, args.scientific_scope,
                                               args.scientific_scope_sha256, args.trust_root_sha256, inputs)):
            import sys
            if str(ROOT) not in sys.path:
                sys.path.insert(0, str(ROOT))
            from src.trust_verifier import evaluate_scientific_gate_bundle

            trust_res = evaluate_scientific_gate_bundle(
                args.trust_root,
                args.signed_bundle,
                production_mode=True,
                scope_path=args.scientific_scope,
                scope_sha256=args.scientific_scope_sha256,
                trust_root_sha256=args.trust_root_sha256,
                artifact_paths=inputs,
            )
            args.output_dir.mkdir(parents=True, exist_ok=True)
            (args.output_dir / "trust_verifier_gate_result.json").write_text(
                json.dumps(trust_res, indent=2) + "\n", encoding="utf-8"
            )
            print(f"Trust Verifier Gate status: {trust_res['status']} (phase_3_eligible={trust_res['phase_3_eligible']})")
            return 0

        auditor = ValidationGateAuditor(
            gt_worksheet_path=args.gt_worksheet,
            events_jsonl_path=args.events_jsonl,
            neg_manifest_path=args.neg_manifest,
            split_manifest_path=args.split_manifest,
            far_reconciliation_path=args.far_recon,
            output_dir=args.output_dir,
            dataset_repo_root=args.dataset_root,
            decode_receipts_path=args.decode_receipts,
        )
        res = auditor.run_full_validation_gate()
        print(f"Validation Gate status: {res['validation_gate_status']}")
        return 0
    except Exception as err:
        LOG.error("Validation gate audit failed: %s", err, exc_info=True)
        return 1


if __name__ == "__main__":
    exit(main())
