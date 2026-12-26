@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================
echo        DaunLoader - Windows EXE build
echo ==========================================
echo.

if not exist "ffmpeg.exe" (
    echo ERROR: ffmpeg.exe was not found beside main.py.
    echo Add ffmpeg.exe and ffprobe.exe to this project folder.
    goto failed
)
if not exist "ffprobe.exe" (
    echo ERROR: ffprobe.exe was not found beside main.py.
    echo Add ffmpeg.exe and ffprobe.exe to this project folder.
    goto failed
)

set "PYTHON312=%LocalAppData%\Programs\Python\Python312\python.exe"
if not exist "%PYTHON312%" set "PYTHON312=C:\Python312\python.exe"
if not exist "%PYTHON312%" (
    where py.exe >nul 2>nul
    if not errorlevel 1 for /f "delims=" %%P in ('py -3.12 -c "import sys; print(sys.executable)" 2^>nul') do set "PYTHON312=%%P"
)
if not exist "%PYTHON312%" (
    echo ERROR: Python 3.12 x64 was not found. Install it and try again.
    goto failed
)
"%PYTHON312%" -c "import struct,sys; sys.exit(0 if sys.version_info[:2] == (3,12) and struct.calcsize('P') == 8 else 1)" >nul 2>nul
if errorlevel 1 (
    echo ERROR: The detected interpreter is not Python 3.12 x64.
    goto failed
)

rem Recreate stale venvs (for example, one made with a different Python version).
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import sys; sys.exit(0 if sys.version_info[:2] == (3,12) else 1)" >nul 2>nul
    if errorlevel 1 rmdir /s /q ".venv"
)
if not exist ".venv\Scripts\python.exe" (
    echo Creating Python 3.12 build environment...
    "%PYTHON312%" -m venv .venv
    if errorlevel 1 goto failed
)

echo Installing build dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install --upgrade -r requirements-build.txt
if errorlevel 1 goto failed

echo.
echo Building DaunLoader in one-folder mode...
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean DaunLoader.spec
if errorlevel 1 goto failed

if exist "install_youtube_support.bat" copy /Y "install_youtube_support.bat" "dist\DaunLoader_updated\install_youtube_support.bat" >nul
if errorlevel 1 goto failed
if exist "install_youtube_support.ps1" copy /Y "install_youtube_support.ps1" "dist\DaunLoader_updated\install_youtube_support.ps1" >nul
if errorlevel 1 goto failed
rem This file is optional and is not present in every source archive.
if exist "YOUTUBE_SETUP_RU.txt" copy /Y "YOUTUBE_SETUP_RU.txt" "dist\DaunLoader_updated\YOUTUBE_SETUP_RU.txt" >nul
if errorlevel 1 goto failed

echo Creating portable ZIP...
powershell.exe -NoLogo -NoProfile -NonInteractive -Command "$ErrorActionPreference='Stop'; $temp='DaunLoader_portable_updated.tmp.zip'; if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force }; Compress-Archive -Path 'dist\DaunLoader_updated\*' -DestinationPath $temp -CompressionLevel Optimal; Move-Item -LiteralPath $temp -Destination 'DaunLoader_portable_updated.zip' -Force"
if errorlevel 1 goto failed

echo.
echo BUILD COMPLETED.
echo EXE: %CD%\dist\DaunLoader_updated\DaunLoader_updated.exe
echo ZIP: %CD%\DaunLoader_portable_updated.zip
echo Distribute the complete DaunLoader_updated folder or the ZIP, not the EXE alone.
pause
exit /b 0

:failed
echo.
echo BUILD FAILED. Read the error above.
pause
exit /b 1
