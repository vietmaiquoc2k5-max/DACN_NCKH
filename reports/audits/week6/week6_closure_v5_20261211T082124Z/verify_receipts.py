from pathlib import Path
import csv
import hashlib
import json
import sys

root = Path(sys.argv[1])
raw = root / "raw"

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def verify(condition, reason):
    if not condition:
        raise ValueError(reason)

bench = [json.loads(line) for line in (raw/"benchmark.jsonl").read_text().splitlines()]
source = Path("scripts/week6/run_export_parity_and_bench.py")
verify(hashlib.sha256(source.read_bytes()).hexdigest() == bench[0]["receipt"]["v5_source_sha256"], "Runner digest")
verify(len(bench) == 31, "Replay runs")
for case in bench[1:]:
    m = case["metrics"]
    if case["runner"] == "v4":
        continue
    streams = m["stream_metrics"]
    verify(sum(s["frames_processed"] for s in streams) == m["frames_processed"], "Frame total")
    verify(abs(m["total_fps"] - m["frames_processed"]/m["elapsed_sec"]) < 1e-6, "Total FPS")
    verify(sum(s["dropped_frames"] for s in streams) == m["dropped_frames"], "Drop total")
    verify(m["queue_depth"] <= m["queue_capacity"], "Queue bound")
    verify(sum(s["queued_unprocessed_at_stop"] for s in streams) == m["dropped_frames"], "Cutoff accounting")

gate = read_json(raw/"gate_audit/validation_gate_result.json")
verify(gate["phase_3_eligible"] is False, "Unexpected Gate admission")
with (root/"MT2_EXECUTION_PLAN.csv").open(encoding="utf-8-sig") as handle:
    verify(sum(1 for _ in csv.DictReader(handle)) == 10, "MT2 plan count")
for person in ("A", "B"):
    with (root/f"FAILURE_CATALOG_REVIEWER_{person}_V5.csv").open(encoding="utf-8-sig") as handle:
        review = list(csv.DictReader(handle))
    verify(len(review) == 60, "Catalog worksheet count")
    verify(sum(r["timing_status"] == "HOLD" for r in review) == 14, "Catalog PTS holds")
    verify(all(r["status"] == "PENDING_HUMAN_REVIEW" and not r["reviewer_id"] and not r["decision"] for r in review), "Unsigned pending worksheets")
check = read_json(raw/"export.json")
verify(len(check["parity_results"]) == 4 and all(row["parity_pass_fp32"] for row in check["parity_results"].values()), "CPU parity")
report = read_json(next((raw/"rtsp").rglob("camera_metrics.json")))
verify(len(report["cameras"]) == 4 and report["source_scope"] == "FILE_REPUBLISHED_OVER_LOOPBACK_RTSP", "RTSP test scope")
print("Gate, benchmark accounting, CPU parity, RTSP scope and pending review artifacts reconciled.")

