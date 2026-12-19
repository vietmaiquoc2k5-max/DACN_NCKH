import csv, hashlib, json, subprocess, sys
from pathlib import Path

out=Path(sys.argv[1])
base=Path("reports/audits/week6")
raw=out/"raw"
def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))
def write(path, value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
def git(*args):
    return subprocess.check_output(["git",*args]).decode("utf-8").strip()
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
video_receipt=read(raw/"VIDEO_READONLY_RECEIPT.json")["video"]
bbox=read(raw/"BBOX_PRESERVATION_DELTA.json")
dataset=read(raw/"DATASET_READONLY_RECEIPT.json")
gate_path=Path(video_receipt["gate_receipt"])
gate=read(gate_path)
base_sha="bb7072055a5b462021876469f8862ae67d150eca"
assert git("rev-parse","HEAD")==base_sha
assert gate["validation_gate_status"]=="BLOCKED" and gate["phase_3_eligible"] is False
write(out/"SCIENTIFIC_GATE_BLOCKERS.json",{
    "published_gate_receipt":{"path":gate_path.as_posix(),"commit":git("log","-1","--format=%H","--",gate_path.as_posix()),
                              "git_blob_oid":git("rev-parse",f"HEAD:{gate_path.as_posix()}"),"sha256_worktree":digest(gate_path)},
    "gate_status":gate["validation_gate_status"],"phase_3_eligible":gate["phase_3_eligible"],
    "summary_metrics":gate["summary_metrics"],"published_blockers":gate["active_blockers"],
    "fresh_readonly":{"official_technical_candidate_seconds":video_receipt["official_strict_candidate_seconds"],
                      "official_independent_pairs_with_markers":video_receipt["official_independent_pairs_with_markers"],
                      "canonical_status":"OWNER_APPROVAL_REQUIRED","dedup_status":"PHYSICAL_SOURCE_REVIEW_REQUIRED"},
    "owner_by_blocker":{"canonical_and_rights":"project_owner","independent_review":"reviewer_A_and_reviewer_B",
     "adjudication":"authorized_adjudicator","trust_root":"project_trust_operator","lineage":"project_owner_and_training_operator",
     "protocol_approval":"project_owner","verified_input_receipt_checks":"agent_after_authorized_inputs"},
    "validator_rerun":"NOT_RUN_NO_NEW_ACCEPTED_INPUT", "scientific_phase3":"NOT_RUN"})
lead=read(raw/"PUBLIC_LEAD_RECEIPT.json")
write(out/"HELDOUT_SOURCE_PROPOSAL.json",{
    "approval":"OWNER_APPROVAL_REQUIRED","proposed_split":"held_out_validation","cohort_changes":False,
    "admitted_sources":[],"official_seconds":0,"shortfall_seconds":18000,
    "source_plan_csv_sha256":digest(out/"EXPOSURE_CLOSURE_PLAN.csv"),
    "historical_unadmitted_ledger_seconds":19044.435984,
    "official_strict_unadmitted_candidate_seconds":video_receipt["official_strict_candidate_seconds"],
    "collection_budget": {"target_raw_seconds":23400,"planned_sessions":13,"scene_groups":7,"accepted_fraction_required":18000/23400,
                          "actual_independent_sources_needed":"TBD_AFTER_DURATION_RIGHTS_AND_DUPLICATE_CHECK"},
    "public_lead":lead,
    "gates_before_accepting":["source_rights_and_privacy","immutable_source_sha256","approved_split","physical_and_temporal_dedup","NORMAL_EOF",
                              "native_pts","independent_AB","authorized_adjudication_when_required","trusted_signed_acceptance"]})
cases=[
 ("A","GT video","PARTIAL","VERIFIED","POSITIVE_GT_BLOCKERS.csv; NEGATIVE_GT_BLOCKERS.csv","Canonical, independence, adjudication and signature pending"),
 ("B","Negative exposure","BLOCKED","VERIFIED","HELDOUT_SOURCE_PROPOSAL.json; EXPOSURE_CLOSURE_PLAN.csv","0 / 18000 s accepted; 1197.36 s technically pinned only"),
 ("C","D-Fire and replay","PARTIAL","VERIFIED","DFIRE_CLEAN_DATASET_STATUS.md; REPLAY_LINEAGE_RECEIPT.json","Clean candidate, rights, source isolation and training approval"),
 ("D","Native runtime","PARTIAL","TESTED","NATIVE_BACKEND_REPORT.md; raw/NATIVE_FIXTURE_PARITY.json","CPU FP32 tensor fixture passes; TensorRT environment missing"),
 ("E","Deployment FPS","FAIL","PARTIAL","CPU_GPU_BENCHMARK_REPORT.md","Historical CPU replay below 5 FPS per stream; physical RTSP and strict GPU pending"),
 ("F","M0 50 verified errors","BLOCKED","VERIFIED","ERROR_CATALOG_REVIEW_QUEUE.csv; ERROR_CATALOG_PROVENANCE.md","0 accepted; 22 ready review paths, 38 PTS holds"),
 ("G","Scientific Gate","BLOCKED","VERIFIED","SCIENTIFIC_GATE_BLOCKERS.json","Published receipt fail-closed; no new approved inputs"),
 ("H","Official Validation experiments","NOT_RUN","TESTED","ABLATION_PROTOCOL.md; raw/ABLATION_FIXTURE_RECEIPT.json","Fixture only; official FAR/Recall/Delay blocked")]
with (out/"WEEK6_ACCEPTANCE_MATRIX.csv").open("w",encoding="utf-8",newline="") as stream:
    writer=csv.writer(stream,lineterminator="\n")
    writer.writerow(("workstream","deliverable","acceptance","evidence_class","paths","remaining"))
    writer.writerows(cases)

fixture=r".\.venv\Scripts\python.exe -B -m pytest --noconftest -p no:cacheprovider -q -ra --tb=short tests/test_week6_event_metrics.py tests/test_week4_event_eval.py tests/test_week6_ablation_execution_guard.py tests/test_week6_gate_fail_closed.py tests/test_week6_export_parity_unit.py tests/test_week6_export_safety.py tests/test_week6_m0_catalog_rebuild.py"
prefix=r".\.venv\Scripts\python.exe -B reports/audits/week6/scientific_technical_closure/raw/"
commands={
    "FIXTURE_REGRESSION":fixture,
    "NATIVE_FIXTURE_PARITY":prefix+"native_fixture_probe.py <receipt> (with vendored export_deps on PYTHONPATH)",
    "NATIVE_FIXTURE_PARITY_INITIAL":"Initial native_fixture_probe.py; OpenVINO manifest uses XML stem for BIN",
    "NATIVE_FIXTURE_PARITY_OUTPUT_DISCOVERY":"Second native_fixture_probe.py; discovered multi-output OpenVINO graph",
    "FRESH_DECODE":prefix+"fresh_decode_probe.py <receipt> (VN_NEG_44/45/47/49)",
    "PUBLIC_LEAD":prefix+"public_lead_probe.py <receipt> (original from the Wikimedia file page fetched by curl.exe in isolated temp)",
    "DATASET_READONLY":prefix+"collect_readonly_evidence.py dataset",
    "VIDEO_READONLY":prefix+"collect_readonly_evidence.py video",
    "POSITIVE_PTS_READBACK":prefix+"positive_pts_probe.py",
    "PRESERVATION_EXPOSURE":prefix+"closure_preservation_and_exposure.py <report-dir>",
    "PRESERVATION_EXPOSURE_INTERIM":prefix+"closure_preservation_and_exposure.py <report-dir> (earlier snapshot during concurrent human review)",
    "PRESERVATION_EXPOSURE_INITIAL":"Initial closure_preservation_and_exposure.py detected active reviewer progress; no writes to reviewer store",
    "M0_BLIND_CONTEXT":prefix+"m0_context_probe.py <raw-report-dir>",
    "ABLATION_FIXTURE":prefix+"ablation_fixture_report.py <raw-report-dir>",
    "ABLATION_FIXTURE_INITIAL":"Initial ablation_fixture_report.py import check: missing SciPy; final reused repository exact_poisson_ci",
}
runs=[]
for name,command in commands.items():
    exit_file=raw/f"{name}.exit"
    assert exit_file.is_file(),name
    data=(raw/f"{name}.log").read_text(encoding="utf-8")
    summary=[line for line in data.strip().splitlines() if line.strip()]
    runs.append({"run":name,"command":command,"exit_code":int(exit_file.read_text().strip()),
                 "log":f"raw/{name}.log","last_log_line":summary[-1] if summary else ""})
write(out/"TEST_RECEIPT.json",{"environment":"Windows, Python 3.10.11; pinned CPU vendor backend dependencies where applicable",
                              "fixture_regression":"114 passed in 13.53s","full_regression":"NOT_RUN_NO_PRODUCT_CODE_CHANGES",
                              "scientific_experiments":"NOT_RUN_GATE_BLOCKED","runs":runs})
sources=[
    ".agents/rules/de_cuong_nckh.md","configs/experiments/week6_protocol.yaml","scripts/run_week6_ablation.py",
    "src/video_audit_v2.py","src/week6_event_metrics.py","src/event_eval.py","ground_truth_studio/dfire_rounding.py",
    "ground_truth_studio/independent_review.py","ground_truth_studio/m0_catalog.py","scripts/week6/run_export_parity_and_bench.py",
    gate_path.as_posix(),(base/"v9_2_5_final_closure/WEEK6_REMAINING_BLOCKERS.csv").as_posix(),
    (base/"controlled_remediation_v9_20261218T085833Z/NATIVE_DECODE_RECEIPTS.json").as_posix(),
    (base/"direct_remediation_v9_1_20261218T125000Z/RUN_MANIFEST.json").as_posix(),
    (base/"final_blocker_closure_v3_20261216T155930Z/EXPORT_MANIFEST.json").as_posix(),
]
for file in ["AGENT_TASKS.md","HUMAN_TASKS_VI.md","REMAINING_149_TECHNICAL_TRIAGE.csv","TEST_27_POLICY_PROPOSAL.md"]:
    sources.append((base/"v9_2_5_final_closure"/file).as_posix())
for file in ["test_week6_event_metrics.py","test_week4_event_eval.py","test_week6_ablation_execution_guard.py",
             "test_week6_gate_fail_closed.py","test_week6_export_parity_unit.py","test_week6_export_safety.py","test_week6_m0_catalog_rebuild.py"]:
    sources.append("tests/"+file)
refs=[{"path":p,"commit":git("log","-1","--format=%H","--",p),"git_blob_oid":git("rev-parse","HEAD:"+p),
       "sha256_worktree":digest(Path(p))} for p in sources]
artifacts=[]
for p in sorted(out.rglob("*")):
    if p.is_file() and p.name!="RUN_MANIFEST.json":
        work=p.read_bytes()
        relative=p.as_posix()
        oid=git("hash-object","--path="+relative,"--",relative)
        variants=(work,work.replace(b"\r\n",b"\n"))
        matches=[value for value in variants if subprocess.check_output(["git","hash-object","--no-filters","--stdin"],input=value).decode().strip()==oid]
        assert matches,p
        artifacts.append({"path":relative,"working_sha256":hashlib.sha256(work).hexdigest(),"expected_git_blob_oid":oid,
                          "expected_git_blob_sha256":hashlib.sha256(matches[0]).hexdigest()})
write(out/"RUN_MANIFEST.json",{"scope":"Week 6 Scientific and Technical Blocker Closure","branch":git("branch","--show-current"),
                              "source_head":base_sha,"remote_head_preflight":base_sha,
                              "publication":"AWAITING_EXPLICIT_APPROVAL","protected_state":{"phase_3_eligible":False,
                              "gate":"BLOCKED","runtime_code_changed":False},"source_references":refs,"artifacts":artifacts})
print("Pinned",len(refs),"committed references and",len(artifacts),"publication candidates.")
