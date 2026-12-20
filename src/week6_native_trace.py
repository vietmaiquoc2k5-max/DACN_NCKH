"""Capture paired detector and ByteTrack samples against an approved source clock."""
import json
import re
import subprocess
from dataclasses import replace
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryFile
from threading import Timer

import numpy as np

from src.scientific_gate_scope import digest_file


FRAME = re.compile(r"\bn:\s*(\d+)\s+pts:\s*(-?\d+)\s+pts_time:\S+\s+duration:\s*(\d+).*?\bs:(\d+)x(\d+)\b")
TIME_BASE = re.compile(r"config in time_base:\s*(\d+/\d+)")


def sample_grid(ticks, scale, rate):
    """Take the first actual frame at or after each elapsed sampling boundary."""
    fps = Fraction(str(rate))
    if fps <= 0:
        raise ValueError("Sampling frequency must be positive")
    step = 1 / fps
    next_grid = Fraction(0)
    for tick in ticks:
        elapsed = (tick - ticks[0]) * scale
        if elapsed >= next_grid:
            yield tick
            next_grid = (elapsed // step + 1) * step


def decode_verdict(code, timed_out, warnings, decoded, dimensions, clock, bases):
    ticks, end, scale = clock
    if timed_out or warnings or code:
        return "DECODE_ERROR"
    if len(decoded) < len(ticks):
        return "TRUNCATED_STREAM"
    if (len(decoded) != len(ticks) or bases != {scale}
            or any((n, pts, width, height) != (i, ticks[i], *dimensions)
                   or duration != (ticks[i + 1] if i + 1 < len(ticks) else end) - pts
                   for i, (n, pts, duration, width, height) in enumerate(decoded))):
        return "DECODE_ERROR"
    return "NORMAL_EOF"


def capture_clip(source, source_pin, clock, sample_fps, process_frame, timeout_sec):
    """Verify all decoded bytes and timestamps before publishing sampled detections."""
    source = Path(source)
    if digest_file(source) != source_pin:
        raise ValueError("SOURCE_SHA256_MISMATCH")
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height", "-of", "json", str(source.resolve())],
        capture_output=True, check=True, timeout=min(timeout_sec, 60),
    )
    if probe.stderr:
        raise ValueError("Source probe reported diagnostics")
    stream, = json.loads(probe.stdout)["streams"]
    width, height = stream["width"], stream["height"]
    if min(width, height) < 1:
        raise ValueError("Invalid frame dimensions")
    ticks, end, scale = clock
    selected = set(sample_grid(ticks, scale, sample_fps))
    frames, decoded, bases = [], [], set()
    frame_bytes = width * height * 3
    saw_warning = partial_frame = False
    count = 0
    command = ["ffmpeg", "-nostdin", "-nostats", "-hide_banner", "-loglevel", "level+info",
               "-xerror", "-err_detect", "explode", "-copyts", "-noautorotate", "-i", str(source.resolve()),
               "-map", "0:v:0", "-map_metadata:s:v:0", "-1", "-an", "-sn", "-dn", "-filter_threads", "1",
               "-vf", "format=bgr24,showinfo=checksum=0", "-fps_mode", "passthrough",
               "-threads:v", "1", "-f", "rawvideo", "pipe:1"]
    with TemporaryFile() as diagnostics:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=diagnostics) as decoder:
            def abort():
                if decoder.poll() is None:
                    decoder.kill()

            watch = Timer(timeout_sec, abort)
            watch.start()
            try:
                while data := decoder.stdout.read(frame_bytes):
                    if len(data) != frame_bytes:
                        partial_frame = True
                        break
                    if count < len(ticks) and ticks[count] in selected:
                        image = np.frombuffer(data, dtype=np.uint8).reshape(height, width, 3)
                        pts = ticks[count]
                        raw, tracked = process_frame(image, float((pts - ticks[0]) * scale))
                        frames.append(dict(ordinal=count, pts=pts, raw=raw, tracked=tracked))
                    count += 1
                    if count > len(ticks):
                        abort()
                        break
                code = decoder.wait()
            finally:
                watch.cancel()
                abort()
                watch.join()
        diagnostics.seek(0)
        for data in diagnostics:
            line = data.decode(errors="replace")
            saw_warning |= bool(re.search(r"\[(warning|error|fatal|panic)\]", line))
            if match := FRAME.search(line):
                decoded.append(tuple(map(int, match.groups())))
            if match := TIME_BASE.search(line):
                bases.add(Fraction(match[1]))
    if digest_file(source) != source_pin:
        raise ValueError("SOURCE_CHANGED_DURING_CAPTURE")
    eof = decode_verdict(code, False, saw_warning, decoded, (width, height), clock, bases)
    if partial_frame or count != len(decoded):
        eof = "DECODE_ERROR"
    return dict(source_sha256=source_pin, decoded_frames=count, dropped_frames=max(0, len(ticks) - count),
                decode_errors=int(eof == "DECODE_ERROR"), eof=eof, frames=frames, time_base=str(scale),
                coverage_pts=[ticks[0], end] if eof == "NORMAL_EOF" else None, decoder_exit=code)


def frame_processor(detector, tracker_settings):
    """Keep tracker and feature history local to one source and capture variant."""
    from src.bytetrack_adapter import ByteTrackAdapter
    from src.config import ByteTrackSettings
    from src.detector import InferenceStatus
    from src.temporal_features import TemporalFeatureExtractor
    from src.temporal_verifier import compute_dynamic_feature_score

    tracker = ByteTrackAdapter(ByteTrackSettings(**tracker_settings))
    features = TemporalFeatureExtractor(history_size=12)

    def process(frame, timestamp):
        result = detector.detect_frame_result(frame)
        if result.status != InferenceStatus.COMPLETED or result.detections is None:
            raise RuntimeError(f"Detector failed at {timestamp}: {result.status}")
        raw = [dict(label=box.label, confidence=float(box.confidence), xyxy=list(box.xyxy))
               for box in result.detections]
        tracked = []
        for index, box in enumerate(tracker.update([replace(d) for d in result.detections], frame, strict=True)):
            if box.track_id > 0:
                score = features.update(track_id=box.track_id, frame_bgr=frame, xyxy=box.xyxy,
                                        timestamp_sec=timestamp)
                tracked.append({**raw[index], "track_id": box.track_id,
                                "temporal_score": compute_dynamic_feature_score(score)})
        return raw, tracked

    return process
