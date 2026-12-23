from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import hashlib
import urllib.request
import subprocess
import shutil
import json
import os
import threading
import time
from typing import Callable

from PySide6.QtCore import QThread, Signal


_YT_DLP_MODULE = None


def _get_yt_dlp():
    """Lazy-import yt-dlp on first download so app startup stays fast."""
    global _YT_DLP_MODULE
    if _YT_DLP_MODULE is None:
        import yt_dlp as _yt_dlp
        _YT_DLP_MODULE = _yt_dlp
    return _YT_DLP_MODULE


SUPPORTED_SOURCES = ("YouTube", "SoundCloud", "TikTok", "Instagram", "Другое")


def detect_source(url: str) -> str:
    u = url.strip().lower()
    if not u:
        return "Другое"
    if "youtube.com" in u or "youtu.be" in u:
        return "YouTube"
    if "soundcloud.com" in u or "snd.sc" in u:
        return "SoundCloud"
    if "tiktok.com" in u or "vm.tiktok.com" in u:
        return "TikTok"
    if "instagram.com" in u:
        return "Instagram"
    return "Другое"


@dataclass
class DownloadRequest:
    url: str
    output_dir: Path
    mode: str          # "av" | "audio" | "video"
    quality: str       # "best" | "2160" | "1440" | "1080" | "720" | "480"
    container: str     # "mp4" | "webm" | "mkv" | "avi"
    audio_codec: str   # "mp3" | "m4a" | "wav"
    ffmpeg_dir: Path | None = None
    preview_dir: Path | None = None
    video_codec: str = "h264"  # "h264" | "mov_h264" | "prores" | "avi"
    download_playlist: bool = False
    audio_bitrate: str = "192"
    clip_start: str = ""
    clip_end: str = ""
    prores_profile: int = 2  # 0=Proxy, 1=LT, 2=Standard, 3=HQ
    cookies_browser: str = ""  # "", "chrome", "edge", "firefox", "brave", "opera", "vivaldi"


def _parse_time_to_seconds(value: str) -> float | None:
    """Parse SS, MM:SS or HH:MM:SS into seconds. Returns None if empty/invalid."""
    text = (value or "").strip()
    if not text:
        return None
    parts = text.split(":")
    try:
        if len(parts) == 1:
            sec = float(parts[0].replace(",", "."))
        elif len(parts) == 2:
            sec = int(parts[0]) * 60 + float(parts[1].replace(",", "."))
        elif len(parts) == 3:
            sec = int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2].replace(",", "."))
        else:
            return None
        return sec if sec >= 0 else None
    except ValueError:
        return None


def _clean_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text).strip()


_RUNTIME_VERSION_CACHE: dict[str, tuple[int, ...]] = {}
_FFMPEG_ENCODERS_CACHE: dict[str, set[str]] = {}


