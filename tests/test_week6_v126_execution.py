"""Native FFmpeg/ByteTrack and independent Test authorization on synthetic inputs."""
import csv
from datetime import datetime, timedelta, timezone
from fractions import Fraction
import json
import shutil
import subprocess
from types import SimpleNamespace

import pytest

from scripts import run_week6_independent_test as independent
from scripts.run_week6_event_validation import SAMPLING, TRACE_SCHEMA, emissions
from src.scientific_gate_scope import SCOPE_SCHEMA, digest_file
from src.trust_verifier import PERMIT_SCHEMA
from src.week6_native_trace import capture_clip, decode_verdict, frame_processor
from test_week6_trust_verifier import _make_trust_env, _sign


def put(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")
    return digest_file(path)


def test_native_capture_real_decode_bytetrack_and_scoring(tmp_path):
    from src.detector import InferenceStatus
    from src.temporal_verifier import DetectionBox

    assert shutil.which("ffmpeg") and shutil.which("ffprobe")
    source = tmp_path / "fixture.mov"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                    "testsrc2=size=64x48:rate=5:duration=2", "-c:v", "mpeg4",
                    "-video_track_timescale", "1000", str(source)], check=True, timeout=20)
    clock = (list(range(0, 2000, 200)), 2000, Fraction(1, 1000))

    class FixtureDetector:
        calls = 0

        def detect_frame_result(self, image):
            assert image.shape == (48, 64, 3)
            self.calls += 1
            return SimpleNamespace(status=InferenceStatus.COMPLETED,
                detections=[DetectionBox(1, "FIRE", .95, (10, 12, 45, 38), (.4,.5,.5,.5))])

    detector = FixtureDetector()
    first = capture_clip(source, digest_file(source), clock, 2, frame_processor(detector, {}), 20)
    second = capture_clip(source, digest_file(source), clock, 2, frame_processor(detector, {}), 20)
    assert first["eof"] == second["eof"] == "NORMAL_EOF"
    assert first["decoded_frames"] == 10 and first["dropped_frames"] == 0
    assert detector.calls == 8
    assert [r["ordinal"] for r in first["frames"]] == [0,3,5,8]
    assert [r["pts"] for r in first["frames"]] == [0,600,1000,1600]
    assert first["frames"] == second["frames"]
    assert first["frames"][0]["tracked"][0]["track_id"] == 1
    first["stratum"] = "UNKNOWN"
    scored = emissions({"imgsz":640,"k":1,"n":1,"conf":.5}, {"P":first},
                       {"P":[{"label":"FIRE","intervals_pts":[[0,2000]]}]},
                       {"sample_fps":2,"event_policy":{"feature_threshold":0,"merge_gap_sec":2,"cooldown_sec":0}},
                       {"P":clock})
    assert scored["baseline"]["metrics"]["event_recall"] == 1
    assert scored["temporal"]["metrics"]["far_per_hour"] is None
    with pytest.raises(ValueError, match="SOURCE_SHA256_MISMATCH"):
        capture_clip(source, "0"*64, clock, 2, frame_processor(detector, {}), 20)
    rows = [(0,0,200,64,48)]
    assert decode_verdict(0,False,False,rows,(64,48),clock,{clock[2]}) == "TRUNCATED_STREAM"
    assert decode_verdict(1,False,True,rows,(64,48),clock,{clock[2]}) == "DECODE_ERROR"


def test_official_capture_stops_before_loading_checkpoint(tmp_path):
    from scripts.run_week6_event_validation import run

    operator = tmp_path / "operator.json"
    put(operator, {"schema":"firewatch-operator-scope-v1","artifact_paths": {},
        "trust_root_path":str(tmp_path/"missing"),"bundle_path":str(tmp_path/"missing"),
        "scope_path":str(tmp_path/"missing"),"scope_sha256":"0"*64,"trust_root_sha256":"0"*64})
    out = tmp_path / "trace.json"
    with pytest.raises(PermissionError, match="Scientific Gate blocked"):
        run(operator, out, "capture")
    assert not out.exists()


