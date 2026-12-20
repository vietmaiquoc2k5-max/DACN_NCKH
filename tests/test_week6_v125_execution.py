from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from types import SimpleNamespace

import pytest

from ground_truth_studio import m0_pts_approval as pts
from scripts.run_week6_event_validation import emissions, sample_grid, select_operating_point
from src.trust_verifier import TRUST_ROOT_SCHEMA, generate_ed25519_keypair, sign_payload


def put(path, payload):
    path.write_bytes(json.dumps(payload).encode())
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_pts_approval_checks_signature_source_scope_and_replay(tmp_path, monkeypatch):
    ledger = tmp_path / "ledger.csv"
    ledger.write_text("case_id,video_id,split,source_sha256,archived_frame,archived_pts_s,"
                      "proposed_native_pts_s,evidence_frame_sha256\nERR_001,N,test,P,2,1.0,1.04,F\n")
    private, public = generate_ed25519_keypair()
    root = tmp_path / "root.json"
    pin = put(root, {"schema": TRUST_ROOT_SCHEMA, "environment": "production", "keys": [
        {"role": "pts_approver","actor_id":"fixture","key_id":"fixture","public_key_pem":public.decode()}
    ]})
    config = dict(ledger_path=str(ledger),ledger_sha256=hashlib.sha256(ledger.read_bytes()).hexdigest(),
                  trust_root_path=str(root),trust_root_sha256=pin)
    source = dict(pts_hold=True,source_video_sha256="P",video_id="N",split_at_archive="test",frame_index="2",
                  evidence_frame_sha256="F",pts_seconds="1.0")
    cases = {"ERR_001":source}

    def sign(**fields):
        payload = dict(kind=pts.KIND,ledger_sha256=config["ledger_sha256"],approved_case_ids=["ERR_001"])
        return sign_payload({**payload, **fields},private_key_pem=private,key_id="fixture",role="pts_approver",
                            actor_id="fixture",signed_utc=datetime.now(timezone.utc).isoformat())
    receipt = sign()
    repository = SimpleNamespace(actor=lambda *_: {"id":"admin"}, settings=SimpleNamespace(private=tmp_path))
    monkeypatch.setattr(pts,"policy",lambda:config)
    assert pts.effective_cases(repository,cases)["ERR_001"]["pts_hold"]
    incorrect = {**receipt,"signature_b64":"AA=="}
    with pytest.raises(PermissionError,match="INVALID_SIGNATURE"):
        pts.import_receipt(repository,"token",cases,incorrect,config)
    with pytest.raises(PermissionError,match="scope or case set"):
        pts.import_receipt(repository,"token",cases,sign(approved_case_ids=["ERR_002"]),config)
    with pytest.raises(ValueError,match="evidence mismatch"):
        pts.import_receipt(repository,"token",{"ERR_001":{**source,"source_video_sha256":"different"}},receipt,config)
    assert pts.import_receipt(repository,"token",cases,receipt,config)==["ERR_001"]
    with pytest.raises(ValueError,match="replay"):
        pts.import_receipt(repository,"token",cases,receipt,config)
    effective = pts.effective_cases(repository,cases)["ERR_001"]
    assert effective["approved_native_pts_s"]=="1.04"
    assert effective["split_at_archive"]=="test"
    assert source["pts_hold"]


def test_native_pts_coverage_and_zero_exposure():
    ticks = [100, 105, 115, 120]
    clock = (ticks,125,Fraction(1,10))
    assert list(sample_grid(ticks, clock[2], 1)) == [100,115,120]
    clip = {"stratum":"UNKNOWN","decode_errors":0,"dropped_frames":0,"decoded_frames":len(ticks),
            "eof":"NORMAL_EOF","frames":[{"pts":p,"raw":[],"tracked":[]} for p in (100,115,120)]}
    plan = {"sample_fps":1,"event_policy":{"merge_gap_sec":2,"feature_threshold":.02,"cooldown_sec":5}}
    config = {"imgsz":640,"k":3,"n":8,"conf":.35}
    ground = {"P":[{"label":"FIRE","intervals_pts":[[100,115]]}]}
    result = emissions(config,{"P":clip},ground,plan,{"P":clock})
    assert result["baseline"]["metrics"]["far_per_hour"] is None
    assert select_operating_point({"v":result},{"min_far_reduction":.5,"max_event_recall_loss":.05,
                                                  "max_mean_delay_sec":10}) is None
    with pytest.raises(ValueError,match="misaligned native PTS"):
        emissions(config,{"P":{**clip,"frames":clip["frames"][:-1]}},ground,plan,{"P":clock})
    with pytest.raises(ValueError,match="Incomplete full-duration"):
        emissions(config,{"P":{**clip,"decode_errors":1}},ground,plan,{"P":clock})


def test_selection_rule_applies_before_lock():
    result = {"baseline":{"metrics":{"event_recall":1.0}},
              "temporal":{"metrics":{"event_recall":1.0,"far_per_hour":1.0,"mean_delay_sec":2.0}},
              "comparison":{"far_reduction_fraction":.6}}
    rule = {"min_far_reduction":.5,"max_event_recall_loss":.05,"max_mean_delay_sec":10}
    assert select_operating_point({"b":result,"a":result},rule)=="a"

