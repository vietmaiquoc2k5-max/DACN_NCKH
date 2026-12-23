"""Local entry point for the FireWatch dashboard and independent review tools."""
import argparse
from importlib.metadata import PackageNotFoundError, version
from importlib.util import find_spec
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.request import urlopen
import webbrowser

ROOT = Path(__file__).resolve().parent
APPS = {
    "web": ("web_app.py", 8501),
    "studio": ("ground_truth_studio/app.py", 8514),
    "review": ("tools/human_data_review_app.py", 8515),
}


def healthy(port):
    try:
        with urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=2) as response:
            return response.read().strip() == b"ok"
    except (OSError, TimeoutError):
        return False


def stop_owned(child):
    if child.poll() is None:
        child.terminate()
    try:
        child.wait(timeout=5)
    except subprocess.TimeoutExpired:
        child.kill()
        child.wait()


def run(mode, headless):
    if mode == "desktop":
        return subprocess.call([sys.executable, "app.py"], cwd=ROOT)
    if mode in ("all", "studio"):
        try:
            streamlit = tuple(map(int, version("streamlit").split(".")[:2]))
            version("cryptography")
        except PackageNotFoundError as error:
            raise RuntimeError("Run cai_dat_moi_truong.bat to install dependencies.") from error
        if sys.version_info < (3, 10) or not (1, 66) <= streamlit < (2, 0):
            raise RuntimeError("Studio requires Python >=3.10 and Streamlit >=1.66,<2.")
    open_after_restart = not headless and bool(os.getenv("FIREWATCH_START_CAMERAS", "").strip())
    names = list(APPS) if mode == "all" else [mode]
    env = dict(os.environ, FIREWATCH_SUITE="1" if mode == "all" else "0")
    if "web" in names:
        if find_spec("argon2") is None:
            raise RuntimeError(
                f'Missing argon2. Run: "{sys.executable}" -m pip install "argon2-cffi>=23.1,<26"'
            )
        env["FIREWATCH_API_HOST"] = "127.0.0.1"
    children = {}
    restarts = []
    failures = 0
    next_probe = 0
    commands = {}
    try:
        for name in names:
            script, port = APPS[name]
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", port))
            commands[name] = [
                sys.executable, "-m", "streamlit", "run", script,
                "--server.address=127.0.0.1", f"--server.port={port}",
                "--server.headless=true", "--browser.gatherUsageStats=false",
            ]
            if name == "web":
                # A full GC after each preview fragment stalls capture and inference
                # threads. Keep Python's automatic generational GC enabled.
                commands[name].append("--runner.postScriptGC=false")
            children[name] = subprocess.Popen(commands[name], cwd=ROOT, env=env)
        pending = set(names)
        deadline = time.monotonic() + 60
        while True:
            for name, child in children.items():
                now = time.monotonic()
                exited = child.poll() is not None
                if name == "web" and not exited and name not in pending and now >= next_probe:
                    failures = 0 if healthy(port=APPS[name][1]) else failures + 1
                    next_probe = now + 10
                if exited or (name == "web" and (failures >= 3 or (name in pending and now > deadline))):
                    if name != "web":
                        raise RuntimeError(f"{name} exited ({child.returncode})")
                    restarts = [t for t in restarts if now - t < 600]
                    if len(restarts) >= 3:
                        raise RuntimeError("Web unavailable after three restarts in ten minutes")
                    stop_owned(child)
                    restarts.append(now)
                    print(f"FireWatch web restart {len(restarts)}/3", flush=True)
                    time.sleep(2 ** len(restarts))
                    with socket.socket() as probe:
                        probe.bind(("127.0.0.1", APPS[name][1]))
                    children[name] = subprocess.Popen(commands[name], cwd=ROOT, env=env)
                    failures = 0
                    pending.add(name)
                    if open_after_restart:
                        headless = False
                    deadline = time.monotonic() + 60
                    continue
                if name in pending and healthy(APPS[name][1]):
                    pending.remove(name)
                    if name == "web":
                        next_probe = now + 10
                    print(name, f"http://127.0.0.1:{APPS[name][1]}", flush=True)
            if pending - {"web"} and time.monotonic() > deadline:
                raise RuntimeError(f"Timeout starting {sorted(pending)}")
            if not pending and not headless:
                webbrowser.open(f"http://127.0.0.1:{APPS[names[0]][1]}")
                headless = True
            time.sleep(0.5)
    except KeyboardInterrupt:
        return 0
    finally:
        for child in children.values():
            stop_owned(child)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="all", choices=["all", *APPS, "desktop"])
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    try:
        sys.exit(run(args.mode, args.headless))
    except (RuntimeError, OSError) as error:
        sys.exit(f"FireWatch: {error}")
