# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, copy_metadata

ROOT = Path(SPECPATH).resolve()

# Resources resolved from sys._MEIPASS by main.py.
datas = [
    (str(ROOT / "assets"), "assets"),
    (str(ROOT / "ffmpeg.exe"), "."),
    (str(ROOT / "ffprobe.exe"), "."),
]
binaries = []
hiddenimports = [
    "PySide6.QtCore",
    "PySide6.QtGui",
    "PySide6.QtWidgets",
    "PySide6.QtNetwork",
    "PySide6.QtMultimedia",
    "shiboken6",
]

# yt-dlp loads extractors and some optional backends dynamically. Collecting
# package submodules/data prevents supported site extractors from disappearing.
required_packages = ("yt_dlp", "yt_dlp_ejs", "curl_cffi")
optional_packages = (
    "certifi", "mutagen", "brotli", "Cryptodome", "websockets"
)
for package in required_packages + optional_packages:
    try:
        package_datas, package_binaries, package_hiddenimports = collect_all(package)
        datas += package_datas
        binaries += package_binaries
        hiddenimports += package_hiddenimports
    except (ImportError, ModuleNotFoundError):
        if package in required_packages:
            raise RuntimeError(
                f"Required package '{package}' is missing. Run build_windows.bat again."
            )

for distribution in ("yt-dlp", "yt-dlp-ejs", "curl-cffi"):
    datas += copy_metadata(distribution)

# De-duplicate paths collected by multiple hooks while keeping stable ordering.
def unique(items):
    seen = set()
    result = []
    for item in items:
        key = tuple(item) if isinstance(item, (list, tuple)) else item
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result

datas = unique(datas)
binaries = unique(binaries)
hiddenimports = sorted(set(hiddenimports))

analysis = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "unittest", "pydoc"],
    noarchive=False,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz,
    analysis.scripts,
    [],
    exclude_binaries=True,
    name="DaunLoader_updated",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "DaunLoader.ico"),
)
collection = COLLECT(
    exe,
    analysis.binaries,
    analysis.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="DaunLoader_updated",
)
