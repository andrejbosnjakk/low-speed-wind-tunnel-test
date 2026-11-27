@echo off
cd /d "%~dp0.."
if not exist scripts\config\project.json copy scripts\config\project.example.json scripts\config\project.json >nul
if not exist .venv\Scripts\python.exe python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
.venv\Scripts\python.exe scripts\run.py templates
echo Ready. Run scripts\analyze.cmd when the input CSVs are ready.
pause
