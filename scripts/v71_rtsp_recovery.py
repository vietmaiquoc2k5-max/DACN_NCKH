"""Loopback fault injection. Only child processes owned by this run are stopped."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import time

import psutil

from src.camera_manager import MultiCameraManager


def wait_until(test, timeout: float = 50) -> None:
    """Poll a measurable condition, failing if recovery is absent."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if test():
            return
        time.sleep(.15)
    raise TimeoutError("RTSP condition not met")


def stop(child: subprocess.Popen) -> None:
    """Close an owned fixture process."""
    if child.poll() is None:
        child.terminate()
        child.wait(timeout=10)


def run(output: Path, server: Path, model: Path, ffmpeg: Path) -> None:
    """Exercise EOF, a stalled publisher and one independent MediaMTX outage."""
    output.mkdir(parents=True, exist_ok=False)
    os.environ.update(FIREWATCH_RTSP_HOSTS="127.0.0.1", OPENCV_FFMPEG_CAPTURE_OPTIONS="rtsp_transport;tcp")
    ports = [19241, 19242]
    for port in ports:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
    urls = [f"rtsp://127.0.0.1:{ports[int(i > 0)]}/cam{i}" for i in range(4)]
    children = []
    receipt = dict(run=output.name, source=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
                   sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (server, model, ffmpeg)},
                   faults=[])
    db = output / "staging.db"
    manager = None
    workers = []

    def launch(args: list) -> subprocess.Popen:
        with (output / f"child-{len(children)}.log").open("wb") as log:
            child = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=log, stderr=log)
        children.append(child)
        return child

    def broker(port: int) -> subprocess.Popen:
        config = output / f"server-{port}.yml"
        if not config.exists():
            config.write_text(f"rtspAddress: 127.0.0.1:{port}\nrtspTransports: [tcp]\n"
                              "rtmp: false\nhls: false\nwebrtc: false\nsrt: false\nmoq: false\n"
                              "paths:\n  all_others:\n")
        child = launch([server, config])
        time.sleep(1)
        assert child.poll() is None
        return child

    def publish(i: int) -> subprocess.Popen:
        return launch([ffmpeg, "-nostdin", "-loglevel", "error", "-re", "-f", "lavfi", "-i",
                       f"testsrc2=size=320x240:rate=12,hue=h={31*i}", "-c:v", "libx264", "-threads", "1",
                       "-preset", "ultrafast", "-tune", "zerolatency", "-g", "12", "-pix_fmt", "yuv420p",
                       "-f", "rtsp", "-rtsp_transport", "tcp", urls[i]])

    try:
        first = broker(ports[0])
        broker(ports[1])
        publishers = [publish(i) for i in range(4)]
        time.sleep(2)
        assert all(child.poll() is None for child in publishers)
        manager = MultiCameraManager(model_path=str(model), db_path=str(db), auto_assign_videos=False)
        ids = [manager.add_camera(f"Fixture {i}", url, source_type="IP_CAMERA", auto_start=True,
                                  inference_fps=6, telegram_enabled=False) for i, url in enumerate(urls)]
        workers = [manager.workers[c] for c in ids]

        def counts() -> list[int]:
            return [w.get_snapshot()["processed_frames"] for w in workers]

        def isolated() -> bool:
            return all(len({id(getattr(w, key)) for w in workers}) == 4 for key in ("tracker", "verifier"))

        wait_until(lambda: min(counts()) >= 12)
        assert isolated()
        for fault in ("publisher_exit", "publisher_stall", "broker_exit"):
            before = counts()
            start = time.monotonic()
            if fault == "publisher_stall":
                psutil.Process(publishers[0].pid).suspend()
            elif fault == "broker_exit":
                stop(first)
            else:
                stop(publishers[0])
            wait_until(lambda: workers[0].get_snapshot()["lifecycle_state"] == "RECONNECTING", 25)
            detected = time.monotonic() - start
            loss = counts()
            time.sleep(2)
            delta = [a-b for a, b in zip(counts()[1:], loss[1:])]
            assert min(delta) > 0
            if fault == "publisher_stall":
                psutil.Process(publishers[0].pid).resume()
            stop(publishers[0])
            if fault == "broker_exit":
                first = broker(ports[0])
            previous = counts()[0]
            restart = time.monotonic()
            publishers[0] = publish(0)
            wait_until(lambda: workers[0].get_snapshot()["lifecycle_state"] == "RUNNING"
                       and counts()[0] >= previous + 6)
            assert isolated()
            receipt["faults"].append(dict(fault=fault, detected_s=detected,
                restart_to_six_frames_s=time.monotonic()-restart, peers_during_loss=delta,
                before=before, after=counts(), distinct_tracker_and_verifier=True))
            print(receipt["faults"][-1], flush=True)
    finally:
        try:
            if manager:
                threads = [t for w in workers for t in (w.thread, w.infer_thread) if t]
                manager.close()
                receipt["live_threads"] = [t.name for t in threads if t.is_alive()]
                with sqlite3.connect(db) as conn:
                    receipt["sqlite"] = conn.execute("pragma integrity_check").fetchone()[0]
        finally:
            for child in reversed(children):
                stop(child)
            receipt["children_stopped"] = all(c.poll() is not None for c in children)
            (output / "recovery.json").write_text(json.dumps(receipt, indent=2)+"\n")
    assert not receipt["live_threads"] and receipt["sqlite"] == "ok" and receipt["children_stopped"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "server", "model", "ffmpeg"):
        parser.add_argument("--"+name, type=Path, required=True)
    run(**vars(parser.parse_args()))