def test_pinned_checkpoint_capture_real_detector(tmp_path):
    import torch
    from ultralytics.nn.tasks import DetectionModel
    from scripts.run_week6_event_validation import load_or_capture_trace, score_variant

    torch.set_num_threads(2)
    model = DetectionModel("yolov8n.yaml", nc=2, verbose=False)
    model.names = {0: "smoke", 1: "fire"}
    paths = {key:tmp_path / key.replace(":", "-") for key in
             ("source:P","timeline:P","checkpoint:strategy_c","experiment_config","event_plan")}
    paths["source:P"] = tmp_path / "real-detector.mov"
    paths["checkpoint:strategy_c"] = tmp_path / "synthetic-weights.pt"
    torch.save({"model": model}, paths["checkpoint:strategy_c"])
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                    "color=size=64x64:rate=2:duration=1", "-c:v", "mpeg4",
                    "-video_track_timescale", "1000", str(paths["source:P"])], check=True, timeout=20)
    source = digest_file(paths["source:P"])
    timeline_pin = put(paths["timeline:P"], dict(source_sha256=source,frame_pts=[0,500],end_pts=1000,time_base=[1,1000]))
    config = {"imgsz":64,"conf":.8,"k":1,"n":1}
    plan = dict(split="validation",sample_fps=2,variants={"fixture":config},event_policy={
        "feature_threshold":0,"merge_gap_sec":1,"cooldown_sec":0})
    pins = {"event_plan":put(paths["event_plan"],plan),
            "checkpoint:strategy_c":digest_file(paths["checkpoint:strategy_c"]),
            "experiment_config":put(paths["experiment_config"],{"native_trace_capture":{
                "class_mapping":{0:"SMOKE",1:"FIRE"},"device":"cpu","decode_timeout_sec":20,
                "confidence_floor":.8,"nms_iou":.45,"bytetrack":{}}})}
    event = dict(video_id="P",label="FIRE",intervals_pts=[[0,1000]])
    gate = dict(artifact_sha256=pins,canonical_media={"P":dict(source_sha256=source,timeline_sha256=timeline_pin)},
        positive_events={"E":event},negative_windows_pts={},scope_payload_sha256="fixture",permit_id="fixture")
    trace_file = tmp_path/"raw-trace.json"
    result, trace_pin = load_or_capture_trace(paths,gate,plan,"validation",trace_file)
    assert trace_pin == digest_file(trace_file)
    clip = result["captures"]["64"]["P"]
    assert result["checkpoint_sha256"] == pins["checkpoint:strategy_c"]
    assert [r["pts"] for r in clip["frames"]] == [0,500]
    assert clip["decoded_frames"] == 2 and clip["eof"] == "NORMAL_EOF"
    scored = score_variant(config,result,paths,gate,plan,{"P":([0,500],1000,Fraction(1,1000))},{"P":[event]})
    assert scored["coverage"]["complete_paired_video_ids"] == ["P"]


