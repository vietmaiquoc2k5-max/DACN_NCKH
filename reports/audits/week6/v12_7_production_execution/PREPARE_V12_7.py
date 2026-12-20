"""Build the V12.7 coordinator and signer inputs without changing review stores."""
from collections import defaultdict
from contextlib import closing
from decimal import Decimal
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[3]
WEEK = OUT.parent
V126 = WEEK / "v12_6_final_execution"
V125 = WEEK / "v12_5_execution"
PRIVATE = Path("D:/week4_private_human_review")
EXPECTED = "12904b48cd1c3df16748de9d8e44537004672f4b"
BASELINE = "6712714cc8b5078e17577a858578ac6be965ee32"
BRANCH = "week6/technical-closure-20261208"


def digest(data):
    return sha256(data).hexdigest()


def doc(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def table(name, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as stream:
        output = csv.DictWriter(stream, fieldnames=list(rows[0]))
        output.writeheader()
        output.writerows(rows)


def stable_db(name, operation):
    path = PRIVATE / name
    sidecars = [Path(str(path) + tail) for tail in ("-wal", "-shm", "-journal")]
    if not path.is_file() or any(p.exists() for p in sidecars):
        return {"state": "UNAVAILABLE_OR_ACTIVE_SIDECAR", "committed_receipts_verified": False}
    before = digest(path.read_bytes())
    with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        data = operation(db)
        assert db.total_changes == 0
    if before != digest(path.read_bytes()) or any(p.exists() for p in sidecars):
        return {"state":"CHANGED_DURING_READ","committed_receipts_verified":False}
    return {"state":"STABLE_READ_ONLY","sha256":before,**data}


def read_studio(db):
    records = []
    query = """SELECT r.id,r.video_id,r.slot,r.revision,r.status,r.payload,r.source,r.submitted_at
        FROM review_heads h JOIN review_sessions r ON h.review_id=r.id"""
    for rid, vid, slot, revision, state, serialized, source, submitted in db.execute(query):
        payload = json.loads(serialized)
        payload_pin = digest(json.dumps(payload, sort_keys=True).encode())
        binding = {"revision":revision, "payload_sha256":payload_pin}
        audited = bool(submitted and any(json.loads(row[0]) == binding for row in db.execute(
            "SELECT data FROM audit_log WHERE action='SUBMIT_REVIEW' AND ref=?", (rid,))))
        records.append(dict(video_id=vid,slot=slot,revision=revision,state=state,audited=audited,
            payload_sha256=payload_pin, source_sha256=json.loads(source or "{}").get("source_sha256"),
            events=len(payload.get("events",[])), full_view=payload.get("attest_full_view") is True,
            independent_attested=payload.get("attest_independent") is True,
            locked_negative_claim=audited and state=="SUBMITTED"
                and payload.get("decision")=="VERIFIED_NEGATIVE" and not payload.get("events")
                and not payload.get("uncertain_intervals")))
    amendments = []
    for stamp, raw in db.execute("SELECT created_at,data FROM audit_log WHERE action='POS08_AMENDMENT_REQUESTED'"):
        data = json.loads(raw)
        amendments.append(dict(created_utc=stamp,state=data.get("status"),
            source_sha256=data.get("source_sha256"),
            locked_revisions={key:value.get("revision") for key,value in data.get("locks",{}).items()}))
    submissions = db.execute("SELECT id,revision,payload FROM review_sessions WHERE status='SUBMITTED'").fetchall()
    valid = 0
    for rid, revision, payload in submissions:
        pin = digest(json.dumps(json.loads(payload),sort_keys=True).encode())
        binding = {"revision":revision,"payload_sha256":pin}
        valid += any(json.loads(row[0]) == binding for row in db.execute(
            "SELECT data FROM audit_log WHERE action='SUBMIT_REVIEW' AND ref=?", (rid,)))
    return dict(records=records, amendments=amendments, submitted_count=len(submissions),
                submitted_with_matching_audit=valid)


def review_progress():
    studio = stable_db("ground_truth_studio.sqlite3", read_studio)
    m0 = stable_db("m0_error_reviews.sqlite3", lambda db: dict(
        revisions=db.execute("SELECT count(*) FROM revisions").fetchone()[0],
        submitted_cases=db.execute("SELECT count(DISTINCT case_id) FROM revisions WHERE status='SUBMITTED'").fetchone()[0]))
    audit = stable_db("m0_pts_approvals.sqlite3", lambda db: dict(
        signed_import_rows=db.execute("SELECT count(*) FROM approval_audit").fetchone()[0]))
    previous = doc(V126/"REVIEW_AND_PTS_PREFLIGHT.json")
    old = {r["database_role"]:r["current_sha256"] for r in previous["stores"]}
    archive = doc(V126/"HUMAN_RECEIPT_PREVIEW.json")
    prior_heads = {(vid,r["role"]):r for vid,reviews in archive["records"].items()
                   for r in reviews if r["is_current_head"]}
    changed = []
    for row in studio.get("records",[]):
        key = (row["video_id"],row["slot"])
        prev = prior_heads.get(key)
        if prev and (row["revision"],row["state"],row["payload_sha256"]) != (
                prev["revision"],prev["status"],prev["payload_sha256"]):
            changed.append(dict(video_id=key[0],role=key[1],before_revision=prev["revision"],
                after_revision=row["revision"],after_state=row["state"],audit_verified=row["audited"]))
    draft_focus = [dict(video_id=r["video_id"],role=r["slot"],revision=r["revision"],
                        events=r["events"],full_view=r["full_view"]) for r in studio.get("records",[])
                   if r["state"]=="DRAFT" and r["video_id"] in {"POS_07","POS_08","POS_17","POS_18","VN_NEG_46"}]
    state = dict(studio_store={k:v for k,v in studio.items() if k not in {"records","amendments"}},
        m0_store=m0, pts_audit_store=audit,
        same_as_v126={name:(value.get("sha256")==old[name] if value.get("sha256") else None)
                      for name,value in (("studio",studio),("m0",m0))},
        changed_known_review_heads=changed, pos08_amendments=studio.get("amendments"),
        focus_drafts=draft_focus, no_workspace_review_write=True)
    write("HUMAN_PROGRESS_RECEIPT.json",state)
    return studio


def prepare_exposure(studio):
    verified_holds = []
    holds = doc(V126/"TECHNICAL_HOLD_DOSSIER.json")
    for item in holds:
        key = item["video_id"]
        receipt = V125 / "raw/negative_singlepass" / f"{key}.json"
        details = doc(receipt)
        assert details["source_sha256"]==item["source_sha256"]
        verified_holds.append(dict(video_id=key, source_sha256=item["source_sha256"],
            technical_evidence_sha256=digest(receipt.read_bytes()),
            technical_seconds=details["technical_seconds"], software_eof=bool(item["software_eof_verified"]),
            packet_count=item["packet_count"],native_start_pts=details.get("first_pts"),
            native_end_pts=details.get("end_pts"),time_base=details.get("time_base"),
            status="BLOCKED_SOURCE_REQUIRED" if key=="VN_NEG_48" else "PENDING_TECHNICAL_AUTHORITY",
            independent_decoder= "NVDEC_TIMED_OUT_SOFTWARE_RECEIPT_AVAILABLE" if key=="VN_NEG_47" else
                "TWO_DECODERS_AGREE_FRAME_COUNT" if item["software_eof_verified"] else "DECODE_INVALID",
            rights_or_semantic_acceptance="NOT_INFERRED_FROM_DECODE"))
    table("TECHNICAL_APPROVAL_QUEUE.csv", verified_holds)
    write("TECHNICAL_REVIEW_REQUESTS_UNSIGNED.json", dict(state="UNSIGNED_NO_HOLD_RELEASE",
        next_workflow="Technical authority reviews receipt; content and reviewer independence remain separate.",
        vn_neg_48_source_request="Original clean recording for VN_NEG_48, capture/source ID, SHA-256 and recording timeline. Preserve existing broken source.",
        videos=verified_holds))
    outside = rows(V126/"NEGATIVE_SOURCE_ELIGIBILITY.csv")
    pending = [r for r in outside if r["status"]=="HOLD_OWNER_BINDING_AND_RIGHTS"]
    exclusions = [r for r in outside if r["status"]=="EXCLUDED_EXACT_TRAIN_TEST_BINDING"]
    assert (len(exclusions),len(pending))==(15,33)
    table("COHORT_33_OWNER_REVIEW.csv",[{**r,
        "owner_document_ref_for_capture_or_source":"",
        "owner_physical_capture_group":"",
        "owner_split_provenance_explanation":"",
        "owner_rights_and_privacy_receipt_ref":"",
        "owner_decision":"PENDING",
        "review_assignment":"HOLD_SOURCE_PROVENANCE"} for r in sorted(pending,key=lambda r:-Decimal(r["technical_seconds"]))])
    table("COHORT_15_EXACT_EXCLUSIONS.csv",exclusions)
    known = rows(WEEK/"v12_4_recovery_closure/HISTORICAL_EXPOSURE_RECOVERY.csv")
    current = {r["video_id"]:r for r in known if r["official_cohort"]=="True"}
    held_ids = {r["video_id"] for r in verified_holds}
    current_sha = {r["current_cohort_sha256"] for r in current.values()}
    assert len(current_sha)==len(current) and current_sha.isdisjoint(r["source_sha256"] for r in outside)
    evidence_by_vid = defaultdict(set)
    for r in studio.get("records",[]):
        old = current.get(r["video_id"])
        if (old and r["locked_negative_claim"] and r["full_view"] and r["independent_attested"]
                and old["current_cohort_sha256"] == r["source_sha256"]):
            evidence_by_vid[r["video_id"]].add(r["slot"])
    verified_sources_before_hold = {key:Decimal(r["current_cohort_technical_s"] or "0") for key,r in current.items()
                                    if key not in held_ids}
    fresh_technical = sum((Decimal(str(x["technical_seconds"])) for x in verified_holds),Decimal())
    current_technical = sum(verified_sources_before_hold.values()) + fresh_technical
    ids_both = sorted(k for k,v in evidence_by_vid.items() if {"annotator_01","annotator_02"} <= v)
    compatible_seconds = sum((verified_sources_before_hold.get(key,Decimal()) for key in ids_both),Decimal())
    report = doc(V126/"NEGATIVE_EXPOSURE_SHORTFALL.json")
    gate = doc(OUT/"SCIENTIFIC_GATE_RESULT.json")
    accepted = Decimal(str(gate["admissible_negative_exposure_sec"]))
    stats = {"technical_outside_48_sec":report["outside_technical_seconds"],
        "outside_excluded_exact_train_test_sec":report["groups"]["EXCLUDED_EXACT_TRAIN_TEST_BINDING"]["technical_seconds"],
        "outside_pending_owner_sec":report["groups"]["HOLD_OWNER_BINDING_AND_RIGHTS"]["technical_seconds"],
        "outside_proposable_sec":0,"new_cohort_approved_sec":0,"official_cohort_membership_inherited":len(current),
        "existing_non_hold_technical_sec":float(sum(verified_sources_before_hold.values())),
        "held_technical_receipts_sec":float(fresh_technical),"all_current_cohort_technical_screen_sec":float(current_technical),
        "human_reviewed_locked_ids_existing_cohort":sorted(r["video_id"] for r in current.values()
                                                 if r["locked_review_exists"]=="True"),
        "human_audit_pair_readback_status":studio.get("state"),
        "preliminary_dual_negative_attestation_ids":ids_both,
        "preliminary_dual_negative_sec_non_hold":float(compatible_seconds) if studio.get("state")=="STABLE_READ_ONLY" else None,
        "scientifically_verified_human_review_exposure_sec":float(accepted),
        "gate_accepted_sec":float(accepted),"gate_shortfall_sec":float(Decimal(18000)-accepted),
        "net_new_acquisition_sec":"PENDING_OWNER_DECISIONS_ON_RECOVERABLE_SOURCES",
        "same_bytes_checks_do_not_establish_physical_independence":True,
        "far":None if not accepted else "EVALUATION_NOT_RUN"}
    write("EXPOSURE_STAGE_LEDGER.json",stats)
    return stats


def prepare_pts():
    ledger = WEEK / "v11_2_blocker_closure/M0_PTS_APPROVAL_LEDGER.csv"
    native = rows(V125/"M0_NATIVE_PTS_READBACK.csv")
    matched = {r["case_id"]:r for r in native if r["verdict"]=="MATCH"}
    cases = rows(V126/"ERROR_CATALOG_STATUS.csv")
    marked = [{**r,"native_pts_readback":"MATCH" if r["case_id"] in matched else "NOT_IN_HOLD_LEDGER",
                        "eligible_for_technical_signer_review":r["case_id"] in matched} for r in cases]
    assert len(matched)==38==len(rows(ledger))
    pts_out = OUT/"PTS_UNSIGNED_PAYLOAD.json"
    if not pts_out.exists():
        command = [sys.executable,"-B","scripts/week6/provision_trust_root.py","prepare-pts-approval",
                   "--ledger",str(ledger.relative_to(ROOT)),"--output",str(pts_out.relative_to(ROOT))]
        for case in sorted(matched):
            command.extend(["--case",case])
        run = subprocess.run(command,cwd=ROOT,capture_output=True,text=True)
        write("PTS_PREPARE_COMMAND.json",dict(args=command[1:],exit_code=run.returncode))
        run.check_returncode()
    payload = doc(pts_out)
    assert payload["ledger_sha256"]==digest(ledger.read_bytes()) and payload["approved_case_ids"]==sorted(matched)
    table("ERROR_CATALOG_AUTHORITY_QUEUE.csv",marked)


def prepare():
    assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip()==EXPECTED
    studio = review_progress()
    stats = prepare_exposure(studio)
    prepare_pts()
    presence = {key:bool(os.environ.get(key)) for key in (
        "GT_M0_PTS_POLICY","GT_M0_PTS_POLICY_SHA256","FIREWATCH_TRAINING_PERMIT","FIREWATCH_TRAINING_PERMIT_SHA256")}
    write("PRODUCTION_AUTHORITY_PREFLIGHT.json",dict(current_shell_has_configured_values=presence,
        studio_process_environment="NOT_VERIFIED_SEPARATE_EXISTING_PROCESS",
        production_owner_scope="NOT_PROVISIONED_IN_VERIFIED_INPUTS",
        applied_production_training_permit=False,applied_production_evaluation_permit=False,
        applied_production_test_permit=False,official_experiments="NOT_RUN"))
    print(json.dumps(stats, indent=2))


if __name__=="__main__":
    prepare()
