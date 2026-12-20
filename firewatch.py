"""Local entry point for the FireWatch dashboard and independent review tools."""
import argparse
from importlib.metadata import PackageNotFoundError, version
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
    names = list(APPS) if mode == "all" else [mode]
    env = dict(os.environ, FIREWATCH_SUITE="1" if mode == "all" else "0")
    if "web" in names:
        env["FIREWATCH_API_HOST"] = "127.0.0.1"
    children = {}
    try:
        for name in names:
            script, port = APPS[name]
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", port))
            children[name] = subprocess.Popen([
                sys.executable, "-m", "streamlit", "run", script,
                "--server.address=127.0.0.1", f"--server.port={port}",
                "--server.headless=true", "--browser.gatherUsageStats=false",
            ], cwd=ROOT, env=env)
        pending = set(names)
        deadline = time.monotonic() + 60
        while True:
            for name, child in children.items():
                if child.poll() is not None:
                    raise RuntimeError(f"{name} exited ({child.returncode})")
                if name not in pending:
                    continue
                url = f"http://127.0.0.1:{APPS[name][1]}"
                try:
                    with urlopen(url + "/_stcore/health", timeout=1) as response:
                        if response.read().strip() == b"ok":
                            pending.remove(name)
                            print(name, url, flush=True)
                except OSError:
                    pass
            if pending and time.monotonic() > deadline:
                raise RuntimeError(f"Timeout starting {sorted(pending)}")
            if not pending and not headless:
                webbrowser.open(f"http://127.0.0.1:{APPS[names[0]][1]}")
                headless = True
            time.sleep(0.5)
    except KeyboardInterrupt:
        return 0
    finally:
        for child in children.values():
            if child.poll() is None:
                child.terminate()
        for child in children.values():
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="all", choices=["all", *APPS, "desktop"])
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    try:
        sys.exit(run(args.mode, args.headless))
    except (RuntimeError, OSError) as error:
        sys.exit(f"FireWatch: {error}")
