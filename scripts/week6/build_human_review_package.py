"""Create a local P0 handoff from pinned technical evidence and a read-only Draft snapshot."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import tempfile
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

if __package__:
    from .collect_local_closure_evidence import (
        NEGATIVE, PAIRS, RECOVERY, ROOT, decode_inventory_fields, now, sha, snapshot_drafts, write_csv, write_json,
    )
else:
    from collect_local_closure_evidence import (
        NEGATIVE, PAIRS, RECOVERY, ROOT, decode_inventory_fields, now, sha, snapshot_drafts, write_csv, write_json,
    )


POS_WORKSHEET = ROOT / "reports/audits/week6/blocker_closure_evidence_20261203/positive_events_coordinator.csv"
NEG_WORKSHEET = POS_WORKSHEET.with_name("negative_videos_coordinator.csv")
GATE_SNAPSHOT_SHA256 = "8d65ed34b24e315ca0bd7665b76c683b5afb3c6f9d9d69febd2571dcf2ecb2de"
FOCUS = {
    "VN_NEG_03": "Đối chiếu Draft r3. Xem toàn video và đánh dấu các đoạn không chắc chắn.",
    "VN_NEG_42": "Đối chiếu duration stream với probe. Kiểm tra provenance của Draft trên SHA đã pin.",
    "VN_NEG_43": "Xem toàn video để phân biệt bụi và khói. Chưa có interval đáng chú ý được xác nhận.",
    "VN_NEG_44": "Notes lịch sử ghi 144–150 s. Draft có CONTAINS_FIRE nhưng events rỗng. Cần đối chiếu trên đúng nguồn.",
    "VN_NEG_45": "Notes lịch sử ghi 36–39 s. Draft có CONTAINS_SMOKE nhưng events rỗng. Cần đối chiếu trên đúng nguồn.",
    "VN_NEG_46": "Cần hai lượt độc lập. Draft của một slot chưa chứng minh đủ hai reviewer.",
    "VN_NEG_47": "Giữ UNCERTAIN tới khi có quyết định có thẩm quyền. Xem toàn video trước khi đánh dấu đoạn tranh chấp.",
    "VN_NEG_48": "Giữ DECODE_ERROR/FAIL_TRUNCATED_STREAM. Cần disposition của chủ dự án trước khi tiếp tục review.",
    "VN_NEG_49": "Xem toàn video để phân biệt sương và khói. Giữ trạng thái chưa xác minh.",
    "VN_NEG_50": "Đối chiếu Draft r5, nguồn và full-view evidence trước khi review độc lập.",
    "VN_NEG_51": "Đối chiếu Draft mới đọc lại với source và audit hash.",
    "VN_NEG_52": "Đối chiếu Draft mới đọc lại với source và audit hash.",
    "VN_NEG_53": "Cần hai lượt độc lập. Draft của một slot chưa chứng minh đủ hai reviewer.",
}
REVIEW_FIELDS = (
    "source_sha256_reviewed", "identity", "reviewed_at_utc", "full_view_attestation", "independence_attestation",
    "decision", "intervals_with_native_pts", "frames_or_evidence", "notes", "signature_reference",
)


def csv_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def md(path: Path, content: str) -> None:
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content.rstrip() + "\n")


def relative(target: Path, base: Path) -> str:
    return Path(os.path.relpath(target, base)).as_posix()


def source_digest(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def index_media(rows: list[dict]) -> dict:
    media = {row["video_id"]: row for row in rows}
    expected = NEGATIVE | PAIRS.keys() | {value[0] for value in PAIRS.values()}
    if len(rows) != len(media) or set(media) != expected:
        raise ValueError("Previous inventory does not match the exact cohort or contains duplicate IDs")
    hashes = [row.get("sha256") for row in rows]
    if not all(source_digest(digest) for digest in hashes) or len(set(hashes)) != len(hashes):
        raise ValueError("Invalid, missing or duplicate media SHA")
    return media


def verify_media_sources(repo: Path, media: dict) -> dict:
    verified = {}
    for vid, item in media.items():
        path = (repo / item["relative_path"]).resolve()
        if not path.is_relative_to(repo) or not path.is_file() or sha(path) != item["sha256"]:
            raise ValueError(f"Missing source or changed SHA for {vid}")
        verified[path] = item["sha256"]
    return verified


def validate_drafts(current: dict, previous: dict, media: dict) -> dict:
    if current.get("status") != "READ_ONLY_SNAPSHOT" or current.get("total_changes") != 0:
        raise ValueError("Live Draft evidence requires a consistent read-only snapshot")
    drafts = {}
    seen = set()
    expected = NEGATIVE | PAIRS.keys()
    for row in current["records"]:
        vid, slot = row["video_id"], row["slot"]
        key = (vid, slot)
        if vid not in expected or slot not in {"annotator_01", "annotator_02"} or key in seen:
            raise ValueError(f"Unexpected or duplicate authoritative review head: {key}")
        seen.add(key)
        digest = row.get("source_sha256")
        if not source_digest(digest) or digest != media[vid]["sha256"]:
            raise ValueError(f"Missing, invalid or conflicting Draft source SHA for {vid}")
        if row["status"] != "DRAFT" or row["submitted_at"] or (row["revision"] > 0 and not row["matches_save_audit"]):
            raise ValueError(f"Unexpected review lifecycle or missing Save Draft hash for {vid}")
        if slot == "annotator_01":
            drafts[vid] = row
    if set(drafts) != expected:
        raise ValueError("Missing authoritative annotator_01 Draft for the exact video cohort")
    matching_snapshot = dict(current, records=[
        {key: value for key, value in row.items() if key not in {"events", "uncertain_intervals", "evidence_ref"}}
        for row in current["records"]
    ])
    if matching_snapshot != previous:
        raise ValueError("Draft snapshot changed since the previous receipt; reconcile revisions before using the package")
    return drafts


def read_gate_snapshot(path: Path) -> dict:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != GATE_SNAPSHOT_SHA256:
        raise ValueError("Unrecognized Gate snapshot hash")
    gate = json.loads(raw)
    if gate["validation_gate_status"] != "BLOCKED" or gate["phase_3_eligible"] is not False:
        raise ValueError("Check the Gate snapshot before proceeding")
    return gate


def verify_package(folder: Path) -> None:
    manifest_path = folder / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    actual = {
        path.relative_to(folder).as_posix(): sha(path)
        for path in folder.rglob("*") if path.is_file() and path not in {manifest_path, folder / "SHA256SUMS"}
    }
    if manifest["files"] != actual:
        raise ValueError("Package manifest checksum mismatch")
    expected = dict(actual, **{"manifest.json": sha(manifest_path)})
    checksums = "".join(f"{digest}  {path}\n" for path, digest in sorted(expected.items()))
    if (folder / "SHA256SUMS").read_text(encoding="utf-8") != checksums:
        raise ValueError("Package checksum list mismatch")


def publish_no_replace(staging: Path, destination: Path) -> None:
    if os.name == "nt":
        staging.rename(destination)  # Windows rename rejects an existing destination.
        return
    if sys.platform != "linux":
        raise OSError("Atomic directory publish without replacement is unavailable")

    import ctypes

    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        raise OSError("Atomic directory publish requires renameat2")
    at_fdcwd, rename_noreplace = -100, 1
    if rename(at_fdcwd, os.fsencode(staging), at_fdcwd, os.fsencode(destination), rename_noreplace):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), str(destination))


@contextmanager
def staged_package(destination: Path):
    if os.path.lexists(destination):
        raise FileExistsError(destination)
    with tempfile.TemporaryDirectory(prefix=".review-staging-", dir=destination.parent) as temporary:
        staging = Path(temporary) / destination.name
        staging.mkdir()
        yield staging
        verify_package(staging)
        publish_no_replace(staging, destination)


class Evidence:
    def __init__(self, previous: Path):
        self.root = previous.resolve()
        self.index = {}
        for line in (self.root / "artifact_sha256.txt").read_text(encoding="utf-8").splitlines():
            digest, key = line.split("  ", 1)
            if key in self.index:
                raise ValueError(f"Duplicate manifest entry: {key}")
            self.index[key] = digest
        self.checked = {}

    def verify(self, path: Path) -> Path:
        resolved = path.resolve()
        key = resolved.relative_to(self.root).as_posix()
        if key not in self.checked:
            digest = sha(resolved)
            if self.index.get(key) != digest:
                raise ValueError(f"Evidence changed or absent from the previous manifest: {key}")
            self.checked[key] = digest
        return resolved

    def logs_for(self, item: dict) -> tuple[Path, dict, list[int]]:
        """Revalidate a strict record against its source, raw logs and inventory."""
        from src.video_audit_v2 import EVIDENCE_SCHEMA, inspect_timeline, resume_record

        if item.get("decode_evidence_schema") != EVIDENCE_SCHEMA or not item.get("decode_record_path"):
            raise ValueError(f"Strict EOF receipt required for {item['video_id']}; collect fresh evidence")
        record_path = self.verify(Path(item["decode_record_path"]))
        if record_path.name != "record.json":
            raise ValueError(f"Invalid decode receipt path for {item['video_id']}")
        folder = record_path.parent
        self.verify(folder / "record.sha256")
        submitted = json.loads(record_path.read_text(encoding="utf-8"))
        if submitted.get("evidence_schema") != EVIDENCE_SCHEMA:
            raise ValueError(f"Legacy decode receipt for {item['video_id']}; collect fresh evidence")
        for name in submitted["artifact_sha256"]:
            self.verify(folder / name)
        record = resume_record(folder, item, ROOT)
        if any(str(item.get(key, "")) != ("" if value is None else str(value))
               for key, value in decode_inventory_fields(record).items()):
            raise ValueError(f"Inventory disagrees with strict decode receipt for {item['video_id']}")
        pts = self.verify(folder / "timeline.stdout")
        ticks: list[int] = []
        if record["technical_eligible"]:
            inspect_timeline(pts, presentation_pts=ticks)
        return pts, record, ticks


def sheet_for_negative(item: dict, ticks: list[int], out: Path) -> tuple[list[dict], list[dict]]:
    """Sample verified sources by time and bind the displayed frame to the full-decode PTS ledger."""
    import cv2
    import numpy as np

    vid = item["video_id"]
    tb = Fraction(item["timebase"])
    duration = float(item["duration_seconds"])
    evenly_spaced = [round(duration * part, 3) for part in (0.10, 0.28, 0.50, 0.72, 0.90)]
    focus = {"VN_NEG_44": (144, 147, 150), "VN_NEG_45": (36, 37.5, 39)}.get(vid, ())
    points = dict.fromkeys(evenly_spaced + list(focus))
    index_by_tick = {tick: i for i, tick in enumerate(ticks)}
    frames, images, logs = [], [], []
    for seconds in points:
        import subprocess

        command = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "info", "-xerror", "-threads", "2",
                   "-ss", str(seconds), "-copyts", "-i", str((ROOT / item["relative_path"]).resolve()),
                   "-map", "0:v:0", "-an", "-vf", "scale=480:270:force_original_aspect_ratio=decrease,showinfo",
                   "-map_metadata", "-1", "-frames:v", "1", "-threads:v", "1", "-f", "image2pipe", "-c:v", "png", "-"]
        start = now()
        proc = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=45)
        detail = proc.stderr.decode("utf-8", errors="replace")
        tb_match = re.search(r"config in time_base:\s*(\d+/\d+)", detail)
        match = re.search(r"\bn:\s*0\s+pts:\s*(-?\d+)", detail)
        logs.append({"video_id": vid, "command": command, "cwd": str(ROOT), "start_utc": start, "end_utc": now(),
                     "exit_code": proc.returncode, "stdout_sha256": hashlib.sha256(proc.stdout).hexdigest(),
                     "stderr_sha256": hashlib.sha256(proc.stderr).hexdigest()})
        if proc.returncode != 0 or not match or not tb_match:
            raise ValueError(f"Sampling stopped: showinfo/decoder output unavailable for {vid} at {seconds}s")
        native = int(match[1]) * Fraction(tb_match[1]) / tb
        if native.denominator != 1 or int(native) not in index_by_tick:
            raise ValueError(f"Extracted PTS not found in the full-decode ledger for {vid}")
        ordinal = index_by_tick[int(native)]
        actual = float(native * tb)
        image = cv2.imdecode(np.frombuffer(proc.stdout, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Could not read sample pixels for {vid}")
        tile = np.full((302, 480, 3), 25, dtype=np.uint8)
        h, w = image.shape[:2]
        tile[:h, (480 - w) // 2:(480 - w) // 2 + w] = image
        cv2.putText(tile, f"{vid}  {actual:.3f}s  frame {ordinal}  PTS {int(native)}", (8, 290),
                    cv2.FONT_HERSHEY_SIMPLEX, .52, (255, 255, 255), 1, cv2.LINE_AA)
        images.append(tile)
        frames.append({"video_id": vid, "source_sha256": item["sha256"], "seek_seconds": seconds,
                       "frame_ordinal": ordinal, "native_pts": int(native), "timebase": str(tb),
                       "seconds": f"{actual:.6f}", "purpose": "PRIOR_NOTE_CONTEXT" if seconds in focus else "SAMPLED_CONTEXT",
                       "sheet": f"contact_sheets/{vid}.jpg"})
    while len(images) % 2:
        images.append(np.full_like(images[0], 25))
    sheet = cv2.vconcat([cv2.hconcat(images[i:i + 2]) for i in range(0, len(images), 2)])
    ok, payload = cv2.imencode(".jpg", sheet)
    if not ok:
        raise ValueError(f"Contact sheet could not be encoded for {vid}")
    with (out / "contact_sheets" / f"{vid}.jpg").open("xb") as stream:
        stream.write(payload.tobytes())
    return frames, logs


def make_summary(out: Path, published: Path, evidence: Evidence, media: dict, drafts: dict,
                 reviews: dict, positive_evidence: dict, negative_ticks: dict) -> dict:
    positive, negative, tasks, missing, classification = [], [], [], [], []
    positive_ids = set()
    for vid, (mp4, events, _) in PAIRS.items():
        avi_item, mp4_item = media[vid], media[mp4]
        for event in events.split(" / "):
            positive_ids.add(event)
            legacy = reviews[event]
            images, event_pts = positive_evidence[event]
            timeline = out / f"timelines/{event}.csv"
            write_csv(timeline, event_pts)
            draft = drafts[vid]
            record = {"event_id": event, "video_id": vid, "candidate_avi_path": avi_item["relative_path"],
                      "candidate_avi_sha256": avi_item["sha256"], "avi_duration_seconds": avi_item["duration_seconds"],
                      "worksheet_mp4_path": mp4_item["relative_path"], "worksheet_mp4_sha256": mp4_item["sha256"],
                      "mp4_duration_seconds": mp4_item["duration_seconds"], "historical_onset_seconds": legacy["original_onset_s"],
                      "historical_offset_seconds": legacy["original_offset_s"], "source_mapping": "UNRESOLVED",
                      "historical_worksheet": f"{POS_WORKSHEET.relative_to(ROOT).as_posix()}#{legacy['worksheet_csv_line']}",
                      "draft_revision": draft.get("revision"), "draft_payload_sha256": draft.get("payload_sha256"),
                      "draft_events": draft.get("event_count"), "review_status": "HOLD_SOURCE_MAPPING",
                      "timeline": f"timelines/{event}.csv", "contact_sheet_refs": " | ".join(relative(x, published) for x in images)}
            positive.append(record)
            links = " · ".join(f"[Preview {i}]({relative(path, published / 'positive')})" for i, path in enumerate(images, 1))
            md(out / f"positive/{event}.md", f"""# {event}

