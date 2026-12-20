"""Record an isolated Chrome instrumentation view of four live synthetic FireWatch workers."""
from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import time
from urllib.request import urlopen

import numpy as np
from websockets.sync.client import connect

from scripts.v71_rtsp_recovery import stop, wait_until
from src.camera_manager import MultiCameraManager, DetectionBox
from src.detector import DetectionResult, InferenceStatus


class Fixture:
    """Inject only synthetic box predictions. Real workers handle tracking and events."""
    model_loaded = True
    enabled = False

    def get_model_info(self) -> dict:
        return dict(loaded=True, path="fixture", names=["smoke", "fire"])

    def detect_frame_result(self, frame: np.ndarray, **kwargs) -> DetectionResult:
        h, w = frame.shape[:2]
        boxes = [DetectionBox(1, "FIRE", .91, (w//4, h//4, 3*w//4, 3*h//4),
                              (.5, .5, .5, .5))] if self.enabled else []
        return DetectionResult(InferenceStatus.COMPLETED, boxes, 0.)


PAGE = """<style>
body{background:#091527;color:#edf6ff;font:20px Segoe UI;margin:24px 32px}
b{color:#64e6d1}strong{color:#ffb15d}header{font-size:25px;margin-bottom:20px}
main{display:grid;grid-template-columns:400px 400px 1fr;gap:16px}
section,aside{background:#13263f;border-radius:12px;padding:12px}
aside{grid-column:3;grid-row:1/3;padding:20px;line-height:1.55}
img{width:376px;height:210px;object-fit:contain;background:#050c17;display:block;margin:8px 0}
small{font:16px Consolas;color:#b7cbe0}footer{margin-top:14px;color:#ffbf7e}
</style><header><b>FIREWATCH</b> &nbsp; / &nbsp; Bảng giám sát thử nghiệm &nbsp; · &nbsp;
4 RTSP tổng hợp &nbsp; &nbsp; <strong id="clock"></strong></header>
<main>""" + "".join(f'<section><b id="name{i}"></b><img id="img{i}"><small id="stat{i}"></small></section>'
                    for i in range(4)) + """<aside><b id="phase"></b><p id="hint"></p>
<hr><b>Lịch sử SQLite</b><p id="rows"></p><small id="events"></small></aside></main>
<footer>FIXTURE &nbsp; / &nbsp; Box và confidence giả lập · Tracker, xác minh thời gian và SQLite chạy thật · Tắt gửi ra ngoài</footer>"""

DRAW = """async d=>{
 const start=performance.now(),put=(id,s)=>document.getElementById(id).innerText=s;
 for(const k of ['clock','phase','hint','rows','events'])put(k,d[k]);
 await Promise.all(d.cams.map(async(c,i)=>{
 put('name'+i,c.name);put('stat'+i,c.stat);
 const img=document.getElementById('img'+i);
 if(c.jpeg){img.src='data:image/jpeg;base64,'+c.jpeg;await img.decode()}else img.removeAttribute('src');
 }));
 await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 return performance.now()-start
}"""


def run(args: argparse.Namespace) -> None:
    """Start only child publishers on loopback and record their browser view."""
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    server, chrome = args.server.resolve(), args.chrome.resolve()
    os.chdir(out)
    os.environ.update(FIREWATCH_RTSP_HOSTS="127.0.0.1", TELEGRAM_ENABLED="false",
                      OPENCV_FFMPEG_CAPTURE_OPTIONS="rtsp_transport;tcp")
    port = 19483
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", port))
    children = []
    manager = encoder = None

    def launch(cmd: list) -> subprocess.Popen:
        child = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
        children.append(child)
        return child

    urls = [f"rtsp://127.0.0.1:{port}/cam{i}" for i in range(4)]

    def publish(i: int) -> subprocess.Popen:
        return launch(["ffmpeg", "-re", "-f", "lavfi", "-i",
                       f"testsrc2=size=480x270:rate=10,hue=h={55*i}", "-c:v", "libx264", "-threads", "1",
                       "-preset", "ultrafast", "-tune", "zerolatency", "-g", "10", "-f", "rtsp",
                       "-rtsp_transport", "tcp", urls[i]])

    try:
        Path("server.yml").write_text(f"rtspAddress: 127.0.0.1:{port}\nrtspTransports: [tcp]\n"
                                      "rtmp: false\nhls: false\nwebrtc: false\nsrt: false\nmoq: false\npaths:\n  all_others:\n")
        broker = launch([server, "server.yml"])
        time.sleep(1)
        assert broker.poll() is None
        publishers = [publish(i) for i in range(4)]
        launch([chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--disable-background-networking",
                "--remote-debugging-port=0", f"--user-data-dir={out / 'profile'}", "about:blank"])
        marker = Path("profile/DevToolsActivePort")
        wait_until(marker.exists, 15)
        debug = int(marker.read_text().splitlines()[0])
        with urlopen(f"http://127.0.0.1:{debug}/json/list", timeout=3) as response:
            ws = next(tab["webSocketDebuggerUrl"] for tab in json.load(response) if tab["type"] == "page")
        with connect(ws, max_size=8000000) as client:
            def call(method: str, **params) -> dict:
                client.send(json.dumps(dict(id=1, method=method, params=params)))
                while True:
                    message = json.loads(client.recv(timeout=8))
                    if message.get("id") == 1:
                        return message["result"]

            call("Emulation.setDeviceMetricsOverride", width=1280, height=760, deviceScaleFactor=1, mobile=False)
            call("Runtime.evaluate", expression="document.body.innerHTML="+json.dumps(PAGE))
            detector = Fixture()
            manager = MultiCameraManager(detector=detector, db_path=str(out/"demo.db"), auto_assign_videos=False)
            manager.settings.mute_audio = True
            ids = [manager.add_camera(f"Fixture {i}", url, source_type="IP_CAMERA", auto_start=False,
                                      inference_fps=3, telegram_enabled=False) for i, url in enumerate(urls)]
            workers = [manager.workers[c] for c in ids]
            for w in workers:
                w.notification_manager = None
            encoder = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-f", "image2pipe", "-framerate", "4",
                                        "-vcodec", "mjpeg", "-i", "-", "-c:v", "libx264", "-threads", "3",
                                        "-pix_fmt", "yuv420p", "-crf", "26", "-movflags", "+faststart", "demo.mp4"],
                                       stdin=subprocess.PIPE)
            db = sqlite3.connect("demo.db")
            stages, levels, life = [], set(), set()
            render, latency, seen = [], [], [set() for _ in ids]
            start = time.monotonic()
            for tick in range(4*args.seconds):
                time.sleep(max(0, start + tick/4 - time.monotonic()))
                t = tick/4
                if tick == 24:
                    for cid in ids:
                        manager.start_camera(cid)
                if tick == 4*85:
                    stop(publishers[0])
                if tick == 4*107:
                    publishers[0] = publish(0)
                if tick == 4*112:
                    manager.reconnect_camera(ids[0])
                detector.enabled = 30 <= t < 43 or 145 <= t < 157
                manager.set_displayed_cameras(ids, "demo")
                cams, stamps = [], []
                for i, worker in enumerate(workers):
                    s = worker.get_snapshot()
                    with worker.lock:
                        fid = s["display_frame_id"]
                        stamp = None
                        if fid is not None and fid == worker._encoded_frame_id and fid not in seen[i]:
                            stamp = worker._encoded_ai_at or (worker.latest_capture_monotonic if fid == worker.frame_count else None)
                    if stamp and s["jpeg_b64"]:
                        stamps.append(stamp)
                        seen[i].add(fid)
                    levels.add(s["alert_level"])
                    life.add(s["lifecycle_state"])
                    cams.append(dict(name=f'{ids[i]}   /   {s["lifecycle_state"]}', jpeg=s["jpeg_b64"],
                                     stat=f'{s["alert_level"]}  |  boxes {s["box_count"]}  |  frames {s["processed_frames"]}'))
                rows = db.execute("SELECT id,camera_name,label,confidence FROM alert_logs ORDER BY id DESC LIMIT 5").fetchall()
                phase, hint = next((title, desc) for end, title, desc in [
                    (6, "01   Khởi tạo", "FireWatch đã mở DB riêng. Bốn camera đang chờ lệnh Connect."),
                    (30, "02   Connect × 4", "Bốn worker nhận video từ MediaMTX. Mỗi luồng có tracker và bộ xác minh riêng."),
                    (43, "03   Box giả lập", "Fixture đưa box FIRE 0,91 vào tracker. Theo dõi SUSPECT và FIRE sau xác minh."),
                    (85, "04   Cảnh báo cục bộ", "Đọc lịch sử từ bảng alert_logs. Một box trên một frame chưa đủ để kết luận có cháy."),
                    (107, "05   Ngắt nguồn", "Đã dừng bộ phát RTSP đầu tiên. Quan sát trạng thái kết nối và bộ đếm của ba luồng còn lại."),
                    (145, "06   Phát lại RTSP", "Bộ phát đầu tiên đã khởi động lại. Theo dõi số frame sau khi kết nối lại."),
                    (157, "07   Kiểm tra lần hai", "Bật lại box giả lập sau gián đoạn. Cảnh báo chỉ hiển thị tại máy thử."),
                    (301, "08   Đối chiếu", "Lịch sử vẫn còn khi box biến mất. Chưa đo độ chính xác hoặc thời gian nhận ảnh trên điện thoại.")
                ] if t < end)
                payload = dict(cams=cams, phase=phase, hint=hint, clock=f"{int(t)//60:02}:{int(t)%60:02}",
                               rows="\n".join(f"#{r[0]}   {r[1]}   {r[2]}   {r[3]:.2f}" for r in rows) or "Chưa có sự kiện",
                               events="Đã quan sát\n"+" · ".join(sorted(levels)))
                result = call("Runtime.evaluate", expression="("+DRAW+")("+json.dumps(payload)+")",
                              awaitPromise=True, returnByValue=True)
                render.append(result["result"]["value"])
                now = time.monotonic()
                latency.extend((now-stamp)*1000 for stamp in stamps)
                jpeg = base64.b64decode(call("Page.captureScreenshot", format="jpeg", quality=83)["data"])
                encoder.stdin.write(jpeg)
                if tick % 20 == 0:
                    stages.append([t, cams[0]["name"], [c["stat"] for c in cams], len(rows)])
                    print(stages[-1], flush=True)
            db.close()
            assert "SUSPECT" in levels and "FIRE" in levels and rows
            assert "RECONNECTING" in life and workers[0].get_snapshot()["lifecycle_state"] == "RUNNING"
            assert all(w.get_snapshot()["processed_frames"] > 0 for w in workers)
            encoder.stdin.close()
            assert encoder.wait(timeout=30) == 0
            receipt = dict(synthetic=True, detector="mock", seconds=args.seconds, elapsed=time.monotonic()-start,
                           levels=sorted(levels), lifecycle=sorted(life), unique_timed_frames=list(map(len, seen)),
                           render_ms=np.percentile(render, [50, 95]).tolist(),
                           capture_to_browser_ack_ms=np.percentile(latency, [50, 95]).tolist(), samples=stages)
            Path("receipt.json").write_text(json.dumps(receipt, indent=2))
    finally:
        if encoder and encoder.poll() is None:
            stop(encoder)
        if manager:
            manager.close()
        for child in reversed(children):
            stop(child)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("server", "chrome", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--seconds", type=int, choices=range(180, 301), default=190)
    run(parser.parse_args())
