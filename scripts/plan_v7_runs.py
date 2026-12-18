"""Build a non-executable research matrix. Never load data or train models."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def build_plan() -> list[dict]:
    """Resolve protocols into isolated validation plans without authorizing execution."""
    configs = ROOT / "configs"
    week5 = json.loads((configs / "research/week5_execution_protocol_v2.json").read_bytes())
    week6 = json.loads((configs / "research/week6_experiment_plan.json").read_bytes())
    protocol = yaml.safe_load((configs / "experiments/week6_protocol.yaml").read_bytes())
    rows = []

    def add(week: int, model: str, blocker: str, **params: object) -> None:
        config = json.dumps(dict(model=model, week=week, split="val", **params), sort_keys=True)
        digest = hashlib.sha256(config.encode("utf8")).hexdigest()
        rows.append(dict(week=week, model=model, config=config, config_sha256=digest,
                         output_dir=f"week{week}/{digest}", status="BLOCKED", blocker=blocker))

    add(2, "B1", "verified ordered video cohort", motion=True)
    for seed in week5["seeds"]:
        for model in ("yolov8n", "yolo11n", "yolov8s", "yolo11s", "rtdetr-r18", "rtdetr-l"):
            reason = {
                "yolov8n": "B+ approval and fresh preflight",
                "yolo11n": "B+ approval and fresh preflight",
                "rtdetr-r18": "R18 implementation, parent and protocol approval",
                "rtdetr-l": "supplemental only, outside B+",
            }.get(model, "parent and protocol outside B+")
            add(3, model, reason, seed=seed, imgsz=640, epochs=50)
        add(3, "MobileNetV3", "seed control and classification protocol", seed=seed,
            imgsz=224, epochs=15)
        for strategy in week5["strategies"]:
            add(5, strategy, "lineage, pilot and approval", seed=seed,
                imgsz=week5["imgsz"], epochs=week5["epochs"],
                m0_sha256=week5["checkpoint_sha256"],
                replay=week5["replay"] if strategy == "replay_20_percent" else None)
    for pipeline in ("frame_to_event", "temporal"):
        add(4, pipeline, "matched observations, verified GT, gate and approval",
            checkpoint="same frozen selection required")
    for item in week6["ablation_one_factor_matrix"]:
        axis, value = item["axis"], item["value"]
        cfg = item["baseline"].copy()
        if axis == "k_n":
            cfg["k"], cfg["n"] = value
        elif axis in ("conf", "imgsz"):
            cfg[axis] = value
        else:
            raise ValueError(f"Unknown axis {axis}")
        for scope in ("all", "day", "night"):
            add(6, "strategy_c_candidate", "gate, approval and human lighting metadata",
                axis=axis, lighting=scope, detector=cfg,
                checkpoint_sha256=protocol["checkpoints"]["winning_model"]["sha256"])
    if len({r["output_dir"] for r in rows}) != len(rows):
        raise ValueError("Duplicate output plan")
    return rows


def write_plan(directory: Path) -> None:
    """Reserve a new run tree, failing before touching any existing run."""
    rows = build_plan()
    directory.mkdir(parents=True, exist_ok=False)
    for row in rows:
        target = directory / row["output_dir"]
        target.mkdir(parents=True)
        (target / "config.json").write_bytes(row["config"].encode("utf8"))
    with (directory / "EXECUTION_MATRIX.csv").open("x", encoding="utf8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    write_plan(parser.parse_args().directory)
