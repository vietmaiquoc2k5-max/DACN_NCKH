# -*- mode: python ; coding: utf-8 -*-
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_all


ROOT = Path(os.environ["FIREWATCH_BUILD_ROOT"]).resolve()
datas = []
binaries = []
# The UI source is executed by Streamlit at runtime, so include it in analysis
# as a hidden import. Its ordinary imports then pull in only the dependencies
# the app actually uses. Streamlit itself loads plugins dynamically, so collect
# that package's resource files and hidden modules explicitly. Avoid collect_all
# on Torch/NumPy: that would also package their internal test suites.
streamlit_datas, streamlit_binaries, streamlit_hiddenimports = collect_all("streamlit")
datas += streamlit_datas
binaries += streamlit_binaries
hiddenimports = ["streamlit.web.cli", "web_app", "alert_manager"] + streamlit_hiddenimports

for source in (ROOT / "web_app.py", ROOT / "alert_manager.py", ROOT / "best.pt", ROOT / "alarm.wav"):
    datas.append((str(source), "."))

for source in (ROOT / "src").rglob("*"):
    if source.is_file() and source.suffix in {".py", ".json", ".yaml", ".yml", ".txt"}:
        datas.append((str(source), source.relative_to(ROOT).parent.as_posix()))

for source in (ROOT / "components" / "camera_location").rglob("*"):
    if source.is_file():
        datas.append((str(source), source.relative_to(ROOT).parent.as_posix()))

a = Analysis(
    [str(ROOT / "packaging" / "firewatch_launcher.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "IPython", "jupyter", "notebook"],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FireWatch",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    disable_windowed_traceback=False,
)
collection = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="FireWatch",
)