def test_independent_test_signed_fixture_and_wrong_scope(tmp_path, monkeypatch):
    root, _, keys = _make_trust_env(tmp_path / "trust")
    root_pin = digest_file(root)
    val_operator = tmp_path / "val-operator.json"
    put(val_operator, {"trust_root_sha256":root_pin})
    paths, pins = {}, {}

    def artifact(key, payload):
        filename = tmp_path / key.replace(":","-")
        paths[key] = filename
        pins[key] = put(filename, payload)

    rule = {"min_far_reduction": .50, "max_event_recall_loss": .05, "max_mean_delay_sec": 10}
    variant = {"imgsz":640,"conf":.4,"k":1,"n":1}
    plan = dict(sample_fps=1, event_policy={"merge_gap_sec":1,"feature_threshold":0,"cooldown_sec":0},
                variants={"v":variant}, selection_rule=rule)
    artifact("split_registry", {"sources":[
        dict(video_id="TRAIN",split="train",source_sha256="a"*64,physical_source_group="train-camera",provenance_verified=True),
        dict(video_id="VAL",split="validation",source_sha256="b"*64,physical_source_group="val-camera",provenance_verified=True),
    ]})
    for key in ("dataset_manifest","experiment_config","checkpoint:m0","checkpoint:strategy_c"):
        artifact(key, {"fixture":key})
    artifact("source:T", {"synthetic":True})
    source = pins.pop("source:T")
    artifact("timeline:T", dict(source_sha256=source,frame_pts=[0,1,2],end_pts=3,time_base=[1,1]))
    media = {"T":dict(source_sha256=source,timeline_sha256=pins.pop("timeline:T"))}
    registry = json.loads(paths["split_registry"].read_bytes())
    registry["sources"].append(dict(video_id="T",split="test",source_sha256=source,
                                    physical_source_group="test-camera",provenance_verified=True))
    artifact("split_registry", registry)
    val_plan = tmp_path/"val-plan"
    val_pins = {**pins, "event_plan":put(val_plan,{**plan,"split":"validation"})}
    validation = dict(artifact_sha256=val_pins,canonical_media={"VAL":{"source_sha256":"b"*64}},
                      scope_payload_sha256="c"*64,permit_id="validation-fixture")
    monkeypatch.setattr(independent,"authorization",lambda _: ({"event_plan":val_plan},validation,"unused"))
    artifact("event_plan", {**plan,"split":"test"})
    artifact("op_lock", dict(split="validation",action="select-op",operating_point_locked=True,selected="v",
        selection_rule=rule, selected_config=variant,artifact_sha256=val_pins,
        scope_payload_sha256="c"*64,permit_id="validation-fixture",variants={"v":{
            "baseline":{"metrics":{"event_recall":1.0}},"temporal":{"metrics":{
                "event_recall":1.0,"mean_delay_sec":1.0,"far_per_hour":0.0}},
            "comparison":{"far_reduction_fraction":1.0}}}))
    artifact("event_frames",dict(schema=TRACE_SCHEMA,split="test",sample_fps=1,sampling_policy=SAMPLING,
        checkpoint_sha256=pins["checkpoint:strategy_c"],config_sha256=pins["experiment_config"],
        event_plan_sha256=pins["event_plan"],capture_confidence={"640":.1},
        captures={"640":{"T":dict(source_sha256=source,stratum="UNKNOWN",decode_errors=0,dropped_frames=0,
            decoded_frames=3,eof="NORMAL_EOF",time_base="1",coverage_pts=[0,3],frames=[
                dict(pts=i,ordinal=i,raw=[{"label":"FIRE","confidence":.8}],
                     tracked=[{"label":"FIRE","confidence":.8,"track_id":1,"temporal_score":1.0}])
                for i in range(3)])}}))
    scope = _sign(keys,"kid_owner",dict(schema=SCOPE_SCHEMA,split="test",trust_root_sha256=root_pin,
        validation_scope_payload_sha256="c"*64,media=media,artifacts=pins,negative_cohort={},
        positive_events={"E":{"video_id":"T","label":"FIRE","intervals_pts":[[0,3]]}}))
    scope_path, bundle_path, operator = (tmp_path / part for part in ("scope","bundle","test-operator"))
    scope_pin = put(scope_path,scope)
    scope_hash = scope["payload_sha256"]
    shared = {"video_id":"T",**media["T"],"event_id":"E","scope_payload_sha256":scope_hash,
        "blind_attestation":True,"full_view_attestation":True,"decision":"FIRE","intervals_pts":[[0,3]],"revision":1}
    bundle = dict(scope_payload_sha256=scope_hash,canonical_sources={"T":_sign(keys,"kid_owner",
        {"video_id":"T",**media["T"],"split":"test","eof_status":"NORMAL_EOF","privacy_cleared":True,
         "rights_verified":True})},negative_reviews={},positive_reviews={"E":{
        f"reviewer_{slot}_receipt":_sign(keys,f"kid_rev_{slot}",{**shared,"review_id":slot,
            "reviewer_actor_id":keys[f"kid_rev_{slot}"][2],"reviewer_slot":role,"review_statement_sha256":"d"*64})
        for slot,role in (("a","annotator_01"),("b","annotator_02"))}})
    permit = dict(permit_id="test-fixture",operation="phase3_independent_test",split="test",
        scope_payload_sha256=scope_hash,expires_utc=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat(),
        checkpoint_sha256=pins["checkpoint:strategy_c"],dataset_manifest_sha256=pins["dataset_manifest"],
        config_sha256=pins["experiment_config"])
    bundle["phase3_permit"] = _sign(keys,"kid_permit",permit,schema=PERMIT_SCHEMA)
    put(bundle_path,bundle)
    put(operator,dict(schema="firewatch-independent-test-operator-v1", trust_root_path=str(root),
        trust_root_sha256=root_pin,scope_path=str(scope_path),scope_sha256=scope_pin,bundle_path=str(bundle_path),
        artifact_paths={k:str(v) for k,v in paths.items()}))
    report_path = tmp_path/"report"
    result = independent.run(val_operator,operator,report_path)
    metrics = result["variants"]["v"]["temporal"]["metrics"]
    assert metrics["far_per_hour"] is None and metrics["event_f1"] == 1 and metrics["p95_delay_sec"] == 0
    plot = tmp_path/"plot.png"
    independent.run(val_operator,operator,plot,action="plot",report=report_path,report_pin=digest_file(report_path))
    assert plot.read_bytes().startswith(b"\x89PNG")
    bundle["phase3_permit"] = _sign(keys,"kid_permit",{**permit,"split":"validation"},schema=PERMIT_SCHEMA)
    put(bundle_path,bundle)
    paths["source:T"].unlink()
    with pytest.raises(PermissionError, match="PERMIT_SCIENTIFIC_SCOPE_MISMATCH"):
        independent.run(val_operator,operator,tmp_path/"blocked")
    assert not (tmp_path/"blocked").exists()
    registry["sources"][-1]["physical_source_group"] = "val-camera"
    with pytest.raises(PermissionError, match="Cross-split"):
        independent.check_independence(registry,validation["canonical_media"],media)


