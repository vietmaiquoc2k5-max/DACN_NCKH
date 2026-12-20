"""Private Studio workflows for intake and provenance-only POS_08 amendments."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from ground_truth_studio.config import confined
from ground_truth_studio.review_repository import ConflictError
from scripts.week6.controlled_remediation_v9 import confined_file, digest
from scripts.week6.intake_negative_candidate_v9 import classify_candidate, intake


class IntakeDuplicate(ValueError):
    """A source or claimed group is already recorded in Studio."""


def request_pos08_amendment(repository, token, reason):
    """Append a request against the owner's two locked submissions, without creating a draft."""
    actor = repository.actor(token, {"annotator_02"})
    reason = reason.strip()
    if not reason or len(reason) > 1000:
        raise ValueError("Nhập lý do từ 1 đến 1.000 ký tự.")
    source_path = confined(repository.settings.repo, repository.video("POS_08")["relative_path"])
    current_sha = digest(source_path)
    with repository.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        rows = list(db.execute(
            "SELECT r.*, h.review_id AS head FROM review_sessions r JOIN review_heads h "
            "ON h.video_id=r.video_id AND h.slot=r.slot WHERE r.video_id='POS_08' "
            "AND r.user_id=? AND r.slot=? AND r.status='SUBMITTED'", (actor["id"], actor["role"]),
        ))
        locks = {}
        for row in rows:
            source = json.loads(row["source"] or "{}").get("source_sha256")
            payload = json.loads(row["payload"])
            labels = {event["label"] for event in payload.get("events", [])}
            if len(labels) != 1 or source != current_sha or not row["submitted_at"]:
                continue
            label = next(iter(labels))
            if (label, row["id"] == row["head"]) not in {("FIRE", False), ("SMOKE", True)}:
                continue
            pin = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
            audits = db.execute("SELECT data FROM audit_log WHERE actor=? AND ref=? AND action='SUBMIT_REVIEW'",
                                (actor["id"], row["id"]))
            if not any(json.loads(a[0]) == {"revision": row["revision"], "payload_sha256": pin} for a in audits):
                continue
            if label in locks:
                raise ConflictError("Có nhiều bản khóa phù hợp. Cần đối soát thủ công.")
            locks[label] = {"review_id": row["id"], "revision": row["revision"], "payload_sha256": pin}
        if set(locks) != {"FIRE", "SMOKE"}:
            raise ConflictError("Chưa xác minh được hai bản khóa FIRE và SMOKE cùng nguồn.")
        previous = db.execute("SELECT 1 FROM audit_log WHERE actor=? AND action='POS08_AMENDMENT_REQUESTED' AND ref=?",
                              (actor["id"], locks["SMOKE"]["review_id"])).fetchone()
        if previous:
            raise ConflictError("Yêu cầu cho bản SMOKE đang khóa đã được lưu.")
        repository.log(db, actor["id"], "POS08_AMENDMENT_REQUESTED", locks["SMOKE"]["review_id"],
                       {"reason": reason, "source_sha256": current_sha, "locks": locks,
                        "status": "AWAITING_CANONICAL_AND_HUMAN_APPROVAL"})