**HOLD_SOURCE_MAPPING.** Chọn nguồn có thẩm quyền trước khi hai reviewer làm việc độc lập.

| Nguồn | Path | SHA-256 | Codec/container | Duration / FPS / timebase | PTS đầu/cuối | Decode |
| --- | --- | --- | --- | --- | --- | --- |
""" + "\n".join(
                f"| {x['video_id']} | `{x['relative_path']}` | `{x['sha256']}` | {x['codec']}/{x['container']} | "
                f"{x['duration_seconds']} / {x['fps']} / {x['timebase']} | {x['first_pts']}/{x['last_pts']} | {x['audit_status']} |"
                for x in (avi_item, mp4_item)) + f"""

Quyền nguồn chưa được phê duyệt. Worksheet lịch sử `{record['historical_worksheet']}` ghi **{legacy['original_onset_s']}–{legacy['original_offset_s']} s** trên nguồn pin MP4. Không có mapping AVI/MP4 đã duyệt. Preview đặt quanh biên lịch sử trên AVI, không xác minh nhãn hoặc biên event. {links} · [Timeline PTS](../timelines/{event}.csv)

Draft r{draft.get('revision')} · `{draft.get('payload_sha256')}` · Save audit khớp `{draft.get('matches_save_audit')}` · events `{draft.get('event_count')}` · uncertain intervals `{draft.get('uncertain_count')}` · decision `{draft.get('decision') or 'trống'}` · Submit `{draft.get('submitted_at') or 'chưa thấy'}`. [Draft snapshot chứa event list và evidence ref](../draft_audit/drafts.json)

