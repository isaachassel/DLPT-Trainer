@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title Russian instructor review
echo Use the username instructor and the temporary password you choose below.
echo Opening passages counts as exposure on this computer's local study profile.
echo Keep this window open while reviewing. Press Ctrl+C to stop.
".venv\Scripts\python.exe" scripts\russian_update.py review
if errorlevel 1 pause
