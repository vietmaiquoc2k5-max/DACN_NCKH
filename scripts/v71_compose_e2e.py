"""Run the FireWatch Compose staging smoke against an isolated project."""
import json
import os
import shutil
import subprocess
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from websockets.sync.client import connect


ROOT = Path.cwd()
if __name__ == "__main__":
    OUT = Path(os.environ["FW71_OUTPUT"]).resolve()
    OUT.mkdir(parents=True,exist_ok=False)
    (OUT / "override.yml").write_text('services:\n  firewatch-api:\n    image: firewatch-v71:display\n    environment:\n      FIREWATCH_API_TOKEN: ${FIREWATCH_API_TOKEN}\n      FIREWATCH_RTSP_HOSTS: mediamtx\n      TELEGRAM_ENABLED: "false"\n')
    DOCKER = Path(os.environ["FIREWATCH_DOCKER_CLI"])
    ENGINE = [str(DOCKER), "--context", "desktop-linux"]
    PROJECT = "fw71-display-" + uuid.uuid4().hex[:10]
    PREFIX = ENGINE + ["compose", "-p", PROJECT, "-f", "docker-compose.yml", "-f", str(OUT / "override.yml")]
    CHROME = Path("C:/Program Files/Google/Chrome/Application/chrome.exe")
    BASE = "http://127.0.0.1:8000"
    DASHBOARD = "http://127.0.0.1:8501"
    TOKEN = os.environ["FIREWATCH_API_TOKEN"]
    EXPECTED = "4b8db0e59711ae640703034b8431e6a0a874be18b93f8c3d51a1d192b1411b18"


def command(args, timeout=65):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace", timeout=timeout)
    if result.returncode:
        raise RuntimeError(f"{args[0]} failed ({result.returncode}): {result.stderr[:400]}")
    return result.stdout.strip()


def docker(*args):
    return command(PREFIX + list(args))


