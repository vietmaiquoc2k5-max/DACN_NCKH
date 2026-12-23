@echo off
setlocal
cd /d "%~dp0"
set "PYTHON_EXE=.venv\Scripts\python.exe"
if not exist "%PYTHON_EXE%" (
    echo Hay dat file nay trong thu muc du an co .venv va web_app.py.
    goto :failed
)
if not exist "src\web_access.py" (
    echo Khong tim thay src\web_access.py trong thu muc du an.
    goto :failed
)
"%PYTHON_EXE%" -c "from src.web_access import Accounts" >nul 2>&1
if not errorlevel 1 goto :ready
"%PYTHON_EXE%" -m pip install "argon2-cffi>=23.1,<26"
if errorlevel 1 goto :failed
"%PYTHON_EXE%" -c "from src.web_access import Accounts"
if errorlevel 1 goto :failed
:ready
echo [OK] Da nap duoc phan dang nhap. Hay tai lai trang web FireWatch.
pause
exit /b 0
:failed
echo [LOI] Chua sua duoc. Hay kiem tra thong bao phia tren.
pause
exit /b 1
