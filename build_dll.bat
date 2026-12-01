@echo off
setlocal
cd /d "%~dp0"

set "MANAGED_DIR=%~1"
if "%MANAGED_DIR%"=="" (
    if exist "..\NTR_Lesson_Data\Managed\PlayMaker.dll" (
        set "MANAGED_DIR=..\NTR_Lesson_Data\Managed"
    )
)

if "%MANAGED_DIR%"=="" (
    echo [Error] NTR_Lesson_Data\Managed not found.
    echo Usage: build_dll.bat "D:\Path\To\NTR_Lesson\NTR_Lesson_Data\Managed"
    exit /b 1
)

set "CSC=%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
if not exist "%CSC%" (
    echo [Error] csc.exe not found at %CSC%
    exit /b 1
)

"%CSC%" /noconfig /target:library /optimize+ /nostdlib+ ^
    /out:"MinigameHelper.dll" ^
    /r:"%MANAGED_DIR%\mscorlib.dll" ^
    /r:"%MANAGED_DIR%\netstandard.dll" ^
    /r:"%MANAGED_DIR%\System.dll" ^
    /r:"%MANAGED_DIR%\System.Core.dll" ^
    /r:"%MANAGED_DIR%\UnityEngine.dll" ^
    /r:"%MANAGED_DIR%\UnityEngine.CoreModule.dll" ^
    /r:"%MANAGED_DIR%\PlayMaker.dll" ^
    "MinigamePerfect.cs"

if %errorlevel% neq 0 (
    echo [Failed] Compilation failed.
    exit /b %errorlevel%
)

echo [Success] Compiled MinigameHelper.dll
endlocal