Reviewer A/B và adjudicator nhập riêng. Chưa có chữ ký được xác minh cho event này.
""")
            missing.append({"id": event, "status": "CONFLICT", "missing": "Approved AVI/MP4 mapping; source permission; independent signed event boundaries"})
            classification.extend([
                {"id": event, "artifact": "positive preview and PTS index", "class": "VERIFIED_EXISTING", "detail": record["contact_sheet_refs"]},
                {"id": event, "artifact": "source mapping", "class": "CONFLICT", "detail": "AVI and worksheet MP4 have distinct SHA-256"},
                {"id": event, "artifact": "worksheet timeline", "class": "PRESENT_NOT_VERIFIED", "detail": "Historical event timing; no current event in the Draft payload"},
                {"id": event, "artifact": "independent reviews and adjudication", "class": "MISSING", "detail": "No accepted evidence"},
            ])
            tasks.append({"id": f"P-{event}", "video_or_event": event, "category": "SOURCE_AND_TWO_REVIEWERS",
                          "issue": "Hai nguồn khác SHA; Draft chưa có biên event đã ký", "open": f"positive/{event}.md",
                          "question": "Nguồn nào có thẩm quyền? Reviewer thấy đúng lớp và hai biên ở frame/PTS nào?",
                          "required_reviewer": "Điều phối viên + Reviewer A/B độc lập", "status": "HOLD",
                          "done_when": "Mapping được duyệt, hai lượt có SHA/PTS/chữ ký, phân xử nếu bất đồng"})

    frames, command_logs = [], []
    neg_ids = sorted(NEGATIVE)
    def contact(vid: str):
        item = media[vid]
        if item["audit_status"] != "NORMAL_EOF":
            return [], []
        return sheet_for_negative(item, negative_ticks[vid], out)

    with ThreadPoolExecutor(max_workers=4) as workers:
        for vid, (sampled, logs) in zip(neg_ids, workers.map(contact, neg_ids)):
            frames.extend(sampled)
            command_logs.extend(logs)
            item = media[vid]
            legacy = reviews[vid]
            bad = item["audit_status"] != "NORMAL_EOF"
            status = "HOLD_EOF_UNVERIFIED" if bad else "PENDING_FULL_VIEW"
            if item["audit_status"] in {"DECODE_ERROR", "TRUNCATED_STREAM"}:
                status = "HOLD_DECODE_ERROR"
            draft = drafts[vid]
            pts_path = item["pts_ledger_path"]
            sheet = f"contact_sheets/{vid}.jpg" if sampled else ""
            negative.append({"video_id": vid, "source_path": item["relative_path"], "source_sha256": item["sha256"],
                             "duration_seconds": item["duration_seconds"], "gate_worksheet_duration_seconds": legacy["duration_seconds"],
                             "fps": item["fps"], "frames_decoded": item["frames_decoded"], "timebase": item["timebase"],
                             "first_pts": item["first_pts"], "last_pts": item["last_pts"], "decode_status": item["audit_status"],
                             "ffmpeg_exit": item["ffmpeg_exit"], "draft_revision": draft.get("revision"),
                             "draft_payload_sha256": draft.get("payload_sha256"), "existing_decision": draft.get("decision"),
                             "draft_events": draft.get("event_count"), "review_status": status,
                             "source_permission": "PENDING_OWNER_CONFIRMATION", "focus": FOCUS[vid],
                             "contact_sheet": sheet, "native_pts_ledger": relative(pts_path, published)})
            preview_link = f"[Contact sheet](../{sheet})" if sheet else "Dừng lấy mẫu từ nguồn lỗi. Chỉ dùng receipt kỹ thuật cho quyết định disposition."
            md(out / f"negative/{vid}.md", f"""# {vid}

