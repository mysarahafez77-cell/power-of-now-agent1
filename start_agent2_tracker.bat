@echo off
cd /d "%~dp0"
echo Starting Power of Now OS — Agent 2 Tracker on http://127.0.0.1:8092 ...
".venv\Scripts\python.exe" "scripts\serve_agent2_tracker.py"
pause
