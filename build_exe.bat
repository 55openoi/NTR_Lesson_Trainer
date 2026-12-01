@echo off
setlocal
cd /d "%~dp0"

if not exist "MinigameHelper.dll" (
    echo [Error] MinigameHelper.dll not found. Run build_dll.bat first.
    exit /b 1
)

python -m PyInstaller --noconfirm --clean --onedir --windowed ^
    --name "NTR_Lesson_Trainer" ^
    --version-file "version_info.txt" ^
    --add-data "MinigameHelper.dll;." ^
    "trainer_gui.py"

if %errorlevel% neq 0 (
    echo [Failed] PyInstaller build failed.
    exit /b %errorlevel%
)

copy /Y "MinigameHelper.dll" "dist\NTR_Lesson_Trainer\MinigameHelper.dll" >nul
copy /Y "LICENSE" "dist\NTR_Lesson_Trainer\LICENSE" >nul
for %%F in (README*.md) do copy /Y "%%F" "dist\NTR_Lesson_Trainer\%%F" >nul

echo [Success] Built dist\NTR_Lesson_Trainer\NTR_Lesson_Trainer.exe
endlocal
