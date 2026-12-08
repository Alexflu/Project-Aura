@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0run_aura.py" --workspace
) else (
    start "" pythonw "%~dp0run_aura.py" --workspace
)
