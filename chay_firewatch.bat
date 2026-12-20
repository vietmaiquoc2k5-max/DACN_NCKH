@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_EXE=python"
if exist ".venv-firewatch\Scripts\python.exe" set "PYTHON_EXE=.venv-firewatch\Scripts\python.exe"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys, cryptography; from importlib.metadata import version; sys.exit(sys.version_info < (3,10) or not (1,66) <= tuple(map(int,version('streamlit').split('.')[:2])) < (2,0))" >nul 2>&1
    if not errorlevel 1 set "PYTHON_EXE=.venv\Scripts\python.exe"
)
"%PYTHON_EXE%" firewatch.py %*
if errorlevel 1 (
    pause
    exit /b 1
)