def _runtime_version(executable: str, runtime_name: str) -> tuple[int, ...]:
    """Read a runtime version without assuming that PATH points at a valid install."""
    cache_key = f"{runtime_name}:{executable}"
    if cache_key in _RUNTIME_VERSION_CACHE:
        return _RUNTIME_VERSION_CACHE[cache_key]
    try:
        result = subprocess.run(
            [executable, "--version"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=8,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        output = (result.stdout or result.stderr or "").strip()
        match = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", output)
        if result.returncode == 0 and match:
            version = tuple(int(part or 0) for part in match.groups())
            _RUNTIME_VERSION_CACHE[cache_key] = version
            return version
    except (OSError, subprocess.SubprocessError):
        pass
    return ()


def _find_deno(req_dir: Path | None = None) -> str | None:
    """Find Deno in the project folder, app-managed install, user install, or PATH."""
    candidates: list[Path] = []
    if req_dir is not None:
        candidates.append(req_dir / "deno.exe")
    local_app_data = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    user_profile = Path(os.environ.get("USERPROFILE", Path.home()))
    candidates.extend([
        local_app_data / "DaunLoader" / "tools" / "bin" / "deno.exe",
        user_profile / ".deno" / "bin" / "deno.exe",
    ])
    for candidate in candidates:
        if candidate.is_file():
            return str(candidate)
    return shutil.which("deno")


def _download_preview(url: str, page_url: str, preview_dir: Path | None) -> str:
    """Download a media preview into the dedicated temp cache; never beside media."""
    if not url or preview_dir is None:
        return ""
    try:
        preview_dir.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256(url.encode("utf-8", errors="ignore")).hexdigest()
        request = urllib.request.Request(url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
            "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8",
            "Referer": page_url or "https://www.youtube.com/",
        })
        with urllib.request.urlopen(request, timeout=20) as response:
            data = response.read(12 * 1024 * 1024 + 1)
            if not data or len(data) > 12 * 1024 * 1024:
                return ""
            content_type = (response.headers.get("Content-Type") or "").lower()
        if "webp" in content_type or (data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
            ext = ".webp"
        elif "png" in content_type or data.startswith(b"\x89PNG\r\n\x1a\n"):
            ext = ".png"
        elif "gif" in content_type or data.startswith((b"GIF87a", b"GIF89a")):
            ext = ".gif"
        else:
            ext = ".jpg"
        path = preview_dir / f"{key}{ext}"
        path.write_bytes(data)
        return str(path)
    except Exception:
        return ""


def _configure_js_runtime(opts: dict, ffmpeg_dir: Path | None, log_fn: Callable[[str], None] | None = None) -> None:
    """Attach Deno (>=2.3) or Node.js (>=22) to yt-dlp options when available."""
    deno_path = _find_deno(ffmpeg_dir)
    node_path = shutil.which("node")
    runtime_path = None
    runtime_name = None
    version: tuple[int, ...] = ()
    if deno_path:
        version = _runtime_version(deno_path, "deno")
        if version >= (2, 3, 0):
            runtime_path, runtime_name = deno_path, "deno"
        elif log_fn:
            log_fn("WARN: Найден Deno, но нужен Deno 2.3.0 или новее.")
    if runtime_path is None and node_path:
        version = _runtime_version(node_path, "node")
        if version >= (22, 0, 0):
            runtime_path, runtime_name = node_path, "node"
        elif log_fn:
            log_fn("WARN: Найден Node.js, но нужен Node.js 22 или новее.")
    if runtime_path and runtime_name:
        opts["js_runtimes"] = {runtime_name: {"path": runtime_path}}
        if log_fn:
            log_fn(f"JavaScript runtime: {runtime_name} ({'.'.join(map(str, version))})")
            if runtime_name == "deno":
                log_fn("YouTube EJS: разрешена загрузка актуальных скриптов из npm.")
            else:
                log_fn("YouTube EJS: разрешена загрузка актуальных скриптов с GitHub.")
    elif log_fn:
        log_fn(
            "WARN: Для актуального YouTube-извлечения нужен Deno >= 2.3 или Node.js >= 22. "
            "Запусти install_youtube_support.bat из папки программы."
        )


def _pick_best_thumbnail(info: dict, fallback_page_url: str, preview_dir: Path | None, log_fn: Callable[[str], None] | None = None) -> tuple[str, str]:
    """Download the best working preview thumbnail into preview_dir."""
    thumbnails = info.get("thumbnails") or []
    candidates = []
    primary_url = info.get("thumbnail") or ""
    if primary_url:
        candidates.append({"url": primary_url, "width": 0, "height": 0})
    candidates.extend(item for item in thumbnails if isinstance(item, dict) and item.get("url"))
    candidates = sorted(
        {item.get("url"): item for item in candidates if item.get("url")}.values(),
        key=lambda item: (item.get("width") or 0) * (item.get("height") or 0),
        reverse=True,
    )
    page_url = str(info.get("webpage_url") or fallback_page_url)
    for candidate in candidates:
        candidate_url = str(candidate.get("url") or "")
        cached_path = _download_preview(candidate_url, page_url, preview_dir)
        if cached_path:
            return candidate_url, cached_path
    if candidates and log_fn:
        log_fn("Не удалось скачать обложку: источник не отдал изображение. Ссылка сохранена для повторной попытки.")
    return (str(candidates[0].get("url") or "") if candidates else ""), ""


class MetadataWorker(QThread):
    """Fetch video/playlist preview metadata and real available heights without downloading."""
    loaded = Signal(dict)
    failed = Signal(str)

    def __init__(self, url: str, ffmpeg_dir: Path | None = None, preview_dir: Path | None = None, allow_playlist: bool = False, cookies_browser: str = "") -> None:
        super().__init__()
        self.url = url.strip()
        self.ffmpeg_dir = ffmpeg_dir
        self.preview_dir = preview_dir
        self.allow_playlist = bool(allow_playlist)
        self.cookies_browser = str(cookies_browser or "").strip().lower()
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        if not self.url or self._cancel_event.is_set():
            return
        yt_dlp = _get_yt_dlp()
        opts: dict = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "noplaylist": not self.allow_playlist,
            "socket_timeout": 15,
            "extractor_retries": 2,
        }
        if self.allow_playlist:
            opts["extract_flat"] = "in_playlist"
        if self.cookies_browser:
            opts["cookiesfrombrowser"] = (self.cookies_browser,)
        _configure_js_runtime(opts, self.ffmpeg_dir, log_fn=None)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.url, download=False) or {}
            if self._cancel_event.is_set():
                return

            entries = info.get("entries")
            is_playlist = entries is not None or info.get("_type") in ("playlist", "multi_video")
            entry_list = [e for e in (entries or []) if isinstance(e, dict)] if is_playlist else []
            entry_count = len(entry_list) if entry_list else int(info.get("playlist_count") or 0)

            title = str(info.get("title") or info.get("playlist_title") or "Без названия")
            uploader = str(info.get("uploader") or info.get("channel") or info.get("creator") or "")
            duration = int(info.get("duration") or 0)

            heights: set[int] = set()
            if not is_playlist:
                for fmt in (info.get("formats") or []):
                    vcodec = str(fmt.get("vcodec") or "none")
                    height = fmt.get("height")
                    if vcodec != "none" and isinstance(height, int) and height >= 144:
                        heights.add(height)

            thumb_source = info
            if is_playlist and not thumb_source.get("thumbnail") and not thumb_source.get("thumbnails") and entry_list:
                thumb_source = entry_list[0]
            thumbnail_url, thumbnail_path = _pick_best_thumbnail(thumb_source, self.url, self.preview_dir)
            if self._cancel_event.is_set():
                return

            self.loaded.emit({
                "url": self.url,
                "title": title,
                "uploader": uploader,
                "duration": duration,
                "is_playlist": is_playlist,
                "entry_count": entry_count,
                "heights": sorted(heights, reverse=True),
                "thumbnail_url": thumbnail_url,
                "thumbnail_path": thumbnail_path,
            })
        except Exception as exc:
            if not self._cancel_event.is_set():
                self.failed.emit(str(exc))


