# Build FireWatch for Windows

FireWatch is delivered as a one-folder application: run `dist/FireWatch/FireWatch.exe` and keep the adjacent `_internal` folder. The bundle contains the Streamlit app, embedded API, camera code, `best.pt`, and the location-map component. It does not include `.env`, camera videos, uploads, or the runtime SQLite database.

The installed `.venv` must match the Windows architecture and contain the dependencies from `requirements.txt`. Build from the project root with PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\build_firewatch_exe.ps1
```

The build script installs the pinned packager from `requirements-build.txt` into `.venv`. The resulting folder is `dist/FireWatch/`. Copy the whole folder to a writable location before running it. The console window carries Streamlit logs; the app opens in the default browser on a free localhost port. The embedded API also selects an available localhost port when no port is configured.

Set credentials and private camera settings with environment variables before launch. Do not put secrets into the build or commit them. Persistent event data is created next to `FireWatch.exe`; alarm snapshots and uploaded test videos are stored with the app bundle.

This is a Windows build and is not a single-file installer. PyInstaller's one-folder mode keeps the large CUDA-enabled PyTorch runtime out of a per-launch extraction step. Rebuild using a clean, compatible `.venv` when Python packages change.
