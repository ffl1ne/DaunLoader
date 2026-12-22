# DaunLoader

DaunLoader — Windows desktop application for downloading video and audio from supported media platforms, with format conversion and customizable animated backgrounds.
## Preview

<p align="center">
  <img src="assets/image.png" width="850" alt="DaunLoader application preview">
  <img src="assets/image2.png" width="850" alt="second DaunLoader application preview">
</p>

## Portable version

1. Download `DaunLoader_portable.zip` from the GitHub Release.
2. Extract the **entire** archive to a folder.
3. Run `DaunLoader.exe`.
4. For YouTube support, run `install_youtube_support.bat` once and restart the app. This installs Deno for the current Windows user; an internet connection is required.

Do not move `DaunLoader.exe` away from the `_internal` folder. The application is distributed in PyInstaller one-folder mode.

## Build from source (Windows)

Requirements: Windows x64, Python 3.12 x64, and an internet connection.

1. Obtain `ffmpeg.exe` and `ffprobe.exe` from a Windows FFmpeg build. The portable release currently uses the Gyan.dev Essentials build from 2026-12-17 (FFmpeg commit `56e11dfd4e`). See [Gyan.dev builds](https://www.gyan.dev/ffmpeg/builds/).
2. Copy `ffmpeg.exe` and `ffprobe.exe` beside `main.py` in this folder. These large third-party binaries are intentionally not stored in this source archive or the source repository.
3. Run `build_windows.bat`. It creates a local `.venv`, installs dependencies and builds `dist/DaunLoader/` plus `DaunLoader_portable.zip`.

The packaged app includes `yt-dlp`, `yt-dlp-ejs`, `curl-cffi`, PySide6 and FFmpeg. YouTube's JavaScript challenge support additionally requires Deno; the installer is included.

## Repository contents

- `main.py`, `downloader.py` — application source
- `assets/` — application images and icons
- `DaunLoader.spec`, `build_windows.bat` — PyInstaller build configuration
- `requirements*.txt` — Python dependencies
- `install_youtube_support.*` — Deno setup for YouTube support
- `THIRD_PARTY_NOTICES.md` and `licenses/` — third-party notices and license texts

## Notes

- The source archive intentionally excludes `.venv/`, `build/`, `dist/`, personal `ui_settings.json`, and FFmpeg binaries.
- User settings and download metadata are stored in the current user's AppData area, not in the application folder.
- DaunLoader's own license has not been specified in this source package. Publishing the repository publicly does not, by itself, grant others permission to reuse or redistribute the project code; add a project `LICENSE` file when you choose the terms.

## A Note from the Author

I want to be completely transparent about how DaunLoader was created.

I'm not claiming that I wrote this application entirely by myself. DaunLoader was developed entirely through AI-assisted "vibe coding", using **Google Gemini** and **ChatGPT**. The AI did most of the actual coding, while my role was mainly to come up with ideas, define requirements, test the application, check whether everything worked correctly, and find bugs along the way.

I originally started this project purely for my own convenience. Using yt-dlp directly through the command line wasn't particularly comfortable for my everyday needs, so I wanted a simple desktop application with an interface that would make the whole process easier.

### Contributions and Feedback

Have an idea for a future update? Found a bug? Feel free to open an [Issue](../../issues) and share your suggestions or report problems. Feedback is always welcome! (Maybe)

### Open Source

DaunLoader is an open-source project. Feel free to explore the source code, fork the repository, modify the application, rebuild it, or adapt it to your own needs. Don't hesitate to experiment and make it your own!

Thanks for checking out DaunLoader!

## Русский

DaunLoader — приложение для Windows для скачивания видео и аудио с поддерживаемых платформ, конвертации форматов и настройки статических/анимированных фонов.

### Запуск portable-версии

1. Скачайте `DaunLoader_portable.zip` из GitHub Releases.
2. Распакуйте весь архив в отдельную папку.
3. Запустите `DaunLoader.exe` из этой папки. Не отделяйте EXE от `_internal`.
4. Для поддержки YouTube один раз запустите `install_youtube_support.bat`, дождитесь завершения установки Deno и перезапустите приложение.

### Сборка из исходников

Нужны Windows x64 и Python 3.12 x64. Перед запуском `build_windows.bat` положите `ffmpeg.exe` и `ffprobe.exe` рядом с `main.py`. Эти крупные сторонние бинарные файлы не включены в архив исходников; ссылка на сборки — [Gyan.dev](https://www.gyan.dev/ffmpeg/builds/).
