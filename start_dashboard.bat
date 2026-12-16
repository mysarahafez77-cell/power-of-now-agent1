@echo off
cd /d "%~dp0"
echo Starting Power of Now OS Local Dashboard on http://127.0.0.1:8080 ...
".venv\Scripts\python.exe" "scripts\serve_dashboard.py"
pause