**{status}.** {FOCUS[vid]}

- Nguồn `{item['relative_path']}`, SHA-256 `{item['sha256']}`. Quyền nguồn và privacy cần xác nhận.
- {item['codec']}/{item['container']}; stream {item['duration_seconds']} s, worksheet Gate {legacy['duration_seconds']} s, {item['fps']} FPS, timebase {item['timebase']}.
- Full-decode `{item['audit_status']}`, FFmpeg exit `{item['ffmpeg_exit']}`, {item['frames_decoded']} frame, PTS đầu/cuối `{item['first_pts']}` / `{item['last_pts']}`. [Native PTS ledger]({relative(pts_path, published / 'negative')}).
- Draft r{draft.get('revision')} · `{draft.get('payload_sha256')}` · Save audit khớp `{draft.get('matches_save_audit')}` · decision `{draft.get('decision') or 'trống'}` · events `{draft.get('event_count')}` · uncertain intervals `{draft.get('uncertain_count')}` · Submit `{draft.get('submitted_at') or 'chưa thấy'}`. [Draft audit](../draft_audit/drafts.json)

{preview_link}

Các mẫu chỉ giúp điều hướng. Reviewer A và B xem toàn bộ nguồn đủ điều kiện, điền riêng hai worksheet và ký; điều phối viên phân xử nếu cần.
""")
            classification.extend([
                {"id": vid, "artifact": "full decode and native PTS", "class": "PRESENT_NOT_VERIFIED" if bad else "VERIFIED_EXISTING", "detail": item["audit_status"]},
                {"id": vid, "artifact": "Gate decode status", "class": "PRESENT_NOT_VERIFIED",
                 "detail": f"Historical Gate verdict: {legacy['technical_verdict']}"},
                {"id": vid, "artifact": "source rights and signed intervals", "class": "MISSING", "detail": "requires human review and authority"},
            ])
            missing.append({"id": vid, "status": status, "missing": "Authorized disposition" if bad else "Full independent view, signed intervals and source authority"})
            tasks.append({"id": f"N-{vid}", "video_or_event": vid,
                          "category": "DECODE_ERROR_DISPOSITION" if bad else "FULL_VIEW_TWO_REVIEWERS",
                          "issue": FOCUS[vid], "open": f"negative/{vid}.md",
                          "question": "Nguồn lỗi được xử lý theo disposition nào?" if bad else "Trên nguồn này có FIRE, SMOKE hoặc đoạn chưa rõ nào? PTS và bằng chứng là gì?",
                          "required_reviewer": "Chủ dự án + điều phối viên" if bad else "Reviewer A/B độc lập, điều phối viên nếu bất đồng",
                          "status": "HOLD" if bad else "PENDING", "done_when": "Disposition có thẩm quyền được lưu" if bad else "Hai lượt xem toàn nguồn và ký quyết định/intervals; phân xử khi cần"})
    if len(positive) != 5 or positive_ids != set(reviews) - NEGATIVE or len(negative) != 13:
        raise ValueError("Wrong review cohort or duplicate event IDs")

    write_csv(out / "positive_review_master_worksheet.csv", positive)
    write_csv(out / "negative_review_master_worksheet.csv", negative)
    write_csv(out / "timelines/negative_contact_sheet_pts.csv", frames)
    write_json(out / "decode_audit/preview_commands.json", command_logs)
    write_csv(out / "missing_evidence_ledger.csv", missing)
    write_csv(out / "human_task_register.csv", tasks)
    write_csv(out / "source_integrity/source_permission_checklist.csv", [
        {"video_id": row["video_id"], "source_path": row["relative_path"], "sha256": row["sha256"],
         "source_permission_decision": "", "privacy_decision": "", "approver": "", "approval_ref": ""}
        for row in media.values()])
    write_csv(out / "timelines/uncertain_interval_ledger.csv", [
        {"video_id": vid, "historical_note_only": FOCUS[vid], "confirmed_onset_pts": "", "confirmed_offset_pts": "", "reviewer_evidence": ""}
        for vid in ("VN_NEG_43", "VN_NEG_44", "VN_NEG_45", "VN_NEG_47", "VN_NEG_49")])
    work = []
    for kind, entries in (("positive", positive), ("negative", negative)):
        for row in entries:
            uid = row.get("event_id", row["video_id"])
            source_ids = [row["video_id"]]
            if kind == "positive":
                source_ids.append(PAIRS[row["video_id"]][0])
            sources = [media[vid] for vid in source_ids]
            work.append({"id": uid, "video_id": row["video_id"], "coordinator_dossier": f"{kind}/{uid}.md",
                         "status_at_handoff": row["review_status"],
                         "source_options": " | ".join(source["relative_path"] for source in sources),
                         "candidate_source_sha256": " | ".join(source["sha256"] for source in sources),
                         "candidate_duration_seconds": " | ".join(source["duration_seconds"] for source in sources),
                         **{field: "" for field in REVIEW_FIELDS}})
    for role in ("reviewer_A", "reviewer_B", "adjudicator"):
        write_csv(out / f"{role}_worksheet.csv", work)
        actual = csv_rows(out / f"{role}_worksheet.csv")
        if len(actual) != 18 or len({row["id"] for row in actual}) != 18 or any(row[f] for row in actual for f in REVIEW_FIELDS):
            raise ValueError(f"Worksheet is incomplete or contains prefilled human decisions: {role}")
    for vid, row in drafts.items():
        classification.append({"id": vid, "artifact": "read-only Draft and audit event",
                               "class": "VERIFIED_EXISTING" if row["matches_save_audit"] else "PRESENT_NOT_VERIFIED",
                               "detail": f"slot {row['slot']} revision {row['revision']} status {row['status']}"})
    write_csv(out / "evidence_classification.csv", classification)
    return {"positive_events": len(positive), "negative_videos": len(negative), "positive_timelines": len(positive),
            "unresolved_source_pairs": len(PAIRS), "negative_contact_sheets_created": sum(bool(r["contact_sheet"]) for r in negative),
            "negative_samples": len(frames), "human_tasks": len(tasks)}


def main() -> None:
    import subprocess

    import cv2
    from ground_truth_studio.config import Settings

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous_run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if os.path.lexists(args.output):
        raise FileExistsError(args.output)
    published = args.output.resolve()
    if not published.is_relative_to(ROOT / "runs"):
        raise ValueError("Private handoff must stay in the ignored local runs directory")
    if subprocess.run(["git", "check-ignore", "-q", "--", str(published)], cwd=ROOT).returncode != 0:
        raise ValueError("Private handoff output is not ignored by Git")
    start = now()
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    branch = subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip()
    if branch != "week6/technical-closure-20261208":
        raise ValueError("The project Week 6 branch is required")
    ev = Evidence(args.previous_run)
    media = index_media(csv_rows(ev.verify(ev.root / "cohort_verified/media_inventory.csv")))
    old_drafts = json.loads(ev.verify(ev.root / "drafts_recheck/drafts.json").read_text(encoding="utf-8"))
    gate_path = RECOVERY / "raw/gate_audit/validation_gate_result.json"
    gate = read_gate_snapshot(gate_path)
    protected = {path: sha(path) for path in (gate_path, ROOT / "data/ground_truth/events.jsonl",
                                            ROOT / "data/ground_truth/events_v1.1_snapshot.jsonl", POS_WORKSHEET, NEG_WORKSHEET)}
    protected.update(verify_media_sources(ROOT, media))
    db_path = Settings.load().private / "ground_truth_studio.sqlite3"
    db_before = sha(db_path)
    current = snapshot_drafts(db_path, include_intervals=True)
    drafts = validate_drafts(current, old_drafts, media)
    decode_rows = []
    negative_ticks = {}
    for item in media.values():
        pts, record, ticks = ev.logs_for(item)
        vid = item["video_id"]
        item["pts_ledger_path"] = pts
        if ticks and vid in NEGATIVE:
            negative_ticks[vid] = ticks
        decode_rows.append({"video_id": item["video_id"], "source_path": item["relative_path"], "sha256": item["sha256"],
                            "file_size_bytes": item["file_size_bytes"], "codec": item["codec"], "container": item["container"],
                            "duration_seconds": item["duration_seconds"], "fps": item["fps"], "timebase": item["timebase"],
                            "first_pts": item["first_pts"], "last_pts": item["last_pts"], "frames_decoded": item["frames_decoded"],
                            "decode_status": item["audit_status"], "native_pts_ledger": relative(pts, published),
                            "reason_code": record["reason_code"], "tool_versions": record["tool_versions"],
                            "record_path": relative(pts.with_name("record.json"), published),
                            "record_sha256": sha(pts.with_name("record.json")),
                            "artifact_sha256": record["artifact_sha256"], "receipts": record["tools"]})
    error = next(item for item in decode_rows if item["video_id"] == "VN_NEG_48")
    if error["decode_status"] not in {"DECODE_ERROR", "TRUNCATED_STREAM"} or error["receipts"]["ffmpeg"]["exit_code"] in (0, None):
        raise ValueError("Unexpected VN_NEG_48 decode disposition")
    positive_rows = csv_rows(POS_WORKSHEET)
    negative_rows = [row for row in csv_rows(NEG_WORKSHEET) if row["video_id"] in NEGATIVE]
    reviews = index_positive_events(positive_rows)
    if len(negative_rows) != len(NEGATIVE) or {row["video_id"] for row in negative_rows} != NEGATIVE:
        raise ValueError("Negative worksheet must contain each video exactly once")
    for row in negative_rows:
        vid = row["video_id"]
        if row["sha256_expected"] != media[vid]["sha256"]:
            raise ValueError(f"Gate worksheet source hash differs for {vid}")
        reviews[vid] = row
    markers = csv_rows(ev.verify(ev.root / "positive_boundary_previews/preview_pts.csv"))
    positive_evidence = {}
    for vid, (mp4, events, _) in PAIRS.items():
        for event in events.split(" / "):
            if reviews[event]["sha256"] != media[mp4]["sha256"]:
                raise ValueError(f"Unexpected worksheet source relationship for {event}")
            images = [ev.verify(ev.root / f"positive_boundary_previews/{event}_{part}.jpg")
                      for part in ("onset", "offset")]
            event_pts = [row for row in markers if row["event_id"] == event]
            if not event_pts or any(row["source_sha256"] != media[vid]["sha256"] for row in event_pts):
                raise ValueError(f"Preview source is unverified for {event}")
            positive_evidence[event] = images, event_pts

    cv2.setNumThreads(1)
    with staged_package(published) as out:
        stats = write_package(out, published, ev, media, drafts, reviews, positive_evidence, negative_ticks,
                              current, db_path, db_before, protected, decode_rows, error, gate, start, head, branch,
                              cv2.__version__)
    print(json.dumps(stats, ensure_ascii=True))


def index_positive_events(rows: list[dict]) -> dict:
    expected = {event for _, events, _ in PAIRS.values() for event in events.split(" / ")}
    indexed = {row["event_id"]: row for row in rows}
    if len(rows) != len(expected) or set(indexed) != expected:
        raise ValueError("Positive worksheet must contain each event exactly once")
    return indexed


def write_package(out: Path, published: Path, ev: Evidence, media: dict, drafts: dict, reviews: dict,
                  positive_evidence: dict, negative_ticks: dict, current: dict, db_path: Path, db_before: str,
                  protected: dict, decode_rows: list, error: dict, gate: dict, start: str, head: str, branch: str,
                  opencv_version: str) -> dict:
    for name in ("positive", "negative", "contact_sheets", "timelines", "source_integrity", "decode_audit", "draft_audit"):
        (out / name).mkdir()
    write_json(out / "draft_audit/drafts.json", current)
    write_json(out / "decode_audit/receipt_index.json", decode_rows)
    md(out / "decode_audit/VN_NEG_48_disposition.md", f"""# VN_NEG_48 — chờ quyết định xử lý

