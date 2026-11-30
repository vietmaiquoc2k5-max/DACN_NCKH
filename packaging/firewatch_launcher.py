"""Start the bundled FireWatch Streamlit application on a local browser."""
from __future__ import annotations

import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


def _bundle_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def _find_free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _open_browser_when_ready(url: str) -> None:
    if os.getenv("FIREWATCH_EXE_NO_BROWSER") == "1":
        return
    deadline = time.monotonic() + 90.0
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0):
                webbrowser.open(url, new=2)
                return
        except (OSError, urllib.error.URLError):
            time.sleep(0.25)


def main() -> None:
    app_root = _bundle_root()
    app_script = app_root / "web_app.py"
    if not app_script.is_file():
        raise FileNotFoundError(f"FireWatch app source is missing from the bundle: {app_script}")

    runtime_dir = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else app_root
    os.chdir(app_root)
    os.environ.setdefault("FIREWATCH_DB_PATH", str(runtime_dir / "alerts.db"))
    os.environ.setdefault("STREAMLIT_SERVER_HEADLESS", "true")
    # Streamlit derives developmentMode from its frozen __file__ location;
    # explicitly disable it so the launcher can select a free local port.
    os.environ["STREAMLIT_GLOBAL_DEVELOPMENT_MODE"] = "false"
    os.environ.setdefault("STREAMLIT_BROWSER_GATHER_USAGE_STATS", "false")
    os.environ.setdefault("FIREWATCH_API_HOST", "127.0.0.1")

    if not os.getenv("FIREWATCH_API_PORT"):
        os.environ["FIREWATCH_API_PORT"] = str(_find_free_port(8000))
    api_port = int(os.environ["FIREWATCH_API_PORT"])
    os.environ.setdefault("FIREWATCH_API_INTERNAL_URL", f"http://127.0.0.1:{api_port}")

    web_port = _find_free_port(8501)
    url = f"http://127.0.0.1:{web_port}"
    threading.Thread(target=_open_browser_when_ready, args=(url,), daemon=True).start()

    sys.argv = [
        "streamlit",
        "run",
        str(app_script),
        "--server.address=127.0.0.1",
        f"--server.port={web_port}",
        "--server.headless=true",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
    ]
    from streamlit.web.cli import main as streamlit_main

    streamlit_main()


if __name__ == "__main__":
    main()
