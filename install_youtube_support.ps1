$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

Write-Host 'DaunLoader - YouTube runtime setup' -ForegroundColor Cyan
Write-Host ''
Write-Host 'yt-dlp and YouTube EJS components are included in the application.' -ForegroundColor Gray

$denoRoot = Join-Path $env:LOCALAPPDATA 'DaunLoader\tools'
$denoBin = Join-Path $denoRoot 'bin'
$denoExe = Join-Path $denoBin 'deno.exe'
New-Item -ItemType Directory -Force -Path $denoBin | Out-Null

if (-not (Test-Path $denoExe)) {
    $installerPath = Join-Path $env:TEMP 'daunloader_deno_install.ps1'
    Write-Host 'Downloading the official Deno installer...'
    Invoke-WebRequest -UseBasicParsing -Uri 'https://deno.land/install.ps1' -OutFile $installerPath
    Write-Host 'Installing Deno for the current Windows user...'
    $env:DENO_INSTALL = $denoRoot
    & $installerPath
}

if (-not (Test-Path $denoExe)) {
    $profileDeno = Join-Path $env:USERPROFILE '.deno\bin\deno.exe'
    if (Test-Path $profileDeno) {
        New-Item -ItemType Directory -Force -Path $denoBin | Out-Null
        Copy-Item -Force $profileDeno $denoExe
    }
}

if (-not (Test-Path $denoExe)) {
    throw "Deno executable was not found at $denoExe. Run this installer again or install Deno manually."
}

Write-Host ''
Write-Host 'Installed Deno:' -ForegroundColor Green
& $denoExe --version
if ($LASTEXITCODE -ne 0) { throw 'Deno could not be started.' }
Write-Host ''
Write-Host 'YouTube runtime setup completed. Restart DaunLoader.' -ForegroundColor Green
exit 0
