from __future__ import annotations

import os
import subprocess
from pathlib import Path


def main() -> int:
    """Launch the Deno installer for source/development installs on Windows."""
    if os.name != "nt":
        print("This installer is intended for Windows.")
        return 1
    installer = Path(__file__).resolve().with_name("install_youtube_support.ps1")
    if not installer.is_file():
        print("PowerShell installer was not found next to this file.")
        return 1
    result = subprocess.run(
        ["powershell.exe", "-NoLogo", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(installer)],
        check=False,
    )
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())