Receipt decode ghi `{error['decode_status']}`. Verdict Gate lịch sử là `FAIL_TRUNCATED_STREAM`. SHA nguồn `{error['sha256']}`.
FFmpeg strict exit `{error['receipts']['ffmpeg']['exit_code']}`, {error['frames_decoded']} frame. PTS cuối được ghi `{error['last_pts']}` ticks, timebase `{error['timebase']}`. Xem command, log SHA và PTS gốc trong [receipt index](receipt_index.json).

Contact sheet mới được dừng cho ca lỗi. Chủ dự án xác nhận nguồn và quyết định cách xử lý bằng evidence được phê duyệt. Cohort và split giữ nguyên. Exposure đủ điều kiện bằng 0 giây.
""")
    stats = make_summary(out, published, ev, media, drafts, reviews, positive_evidence, negative_ticks)
    if any(sha(path) != digest for path, digest in protected.items()):
        raise ValueError("Protected inputs changed during the run")
    after_dir = out / "draft_audit/after"
    after_dir.mkdir()
    after = snapshot_drafts(db_path, include_intervals=True)
    write_json(after_dir / "drafts.json", after)
    db_after = sha(db_path)
    if db_before != db_after or after != current:
        raise ValueError("Drafts changed during the run")
    write_json(out / "source_integrity/hash_check.json", {
        "checks": [{"path": path.relative_to(ROOT).as_posix(), "sha256_before": digest, "sha256_after": digest}
                   for path, digest in sorted(protected.items())], "drafts_unchanged": True,
        "sqlite_sha256_before": db_before, "sqlite_sha256_after": db_after,
    })
    write_json(out / "source_integrity/reused_sha256.json", ev.checked)
    md(out / "README.md", f"""# FireWatch P0 — gói review nội bộ

