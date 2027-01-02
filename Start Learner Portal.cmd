@echo off
setlocal
cd /d "%~dp0" || exit /b 1
title Language practice accounts
".venv\Scripts\python.exe" manage.py migrate --noinput || goto problem
".venv\Scripts\python.exe" manage.py integrity_audit --sync --sync-only || goto problem
echo Open http://127.0.0.1:7880/ and keep this window open.
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:7880 --noreload
if not errorlevel 1 exit /b
:problem
echo See docs\LEARNER_PORTAL.md for setup and troubleshooting.
pause
