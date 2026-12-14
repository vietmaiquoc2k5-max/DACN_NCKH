#!/usr/bin/env python3
"""Negative Video Technical Integrity, EOF Determination, and FAR Exposure Auditor.

Performs rigorous technical audit of negative videos for the FireWatch project:
1. Multi-signal sequential decode & EOF determination:
   - Full sequential decoding (no seek probing or binary search substitution).
   - VFR timestamp tracking & stream duration reconciliation.
   - Detects mid-stream corruptions even when tail frame can be sought.
   - Distinguishes TRUNCATED_STREAM, DECODE_ERROR, UNKNOWN_EOF, and NORMAL_EOF.
   - Disallows unsafe tolerance heuristics (deficit <= 10 or <= 0.5% without duration proof).
2. Safe no-probe enforcement:
   - --no-probe mode strictly requires an existing verified audit receipt with matching SHA256.
   - Cannot create new technical PASS from metadata alone.
3. Strict FAR eligibility enforcement:
   - Separates Validation FAR exposure, Independent Test exposure, Train-contaminated videos,
     and Unresolved/Held-out inventory.
   - Enforces duplicate SHA-256 detection and exclusion.
   - Requires valid reviewer identity, ISO 8601 timestamp, full-view attestation, and zero leakage.
4. Human review conflict prevention:
   - Rejects review records with conflicting alias fields or SHA256 mismatches.
   - Prevents field-stitching across disparate sources.
5. Generates:
   - negative_video_technical_audit_report.md
   - negative_video_integrity_manifest.csv
   - negative_video_integrity_manifest.json
   - far_exposure_reconciliation.json
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import io
import json
import logging
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path
from typing import Any

import cv2

ROOT = Path(__file__).resolve().parent.parent

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
LOG = logging.getLogger("neg_tech_auditor")

TARGET_FAR_EXPOSURE_SEC = 18000.0  # 5.0 hours required by De Cuong NCKH

DISALLOWED_REVIEWERS = {
    "", "none", "null", "system", "auto", "script", "bot", "unassigned",
    "n/a", "pending", "annotator_pending", "unknown"
}

CONTAINER_TOLERANCE_FRAMES = 10
CONTAINER_TOLERANCE_PERCENT = 0.5
DEFAULT_FFMPEG_TIMEOUT_SEC = 300.0
AUDIT_SCHEMA_VERSION = 2
TIMESTAMP_EPSILON_SEC = 2e-6
SHA256_RE = re.compile(r"[0-9a-f]{64}")

_NULL_MUXER_DTS_WARN_RE = re.compile(
    r"^\[null\s*@\s*[^\]]+\]\s*Application provided invalid,\s*non monotonically increasing dts to muxer",
    re.IGNORECASE,
)
_FFMPEG_DECODE_ERROR_RE = re.compile(
    r"(invalid nal unit size|missing picture in access unit|error splitting the input into nal units|"
    r"corrupt decoded frame|error processing packet in decoder|error submitting packet|"
    r"decode_slice_header error|illegal .*pic_nums_idc|partial file|moov atom not found|"
    r"invalid data found when processing input|decoder not found|unsupported codec|"
    r"concealing \d+ dc|truncat|corrupt)",
    re.IGNORECASE,
)


class EOFStatus(str, Enum):
    """EOF classification taxonomy."""
    NORMAL_EOF = "NORMAL_EOF"
    TRUNCATED_STREAM = "TRUNCATED_STREAM"
    DECODE_ERROR = "DECODE_ERROR"
    UNKNOWN_EOF = "UNKNOWN_EOF"
    TIMEOUT = "TIMEOUT"


class TechnicalVerdict(str, Enum):
    """Technical verification verdict."""
    PASS = "PASS"
    FAIL = "FAIL"
    NOT_VERIFIED = "NOT_VERIFIED"


class ContentDecision(str, Enum):
    """Human content review decision."""
    VERIFIED_NEGATIVE = "VERIFIED_NEGATIVE"
    PENDING_HUMAN_REVIEW = "PENDING_HUMAN_REVIEW"
    FIRE_PRESENT = "FIRE_PRESENT"
    SMOKE_PRESENT = "SMOKE_PRESENT"
    UNCERTAIN = "UNCERTAIN"


def sha256_file(path: Path) -> str:
    """Compute SHA-256 checksum of a file on disk."""
    if not path.exists():
        return "FILE_NOT_FOUND"
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _finite_seconds(value: Any) -> float | None:
    """Convert numeric/string seconds to finite float, or None if invalid/non-finite."""
    try:
        number = float(value)
    except (ValueError, TypeError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def read_external_decode_csv(path: Path) -> tuple[dict[str, tuple[str, str, int]], str]:
    """Read reported per-file decode outcomes without treating them as verified EOF proof."""
    records: dict[str, tuple[str, str, int]] = {}
    source = path.read_bytes()
    with io.StringIO(source.decode("utf-8-sig"), newline="") as handle:
        reader = csv.DictReader(handle)
        fields = {name.strip().lower().replace("_", ""): name for name in reader.fieldnames or []}
        filename_column = fields.get("filename") or fields.get("name")
        status_column = fields.get("decodestatus") or fields.get("status")
        if (
            not filename_column or not status_column or not {"sha256", "exitcode"} <= fields.keys()
            or len(fields) != len(reader.fieldnames or [])
        ):
            raise ValueError("External decode CSV requires filename, sha256, decode_status and exit_code")
        for row in reader:
            name = (row[filename_column] or "").strip()
            sha = (row[fields["sha256"]] or "").strip().lower()
            status = (row[status_column] or "").strip().upper()
            try:
                exit_code = int(row[fields["exitcode"]] or "")
            except ValueError as exc:
                raise ValueError(f"Invalid exit code in external CSV row {reader.line_num}") from exc
            if (
                not name or "/" in name or "\\" in name or name.casefold() in records
                or not SHA256_RE.fullmatch(sha) or None in row
                or status not in {"FULL_DECODE_OK", "DECODE_ERROR"}
                or (status == "FULL_DECODE_OK") != (exit_code == 0)
            ):
                raise ValueError(f"Invalid or duplicate external decode CSV row {reader.line_num}")
            records[name.casefold()] = (sha, status, exit_code)
    if not records:
        raise ValueError("External decode CSV contains no per-file evidence")
    return records, hashlib.sha256(source).hexdigest()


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


def atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    """Write JSON data to disk atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_fd, temp_path = tempfile.mkstemp(dir=str(path.parent), prefix="tmp_aud_", suffix=".json")
    try:
        with os.fdopen(temp_fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(temp_path, path)
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def atomic_write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    """Write CSV data to disk atomically."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_fd, temp_path = tempfile.mkstemp(dir=str(path.parent), prefix="tmp_aud_", suffix=".csv")
    try:
        with os.fdopen(temp_fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temp_path, path)
    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


@dataclass
class VideoIntegrityRecord:
    """Detailed integrity and audit record for a single negative video."""
    video_id: str
    filename: str
    relative_path: str
    file_path: str
    file_exists: bool
    file_size_bytes: int
    sha256_actual: str
    sha256_manifest: str
    sha256_match: bool
    fps: float
    width: int
    height: int
    declared_frame_count: int
    decoded_frame_count: int
    frame_count_diff: int
    frame_count_diff_percent: float
    declared_duration_sec: float
    decoded_duration_sec: float
    last_frame_timestamp_sec: float
    eof_status: str
    technical_verdict: str
    technical_notes: str
    content_decision: str
    reviewer_name: str
    review_timestamp: str
    attest_full_video_viewed: bool
    split_membership: str
    eligible_for_far: bool
    ineligibility_reasons: str
    is_vfr: bool = False
    stream_duration_sec: float = 0.0
    decoder_errors: str = ""
    process_return_code: int | None = None
    is_duplicate_sha: bool = False
    container_duration_sec: float = 0.0
    stream_start_time_sec: float = 0.0
    selected_video_stream_index: int = 0
    video_stream_count: int = 0
    timestamp_basis: str = "unknown"
    pts_monotonic: bool | None = None
    dts_monotonic: bool = True
    ffmpeg_command: str = ""
    ffmpeg_version: str = ""
    ffmpeg_elapsed_sec: float = 0.0
    ffmpeg_timed_out: bool = False
    ffprobe_error: str = ""
    ffprobe_frame_count: int = 0
    observed_pts_gap_count: int = 0
    external_decode_status: str = ""
    external_decode_exit_code: int | None = None


@dataclass
class StreamProbeResult:
    """Structured result and full provenance from multi-signal stream probing."""
    decoded_frame_count: int
    declared_frame_count: int
    fps: float
    width: int
    height: int
    last_pts_sec: float
    eof_status: str
    notes: list[str]
    is_vfr: bool = False
    stream_duration_sec: float = 0.0
    container_duration_sec: float = 0.0
    stream_start_time_sec: float = 0.0
    selected_video_stream_index: int = 0
    video_stream_count: int = 0
    timestamp_basis: str = "unknown"
    pts_monotonic: bool | None = None
    dts_monotonic: bool = True
    decoder_errors: list[str] | None = None
    muxer_warnings: list[str] | None = None
    process_return_code: int | None = None
    ffmpeg_command: str = ""
    ffmpeg_version: str = ""
    ffmpeg_elapsed_sec: float = 0.0
    ffmpeg_timed_out: bool = False
    ffprobe_packet_count: int = 0
    ffprobe_error: str = ""
    ffprobe_frame_count: int = 0
    observed_pts_gap_count: int = 0


class NegativeVideoTechnicalAuditor:
    """Engine for video stream decoding, EOF analysis, and FAR exposure audit."""

    def __init__(
        self,
        manifest_path: Path,
        split_manifest_path: Path,
        video_dirs: list[Path],
        output_dir: Path,
        val_review_manifest_path: Path | None = None,
        target_hours: float = 5.0,
        trusted_receipt_path: Path | None = None,
        ffmpeg_timeout_sec: float = DEFAULT_FFMPEG_TIMEOUT_SEC,
        external_decode_csv: Path | None = None,
    ) -> None:
        resolved_out = Path(output_dir).resolve()
        datasets_root = (ROOT / "datasets").resolve()
        if resolved_out == datasets_root or datasets_root in resolved_out.parents:
            raise ValueError(f"Refusing to write audit outputs inside dataset directory: {resolved_out}")
        if ffmpeg_timeout_sec <= 0:
            raise ValueError(f"ffmpeg_timeout_sec must be positive, got {ffmpeg_timeout_sec}")

        self.manifest_path = manifest_path
        self.split_manifest_path = split_manifest_path
        self.video_dirs = video_dirs
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.val_review_manifest_path = val_review_manifest_path
        self.target_hours = target_hours
        self.target_exposure_sec = target_hours * 3600.0
        self.trusted_receipt_path = trusted_receipt_path
        self.ffmpeg_timeout_sec = float(ffmpeg_timeout_sec)
        self.external_decode, self.external_decode_sha256 = (
            read_external_decode_csv(external_decode_csv) if external_decode_csv else ({}, None)
        )

        self.ffmpeg_available = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
        self.ffmpeg_version = self._detect_ffmpeg_version()
        self.split_membership = self._index_split_membership()
        self.val_human_reviews = self._load_validation_human_reviews()
        self.trusted_receipts = self._load_trusted_receipts()
        self._last_probe_result: StreamProbeResult | None = None

    def _index_split_membership(self) -> dict[str, set[str]]:
        """Map negative video IDs to their sampled dataset splits."""
        membership: dict[str, set[str]] = {}
        if not self.split_manifest_path.exists():
            LOG.warning("Split manifest not found: %s", self.split_manifest_path)
            return membership

        with open(self.split_manifest_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                split = row.get("split", "").strip().lower()
                vid = row.get("video_id", "").strip()
                if not vid or not split:
                    continue
                membership.setdefault(vid, set()).add(split)
                m = re.match(r"((?:VN_)?NEG_[0-9]+)", vid)
                if m:
                    base_id = m.group(1)
                    norm_id = base_id.replace("VN_", "") if base_id.startswith("VN_") else base_id
                    membership.setdefault(base_id, set()).add(split)
                    membership.setdefault(norm_id, set()).add(split)
                    membership.setdefault(f"VN_{norm_id}", set()).add(split)
        return membership

    def _load_validation_human_reviews(self) -> dict[str, dict[str, Any]]:
        """Load human review entries if worksheet or manifest exists."""
        reviews: dict[str, dict[str, Any]] = {}
        if self.val_review_manifest_path and self.val_review_manifest_path.exists():
            with open(self.val_review_manifest_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    vid = row.get("video_id", "").strip()
                    if vid:
                        reviews[vid] = dict(row)
                        norm_id = vid.replace("VN_", "")
                        reviews[norm_id] = dict(row)
        return reviews

    def _load_trusted_receipts(self) -> dict[str, dict[str, Any]]:
        """Load verified technical receipts for safe --no-probe mode."""
        receipts: dict[str, dict[str, Any]] = {}
        candidate_paths = []
        if self.trusted_receipt_path and self.trusted_receipt_path.exists():
            candidate_paths.append(self.trusted_receipt_path)
        candidate_paths.extend([
            self.output_dir / "negative_video_integrity_manifest.json",
        ])

        for p in candidate_paths:
            if p.exists():
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    if not isinstance(data, dict) or data.get("schema_version") != AUDIT_SCHEMA_VERSION:
                        continue
                    videos = data.get("videos", [])
                    for item in videos:
                        if not isinstance(item, dict):
                            continue
                        vid = item.get("video_id")
                        duration = _finite_seconds(item.get("stream_duration_sec"))
                        count = item.get("decoded_frame_count")
                        if (
                            isinstance(vid, str) and vid and vid not in receipts
                            and item.get("technical_verdict") == TechnicalVerdict.PASS.value
                            and item.get("eof_status") == EOFStatus.NORMAL_EOF.value
                            and item.get("timestamp_basis") == "ffprobe_frame_pts"
                            and item.get("pts_monotonic") is True
                            and type(item.get("process_return_code")) is int
                            and item["process_return_code"] == 0
                            and item.get("decoder_errors") == ""
                            and item.get("ffprobe_error") == ""
                            and type(count) is int and count > 0
                            and item.get("ffprobe_frame_count") == count
                            and duration is not None and duration > 0
                            and _finite_seconds(item.get("last_frame_timestamp_sec")) is not None
                        ):
                            receipts[vid] = item
                except (OSError, json.JSONDecodeError, TypeError) as err:
                    LOG.debug("Could not parse receipt at %s: %s", p, err)
        return receipts

    @staticmethod
    def _detect_ffmpeg_version() -> str:
        """Return first line of `ffmpeg -version`, or empty string if unavailable."""
        if not shutil.which("ffmpeg"):
            return ""
        try:
            proc = subprocess.run(
                ["ffmpeg", "-version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
            )
            if proc.returncode == 0 and proc.stdout:
                return proc.stdout.splitlines()[0].strip()
        except (OSError, subprocess.SubprocessError) as err:
            LOG.warning("Failed to query ffmpeg version: %s", err)
        return ""

    @staticmethod
    def _run_subprocess_with_cleanup(cmd: list[str], timeout_sec: float) -> dict[str, Any]:
        """Run a subprocess with guaranteed process termination on timeout.

        Args:
            cmd: Command and arguments list.
            timeout_sec: Maximum wall-clock seconds to wait before killing process.

        Returns:
            Dict containing returncode, stdout, stderr, timed_out, elapsed_sec, and spawn_error.
        """
        t0 = time.monotonic()
        proc: subprocess.Popen[str] | None = None
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            stdout, stderr = proc.communicate(timeout=timeout_sec)
            return {
                "returncode": int(proc.returncode if proc.returncode is not None else -1),
                "stdout": stdout or "",
                "stderr": stderr or "",
                "timed_out": False,
                "elapsed_sec": round(time.monotonic() - t0, 4),
                "spawn_error": "",
            }
        except subprocess.TimeoutExpired:
            partial_out = ""
            partial_err = ""
            if proc is not None:
                try:
                    proc.kill()
                except OSError as kill_err:
                    LOG.warning("Failed killing timed-out process PID %s: %s", proc.pid, kill_err)
                try:
                    partial_out, partial_err = proc.communicate(timeout=5)
                except (OSError, subprocess.SubprocessError) as drain_err:
                    LOG.warning("Failed draining timed-out process pipes: %s", drain_err)
            LOG.warning("Subprocess timed out after %.2fs: %s", timeout_sec, " ".join(cmd))
            return {
                "returncode": -1,
                "stdout": partial_out or "",
                "stderr": partial_err or "",
                "timed_out": True,
                "elapsed_sec": round(time.monotonic() - t0, 4),
                "spawn_error": "",
            }
        except (OSError, subprocess.SubprocessError) as err:
            if proc is not None and proc.poll() is None:
                try:
                    proc.kill()
                    proc.communicate(timeout=5)
                except (OSError, subprocess.SubprocessError):
                    pass
            LOG.error("Subprocess execution error (%s): %s", " ".join(cmd), err)
            return {
                "returncode": -1,
                "stdout": "",
                "stderr": "",
                "timed_out": False,
                "elapsed_sec": round(time.monotonic() - t0, 4),
                "spawn_error": str(err),
            }

    @staticmethod
    def _parse_rational(val: Any) -> float:
        """Parse rational strings like '60000/1001' or numeric values cleanly."""
        if val is None:
            return 0.0
        s = str(val).strip()
        if not s or s == "0/0":
            return 0.0
        if "/" in s:
            num_s, den_s = s.split("/", 1)
            try:
                den = float(den_s)
                return float(num_s) / den if den != 0.0 else 0.0
            except ValueError:
                return 0.0
        try:
            return float(s)
        except ValueError:
            return 0.0

    def _inspect_with_ffprobe(self, video_path: Path) -> dict[str, Any]:
        """Inspect container, stream, packet, and decoded frame timestamps via ffprobe."""
        result: dict[str, Any] = {
            "available": self.ffmpeg_available,
            "ok": False,
            "timed_out": False,
            "error": "",
            "container_duration_sec": 0.0,
            "stream_duration_sec": 0.0,
            "stream_start_time_sec": 0.0,
            "selected_video_stream_index": 0,
            "video_stream_count": 0,
            "codec_name": "",
            "width": 0,
            "height": 0,
            "fps": 0.0,
            "nb_frames": 0,
            "packet_count": 0,
            "decoded_frame_count": 0,
            "first_frame_pts_sec": None,
            "last_frame_pts_sec": None,
            "decoded_duration_sec": None,
            "pts_monotonic": None,
            "observed_pts_gap_count": 0,
            "first_pkt_pts_sec": None,
            "last_pkt_pts_sec": None,
            "dts_monotonic": True,
            "dts_violations": 0,
            "pts_sorted_deltas": [],
            "is_vfr": False,
            "command": "",
        }
        if not self.ffmpeg_available:
            result["error"] = "FFmpeg and FFprobe are both required for verified EOF"
            return result
        if not video_path.exists():
            return result

        cmd = [
            "ffprobe",
            "-v", "error",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            "-show_packets",
            "-show_frames",
            "-select_streams", "v:0",
            "-show_entries",
            "format=duration,start_time:"
            "stream=index,codec_name,codec_type,width,height,r_frame_rate,avg_frame_rate,duration,start_time,nb_frames:"
            "packet=pts_time,dts_time,duration_time:"
            "frame=pts_time,duration_time,pkt_duration_time",
            str(video_path),
        ]
        result["command"] = " ".join(cmd)
        proc_res = self._run_subprocess_with_cleanup(cmd, timeout_sec=self.ffmpeg_timeout_sec)
        if proc_res["timed_out"]:
            result["timed_out"] = True
            result["error"] = f"FFprobe timed out after {self.ffmpeg_timeout_sec}s"
            return result
        if proc_res["spawn_error"]:
            result["error"] = f"FFprobe execution error: {proc_res['spawn_error']}"
            return result
        if proc_res["returncode"] != 0 or proc_res["stderr"].strip() or not proc_res["stdout"].strip():
            err_msg = proc_res["stderr"].strip() or f"FFprobe returned code {proc_res['returncode']}"
            result["error"] = f"FFprobe: {err_msg}"
            return result

        try:
            payload = json.loads(proc_res["stdout"])
        except json.JSONDecodeError as err:
            result["error"] = f"FFprobe invalid JSON output: {err}"
            return result

        if not isinstance(payload, dict):
            result["error"] = "FFprobe output has no structured report"
            return result
        fmt = payload.get("format") or {}
        streams = payload.get("streams") or []
        combined = payload.get("packets_and_frames") or []
        packets = payload.get("packets") or [r for r in combined if r.get("type") == "packet"]
        frames = payload.get("frames") or [r for r in combined if r.get("type") == "frame"]

        result["container_duration_sec"] = _finite_seconds(fmt.get("duration")) or 0.0
        if not streams:
            result["error"] = "FFprobe found no video stream (0:v:0)"
            return result

        vs = streams[0]
        result["ok"] = True
        result["video_stream_count"] = len(streams)
        result["selected_video_stream_index"] = int(vs.get("index") or 0)
        result["codec_name"] = str(vs.get("codec_name") or "")
        result["width"] = int(vs.get("width") or 0)
        result["height"] = int(vs.get("height") or 0)
        avg_fps = self._parse_rational(vs.get("avg_frame_rate"))
        r_fps = self._parse_rational(vs.get("r_frame_rate"))
        result["fps"] = avg_fps if avg_fps > 0 else r_fps
        raw_nb = str(vs.get("nb_frames") or "").strip()
        result["nb_frames"] = int(raw_nb) if raw_nb.isdigit() else 0
        result["stream_start_time_sec"] = _finite_seconds(vs.get("start_time")) or 0.0
        stream_dur = _finite_seconds(vs.get("duration")) or 0.0
        result["packet_count"] = len(packets)

        dts_vals: list[float] = []
        pts_vals: list[float] = []
        last_pkt_end: float | None = None
        for pkt in packets:
            dts = _finite_seconds(pkt.get("dts_time"))
            if dts is not None:
                dts_vals.append(dts)
            pts_val = _finite_seconds(pkt.get("pts_time"))
            if pts_val is not None:
                pts_vals.append(pts_val)
                dur_val = _finite_seconds(pkt.get("duration_time")) or 0.0
                cand_end = pts_val + dur_val
                if last_pkt_end is None or cand_end > last_pkt_end:
                    last_pkt_end = cand_end

        dts_violations = sum(1 for i in range(1, len(dts_vals)) if dts_vals[i] < dts_vals[i - 1] - 1e-6)
        result["dts_violations"] = dts_violations
        result["dts_monotonic"] = (dts_violations == 0)

        if pts_vals:
            pts_sorted = sorted(pts_vals)
            result["first_pkt_pts_sec"] = pts_sorted[0]
            result["last_pkt_pts_sec"] = pts_sorted[-1]
            deltas = [pts_sorted[i] - pts_sorted[i - 1] for i in range(1, len(pts_sorted))]
            result["pts_sorted_deltas"] = deltas
            if len(deltas) > 10:
                mean_d = sum(deltas) / len(deltas)
                var_d = sum((d - mean_d) ** 2 for d in deltas) / len(deltas)
                pos_deltas = [d for d in deltas if d > 1e-6]
                ratio_vfr = (
                    (max(pos_deltas) / min(pos_deltas)) > 1.25
                    if len(pos_deltas) >= 5 and min(pos_deltas) > 0
                    else False
                )
                if var_d > 0.0001 or ratio_vfr:
                    result["is_vfr"] = True
            if stream_dur <= 0.0 and last_pkt_end is not None:
                start_anchor = _finite_seconds(vs.get("start_time"))
                if start_anchor is None:
                    start_anchor = pts_sorted[0]
                stream_dur = max(0.0, last_pkt_end - start_anchor)

        result["stream_duration_sec"] = max(0.0, stream_dur)
        result["decoded_frame_count"] = len(frames)
        frame_pts = [_finite_seconds(frame.get("pts_time")) for frame in frames]
        if not frame_pts or any(pts is None for pts in frame_pts):
            return result
        timestamps = [pts for pts in frame_pts if pts is not None]
        deltas = [end - start for start, end in zip(timestamps, timestamps[1:])]
        durations = [
            _finite_seconds(frame.get("duration_time")) or _finite_seconds(frame.get("pkt_duration_time"))
            for frame in frames
        ]
        result["first_frame_pts_sec"] = timestamps[0]
        result["last_frame_pts_sec"] = timestamps[-1]
        result["pts_monotonic"] = all(delta > 0 for delta in deltas)
        result["observed_pts_gap_count"] = sum(
            duration is not None and duration > 0 and delta > duration + TIMESTAMP_EPSILON_SEC
            for delta, duration in zip(deltas, durations)
        )
        trailing_dur = durations[-1]
        if (trailing_dur is None or trailing_dur <= 0) and result["pts_monotonic"]:
            trailing_dur = next((d for d in reversed(durations) if d is not None and d > 0), None)
            if trailing_dur is None and result["fps"] > 0:
                trailing_dur = 1.0 / result["fps"]
        if result["pts_monotonic"] and trailing_dur is not None and trailing_dur > 0:
            result["decoded_duration_sec"] = timestamps[-1] - timestamps[0] + trailing_dur
        return result

    def _run_ffmpeg_decode_audit(self, video_path: Path) -> dict[str, Any]:
        """Run strict FFmpeg video stream decode with -err_detect +explode -xerror."""
        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-v", "error",
            "-err_detect", "+explode",
            "-xerror",
            "-i", str(video_path),
            "-map", "0:v:0",
            "-fps_mode", "passthrough",
            "-f", "null",
            "-",
        ]
        if not self.ffmpeg_available or not video_path.exists():
            return {
                "command": " ".join(cmd),
                "returncode": None,
                "timed_out": False,
                "elapsed_sec": 0.0,
                "decoder_errors": [],
                "muxer_warnings": [],
                "other_warnings": [],
            }

        proc_res = self._run_subprocess_with_cleanup(cmd, timeout_sec=self.ffmpeg_timeout_sec)
        decoder_errors: list[str] = []
        muxer_warnings: list[str] = []
        other_warnings: list[str] = []

        if proc_res["timed_out"]:
            decoder_errors.append(
                f"FFmpeg decode audit timed out after {self.ffmpeg_timeout_sec:.1f}s"
            )
            return {
                "command": " ".join(cmd),
                "returncode": proc_res["returncode"],
                "timed_out": True,
                "elapsed_sec": proc_res["elapsed_sec"],
                "decoder_errors": decoder_errors,
                "muxer_warnings": muxer_warnings,
                "other_warnings": other_warnings,
            }

        if proc_res["spawn_error"]:
            decoder_errors.append(f"FFmpeg execution failed: {proc_res['spawn_error']}")

        rc = proc_res["returncode"]
        if proc_res["stderr"]:
            for raw_line in proc_res["stderr"].splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                if _NULL_MUXER_DTS_WARN_RE.match(line):
                    muxer_warnings.append(line)
                    continue
                if _FFMPEG_DECODE_ERROR_RE.search(line) or rc != 0:
                    decoder_errors.append(f"FFmpeg: {line}")
                else:
                    other_warnings.append(line)

        if rc != 0:
            decoder_errors.insert(0, f"FFmpeg process returned non-zero code {rc}")

        return {
            "command": " ".join(cmd),
            "returncode": rc,
            "timed_out": False,
            "elapsed_sec": proc_res["elapsed_sec"],
            "decoder_errors": decoder_errors,
            "muxer_warnings": muxer_warnings,
            "other_warnings": other_warnings,
        }

    def probe_video_stream_detailed(
        self,
        video_path: Path,
        expected_frames: int,
        expected_fps: float,
        expected_duration: float,
    ) -> StreamProbeResult:
        """Probe video stream integrity using FFprobe, strict FFmpeg decode, and OpenCV."""
        notes: list[str] = []
        decoder_errors: list[str] = []

        if not video_path.exists():
            res = StreamProbeResult(
                0, 0, 0.0, 0, 0, 0.0, EOFStatus.DECODE_ERROR.value,
                ["File not found on disk"], decoder_errors=["File not found on disk"],
                ffmpeg_version=self.ffmpeg_version,
            )
            self._last_probe_result = res
            return res

        if video_path.stat().st_size == 0:
            res = StreamProbeResult(
                0, 0, 0.0, 0, 0, 0.0, EOFStatus.DECODE_ERROR.value,
                ["Empty 0-byte video file"], decoder_errors=["Empty 0-byte video file"],
                ffmpeg_version=self.ffmpeg_version,
            )
            self._last_probe_result = res
            return res

        if not self.ffmpeg_available:
            message = "FFmpeg and FFprobe are both required for verified EOF"
            res = StreamProbeResult(
                0, expected_frames, expected_fps, 0, 0, 0.0, EOFStatus.UNKNOWN_EOF.value,
                [message], ffprobe_error=message, ffmpeg_version=self.ffmpeg_version,
            )
            self._last_probe_result = res
            return res

        ffprobe_info = self._inspect_with_ffprobe(video_path)
        ffmpeg_res = self._run_ffmpeg_decode_audit(video_path)
        probe_error = ffprobe_info["error"]

        decoder_errors.extend(ffmpeg_res["decoder_errors"])
        if ffprobe_info["timed_out"] or ffmpeg_res["timed_out"]:
            timeout_note = ffprobe_info["error"] or "; ".join(ffmpeg_res["decoder_errors"]) or "Subprocess timed out"
            res = StreamProbeResult(
                0,
                max(expected_frames, ffprobe_info["nb_frames"], ffprobe_info["packet_count"]),
                ffprobe_info["fps"] or expected_fps,
                ffprobe_info["width"],
                ffprobe_info["height"],
                0.0,
                EOFStatus.TIMEOUT.value,
                [timeout_note],
                stream_duration_sec=ffprobe_info["stream_duration_sec"],
                container_duration_sec=ffprobe_info["container_duration_sec"],
                stream_start_time_sec=ffprobe_info["stream_start_time_sec"],
                selected_video_stream_index=ffprobe_info["selected_video_stream_index"],
                video_stream_count=ffprobe_info["video_stream_count"],
                decoder_errors=decoder_errors,
                ffprobe_error=probe_error,
                muxer_warnings=ffmpeg_res["muxer_warnings"],
                process_return_code=ffmpeg_res["returncode"],
                ffmpeg_command=ffmpeg_res["command"],
                ffmpeg_version=self.ffmpeg_version,
                ffmpeg_elapsed_sec=ffmpeg_res["elapsed_sec"],
                ffmpeg_timed_out=True,
                ffprobe_packet_count=ffprobe_info["packet_count"],
            )
            self._last_probe_result = res
            return res

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            cap.release()
            err_notes = ["OpenCV could not open video stream"] + decoder_errors
            res = StreamProbeResult(
                0, expected_frames, expected_fps, 0, 0, 0.0,
                EOFStatus.DECODE_ERROR.value, err_notes,
                stream_duration_sec=ffprobe_info["stream_duration_sec"],
                container_duration_sec=ffprobe_info["container_duration_sec"],
                stream_start_time_sec=ffprobe_info["stream_start_time_sec"],
                selected_video_stream_index=ffprobe_info["selected_video_stream_index"],
                video_stream_count=ffprobe_info["video_stream_count"],
                decoder_errors=decoder_errors,
                ffprobe_error=probe_error,
                process_return_code=ffmpeg_res["returncode"],
                ffmpeg_command=ffmpeg_res["command"],
                ffmpeg_version=self.ffmpeg_version,
                ffmpeg_elapsed_sec=ffmpeg_res["elapsed_sec"],
                ffprobe_packet_count=ffprobe_info["packet_count"],
            )
            self._last_probe_result = res
            return res

        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
        container_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

        stream_packet_fc = ffprobe_info["packet_count"] if ffprobe_info["ok"] else 0
        if expected_frames > 0:
            effective_declared_fc = max(container_frames, expected_frames, ffprobe_info["nb_frames"])
        elif ffprobe_info["ok"] and ffprobe_info["nb_frames"] > 0 and ffprobe_info["stream_start_time_sec"] > 0.0:
            # Avoid OpenCV CAP_PROP_FRAME_COUNT including empty edit/start_time gaps.
            effective_declared_fc = ffprobe_info["nb_frames"]
        else:
            effective_declared_fc = (
                container_frames if container_frames > 0
                else (ffprobe_info["nb_frames"] if ffprobe_info["nb_frames"] > 0 else stream_packet_fc)
            )
        effective_fps = (
            fps if fps > 0.0
            else (ffprobe_info["fps"] if ffprobe_info["fps"] > 0.0 and container_frames > 0 else expected_fps)
        )

        if effective_declared_fc <= 0 or effective_fps <= 0.0 or width <= 0 or height <= 0:
            cap.release()
            if decoder_errors:
                eof_bad = EOFStatus.DECODE_ERROR.value
                bad_notes = ["Decode failure with invalid/missing header metadata"] + decoder_errors
            else:
                eof_bad = EOFStatus.UNKNOWN_EOF.value
                bad_notes = ["Invalid container header metadata (non-positive frames, fps, or resolution)"]
            res = StreamProbeResult(
                0, effective_declared_fc, max(0.0, effective_fps), width, height, 0.0,
                eof_bad, bad_notes,
                stream_duration_sec=ffprobe_info["stream_duration_sec"],
                container_duration_sec=ffprobe_info["container_duration_sec"],
                stream_start_time_sec=ffprobe_info["stream_start_time_sec"],
                selected_video_stream_index=ffprobe_info["selected_video_stream_index"],
                video_stream_count=ffprobe_info["video_stream_count"],
                decoder_errors=decoder_errors,
                ffprobe_error=probe_error,
                process_return_code=ffmpeg_res["returncode"],
                ffmpeg_command=ffmpeg_res["command"],
                ffmpeg_version=self.ffmpeg_version,
                ffmpeg_elapsed_sec=ffmpeg_res["elapsed_sec"],
                ffprobe_packet_count=ffprobe_info["packet_count"],
            )
            self._last_probe_result = res
            return res

        # 1. Full Sequential OpenCV Decode
        decoded_fc = 0
        last_pts_sec = 0.0
        prev_pts_sec = -1.0
        pts_deltas: list[float] = []

        ret0, frame0 = cap.read()
        if not ret0 or frame0 is None:
            cap.release()
            err_notes = ["Failed to decode initial frame (Frame 0)"] + decoder_errors
            res = StreamProbeResult(
                0, effective_declared_fc, effective_fps, width, height, 0.0,
                EOFStatus.DECODE_ERROR.value, err_notes,
                stream_duration_sec=ffprobe_info["stream_duration_sec"],
                container_duration_sec=ffprobe_info["container_duration_sec"],
                stream_start_time_sec=ffprobe_info["stream_start_time_sec"],
                selected_video_stream_index=ffprobe_info["selected_video_stream_index"],
                video_stream_count=ffprobe_info["video_stream_count"],
                decoder_errors=decoder_errors,
                ffprobe_error=probe_error,
                process_return_code=ffmpeg_res["returncode"],
                ffmpeg_command=ffmpeg_res["command"],
                ffmpeg_version=self.ffmpeg_version,
                ffmpeg_elapsed_sec=ffmpeg_res["elapsed_sec"],
                ffprobe_packet_count=ffprobe_info["packet_count"],
            )
            self._last_probe_result = res
            return res

        decoded_fc = 1
        pos0 = cap.get(cv2.CAP_PROP_POS_MSEC)
        if pos0 is not None and pos0 >= 0:
            last_pts_sec = pos0 / 1000.0
            prev_pts_sec = last_pts_sec

        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                break
            decoded_fc += 1
            pos_msec = cap.get(cv2.CAP_PROP_POS_MSEC)
            if pos_msec is not None and pos_msec >= 0:
                current_pts = pos_msec / 1000.0
                last_pts_sec = current_pts
                if prev_pts_sec >= 0.0:
                    pts_deltas.append(current_pts - prev_pts_sec)
                prev_pts_sec = current_pts

        # 2. Mid-stream corruption check: if sequential decode stopped early, probe tail seek
        can_read_tail = False
        if decoded_fc < effective_declared_fc:
            target_frame = effective_declared_fc - 1
            pos_before_seek = _finite_seconds(cap.get(cv2.CAP_PROP_POS_FRAMES))
            seek_success = cap.set(cv2.CAP_PROP_POS_FRAMES, target_frame)
            if seek_success:
                ret_tail, frame_tail = cap.read()
                reported_next_index = _finite_seconds(cap.get(cv2.CAP_PROP_POS_FRAMES))
                if ret_tail and frame_tail is not None:
                    if reported_next_index is not None and (
                        reported_next_index > 0 or (pos_before_seek is not None and reported_next_index != pos_before_seek)
                    ):
                        can_read_tail = abs(reported_next_index - (target_frame + 1)) < 0.5
                    else:
                        can_read_tail = True
            if can_read_tail:
                decoder_errors.append(
                    f"Mid-stream corruption: sequential decode failed at frame {decoded_fc}/{effective_declared_fc}, "
                    f"yet tail frame {effective_declared_fc - 1} was readable via seek."
                )

        cap.release()

        # Native displayed frames, unlike packet counts, corroborate sequential decode.
        native_frame_count = ffprobe_info.get("decoded_frame_count", 0)
        native_pts_monotonic = ffprobe_info.get("pts_monotonic")
        native_duration = ffprobe_info.get("decoded_duration_sec")
        native_last_pts = ffprobe_info.get("last_frame_pts_sec")
        ffprobe_matches_cv = (
            ffprobe_info["ok"]
            and native_frame_count == decoded_fc
            and native_last_pts is not None
        )
        if ffprobe_matches_cv:
            last_pts_sec = native_last_pts
            timestamp_basis = "ffprobe_frame_pts"
        elif any(d != 0.0 for d in pts_deltas) or last_pts_sec > 0.0:
            timestamp_basis = "opencv_pos_msec_wrapper"
        else:
            last_pts_sec = (decoded_fc / effective_fps) if effective_fps > 0.0 else 0.0
            timestamp_basis = "cfr_frame_count_fallback"

        if not ffprobe_info["dts_monotonic"]:
            decoder_errors.append(
                f"FFprobe detected {ffprobe_info['dts_violations']} non-monotonic DTS packet(s)"
            )
        if native_pts_monotonic is False:
            decoder_errors.append("FFprobe decoded presentation PTS is not strictly increasing")
        if probe_error:
            notes.append(probe_error)
        observed_gap_count = ffprobe_info.get("observed_pts_gap_count", 0)
        if observed_gap_count:
            notes.append(f"{observed_gap_count} frame PTS gaps exceed the preceding frame duration")

        # Detect VFR from native timestamps or OpenCV POS_MSEC deltas.
        is_vfr = bool(ffprobe_info["is_vfr"])
        if not is_vfr and len(pts_deltas) > 10:
            mean_delta = sum(pts_deltas) / len(pts_deltas)
            var_delta = sum((d - mean_delta) ** 2 for d in pts_deltas) / len(pts_deltas)
            if var_delta > 0.0001:
                is_vfr = True
        if is_vfr:
            notes.append("Variable Frame Rate (VFR) detected; duration anchored to native PTS")

        # Separate video stream duration from audio/container duration
        if ffprobe_matches_cv and native_duration is not None:
            stream_duration_sec = native_duration
        elif timestamp_basis == "opencv_pos_msec_wrapper" and last_pts_sec > 0.0:
            step = (1.0 / effective_fps) if effective_fps > 0 else 0.0
            start_anchor = ffprobe_info["stream_start_time_sec"] if ffprobe_info["ok"] else 0.0
            stream_duration_sec = max(0.0, (last_pts_sec - start_anchor) + step)
        else:
            stream_duration_sec = (decoded_fc / effective_fps) if effective_fps > 0 else 0.0

        container_dur = ffprobe_info["container_duration_sec"] if ffprobe_info["ok"] else 0.0
        if container_dur > 0.0 and stream_duration_sec > 0.0 and abs(container_dur - stream_duration_sec) > 1.0:
            notes.append(
                f"Container duration ({container_dur:.2f}s) differs from video stream duration ({stream_duration_sec:.2f}s); "
                "using video stream duration only"
            )

        if ffmpeg_res["muxer_warnings"]:
            notes.append(f"Ignored {len(ffmpeg_res['muxer_warnings'])} benign null-muxer DTS warning(s)")

        # Prefer observed decode errors over metadata-based deficit heuristics.
        diff = effective_declared_fc - decoded_fc
        diff_pct = (diff / effective_declared_fc) * 100.0 if effective_declared_fc > 0 else 0.0
        duration_tolerance = 2.0 / effective_fps + TIMESTAMP_EPSILON_SEC
        declared_video_duration = ffprobe_info["stream_duration_sec"]
        manifest_duration = expected_duration
        if (
            declared_video_duration > 0 and container_dur - declared_video_duration > duration_tolerance
            and abs(expected_duration - container_dur) <= duration_tolerance
        ):
            notes.append("Manifest duration refers to the longer container; compare the video stream duration")
            manifest_duration = 0.0

        if can_read_tail:
            notes.append(f"Corrupted stream mid-video (stopped at frame {decoded_fc}/{effective_declared_fc})")
            eof_status = EOFStatus.DECODE_ERROR.value
        elif decoded_fc == 0:
            notes.append("Zero frames successfully decoded")
            eof_status = EOFStatus.DECODE_ERROR.value
        elif decoder_errors:
            notes.append(
                f"Stream decode integrity failure at {decoded_fc}/{effective_declared_fc} frames -> DECODE_ERROR"
            )
            eof_status = EOFStatus.DECODE_ERROR.value
        elif not ffprobe_info["ok"] or ffmpeg_res["returncode"] != 0:
            notes.append("Independent probe and strict decode proof are required")
            eof_status = EOFStatus.UNKNOWN_EOF.value
        elif diff > CONTAINER_TOLERANCE_FRAMES and diff_pct > CONTAINER_TOLERANCE_PERCENT:
            notes.append(f"Premature stream cut: missing {diff} frames ({diff_pct:.2f}%) -> TRUNCATED_STREAM")
            eof_status = EOFStatus.TRUNCATED_STREAM.value
        elif (
            any(count > 0 and count != decoded_fc for count in (expected_frames, ffprobe_info["nb_frames"]))
            or diff > 2 or not ffprobe_matches_cv or native_pts_monotonic is not True
            or native_duration is None or native_duration <= 0.0
        ):
            notes.append("Sequential frame count or native presentation timeline lacks EOF proof")
            eof_status = EOFStatus.UNKNOWN_EOF.value
        elif (
            (manifest_duration > 0 and abs(native_duration - manifest_duration) > duration_tolerance)
            or (
                declared_video_duration > 0
                and abs(native_duration - declared_video_duration) > duration_tolerance
                and not (
                    ffprobe_info["stream_start_time_sec"] > 0.0
                    and abs((native_duration + ffprobe_info["stream_start_time_sec"]) - declared_video_duration)
                    <= duration_tolerance
                )
            )
        ):
            notes.append("Decoded presentation endpoint disagrees with declared video duration")
            eof_status = EOFStatus.UNKNOWN_EOF.value
        else:
            notes.append("Strict decode, sequential frame count and native presentation duration agree")
            eof_status = EOFStatus.NORMAL_EOF.value

        if decoder_errors:
            notes.extend(decoder_errors)

        res = StreamProbeResult(
            decoded_frame_count=decoded_fc,
            declared_frame_count=effective_declared_fc,
            fps=effective_fps,
            width=width,
            height=height,
            last_pts_sec=round(last_pts_sec, 4),
            eof_status=eof_status,
            notes=notes,
            is_vfr=is_vfr,
            stream_duration_sec=round(stream_duration_sec, 4),
            container_duration_sec=round(container_dur, 4),
            stream_start_time_sec=round(ffprobe_info["stream_start_time_sec"], 4),
            selected_video_stream_index=ffprobe_info["selected_video_stream_index"],
            video_stream_count=ffprobe_info["video_stream_count"],
            timestamp_basis=timestamp_basis,
            pts_monotonic=native_pts_monotonic,
            dts_monotonic=ffprobe_info["dts_monotonic"],
            decoder_errors=decoder_errors,
            muxer_warnings=ffmpeg_res["muxer_warnings"],
            process_return_code=ffmpeg_res["returncode"],
            ffmpeg_command=ffmpeg_res["command"],
            ffmpeg_version=self.ffmpeg_version,
            ffmpeg_elapsed_sec=ffmpeg_res["elapsed_sec"],
            ffmpeg_timed_out=False,
            ffprobe_packet_count=ffprobe_info["packet_count"],
            ffprobe_error=probe_error,
            ffprobe_frame_count=native_frame_count,
            observed_pts_gap_count=observed_gap_count,
        )
        self._last_probe_result = res
        return res

    def probe_video_stream(
        self,
        video_path: Path,
        expected_frames: int,
        expected_fps: float,
        expected_duration: float
    ) -> tuple[int, int, float, int, int, float, str, list[str]]:
        """Full sequential stream decode, FFprobe/FFmpeg verification, and strict EOF determination."""
        res = self.probe_video_stream_detailed(
            video_path, expected_frames, expected_fps, expected_duration
        )
        return (
            res.decoded_frame_count,
            res.declared_frame_count,
            res.fps,
            res.width,
            res.height,
            round(res.last_pts_sec, 2),
            res.eof_status,
            res.notes,
        )

    def _resolve_human_review(
        self,
        vid: str,
        item: dict[str, Any],
        val_rev: dict[str, Any],
        actual_sha: str
    ) -> tuple[str, str, str, bool, list[str]]:
        """Resolve human review record enforcing single-source authority and alias conflict checks.

        Returns:
            Tuple of (content_decision, reviewer_name, review_timestamp, attest_full, rejection_reasons).
        """
        rejection_reasons: list[str] = []

        # Single source selection: use worksheet if available, otherwise manifest item
        rec = val_rev if val_rev else item
        review_hashes = {
            str(rec.get(key) or "").strip().lower()
            for key in ("video_sha256", "sha256", "sha256_actual", "sha256_expected")
        } - {""}
        if review_hashes and review_hashes != {actual_sha.lower()}:
            rejection_reasons.append("REVIEW_SHA256_MISMATCH")

        # Alias conflict check 1: Decision fields
        canon_dec = str(rec.get("content_decision", "")).strip().upper()
        alias_dec = str(rec.get("review_decision") or rec.get("decision") or "").strip().upper()
        if canon_dec and alias_dec and canon_dec != alias_dec:
            rejection_reasons.append("CONFLICTING_DECISION_FIELDS")

        raw_decision = canon_dec or alias_dec or str(rec.get("human_review_status", "")).strip().upper()
        if raw_decision == ContentDecision.VERIFIED_NEGATIVE.value and not (
            review_hashes and SHA256_RE.fullmatch(actual_sha.lower())
        ):
            rejection_reasons.append("REVIEW_SHA256_REQUIRED")
        if not raw_decision:
            raw_decision = ContentDecision.PENDING_HUMAN_REVIEW.value

        # Alias conflict check 2: Reviewer fields
        canon_rev = str(rec.get("reviewer_name", "")).strip()
        alias_rev = str(rec.get("reviewer") or rec.get("annotator") or "").strip()
        if canon_rev and alias_rev and canon_rev.lower() != alias_rev.lower():
            rejection_reasons.append("CONFLICTING_REVIEWER_FIELDS")
        reviewer = canon_rev or alias_rev

        # Alias conflict check 3: Timestamp fields
        canon_ts = str(rec.get("review_timestamp", "")).strip()
        alias_ts = str(rec.get("timestamp") or rec.get("reviewed_at") or "").strip()
        if canon_ts and alias_ts and canon_ts != alias_ts:
            rejection_reasons.append("CONFLICTING_TIMESTAMP_FIELDS")
        rev_ts = canon_ts or alias_ts

        # Alias conflict check 4: Full view attestation
        canon_att = str(rec.get("attest_full_video_viewed", "")).strip().upper()
        alias_att = str(rec.get("full_view_attested") or rec.get("attest_full_view") or "").strip().upper()
        if canon_att and alias_att and canon_att != alias_att:
            rejection_reasons.append("CONFLICTING_ATTESTATION_FIELDS")
        raw_att = canon_att or alias_att
        attest_full = (raw_att == "TRUE")

        if rejection_reasons:
            raw_decision = ContentDecision.PENDING_HUMAN_REVIEW.value

        return raw_decision, reviewer, rev_ts, attest_full, rejection_reasons

    def audit_all(self, probe_decode: bool = True) -> tuple[list[VideoIntegrityRecord], dict[str, Any]]:
        """Run full audit over all negative videos declared in manifest."""
        if not self.manifest_path.exists():
            raise FileNotFoundError(f"Manifest not found: {self.manifest_path}")

        with open(self.manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        declared_videos = manifest.get("videos", [])
        LOG.info("Auditing %d negative videos from manifest...", len(declared_videos))

        records: list[VideoIntegrityRecord] = []
        seen_shas: dict[str, str] = {}

        total_declared_sec = 0.0
        total_decoded_sec = 0.0
        verified_tech_sec = 0.0
        human_verified_sec = 0.0

        # Separate FAR exposures across splits
        val_far_eligible_sec = 0.0
        test_far_eligible_sec = 0.0
        train_contaminated_sec = 0.0
        unresolved_held_out_sec = 0.0

        for item in declared_videos:
            vid = item.get("video_id", "").strip()
            fname = item.get("filename", f"{vid}.mp4").strip()
            rel_path = item.get("relative_path", "")
            expected_sha = item.get("sha256", "").strip().lower()
            item_decl_dur = float(item.get("duration_seconds", 0.0) or 0.0)
            item_decl_fc = int(item.get("reported_frame_count", 0) or 0)
            item_decl_fps = float(item.get("fps", 0.0) or 0.0)

            # Resolve physical file path
            candidate_paths = [d / fname for d in self.video_dirs]
            if rel_path:
                candidate_paths.append(ROOT / rel_path)
            actual_path = next((p for p in candidate_paths if p.exists()), None)
            file_exists = actual_path is not None

            file_size = actual_path.stat().st_size if file_exists else 0
            actual_sha = sha256_file(actual_path) if file_exists else ""
            sha_match = (actual_sha == expected_sha) if (file_exists and expected_sha) else False

            # Check duplicate SHA-256
            is_duplicate_sha = False
            duplicate_note = ""
            if actual_sha and actual_sha != "FILE_NOT_FOUND":
                if actual_sha in seen_shas:
                    is_duplicate_sha = True
                    duplicate_note = f"DUPLICATE_SHA256_OF_{seen_shas[actual_sha]}"
                else:
                    seen_shas[actual_sha] = vid

            # Stream probing & EOF determination
            is_vfr = False
            stream_dur = 0.0
            container_dur = 0.0
            stream_start = 0.0
            selected_stream_idx = 0
            stream_count = 0
            ts_basis = "unknown"
            pts_mono = None
            dts_mono = True
            dec_errs_str = ""
            proc_rc = None
            ff_cmd = ""
            ff_ver = self.ffmpeg_version
            ff_elapsed = 0.0
            ff_timed_out = False
            ffprobe_error = ""
            native_frame_count = 0
            observed_gap_count = 0

            if file_exists and probe_decode:
                self._last_probe_result = None
                (
                    dec_fc, decl_fc, fps, w, h, last_pts, eof_status, probe_notes
                ) = self.probe_video_stream(
                    actual_path, item_decl_fc, item_decl_fps, item_decl_dur
                )
                probe_detail = self._last_probe_result
                if probe_detail is not None and probe_detail.eof_status == eof_status:
                    is_vfr = probe_detail.is_vfr
                    stream_dur = probe_detail.stream_duration_sec
                    container_dur = probe_detail.container_duration_sec
                    stream_start = probe_detail.stream_start_time_sec
                    selected_stream_idx = probe_detail.selected_video_stream_index
                    stream_count = probe_detail.video_stream_count
                    ts_basis = probe_detail.timestamp_basis
                    pts_mono = probe_detail.pts_monotonic
                    dts_mono = probe_detail.dts_monotonic
                    dec_errs_str = "; ".join(probe_detail.decoder_errors or [])
                    proc_rc = probe_detail.process_return_code
                    ff_cmd = probe_detail.ffmpeg_command
                    ff_ver = probe_detail.ffmpeg_version
                    ff_elapsed = probe_detail.ffmpeg_elapsed_sec
                    ff_timed_out = probe_detail.ffmpeg_timed_out
                    ffprobe_error = probe_detail.ffprobe_error
                    native_frame_count = probe_detail.ffprobe_frame_count
                    observed_gap_count = probe_detail.observed_pts_gap_count
                tech_notes: list[str] = list(probe_notes)
                if eof_status == EOFStatus.NORMAL_EOF.value:
                    tech_verdict = TechnicalVerdict.PASS.value
                elif eof_status == EOFStatus.UNKNOWN_EOF.value:
                    tech_verdict = TechnicalVerdict.NOT_VERIFIED.value
                else:
                    tech_verdict = TechnicalVerdict.FAIL.value
            elif file_exists and not probe_decode:
                # Bug 3: Safe --no-probe mode: strictly requires trusted audit receipt
                decl_fc = item_decl_fc
                fps = item_decl_fps if item_decl_fps > 0 else 25.0
                w = int(item.get("width", 0) or 0)
                h = int(item.get("height", 0) or 0)

                trusted = self.trusted_receipts.get(vid)
                if (
                    trusted
                    and trusted.get("sha256_actual") == actual_sha
                    and trusted.get("technical_verdict") == TechnicalVerdict.PASS.value
                ):
                    tech_verdict = TechnicalVerdict.PASS.value
                    eof_status = trusted["eof_status"]
                    dec_fc = trusted["decoded_frame_count"]
                    last_pts = float(trusted["last_frame_timestamp_sec"])
                    stream_dur = float(trusted["stream_duration_sec"])
                    ts_basis = trusted["timestamp_basis"]
                    pts_mono = trusted["pts_monotonic"]
                    native_frame_count = trusted["ffprobe_frame_count"]
                    proc_rc = trusted["process_return_code"]
                    ff_cmd = trusted.get("ffmpeg_command", "")
                    ff_ver = trusted.get("ffmpeg_version", "")
                    tech_notes = ["Loaded verified audit from trusted receipt"]
                else:
                    tech_verdict = TechnicalVerdict.NOT_VERIFIED.value
                    eof_status = EOFStatus.UNKNOWN_EOF.value
                    dec_fc = decl_fc
                    last_pts = 0.0
                    tech_notes = ["NO_PROBE_WITHOUT_TRUSTED_RECEIPT: Technical integrity unverified"]
            else:
                decl_fc = item_decl_fc
                dec_fc = 0
                fps = item_decl_fps if item_decl_fps > 0 else 25.0
                w = 0
                h = 0
                last_pts = 0.0
                eof_status = EOFStatus.DECODE_ERROR.value
                tech_verdict = TechnicalVerdict.FAIL.value
                tech_notes = ["File missing on disk"]

            frame_diff = decl_fc - dec_fc
            frame_diff_pct = (frame_diff / decl_fc) * 100.0 if decl_fc > 0 else 0.0
            declared_dur = item_decl_dur if item_decl_dur > 0 else (decl_fc / fps if fps > 0 else 0.0)
            decoded_dur = stream_dur if stream_dur > 0.0 else ((dec_fc / fps) if fps > 0 else 0.0)

            if not file_exists:
                tech_verdict = TechnicalVerdict.FAIL.value
                tech_notes.append("File missing on disk")
            if file_exists and not sha_match:
                tech_verdict = TechnicalVerdict.FAIL.value
                tech_notes.append("SHA256 checksum mismatch against manifest")
            if eof_status != EOFStatus.NORMAL_EOF.value:
                tech_verdict = TechnicalVerdict.FAIL.value if tech_verdict != TechnicalVerdict.NOT_VERIFIED.value else tech_verdict
                tech_notes.append(f"Non-normal EOF status: {eof_status}")

            external_status = ""
            external_exit_code = None
            external = self.external_decode.get(fname.casefold())
            if external:
                external_sha, reported_status, reported_exit = external
                if external_sha != actual_sha:
                    external_status = "SHA256_MISMATCH"
                    tech_notes.append("External decode observation has a different file SHA-256")
                else:
                    external_status, external_exit_code = reported_status, reported_exit
                    if external_status == "DECODE_ERROR" and tech_verdict == TechnicalVerdict.PASS.value:
                        tech_verdict = TechnicalVerdict.NOT_VERIFIED.value
                        tech_notes.append("External decode error conflicts with current EOF evidence")

            # Bug 5: Resolve human review with conflict prevention
            val_rev = self.val_human_reviews.get(vid, {})
            (
                content_dec, reviewer, rev_ts, attest_full, review_conflicts
            ) = self._resolve_human_review(vid, item, val_rev, actual_sha)

            # Split membership
            splits = sorted(list(self.split_membership.get(vid, [])))
            if "train" in splits:
                split_cat = "TRAIN"
            elif "val" in splits:
                split_cat = "VAL"
            elif "test" in splits:
                split_cat = "TEST"
            else:
                split_cat = "HELD_OUT"

            # Strict FAR Eligibility Evaluation
            ineligibility_reasons: list[str] = []
            if not file_exists:
                ineligibility_reasons.append("FILE_MISSING")
            if not sha_match:
                ineligibility_reasons.append("SHA256_MISMATCH")
            if is_duplicate_sha:
                ineligibility_reasons.append(duplicate_note)
            if tech_verdict != TechnicalVerdict.PASS.value:
                ineligibility_reasons.append(f"TECHNICAL_FAILURE_{tech_verdict}_{eof_status}")
            if review_conflicts:
                ineligibility_reasons.extend(review_conflicts)
            if content_dec == ContentDecision.PENDING_HUMAN_REVIEW.value or not content_dec:
                ineligibility_reasons.append("PENDING_HUMAN_CONTENT_REVIEW")
            elif content_dec in (ContentDecision.FIRE_PRESENT.value, ContentDecision.SMOKE_PRESENT.value):
                ineligibility_reasons.append(f"HAZARD_PRESENT_{content_dec}")
            elif content_dec != ContentDecision.VERIFIED_NEGATIVE.value:
                ineligibility_reasons.append(f"UNVERIFIED_CONTENT_{content_dec}")

            if content_dec == ContentDecision.VERIFIED_NEGATIVE.value:
                if reviewer.lower() in DISALLOWED_REVIEWERS:
                    ineligibility_reasons.append(f"INVALID_REVIEWER_{reviewer or 'EMPTY'}")
                if not parse_iso_timestamp(rev_ts):
                    ineligibility_reasons.append("INVALID_REVIEW_TIMESTAMP")
                if not attest_full:
                    ineligibility_reasons.append("FULL_VIEW_NOT_ATTESTED")

            if split_cat == "TRAIN":
                ineligibility_reasons.append("TRAIN_SPLIT_LEAKAGE_RISK")

            ineligibility_reasons.append("SIGNED_REVIEW_INTERVALS_AND_COVERAGE_NOT_BOUND")
            eligible_for_far = False

            # Aggregate exposure metrics
            total_declared_sec += declared_dur
            total_decoded_sec += decoded_dur

            if tech_verdict == TechnicalVerdict.PASS.value:
                verified_tech_sec += decoded_dur

            if content_dec == ContentDecision.VERIFIED_NEGATIVE.value and "PENDING_HUMAN_CONTENT_REVIEW" not in ineligibility_reasons:
                human_verified_sec += decoded_dur

            # Bug 4: Separate FAR split scopes
            if split_cat == "VAL" and eligible_for_far:
                val_far_eligible_sec += decoded_dur
            elif split_cat == "TEST" and eligible_for_far:
                test_far_eligible_sec += decoded_dur
            elif split_cat == "TRAIN":
                train_contaminated_sec += decoded_dur
            else:
                unresolved_held_out_sec += decoded_dur

            records.append(VideoIntegrityRecord(
                video_id=vid,
                filename=fname,
                relative_path=str(rel_path) if rel_path else f"datasets/negative_videos/{fname}",
                file_path=str(actual_path) if actual_path else "NOT_FOUND",
                file_exists=file_exists,
                file_size_bytes=file_size,
                sha256_actual=actual_sha,
                sha256_manifest=expected_sha,
                sha256_match=sha_match,
                fps=round(fps, 2),
                width=w,
                height=h,
                declared_frame_count=decl_fc,
                decoded_frame_count=dec_fc,
                frame_count_diff=frame_diff,
                frame_count_diff_percent=round(frame_diff_pct, 2),
                declared_duration_sec=round(declared_dur, 2),
                decoded_duration_sec=round(decoded_dur, 2),
                last_frame_timestamp_sec=round(last_pts, 2),
                eof_status=eof_status,
                technical_verdict=tech_verdict,
                technical_notes="; ".join(tech_notes) if tech_notes else "OK",
                content_decision=content_dec,
                reviewer_name=reviewer,
                review_timestamp=rev_ts,
                attest_full_video_viewed=attest_full,
                split_membership=split_cat,
                eligible_for_far=eligible_for_far,
                ineligibility_reasons="; ".join(ineligibility_reasons) if ineligibility_reasons else "NONE",
                is_vfr=is_vfr,
                stream_duration_sec=round(stream_dur, 4),
                decoder_errors=dec_errs_str,
                process_return_code=proc_rc,
                is_duplicate_sha=is_duplicate_sha,
                container_duration_sec=round(container_dur, 4),
                stream_start_time_sec=round(stream_start, 4),
                selected_video_stream_index=selected_stream_idx,
                video_stream_count=stream_count,
                timestamp_basis=ts_basis,
                pts_monotonic=pts_mono,
                dts_monotonic=dts_mono,
                ffmpeg_command=ff_cmd,
                ffmpeg_version=ff_ver,
                ffmpeg_elapsed_sec=ff_elapsed,
                ffmpeg_timed_out=ff_timed_out,
                ffprobe_error=ffprobe_error,
                ffprobe_frame_count=native_frame_count,
                observed_pts_gap_count=observed_gap_count,
                external_decode_status=external_status,
                external_decode_exit_code=external_exit_code,
            ))

        remaining_to_5h_sec = max(0.0, self.target_exposure_sec - val_far_eligible_sec)

        # Build comprehensive reconciliation summary
        reconciliation = {
            "target_exposure_standard": {
                "specification_source": "DeCuong_NCKH_PhatHienChay_Camera.docx (MT1 & MT3)",
                "required_minimum_hours": self.target_hours,
                "required_minimum_seconds": self.target_exposure_sec,
            },
            "duration_indices": {
                "declared_duration_sec": round(total_declared_sec, 2),
                "decoded_duration_sec": round(total_decoded_sec, 2),
                "verified_technical_duration_sec": round(verified_tech_sec, 2),
                "human_verified_negative_duration_sec": round(human_verified_sec, 2),
                "val_far_eligible_duration_sec": round(val_far_eligible_sec, 2),
                "test_far_eligible_duration_sec": round(test_far_eligible_sec, 2),
                "train_contaminated_duration_sec": round(train_contaminated_sec, 2),
                "unresolved_held_out_duration_sec": round(unresolved_held_out_sec, 2),
                "far_eligible_duration_sec": round(val_far_eligible_sec, 2),
                "remaining_duration_to_5h_sec": round(remaining_to_5h_sec, 2),
            },
            "duration_indices_hours": {
                "declared_duration_hours": round(total_declared_sec / 3600.0, 4),
                "decoded_duration_hours": round(total_decoded_sec / 3600.0, 4),
                "verified_technical_duration_hours": round(verified_tech_sec / 3600.0, 4),
                "human_verified_negative_duration_hours": round(human_verified_sec / 3600.0, 4),
                "val_far_eligible_duration_hours": round(val_far_eligible_sec / 3600.0, 4),
                "test_far_eligible_duration_hours": round(test_far_eligible_sec / 3600.0, 4),
                "train_contaminated_duration_hours": round(train_contaminated_sec / 3600.0, 4),
                "unresolved_held_out_duration_hours": round(unresolved_held_out_sec / 3600.0, 4),
                "far_eligible_duration_hours": round(val_far_eligible_sec / 3600.0, 4),
                "remaining_duration_to_5h_hours": round(remaining_to_5h_sec / 3600.0, 4),
            },
            "audit_statistics": {
                "total_negative_videos_manifest": len(declared_videos),
                "files_existing_on_disk": sum(1 for r in records if r.file_exists),
                "sha256_verified_matches": sum(1 for r in records if r.sha256_match),
                "duplicate_sha256_count": sum(1 for r in records if r.is_duplicate_sha),
                "technical_pass_count": sum(1 for r in records if r.technical_verdict == TechnicalVerdict.PASS.value),
                "technical_fail_count": sum(1 for r in records if r.technical_verdict == TechnicalVerdict.FAIL.value),
                "technical_not_verified_count": sum(1 for r in records if r.technical_verdict == TechnicalVerdict.NOT_VERIFIED.value),
                "eof_classification_breakdown": {
                    "NORMAL_EOF": sum(1 for r in records if r.eof_status == EOFStatus.NORMAL_EOF.value),
                    "TRUNCATED_STREAM": sum(1 for r in records if r.eof_status == EOFStatus.TRUNCATED_STREAM.value),
                    "DECODE_ERROR": sum(1 for r in records if r.eof_status == EOFStatus.DECODE_ERROR.value),
                    "UNKNOWN_EOF": sum(1 for r in records if r.eof_status == EOFStatus.UNKNOWN_EOF.value),
                    "TIMEOUT": sum(1 for r in records if r.eof_status == EOFStatus.TIMEOUT.value),
                },
                "environment_provenance": {
                    "python_version": sys.version.split()[0],
                    "opencv_version": getattr(cv2, "__version__", "unknown"),
                    "ffmpeg_version": self.ffmpeg_version or "unavailable",
                    "ffmpeg_timeout_sec": self.ffmpeg_timeout_sec,
                    "audit_timestamp_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                },
                "content_verification_breakdown": {
                    "VERIFIED_NEGATIVE": sum(1 for r in records if r.content_decision == ContentDecision.VERIFIED_NEGATIVE.value),
                    "PENDING_HUMAN_REVIEW": sum(1 for r in records if r.content_decision == ContentDecision.PENDING_HUMAN_REVIEW.value),
                    "HAZARD_FLAGGED": sum(1 for r in records if r.content_decision in (ContentDecision.FIRE_PRESENT.value, ContentDecision.SMOKE_PRESENT.value)),
                },
                "split_membership_breakdown": {
                    "TRAIN_CONTAMINATED": sum(1 for r in records if r.split_membership == "TRAIN"),
                    "VAL_SPLIT": sum(1 for r in records if r.split_membership == "VAL"),
                    "TEST_SPLIT": sum(1 for r in records if r.split_membership == "TEST"),
                    "CLEAN_HELD_OUT": sum(1 for r in records if r.split_membership == "HELD_OUT"),
                },
                "val_far_eligible_videos_count": sum(1 for r in records if r.split_membership == "VAL" and r.eligible_for_far),
                "test_far_eligible_videos_count": sum(1 for r in records if r.split_membership == "TEST" and r.eligible_for_far),
                "far_eligible_videos_count": sum(1 for r in records if r.split_membership == "VAL" and r.eligible_for_far),
            },
            "gate_evaluation": {
                "status": "PASSED" if val_far_eligible_sec >= self.target_exposure_sec else "BLOCKED",
                "verdict_reason": (
                    f"Validation FAR exposure requirement is {self.target_hours:.1f}h (18,000s). "
                    f"Current valid Validation FAR exposure is {val_far_eligible_sec / 3600.0:.4f}h ({val_far_eligible_sec:.1f}s), "
                    f"leaving a deficit of {remaining_to_5h_sec / 3600.0:.4f}h ({remaining_to_5h_sec:.1f}s). "
                    "Independent Test videos (2.10h) are strictly held-out and cannot be merged into Validation."
                ),
            },
            "excluded_videos": [
                {
                    "video_id": r.video_id,
                    "filename": r.filename,
                    "technical_verdict": r.technical_verdict,
                    "eof_status": r.eof_status,
                    "split_membership": r.split_membership,
                    "reasons": r.ineligibility_reasons
                }
                for r in records if not r.eligible_for_far
            ]
        }

        # Export CSV Manifest
        csv_path = self.output_dir / "negative_video_integrity_manifest.csv"
        fieldnames = list(asdict(records[0]).keys()) if records else []
        atomic_write_csv(csv_path, [asdict(r) for r in records], fieldnames)

        # Export JSON Manifest
        json_manifest_path = self.output_dir / "negative_video_integrity_manifest.json"
        if self.external_decode_sha256:
            reconciliation["external_decode"] = {
                "csv_sha256": self.external_decode_sha256,
                "rows": len(self.external_decode),
                "manifest_matches": sum(r.external_decode_exit_code is not None for r in records),
                "sha_mismatches": sum(r.external_decode_status == "SHA256_MISMATCH" for r in records),
                "outside_manifest": len(self.external_decode.keys() - {r.filename.casefold() for r in records}),
            }
        atomic_write_json(json_manifest_path, {
            "schema_version": AUDIT_SCHEMA_VERSION,
            "external_decode": reconciliation.get("external_decode"),
            "videos": [asdict(r) for r in records],
        })

        # Export FAR Exposure Reconciliation JSON
        reconciliation_path = self.output_dir / "far_exposure_reconciliation.json"
        atomic_write_json(reconciliation_path, reconciliation)

        # Export Technical Audit Report Markdown
        md_report_path = self.output_dir / "negative_video_technical_audit_report.md"
        self._write_markdown_report(md_report_path, reconciliation, records)

        LOG.info(
            "Audit complete. Declared: %.2fh, Decoded: %.2fh, Tech Valid: %.2fh, Val FAR: %.2fh, Shortfall to 5h: %.2fh",
            total_declared_sec / 3600.0, total_decoded_sec / 3600.0,
            verified_tech_sec / 3600.0, val_far_eligible_sec / 3600.0,
            remaining_to_5h_sec / 3600.0
        )
        return records, reconciliation

    def _write_markdown_report(
        self,
        path: Path,
        summary: dict[str, Any],
        records: list[VideoIntegrityRecord]
    ) -> None:
        """Write human-readable technical audit report."""
        dur = summary["duration_indices"]
        dur_h = summary["duration_indices_hours"]
        stats = summary["audit_statistics"]
        eof_stat = stats["eof_classification_breakdown"]
        gate = summary["gate_evaluation"]

        lines = [
            "# BÁO CÁO KIỂM ĐỊNH KỸ THUẬT VÀ TÍNH TOÀN VẸN VIDEO ÂM TÍNH (TUẦN 6)",
            "",
            r"> **Tiêu chuẩn nghiên cứu:** Đề cương NCKH mục tiêu MT1 & MT3 ($\ge 5$ giờ video âm tính cảnh nhiễu).  ",
            f"> **Thời điểm kiểm định:** `{datetime.datetime.now(datetime.timezone.utc).isoformat()}`  ",
            f"> **Trạng thái cổng FAR Exposure:** **`{gate['status']}`**  ",
            f"> **Thời lượng phơi nhiễm Validation FAR hợp lệ:** **`{dur_h['val_far_eligible_duration_hours']} giờ`** / Yêu cầu **`{summary['target_exposure_standard']['required_minimum_hours']} giờ`**  ",
            "",
            "---",
            "",
            "## 1. BẢNG ĐỐI CHIẾU PHÂN PHỐI THỜI LƯỢNG THEO PHÂN CHIA TẬP DỮ LIỆU",
            "",
            "| Phân tầng phơi nhiễm | Thời lượng (giây) | Thời lượng (giờ) | Trạng thái bảo vệ khoa học |",
            "| :--- | :---: | :---: | :--- |",
            f"| `val_far_eligible_duration_sec` | **{dur['val_far_eligible_duration_sec']:.2f} s** | **{dur_h['val_far_eligible_duration_hours']:.4f} h** | Phơi nhiễm hợp lệ chọn Operating Point trên tập Validation. |",
            f"| `test_far_eligible_duration_sec` | **{dur['test_far_eligible_duration_sec']:.2f} s** | **{dur_h['test_far_eligible_duration_hours']:.4f} h** | **Tập Test độc lập (Held-Out)**, giữ nguyên vẹn cho nghiệm thu cuối cùng. |",
            f"| `train_contaminated_duration_sec` | **{dur['train_contaminated_duration_sec']:.2f} s** | **{dur_h['train_contaminated_duration_hours']:.4f} h** | **Bị loại trừ (37 videos)** do khung hình đã dùng trong tập train `vn_dataset`. |",
            f"| `unresolved_held_out_duration_sec` | **{dur['unresolved_held_out_duration_sec']:.2f} s** | **{dur_h['unresolved_held_out_duration_hours']:.4f} h** | Video chưa gắn phân chia, cấm gộp tự do vào Validation/Test. |",
            f"| `remaining_duration_to_5h_sec` | **{dur['remaining_duration_to_5h_sec']:.2f} s** | **{dur_h['remaining_duration_to_5h_hours']:.4f} h** | **Thâm hụt tới mốc 5.0h trên tập Validation.** |",
            "",
            "---",
            "",
            "## 2. KẾT QUẢ XÁC ĐỊNH EOF VÀ GIẢI MÃ TUẦN TỰ (SEQUENTIAL EOF DETERMINATION)",
            "",
            "Hệ thống kiểm định giải mã tuần tự 100% khung hình và phối hợp đa chiều:",
            "- **Sequential Frame Walk:** Giải mã liên tục từng khung hình từ frame 0 đến frame cuối, ghi nhận PTS và phát hiện điểm gián đoạn.",
            "- **Mid-Stream Corruption Probe:** Phát hiện lỗi hỏng giữa luồng ngay cả khi frame cuối cùng vẫn seek được.",
            r"- **Strict Padding Proof:** Chỉ chấp nhận chênh lệch timescale ($\le 2$ frames) khi có bằng chứng PTS đạt tới thời lượng stream.",
            "",
            "### Phân loại trạng thái EOF:",
            f"- **`NORMAL_EOF` (Đạt chuẩn):** **{eof_stat['NORMAL_EOF']}** video.",
            f"- **`TRUNCATED_STREAM` (Đứt luồng):** **{eof_stat['TRUNCATED_STREAM']}** video.",
            f"- **`DECODE_ERROR` (Lỗi giải mã/Hỏng giữa luồng):** **{eof_stat['DECODE_ERROR']}** video.",
            f"- **`UNKNOWN_EOF` (Không xác định):** **{eof_stat['UNKNOWN_EOF']}** video.",
            f"- **`TIMEOUT` (Quá hạn giải mã):** **{eof_stat.get('TIMEOUT', 0)}** video.",
            "",
            "---",
            "",
            "## 3. DANH SÁCH VIDEO BỊ LOẠI TRỪ KHỎI PHƠI NHIỄM FAR VÀ NGUYÊN NHÂN",
            "",
            "| Video ID | Tên file | Lớp phân chia | Trạng thái EOF | Kết luận Kỹ thuật | Lý do loại trừ khỏi FAR |",
            "| :--- | :--- | :---: | :---: | :---: | :--- |",
        ]

        for ex in summary["excluded_videos"][:25]:
            lines.append(
                f"| **{ex['video_id']}** | `{ex['filename']}` | `{ex['split_membership']}` | `{ex['eof_status']}` | `{ex['technical_verdict']}` | `{ex['reasons']}` |"
            )

        if len(summary["excluded_videos"]) > 25:
            lines.append(f"| ... | *(và {len(summary['excluded_videos']) - 25} video khác bị loại trừ do đang chờ xác minh hoặc rò rỉ Train)* | | | | |")

        lines.extend([
            "",
            "---",
            "",
            "## 4. KẾT LUẬN & TRẠNG THÁI CỔNG NGHIỆM THU",
            "",
            f"1. **Cổng FAR Exposure hiện tại:** **`{gate['status']}`**.",
            f"2. **Nguyên nhân chính:**",
            f"   - {gate['verdict_reason']}",
            f"   - Số video trùng lặp SHA256 bị phát hiện và loại trừ: **{stats['duplicate_sha256_count']}**.",
            "3. **Hành động bắt buộc:**",
            "   - Thực hiện quy trình review nội dung cho 13 video Validation âm tính.",
            "   - Giữ nguyên 13 video Test âm tính (2.10h) độc lập cho nghiệm thu Tuần 8, không di chuyển sang Validation."
        ])

        path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    run_id = datetime.datetime.now(datetime.timezone.utc).strftime("run_%Y%m%dT%H%M%SZ")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/negative_videos_manifest.json")
    parser.add_argument("--split-manifest", type=Path, default=ROOT / "datasets/vn_dataset/split_manifest.csv")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "runs/audits/week6_runs" / run_id,
        help="Directory for generated audit outputs (defaults to timestamped folder to avoid overwriting canonical artifacts)",
    )
    parser.add_argument("--val-review-manifest", type=Path, default=ROOT / "runs/audits/week6/validation_negative_review_manifest.csv")
    parser.add_argument("--target-hours", type=float, default=5.0)
    parser.add_argument("--ffmpeg-timeout", type=float, default=DEFAULT_FFMPEG_TIMEOUT_SEC, help="Timeout (seconds) for ffmpeg/ffprobe subprocesses")
    parser.add_argument("--no-probe", action="store_true", help="Skip stream decode probe")
    parser.add_argument("--trusted-receipt", type=Path, default=None, help="Path to trusted audit receipt for --no-probe")
    parser.add_argument("--external-decode-csv", type=Path, help="Compare reported per-file CMD outcomes by filename and SHA-256")
    args = parser.parse_args()

    video_dirs = [
        ROOT / "datasets/negative_videos",
        ROOT / "datasets/test_videos/neg",
        ROOT / "negative_videos"
    ]

    try:
        if args.output_dir.exists() and (
            not args.output_dir.is_dir() or any(args.output_dir.iterdir())
        ):
            raise ValueError("Choose a new or empty audit output directory")
        auditor = NegativeVideoTechnicalAuditor(
            manifest_path=args.manifest,
            split_manifest_path=args.split_manifest,
            video_dirs=video_dirs,
            output_dir=args.output_dir,
            val_review_manifest_path=args.val_review_manifest,
            target_hours=args.target_hours,
            trusted_receipt_path=args.trusted_receipt,
            ffmpeg_timeout_sec=args.ffmpeg_timeout,
            external_decode_csv=args.external_decode_csv,
        )
        auditor.audit_all(probe_decode=not args.no_probe)
        return 0
    except Exception as err:
        LOG.error("Negative video technical audit failed: %s", err, exc_info=True)
        return 1


if __name__ == "__main__":
    exit(main())