Source `{head}` · nhánh `{branch}`. Scientific Gate `BLOCKED`, `phase_3_eligible=false`. Gói này phục vụ review của con người và giữ dữ liệu ở local.

1. Mở [Danh sách công việc](human_task_register.csv). Mỗi ID có trang riêng và đường dẫn source tương đối từ repository root `{ROOT.as_posix()}`.
2. Tra [Positive master](positive_review_master_worksheet.csv) và [Negative master](negative_review_master_worksheet.csv) để đối chiếu SHA, timeline và receipt trước khi xem. Preview chỉ dùng để định hướng. Xem toàn bộ video nguồn trước khi xác nhận nội dung.
3. Dùng bản riêng của [Reviewer A](reviewer_A_worksheet.csv), [Reviewer B](reviewer_B_worksheet.csv) hoặc [Adjudicator](adjudicator_worksheet.csv) trong thư mục làm việc riêng. Các ô review trong gói ban đầu trống. Để giữ tính độc lập, điều phối viên giao nguồn đã duyệt và worksheet riêng cho A/B. Reviewer A/B tự xem nguồn trước khi đọc nhãn lịch sử, hồ sơ điều phối hoặc kết quả của người khác. Điều phối viên chỉ phân xử sau khi có hai bản hoàn tất. Nhập decision `FIRE`, `SMOKE`, `NEGATIVE`, `UNCERTAIN` hoặc `HOLD`, với evidence frame/PTS, ngày UTC và chữ ký/tham chiếu theo quy trình đã duyệt.
4. Đối chiếu [Bằng chứng còn thiếu](missing_evidence_ledger.csv), [Quyền nguồn](source_integrity/source_permission_checklist.csv) và [Ghi chú interval chưa xác minh](timelines/uncertain_interval_ledger.csv). Với VN_NEG_48, mở [hồ sơ disposition](decode_audit/VN_NEG_48_disposition.md) trước khi tiếp tục.

