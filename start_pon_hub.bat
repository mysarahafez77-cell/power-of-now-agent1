@echo off
cd /d "%~dp0"
echo Syncing and starting Power of Now OS — pon-hub on http://127.0.0.1:8090 ...
".venv\Scripts\python.exe" "scripts\serve_pon_hub.py"
pause
