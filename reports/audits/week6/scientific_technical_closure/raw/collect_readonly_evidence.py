"""Collect reviewer-safe readiness evidence without opening a writable store."""
from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections import Counter
from contextlib import closing, contextmanager
from decimal import Decimal
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import cv2

from ground_truth_studio.config import Settings, confined
from ground_truth_studio.dfire_review import DFireReview, ROUNDING, parse_boxes, rounding_queue
from ground_truth_studio.dfire_rounding import analyze_rounding
from ground_truth_studio.m0_catalog import CHECKPOINT_SHA256, load_catalog
from ground_truth_studio.models import compare_events, validate_events

SETTINGS = Settings.load()
ROOT = SETTINGS.repo
BASE = ROOT / "reports/audits/week6"
OUT = BASE / "scientific_technical_closure"
V9 = BASE / "controlled_remediation_v9_20261218T085833Z"
V91 = BASE / "direct_remediation_v9_1_20261218T125000Z"
PREVIOUS = BASE / "v9_2_5_final_closure"
GATE_PATH = BASE / "targeted_evidence_closure_v9_2_20261218/SCIENTIFIC_GATE_RECEIPT.json"


def csv_read(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_write(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else streaming_sha(stream)


def streaming_sha(stream):
    digest = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


@cache
def source_sha(relative):
    path = confined(ROOT, relative)
    if not path.is_file():
        return None
    pre = path.stat()
    digest = sha(path)
    post = path.stat()
    return digest if (pre.st_size, pre.st_mtime_ns, pre.st_ino) == (post.st_size, post.st_mtime_ns, post.st_ino) else None


@contextmanager
def readonly(name, proofs):
    path = SETTINGS.private / name
    sidecars = [Path(str(path) + suffix) for suffix in ("-wal", "-shm", "-journal")]
    assert path.is_file() and not any(p.exists() for p in sidecars), f"Read-only snapshot unavailable: {name}"
    before = sha(path)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as sql:
        sql.row_factory = sqlite3.Row
        sql.execute("PRAGMA query_only=ON")
        assert sql.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        yield sql
    assert not any(p.exists() for p in sidecars) and sha(path) == before, f"Snapshot changed: {name}"
    proofs[name] = {"bytes_preserved": True, "sha256": before, "integrity": "ok"}


def probe(relative):
    cmd = [SETTINGS.ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
           "stream=avg_frame_rate,time_base,start_pts,duration,nb_frames:format=duration", "-of", "json",
           str(confined(ROOT, relative))]
    result = subprocess.run(cmd, capture_output=True, timeout=40, check=False)
    if result.returncode or result.stderr:
        return {"probe_exit": result.returncode, "probe_outcome": "ERROR_OR_STDERR"}
    data = json.loads(result.stdout)
    rows = data.get("streams", [])
    return {"probe_exit": result.returncode, "probe_outcome": "HEADER_ONLY",
            "container_duration": data.get("format", {}).get("duration"), **(rows[0] if rows else {})}


def video_preflight(proofs):
    with readonly("ground_truth_studio.sqlite3", proofs) as sql:
        current = [dict(row) for row in sql.execute("""
            SELECT r.*,u.person_id FROM review_heads h JOIN review_sessions r ON r.id=h.review_id
            JOIN users u ON u.id=r.user_id WHERE h.video_id=r.video_id AND h.slot=r.slot
        """)]
        historical = [dict(r) for r in sql.execute("SELECT * FROM review_sessions WHERE status='SUBMITTED'")]
        all_count = sql.execute("SELECT count(*) FROM review_sessions").fetchone()[0]
        rounds = {(r[0], r[1]) for r in sql.execute("SELECT ref,action FROM audit_log WHERE action IN (?,?)",
                  ("INDEPENDENT_REVIEW_ROUND_A", "INDEPENDENT_REVIEW_ROUND_B"))}
        adjudications = dict(sql.execute("SELECT video_id,count(*) FROM adjudications GROUP BY video_id"))
    for r in current + historical:
        r["payload"] = json.loads(r["payload"])
        r["source"] = json.loads(r["source"]) if r["source"] else {}
    return current, historical, all_count, rounds, adjudications


def sha_match(row, digest):
    return row is not None and bool(digest) and row["source"].get("source_sha256") == digest


def video_checks(proofs):
    heads, history, review_count, rounds, adjudications = video_preflight(proofs)
    by_head = {(r["video_id"], r["slot"]): r for r in heads}
    historical = {}
    for r in history:
        historical.setdefault(r["video_id"], []).append(r)
    previous_receipts = {r["video_id"]: r for r in read_json(V9 / "NATIVE_DECODE_RECEIPTS.json")}
    positive_sources = {}
    for row in csv_read(V9 / "POSITIVE_CANONICAL_SOURCE_DECISION_MATRIX.csv"):
        relative = row["relative_path"]
        actual = source_sha(relative)
        meta = probe(relative) if actual == row["sha256"] else {"probe_outcome": "SOURCE_UNAVAILABLE_OR_CHANGED"}
        positive_sources[(row["video_id"], row["encoding"])] = {**row, "current_hash_matches": actual == row["sha256"], **meta}
    dump("raw/POSITIVE_SOURCE_PROBE.json", list(positive_sources.values()))
    gate = read_json(GATE_PATH)
    positive, blind = [], []
    for event in gate["positive_events_gate"]["records"]:
        video, label = event["video_id"], event["label"]
        avi, mp4 = (positive_sources[(video, container)] for container in ("AVI", "MP4"))
        archived = previous_receipts[video]
        duration = archived["duration_seconds"]
        digest = avi["sha256"] if avi["current_hash_matches"] else None
        submitted = []
        for r in historical.get(video, []):
            if not sha_match(r, digest):
                continue
            observations = [e for e in r["payload"].get("events", []) if e.get("label") == label]
            for item in observations:
                try:
                    validate_events([item], duration, submit=True)
                    frames_ok = item["frame_end"] < archived["ffprobe_nb_read_frames"]
                except (KeyError, ValueError, TypeError):
                    frames_ok = False
                submitted.append((r, frames_ok))
        a, b = (by_head.get((video, slot)) for slot in ("annotator_01", "annotator_02"))
        positive.append({"event_id":event["event_id"],"video_id":video,
                         "avi_sha256":avi["sha256"],"mp4_sha256":mp4["sha256"],"avi_source_match":bool(digest),
                         "mp4_source_match":mp4["current_hash_matches"],"avi_fps":avi.get("avg_frame_rate"),
                         "mp4_fps":mp4.get("avg_frame_rate"),"avi_technical_duration_s":duration,
                         "mp4_header_duration_s":mp4.get("duration",mp4.get("container_duration")),
                         "archived_gate_interval_exceeds_avi":event["offset_01"]>duration,
                         "avi_locked_event_matches":len(submitted),"avi_locked_event_bounds_and_frame_valid":sum(ok for _,ok in submitted),
                         "a_head":a["status"] if a else "MISSING", "b_head":b["status"] if b else "MISSING",
                         "locked_matching_event_is_current":any(r["id"] in {head["id"] for head in (a,b) if head} for r,_ in submitted),
                         "technical_eof":archived["decode_status"] if digest==archived["source_sha256"] else "NOT_VERIFIED",
                         "canonical_status":"OWNER_APPROVAL_REQUIRED", "gate_status":event["status"],
                         "action":"CONFIRM_CANONICAL_AND_REUSE_VALID_LOCKS_BEFORE_ANY_INDEPENDENT_REVIEW"})
        if not any(r["video_id"]==video for r in blind):
            blind.append({"video_id":video,"candidate_path":avi["relative_path"],"candidate_sha256":avi["sha256"],
                          "access":"PENDING_CANONICAL_APPROVAL_THEN_ASSIGN_MISSING_INDEPENDENT_ROLE"})
    csv_write("POSITIVE_GT_BLOCKERS.csv", positive)

    fresh_path=OUT/"raw/FRESH_DECODE_RECEIPTS.json"
    deadline=time.monotonic()+360
    while not fresh_path.is_file() and time.monotonic()<deadline:
        time.sleep(2)
    fresh={r["video_id"]:r for r in read_json(fresh_path)} if fresh_path.is_file() else {}
    rows, adjudicator_queue = [], []
    for item in csv_read(V9 / "NEGATIVE_EXPOSURE_LEDGER.csv"):
        video = item["video_id"]
        official = item["official_cohort"] == "True"
        if not official and video not in ("VN_NEG_01", "VN_NEG_21"):
            continue
        a,b = (by_head.get((video, slot)) for slot in ("annotator_01", "annotator_02"))
        relative = f"datasets/negative_videos/{video}.mp4"
        digest = source_sha(relative)
        current_pair = bool(a and b and a["status"]==b["status"]=="SUBMITTED")
        same_bytes = current_pair and sha_match(a, digest) and sha_match(b, digest)
        person_pair = current_pair and a["person_id"]!=b["person_id"]
        independent = bool(same_bytes and person_pair and all(
            (r["id"],"INDEPENDENT_REVIEW_ROUND_"+suffix) in rounds and all(
                r["payload"].get(key) is True for key in ("attest_independent","attest_full_view"))
            for r,suffix in ((a,"A"),(b,"B"))))
        comparison = "PAIR_MISSING_OR_SOURCE_MISMATCH"
        if same_bytes:
            left,right = (r["payload"] for r in (a,b))
            disagreement = (left.get("decision")!=right.get("decision") or
                            bool(left.get("uncertain_intervals") or right.get("uncertain_intervals")) or
                            compare_events(left.get("events",[]),right.get("events",[]))["status"]=="DISPUTED")
            comparison = "OBSERVATIONAL_DISAGREEMENT" if disagreement else "OBSERVATIONAL_AGREEMENT"
        receipt = fresh.get(video, previous_receipts.get(video, {}))
        archival_match = bool(digest and digest==item["current_sha256"])
        eof = receipt.get("decode_status",item["strict_eof"]) if archival_match else "NOT_VERIFIED"
        rows.append({"video_id":video,"official_cohort":official,"source_sha256":digest,"pin_matches":archival_match,
                     "a_head":a["status"] if a else "MISSING","a_revision":a["revision"] if a else "",
                     "b_head":b["status"] if b else "MISSING","b_revision":b["revision"] if b else "",
                     "same_source_submitted_pair":same_bytes,"distinct_registry_people":person_pair,
                     "independent_round_and_attestation_evidence":independent,"comparison_status":comparison,
                     "historical_comparison":item["comparison"],"db_adjudication_records":adjudications.get(video,0),
                     "decode_status":eof,"decode_reason":receipt.get("reason_code","PIN_RECHECKED_REUSED_LEDGER"),
                     "technical_seconds":(receipt.get("duration_seconds",item["native_eligible_for_technical_seconds"]) if eof=="NORMAL_EOF" else ""),
                     "official_admissible_seconds_published":item["admissible_seconds"],"scientific_acceptance":"BLOCKED"})
        if (comparison=="OBSERVATIONAL_DISAGREEMENT" or "DISAGREEMENT" in item["comparison"]) and official:
            adjudicator_queue.append({"video_id":video,"access":"AUTHORIZED_ADJUDICATOR_ONLY",
                                     "action":"PRIOR_COMPARISON_REVIEW_AFTER_INDEPENDENCE_AND_SOURCE_CLOSURE"})
        if official and eof=="NORMAL_EOF" and not independent:
            blind.append({"video_id":video,"candidate_path":relative,"candidate_sha256":digest,
                          "access":"PENDING_COORDINATOR_SOURCE_AND_INDEPENDENT_ASSIGNMENT"})
    csv_write("NEGATIVE_GT_BLOCKERS.csv", rows)
    csv_write("ADJUDICATION_ROUTING.csv", adjudicator_queue)
    csv_write("BLIND_VIDEO_ROUTING.csv", blind)
    return {"review_sessions":review_count,"submitted_sessions":len(history),
            "positive_event_targets":len(positive),"negative_rows":len(rows),
            "official_eof":dict(Counter(r["decode_status"] for r in rows if r["official_cohort"])),
            "official_strict_candidate_seconds":str(sum(Decimal(str(r["technical_seconds"])) for r in rows
            if r["official_cohort"] and r["technical_seconds"] not in ("",None))),
            "official_independent_pairs_with_markers":sum(r["independent_round_and_attestation_evidence"] for r in rows if r["official_cohort"]),
            "adjudicator_routes":len(adjudicator_queue),"gate_receipt":GATE_PATH.relative_to(ROOT).as_posix(),
            "gate_status":gate["validation_gate_status"],"phase_3_eligible":gate["phase_3_eligible"],
            "summary_metrics":gate["summary_metrics"],"trust":gate["provenance_gate"]["trust_verification_status"]}


def bbox_checks(proofs):
    service = DFireReview(SimpleNamespace(settings=SETTINGS))
    histories = {}
    with readonly("dfire_bbox_review.sqlite3", proofs) as db:
        stored = list(db.execute("SELECT case_id,reviewer,revision,decision,payload FROM decisions ORDER BY revision"))
    batch = [row for row in stored if json.loads(row["payload"]).get("rounding_batch", {}).get("size") == 53]
    assert len(batch) == 53
    owner, = {row["reviewer"] for row in batch}
    for row in stored:
        case = row["case_id"]
        if row["reviewer"] != owner or service.cases[case]["bucket"] != ROUNDING:
            continue
        payload = json.loads(row["payload"])
        pin = service.cases[case]
        histories.setdefault(case, []).append({**payload, "revision":row["revision"], "decision":row["decision"],
            "source_matches":(payload["source_image_sha256"],payload["source_label_sha256"])==(pin["raw_sha256"],pin["annotation_sha256"])})
    evidence = {case:service._rounding_evidence(case) for case,row in service.cases.items() if row["bucket"]==ROUNDING}
    queue = rounding_queue(evidence, histories)
    state = Counter(r["state"] for r in queue.values())
    output = []
    for case,item in sorted(queue.items()):
        if item["state"] in ("CONFIRM","REJECT"):
            continue
        output.append({"group":"ROUNDING_95","image":f"datasets/dfire/{case}","state":item["state"],
                       "revision":item["revision"],"source_sha256":service.cases[case]["raw_sha256"],
                       "coordinate_proposal_sha256":item.get("proposal_sha256",""),"preview_file":"","preview_sha256":"",
                       "action":"SOURCE_HOLD" if item["classification"]=="BLOCKED" else "REVIEW_CONTENT_REUSE_STORED_GEOMETRY"})
    previews = Path(tempfile.mkdtemp(prefix="firewatch-149-preview-"))
    for row in csv_read(PREVIOUS/"REMAINING_149_TECHNICAL_TRIAGE.csv"):
        case = row["image"].removeprefix("datasets/dfire/")
        pin, pixels, raw = service._read_source(case)
        assert pin["raw_sha256"]==row["image_sha256"] and pin["annotation_sha256"]==row["label_sha256"] and pin["split"]=="train"
        height,width = pixels.shape[:2]
        reason, proposal, _ = analyze_rounding(raw,width,height)
        limit = lambda v,n: min(n-1,max(0,round(v*n)))
        for box in parse_boxes(raw):
            x,y,w,h = (box[k] for k in ("x","y","w","h"))
            left,top,right,bottom = x-w/2,y-h/2,x+w/2,y+h/2
            a,b,c,d = (limit(left,width),limit(top,height),limit(right,width),limit(bottom,height))
            cv2.rectangle(pixels,(a,b),(c,d),(255,200,0),2)
            for hit, q1, q2 in ((left<0,(0,b),(0,d)),(right>1,(width-1,b),(width-1,d)),
                                (top<0,(a,0),(c,0)),(bottom>1,(a,height-1),(c,height-1))):
                if hit:
                    cv2.line(pixels,q1,q2,(0,0,255),4)
        target=previews/(Path(case).stem+".png")
        assert cv2.imwrite(str(target),pixels)
        output.append({"group":"GEOMETRY_149","image":row["image"],"state":reason,"revision":"",
                       "source_sha256":pin["raw_sha256"],"coordinate_proposal_sha256":hashlib.sha256(proposal).hexdigest() if proposal else "",
                       "preview_file":target.name,"preview_sha256":sha(target),
                       "action":"PROPOSAL_FOR_HUMAN_REVIEW" if proposal else "VISUAL_GEOMETRY_REVIEW_ONLY"})
    csv_write("BBOX_HUMAN_REVIEW_QUEUE.csv",output)
    # Keep raw image derivatives out of publication and report only a private location in command output.
    print("Private bbox previews:", previews)
    return {"stored_revisions":len(stored),"rounding_batch_kept":len(batch),"latest_rounding_state":dict(state),
            "geometry_previews":len(list(previews.glob("*.png"))),"new_geometry_proposals":sum(
                bool(r["coordinate_proposal_sha256"]) for r in output if r["group"]=="GEOMETRY_149")}


def error_checks(proofs):
    archive = load_catalog(ROOT)
    latest = {}
    with readonly("m0_error_reviews.sqlite3", proofs) as db:
        rows = db.execute("SELECT reviewer,case_id,revision,status,payload,payload_sha256 FROM revisions ORDER BY revision").fetchall()
    for r in rows:
        assert hashlib.sha256(r["payload"].encode()).hexdigest()==r["payload_sha256"]
        latest[(r["reviewer"],r["case_id"])]=r["status"]
    signatures = Counter((r["source_video_sha256"],r["frame_index"],r["pts_seconds"]) for r in archive.values())
    queue = []
    for case_id,item in sorted(archive.items()):
        valid_media = source_sha(item["source_video_path"])==item["source_video_sha256"]
        valid_frame = source_sha(item["evidence_frame_path"])==item["evidence_frame_sha256"]
        states = Counter(status for (_,case),status in latest.items() if case==case_id)
        status = "HOLD_PTS" if item["pts_hold"] else ("PENDING_REVIEW" if valid_media and valid_frame else "INSUFFICIENT_MEDIA_PROVENANCE")
        queue.append({"case_id":case_id,"video_id":item["video_id"],"split":item["split_at_archive"],
                      "usage":"TEST_AUDIT_ONLY_NO_TUNING" if item["split_at_archive"]=="test" else "REVIEW_ONLY",
                      "source_path":item["source_video_path"],"source_sha256":item["source_video_sha256"],
                      "archived_frame_index":item["frame_index"],"archived_pts_seconds":item["pts_seconds"],
                      "evidence_frame_path":item["evidence_frame_path"],"evidence_frame_sha256":item["evidence_frame_sha256"],
                      "source_pin_match":valid_media,"evidence_pin_match":valid_frame,"checkpoint_sha256":item["checkpoint_sha256"],
                      "original_bbox":"NOT_AVAILABLE","source_frame_pts_collision_group_size":signatures[(item["source_video_sha256"],item["frame_index"],item["pts_seconds"])],
                      "draft_review_heads":states["DRAFT"],"submitted_review_heads":states["SUBMITTED"],"review_readiness":status,
                      "scientifically_verified":"NO_ACCEPTED_VERDICT_EVIDENCE"})
    csv_write("ERROR_CATALOG_REVIEW_QUEUE.csv",queue)
    return {"archived_cases":len(queue),"source_pins_verified":sum(r["source_pin_match"] for r in queue),
            "image_pins_verified":sum(r["evidence_pin_match"] for r in queue),"protected_test_cases":sum(r["split"]=="test" for r in queue),
            "statuses":dict(Counter(r["review_readiness"] for r in queue)),"stored_revisions":len(rows),
            "head_status":dict(Counter(latest.values())),"scientifically_verified":0}


def replay_checks():
    manifest_path=V91/"STRICT_CANDIDATE_MANIFEST.csv"
    manifest=csv_read(manifest_path)
    source_groups={}
    for row in manifest:
        source_groups.setdefault(row["pixel_sha256"],set()).add(row["split"])
    selection_path=V91/"STRICT_REPLAY_SELECTION.candidate.json"
    selection=read_json(selection_path)["selected"]
    inventory={"datasets/dfire/"+r["path"]:r for r in manifest}
    seen=set()
    matched=0
    for entry in selection:
        path=entry["path"]
        assert path not in seen
        seen.add(path)
        row=inventory[path]
        assert row["split"]=="train" and source_groups[row["pixel_sha256"]]=={"train"}
        rel=Path(path)
        label=(rel.parent.parent/"labels"/rel.with_suffix(".txt").name).as_posix()
        assert source_sha(path)==entry["raw_sha256"]==row["raw_sha256"]
        assert source_sha(label)==entry["label_sha256"]==row["annotation_sha256"]
        matched+=1
    loader=read_json(V91/"STRICT_REPLAY_LOADER_RECEIPT.json")
    checkpoints={}
    for role,relative,pin in (
        ("M0","runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt",CHECKPOINT_SHA256),
        ("strategy_c","runs/benchmarks/week5_domain_adaptation/final_gpu_handoff/checkpoints/strategy_c_best.pt","356a288f045dcc3dfe4f9984e86dffc8b854627327370198edc015672265e5df"),
    ):
        checkpoints[role]={"artifact_path":relative,"expected_sha256":pin,"live_pin_match":source_sha(relative)==pin,
                           "approved_training_split_and_run_binding":"NOT_VERIFIED"}
    return {"strict_candidate_manifest_sha256":sha(manifest_path),"selection_sha256":sha(selection_path),
            "candidate_split_counts":dict(Counter(r["split"] for r in manifest)),
            "candidate_exact_pixel_cross_split_group_count":sum(len(s)>1 for s in source_groups.values()),
            "selected_dfire_train_pins_rechecked":matched,"loader_receipt_reused":{k:loader[k] for k in ("dfire","vn","observed","ratio","training_executed")},
            "checkpoints":checkpoints,"scientific_acceptance":"BLOCKED_PENDING_OWNER_APPROVAL_AND_TRAINING_LINEAGE"}


if __name__ == "__main__":
    proofs = {}
    kind, = sys.argv[1:]
    if kind == "video":
        receipt = {"video":video_checks(proofs),"review_stores":proofs}
        dump("raw/VIDEO_READONLY_RECEIPT.json",receipt)
    elif kind == "dataset":
        bbox = bbox_checks(proofs)
        m0 = error_checks(proofs)
        dump("REPLAY_LINEAGE_RECEIPT.json", replay_checks())
        receipt = {"bbox":bbox,"m0":m0,"review_stores":proofs}
        dump("raw/DATASET_READONLY_RECEIPT.json",receipt)
    else:
        raise ValueError("Expected video or dataset")
    print(json.dumps(receipt,indent=2))
