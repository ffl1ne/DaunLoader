@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "INSTALLER=%~dp0install_youtube_support.ps1"

if not exist "%INSTALLER%" (
    echo ERROR: install_youtube_support.ps1 was not found.
    set "RESULT=1"
    goto finish
)

where powershell.exe >nul 2>nul
if errorlevel 1 (
    echo ERROR: Windows PowerShell was not found.
    set "RESULT=1"
    goto finish
)

powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%INSTALLER%"
set "RESULT=%ERRORLEVEL%"

:finish
echo.
if "%RESULT%"=="0" (
    echo YouTube runtime installation completed.
) else (
    echo Installation failed. Exit code: %RESULT%
)
echo.
pause
exit /b %RESULT%
