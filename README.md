# DaunLoader - EN

DaunLoader — Windows desktop application for downloading video and audio from supported media platforms, with format conversion and customizable animated backgrounds.
<p align="center">
  <img src="assets/logo.png" width="500" alt="DaunLoader application preview">
</p>

## Preview

<p align="center">
  <img src="assets/newimage.png" width="400" alt="DaunLoader application preview">
  <img src="assets/newimage2.png" width="400" alt="second DaunLoader application preview">
</p>

## Portable version

1. Download `DaunLoader_portable.zip` from the GitHub Release.
2. Extract the **entire** archive to a folder.
3. Run `DaunLoader.exe`.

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

# DaunLoader - RU
<p align="center">
  <img src="assets/logo.png" width="500" alt="DaunLoader application preview">
</p>


DaunLoader — настольное приложение для Windows, предназначенное для скачивания видео и аудио с поддерживаемых медиаплатформ, конвертации форматов и использования настраиваемых анимированных фонов.

## Портативная версия

1. Скачайте `DaunLoader_portable.zip` из раздела GitHub Releases.
2. Распакуйте **весь архив** в отдельную папку.
3. Запустите `DaunLoader.exe`.

Не перемещайте `DaunLoader.exe` отдельно от папки `_internal`. Приложение распространяется в режиме PyInstaller One-Folder.

## Сборка из исходного кода (Windows)

Требования: Windows x64, Python 3.12 x64 и подключение к интернету.

1. Получите `ffmpeg.exe` и `ffprobe.exe` из одной из сборок FFmpeg для Windows. В текущем портативном релизе используется сборка Gyan.dev Essentials от 17.12.2026 (коммит FFmpeg `56e11dfd4e`). См. [сборки Gyan.dev](https://www.gyan.dev/ffmpeg/builds/).
2. Скопируйте `ffmpeg.exe` и `ffprobe.exe` в ту же папку, где находится `main.py`. Эти объёмные сторонние бинарные файлы намеренно не включены в архив исходного кода и репозиторий.
3. Запустите `build_windows.bat`. Скрипт создаст локальное виртуальное окружение `.venv`, установит зависимости и соберёт `dist/DaunLoader/` и `DaunLoader_portable.zip`.

В собранное приложение входят `yt-dlp`, `yt-dlp-ejs`, `curl-cffi`, PySide6 и FFmpeg. Для дополнительной поддержки JavaScript Challenge на YouTube также требуется Deno — установщик включён в проект.

## Содержимое репозитория

- `main.py`, `downloader.py` — исходный код приложения.
- `assets/` — изображения и иконки приложения.
- `DaunLoader.spec`, `build_windows.bat` — конфигурация сборки PyInstaller.
- `requirements*.txt` — зависимости Python.
- `install_youtube_support.*` — установочные файлы Deno для поддержки YouTube.
- `THIRD_PARTY_NOTICES.md` и `licenses/` — уведомления о сторонних компонентах и тексты их лицензий.

## Примечания

- В архив исходного кода намеренно не включены `.venv/`, `build/`, `dist/`, личный файл `ui_settings.json` и бинарные файлы FFmpeg.
- Пользовательские настройки и метаданные загрузок хранятся в папке AppData текущего пользователя, а не в папке приложения.
- Для самого DaunLoader пока не определены условия лицензирования. Публикация репозитория в открытом доступе сама по себе не предоставляет другим пользователям разрешение на повторное использование или распространение кода проекта. Добавьте файл `LICENSE`, когда определитесь с условиями использования.

## Несколько слов от автора

Я хочу быть полностью честным относительно того, как создавался DaunLoader.

Я не утверждаю, что самостоятельно написал всё это приложение. DaunLoader был разработан с использованием ИИ в рамках подхода, известного как «vibe coding», с помощью **Google Gemini** и **ChatGPT**. Основную часть непосредственного написания кода выполнял ИИ, в то время как моя роль заключалась преимущественно в генерации идей, формулировании требований, тестировании приложения, проверке работоспособности функций и поиске возникающих ошибок.

Изначально я начал этот проект исключительно для собственного удобства. Использовать `yt-dlp` напрямую через командную строку было не особенно удобно для повседневных задач, поэтому мне захотелось создать простое настольное приложение с интерфейсом, который сделал бы весь процесс комфортнее.

### Предложения и обратная связь

Есть идея для будущего обновления? Нашли ошибку? Не стесняйтесь создавать [Issue](../../issues), делиться предложениями или сообщать о проблемах. Любая обратная связь приветствуется! (мб.)

### Открытый исходный код

DaunLoader — проект с открытым исходным кодом. Вы можете изучать исходный код, создавать собственные форки репозитория, изменять приложение, собирать его самостоятельно или адаптировать под свои нужды. Не бойтесь экспериментировать и делать его таким, каким хотите видеть!

Спасибо, что заглянули в DaunLoader!
