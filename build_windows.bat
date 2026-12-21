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
    echo Download a Windows Essentials build from https://www.gyan.dev/ffmpeg/builds/
    echo Copy bin\ffmpeg.exe and bin\ffprobe.exe into this project folder.
    goto failed
)
if not exist "ffprobe.exe" (
    echo ERROR: ffprobe.exe was not found beside main.py.
    echo Download a Windows Essentials build from https://www.gyan.dev/ffmpeg/builds/
    echo Copy bin\ffmpeg.exe and bin\ffprobe.exe into this project folder.
    goto failed
)
echo FFmpeg and FFprobe found.
echo.

where py.exe >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python Launcher was not found.
    echo Install Python 3.12 x64 from python.org and enable the Python Launcher.
    goto failed
)

py -3.12 --version >nul 2>nul
if errorlevel 1 (
    echo ERROR: Python 3.12 x64 was not found.
    echo Install Python 3.12 x64, then run this file again.
    goto failed
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating build environment...
    py -3.12 -m venv .venv
    if errorlevel 1 goto failed
)

call ".venv\Scripts\activate.bat"
if errorlevel 1 goto failed

echo Updating pip and installing application dependencies...
python -m pip install --upgrade pip setuptools wheel
if errorlevel 1 goto failed
python -m pip install --upgrade -r requirements-build.txt
if errorlevel 1 goto failed

echo.
echo Building DaunLoader.exe (one-folder mode)...
python -m PyInstaller --noconfirm --clean DaunLoader.spec
if errorlevel 1 goto failed

copy /Y "install_youtube_support.bat" "dist\DaunLoader\install_youtube_support.bat" >nul
if errorlevel 1 goto failed
copy /Y "install_youtube_support.ps1" "dist\DaunLoader\install_youtube_support.ps1" >nul
if errorlevel 1 goto failed
copy /Y "YOUTUBE_SETUP_RU.txt" "dist\DaunLoader\YOUTUBE_SETUP_RU.txt" >nul
if errorlevel 1 goto failed

if exist "DaunLoader_portable.zip" del /Q "DaunLoader_portable.zip"
echo Creating portable ZIP...
powershell.exe -NoLogo -NoProfile -Command "Compress-Archive -Path 'dist\DaunLoader\*' -DestinationPath 'DaunLoader_portable.zip' -CompressionLevel Optimal"
if errorlevel 1 goto failed

echo.
echo BUILD COMPLETED.
echo EXE: %CD%\dist\DaunLoader\DaunLoader.exe
echo ZIP: %CD%\DaunLoader_portable.zip
echo.
echo Copy or distribute the entire DaunLoader folder, not only the EXE.
pause
exit /b 0

:failed
echo.
echo BUILD FAILED. Read the error above.
pause
exit /b 1