@pytest.mark.parametrize("materialized", [False, True], ids=["split-first", "materialized-yolo"])
def test_b2_manifest_uses_val_and_requires_permit(tmp_path, monkeypatch, materialized):
    from PIL import Image
    from baselines.baseline_b2_mobilenet import DFireClassificationDataset
    from baselines.train_b2 import train_baseline_b2, validate_b2_input

    rows = []
    for split, color in (("train","red"),("val","gray")):
        image, label = f"{split}/images/a.png", f"{split}/labels/a.txt"
        image_path = tmp_path / (f"images/{split}/a.png" if materialized else image)
        label_path = tmp_path / (f"labels/{split}/a.txt" if materialized else label)
        for path in (image_path,label_path):
            path.parent.mkdir(parents=True,exist_ok=True)
        Image.new("RGB",(12,12),color).save(image_path)
        label_path.write_text("1 .5 .5 .5 .5\n" if split=="train" else "")
        rows.append(dict(original_split=split,image=image,label=label,image_sha256=digest_file(image_path),
                         proposed_label_sha256=digest_file(label_path),pixel_sha256=digest_file(image_path)))
    manifest = tmp_path/"manifest.csv"
    with manifest.open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    folders = validate_b2_input(tmp_path,manifest)
    assert DFireClassificationDataset(*folders["train"])[0][1].tolist() == [0,1]
    assert DFireClassificationDataset(*folders["val"])[0][1].tolist() == [0,0]
    label_path.write_text("0 .5 .5 .5 .5\n")
    with pytest.raises(ValueError,match="bytes do not match"):
        validate_b2_input(tmp_path,manifest)
    monkeypatch.delenv("FIREWATCH_TRAINING_PERMIT",raising=False)
    with pytest.raises(PermissionError,match="operator-pinned"):
        train_baseline_b2(str(tmp_path),output_model=str(tmp_path/"b2.pt"),dataset_manifest=manifest,
                          initial_weights=tmp_path/"missing.pt")
    assert not (tmp_path/"b2.pt").exists()
