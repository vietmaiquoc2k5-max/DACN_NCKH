"""Reconcile existing Week 6 evidence without replaying decode or writing review stores."""
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
import csv
import hashlib
import json
import os
import sqlite3
import subprocess
from contextlib import closing


OUT = Path(__file__).resolve().parent
WEEK = OUT.parent
ROOT = OUT.parents[3]
PRIOR = WEEK / "v12_5_execution"


def sha(path):
    with Path(path).open("rb") as stream:
        h = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def doc(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(name, records):
    with (OUT / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def emit(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def negative_sources():
    split_path = ROOT / "datasets/vn_dataset/split_manifest.csv"
    m0_path = ROOT / "runs/week6_m0_error_catalog_20261206_ebf22804/human_review_manifest.csv"
    negative_path = ROOT / "data/negative_videos_manifest.json"
    catalog_path = ROOT / "data/video_catalog_local_v2.json"
    frames, archive, known_aliases = defaultdict(Counter), defaultdict(set), defaultdict(set)
    for r in rows(split_path):
        frames[r["video_id"]][r["split"]] += 1
    for r in rows(m0_path):
        archive[r["source_video_sha256"]].add(r["split_at_archive"])
    catalog = doc(negative_path)
    historic = {r["video_id"]:r for r in next(v for v in catalog.values()
                if isinstance(v,list) and v and "video_id" in v[0] and "relative_path" in v[0])}
    for r in [*historic.values(), *doc(catalog_path)["scope_identity"]]:
        if r.get("sha256"):
            known_aliases[r["sha256"]].add(r["video_id"])
    decodes = {r["video_id"]:r for r in rows(PRIOR/"NEGATIVE_SOURCE_TECHNICAL_RESULTS.csv")}
    provenance = {r["video_id"]:r for r in rows(PRIOR/"NEGATIVE_SOURCE_PROVENANCE.csv")}
    review_source = {r["video_id"]:r for r in rows(WEEK/"v12_4_recovery_closure/HISTORICAL_EXPOSURE_RECOVERY.csv")}
    statuses = []
    for key, previous in review_source.items():
        if previous["disposition"] != "OUTSIDE_CURRENT_COHORT":
            continue
        old, audit = provenance[key], decodes[key]
        pin = old["expected_sha256"]
        exact_splits = sorted(archive[pin])
        aliases = sorted(known_aliases[pin])
        references = sorted({split for alias in (key, *aliases) for split in frames[alias]})
        ineligible = bool({"train","test"} & set(exact_splits))
        marked = ("EXCLUDED_EXACT_TRAIN_TEST_BINDING" if ineligible else "HOLD_OWNER_BINDING_AND_RIGHTS")
        if (not ineligible and not ({"train","test"} & set(references)) and old["historical_rights"]=="VERIFIED"
                and old["physical_independence"]=="VERIFIED" and audit["technical_status"]=="TECHNICAL_PASS"):
            marked = "CANDIDATE_FOR_OWNER_APPROVAL"
        review = "PRESERVE_EXISTING_LOCKED_REVIEW" if old["has_locked_review"]=="True" else "NO_LOCKED_REVIEW_FOUND"
        status = historic.get(key, {}) if historic.get(key,{}).get("sha256") == pin else {}
        statuses.append(dict(video_id=key, source_sha256=pin, v125_technical_status=audit["technical_status"],
            technical_seconds=audit["technical_seconds"], frame_splits_by_id="|".join(references),
            frame_rows_by_id=sum(frames[key].values()), m0_splits_by_exact_sha="|".join(exact_splits),
            exact_sha_other_video_ids="|".join(alias for alias in aliases if alias!=key),
            manifest_duplicate_of=status.get("duplicate_of") or "",
            source_class=status.get("source_label_status","UNVERIFIED"),
            source_rights=old["historical_rights"], physical_source_owner_receipt="NOT_FOUND",
            self_recorded="NOT_VERIFIED", review_evidence=review,
            status=marked, accepted_seconds=0,
            blocker="Exact SHA already used in Train/Test" if ineligible else
                    "Resolve source-ID Train/Test association, physical-group independence and source rights",
            eligible_review_queue=False))
    assert len(statuses)==48
    write_csv("NEGATIVE_SOURCE_ELIGIBILITY.csv", statuses)
    by_group = defaultdict(list)
    for r in statuses:
        by_group[r["status"]].append(r)
    proposed = [r["video_id"] for r in by_group["CANDIDATE_FOR_OWNER_APPROVAL"]]
    summary = doc(PRIOR/"NEGATIVE_EXPOSURE_SHORTFALL.json")
    summary.update(groups={key:{"video_count":len(value),
                   "technical_seconds":float(sum(Decimal(r["technical_seconds"]) for r in value))}
                   for key,value in by_group.items()}, eligible_review_queue_count=0,
                   no_additional_decode=True, physical_duplicate_screen="exact SHA, catalog aliases and upstream archive membership; unresolved recompressions remain on HOLD")
    emit("NEGATIVE_EXPOSURE_SHORTFALL.json",summary)
    emit("NEGATIVE_COHORT_PROPOSAL.json",dict(status="HOLD_NO_COHORT_CHANGE",candidate_ids=proposed,
        released_blind_queue=[],all_sources="NEGATIVE_SOURCE_ELIGIBILITY.csv",
        input_sha256={str(path.relative_to(ROOT)):sha(path) for path in (split_path,m0_path,catalog_path,negative_path)}))
    emit("NEGATIVE_REVIEW_QUEUE.json",dict(status="BLOCKED_BY_PROVENANCE", eligible_to_assign=[],
        pending_after_provenance=[r["video_id"] for r in statuses if
            r["status"]!="EXCLUDED_EXACT_TRAIN_TEST_BINDING" and r["review_evidence"]=="NO_LOCKED_REVIEW_FOUND"],
        reason="Only request new independent review after authority clears the exact source and split."))
    alternatives = doc(WEEK/"v12_4_recovery_closure/RECOVERY_READBACK.json")["media_alternates"]
    gpu = {r["video_id"]:r for r in doc(PRIOR/"raw/INDEPENDENT_DECODER_RESULTS.json")}
    holds = []
    for key in ("VN_NEG_44","VN_NEG_45","VN_NEG_47","VN_NEG_48","VN_NEG_49"):
        sw = doc(PRIOR/f"raw/negative_singlepass/{key}.json")
        hw = gpu[key]
        holds.append(dict(video_id=key,source_sha256=sw["source_sha256"],
            software_frames=sw["decoded_frame_count"],packet_count=sw["packet_count"],
            software_eof_verified=sw["decode_status"]=="TECHNICAL_PASS",software_exit=sw["decoder_exit"],
            hardware_frames=hw["frames"],hardware_exit=hw["exit_code"],
            hardware_terminal_progress=hw["terminal_progress"],known_alternate_distinct_hashes=alternatives.get(key),
            diagnostics=hw["first_diagnostic_lines"] or sw["diagnostics"],
            disposition="BLOCKED_SOURCE_REQUIRED" if key=="VN_NEG_48" else "READY_FOR_AUTHORITY_TECHNICAL_REVIEW",
            change_to_hold=False))
    emit("TECHNICAL_HOLD_DOSSIER.json", holds)
    return summary


def lineage():
    previous = doc(PRIOR/"CHECKPOINT_LINEAGE_FINAL.json")
    base = ROOT/"runs/benchmarks/week5_domain_adaptation"
    strategy = base/"gpu_training/run_replay_20_percent_seed42"
    receipt = doc(strategy/"training_receipt.json")
    locked = doc(strategy/"locked_inputs.json")
    replay = doc(strategy/"replay_selection.json")
    assert receipt["best_checkpoint_sha256"] == previous["Strategy C"]["actual_sha256"]
    assert receipt["baseline_sha256"] == previous["M0"]["actual_sha256"]
    assert all(receipt[key] == value for key,value in locked["expected"].items())
    assert all(r["split"]=="train" for r in replay["selected"])
    picks = {r["image_sha256"] for r in replay["selected"]}
    assert len(picks) == replay["dfire_presentations"]
    manifest_pin = receipt["dataset_sha256"]
    manifest = [str(p.relative_to(ROOT)) for p in sorted(base.glob("*/dataset_manifest.json"))
                if sha(p)==manifest_pin]
    if manifest:
        exact_manifest = doc(ROOT/manifest[0])
        manifest_sections = {key:len(value) for key,value in exact_manifest.items() if isinstance(value,list)}
    else:
        manifest_sections = {}
    selectable = (strategy/"training_receipt.json",strategy/"locked_inputs.json",strategy/"replay_selection.json",
                  strategy/"vn.yaml",strategy/"dfire_eval.yaml",strategy/"fit/args.yaml",strategy/"fit/results.csv")
    config = ROOT/"configs/research/week5_execution_protocol_v2.json"
    previous["Strategy C"].update(
        historical_run_receipt="CHECKPOINT_INITIAL_SEED_CONFIG_AND_REPLAY_BOUND",
        historical_run_files={str(p.relative_to(ROOT)):sha(p) for p in selectable},
        historical_manifest_matches=manifest, historical_manifest_list_counts=manifest_sections,
        locked_historical_dataset_sha256=manifest_pin,
        locked_historical_config_sha256=receipt["config_sha256"],
        current_protocol_candidate={"path":str(config.relative_to(ROOT)),"sha256":sha(config),
                                    "matches_locked_bytes":sha(config)==receipt["config_sha256"]},
        dfire_train_images_per_epoch=replay["dfire_presentations"],vn_train_images_per_epoch=replay["vn_presentations"],
        actual_historical_replay_fraction=replay["actual_replay_fraction"],
        frozen_before_after_match=receipt["frozen_state_before"]==receipt["frozen_state_after"],
        completed_epochs=receipt["epochs_actually_completed"],training_source_commit="NOT_VERIFIED",
        production_training_permit="NOT_VERIFIED")
    source_touch = subprocess.check_output(["git","log","-1","--format=%H","--",
                                            "scripts/run_week5_domain_adaptation.py"],cwd=ROOT,text=True).strip()
    previous["Strategy C"]["latest_source_touch_is_not_training_commit"]=source_touch
    previous["B2"]["reproducible_preflight"]="baselines/train_b2.py; manifest-bound Train and Val; no Test loader or download"
    emit("CHECKPOINT_LINEAGE_FINAL.json",previous)
    groups = rows(PRIOR/"DFIRE_GROUP_DECISIONS.csv")
    assert sum(int(g["member_count"]) for g in groups)==752 and len(groups)==257
    write_csv("DFIRE_GROUP_RIGHTS_DOSSIER.csv",[{**g,
        "supplier_provenance":"Author-linked mirror lineage inherited; per-group source and rights not established",
        "required_authority_receipt":"Group ID, member digest, usage rights, physical source and split authorization",
        "requested_decision":"Keep quarantined unless owner can demonstrate group origin and admissible rights"}
        for g in groups])


def review_and_pts():
    private = Path("D:/week4_private_human_review")
    preserve = doc(PRIOR/"REVIEW_PRESERVATION_RECEIPT.json")
    dbs = {"studio":private/"ground_truth_studio.sqlite3", "m0":private/"m0_error_reviews.sqlite3"}
    prior = {r["database_role"]:r["current_sha256"] for r in preserve["records"]}
    observed = []
    for name, path in dbs.items():
        sidecars = [s for s in ("-wal","-shm","-journal") if Path(str(path)+s).exists()]
        start = sha(path) if path.is_file() and not sidecars else None
        rec = dict(database_role=name, prior_sha256=prior[name], current_sha256=start,
                   same_bytes=bool(start and start==prior[name]), sidecars_present=bool(sidecars))
        if start:
            with closing(sqlite3.connect(path.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
                sql = "SELECT count(*) FROM review_sessions WHERE status='SUBMITTED'" if name=="studio" else "SELECT count(*) FROM revisions"
                rec["count_at_read"]=db.execute(sql).fetchone()[0]
            rec["stable_read"]=start==sha(path) and not any(Path(str(path)+s).exists() for s in ("-wal","-shm","-journal"))
        observed.append(rec)
    pts_audit = private/"m0_pts_approvals.sqlite3"
    audit_count = None
    if pts_audit.is_file() and not any(Path(str(pts_audit)+s).exists() for s in ("-wal","-shm","-journal")):
        with closing(sqlite3.connect(pts_audit.as_uri()+"?mode=ro&immutable=1",uri=True)) as db:
            if db.execute("SELECT 1 FROM sqlite_master WHERE name='approval_audit'").fetchone():
                audit_count=db.execute("SELECT count(*) FROM approval_audit").fetchone()[0]
    env = bool(os.environ.get("GT_M0_PTS_POLICY") and os.environ.get("GT_M0_PTS_POLICY_SHA256"))
    emit("REVIEW_AND_PTS_PREFLIGHT.json",dict(stores=observed,audit_db_exists=pts_audit.is_file(),audit_count=audit_count,
        production_studio_environment_verified=False, policy_present_in_current_shell=env,
        production_import_status="BLOCKED_PENDING_PRODUCTION_PINS_AND_SIGNER_RECEIPT"))
    queue = rows(PRIOR/"ERROR_CATALOG_STATUS.csv")
    write_csv("ERROR_CATALOG_STATUS.csv",queue)
    eligible = [r for r in queue if r["split"]!="test"]
    submitted = [r for r in eligible if int(r["submitted_review_heads"])>0]
    emit("ERROR_CATALOG_CLOSURE.json",dict(total=len(queue),test_audit_only=len(queue)-len(eligible),
        verified=0,positive_eligibility_cases=len(eligible),existing_submitted_non_test_cases=len(submitted),
        locked_submission_rows=sum(int(r["submitted_review_heads"]) for r in queue),
        max_possible_existing_non_test=len(eligible),additional_candidates_lower_bound=50-len(eligible),
        eligible_submission_count_after_approval="UNDETERMINED_PENDING_INDEPENDENCE_PTS_AND_ADJUDICATION",
        mining="NOT_RUN_WITHOUT_SCOPE_PERMIT_AND_QUALIFIED_NON_TEST_SOURCES"))


if __name__ == "__main__":
    summary = negative_sources()
    lineage()
    review_and_pts()
    print(json.dumps(summary,indent=2))
