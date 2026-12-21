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
from typing import Callable

from PySide6.QtCore import QThread, Signal
import yt_dlp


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


def _clean_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text).strip()


def _runtime_version(executable: str, runtime_name: str) -> tuple[int, ...]:
    """Read a runtime version without assuming that PATH points at a valid install."""
    try:
        result = subprocess.run(
            [executable, "--version"], capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=8,
        )
        output = (result.stdout or result.stderr or "").strip()
        match = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", output)
        if result.returncode == 0 and match:
            return tuple(int(part or 0) for part in match.groups())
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
            raise yt_dlp.utils.DownloadCancelled("Отменено пользователем")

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
        # Keep the original media title as the filename; do not append video IDs.
        outtmpl = str(req.output_dir / "%(title).180B.%(ext)s")

        def hook(d: dict) -> None:
            self._raise_if_cancelled()

            status = d.get("status")
            if status == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
                downloaded = d.get("downloaded_bytes") or 0
                pct = (downloaded / total * 100.0) if total else 0.0
                speed = _clean_ansi(d.get("_speed_str") or "")
                eta = _clean_ansi(d.get("_eta_str") or "")
                msg = f"Загрузка: {pct:.1f}%"
                if speed:
                    msg += f" · {speed}"
                if eta:
                    msg += f" · ETA {eta}"
                self.progress.emit(min(max(pct, 0.0), 100.0), msg)
            elif status == "finished":
                self.progress.emit(98.0, "Обработка и склейка...")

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
            "noplaylist": True,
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

        # Modern YouTube formats need the yt-dlp EJS challenge solver and a
        # supported JS runtime. Deno is preferred; Node is a fallback.
        deno_path = _find_deno(req.ffmpeg_dir)
        node_path = shutil.which("node")
        runtime_path = None
        runtime_name = None
        if deno_path:
            version = _runtime_version(deno_path, "deno")
            if version >= (2, 3, 0):
                runtime_path, runtime_name = deno_path, "deno"
                # The installer provides yt-dlp[default], which includes yt-dlp-ejs.
                # Keep the installed solver local rather than downloading it per run.
            else:
                self.log_line.emit("WARN: Найден Deno, но нужен Deno 2.3.0 или новее.")
        if runtime_path is None and node_path:
            version = _runtime_version(node_path, "node")
            if version >= (22, 0, 0):
                runtime_path, runtime_name = node_path, "node"
                # The default yt-dlp extra includes the EJS challenge solver package.
            else:
                self.log_line.emit("WARN: Найден Node.js, но нужен Node.js 22 или новее.")
        if runtime_path:
            opts["js_runtimes"] = {runtime_name: {"path": runtime_path}}
            self.log_line.emit(f"JavaScript runtime: {runtime_name} ({'.'.join(map(str, version))})")
            if runtime_name == "deno":
                self.log_line.emit("YouTube EJS: разрешена загрузка актуальных скриптов из npm.")
            else:
                self.log_line.emit("YouTube EJS: разрешена загрузка актуальных скриптов с GitHub.")
        else:
            self.log_line.emit(
                "WARN: Для актуального YouTube-извлечения нужен Deno >= 2.3 или Node.js >= 22. "
                "Запусти install_youtube_support.bat из папки программы."
            )

        height_filter = "" if req.quality == "best" else f"[height<={req.quality}]"

        if req.mode == "audio":
            opts["format"] = "bestaudio/best"
            opts["postprocessors"] = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": req.audio_codec,
                    "preferredquality": "192" if req.audio_codec == "mp3" else "0",
                }
            ]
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

        return opts

    def _probe_stream_codecs(self, source: Path) -> tuple[str, str, bool | None]:
        ffprobe = (self.req.ffmpeg_dir / "ffprobe.exe") if self.req.ffmpeg_dir else None
        if not ffprobe or not ffprobe.exists():
            return "", "", None
        cmd = [str(ffprobe), "-v", "error", "-show_entries", "stream=codec_type,codec_name", "-of", "json", str(source)]
        result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        if result.returncode != 0:
            return "", "", None
        try:
            streams = json.loads(result.stdout).get("streams", [])
            video = next((x.get("codec_name", "") for x in streams if x.get("codec_type") == "video"), "")
            audio_streams = [x for x in streams if x.get("codec_type") == "audio"]
            audio = audio_streams[0].get("codec_name", "") if audio_streams else ""
            return video, audio, bool(audio_streams)
        except (ValueError, TypeError):
            return "", "", None

    def _probe_audio_details(self, source: Path) -> dict:
        """Read the first audio stream's technical metadata for safe AVI handling."""
        ffprobe = (self.req.ffmpeg_dir / "ffprobe.exe") if self.req.ffmpeg_dir else None
        if not ffprobe or not ffprobe.exists():
            return {}
        cmd = [
            str(ffprobe), "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,channels,channel_layout,sample_rate,sample_fmt",
            "-of", "json", str(source),
        ]
        try:
            result = subprocess.run(
                cmd, capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if result.returncode != 0:
                return {}
            streams = json.loads(result.stdout).get("streams", [])
            return streams[0] if streams else {}
        except (OSError, subprocess.SubprocessError, ValueError, TypeError):
            return {}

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
        """Check whether the bundled FFmpeg build includes a named encoder."""
        try:
            result = subprocess.run(
                [str(ffmpeg), "-hide_banner", "-encoders"],
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if result.returncode != 0:
                return False
            return any(
                re.search(r"\b" + re.escape(encoder_name) + r"\b", line) is not None
                for line in (result.stdout + "\n" + result.stderr).splitlines()
            )
        except (OSError, subprocess.SubprocessError):
            return False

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
        video_codec, audio_codec, has_audio = self._probe_stream_codecs(source)
        audio_details = self._probe_audio_details(source) if is_avi and has_audio else {}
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
            # prores_aw is generally the faster FFmpeg ProRes implementation. It is
            # still CPU encoding; use the standard ProRes 422 profile for editing.
            if self._ffmpeg_has_encoder(ffmpeg, "prores_aw"):
                codec_args = ["-c:v", "prores_aw", "-profile:v", "2", "-pix_fmt", "yuv422p10le", *audio_args]
                attempts.append(("ProRes MOV (CPU)", codec_args))
                fallback_args = ["-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le", "-threads", "0", *audio_args]
                attempts.append(("ProRes MOV (резервный CPU-кодировщик)", fallback_args))
                self.log_line.emit("ProRes: сначала используется prores_aw; он может кодировать быстрее, но всё равно нагружает CPU.")
            else:
                codec_args = ["-c:v", "prores_ks", "-profile:v", "2", "-pix_fmt", "yuv422p10le", "-threads", "0", *audio_args]
                attempts.append(("ProRes MOV (CPU)", codec_args))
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
            container_args = [] if is_avi else ["-movflags", "+faststart"]
            cmd = [
                str(ffmpeg), "-hide_banner", "-loglevel", "error", "-y",
                "-filter_threads", "1",
                *avi_audio_input_args, "-i", str(source),
                *codec_args, *container_args, "-progress", "pipe:1", "-nostats", str(target),
            ]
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
                            try:
                                out_seconds = int(line.split("=", 1)[1].strip()) / 1_000_000.0
                                pct = max(0.0, min(100.0, out_seconds / duration * 100.0))
                                self.progress.emit(98.0, f"{label}: {pct:.0f}%")
                            except (ValueError, ZeroDivisionError):
                                pass
                    return_code = process.wait()
                    self._raise_if_cancelled()
                except yt_dlp.utils.DownloadCancelled:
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
                    self.log_line.emit("WARN: prores_aw завершился ошибкой; пробую prores_ks.")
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
        try:
            self.req.output_dir.mkdir(parents=True, exist_ok=True)
            self._files_before_task = {p.resolve() for p in self.req.output_dir.iterdir() if p.is_file()}
            opts = self._build_ydl_opts()
            self.log_line.emit(f"Старт ({self.req.mode}): {self.req.url}")
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(self.req.url, download=True) or {}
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
                thumbnails = info.get("thumbnails") or []
                candidates = []
                primary_url = info.get("thumbnail") or ""
                if primary_url:
                    candidates.append({"url": primary_url, "width": 0, "height": 0})
                candidates.extend(item for item in thumbnails if item.get("url"))
                # Try several provider variants: the first URL can be expired or blocked.
                candidates = sorted(
                    {item.get("url"): item for item in candidates if item.get("url")}.values(),
                    key=lambda item: (item.get("width") or 0) * (item.get("height") or 0),
                    reverse=True,
                )
                page_url = str(info.get("webpage_url") or self.req.url)
                thumbnail_url = ""
                thumbnail_path = ""
                for candidate in candidates:
                    candidate_url = str(candidate.get("url") or "")
                    cached_path = _download_preview(candidate_url, page_url, self.req.preview_dir)
                    if cached_path:
                        thumbnail_url = candidate_url
                        thumbnail_path = cached_path
                        break
                if candidates and not thumbnail_path:
                    self.log_line.emit("Не удалось скачать обложку: источник не отдал изображение. Ссылка сохранена для повторной попытки.")
                    thumbnail_url = str(candidates[0].get("url") or "")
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