`contact_sheets/` chứa các ảnh âm mới có frame/PTS đã đối chiếu. Positive master và các trang event liên kết trực tiếp tới preview trước đó đã kiểm SHA-256. [Phân loại bằng chứng](evidence_classification.csv) ghi trạng thái tái sử dụng, mâu thuẫn, stale và còn thiếu. [Receipt index](decode_audit/receipt_index.json) ghi lệnh và mã thoát decode trước đây. [Manifest](manifest.json) và `SHA256SUMS` phục vụ đối soát.
""")
    files = sorted(p for p in out.rglob("*") if p.is_file())
    write_json(out / "manifest.json", {
        "run_id": out.name, "source_commit": head, "branch": branch, "started_utc": start, "ended_utc": now(),
        "command": sys.argv, "cwd": str(ROOT), "python": sys.version, "opencv": opencv_version,
        "prior_run": str(ev.root), "prior_manifest_sha256": sha(ev.root / "artifact_sha256.txt"),
        **stats, "sha_verified_media": len(media),
        "decode_errors": sum(row["decode_status"] in {"DECODE_ERROR", "TRUNCATED_STREAM"} for row in decode_rows),
        "drafts_verified": sum(row["matches_save_audit"] for row in current["records"]),
        "reused_artifacts": len(ev.checked), "new_artifacts_including_manifest_and_sums": len(files) + 2,
        "gate_status": gate["validation_gate_status"], "phase_3_eligible": gate["phase_3_eligible"],
        "privacy": "LOCAL_ONLY", "files": {p.relative_to(out).as_posix(): sha(p) for p in files},
    })
    with (out / "SHA256SUMS").open("x", encoding="utf-8", newline="\n") as stream:
        for path in sorted([*files, out / "manifest.json"], key=lambda item: item.relative_to(out).as_posix()):
            stream.write(f"{sha(path)}  {path.relative_to(out).as_posix()}\n")
    if any(sha(ev.root / name) != digest for name, digest in ev.checked.items()):
        raise ValueError("Prior evidence changed during the run")
    return stats


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()
