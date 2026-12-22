@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv
  if errorlevel 1 goto fail
)
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --upgrade pip || goto fail
"%PY%" -m pip install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu126 || goto fail
"%PY%" -m pip install ultralytics==8.4.90 || goto fail
"%PY%" -m pip check || goto fail
"%PY%" run.py check || goto fail
echo OK - Hay mo 02_TRAIN.bat
pause
exit /b 0
:fail
echo Loi cai dat. Kiem tra Python 3.11 x64, Python Launcher, mang va driver NVIDIA.
pause
exit /b 1
