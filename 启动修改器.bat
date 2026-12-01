@echo off
cd /d "%~dp0"
where pythonw >nul 2>nul
if %errorlevel% equ 0 (
    start "" pythonw trainer_gui.py
) else (
    python trainer_gui.py
    if %errorlevel% neq 0 pause
)
