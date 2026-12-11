"""Collect read-only evidence for the Week 6 V5 review."""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import platform
import subprocess
import sys

import cv2
import yaml

BASE = Path(__file__).resolve().parent
RAW = BASE / "raw"
sys.path.insert(0, str(BASE.parents[3]))
from baselines.baseline_b1 import RuleBasedFireSmokeDetector
from scripts.week6.collect_closure_evidence import dfire
from src.week6_ablation_io import sha256_file

CATALOG = Path("runs/week6_m0_error_catalog_20261206_ebf22804")
PTS = Path("runs/benchmarks/week6_sprint/sprint_20261129_cbb0ad36/error_pts_raw.json")
MT2 = Path("deliverables/week6/mt2_standardized_eval_20261208.json")
MT4 = Path("runs/benchmarks/week5_domain_adaptation/gpu_training")
M0 = Path("runs/detect/runs/benchmarks/yolov8n_seed42/weights/best.pt")
DFIRE_CONFIG = Path("data_dfire.yaml")
VN_SPLIT = Path("datasets/vn_dataset/split_manifest.csv")
V4_PTS_HOLDS = {"ERR_027", "ERR_029", "ERR_031", "ERR_033", "ERR_037", "ERR_039", "ERR_041",
                "ERR_048", "ERR_049", "ERR_051", "ERR_054", "ERR_055", "ERR_056", "ERR_057"}


def records(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, payload):
    with path.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
        handle.write("\n")


def write_csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def catalog():
    rows = records(CATALOG / "human_review_manifest.csv")
    mapping = {row["case_id"]: row for row in records(CATALOG / "candidate_mapping.csv")}
    archive = read_json(PTS)
    provenance = read_json(CATALOG / "provenance_summary.json")
    checkpoint = sha256_file(M0)
    sources = {path: sha256_file(Path(path)) for path in sorted({r["source_video_path"] for r in rows})}
    manifest, worksheet, holds = [], [], []
    for row in rows:
        case = row["case_id"]
        link = mapping[case]
        source = row["source_video_path"]
        frame = row["evidence_frame_path"]
        frame_sha = sha256_file(Path(frame))
        source_match = sources[source] == row["source_video_sha256"]
        frame_match = frame_sha == row["evidence_frame_sha256"]
        m0_match = checkpoint == row["checkpoint_sha256"] == link["new_checkpoint_sha256"]
        if not (source_match and frame_match and m0_match):
            raise ValueError(f"Provenance mismatch: {case}")
        manifest.append(dict(case_id=case, run_id=provenance["run_id"], source_path=source,
                             source_sha256=sources[source], frame_path=frame,
                             frame_sha256=frame_sha, checkpoint_sha256=checkpoint))
        hold = case in V4_PTS_HOLDS
        rank_delta = int(link["delta_frame_vs_pts_rank"])
        if rank_delta or hold:
            source_evidence = archive.get(source, {})
            holds.append(dict(case_id=case, source_path=source, frame_index=link["frame_index_new"],
                              packet_rank=link["pts_packet_rank"], pts=link["pts_seconds"],
                              delta=rank_delta,
                              historical_pts_record=case in source_evidence.get("cases", {}),
                              status="V4_HOLD" if hold else "RANK_DIAGNOSTIC_ONLY"))
        pts = float(row["pts_seconds"])
        worksheet.append(dict(
            case_id=case, split=row["split_at_archive"], status="PENDING_HUMAN_REVIEW",
            source_path=source, source_sha256=sources[source], frame_path=frame,
            frame_sha256=frame_sha, checkpoint_sha256=checkpoint, pts_seconds=pts,
            context_start_sec=max(0, pts - 5), context_end_sec=pts + 5,
            timing_status="HOLD" if hold else "INSPECT_SOURCE_PTS",
            reviewer_id="", review_timestamp_utc="", observed_class="",
            decision="", cause="", evidence_reference="", notes="",
        ))
    write_csv(RAW / "catalog_reconciled_sha_manifest.csv", manifest)
    write_csv(RAW / "catalog_reconciled_pts.csv", holds)
    for reviewer in ("A", "B"):
        write_csv(BASE / f"FAILURE_CATALOG_REVIEWER_{reviewer}_V5.csv", worksheet)
    return dict(candidates=len(rows), sources=len(sources),
                historical_pts_holds=sum(row["status"] == "V4_HOLD" for row in holds),
                packet_rank_deltas=sum(row["delta"] != 0 for row in holds),
                pts_receipt_sha256=sha256_file(PTS), provenance_sha256=sha256_file(CATALOG / "provenance_summary.json"),
                fn_candidates=sum(int(row["fn_candidates_generated"]) for row in records(CATALOG / "fn_candidate_audit.csv")))


