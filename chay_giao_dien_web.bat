@echo off
setlocal
cd /d "%~dp0"
title FireWatch - Web Dashboard

if exist ".venv-firewatch\Scripts\python.exe" (
    call chay_firewatch.bat web
    exit /b
)

if not exist ".venv\Scripts\python.exe" (
    echo Chua co moi truong Python cua du an.
    echo Hay chay cai_dat_moi_truong.bat truoc.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" -m streamlit run web_app.py
if errorlevel 1 (
    echo.
    echo FireWatch dung do co loi. Kiem tra thong bao o tren.
    pause
    exit /b 1
)
