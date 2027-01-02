@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title Local SLS Trainer
if not exist ".venv\Scripts\python.exe" (
    echo Missing the project Python environment. See docs\SLS_LOCAL_IMPORT.md.
    pause
    exit /b 1
)
if not exist "storage\private_content\russian-study.sqlite3" (
    echo The Russian study catalog has not been imported. See docs\SLS_LOCAL_IMPORT.md.
    pause
    exit /b 1
)
echo Local trainer at http://127.0.0.1:7873/
echo Keep this window open while studying. Press Ctrl+C to stop the trainer.
".venv\Scripts\python.exe" scripts\preview_sls_demo.py --open-browser
if errorlevel 1 (
    echo If port 7873 is already in use, check http://127.0.0.1:7873/
    pause
    exit /b 1
)