def _safe_folder_name(name: str) -> str:
    """Sanitize a playlist/channel title for use as a Windows folder name."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", name or "").strip().rstrip(". ")
    return cleaned[:100].strip().rstrip(". ") or "Playlist"


class DownloadWorker(QThread):
    progress = Signal(float, str)   # percent (0..100), status_text
    log_line = Signal(str)
    finished_ok = Signal(str)
    finished_meta = Signal(dict)
    finished_err = Signal(str)

    def __init__(self, req: DownloadRequest) -> None:
        super().__init__()
        self.req = req
        self._cancel_event = threading.Event()
        self._process_lock = threading.Lock()
        self._active_process: subprocess.Popen | None = None
        self._files_before_task: set[Path] = set()

    @property
    def _cancelled(self) -> bool:
        return self._cancel_event.is_set()

    def cancel(self) -> None:
        """Request cancellation and immediately stop an active FFmpeg encode."""
        self._cancel_event.set()
        with self._process_lock:
            process = self._active_process
        if process is not None and process.poll() is None:
            try:
                process.terminate()
            except OSError:
                try:
                    process.kill()
                except OSError:
                    pass

    def _raise_if_cancelled(self) -> None:
        if self._cancelled:
            raise _get_yt_dlp().utils.DownloadCancelled("Отменено пользователем")

    def _cleanup_cancelled_files(self) -> None:
        """Delete only files created in the destination folder by this task."""
        root = self.req.output_dir
        if not root.exists():
            return
        try:
            # yt-dlp writes to the selected output folder root; don't walk or touch
            # unrelated user subfolders.
            for path in root.iterdir():
                try:
                    if path.is_file() and path.resolve() not in self._files_before_task:
                        path.unlink(missing_ok=True)
                except OSError:
                    pass
        except OSError:
            pass

    def _build_ydl_opts(self) -> dict:
        req = self.req
        req.output_dir.mkdir(parents=True, exist_ok=True)
        if detect_source(req.url) == "TikTok":
            try:
                import curl_cffi  # noqa: F401 - optional yt-dlp browser impersonation backend
            except ImportError:
                self.log_line.emit(
                    "WARN: Для TikTok не установлен curl-cffi. Запусти install_youtube_support.bat "
                    "или install_youtube_support.py из среды Python, в которой работает DaunLoader."
                )
        # Default to saving directly into the output folder. Subfolders are created
        # in run() only when a URL actually resolves to a playlist/channel.
        outtmpl = str(req.output_dir / "%(title).180B.%(ext)s")

        last_progress_emit = 0.0

        def hook(d: dict) -> None:
            nonlocal last_progress_emit
            self._raise_if_cancelled()

            info_dict = d.get("info_dict") or {}
            pl_index = info_dict.get("playlist_index")
            pl_count = info_dict.get("n_entries") or info_dict.get("playlist_count")
            prefix = f"[{pl_index}/{pl_count}] " if (req.download_playlist and pl_index and pl_count) else ""

            status = d.get("status")
            if status == "downloading":
                now = time.monotonic()
                if now - last_progress_emit < 0.15:
                    return
                last_progress_emit = now
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                downloaded = d.get("downloaded_bytes") or 0
                pct = (downloaded / total * 100.0) if total else 0.0
                speed = _clean_ansi(d.get("_speed_str") or "")
                eta = _clean_ansi(d.get("_eta_str") or "")
                msg = f"{prefix}Загрузка: {pct:.1f}%"
                if speed:
                    msg += f" · {speed}"
                if eta:
                    msg += f" · ETA {eta}"
                self.progress.emit(min(max(pct, 0.0), 100.0), msg)
            elif status == "finished":
                last_progress_emit = time.monotonic()
                self.progress.emit(98.0, f"{prefix}Обработка и склейка...")

        class Logger:
            def __init__(self, emit_fn: Callable[[str], None]) -> None:
                self._emit = emit_fn

            def debug(self, msg: str) -> None:
                if msg.startswith("[download] Destination:") or msg.startswith("[Merger]"):
                    self._emit(_clean_ansi(msg))

            def warning(self, msg: str) -> None:
                self._emit("WARN: " + _clean_ansi(msg))

            def error(self, msg: str) -> None:
                self._emit("ERR: " + _clean_ansi(msg))

        opts: dict = {
            "outtmpl": outtmpl,
            "progress_hooks": [hook],
            "logger": Logger(self.log_line.emit),
            "noplaylist": not req.download_playlist,
            "ignoreerrors": "only_download" if req.download_playlist else False,
            "quiet": True,
            "no_warnings": True,
            # Covers are shown from their remote URL in the library, never saved beside media.
            "writethumbnail": False,
            "windowsfilenames": True,
            # Retry transient CDN failures (including short-lived 403 responses)
            # while keeping fragment concurrency modest to avoid rate spikes.
            "retries": 10,
            "fragment_retries": 10,
            "extractor_retries": 5,
            "file_access_retries": 3,
            "concurrent_fragment_downloads": 2,
        }

        if req.ffmpeg_dir and (req.ffmpeg_dir / "ffmpeg.exe").exists():
            opts["ffmpeg_location"] = str(req.ffmpeg_dir)
        cookies_browser = str(req.cookies_browser or "").strip().lower()
        if cookies_browser:
            opts["cookiesfrombrowser"] = (cookies_browser,)
            self.log_line.emit(f"Cookies: используются из браузера {cookies_browser}.")

        # Modern YouTube formats need the yt-dlp EJS challenge solver and a
        # supported JS runtime. Deno is preferred; Node is a fallback.
        _configure_js_runtime(opts, req.ffmpeg_dir, log_fn=self.log_line.emit)

        height_filter = "" if req.quality == "best" else f"[height<={req.quality}]"

        if req.mode == "audio":
            opts["format"] = "bestaudio/best"
            bitrate = re.sub(r"[^0-9]", "", str(req.audio_bitrate or "192")) or "192"
            postprocessors = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": req.audio_codec,
                    "preferredquality": bitrate if req.audio_codec in ("mp3", "m4a") else "0",
                }
            ]
            # Embed metadata tags and cover art directly inside MP3/M4A files.
            # yt-dlp removes the temporary thumbnail file automatically after embedding.
            if req.audio_codec in ("mp3", "m4a"):
                opts["writethumbnail"] = True
                postprocessors.append({"key": "FFmpegMetadata", "add_metadata": True})
                postprocessors.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})
            opts["postprocessors"] = postprocessors
        elif req.mode == "video":
            # Prefer a muxed H.264/AAC MP4 source when H.264 is requested. This
            # avoids an unnecessary VP9/AV1 -> H.264 encode on common YouTube files.
            if req.video_codec in ("h264", "mov_h264"):
                opts["format"] = (
                    f"bestvideo[vcodec^=avc1]{height_filter}+bestaudio[ext=m4a]/"
                    f"best[ext=mp4]{height_filter}/best{height_filter}/best"
                )
                opts["merge_output_format"] = "mkv" if req.container == "avi" else "mp4"
            else:
                opts["format"] = f"bestvideo{height_filter}+bestaudio/best{height_filter}/best"
                opts["merge_output_format"] = "mkv"
        else:
            # av: видео + аудио. Keep H.264 sources in MP4 to avoid MKV->MP4 work.
            if req.video_codec in ("h264", "mov_h264"):
                opts["format"] = (
                    f"bestvideo[vcodec^=avc1]{height_filter}+bestaudio[ext=m4a]/"
                    f"best[ext=mp4]{height_filter}/best{height_filter}/best"
                )
                opts["merge_output_format"] = "mkv" if req.container == "avi" else "mp4"
            else:
                opts["format"] = f"bestvideo{height_filter}+bestaudio/best{height_filter}/best"
                opts["merge_output_format"] = "mkv"

        # Optional time-range trimming ("Скачать фрагмент").
        start_sec = _parse_time_to_seconds(req.clip_start)
        end_sec = _parse_time_to_seconds(req.clip_end)
        if start_sec is not None or end_sec is not None:
            range_start = 0.0 if start_sec is None else start_sec
            range_end = float("inf") if end_sec is None else end_sec
            if range_end > range_start:
                yt_dlp = _get_yt_dlp()
                opts["download_ranges"] = yt_dlp.utils.download_range_func(None, [(range_start, range_end)])
                opts["force_keyframes_at_cuts"] = True
                start_label = req.clip_start.strip() or "0:00"
                end_label = req.clip_end.strip() or "end"
                self.log_line.emit(f"Обрезка фрагмента: {start_label} → {end_label}")
            else:
                self.log_line.emit("WARN: Некорректный диапазон обрезки (конец <= начала); скачиваю целиком.")

        return opts

    def _probe_media_info(self, source: Path) -> tuple[str, str, bool | None, dict]:
        """Read video/audio codec names and first audio stream details in one ffprobe call."""
        ffprobe = (self.req.ffmpeg_dir / "ffprobe.exe") if self.req.ffmpeg_dir else None
        if not ffprobe or not ffprobe.exists():
            return "", "", None, {}
        cmd = [
            str(ffprobe), "-v", "error",
            "-show_entries", "stream=codec_type,codec_name,channels,channel_layout,sample_rate,sample_fmt",
            "-of", "json", str(source),
        ]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if result.returncode != 0:
                return "", "", None, {}
            streams = json.loads(result.stdout).get("streams", [])
            video = next((x.get("codec_name", "") for x in streams if x.get("codec_type") == "video"), "")
            audio_streams = [x for x in streams if x.get("codec_type") == "audio"]
            audio_details = audio_streams[0] if audio_streams else {}
            audio = audio_details.get("codec_name", "")
            return video, audio, bool(audio_streams), audio_details
        except (OSError, subprocess.SubprocessError, ValueError, TypeError):
            return "", "", None, {}

    @staticmethod
    def _avi_audio_layout_override(audio_details: dict) -> tuple[list[str], str]:
        """Repair undefined/UNSD channel labels before FFmpeg builds auto_aresample.

        Some social-video audio streams report channel positions as UNSD. FFmpeg's
        resampler cannot build a matrix from that layout. Explicitly assigning the
        conventional layout for the probed channel count makes the subsequent MP3
        or PCM conversion deterministic.
        """
        try:
            channels = int(audio_details.get("channels") or 0)
        except (TypeError, ValueError):
            channels = 0
        raw_layout = str(audio_details.get("channel_layout") or "").strip()
        normalized = raw_layout.casefold()
        layout_is_undefined = (
            not normalized
            or "unsd" in normalized
            or "unknown" in normalized
            or normalized in {"n/a", "none", "0 channels"}
        )
        layouts_by_channels = {
            1: "mono", 2: "stereo", 3: "2.1", 4: "4.0",
            5: "5.0", 6: "5.1", 7: "6.1", 8: "7.1",
        }
        inferred_layout = layouts_by_channels.get(channels)
        if layout_is_undefined and inferred_layout:
            return ["-channel_layout:a:0", inferred_layout], inferred_layout
        return [], ""

    def _ffmpeg_has_encoder(self, ffmpeg: Path, encoder_name: str) -> bool:
        """Check whether the bundled FFmpeg build includes a named encoder (cached)."""
        cache_key = str(ffmpeg)
        if cache_key not in _FFMPEG_ENCODERS_CACHE:
            encoders: set[str] = set()
            try:
                result = subprocess.run(
                    [str(ffmpeg), "-hide_banner", "-encoders"],
                    capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                if result.returncode == 0:
                    for line in (result.stdout + "\n" + result.stderr).splitlines():
                        match = re.match(r"^\s*[A-Z\.]{6}\s+([^\s]+)", line)
                        if match:
                            encoders.add(match.group(1))
                    _FFMPEG_ENCODERS_CACHE[cache_key] = encoders
                else:
                    return False
            except (OSError, subprocess.SubprocessError):
                return False
        return encoder_name in _FFMPEG_ENCODERS_CACHE[cache_key]

    def _transcode_video(self, info: dict) -> str:
        """Create the requested container; prefer stream-copy or NVENC over CPU encoding."""
        if self.req.mode not in ("video", "av"):
            return ""
        ffmpeg = (self.req.ffmpeg_dir / "ffmpeg.exe") if self.req.ffmpeg_dir else None
        if not ffmpeg or not ffmpeg.exists():
            raise RuntimeError("Для обработки видео нужен ffmpeg.exe рядом с программой.")

        candidates = [info.get("filepath"), info.get("_filename")]
        candidates.append(getattr(self, "_last_prepared_filename", ""))
        for item in info.get("requested_downloads") or []:
            candidates.extend([item.get("filepath"), item.get("_filename")])
        source = next((Path(x) for x in candidates if x and Path(x).is_file()), None)
        if source is None:
            raise RuntimeError("Не удалось определить скачанный видеофайл для обработки.")

        is_prores = self.req.video_codec == "prores"
        is_mov_h264 = self.req.video_codec == "mov_h264"
        is_avi = self.req.video_codec == "avi"
        suffix = ".mov" if (is_prores or is_mov_h264) else (".avi" if is_avi else ".mp4")
        video_codec, audio_codec, has_audio, probed_audio_details = self._probe_media_info(source)
        audio_details = probed_audio_details if is_avi and has_audio else {}
        avi_audio_input_args: list[str] = []
        avi_audio_layout = ""
        avi_audio_channels = 0
        avi_audio_rate = 48000
        try:
            avi_audio_channels = int(audio_details.get("channels") or 0)
        except (TypeError, ValueError):
            avi_audio_channels = 0
        try:
            probed_rate = int(audio_details.get("sample_rate") or 0)
            if probed_rate in (32000, 44100, 48000):
                avi_audio_rate = probed_rate
        except (TypeError, ValueError):
            pass
        if is_avi and has_audio:
            avi_audio_input_args, avi_audio_layout = self._avi_audio_layout_override(audio_details)
            layout_text = str(audio_details.get("channel_layout") or "не указана")
            self.log_line.emit(
                f"AVI: аудио {audio_details.get('codec_name') or audio_codec or 'неизвестно'}, "
                f"{avi_audio_channels or '?'} канал(а), {layout_text}, "
                f"{audio_details.get('sample_rate') or '?'} Hz."
            )
            if avi_audio_layout:
                self.log_line.emit(
                    f"AVI: FFmpeg сообщил неопределённую раскладку каналов; "
                    f"для {avi_audio_channels} канал(ов) назначена {avi_audio_layout}."
                )

        # Fast paths: compatible streams can be copied into a different container
        # without decoding/re-encoding, which is effectively limited by disk speed.
        if is_mov_h264 and video_codec == "h264":
            self.log_line.emit("MOV: исходный H.264 сохраняется без перекодирования (stream copy).")
        elif not is_prores and not is_avi and not is_mov_h264 and video_codec == "h264" and audio_codec in ("aac", "") and source.suffix.lower() == ".mp4":
            self.log_line.emit("H.264 уже готов: пропускаю повторное кодирование.")
            return str(source)

        target = source.with_suffix(suffix)
        if target.resolve() == source.resolve():
            target = source.with_name(source.stem + "_converted" + suffix)
        # Never delete an older completed export when the destination name exists.
        if target.exists():
            base = source.stem + "_converted"
            candidate = source.with_name(base + suffix)
            index = 2
            while candidate.exists():
                candidate = source.with_name(f"{base}_{index}{suffix}")
                index += 1
            target = candidate

        audio_args = ["-c:a", "copy"] if audio_codec == "aac" else ["-c:a", "aac", "-b:a", "192k"]
        attempts: list[tuple[str, list[str]]] = []

        if is_mov_h264:
            if video_codec == "h264":
                # Preserve H.264 bit-for-bit; only convert audio when it is not AAC.
                codec_args = ["-c:v", "copy", *audio_args]
                attempts.append(("MOV: перенос H.264 без перекодирования", codec_args))
            else:
                # The same UI option supports NVIDIA NVENC and AMD AMF. Try the
                # available hardware encoders in order; a driver failure falls
                # through to the next encoder and only then to a CPU fallback.
                if self._ffmpeg_has_encoder(ffmpeg, "h264_nvenc"):
                    nvenc_args = [
                        "-c:v", "h264_nvenc", "-preset", "p4", "-tune", "hq",
                        "-rc", "vbr", "-cq", "21", "-b:v", "0", "-pix_fmt", "yuv420p",
                        *audio_args,
                    ]
                    attempts.append(("MOV: NVIDIA NVENC", nvenc_args))
                if self._ffmpeg_has_encoder(ffmpeg, "h264_amf"):
                    amf_args = [
                        "-c:v", "h264_amf", "-usage", "transcoding", "-quality", "speed", "-rc", "cqp",
                        "-qp_i", "21", "-qp_p", "23", "-pix_fmt", "yuv420p",
                        *audio_args,
                    ]
                    attempts.append(("MOV: AMD AMF", amf_args))
                if not attempts:
                    self.log_line.emit("WARN: В этой сборке FFmpeg нет NVENC/AMF; будет использован быстрый CPU-кодировщик.")
                else:
                    self.log_line.emit("MOV: доступные GPU-кодировщики: " + ", ".join(label for label, _ in attempts) + ".")
                # Last-resort fallback; cancellation explicitly prevents this step.
                cpu_args = [
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                    "-pix_fmt", "yuv420p", *audio_args,
                ]
                attempts.append(("MOV: резервное кодирование CPU", cpu_args))
        elif is_prores:
            # Multi-core ProRes 422 Standard encoding:
            # - prores_ks supports slice-level threading (-thread_type slice -threads 0)
            #   and scales well on modern CPUs with 6+ logical threads.
            # - prores_aw with -threads 0 is faster on smaller CPUs or as fallback.
            cpu_threads = os.cpu_count() or 1
            profile_id = str(max(0, min(3, int(self.req.prores_profile))))
            profile_names = {"0": "Proxy", "1": "LT", "2": "Standard", "3": "HQ"}
            profile_label = profile_names.get(profile_id, "Standard")
            prores_ks_args = [
                "-c:v", "prores_ks", "-profile:v", profile_id, "-pix_fmt", "yuv422p10le",
                "-thread_type", "slice", "-threads", "0", "-mbs_per_slice", "8",
                *audio_args,
            ]
            prores_aw_args = [
                "-c:v", "prores_aw", "-profile:v", profile_id, "-pix_fmt", "yuv422p10le",
                "-threads", "0", *audio_args,
            ]
            has_prores_aw = self._ffmpeg_has_encoder(ffmpeg, "prores_aw")
            has_prores_ks = self._ffmpeg_has_encoder(ffmpeg, "prores_ks")
            if has_prores_ks and (cpu_threads >= 6 or not has_prores_aw):
                attempts.append((f"ProRes 422 {profile_label} (CPU, multi-core)", prores_ks_args))
                if has_prores_aw:
                    attempts.append((f"ProRes 422 {profile_label} (резервный prores_aw)", prores_aw_args))
                self.log_line.emit(
                    f"ProRes 422 {profile_label}: используется многопоточный prores_ks (slice, {cpu_threads} потоков)."
                )
            elif has_prores_aw:
                attempts.append((f"ProRes 422 {profile_label} (CPU, multi-core)", prores_aw_args))
                if has_prores_ks:
                    attempts.append((f"ProRes 422 {profile_label} (резервный prores_ks)", prores_ks_args))
                self.log_line.emit(
                    f"ProRes 422 {profile_label}: используется prores_aw (-threads 0, {cpu_threads} потоков)."
                )
            else:
                attempts.append((f"ProRes 422 {profile_label} (CPU)", prores_ks_args))
        elif is_avi:
            # TikTok and other social platforms may provide MP4 files with extra
            # data/subtitle tracks or unusual AAC/Opus audio layouts. Explicitly
            # select only the first video and optional first audio stream; AVI
            # cannot reliably mux every ancillary stream.
            avi_video_args = [
                "-map", "0:v:0", "-sn", "-dn",
                "-c:v", "mpeg4", "-vtag", "XVID", "-q:v", "3", "-pix_fmt", "yuv420p",
            ]
            if has_audio is False:
                # A silent source should not make FFmpeg build an empty audio graph.
                attempts.append(("Создание AVI (без аудио в исходнике)", [*avi_video_args, "-an"]))
            else:
                avi_audio_map = ["-map", "0:a:0?"]
                # Give AVI a conventional audio stream. TikTok sometimes labels
                # channel positions UNSD; the resampler then cannot initialize.
                # The input override above repairs that metadata before decoding,
                # and this fixed, widely supported output layout gives MP3/PCM a
                # predictable target instead of leaving FFmpeg to guess.
                output_channels = 1 if avi_audio_channels == 1 else 2
                audio_format_args = [
                    "-ar", str(avi_audio_rate), "-ac", str(output_channels),
                ]
                mp3_args = [
                    *avi_video_args, *avi_audio_map,
                    "-c:a", "libmp3lame", "-b:a", "192k", *audio_format_args,
                ]
                attempts.append(("Создание AVI (Xvid + MP3, нормализованное аудио)", mp3_args))
                # PCM is a second choice for systems/codecs where MP3 encoding
                # is unavailable; use the same explicit layout and sample rate.
                pcm_args = [
                    *avi_video_args, *avi_audio_map,
                    "-c:a", "pcm_s16le", *audio_format_args,
                ]
                attempts.append(("Создание AVI (Xvid + PCM, нормализованное аудио)", pcm_args))
                # Last resort: a valid silent AVI is preferable to losing the
                # downloaded video because a social-platform audio track is odd
                # or damaged. Existing output files are never overwritten.
                attempts.append(("Создание AVI (резервный вариант без звука)", [*avi_video_args, "-an"]))
        elif video_codec == "h264" and audio_codec in ("aac", ""):
            attempts.append(("Перенос без перекодирования", ["-c", "copy"]))
        else:
            self.log_line.emit("Источник не H.264 — выполняется однократное перекодирование.")
            attempts.append(("Преобразование видео", ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k"]))

        duration = float(info.get("duration") or 0.0)
        import tempfile

        def run_attempt(label: str, codec_args: list[str]) -> tuple[int, str]:
            self._raise_if_cancelled()
            # Avoid leaving a partial file from a failed hardware encode before retrying.
            try:
                if target.exists():
                    target.unlink()
            except OSError:
                pass
            # Skip +faststart for ProRes MOV: rewriting multi-GB intra-frame files
            # just to relocate the moov atom wastes significant time and disk I/O.
            container_args = [] if (is_avi or is_prores) else ["-movflags", "+faststart"]
            # Do not force single-threaded filtering for ProRes (yuv420p -> yuv422p10le).
            filter_thread_args = ["-threads", "0"] if is_prores else ["-filter_threads", "1"]
            cmd = [
                str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y",
                *filter_thread_args,
                *avi_audio_input_args, "-i", str(source),
                *codec_args, *container_args, "-progress", "pipe:1", "-nostats", str(target),
            ]
            last_ffmpeg_emit = 0.0
            with tempfile.TemporaryFile(mode="w+t", encoding="utf-8", errors="replace") as error_log:
                process = subprocess.Popen(
                    cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=error_log, text=True,
                    encoding="utf-8", errors="replace", bufsize=1,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                with self._process_lock:
                    self._active_process = process
                try:
                    # A cancel may race with Popen; check again after publishing the handle.
                    self._raise_if_cancelled()
                    assert process.stdout is not None
                    while True:
                        self._raise_if_cancelled()
                        line = process.stdout.readline()
                        if not line:
                            break
                        if line.startswith("out_time_ms=") and duration > 0:
                            now = time.monotonic()
                            if now - last_ffmpeg_emit < 0.2:
                                continue
                            last_ffmpeg_emit = now
                            try:
                                out_seconds = int(line.split("=", 1)[1].strip()) / 1_000_000.0
                                pct = max(0.0, min(100.0, out_seconds / duration * 100.0))
                                self.progress.emit(98.0, f"{label}: {pct:.0f}%")
                            except (ValueError, ZeroDivisionError):
                                pass
                    return_code = process.wait()
                    self._raise_if_cancelled()
                except _get_yt_dlp().utils.DownloadCancelled:
                    if process.poll() is None:
                        try:
                            process.terminate()
                        except OSError:
                            process.kill()
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                    raise
                except Exception:
                    if process.poll() is None:
                        process.kill()
                    process.wait()
                    raise
                finally:
                    if process.stdout is not None:
                        process.stdout.close()
                    with self._process_lock:
                        if self._active_process is process:
                            self._active_process = None
                error_log.seek(0)
                return return_code, error_log.read().strip()

        last_error = ""
        successful_label = ""
        for index, (label, codec_args) in enumerate(attempts):
            self._raise_if_cancelled()
            return_code, last_error = run_attempt(label, codec_args)
            if return_code == 0 and target.exists() and target.stat().st_size > 0:
                successful_label = label
                break
            if len(attempts) > 1 and index < len(attempts) - 1:
                if is_mov_h264:
                    self.log_line.emit(f"WARN: {label} не запустился; пробую следующий доступный кодировщик.")
                    error_label = "FFmpeg/GPU: "
                elif is_prores:
                    self.log_line.emit(f"WARN: {label} завершился ошибкой; пробую резервный кодировщик ProRes.")
                    error_label = "FFmpeg/ProRes: "
                elif is_avi:
                    self.log_line.emit(f"WARN: {label} не удалось; пробую резервный вариант AVI.")
                    error_label = "FFmpeg/AVI: "
                else:
                    error_label = "FFmpeg: "
                if last_error:
                    # Include the filter/muxer context, not only the final
                    # cascading "Invalid argument" line.
                    error_lines = [line.strip() for line in last_error.splitlines() if line.strip()]
                    self.log_line.emit(error_label + "\n".join(error_lines[-4:]))
        else:
            detail = [line.strip() for line in last_error.splitlines() if line.strip()]
            # Keep the tail of FFmpeg diagnostics: the final af#... line is often
            # only a consequence of an earlier muxer/stream-mapping error.
            message = "\n".join(detail[-4:]) if detail else f"код {return_code}"
            raise RuntimeError("Ошибка обработки FFmpeg: " + message)

        if is_avi and successful_label == "Создание AVI (резервный вариант без звука)":
            self.log_line.emit("WARN: Аудиодорожка несовместима или повреждена; AVI создан без звука.")
        self._raise_if_cancelled()
        try:
            source.unlink()
        except OSError:
            pass
        return str(target)

    def run(self) -> None:
        yt_dlp = _get_yt_dlp()
        try:
            self.req.output_dir.mkdir(parents=True, exist_ok=True)
            self._files_before_task = {p.resolve() for p in self.req.output_dir.iterdir() if p.is_file()}
            opts = self._build_ydl_opts()
            if self.req.download_playlist:
                # Probe cheaply before downloading so single videos are NEVER placed
                # inside a channel/playlist subfolder even if the checkbox is enabled.
                probe_opts = {
                    "quiet": True,
                    "no_warnings": True,
                    "skip_download": True,
                    "noplaylist": False,
                    "extract_flat": "in_playlist",
                    "socket_timeout": 15,
                }
                if "js_runtimes" in opts:
                    probe_opts["js_runtimes"] = opts["js_runtimes"]
                if "cookiesfrombrowser" in opts:
                    probe_opts["cookiesfrombrowser"] = opts["cookiesfrombrowser"]
                try:
                    with yt_dlp.YoutubeDL(probe_opts) as probe_ydl:
                        probe_info = probe_ydl.extract_info(self.req.url, download=False, process=False) or {}
                    probe_is_playlist = (
                        probe_info.get("entries") is not None
                        or probe_info.get("_type") in ("playlist", "multi_video")
                    )
                    if probe_is_playlist:
                        folder_name = _safe_folder_name(str(probe_info.get("title") or "Playlist"))
                        opts["outtmpl"] = str(
                            self.req.output_dir / folder_name / "%(playlist_index&{:02d} - |)s%(title).160B.%(ext)s"
                        )
                except Exception:
                    pass
            self.log_line.emit(f"Старт ({self.req.mode}): {self.req.url}")
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.req.url, download=True) or {}
                raw_entries = info.get("entries")
                is_playlist = self.req.download_playlist and (
                    raw_entries is not None or info.get("_type") in ("playlist", "multi_video")
                )
                if is_playlist:
                    entries = [e for e in (raw_entries or []) if isinstance(e, dict)]
                    playlist_title = info.get("title") or "Плейлист"
                    processed = 0
                    for idx, entry in enumerate(entries, start=1):
                        self._raise_if_cancelled()
                        entry_title = entry.get("title") or f"Файл {idx}"
                        self._last_prepared_filename = ""
                        try:
                            self._last_prepared_filename = ydl.prepare_filename(entry)
                        except Exception:
                            pass
                        try:
                            encoded_path = self._transcode_video(entry)
                            if encoded_path:
                                self.log_line.emit(f"[{idx}/{len(entries)}] Видео закодировано: {Path(encoded_path).name}")
                        except Exception as entry_exc:
                            if self._cancelled:
                                raise
                            self.log_line.emit(f"WARN: [{idx}/{len(entries)}] {entry_title}: {entry_exc}")
                        try:
                            file_stem = Path(ydl.prepare_filename(entry)).stem
                        except Exception:
                            file_stem = entry_title
                        thumb_url, thumb_path = _pick_best_thumbnail(entry, self.req.url, self.req.preview_dir)
                        self.finished_meta.emit({
                            "file_stem": file_stem,
                            "title": entry_title,
                            "thumbnail_url": str(thumb_url or ""),
                            "thumbnail_path": thumb_path,
                        })
                        processed += 1
                    self.progress.emit(100.0, "Готово")
                    self.finished_ok.emit(f"Плейлист сохранён: {playlist_title} ({processed} шт.)")
                    return

                title = info.get("title") or "Файл"
                try:
                    self._last_prepared_filename = ydl.prepare_filename(info)
                except Exception:
                    self._last_prepared_filename = ""
                self._raise_if_cancelled()
                encoded_path = self._transcode_video(info)
                self._raise_if_cancelled()
                if encoded_path:
                    self.log_line.emit(f"Видео закодировано: {Path(encoded_path).name}")
                try:
                    file_stem = Path(ydl.prepare_filename(info)).stem
                except Exception:
                    file_stem = title
                thumbnail_url, thumbnail_path = _pick_best_thumbnail(
                    info, self.req.url, self.req.preview_dir, log_fn=self.log_line.emit
                )
                self.finished_meta.emit({
                    "file_stem": file_stem,
                    "title": title,
                    "thumbnail_url": str(thumbnail_url or ""),
                    "thumbnail_path": thumbnail_path,
                })
            self.progress.emit(100.0, "Готово")
            self.finished_ok.emit(f"Сохранено: {title}")
        except yt_dlp.utils.DownloadCancelled:
            self.cancel()
            self._cleanup_cancelled_files()
            self.finished_err.emit("Загрузка отменена. Временные и частично скачанные файлы удалены.")
        except Exception as exc:
            if self._cancelled:
                self.cancel()
                self._cleanup_cancelled_files()
                self.finished_err.emit("Загрузка отменена. Временные и частично скачанные файлы удалены.")
            else:
                self.finished_err.emit(str(exc))