def save_runtime_log(filename):
    result = subprocess.run(PREFIX + ["logs", "--no-color", "--tail", "160"], cwd=ROOT,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace", timeout=30, check=True)
    (OUT / filename).write_text(result.stdout.replace(TOKEN, "[redacted]"), encoding="utf-8")


def api(path, method="GET", payload=None, auth=True):
    headers = {"Authorization": "Bearer " + TOKEN} if auth else {}
    data = json.dumps(payload).encode() if payload is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    try:
        with urlopen(Request(BASE + path, data, headers, method=method), timeout=8) as r:
            return json.load(r)
    except HTTPError as error:
        if method != "GET":
            detail = error.read().decode("utf-8", errors="replace").replace(TOKEN, "[redacted]")
            raise RuntimeError(f"{method} {path}: HTTP {error.code} {detail[:400]}") from error
        raise


def wait_for(test, label, seconds=75):
    end = time.monotonic() + seconds
    problem = None
    while time.monotonic() < end:
        try:
            result = test()
            if result:
                return result
        except (OSError, ValueError) as error:
            problem = type(error).__name__
        time.sleep(1)
    raise RuntimeError(f"{label} timed out ({problem})")


def browser_start(label):
    profile = OUT / f"browser-{label}-{uuid.uuid4().hex[:8]}"
    port_file = profile / "DevToolsActivePort"
    assert not profile.exists(), profile
    p = subprocess.Popen(
        [str(CHROME), "--headless=new", "--disable-gpu", "--disable-background-timer-throttling", "--disable-renderer-backgrounding", "--disable-background-networking",
         "--no-first-run", "--no-default-browser-check", "--remote-debugging-port=0",
         f"--user-data-dir={profile}", DASHBOARD],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    try:
        port = wait_for(lambda: port_file.read_text().splitlines()[0], "Chrome CDP")
        def page_ws():
            with urlopen(f"http://127.0.0.1:{port}/json/list", timeout=3) as r:
                return next((tab["webSocketDebuggerUrl"] for tab in json.load(r)
                             if tab["type"] == "page" and tab["url"].startswith(DASHBOARD)), None)
        ws_url = wait_for(page_ws, "dashboard browser tab")
        global debug_socket
        debug_socket = ws_url
        def firewatch_dom():
            with connect(ws_url, open_timeout=5) as c:
                c.send(json.dumps({"id": 1, "method": "Runtime.evaluate", "params": {
                    "expression": "({title:document.title, rendered:!!document.querySelector('[data-testid=stAppViewContainer]'),error:!!document.querySelector('[data-testid=stException]')})",
                    "returnByValue": True}}))
                m = json.loads(c.recv(timeout=5))["result"]["result"]["value"]
            return m if m["rendered"] and "firewatch" in m["title"].lower() else None
        dom = wait_for(firewatch_dom, "rendered FireWatch DOM")
        assert not dom["error"]
        health = wait_for(check_health, "embedded API and ONNX")
        final = firewatch_dom()
        assert final and not final["error"]
        return p, health
    except BaseException:
        p.terminate()
        p.wait(timeout=8)
        raise


def check_health():
    h = api("/health", auth=False)
    return h if h.get("status") == "ok" and h["model"].get("backend") == "onnx-cpu" else None


def snapshot(ids):
    return {x["cam_id"]: x for x in api("/api/cameras") if x["cam_id"] in ids}


def summary(row):
    return {k: row[k] for k in ("cam_id", "status", "lifecycle_state", "captured_frames",
                               "processed_frames", "capture_fps", "inference_fps", "infer_ms",
                               "end_to_end_latency_ms", "dropped_frames", "queue_depth",
                               "inference_imgsz")}


def record(data, key, value):
    data[key] = value
    (OUT / "staging-execution.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(key, json.dumps(value), flush=True)


def run():
    if (ROOT / ".env").stat().st_size or (ROOT / ".env").is_symlink():
        raise ValueError("Requires an empty staging .env")
    data = {}
    browsers = []
    project_filter = f"label=com.docker.compose.project={PROJECT}"
    for args in (["ps", "-a", "-q"], ["volume", "ls", "-q"], ["network", "ls", "-q"]):
        assert not command(ENGINE + args + ["--filter", project_filter]), args
    try:
        record(data, "source_sha", command(["git", "-c", f"safe.directory={ROOT.as_posix()}", "rev-parse", "HEAD"]))
        record(data, "engine", command(ENGINE + ["version", "--format", "{{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}"]))
        record(data, "compose", docker("version", "--short"))
        record(data, "engine_cpus_and_ram_bytes", command(ENGINE + ["info", "--format", "{{.NCPU}} {{.MemTotal}}"]))
        record(data, "host_free_before_up_bytes",
               {drive: shutil.disk_usage(f"{drive}:/").free for drive in ("C", "D")})
        docker("config", "--quiet")
        docker("up", "-d", "--no-build")
        record(data, "compose_started", True)
        p, health = browser_start("first")
        browsers.append(p)
        model = health["model"]
        assert model["loaded"] and "CPUExecutionProvider" in model["device"], model
        record(data, "dashboard_and_api", {"rendered": True, "health": health["status"], **{
            key: model[key] for key in ("backend", "device", "loaded", "names")}})
        cid = docker("ps", "-q", "firewatch-api")
        def healthy():
            status = command(ENGINE + ["inspect", "--format", "{{.State.Health.Status}}", cid])
            return status if status == "healthy" else None
        record(data, "container_health", wait_for(healthy, "Compose container healthy"))
        mounts = json.loads(command(ENGINE + ["inspect", "--format", "{{json .Mounts}}", cid]))
        model_mount, = (m for m in mounts if m["Destination"] == "/models/firewatch-best-416.onnx")
        assert model_mount["Type"] == "bind" and model_mount["RW"] is False
        record(data, "model_read_only", True)
        record(data, "pip_check", docker("exec", "-T", "firewatch-api", "python", "-m", "pip", "check"))
        wheel_json = docker("exec", "-T", "firewatch-api", "python", "-c",
            "import importlib.metadata as m,json,torch,torchvision,onnxruntime;"
            "print(json.dumps(dict(torch=torch.__version__,torchvision=torchvision.__version__,"
            "cuda=torch.version.cuda,onnxruntime=onnxruntime.__version__,"
            "nvidia_packages=[d.metadata['Name'] for d in m.distributions() "
            "if d.metadata['Name'].lower().replace('_','-').startswith('nvidia-')])))")
        wheel = json.loads(wheel_json)
        assert wheel["cuda"] is None
        assert all(name.lower().replace("_", "-") == "nvidia-ml-py"
                   for name in wheel["nvidia_packages"]), wheel
        record(data, "runtime_dependencies", wheel)
        try:
            api("/api/cameras", auth=False)
        except HTTPError as error:
            assert error.code == 401
            record(data, "unauthorized_camera_api_http", error.code)
        else:
            raise AssertionError("Expected 401 without the staging token")
        check = docker("exec", "-T", "firewatch-api", "python", "-c",
            "import hashlib,os; p=os.environ['FIREWATCH_MODEL_PATH'];"
            "f=open(p,'rb');print(hashlib.file_digest(f,'sha256').hexdigest())")
        assert check == EXPECTED
        record(data, "mounted_model_sha256", check)
        ids = []
        for i in range(1, 5):
            stream = f"rtsp://mediamtx:8554/staging{i}"
            docker("exec", "-d", "firewatch-api", "ffmpeg", "-nostdin", "-hide_banner",
                   "-loglevel", "error", "-re", "-f", "lavfi", "-i", f"testsrc2=size=320x240:rate=12",
                   "-t", "240", "-c:v", "libx264", "-threads", "1", "-preset", "ultrafast",
                   "-g", "12", "-keyint_min", "12", "-sc_threshold", "0",
                   "-tune", "zerolatency", "-f", "rtsp", "-rtsp_transport", "tcp", stream)
            camera = api(f"/api/cameras/CAM-{i:02d}", "PUT", {"name": f"ONNX staging {i}", "source": stream,
                         "source_type": "IP_CAMERA", "auto_reconnect": True, "inference_fps": 5,
                         "telegram_enabled": False})
            ids.append(camera["cam_id"])
            assert camera["status"] == "DISCONNECTED"
        record(data, "explicit_connect_required", all(
            v["processed_frames"] == 0 and v["status"] == "DISCONNECTED" for v in snapshot(ids).values()))
        assert data["explicit_connect_required"]
        time.sleep(2)
        def streams_ready(active_ids):
            q = snapshot(active_ids)
            return q if len(q) == len(active_ids) and all(
                x["is_connected"] and x["processed_frames"] >= 8 for x in q.values()) else None
        first = ids[0]
        api(f"/api/cameras/{first}/connect", "POST")
        single = wait_for(lambda: streams_ready([first]), "single RTSP stream with ONNX inference", 55)
        assert all(v["lifecycle_state"] == "STOPPED" for v in snapshot(ids[1:]).values())
        record(data, "rtsp_single", summary(single[first]))
        stats_command = ENGINE + ["stats", "--no-stream", "--format", "{{.Name}} {{.CPUPerc}} {{.MemUsage}}",
                                  *docker("ps", "-q").splitlines()]
        record(data, "docker_stats_single_camera", command(stats_command).splitlines())
        for i in ids[1:]:
            api(f"/api/cameras/{i}/connect", "POST")
        try:
            running = wait_for(lambda: streams_ready(ids), "4 RTSP streams with ONNX inference", 55)
        finally:
            record(data, "rtsp_last_snapshot", [summary(v) | {"error_detail": v["error_detail"]}
                                                for v in snapshot(ids).values()])
        record(data, "rtsp", {"source": "4 local MediaMTX paths, generated testsrc2 at 12 FPS",
                              "streams": [summary(v) for v in running.values()]})
        record(data, "pre_browser", [{k: v.get(k) for k in ("cam_id","display_frame_id","display_fps","is_displayed","processed_frames")} for v in snapshot(ids).values()])
        ticket = api("/api/ws-tickets", "POST")["ticket"]
        js = """new Promise(resolve=>{
          const w=new WebSocket('ws://127.0.0.1:8000/ws/cameras?ticket=TOKEN');
          const start=performance.now(), last={}, times={}, durations=[], server=[];
          const canvases={}, trace=[], errors=[]; w.onclose=e=>errors.push(e.code);
          setTimeout(()=>{w.close();resolve({times,durations,server,trace,errors})},12000);
          w.onmessage=async e=>{try{
            const received=performance.now(), msg=JSON.parse(e.data), displayed={};
            if(trace.length<30)trace.push(msg.cameras.slice(0,4).map(x=>[x.cam_id,x.frame_id,x.jpeg_b64?.length,x.captured_frames]));for(const cam of msg.cameras){
              const id=cam.cam_id;
              if(cam.frame_id==null||!["CAM-01","CAM-02","CAM-03","CAM-04"].includes(id)||!cam.jpeg_b64 || last[id]===cam.frame_id)continue;
              const img=new Image();img.src='data:image/jpeg;base64,'+cam.jpeg_b64;await img.decode();
              if(!canvases[id]){const c=document.createElement('canvas');document.body.appendChild(c);canvases[id]=c}
              canvases[id].getContext('2d').drawImage(img,0,0,300,150);
              last[id]=displayed[id]=cam.frame_id;
            }
            await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
            for(const id of Object.keys(displayed)){(times[id]??=[]).push(performance.now()-start)}
            if(Object.keys(displayed).length){durations.push(performance.now()-received);server.push(Date.now()-msg.timestamp*1000)}
            if(w.readyState===1)w.send(JSON.stringify({displayed,visible:["CAM-01","CAM-02","CAM-03","CAM-04"]}))}catch(ex){errors.push(ex.name);w.send('{}')}
          }
        })""".replace("TOKEN",ticket)
        with connect(debug_socket,open_timeout=5) as c:
            c.send(json.dumps({"id":1,"method":"Runtime.evaluate","params":{"expression":js,"awaitPromise":True,"returnByValue":True}}))
            result=json.loads(c.recv(timeout=20))["result"]["result"]["value"]
            record(data,"browser_samples",result)
        assert len(result["times"]) == 4 and min(map(len,result["times"].values())) > 2
        record(data, "docker_stats_samples", [command(stats_command).splitlines() for _ in range(3)])
        image = command(ENGINE + ["inspect", "--format", "{{.Image}}", cid])
        record(data, "image", {"id": image, "bytes": int(command(
            ENGINE + ["image", "inspect", "--format", "{{.Size}}", image]))})
        events = api("/api/events")
        assert isinstance(events, list)
        record(data, "event_api_count", len(events))
        stopped = api(f"/api/cameras/{first}/disconnect", "POST")
        assert stopped["lifecycle_state"] == "STOPPED"
        api(f"/api/cameras/{first}/connect", "POST")
        resumed = wait_for(lambda: streams_ready([first]), "ONNX inference after reconnect", 40)
        record(data, "disconnect_reconnect", summary(resumed[first]))
        for i in ids:
            stopped = api(f"/api/cameras/{i}/disconnect", "POST")
            assert stopped["lifecycle_state"] == "STOPPED"
        record(data, "worker_disconnect_count", len(ids))
        save_runtime_log("compose-initial-runtime.log")
        p.terminate()
        p.wait(timeout=10)
        before_started_at = command(ENGINE + ["inspect", "--format", "{{.State.StartedAt}}", cid])
        docker("restart", "firewatch-api")
        restarted = docker("ps", "-q", "firewatch-api")
        after_started_at = command(ENGINE + ["inspect", "--format", "{{.State.StartedAt}}", restarted])
        assert restarted == cid and after_started_at != before_started_at
        p_restart, _ = browser_start("restarted")
        browsers.append(p_restart)
        retained = snapshot(ids)
        assert set(retained) == set(ids) and all(x["lifecycle_state"] == "STOPPED" for x in retained.values())
        record(data, "container_restart", {"same_container": True, "cameras_restored": len(retained)})
        p_restart.terminate()
        p_restart.wait(timeout=10)
        docker("up", "-d", "--no-build", "--no-deps", "--force-recreate", "firewatch-api")
        cid_after = docker("ps", "-q", "firewatch-api")
        assert cid_after != cid
        p2, _ = browser_start("recreated")
        browsers.append(p2)
        after = snapshot(ids)
        assert set(after) == set(ids) and all(x["lifecycle_state"] == "STOPPED" for x in after.values())
        quick = docker("exec", "-T", "firewatch-api", "python", "-c",
            "import sqlite3,os; c=sqlite3.connect('file:'+os.environ['FIREWATCH_DB_PATH']+'?mode=ro',uri=True);"
            "print(c.execute('pragma quick_check').fetchone()[0])")
        assert quick == "ok"
        record(data, "sqlite_persistence", {"new_container": True, "camera_ids_restored": len(after),
                                             "restored_stopped": True, "quick_check": quick})
    finally:
        for p in browsers:
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=10)
        try:
            save_runtime_log("compose-runtime.log")
        finally:
            docker("down", "--volumes")
            lingering = command(ENGINE + ["ps", "-a", "-q", "--filter",
                                  f"label=com.docker.compose.project={PROJECT}"])
            volumes = command(ENGINE + ["volume", "ls", "-q", "--filter",
                                 f"label=com.docker.compose.project={PROJECT}"])
            networks = command(ENGINE + ["network", "ls", "-q", "--filter",
                                  f"label=com.docker.compose.project={PROJECT}"])
            assert not any((lingering, volumes, networks))
            record(data, "cleanup", {"containers": 0, "volumes": 0, "networks": 0,
                                     "host_free_bytes": {
                                         drive: shutil.disk_usage(f"{drive}:/").free for drive in ("C", "D")}})


if __name__ == "__main__":
    run()
