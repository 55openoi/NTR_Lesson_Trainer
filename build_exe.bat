@echo off
setlocal
cd /d "%~dp0"

if not exist "MinigameHelper.dll" (
    echo [Error] MinigameHelper.dll not found. Run build_dll.bat first.
    exit /b 1
)

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name "NTR_Lesson_Trainer" ^
    --add-data "MinigameHelper.dll;." ^
    "trainer_gui.py"

if %errorlevel% neq 0 (
    echo [Failed] PyInstaller build failed.
    exit /b %errorlevel%
)

echo [Success] Built dist\NTR_Lesson_Trainer.exe
endlocal