def mt2():
    receipt = read_json(MT2)
    rows = []
    for entry in receipt["evaluated_yolo_runs"]:
        ckpt = Path(entry["checkpoint_path"])
        config = ckpt.parent.parent / "args.yaml"
        result = config.with_name("results.csv")
        actual = sha256_file(ckpt)
        if actual != entry["checkpoint_sha256"]:
            raise ValueError(f"MT2 checkpoint changed: {ckpt}")
        args = yaml.safe_load(config.read_text(encoding="utf-8"))
        rows.append({
            "run": ckpt.parent.parent.name, "sha256": actual,
            "config_sha256": sha256_file(config), "results_sha256": sha256_file(result),
            "config": {key: args.get(key) for key in ("data", "seed", "model", "imgsz", "epochs", "batch", "split", "device")},
            "historical_evaluation_sha": receipt["git_sha"], "historical_evaluation_split": entry.get("dataset_split"),
            "training_source_and_dataset_content_sha": "NOT_VERIFIED",
        })

    video = Path("datasets/negative_videos/VN_NEG_03.mp4")
    motion = RuleBasedFireSmokeDetector(use_motion=True)
    static = RuleBasedFireSmokeDetector(use_motion=False)
    assert motion.bg_subtractor is not None and static.bg_subtractor is None
    cap = cv2.VideoCapture(str(video))
    counts = {"motion": 0, "static": 0, "different_output_frames": 0}
    try:
        for _ in range(120):
            ok, frame = cap.read()
            if not ok:
                raise RuntimeError("B1 source ended before 120 frames")
            a = motion.detect(frame.copy())
            b = static.detect(frame.copy())
            counts["motion"] += len(a)
            counts["static"] += len(b)
            counts["different_output_frames"] += int(a != b)
    finally:
        cap.release()
    motion.reset_background()
    return dict(runs=rows, receipt_sha256=sha256_file(MT2), dataset_config_sha256=sha256_file(DFIRE_CONFIG),
                b1=dict(video=str(video), sha256=sha256_file(video), imgsz="source", frames=120,
                        git_sha=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                        cv2=cv2.__version__, first_frame_index=0, counts=counts, scope="MOTION_PATH_SMOKE_ONLY"),
                b2_exists=Path("models/mobilenetv3_b2.pt").is_file())


def mt4():
    rows = []
    for run in sorted(MT4.glob("run_*_seed42")):
        receipt_path = run / "training_receipt.json"
        locked_path = run / "locked_inputs.json"
        receipt = read_json(receipt_path)
        weights = next(run.glob("fit/**/weights/best.pt"), None)
        rows.append(dict(
            run=run.name, receipt_sha256=sha256_file(receipt_path), locked_input_sha256=sha256_file(locked_path),
            checkpoint_sha256=sha256_file(weights) if weights else None,
            recorded_best_sha256=receipt.get("best_checkpoint_sha256"),
            dataset_sha256=receipt.get("dataset_sha256"), config_sha256=receipt.get("config_sha256"),
            source_manifest=receipt.get("training_source_manifest"),
            baseline_sha256=receipt.get("baseline_sha256"),
            frozen_state={key: receipt[key] for key in receipt if "backbone" in key or "digest" in key},
        ))
    replay_path = MT4 / "run_replay_20_percent_seed42/replay_selection.json"
    replay = read_json(replay_path)
    return dict(runs=rows, replay_sha256=sha256_file(replay_path),
                replay={k: v for k, v in replay.items() if k != "selected"},
                replay_selected=len(replay["selected"]),
                replay_selected_splits=dict(Counter(row["split"] for row in replay["selected"])))


def physical():
    declared = records(VN_SPLIT)
    by_video = defaultdict(set)
    groups = defaultdict(set)
    missing = []
    for row in declared:
        by_video[row["video_id"]].add(row["split"])
        image = Path("datasets") / row["relative_path"].replace("\\", "/")
        if image.is_file():
            groups[sha256_file(image)].add(row["split"])
        else:
            missing.append(image.as_posix())
    counts = dict(Counter(row["split"] for row in declared))
    work = BASE / "scratch" / "physical"
    work.mkdir(parents=True, exist_ok=False)
    dfire_summary = dfire(work)
    for artifact in work.glob("*.csv"):
        (RAW / artifact.name).write_bytes(artifact.read_bytes())
    return dict(
        dfire=dfire_summary, vn=dict(manifest_sha256=sha256_file(VN_SPLIT),
                                    declared_split_counts=counts, missing_images=missing,
                                    cross_split_video_ids=[video for video, splits in by_video.items() if len(splits) > 1],
                                    cross_split_byte_groups=sum(len(splits) > 1 for splits in groups.values())),
    )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        result = {"catalog_reconciled": catalog, "mt2": mt2, "mt4": mt4, "physical": physical}[name]()
        write_json(RAW / f"{name}_supplement.json", {
            "run_id": f"{BASE.name}_{name}", "platform": platform.platform(), "result": result,
        })
        print(f"Recorded {name}", flush=True)


