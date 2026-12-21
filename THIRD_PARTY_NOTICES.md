# Third-party notices

This file summarizes components included in the DaunLoader v12 portable build. It is not a legal opinion and does not replace the individual license texts shipped with the application.

## FFmpeg / FFprobe

The portable build contains the Gyan.dev Windows Essentials build:

- Version string: `2026-12-17-git-56e11dfd4e-essentials_build-www.gyan.dev`
- FFmpeg source revision: [`56e11dfd4e`](https://github.com/FFmpeg/FFmpeg/commit/56e11dfd4e)
- Build provider and build information: [Gyan.dev FFmpeg Builds](https://www.gyan.dev/ffmpeg/builds/)
- The supplied configuration includes `--enable-gpl` and `--enable-version3`; therefore this binary is distributed under GPLv3 terms. It also enables external libraries/codecs including x264, x265, Xvid, AMF and NVENC.
- The full GPLv3 license text is provided in `licenses/GPL-3.0.txt`.

The source repository archive does not contain the FFmpeg executables. To build locally, obtain FFmpeg/FFprobe separately from Gyan.dev and place them beside `main.py`.

Important distribution note: the FFmpeg commit link identifies the FFmpeg core source revision. The binary is built with external libraries enabled. A complete corresponding-source package for a GPL distribution must account for the exact source and build materials of those enabled external libraries as well; this repository does not claim to contain that complete FFmpeg build-source bundle.

## Qt for Python / PySide6

PySide6 and Qt for Python are available under LGPLv3/GPLv2/GPLv3 or a commercial license. See the [official Qt for Python licensing documentation](https://doc.qt.io/qtforpython-6/). This package includes Qt runtime DLLs in `_internal/PySide6/`. The LGPLv3 and GPLv2 license texts are included in `licenses/`.

## yt-dlp and yt-dlp-ejs

Both included distributions declare the Unlicense. Their license files are retained in `_internal/yt_dlp-*.dist-info/licenses/` and `_internal/yt_dlp_ejs-*.dist-info/licenses/`.

## Other bundled Python components

The distribution also includes dependencies such as `curl-cffi`, `certifi`, `Brotli`, `Mutagen`, `PyCryptodome`, `websockets`, and Python runtime components. Where supplied by the package, their license files are retained under the corresponding `_internal/*.dist-info/licenses/` directories.

Notable entries in this build include:

- Mutagen 1.48.1 — GPL-2.0-or-later; its license text is retained in `_internal/mutagen-1.48.1.dist-info/licenses/COPYING`, and its Python source files are included under `_internal/mutagen/`. Upstream source: https://github.com/quodlibet/mutagen (version 1.48.1).
- curl-cffi — MIT; its license text is retained in `_internal/curl_cffi-0.17.1.dist-info/licenses/LICENSE`.
- Brotli — MIT; its license text is retained in `_internal/brotli-1.2.1.dist-info/licenses/LICENSE`.
- PyCryptodome — BSD 2-Clause and public-domain components; see `_internal/pycryptodomex-3.24.2.dist-info/LICENSE.rst`.
- websockets — BSD-style license; see `_internal/websockets-17.4.dist-info/licenses/LICENSE`.

## PyInstaller

PyInstaller is used to create the executable. It is distributed under GPL-2.0-or-later with a bootloader exception and an Apache-2.0 license applying to certain files. See the [official PyInstaller license explanation](https://pyinstaller.org/en/stable/license.html).

## DaunLoader application code

This package does not assign a license to DaunLoader's own source code. The project maintainer should add a separate `LICENSE` file before granting general reuse or redistribution permissions.
