import json
import re
import subprocess

import pytest

from scripts.week6 import build_human_review_package as builder
from scripts.week6 import collect_local_closure_evidence as collector
from src import video_audit_v2 as audit


@pytest.fixture
def video(tmp_path, monkeypatch):
    source = tmp_path / "synthetic.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=64x48:rate=10",
                    "-t", "1", "-c:v", "libx264", "-threads", "1", str(source)], check=True, timeout=30)
    monkeypatch.setattr(collector, "ROOT", tmp_path)
    monkeypatch.setattr(builder, "ROOT", tmp_path)
    return source, {"video_id": "SYNTHETIC_ONLY", "relative_path": source.name, "sha256": collector.sha(source)}


def index_artifacts(root):
    (root / "artifact_sha256.txt").write_text("".join(
        f"{collector.sha(path)}  {path.relative_to(root).as_posix()}\n" for path in root.rglob("*") if path.is_file()
    ), encoding="utf-8")


def csv_row(row):
    return {key: "" if value is None else str(value) for key, value in row.items()}


def test_collector_receipt_replays_native_timeline_in_builder(video, tmp_path):
    source, row = video
    out = tmp_path / "audit"
    result = collector.examine_video(row, out, None)
    assert result["audit_status"] == "NORMAL_EOF"
    assert collector.sha(source) == row["sha256"]
    index_artifacts(out)
    evidence = builder.Evidence(out)
    ledger, receipt, ticks = evidence.logs_for(csv_row(result))
    assert ledger.name == "timeline.stdout"
    assert len(ticks) == receipt["ffprobe_nb_read_packets"] == 10
    assert receipt["timestamp_continuity"]["packet_frame_pairs_match"] is True
    assert not receipt["scientific_far_eligible"]
    with pytest.raises(ValueError, match="Inventory disagrees"):
        evidence.logs_for(dict(csv_row(result), duration_seconds="99.0"))
    reused = collector.examine_video(row, tmp_path / "reused", out)
    assert reused["audit_status"] == "NORMAL_EOF"
    assert not (out / "SYNTHETIC_ONLY" / "timeline.stdout").samefile(tmp_path / "reused/SYNTHETIC_ONLY/timeline.stdout")


@pytest.mark.parametrize(("case", "status", "reason"), [
    ("counts-stderr", "NEEDS_REVIEW", "COUNTS_DECODER_OR_PROBE_ERRORS"),
    ("timeline-stderr", "NEEDS_REVIEW", "TIMELINE_DECODER_OR_PROBE_ERRORS"),
    ("ffmpeg-stderr", "NEEDS_REVIEW", "FFMPEG_DECODER_OR_PROBE_ERRORS"),
    ("discontinuity", "NEEDS_REVIEW", "FRAME_TIMELINE_DISCONTINUITY"),
    ("packet-mismatch", "NEEDS_REVIEW", "PACKET_FRAME_TIMELINE_MISMATCH"),
    ("duration-mismatch", "NEEDS_REVIEW", "STREAM_DURATION_TIMELINE_MISMATCH"),
    ("start-mismatch", "NEEDS_REVIEW", "STREAM_START_TIMELINE_MISMATCH"),
    ("missing-progress", "UNKNOWN_EOF", "MISSING_FFMPEG_PROGRESS_END"),
    ("timeout", "NEEDS_REVIEW", "FFMPEG_TIMEOUT"),
    ("mutation", "SOURCE_CHANGED_DURING_AUDIT", "SOURCE_CHANGED_DURING_AUDIT"),
])
def test_collector_cannot_promote_incomplete_raw_evidence(video, tmp_path, monkeypatch, case, status, reason):
    source, row = video
    out = tmp_path / "audit"
    real_run = audit.run_tool

    def inject_fixture(command, folder, name, timeout):
        tool = real_run(command, folder, name, timeout)
        stdout = folder / tool["stdout_path"]
        if case == f"{name}-stderr":
            tool["stderr"] = "unclassified diagnostic\n"
            (folder / tool["stderr_path"]).write_bytes(tool["stderr"].encode())
            assert tool["exit_code"] == 0
        elif name == "timeline" and case in {"discontinuity", "packet-mismatch"}:
            lines = stdout.read_text(encoding="utf-8").splitlines()
            kind = "frame|" if case == "discontinuity" else "packet|"
            first = next(i for i, line in enumerate(lines) if line.startswith(kind))
            lines[first], substitutions = re.subn(r"\|duration=(\d+)", lambda m: f"|duration={int(m[1]) + 1}", lines[first])
            assert substitutions == 1
            stdout.write_text("\n".join(lines), encoding="utf-8")
        elif name == "counts" and case in {"duration-mismatch", "start-mismatch"}:
            raw = json.loads(stdout.read_text(encoding="utf-8"))
            field = "duration_ts" if case == "duration-mismatch" else "start_pts"
            raw["streams"][0][field] = int(raw["streams"][0][field]) + 1
            stdout.write_text(json.dumps(raw), encoding="utf-8")
        elif name == "ffmpeg" and case == "missing-progress":
            stdout.write_text(stdout.read_text(encoding="utf-8").replace("progress=end", "progress=continue"), encoding="utf-8")
        elif name == "ffmpeg" and case == "timeout":
            tool.update(exit_code=None, timed_out=True)
        elif name == "ffmpeg" and case == "mutation":
            with source.open("ab") as stream:
                stream.write(b"source changed after FFmpeg")
        return tool

    monkeypatch.setattr(audit, "run_tool", inject_fixture)
    result = collector.examine_video(row, out, None)
    receipt = json.loads((out / row["video_id"] / "record.json").read_text(encoding="utf-8"))
    assert result["audit_status"] == status
    assert reason in receipt["exclusion_reasons"]
    assert not receipt["technical_eligible"]
    assert not (out / row["video_id"] / "review_preview.jpg").exists()
    if case == "counts-stderr":
        index_artifacts(out)
        evidence = builder.Evidence(out)
        _, parsed, ticks = evidence.logs_for(csv_row(result))
        assert parsed["decode_status"] == "NEEDS_REVIEW" and ticks == []
        with pytest.raises(ValueError, match="Inventory disagrees"):
            evidence.logs_for(dict(csv_row(result), audit_status="NORMAL_EOF"))


def test_package_rejects_legacy_normal_eof_claim(tmp_path):
    index_artifacts(tmp_path)
    with pytest.raises(ValueError, match="Strict EOF receipt required"):
        builder.Evidence(tmp_path).logs_for({"video_id": "SYNTHETIC_ONLY", "audit_status": "NORMAL_EOF"})
