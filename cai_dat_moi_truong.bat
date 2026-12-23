@echo off
setlocal
cd /d "%~dp0"
title FireWatch - Cai dat moi truong

echo ============================================================
echo   Cai dat moi truong FireWatch
echo ============================================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [LOI] Khong tim thay Python trong PATH.
    echo Cai Python 3.11 64-bit va bat Add Python to PATH, sau do thu lai.
    pause
    exit /b 1
)

echo Python dang duoc dung:
python --version
echo.

set "ENV_DIR=.venv"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3,11))"
    if errorlevel 1 set "ENV_DIR=.venv-firewatch"
)
if not exist "%ENV_DIR%\Scripts\python.exe" (
    python -c "import sys; sys.exit(sys.version_info < (3,11))"
    if errorlevel 1 (
        echo Can Python 3.11 tro len cho bo tich hop. Python cu van chay duoc dashboard rieng.
        goto :failed
    )
    echo Dang tao moi truong ao %ENV_DIR%...
    python -m venv "%ENV_DIR%"
    if errorlevel 1 goto :failed
)

"%ENV_DIR%\Scripts\python.exe" -c "import sys; sys.exit(sys.version_info < (3,11))"
if errorlevel 1 (
    echo %ENV_DIR% can Python 3.11 tro len. Hay tao moi truong tuong thich.
    goto :failed
)
echo Dang cap nhat pip...
"%ENV_DIR%\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :failed

echo.
echo Dang cai cac goi trong requirements.txt...
"%ENV_DIR%\Scripts\python.exe" -m pip install -r requirements.txt -r ground_truth_studio/requirements.txt
if errorlevel 1 goto :failed
"%ENV_DIR%\Scripts\python.exe" -c "import streamlit, fastapi, uvicorn, src.week7_api, src.web_access; print('Streamlit',streamlit.__version__)"
if errorlevel 1 goto :failed

echo.
echo [OK] Cai dat hoan tat.
echo Chay bo ung dung tich hop bang chay_firewatch.bat
echo Chay dashboard web bang chay_firewatch.bat web
echo Hoac mo giao dien desktop bang chay_firewatch.bat desktop
pause
exit /b 0

:failed
echo.
echo [LOI] Cai dat that bai. Kiem tra ket noi Internet va thong bao phia tren.
pause
exit /b 1