def intake_candidate(repository, token, filename, metadata):
    repository.actor(token, {"admin"})
    settings = repository.settings
    incoming = settings.private / "heldout_validation_incoming"
    if Path(filename).name != filename:
        raise ValueError("Chỉ nhập tên tệp trong thư mục tiếp nhận.")
    path = confined_file(incoming.resolve(strict=True), filename)
    sha = digest(path)
    registry = []
    for row in repository.videos():
        known_sha = row.get("expected_sha256")
        known_path = confined(settings.repo, row["relative_path"]) if row.get("relative_path") else None
        if known_path and known_path.is_file() and known_path.stat().st_size == path.stat().st_size:
            known_sha = digest(known_path)
        registry.append({"sha256": known_sha,
                         "source_group": row.get("source_group"),
                         "split": row.get("split")})
    receipts = settings.private / "heldout_intake_receipts"
    receipts.mkdir(exist_ok=True)
    for prior in receipts.glob("*/intake_receipt.json"):
        data = json.loads(prior.read_text(encoding="utf-8"))
        registry.append({"sha256": data["source_sha256"], "split": "val",
                         "source_group": data.get("claimed_source_group")})
    early = classify_candidate(metadata, sha, registry, "NOT_RUN")
    if {"DUPLICATE_SOURCE", "TRAIN_TEST_OVERLAP"} & set(early["blockers"]):
        raise IntakeDuplicate("Nguồn trùng SHA-256 hoặc nhóm nguồn đã có.")
    output = receipts / sha
    if output.exists():
        raise IntakeDuplicate("Nguồn đã có hồ sơ tiếp nhận.")
    ffmpeg, ffprobe = settings.ffmpeg, settings.ffprobe
    if not ffmpeg or not ffprobe:
        raise ValueError("Thiếu FFmpeg hoặc FFprobe.")
    return intake(incoming, filename, metadata, registry, output, ffmpeg, ffprobe, 1800, expected_sha=sha)


def pending_pos08_amendments(repository, token):
    """Expose request provenance, locked revisions and audit history to authorized coordinators."""
    repository.actor(token, {"admin", "adjudicator"})
    try:
        video_source = repository.video("POS_08").get("relative_path", "")
    except ValueError:
        video_source = ""
    results = []
    with repository.connection() as db:
        rows = list(db.execute(
            "SELECT id, actor, ref, created_at, data FROM audit_log "
            "WHERE action='POS08_AMENDMENT_REQUESTED' ORDER BY id DESC"
        ))
        for row in rows:
            data = json.loads(row["data"])
            locks = data.get("locks") or {}
            lock_ids = [
                info["review_id"]
                for info in locks.values()
                if isinstance(info, dict) and info.get("review_id")
            ]
            locked_details = {}
            for label, info in locks.items():
                rid = info.get("review_id") if isinstance(info, dict) else None
                if not rid:
                    continue
                srow = db.execute(
                    "SELECT id, user_id, slot, status, revision, source, payload, submitted_at "
                    "FROM review_sessions WHERE id=?",
                    (rid,),
                ).fetchone()
                if srow is not None:
                    locked_details[label] = {
                        "review_id": srow["id"],
                        "user_id": srow["user_id"],
                        "slot": srow["slot"],
                        "status": srow["status"],
                        "revision": srow["revision"],
                        "submitted_at": srow["submitted_at"],
                        "source": json.loads(srow["source"] or "{}"),
                        "payload": json.loads(srow["payload"] or "{}"),
                    }
            audit_refs = tuple(set(lock_ids + [row["ref"]]))
            audit_history = []
            if audit_refs:
                placeholders = ",".join("?" for _ in audit_refs)
                audit_history = [
                    {
                        "id": a["id"],
                        "actor": a["actor"],
                        "action": a["action"],
                        "ref": a["ref"],
                        "created_at": a["created_at"],
                    }
                    for a in db.execute(
                        f"SELECT id, actor, action, ref, created_at FROM audit_log "
                        f"WHERE ref IN ({placeholders}) ORDER BY id ASC",
                        audit_refs,
                    )
                ]
            results.append({
                "request_id": row["id"],
                "actor": row["actor"],
                "ref": row["ref"],
                "created_at": row["created_at"],
                "video_source": video_source,
                **data,
                "locked_revisions_detail": locked_details,
                "audit_history": audit_history,
            })
    return results


def intake_receipts(repository, token):
    repository.actor(token, {"admin"})
    folder = repository.settings.private / "heldout_intake_receipts"
    receipts = []
    for path in sorted(folder.glob("*/intake_receipt.json")):
        receipt = json.loads(path.read_text(encoding="utf-8"))
        if receipt["source_sha256"] != path.parent.name:
            raise ValueError("Receipt tiếp nhận không khớp thư mục SHA-256.")
        receipts.append(receipt)
    return receipts
