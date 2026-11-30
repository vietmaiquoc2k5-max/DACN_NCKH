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
    echo Cai Python 3.10 64-bit va bat Add Python to PATH, sau do thu lai.
    pause
    exit /b 1
)

echo Python dang duoc dung:
python --version
echo.

if not exist ".venv\Scripts\python.exe" (
    echo Dang tao moi truong ao .venv...
    python -m venv .venv
    if errorlevel 1 goto :failed
)

echo Dang cap nhat pip...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :failed

echo.
echo Dang cai cac goi trong requirements.txt...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :failed

echo.
echo [OK] Cai dat hoan tat.
echo Chay dashboard web bang chay_giao_dien_web.bat
echo Hoac mo giao dien desktop bang .venv\Scripts\python.exe app.py
pause
exit /b 0

:failed
echo.
echo [LOI] Cai dat that bai. Kiem tra ket noi Internet va thong bao phia tren.
pause
exit /b 1
