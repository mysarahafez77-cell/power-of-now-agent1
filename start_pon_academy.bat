@echo off
cd /d "%~dp0"
echo Syncing and starting Power of Now OS — pon-academy (standalone) on http://127.0.0.1:8091 ...
".venv\Scripts\python.exe" "scripts\serve_pon_academy.py"
pause
