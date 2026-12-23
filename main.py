from __future__ import annotations

import json
import re
import hashlib
import tempfile
import time
import os
import subprocess
import urllib.request
from pathlib import Path
import sys

# Prefer GPU video decoding on Windows when the installed driver/backend supports it.
# Qt Multimedia treats this as a priority list, not a mandatory decoder.
if sys.platform == "win32":
    os.environ.setdefault("QT_FFMPEG_DECODING_HW_DEVICE_TYPES", "d3d11va,dxva2")

from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QParallelAnimationGroup,
    QRect,
    QSize,
    QRectF,
    Qt,
    QThread,
    QTime,
    QTimer,
    QUrl,
    QStandardPaths,
    Property,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
)
from PySide6.QtGui import QDesktopServices
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkRequest
from PySide6.QtGui import QMovie, QImage
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QCheckBox,
    QDialog,
    QFileDialog,
    QScrollArea,
    QToolButton,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPlainTextEdit,
    QProgressBar,
    QAbstractItemView,
    QPushButton,
    QSlider,
    QStackedWidget,
    QSizePolicy,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
    QMessageBox,
    QSystemTrayIcon,
    QMenu,
    QSizeGrip,

)

from downloader import DownloadRequest, DownloadWorker, MetadataWorker, _find_deno, detect_source


I18N = {
    "RU": {
        "nav_download": "Скачивание",
        "nav_logs": "Логи и очередь",
        "nav_settings": "Настройки",
        "nav_library": "Скачанные файлы",
        "library_empty": "Здесь появятся скачанные видео и аудио.",
        "local_build": "LOCAL BUILD",
        "ffmpeg_ok": "FFmpeg: найден",
        "ffmpeg_missing": "FFmpeg: не найден",
        "dl_title": "Скачивание медиа",
        "dl_badge_idle": "YouTube / SC / TT / IG",
        "dl_hint": "Вставь ссылку на ролик или трек, выбери режим и формат — всё остальное подхватится само.",
        "url_placeholder": "Вставь ссылку сюда...",
        "mode_av": "Видео + аудио",
        "mode_audio": "Только аудио",
        "mode_video": "Только видео",
        "quality_label": "Качество:",
        "quality_max": "Макс",
        "format_label": "Формат:",
        "audio_codec_label": "Аудиокодек:",
        "audio_bitrate_label": "Битрейт:",
        "btn_download": "Скачать",
        "btn_add_queue": "В очередь",
        "btn_paste": "Вставить",
        "btn_cancel": "Отменить",
        "playlist_toggle": "Скачать плейлист / канал",
        "clip_toggle": "Скачать фрагмент:",
        "clip_start_placeholder": "Начало (00:00)",
        "clip_end_placeholder": "Конец (01:30)",
        "preview_loading": "Получение информации о ролике…",
        "preview_playlist": "Плейлист / канал",
        "preview_items": "шт.",
        "preview_formats": "Доступно:",
        "queue_title": "Очередь загрузок",
        "queue_empty": "Очередь пуста",
        "queue_remove": "Убрать выбранное",
        "queue_clear": "Очистить",
        "queue_added": "Добавлено в очередь:",
        "status_ready": "Готов к работе",
        "status_need_url": "Вставь ссылку.",
        "status_error": "Ошибка",
        "logs_title": "Логи yt-dlp",
        "settings_title": "Настройки",
        "dir_prefix": "Папка:",
        "btn_pick_dir": "Выбрать папку",
        "dir_dialog": "Папка сохранений",
        "theme_title": "Оформление фона",
        "btn_custom_bg": "Свой фон",
        "btn_reset_bg": "По умолчанию",
        "bg_dialog": "Выбор картинки фона",
        "bg_filter": "Медиа (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.mp4 *.m4v *.mov *.avi *.mkv)",
        "dim_label": "Затемнение:",
        "tray_hide": "Скрыть в трей",
        "tray_show": "Открыть DaunLoader",
        "tray_exit": "Выход",
        "tray_tip": "DaunLoader работает в фоне",
        "minimize_to_tray": "Сворачивать в трей при закрытии",
        "tray_hint": "При закрытии окно будет скрыто в системный трей.",
        "clear_cache": "Очистить кэш обложек",
        "check_updates": "Проверить обновления yt-dlp",
        "checking_updates": "Проверка обновлений…",
        "cache_cleared": "Кэш обложек очищен.",
        "source_other": "Другое",
        "library_search_placeholder": "Поиск по названию или папке...",
        "library_filter_all": "Все",
        "library_filter_video": "Видео",
        "library_filter_audio": "Аудио",
        "library_select_all": "Выбрать все",
        "library_delete_selected": "Удалить выбранные",
        "cookies_title": "Cookies из браузера",
        "cookies_hint": "Помогает скачивать приватные и возрастные видео. Закрыть браузер не обязательно, но Chrome/Edge могут блокировать файл cookies.",
        "cookies_none": "Не использовать",
        "tray_done_title": "DaunLoader — загрузка завершена",
    },
    "EN": {
        "nav_download": "Download",
        "nav_logs": "Logs, Queue",
        "nav_settings": "Settings",
        "nav_library": "Downloads",
        "library_empty": "Your downloaded videos and audio will appear here.",
        "local_build": "LOCAL BUILD",
        "ffmpeg_ok": "FFmpeg: found",
        "ffmpeg_missing": "FFmpeg: missing",
        "dl_title": "Media Downloader",
        "dl_badge_idle": "YouTube / SC / TT / IG",
        "dl_hint": "Paste a video or track link, pick a mode and format — the rest adapts automatically.",
        "url_placeholder": "Paste link here...",
        "mode_av": "Video + Audio",
        "mode_audio": "Audio Only",
        "mode_video": "Video Only",
        "quality_label": "Quality:",
        "quality_max": "Max",
        "format_label": "Format:",
        "audio_codec_label": "Codec:",
        "audio_bitrate_label": "Bitrate:",
        "btn_download": "Download",
        "btn_add_queue": "Add to Queue",
        "btn_paste": "Paste",
        "btn_cancel": "Cancel",
        "playlist_toggle": "Download playlist / channel",
        "clip_toggle": "Download clip:",
        "clip_start_placeholder": "Start (00:00)",
        "clip_end_placeholder": "End (01:30)",
        "preview_loading": "Fetching video info…",
        "preview_playlist": "Playlist / Channel",
        "preview_items": "items",
        "preview_formats": "Available:",
        "queue_title": "Download Queue",
        "queue_empty": "Queue is empty",
        "queue_remove": "Remove selected",
        "queue_clear": "Clear",
        "queue_added": "Added to queue:",
        "status_ready": "Ready",
        "status_need_url": "Paste a link first.",
        "status_error": "Error",
        "logs_title": "yt-dlp Logs",
        "settings_title": "Settings",
        "dir_prefix": "Folder:",
        "btn_pick_dir": "Choose Folder",
        "dir_dialog": "Save Folder",
        "theme_title": "Background Appearance",
        "btn_custom_bg": "Custom BG",
        "btn_reset_bg": "Default",
        "bg_dialog": "Choose background image",
        "bg_filter": "Media (*.png *.jpg *.jpeg *.webp *.bmp *.gif *.mp4 *.m4v *.mov *.avi *.mkv)",
        "dim_label": "Dimming:",
        "tray_hide": "Hide to tray",
        "tray_show": "Open DaunLoader",
        "tray_exit": "Exit",
        "tray_tip": "DaunLoader is running in the background",
        "minimize_to_tray": "Hide to tray when closing",
        "tray_hint": "When you close the window, it will stay in the system tray.",
        "clear_cache": "Clear preview cache",
        "check_updates": "Check yt-dlp updates",
        "checking_updates": "Checking updates…",
        "cache_cleared": "Preview cache cleared.",
        "source_other": "Other",
        "library_search_placeholder": "Search by title or folder...",
        "library_filter_all": "All",
        "library_filter_video": "Video",
        "library_filter_audio": "Audio",
        "library_select_all": "Select all",
        "library_delete_selected": "Delete selected",
        "cookies_title": "Browser cookies",
        "cookies_hint": "Helps download private and age-restricted videos.",
        "cookies_none": "Disabled",
        "tray_done_title": "DaunLoader — download complete",
    },
}


QSS = """
QWidget#Shell {
    background-color: #09090B;
    color: #F4F4F5;
}
QFrame#TitleBar {
    background-color: rgba(14, 14, 18, 0.72);
    border-bottom: 1px solid rgba(255, 255, 255, 0.10);
}
QFrame#Sidebar {
    background-color: rgba(15, 15, 20, 0.60);
    border-right: 1px solid rgba(255, 255, 255, 0.10);
}
QFrame#ProfileCard {
    background-color: rgba(24, 24, 28, 0.62);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 12px;
}
QPushButton.WinBtn {
    background: transparent;
    border: none;
    color: #D4D4D8;
    font-family: "Segoe UI";
    font-size: 15px;
    font-weight: 400;
    min-width: 42px;
    max-width: 42px;
    min-height: 32px;
    max-height: 32px;
    border-radius: 0px;
    padding: 0px;
}
QPushButton.WinBtn:hover {
    background-color: rgba(255, 255, 255, 0.13);
    color: #FFFFFF;
}
QPushButton#CloseBtn:hover {
    background-color: #E81123;
    color: #FFFFFF;
}
QFrame#GlassCard {
    background-color: rgba(18, 18, 22, 0.60);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 20px;
}
QLabel#PageTitle {
    font-size: 24px;
    font-weight: 700;
    color: #FAFAFA;
}
QLabel#Muted {
    color: #B4B4BC;
    font-size: 13px;
}
QLabel#Badge {
    color: #F4F4F5;
    background-color: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 9px;
    padding: 4px 11px;
    font-size: 12px;
    font-weight: 600;
}
QLineEdit, QComboBox {
    background-color: rgba(12, 12, 16, 0.72);
    color: #F4F4F5;
    border: 1px solid rgba(255, 255, 255, 0.15);
    border-radius: 12px;
    padding: 10px 13px;
    font-size: 13px;
}
QLineEdit:focus, QComboBox:focus {
    border-color: rgba(255, 255, 255, 0.52);
}
QComboBox { padding-right: 30px; }
QComboBox::drop-down { border: 0; width: 28px; }
QComboBox QAbstractItemView {
    background-color: #17171D;
    color: #F4F4F5;
    border: 1px solid rgba(255, 255, 255, 0.22);
    border-radius: 8px;
    outline: 0;
    padding: 4px;
    selection-background-color: #393943;
    selection-color: #FFFFFF;
}
QComboBox QAbstractItemView::item {
    min-height: 28px;
    padding: 4px 10px;
    border-radius: 6px;
}
QPushButton#PrimaryBtn {
    background-color: rgba(255, 255, 255, 0.08);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.28);
    border-radius: 13px;
    padding: 12px 22px;
    font-size: 14px;
    font-weight: 700;
}
QPushButton#PrimaryBtn:hover {
    background-color: rgba(255, 255, 255, 0.14);
    border-color: rgba(255, 255, 255, 0.48);
}
QPushButton#SecondaryBtn {
    background-color: transparent;
    color: #E4E4E7;
    border: 1px solid rgba(255, 255, 255, 0.18);
    border-radius: 10px;
    padding: 8px 14px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#SecondaryBtn:hover {
    border-color: rgba(255, 255, 255, 0.40);
}
QSlider::groove:horizontal {
    height: 6px;
    background: rgba(82, 82, 91, 0.55);
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #F4F4F5;
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}
QProgressBar {
    background-color: rgba(12, 12, 16, 0.82);
    border: 1px solid rgba(255, 255, 255, 0.17);
    border-radius: 7px; padding: 1px; height: 12px;
    text-align: center;
}
QProgressBar::chunk {
    border-radius: 6px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #A1A1AA, stop:1 #FAFAFA);
}
QPlainTextEdit {
    background-color: rgba(12, 12, 16, 0.74);
    color: #E4E4E7;
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 14px;
    font-family: Consolas, monospace;
    font-size: 11px;
    padding: 10px;
}
"""


def _find_logo_pixmap(project_dir: Path) -> QPixmap | None:
    candidates = [
        project_dir / "Clueless-4x.png",
        project_dir / "logo.png",
        project_dir / "assets" / "Clueless-4x.png",
        project_dir / "assets" / "logo.png",
    ]
    for p in candidates:
        if p.is_file():
            pm = QPixmap(str(p))
            if not pm.isNull():
                return pm
    return None


def _draw_outline_selector(p: QPainter, rect: QRectF, radius: float = 11.0) -> None:
    p.setBrush(Qt.NoBrush)
    glow_pen = QPen(QColor(255, 255, 255, 24), 3.0)
    p.setPen(glow_pen)
    p.drawRoundedRect(rect, radius, radius)

    pen = QPen(QColor(255, 255, 255, 160), 1.35)
    p.setPen(pen)
    p.drawRoundedRect(rect, radius, radius)


class LangSwitch(QWidget):
    langChanged = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(76, 28)
        self.setCursor(Qt.PointingHandCursor)

        self._lang = "RU"
        self._thumb_x = 39.0

        self._anim = QPropertyAnimation(self, b"thumbX", self)
        self._anim.setDuration(240)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)

    def get_thumb_x(self) -> float:
        return self._thumb_x

    def set_thumb_x(self, val: float) -> None:
        self._thumb_x = val
        self.update()

    thumbX = Property(float, get_thumb_x, set_thumb_x)

    def set_lang(self, code: str, animate: bool = True) -> None:
        code = "EN" if code.upper() == "EN" else "RU"
        target_x = 3.0 if code == "EN" else 39.0
        self._lang = code

        self._anim.stop()
        if animate:
            self._anim.setStartValue(self._thumb_x)
            self._anim.setEndValue(target_x)
            self._anim.start()
        else:
            self._thumb_x = target_x
            self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.LeftButton:
            new_lang = "EN" if self._lang == "RU" else "RU"
            self.set_lang(new_lang, animate=True)
            self.langChanged.emit(new_lang)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        rect = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        p.setPen(QColor(255, 255, 255, 40))
        p.setBrush(QColor(18, 18, 24, 215))
        p.drawRoundedRect(rect, 7, 7)

        thumb = QRectF(self._thumb_x, 3.0, 34.0, self.height() - 6.0)
        p.setPen(QColor(255, 255, 255, 95))
        p.setBrush(QColor(244, 244, 245, 238))
        p.drawRoundedRect(thumb, 5, 5)

        font = p.font()
        font.setBold(True)
        font.setPointSize(9)
        p.setFont(font)

        p.setPen(QColor("#09090B") if self._lang == "EN" else QColor("#A1A1AA"))
        p.drawText(QRectF(3.0, 0.0, 34.0, self.height()), Qt.AlignCenter, "EN")

        p.setPen(QColor("#09090B") if self._lang == "RU" else QColor("#A1A1AA"))
        p.drawText(QRectF(39.0, 0.0, 34.0, self.height()), Qt.AlignCenter, "RU")
        p.end()


class LiquidNavBar(QWidget):
    indexChanged = Signal(int)

    def __init__(self, count: int = 3, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._count = count
        self._item_h = 46.0
        self._gap = 6.0
        self._index = 0
        self._slider_pos = 0.0
        self._labels = [""] * count
        self._icon_mode = False
        self._icon_paths = [
            Path(__file__).resolve().parent / "assets" / f"{name}.png"
            for name in ("download", "logs", "library", "settings")
        ]
        self._icons = [QPixmap(str(path)) for path in self._icon_paths]
        self._icons_scaled = [
            pm.scaled(23, 23, Qt.KeepAspectRatio, Qt.SmoothTransformation) if not pm.isNull() else QPixmap()
            for pm in self._icons
        ]

        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(int(count * self._item_h + max(0, count - 1) * self._gap))

        self._anim = QPropertyAnimation(self, b"sliderPos", self)
        self._anim.setDuration(280)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_slider_pos(self) -> float:
        return self._slider_pos

    def set_slider_pos(self, val: float) -> None:
        self._slider_pos = val
        self.update()

    sliderPos = Property(float, get_slider_pos, set_slider_pos)

    def set_labels(self, labels: list[str]) -> None:
        if len(labels) == self._count:
            self._labels = list(labels)
            self.update()

    def set_icon_mode(self, enabled: bool) -> None:
        self._icon_mode = bool(enabled)
        self.update()

    def current_index(self) -> int:
        return self._index

    def set_index(self, idx: int, animate: bool = True) -> None:
        idx = max(0, min(self._count - 1, idx))
        self._index = idx
        self._anim.stop()
        if animate:
            self._anim.setStartValue(self._slider_pos)
            self._anim.setEndValue(float(idx))
            self._anim.start()
        else:
            self._slider_pos = float(idx)
            self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.LeftButton:
            return
        step = self._item_h + self._gap
        idx = int(event.position().y() // step)
        idx = max(0, min(self._count - 1, idx))
        if idx != self._index:
            self.set_index(idx, animate=True)
            self.indexChanged.emit(idx)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = float(self.width())
        step = self._item_h + self._gap
        thumb_y = self._slider_pos * step
        thumb = QRectF(1.0, thumb_y + 1.0, w - 2.0, self._item_h - 2.0)
        _draw_outline_selector(p, thumb, radius=11.0)

        font = p.font()
        font.setPointSize(10)
        font.setBold(True)
        p.setFont(font)

        for i, text in enumerate(self._labels):
            active = abs(self._slider_pos - i) < 0.45
            if self._icon_mode:
                if i < len(self._icons_scaled) and not self._icons_scaled[i].isNull():
                    pm = self._icons_scaled[i]
                    p.setOpacity(1.0 if active else 0.72)
                    p.drawPixmap(int((w - pm.width()) / 2), int(i * step + (self._item_h - pm.height()) / 2), pm)
                    p.setOpacity(1.0)
            else:
                r = QRectF(14.0, i * step, w - 20.0, self._item_h)
                p.setPen(QColor("#FFFFFF") if active else QColor("#A1A1AA"))
                p.drawText(r, Qt.AlignVCenter | Qt.AlignLeft, text)
        p.end()


class LiquidModeBar(QWidget):
    modeChanged = Signal(str)

    MODES = ("av", "audio", "video")

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedHeight(44)
        self.setCursor(Qt.PointingHandCursor)

        self._index = 0
        self._slider_pos = 0.0
        self._labels = ["Видео + аудио", "Только аудио", "Только видео"]
        self._locked = False

        self._anim = QPropertyAnimation(self, b"sliderPos", self)
        self._anim.setDuration(260)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_slider_pos(self) -> float:
        return self._slider_pos

    def set_slider_pos(self, val: float) -> None:
        self._slider_pos = val
        self.update()

    sliderPos = Property(float, get_slider_pos, set_slider_pos)

    def set_labels(self, labels: list[str]) -> None:
        if len(labels) == 3:
            self._labels = labels
            self.update()

    def current_mode(self) -> str:
        return self.MODES[self._index]

    def set_locked(self, locked: bool) -> None:
        self._locked = locked
        self.update()

    def set_mode(self, mode: str, animate: bool = True) -> None:
        if mode not in self.MODES:
            return
        idx = self.MODES.index(mode)
        self._index = idx
        self._anim.stop()
        if animate:
            self._anim.setStartValue(self._slider_pos)
            self._anim.setEndValue(float(idx))
            self._anim.start()
        else:
            self._slider_pos = float(idx)
            self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() != Qt.LeftButton or self._locked:
            return
        seg_w = self.width() / 3.0
        idx = max(0, min(2, int(event.position().x() // seg_w)))
        mode = self.MODES[idx]
        if idx != self._index:
            self.set_mode(mode, animate=True)
            self.modeChanged.emit(mode)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w, h = float(self.width()), float(self.height())
        outer = QRectF(0.5, 0.5, w - 1.0, h - 1.0)

        p.setPen(QColor(255, 255, 255, 34))
        p.setBrush(QColor(12, 12, 16, 150))
        p.drawRoundedRect(outer, 13.0, 13.0)

        gap = 3.0
        seg_w = (w - gap * 2.0) / 3.0
        thumb_x = gap + self._slider_pos * seg_w
        thumb = QRectF(thumb_x, gap, seg_w, h - gap * 2.0)
        _draw_outline_selector(p, thumb, radius=10.0)

        font = p.font()
        font.setPointSize(10)
        font.setBold(True)
        p.setFont(font)

        for i, text in enumerate(self._labels):
            r = QRectF(gap + i * seg_w, 0.0, seg_w, h)
            active = abs(self._slider_pos - i) < 0.45
            if self._locked and i != 1:
                col = QColor(113, 113, 122, 150)
            else:
                col = QColor("#FFFFFF") if active else QColor("#A1A1AA")
            p.setPen(col)
            p.drawText(r, Qt.AlignCenter, text)
        p.end()


class WavesBackground(QWidget):
    """Background renderer for a still image, looping GIF or muted MP4."""
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._custom_path = ""
        self._custom_pixmap: QPixmap | None = None
        self._dimness = 55
        self._rendered_cache: QPixmap | None = None
        self._cache_key: tuple = ()
        self._movie: QMovie | None = None
        self._movie_scaled_cache: QPixmap | None = None
        self._movie_cache_size = QSize()
        self._player: QMediaPlayer | None = None
        self._audio: QAudioOutput | None = None
        self._video_sink: QVideoSink | None = None
        self._video_frame: QPixmap | None = None
        self._static_scaled_cache: QPixmap | None = None
        self._static_cache_size = QSize()
        self._last_video_present = 0.0
        self._video_present_interval = 1.0 / 20.0
        self._source_video_fps = 0.0
        self._last_video_source_time = None
        self._playback_allowed = True
        self._downloading = False

    def set_downloading(self, active: bool) -> None:
        # Pause animated backgrounds while downloading/encoding so CPU/GPU
        # resources go to yt-dlp and FFmpeg instead of background rendering.
        active = bool(active)
        if self._downloading != active:
            self._downloading = active
            self._sync_playback()

    def _stop_media(self) -> None:
        if self._movie is not None:
            self._movie.stop()
            self._movie.deleteLater()
            self._movie = None
        self._movie_scaled_cache = None
        self._movie_cache_size = QSize()
        if self._player is not None:
            self._player.stop()
            self._player.deleteLater()
            self._player = None
        if self._audio is not None:
            self._audio.deleteLater()
            self._audio = None
        if self._video_sink is not None:
            self._video_sink.deleteLater()
            self._video_sink = None
        self._video_frame = None
        self._static_scaled_cache = None
        self._static_cache_size = QSize()
        self._last_video_present = 0.0
        self._source_video_fps = 0.0
        self._last_video_source_time = None

    def _sync_playback(self) -> None:
        should_play = self._playback_allowed and not self._downloading
        if self._movie is not None:
            if should_play:
                if self._movie.state() == QMovie.MovieState.NotRunning:
                    self._movie.start()
                else:
                    self._movie.setPaused(False)
            else:
                self._movie.setPaused(True)
                if not self._playback_allowed:
                    self._movie_scaled_cache = None
        if self._player is not None:
            if should_play:
                self._player.play()
            else:
                self._player.pause()
                if not self._playback_allowed:
                    # Free the full-screen frame copy while hidden/inactive.
                    self._video_frame = None

    def set_playback_allowed(self, allowed: bool) -> None:
        self._playback_allowed = bool(allowed)
        self._sync_playback()

    def _movie_frame_changed(self, _frame_number: int) -> None:
        # Invalidate only the scaled frame; the source animation remains untouched.
        self._movie_scaled_cache = None
        self.update()

    def _restart_movie(self) -> None:
        # Some GIFs do not contain an infinite-loop extension. Restart those
        # when the decoder reaches the end, but never while the window is hidden.
        movie = self._movie
        if movie is not None and self._playback_allowed:
            QTimer.singleShot(0, lambda m=movie: m.start() if self._movie is m and self._playback_allowed else None)

    def _update_movie_decode_size(self) -> None:
        if self._movie is None:
            return
        source_size = self._movie.frameRect().size()
        if source_size.isEmpty():
            source_size = self._movie.currentPixmap().size()
        if source_size.isEmpty():
            return
        target = QSize(max(1, self.width()), max(1, self.height()))
        decode_size = source_size.scaled(target, Qt.KeepAspectRatioByExpanding)
        if self._movie.scaledSize() != decode_size:
            self._movie.setScaledSize(decode_size)
            self._movie_scaled_cache = None

    def _scaled_movie_frame(self) -> QPixmap:
        if self._movie is None:
            return QPixmap()
        source = self._movie.currentPixmap()
        if source.isNull():
            return QPixmap()
        target = QSize(max(1, self.width()), max(1, self.height()))
        if self._movie_scaled_cache is None or self._movie_cache_size != target:
            self._movie_scaled_cache = source
            self._movie_cache_size = target
        return self._movie_scaled_cache

    def apply_style(self, image_path: str, dimness: int) -> None:
        image_path = image_path or ""
        self._dimness = max(0, min(95, int(dimness)))
        if image_path != self._custom_path:
            self._stop_media()
            self._custom_path = image_path
            self._custom_pixmap = None
            self._cache_key = ()
            path = Path(image_path) if image_path else None
            suffix = path.suffix.lower() if path else ""
            if path and path.is_file() and suffix == ".gif":
                self._movie = QMovie(str(path))
                # CacheNone avoids retaining every decoded frame in RAM. The
                # current frame is scaled once and reused by paintEvent.
                self._movie.setCacheMode(QMovie.CacheNone)
                self._movie.jumpToFrame(0)
                # QMovie decodes every frame on its own timer. Slow only high-FPS
                # GIFs to a practical 15/20 FPS ceiling, reducing decoder work.
                delay_ms = max(1, int(self._movie.nextFrameDelay()))
                source_fps = 1000.0 / delay_ms
                target_fps = 15.0 if source_fps > 30.0 else 20.0
                if source_fps > target_fps:
                    self._movie.setSpeed(max(1, min(100, int(target_fps * 100.0 / source_fps))))
                self._update_movie_decode_size()
                self._movie.frameChanged.connect(self._movie_frame_changed)
                self._movie.finished.connect(self._restart_movie)
                self._sync_playback()
            elif path and path.is_file() and suffix in {".mp4", ".m4v", ".mov", ".avi", ".mkv"}:
                from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer, QVideoSink

                self._player = QMediaPlayer(self)
                self._audio = QAudioOutput(self)
                self._audio.setMuted(True)
                self._player.setAudioOutput(self._audio)
                self._video_sink = QVideoSink(self)
                self._video_sink.videoFrameChanged.connect(self._on_video_frame)
                self._player.setVideoOutput(self._video_sink)
                self._player.setLoops(QMediaPlayer.Loops.Infinite)
                # Keep native playback speed; throttle expensive frame conversion,
                # scaling and QWidget updates instead of slowing the actual video.
                self._video_present_interval = 1.0 / 20.0
                self._player.setSource(QUrl.fromLocalFile(str(path.resolve())))
                self._sync_playback()
            elif path and path.is_file():
                pm = QPixmap(str(path))
                self._custom_pixmap = pm if not pm.isNull() else None
        self.update()

    def _on_video_frame(self, frame) -> None:
        if not self._playback_allowed or self._downloading or not frame.isValid():
            return
        now = time.monotonic()
        # QVideoFrame timestamps are in microseconds. Detect the source cadence
        # without converting the frame, then choose a 20/15 FPS presentation cap.
        try:
            source_time = int(frame.startTime())
            if self._last_video_source_time is not None and source_time > self._last_video_source_time:
                delta_us = source_time - self._last_video_source_time
                if delta_us > 0:
                    self._source_video_fps = 1_000_000.0 / delta_us
                    target_fps = 15.0 if self._source_video_fps > 30.0 else 20.0
                    self._video_present_interval = 1.0 / target_fps
            if source_time >= 0:
                self._last_video_source_time = source_time
        except (AttributeError, TypeError, ValueError):
            pass
        # Avoid converting/scaling every decoded frame; only present at the cap.
        if now - self._last_video_present < self._video_present_interval:
            return
        self._last_video_present = now
        image = frame.toImage()
        if image.isNull():
            return
        # Crop to the target aspect ratio before scaling so we avoid allocating
        # an oversized intermediate buffer and copying it a second time.
        target_w, target_h = max(1, self.width()), max(1, self.height())
        src_w, src_h = image.width(), image.height()
        if src_w > 0 and src_h > 0:
            target_aspect = target_w / target_h
            src_aspect = src_w / src_h
            if src_aspect > target_aspect:
                crop_w = max(1, int(round(src_h * target_aspect)))
                crop_x = max(0, (src_w - crop_w) // 2)
                image = image.copy(crop_x, 0, crop_w, src_h)
            elif src_aspect < target_aspect:
                crop_h = max(1, int(round(src_w / target_aspect)))
                crop_y = max(0, (src_h - crop_h) // 2)
                image = image.copy(0, crop_y, src_w, crop_h)
        scaled = image.scaled(target_w, target_h, Qt.IgnoreAspectRatio, Qt.FastTransformation)
        self._video_frame = QPixmap.fromImage(scaled)
        self.update()

    def _build_waves_pixmap(self, w: int, h: int) -> QPixmap:
        pm = QPixmap(w, h)
        pm.fill(QColor("#09090B"))
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        base = QLinearGradient(0, 0, w, h)
        base.setColorAt(0.0, QColor("#09090B"))
        base.setColorAt(0.5, QColor("#18181B"))
        base.setColorAt(1.0, QColor("#09090B"))
        p.fillRect(QRectF(0, 0, w, h), base)
        p.end()
        return pm

    def _fit_cover(self, pm: QPixmap, w: int, h: int) -> QPixmap:
        scaled = pm.scaled(w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        x = max(0, (scaled.width() - w) // 2)
        y = max(0, (scaled.height() - h) // 2)
        return scaled.copy(x, y, w, h)

    def paintEvent(self, event) -> None:  # noqa: N802
        w, h = self.width(), self.height()
        if w <= 0 or h <= 0:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self._movie is not None and not self._movie.currentPixmap().isNull():
            pm = self._scaled_movie_frame()
        elif self._player is not None and self._video_frame is not None:
            pm = self._video_frame
        elif self._custom_pixmap is not None:
            target = QSize(w, h)
            if self._static_scaled_cache is None or self._static_cache_size != target:
                self._static_scaled_cache = self._fit_cover(self._custom_pixmap, w, h)
                self._static_cache_size = target
            pm = self._static_scaled_cache
        else:
            key = (w, h)
            if self._rendered_cache is None or self._cache_key != key:
                self._rendered_cache = self._build_waves_pixmap(w, h)
                self._cache_key = key
            pm = self._rendered_cache
        p.drawPixmap(0, 0, pm)
        if self._dimness:
            p.fillRect(self.rect(), QColor(9, 9, 11, int(self._dimness / 100 * 255)))
        p.end()


class SplashProgressOverlay(QWidget):
    """Заставка: курсор проходит слева направо, открывая название."""

    finished = Signal()

    def __init__(self, parent: QWidget, title: str = "DaunLoader") -> None:
        super().__init__(parent)
        self._title = title
        self._bg_alpha = 1.0
        self._cursor_progress = 0.0
        self._started = False

        # Курсор плавно проходит по строке и открывает текст за собой.
        self._cursor_anim = QPropertyAnimation(self, b"cursorProgress", self)
        self._cursor_anim.setDuration(650)
        self._cursor_anim.setStartValue(0.0)
        self._cursor_anim.setEndValue(1.0)
        self._cursor_anim.setEasingCurve(QEasingCurve.InOutCubic)
        self._cursor_anim.finished.connect(self._after_reveal)

        self._fade_anim = QPropertyAnimation(self, b"bgAlpha", self)
        self._fade_anim.setDuration(220)
        self._fade_anim.setStartValue(1.0)
        self._fade_anim.setEndValue(0.0)
        self._fade_anim.setEasingCurve(QEasingCurve.InOutCubic)
        self._fade_anim.finished.connect(self._done)

    def get_cursor_progress(self) -> float:
        return self._cursor_progress

    def set_cursor_progress(self, value: float) -> None:
        self._cursor_progress = max(0.0, min(1.0, float(value)))
        self.update()

    cursorProgress = Property(float, get_cursor_progress, set_cursor_progress)

    def get_bg_alpha(self) -> float:
        return self._bg_alpha

    def set_bg_alpha(self, value: float) -> None:
        self._bg_alpha = max(0.0, min(1.0, float(value)))
        self.update()

    bgAlpha = Property(float, get_bg_alpha, set_bg_alpha)

    def play(self) -> None:
        if self._started:
            return
        self._started = True
        self._cursor_progress = 0.0
        self._bg_alpha = 1.0
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()
        self._cursor_anim.start()

    def _after_reveal(self) -> None:
        # Дать названию немного постоять, затем убрать заставку.
        QTimer.singleShot(200, self._fade_anim.start)

    def _done(self) -> None:
        self.hide()
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.finished.emit()

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        p.fillRect(self.rect(), QColor(0, 0, 0, int(round(self._bg_alpha * 255))))

        font = p.font()
        font.setPointSize(28)
        font.setBold(True)
        p.setFont(font)
        metrics = p.fontMetrics()
        text_width = metrics.horizontalAdvance(self._title)
        text_x = (self.width() - text_width) / 2.0
        baseline_y = self.height() * 0.40 + 42
        revealed_width = text_width * self._cursor_progress

        # Рисуем текст только до текущего положения светящейся «палочки».
        p.save()
        p.setClipRect(QRectF(text_x, baseline_y - metrics.ascent(), revealed_width + 1, metrics.height()))
        p.setPen(QColor(250, 250, 250, int(round(self._bg_alpha * 255))))
        p.drawText(QPointF(text_x, baseline_y), self._title)
        p.restore()

        if self._cursor_progress < 1.0 and self._bg_alpha > 0.0:
            cursor_x = text_x + revealed_width
            cursor_top = baseline_y - metrics.ascent() - 3
            cursor_bottom = baseline_y + metrics.descent() + 3
            p.setPen(QPen(QColor(245, 245, 245, int(round(self._bg_alpha * 255))), 2.2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(cursor_x, cursor_top), QPointF(cursor_x, cursor_bottom))
        p.end()


class TopRevealPageHost(QWidget):
    """Плавный переход страниц: лёгкое движение снизу вверх и проявление."""

    def __init__(self, stack: QStackedWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._stack = stack
        self._animation_group: QParallelAnimationGroup | None = None
        self._effects: dict[QWidget, QGraphicsOpacityEffect] = {}

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self._stack)

    def switch_to(self, index: int) -> None:
        if index < 0 or index >= self._stack.count():
            return
        if index == self._stack.currentIndex():
            return

        if self._animation_group is not None:
            self._animation_group.stop()
            self._animation_group.deleteLater()
            self._animation_group = None

        self._stack.setCurrentIndex(index)
        page = self._stack.widget(index)
        if page is None:
            return

        effect = self._effects.get(page)
        if effect is None:
            effect = QGraphicsOpacityEffect(page)
            page.setGraphicsEffect(effect)
            self._effects[page] = effect

        page.show()
        self._stack.layout().activate()
        target_geometry = self._stack.rect()
        page.setGeometry(target_geometry.translated(0, 14))
        effect.setOpacity(0.0)

        group = QParallelAnimationGroup(self)
        opacity_anim = QPropertyAnimation(effect, b"opacity", group)
        opacity_anim.setDuration(360)
        opacity_anim.setStartValue(0.0)
        opacity_anim.setEndValue(1.0)
        opacity_anim.setEasingCurve(QEasingCurve.OutCubic)

        geometry_anim = QPropertyAnimation(page, b"geometry", group)
        geometry_anim.setDuration(380)
        geometry_anim.setStartValue(target_geometry.translated(0, 14))
        geometry_anim.setEndValue(target_geometry)
        geometry_anim.setEasingCurve(QEasingCurve.OutCubic)

        def finish(g=group, e=effect, p=page, rect=target_geometry):
            p.setGeometry(rect)
            e.setOpacity(1.0)
            if self._animation_group is g:
                self._animation_group = None
            g.deleteLater()

        group.finished.connect(finish)
        self._animation_group = group
        group.start()


class TraySwitch(QCheckBox):
    """Compact animated pill switch: muted when off, softly glowing white when on."""
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setFixedSize(54, 30)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("QCheckBox { spacing: 0px; background: transparent; }")
        self._knob_x = 3.0
        self._anim = QPropertyAnimation(self, b"knobX", self)
        self._anim.setDuration(190)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self.toggled.connect(self._move_knob)

    def get_knob_x(self) -> float:
        return self._knob_x

    def set_knob_x(self, value: float) -> None:
        self._knob_x = value
        self.update()

    knobX = Property(float, get_knob_x, set_knob_x)

    def _move_knob(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._knob_x)
        self._anim.setEndValue(27.0 if checked else 3.0)
        self._anim.start()

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        # QCheckBox's native hit target is the tiny indicator. This switch is
        # custom-painted, so make the entire pill clickable.
        if event.button() == Qt.LeftButton and self.rect().contains(event.position().toPoint()):
            self.setChecked(not self.isChecked())
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def paintEvent(self, event) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        track = QRectF(1, 1, 52, 28)
        if self.isChecked():
            p.setPen(QPen(QColor(255, 255, 255, 210), 1))
            p.setBrush(QColor(245, 247, 250, 95))
            p.drawRoundedRect(track, 14, 14)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 38))
            p.drawEllipse(QRectF(22, 0, 32, 30))
        else:
            p.setPen(QPen(QColor(180, 190, 205, 65), 1))
            p.setBrush(QColor(120, 130, 145, 42))
            p.drawRoundedRect(track, 14, 14)
        knob = QRectF(self._knob_x, 3, 24, 24)
        if self.isChecked():
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, 48))
            p.drawEllipse(knob.adjusted(-2, -2, 2, 2))
        p.setPen(QPen(QColor(255, 255, 255, 220 if self.isChecked() else 135), 0.8))
        p.setBrush(QColor(255, 255, 255, 255 if self.isChecked() else 165))
        p.drawEllipse(knob)


class ProResWarningDialog(QDialog):
    """Compact dark warning shown when the CPU-heavy ProRes format is selected."""

    def __init__(self, language: str = "RU", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.language = "EN" if str(language).upper() == "EN" else "RU"
        is_en = self.language == "EN"
        self.setModal(True)
        self.setWindowTitle("ProRes encoding" if is_en else "Кодирование ProRes")
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedWidth(438)
        # Smooth, restrained entrance/exit animation for the warning dialog.
        self._intro_started = False
        self._close_animation_started = False
        self._dialog_animation: QParallelAnimationGroup | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(2, 2, 2, 2)
        outer.setSpacing(0)

        card = QFrame(self)
        card.setObjectName("ProResWarningCard")
        card.setStyleSheet("""
            QFrame#ProResWarningCard {
                background: #17171D;
                border: 1px solid rgba(255,255,255,0.16);
                border-radius: 18px;
            }
        """)
        outer.addWidget(card)
        self._warning_card = card

        layout = QVBoxLayout(card)
        layout.setContentsMargins(22, 21, 22, 19)
        layout.setSpacing(15)

        heading = QHBoxLayout()
        heading.setSpacing(12)
        icon = QLabel("!")
        icon.setAlignment(Qt.AlignCenter)
        icon.setFixedSize(38, 38)
        icon.setStyleSheet("""
            QLabel {
                color: #F2C47C;
                background: rgba(214, 157, 72, 0.15);
                border: 1px solid rgba(235, 183, 105, 0.30);
                border-radius: 12px;
                font-family: 'Segoe UI';
                font-size: 21px;
                font-weight: 700;
            }
        """)
        heading.addWidget(icon, 0, Qt.AlignTop)

        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        title = QLabel("High CPU usage" if is_en else "Высокая нагрузка на процессор")
        title.setStyleSheet("color: #F4F4F5; font-size: 17px; font-weight: 700; background: transparent;")
        subtitle = QLabel("ProRes (MOV, CPU)" if is_en else "Формат ProRes (MOV, CPU)")
        subtitle.setStyleSheet("color: #A1A1AA; font-size: 12px; background: transparent;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        heading.addLayout(title_box, 1)
        layout.addLayout(heading)

        message = QLabel(
            "ProRes encoding is performed on the processor. It can take noticeably longer "
            "and keep CPU usage very high during processing. For faster conversion, consider "
            "H.264 (MOV, GPU)."
            if is_en else
            "Кодирование ProRes выполняется на процессоре. Обработка может занять заметно "
            "больше времени и сильно загрузить CPU. Для более быстрой конвертации можно "
            "выбрать H.264 (MOV, GPU)."
        )
        message.setWordWrap(True)
        message.setStyleSheet("color: #D4D4D8; font-size: 13px; line-height: 1.35; background: transparent;")
        layout.addWidget(message)

        remember_box = QFrame()
        remember_box.setObjectName("RememberWarningBox")
        remember_box.setStyleSheet("""
            QFrame#RememberWarningBox {
                background: rgba(255,255,255,0.045);
                border: 1px solid rgba(255,255,255,0.10);
                border-radius: 11px;
            }
        """)
        remember_layout = QHBoxLayout(remember_box)
        remember_layout.setContentsMargins(12, 9, 12, 9)
        remember_layout.setSpacing(9)
        self.suppress_checkbox = QCheckBox("Don't show this again" if is_en else "Больше не показывать")
        self.suppress_checkbox.setObjectName("SuppressProResWarning")
        self.suppress_checkbox.setCursor(Qt.PointingHandCursor)
        self.suppress_checkbox.setStyleSheet("""
            QCheckBox#SuppressProResWarning {
                color: #D4D4D8;
                font-size: 12px;
                spacing: 9px;
                background: transparent;
                border: none;
            }
            QCheckBox#SuppressProResWarning::indicator {
                width: 18px;
                height: 18px;
                border-radius: 5px;
                border: 1px solid rgba(255,255,255,0.30);
                background: rgba(12,12,16,0.75);
            }
            QCheckBox#SuppressProResWarning::indicator:hover {
                border-color: rgba(235,183,105,0.85);
                background: rgba(235,183,105,0.08);
            }
            QCheckBox#SuppressProResWarning::indicator:checked {
                background: #D9A85F;
                border: 1px solid #E7BC7A;
            }
        """)
        remember_layout.addWidget(self.suppress_checkbox)
        remember_layout.addStretch(1)
        layout.addWidget(remember_box)

        button_row = QHBoxLayout()
        button_row.addStretch(1)
        self.confirm_button = QPushButton("Got it" if is_en else "Понятно")
        self.confirm_button.setObjectName("ProResWarningConfirm")
        self.confirm_button.setCursor(Qt.PointingHandCursor)
        self.confirm_button.setFixedHeight(38)
        self.confirm_button.setMinimumWidth(112)
        self.confirm_button.setStyleSheet("""
            QPushButton#ProResWarningConfirm {
                color: #17130D;
                background: #E2B66F;
                border: 1px solid #F0C987;
                border-radius: 10px;
                padding: 0 18px;
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#ProResWarningConfirm:hover { background: #ECC783; }
            QPushButton#ProResWarningConfirm:pressed { background: #C9954B; }
        """)
        self.confirm_button.clicked.connect(self.accept)
        button_row.addWidget(self.confirm_button)
        layout.addLayout(button_row)
        self.confirm_button.setDefault(True)
        self.confirm_button.setFocus()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self._intro_started:
            return
        self._intro_started = True
        # Defer until Qt has laid out and positioned the dialog. Starting at
        # zero opacity prevents a one-frame flash before the animation begins.
        self.setWindowOpacity(0.0)
        QTimer.singleShot(0, self._start_entrance_animation)

    def _start_entrance_animation(self) -> None:
        if not self.isVisible() or self._close_animation_started:
            return
        final_geometry = self.geometry()
        start_geometry = QRect(final_geometry)
        start_geometry.translate(0, 10)
        self.setGeometry(start_geometry)

        group = QParallelAnimationGroup(self)
        opacity = QPropertyAnimation(self, b"windowOpacity", group)
        opacity.setDuration(230)
        opacity.setStartValue(0.0)
        opacity.setEndValue(1.0)
        opacity.setEasingCurve(QEasingCurve.OutCubic)

        movement = QPropertyAnimation(self, b"geometry", group)
        movement.setDuration(270)
        movement.setStartValue(start_geometry)
        movement.setEndValue(final_geometry)
        movement.setEasingCurve(QEasingCurve.OutCubic)

        self._dialog_animation = group
        group.finished.connect(lambda g=group: self._finish_dialog_animation(g))
        group.start()

    def _finish_dialog_animation(self, group: QParallelAnimationGroup) -> None:
        if self._dialog_animation is group:
            self._dialog_animation = None
        group.deleteLater()

    def _animate_dialog_close(self, result: int) -> None:
        if self._close_animation_started:
            return
        if not self.isVisible():
            QDialog.done(self, result)
            return
        self._close_animation_started = True
        if self._dialog_animation is not None:
            self._dialog_animation.stop()
            self._dialog_animation.deleteLater()
            self._dialog_animation = None

        start_geometry = self.geometry()
        end_geometry = QRect(start_geometry)
        end_geometry.translate(0, 5)

        group = QParallelAnimationGroup(self)
        opacity = QPropertyAnimation(self, b"windowOpacity", group)
        opacity.setDuration(130)
        opacity.setStartValue(self.windowOpacity())
        opacity.setEndValue(0.0)
        opacity.setEasingCurve(QEasingCurve.InCubic)

        movement = QPropertyAnimation(self, b"geometry", group)
        movement.setDuration(150)
        movement.setStartValue(start_geometry)
        movement.setEndValue(end_geometry)
        movement.setEasingCurve(QEasingCurve.InCubic)

        self._dialog_animation = group
        group.finished.connect(lambda r=result: QDialog.done(self, r))
        group.start()

    def accept(self) -> None:
        self._animate_dialog_close(QDialog.Accepted)

    def reject(self) -> None:
        self._animate_dialog_close(QDialog.Rejected)


class YtDlpUpdateWorker(QThread):
    """Check the latest yt-dlp release on PyPI against the bundled version."""
    result = Signal(str, str, str)  # current_ver, latest_ver, error

    def run(self) -> None:
        current = ""
        try:
            import yt_dlp
            current = str(getattr(getattr(yt_dlp, "version", None), "__version__", "") or "")
        except Exception:
            current = ""
        try:
            req = urllib.request.Request(
                "https://pypi.org/pypi/yt-dlp/json",
                headers={"User-Agent": "DaunLoader/1.0"},
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            latest = str(data.get("info", {}).get("version") or "")
            self.result.emit(current, latest, "")
        except Exception as exc:
            self.result.emit(current, "", str(exc))


class SetupScriptWatcher(QThread):
    """Run install_youtube_support.bat in a visible cmd window and notify when closed."""
    finished_setup = Signal(int)

    def __init__(self, script_path: Path) -> None:
        super().__init__()
        self.script_path = script_path

    def run(self) -> None:
        try:
            # Launch in a visible console so the user can see installation progress.
            proc = subprocess.Popen(
                ["cmd.exe", "/c", str(self.script_path)],
                cwd=str(self.script_path.parent),
                creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
            )
            code = proc.wait()
            self.finished_setup.emit(int(code))
        except Exception:
            self.finished_setup.emit(-1)


class DaunLoaderWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Window)
        self.setWindowTitle("DaunLoader")
        self.setAcceptDrops(True)
        self.resize(980, 620)
        self.setMinimumSize(820, 540)

        self._drag_pos: QPoint | None = None
        self._worker: DownloadWorker | None = None
        self._meta_worker: MetadataWorker | None = None
        self._last_preview_url = ""
        self._last_preview_heights: list[int] = []
        self._download_queue: list[tuple[DownloadRequest, str]] = []
        self._queue_cancelled_current = False
        self._queue_completed_count = 0
        self._library_search_timer = QTimer(self)
        self._library_search_timer.setSingleShot(True)
        self._library_search_timer.setInterval(180)
        self._library_search_timer.timeout.connect(self._refresh_library)
        self._meta_fetch_timer = QTimer(self)
        self._meta_fetch_timer.setSingleShot(True)
        self._meta_fetch_timer.setInterval(650)
        self._meta_fetch_timer.timeout.connect(self._start_metadata_fetch)
        self._closing = False
        self._allow_close = False
        self._window_action_anim: QPropertyAnimation | None = None
        self._window_restore_geometry: QRect | None = None
        self._was_minimized = False
        self._custom_maximized = False
        self._thumb_net = QNetworkAccessManager(self)
        self._thumb_replies: dict = {}
        self._thumb_pixmap_cache: dict[str, QPixmap] = {}
        self._save_settings_timer = QTimer(self)
        self._save_settings_timer.setSingleShot(True)
        self._save_settings_timer.setInterval(400)
        self._save_settings_timer.timeout.connect(self._save_settings)
        # Кэш обложек хранится отдельно от папки загрузок и не попадает в библиотеку медиа.
        self._preview_dir = Path(tempfile.gettempdir()) / "DaunLoader_Previews"
        self._preview_dir.mkdir(parents=True, exist_ok=True)
        # PyInstaller stores bundled resources in sys._MEIPASS (the _internal
        # directory in one-folder builds). In source mode, use this file's folder.
        self._project_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

        # Downloads must be written to a user-writable location, never beside the
        # bundled EXE or inside PyInstaller's read-only resource directory.
        downloads_root = QStandardPaths.writableLocation(QStandardPaths.DownloadLocation)
        if not downloads_root:
            downloads_root = str(Path.home() / "Downloads")
        self._output_dir = Path(downloads_root) / "DaunLoader"

        # Settings and library metadata are stored outside the application bundle.
        config_location = QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation)
        config_root = Path(config_location) if config_location else (Path.home() / ".daunloader")
        self._settings_file = config_root / "DaunLoader" / "ui_settings.json"
        app_data_location = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        app_data_root = Path(app_data_location) if app_data_location else (Path.home() / ".daunloader")
        self._app_data_root = app_data_root / "DaunLoader"
        self._app_data_settings_file = app_data_root / "ui_settings.json"
        self._legacy_settings_file = self._project_dir / "ui_settings.json"
        self._download_meta_file = self._app_data_root / "download_metadata.json"
        self._download_metadata: dict[str, dict] = {}
        self._load_download_metadata()
        self._ffmpeg_ok = (self._project_dir / "ffmpeg.exe").exists()
        self._logo_pm = _find_logo_pixmap(self._project_dir)

        if self._logo_pm is not None and not self._logo_pm.isNull():
            self.setWindowIcon(QIcon(self._logo_pm))

        self._ui_cfg = {
            "bg_image": str(self._project_dir / "assets" / "default_background.webp"),
            "dimness": 55,
            "output_dir": str(self._output_dir),
            "lang": "RU",
            "minimize_to_tray": True,
            "suppress_prores_warning": False,
            "cookies_browser": "",
        }
        self._load_settings()
        self._output_dir = Path(self._ui_cfg["output_dir"])
        try:
            self._output_dir.mkdir(parents=True, exist_ok=True)
            self._app_data_root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            # Recover to the standard Downloads folder if a previously saved
            # custom path is no longer writable.
            fallback_downloads = Path(downloads_root) / "DaunLoader"
            fallback_downloads.mkdir(parents=True, exist_ok=True)
            self._output_dir = fallback_downloads
            self._ui_cfg["output_dir"] = str(fallback_downloads)
            self._save_settings()
            if hasattr(self, "log_box"):
                self.log_box.appendPlainText(f"Папка загрузок недоступна, использую {fallback_downloads}: {exc}")
        self._lang = "EN" if str(self._ui_cfg.get("lang", "RU")).upper() == "EN" else "RU"

        self._bg = WavesBackground(self)
        self._bg.setGeometry(self.rect())
        self._bg.lower()

        shell = QWidget(self)
        shell.setObjectName("Shell")
        shell.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setCentralWidget(shell)

        root_layout = QVBoxLayout(shell)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_titlebar())

        self.stack = QStackedWidget()

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        self.sidebar = self._build_sidebar()
        body.addWidget(self.sidebar)

        self.page_wrap = QWidget()
        self.page_wrap.setAttribute(Qt.WA_TranslucentBackground, True)
        self.wrap_layout = QVBoxLayout(self.page_wrap)
        self.wrap_layout.setContentsMargins(32, 26, 32, 26)

        self.stack.addWidget(self._build_download_page())
        self.stack.addWidget(self._build_logs_page())
        self.stack.addWidget(self._build_library_page())
        self.stack.addWidget(self._build_settings_page())

        self.page_host = TopRevealPageHost(self.stack, self.page_wrap)
        self.wrap_layout.addWidget(self.page_host)

        body.addWidget(self.page_wrap, 1)
        root_layout.addLayout(body, 1)

        self._start_btn_intro_done = False
        self._update_worker: YtDlpUpdateWorker | None = None
        self._setup_watcher: SetupScriptWatcher | None = None
        self._intro = SplashProgressOverlay(self, title="DaunLoader")
        self._intro.finished.connect(self._on_splash_finished)
        self._intro.setGeometry(self.rect())

        self.setStyleSheet(QSS)
        self.lang_switch.set_lang(self._lang, animate=False)
        self._sync_settings_ui()
        self._apply_bg_settings()
        self._retranslate_ui()
        self._init_tray()
        app = QApplication.instance()
        if app is not None:
            app.applicationStateChanged.connect(self._on_application_state_changed)
        self._size_grip = QSizeGrip(self)
        self._size_grip.setFixedSize(18, 18)
        self._size_grip.setStyleSheet("background: transparent;")
        self._size_grip.raise_()
        # Auto-fill a supported link from the clipboard on launch if present.
        QTimer.singleShot(250, self._try_autofill_clipboard)

    def _sync_background_activity(self) -> None:
        """Play moving backgrounds only while DaunLoader is the active, visible app."""
        app = QApplication.instance()
        app_active = app is not None and app.applicationState() == Qt.ApplicationActive
        allowed = app_active and self.isVisible() and not self.isHidden() and not self.isMinimized()
        if hasattr(self, "_bg"):
            self._bg.set_playback_allowed(allowed)

    def _on_application_state_changed(self, state) -> None:
        # applicationStateChanged fires when the user switches to another app.
        self._sync_background_activity()

    def _init_tray(self) -> None:
        self._tray = QSystemTrayIcon(self)
        icon = self.windowIcon()
        if icon.isNull():
            icon = QApplication.windowIcon()
        self._tray.setIcon(icon)
        self._tray.setToolTip(self._tr("tray_tip"))
        menu = QMenu(self)
        self._tray_show_action = menu.addAction(self._tr("tray_show"))
        self._tray_show_action.triggered.connect(self._restore_from_tray)
        self._tray_exit_action = menu.addAction(self._tr("tray_exit"))
        self._tray_exit_action.triggered.connect(self._exit_from_tray)
        self._tray.setContextMenu(menu)
        self._tray.activated.connect(self._on_tray_activated)
        if QSystemTrayIcon.isSystemTrayAvailable():
            self._tray.show()

    def _on_tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self._restore_from_tray()

    def _hide_to_tray(self) -> None:
        self.hide()
        if hasattr(self, "_tray") and QSystemTrayIcon.isSystemTrayAvailable():
            self._tray.showMessage(self._tr("tray_tip"), self._tr("tray_show"), QSystemTrayIcon.Information, 1600)

    def _restore_from_tray(self) -> None:
        # The close-to-tray animation fades the window to opacity 0 before
        # hiding it. Restore opacity and geometry before showing it again.
        if self._window_action_anim is not None:
            try:
                self._window_action_anim.stop()
                self._window_action_anim.deleteLater()
            except RuntimeError:
                pass
            self._window_action_anim = None

        was_maximized = self._custom_maximized or self.isMaximized()
        self.setWindowOpacity(1.0)
        self.showNormal()
        if was_maximized:
            self._custom_maximized = True
            self._size_grip.hide()
            self.showMaximized()
        else:
            self._custom_maximized = False
            if self._window_restore_geometry is not None:
                self.setGeometry(QRect(self._window_restore_geometry))
            self._size_grip.show()
        self.setWindowOpacity(1.0)
        self.show()
        self.raise_()
        self.activateWindow()

    def _exit_from_tray(self) -> None:
        # A tray icon can keep the process alive after the last window closes.
        # Stop media/workers and explicitly quit the Qt event loop.
        self._allow_close = True
        if self._bg is not None:
            self._bg.set_playback_allowed(False)
            self._bg._stop_media()
        if self._worker is not None and self._worker.isRunning():
            self._worker.cancel()
            if not self._worker.wait(2500):
                # Last-resort shutdown: do not leave a hidden worker process alive.
                self._worker.terminate()
                self._worker.wait(500)
        if self._meta_worker is not None and self._meta_worker.isRunning():
            self._meta_worker.cancel()
            self._meta_worker.wait(1000)
        self._save_settings()
        self.close()
        app = QApplication.instance()
        if app is not None:
            QTimer.singleShot(0, app.quit)

    def _clear_preview_cache(self) -> None:
        removed = 0
        try:
            self._preview_dir.mkdir(parents=True, exist_ok=True)
            for item in self._preview_dir.iterdir():
                if item.is_file():
                    try:
                        item.unlink()
                        removed += 1
                    except OSError:
                        pass
        except OSError as exc:
            QMessageBox.warning(self, "DaunLoader", f"Не удалось очистить кэш: {exc}")
            return
        # Remove stale cached paths; keep remote URLs so previews can be fetched again.
        self._thumb_pixmap_cache.clear()
        for meta in self._download_metadata.values():
            if isinstance(meta, dict):
                meta["thumbnail_path"] = ""
        self._save_download_metadata()
        if hasattr(self, "log_box"):
            self.log_box.appendPlainText(f"Кэш обложек очищен. Удалено файлов: {removed}")
        QMessageBox.information(self, "DaunLoader", f"Кэш обложек очищен. Удалено файлов: {removed}")

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        QTimer.singleShot(0, self._sync_background_activity)
        if getattr(self, "_window_intro_started", False):
            return

        self._window_intro_started = True
        final_geometry = self.geometry()
        # Начинаем чуть меньше и полностью прозрачным, затем мягко раскрываем окно.
        start_geometry = QRect(final_geometry)
        start_geometry.setSize(
            start_geometry.size() * 0.97
        )
        start_geometry.moveCenter(final_geometry.center())

        self.setWindowOpacity(0.0)
        self.setGeometry(start_geometry)

        self._window_intro = QParallelAnimationGroup(self)
        opacity = QPropertyAnimation(self, b"windowOpacity", self._window_intro)
        opacity.setDuration(220)
        opacity.setStartValue(0.0)
        opacity.setEndValue(1.0)
        opacity.setEasingCurve(QEasingCurve.OutCubic)

        geometry = QPropertyAnimation(self, b"geometry", self._window_intro)
        geometry.setDuration(240)
        geometry.setStartValue(start_geometry)
        geometry.setEndValue(final_geometry)
        geometry.setEasingCurve(QEasingCurve.OutCubic)

        self._window_intro.addAnimation(opacity)
        self._window_intro.addAnimation(geometry)
        self._window_intro.finished.connect(self._start_splash)
        self._window_intro.start()

    def _start_splash(self) -> None:
        self.setWindowOpacity(1.0)
        self._intro.setGeometry(self.rect())
        self._intro.raise_()
        self._intro.play()

    def _find_youtube_setup_script(self) -> Path | None:
        candidates = [
            Path(sys.executable).resolve().parent / "install_youtube_support.bat",
            self._project_dir / "install_youtube_support.bat",
            Path(__file__).resolve().parent / "install_youtube_support.bat",
        ]
        for path in candidates:
            if path.is_file():
                return path
        return None

    def _on_splash_finished(self) -> None:
        if _find_deno(self._project_dir) is not None:
            return
        script = self._find_youtube_setup_script()
        if script is None:
            return
        is_en = self._lang == "EN"
        msg = QMessageBox(self)
        msg.setIcon(QMessageBox.Warning)
        msg.setWindowTitle("YouTube support required" if is_en else "Нужна поддержка YouTube")
        msg.setText(
            "Deno runtime was not found. To download YouTube videos properly, "
            "please run install_youtube_support.bat now."
            if is_en else
            "Компонент Deno не найден. Для корректного скачивания видео с YouTube "
            "необходимо запустить install_youtube_support.bat."
        )
        run_btn = msg.addButton(
            "Run installer" if is_en else "Запустить установку",
            QMessageBox.AcceptRole,
        )
        exit_btn = msg.addButton(
            "Exit" if is_en else "Закрыть программу",
            QMessageBox.RejectRole,
        )
        msg.setDefaultButton(run_btn)
        msg.exec()
        if msg.clickedButton() == run_btn:
            self._setup_watcher = SetupScriptWatcher(script)
            self._setup_watcher.finished_setup.connect(self._on_setup_script_finished)
            self._setup_watcher.start()
        elif msg.clickedButton() == exit_btn:
            self._exit_from_tray()

    def _on_setup_script_finished(self, _code: int) -> None:
        is_en = self._lang == "EN"
        answer = QMessageBox.question(
            self,
            "Restart required" if is_en else "Требуется перезапуск",
            "YouTube support installer has closed. Restart DaunLoader now to apply changes?"
            if is_en else
            "Окно установки завершено. Перезапустить DaunLoader сейчас, чтобы изменения вступили в силу?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )
        if answer == QMessageBox.Yes:
            self._restart_app()

    def _restart_app(self) -> None:
        self._save_settings()
        try:
            if getattr(sys, "frozen", False):
                subprocess.Popen([sys.executable, *sys.argv[1:]], cwd=str(Path(sys.executable).resolve().parent))
            else:
                subprocess.Popen([sys.executable, str(Path(__file__).resolve()), *sys.argv[1:]])
        except OSError:
            pass
        self._exit_from_tray()

    def _tr(self, key: str) -> str:
        return I18N.get(self._lang, I18N["RU"]).get(key, key)

    def hideEvent(self, event) -> None:  # noqa: N802
        super().hideEvent(event)
        if hasattr(self, "_bg"):
            self._bg.set_playback_allowed(False)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "_size_grip"):
            self._size_grip.move(self.width() - self._size_grip.width(), self.height() - self._size_grip.height())
            self._size_grip.setVisible(not self.isMaximized() and not self._custom_maximized)
            self._size_grip.raise_()
        self._bg.setGeometry(self.rect())
        if hasattr(self._bg, "_update_movie_decode_size"):
            self._bg._update_movie_decode_size()
        if hasattr(self, "_intro") and self._intro.isVisible():
            self._intro.setGeometry(self.rect())

    def _switch_page_animated(self, idx: int) -> None:
        if idx == 2:
            self._refresh_library()
        self.page_host.switch_to(idx)
        if idx == 0:
            self._apply_mode_opts()

    def _load_settings(self) -> None:
        # Новое постоянное расположение имеет приоритет; старый файл мигрирует автоматически.
        candidates = (self._app_data_settings_file, self._settings_file, self._legacy_settings_file)
        for settings_path in candidates:
            if settings_path.is_file():
                try:
                    data = json.loads(settings_path.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        self._ui_cfg.update(data)
                        try:
                            self._ui_cfg["dimness"] = max(0, min(100, int(self._ui_cfg.get("dimness", 55))))
                        except (TypeError, ValueError):
                            self._ui_cfg["dimness"] = 55
                        self._ui_cfg.pop("blur", None)
                        default_bg = self._project_dir / "assets" / "default_background.webp"
                        configured_bg = str(self._ui_cfg.get("bg_image", ""))
                        # One-time migration: make the supplied image the new default,
                        # without overwriting a custom background chosen afterwards.
                        if not self._ui_cfg.get("bg_default_v2", False) or not configured_bg or not Path(configured_bg).is_file():
                            self._ui_cfg["bg_image"] = str(default_bg)
                        self._ui_cfg["bg_default_v2"] = True
                        self._ui_cfg["minimize_to_tray"] = bool(self._ui_cfg.get("minimize_to_tray", True))
                        return
                except (OSError, ValueError, TypeError):
                    continue

    def _save_settings(self) -> None:
        """Persist settings atomically so slider changes survive restarts."""
        try:
            settings_path = self._app_data_settings_file
            settings_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = settings_path.with_suffix(settings_path.suffix + ".tmp")
            tmp_path.write_text(
                json.dumps(self._ui_cfg, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            tmp_path.replace(settings_path)
        except Exception as exc:
            if hasattr(self, "log_box"):
                self.log_box.appendPlainText(f"Не удалось сохранить настройки ({self._app_data_settings_file}): {exc}")

    def _sync_settings_ui(self) -> None:
        self.dim_slider.setValue(int(self._ui_cfg.get("dimness", 55)))
        self.dim_val_label.setText(f"{self.dim_slider.value()}%")

    def _apply_bg_settings(self) -> None:
        self._bg.apply_style(
            image_path=str(self._ui_cfg.get("bg_image", "")),
            dimness=int(self._ui_cfg.get("dimness", 55)),
        )

    def _retranslate_ui(self) -> None:
        self.nav_bar.set_labels(
            [self._tr("nav_download"), self._tr("nav_logs"), self._tr("nav_library"), self._tr("nav_settings")]
        )
        self.nav_bar.set_icon_mode(not getattr(self, "_sidebar_expanded", True))


        self.dl_title.setText(self._tr("dl_title"))
        self.dl_hint.setText(self._tr("dl_hint"))
        self.url_input.setPlaceholderText(self._tr("url_placeholder"))

        self.mode_bar.set_labels(
            [self._tr("mode_av"), self._tr("mode_audio"), self._tr("mode_video")]
        )

        self.quality_label.setText(self._tr("quality_label"))
        self.format_label.setText(self._tr("format_label"))
        self.audio_bitrate_label.setText(self._tr("audio_bitrate_label"))
        self.audio_codec_label.setText(self._tr("audio_codec_label"))

        self._apply_quality_items(self._last_preview_heights)

        is_running = bool(self._worker and self._worker.isRunning())
        self.start_btn.setText(self._tr("btn_cancel") if is_running else self._tr("btn_download"))
        if hasattr(self, "add_queue_btn"):
            self.add_queue_btn.setText(self._tr("btn_add_queue"))
        if hasattr(self, "playlist_checkbox"):
            self.playlist_checkbox.setText(self._tr("playlist_toggle"))
        if hasattr(self, "paste_btn"):
            self.paste_btn.setText(self._tr("btn_paste"))
        if hasattr(self, "clip_checkbox"):
            self.clip_checkbox.setText(self._tr("clip_toggle"))
        if hasattr(self, "check_updates_btn"):
            self.check_updates_btn.setText(self._tr("check_updates"))

        if not is_running and self.progress_bar.value() == 0:
            self.status_label.setText(self._tr("status_ready"))

        self.logs_title.setText(self._tr("logs_title"))
        if hasattr(self, "queue_title"):
            self.queue_title.setText(self._tr("queue_title"))
            self.queue_remove_btn.setText(self._tr("queue_remove"))
            self.queue_clear_btn.setText(self._tr("queue_clear"))
            self._refresh_queue_view()
        self.library_title.setText(self._tr("nav_library"))
        self.library_empty_label.setText(self._tr("library_empty"))
        if hasattr(self, "library_search"):
            self.library_search.setPlaceholderText(self._tr("library_search_placeholder"))
            cur_f = self.library_filter_combo.currentIndex()
            self.library_filter_combo.blockSignals(True)
            self.library_filter_combo.clear()
            self.library_filter_combo.addItems([
                self._tr("library_filter_all"),
                self._tr("library_filter_video"),
                self._tr("library_filter_audio"),
            ])
            self.library_filter_combo.setCurrentIndex(max(0, cur_f))
            self.library_filter_combo.blockSignals(False)
        if hasattr(self, "library_select_all_cb"):
            self.library_select_all_cb.setText(self._tr("library_select_all"))
            self._update_library_selection_ui()
        self.settings_title.setText(self._tr("settings_title"))
        if hasattr(self, "tray_checkbox"):
            self.tray_title.setText(self._tr("minimize_to_tray"))
            self.tray_hint.setText(self._tr("tray_hint"))
            self.clear_cache_btn.setText(self._tr("clear_cache"))
        if hasattr(self, "cookies_title"):
            self.cookies_title.setText(self._tr("cookies_title"))
            self.cookies_hint.setText(self._tr("cookies_hint"))
            self.cookies_browser_combo.blockSignals(True)
            self.cookies_browser_combo.setItemText(0, self._tr("cookies_none"))
            self.cookies_browser_combo.blockSignals(False)
        self.dir_label.setText(f"{self._tr('dir_prefix')} {self._output_dir}")
        self.btn_pick_dir.setText(self._tr("btn_pick_dir"))
        self.theme_title.setText(self._tr("theme_title"))

        self.btn_custom_bg.setText(self._tr("btn_custom_bg"))
        self.btn_reset_bg.setText(self._tr("btn_reset_bg"))
        self.dim_lbl.setText(self._tr("dim_label"))

        self._on_url_changed(self.url_input.text())

    def _on_lang_changed(self, code: str) -> None:
        self._lang = code
        self._ui_cfg["lang"] = code
        self._save_settings()
        self._retranslate_ui()

    def _build_titlebar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("TitleBar")
        bar.setFixedHeight(44)
        bar.mousePressEvent = self._on_bar_press  # type: ignore[method-assign]
        bar.mouseMoveEvent = self._on_bar_move  # type: ignore[method-assign]
        bar.mouseDoubleClickEvent = self._on_bar_double_click  # type: ignore[method-assign]

        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 0, 10, 0)
        layout.setSpacing(8)

        logo = QLabel()
        logo.setFixedSize(26, 26)
        logo.setAlignment(Qt.AlignCenter)
        if self._logo_pm is not None and not self._logo_pm.isNull():
            logo.setPixmap(
                self._logo_pm.scaled(24, 24, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
            logo.setStyleSheet("background:transparent; border-radius:6px;")
        else:
            logo.setText("DL")
            logo.setStyleSheet(
                "background:transparent; border:1px solid rgba(255,255,255,0.32);"
                "color:#FFFFFF; border-radius:6px; font-weight:800; font-size:11px;"
            )
        title = QLabel("DaunLoader")
        title.setStyleSheet("font-weight:700; font-size:13px; color:#FAFAFA;")

        self.lang_switch = LangSwitch()
        self.lang_switch.langChanged.connect(self._on_lang_changed)

        btn_min = QPushButton("–")
        btn_min.setProperty("class", "WinBtn")
        btn_min.setToolTip("Свернуть")
        btn_min.clicked.connect(self._animate_minimize)

        btn_max = QPushButton("□")
        btn_max.setProperty("class", "WinBtn")
        btn_max.setToolTip("Развернуть / восстановить")
        btn_max.clicked.connect(self._toggle_max)

        btn_close = QPushButton("×")
        btn_close.setProperty("class", "WinBtn")
        btn_close.setObjectName("CloseBtn")
        btn_close.setToolTip("Закрыть")
        btn_close.clicked.connect(self._animate_close)

        layout.addWidget(logo)
        layout.addWidget(title)
        layout.addStretch()
        layout.addWidget(self.lang_switch)
        layout.addWidget(btn_min)
        layout.addWidget(btn_max)
        layout.addWidget(btn_close)
        return bar

    def _style_combo_popup(self, combo: QComboBox) -> None:
        combo.setMaxVisibleItems(6)
        view = combo.view()
        view.setUniformItemSizes(True)
        view.setSpacing(0)
        view.setFrameShape(QFrame.NoFrame)
        view.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        view.setStyleSheet("""
            QListView {
                background-color: #17171D;
                color: #F4F4F5;
                border: 1px solid rgba(255, 255, 255, 0.22);
                border-radius: 8px;
                padding: 3px;
                outline: 0;
            }
            QListView::item {
                height: 28px;
                padding: 0px 10px;
                margin: 1px 0px;
                border-radius: 5px;
                background: transparent;
            }
            QListView::item:hover {
                background-color: rgba(255, 255, 255, 0.10);
                color: #FFFFFF;
            }
            QListView::item:selected {
                background-color: #393943;
                color: #FFFFFF;
            }
        """)

    def _build_sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName("Sidebar")
        side.setMinimumWidth(68)
        side.setMaximumWidth(68)
        side.setFixedWidth(68)
        self._sidebar_expanded = False

        layout = QVBoxLayout(side)
        layout.setContentsMargins(10, 12, 10, 14)
        layout.setSpacing(8)

        self.sidebar_toggle = QPushButton("☰")
        self.sidebar_toggle.setObjectName("SecondaryBtn")
        self.sidebar_toggle.setToolTip("Свернуть / развернуть меню")
        self.sidebar_toggle.setFixedHeight(38)
        self.sidebar_toggle.setIcon(QIcon(str(self._project_dir / "assets" / "menu.png")))
        self.sidebar_toggle.setText("")
        self.sidebar_toggle.clicked.connect(self._toggle_sidebar)
        layout.addWidget(self.sidebar_toggle)

        self.nav_bar = LiquidNavBar(count=4)
        self.nav_bar.set_icon_mode(True)
        self.nav_bar.indexChanged.connect(self._switch_page_animated)
        layout.addWidget(self.nav_bar)
        layout.addStretch()
        return side

    def _toggle_sidebar(self) -> None:
        self._sidebar_expanded = not self._sidebar_expanded
        self.nav_bar.set_icon_mode(not self._sidebar_expanded)
        start = self.sidebar.width()
        end = 220 if self._sidebar_expanded else 68
        self._sidebar_anim = QPropertyAnimation(self.sidebar, b"minimumWidth", self)
        self._sidebar_anim.setDuration(300)
        self._sidebar_anim.setStartValue(start)
        self._sidebar_anim.setEndValue(end)
        self._sidebar_anim.setEasingCurve(QEasingCurve.InOutCubic)
        self._sidebar_anim2 = QPropertyAnimation(self.sidebar, b"maximumWidth", self)
        self._sidebar_anim2.setDuration(300)
        self._sidebar_anim2.setStartValue(start)
        self._sidebar_anim2.setEndValue(end)
        self._sidebar_anim2.setEasingCurve(QEasingCurve.InOutCubic)
        if not self._sidebar_expanded:
            self.sidebar_toggle.setIcon(QIcon(str(self._project_dir / "assets" / "menu.png")))
            self.sidebar_toggle.setText("")
        else:
            self.nav_bar.set_labels([
                self._tr("nav_download"), self._tr("nav_logs"),
                self._tr("nav_library"), self._tr("nav_settings")
            ])
            self.sidebar_toggle.setIcon(QIcon())
            self.sidebar_toggle.setText("☰")
        self._sidebar_anim.start()
        self._sidebar_anim2.start()

    def _build_library_page(self) -> QWidget:
        page = QWidget()
        page.setAttribute(Qt.WA_TranslucentBackground, True)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        self.library_title = QLabel()
        self.library_title.setObjectName("PageTitle")
        layout.addWidget(self.library_title)

        lib_tools = QHBoxLayout()
        lib_tools.setSpacing(10)
        self.library_search = QLineEdit()
        self.library_search.textChanged.connect(lambda _t: self._library_search_timer.start())
        self.library_filter_combo = QComboBox()
        self.library_filter_combo.addItems(["Все", "Видео", "Аудио"])
        self.library_filter_combo.setFixedWidth(130)
        self._style_combo_popup(self.library_filter_combo)
        self.library_filter_combo.currentIndexChanged.connect(lambda _i: self._refresh_library())
        lib_tools.addWidget(self.library_search, 1)
        lib_tools.addWidget(self.library_filter_combo)
        layout.addLayout(lib_tools)

        lib_sel_row = QHBoxLayout()
        lib_sel_row.setSpacing(10)
        self.library_select_all_cb = QCheckBox()
        self.library_select_all_cb.setCursor(Qt.PointingHandCursor)
        self.library_select_all_cb.setStyleSheet("""
            QCheckBox { color: #D4D4D8; font-size: 12px; spacing: 8px; background: transparent; }
            QCheckBox::indicator {
                width: 16px; height: 16px; border-radius: 4px;
                border: 1px solid rgba(255,255,255,0.28);
                background: rgba(12,12,16,0.72);
            }
            QCheckBox::indicator:checked { background: #FAFAFA; border: 1px solid #FFFFFF; }
        """)
        self.library_select_all_cb.toggled.connect(self._toggle_select_all_library)
        self.library_delete_selected_btn = QPushButton()
        self.library_delete_selected_btn.setObjectName("SecondaryBtn")
        self.library_delete_selected_btn.setEnabled(False)
        self.library_delete_selected_btn.clicked.connect(self._delete_selected_library_files)
        lib_sel_row.addWidget(self.library_select_all_cb)
        lib_sel_row.addStretch(1)
        lib_sel_row.addWidget(self.library_delete_selected_btn)
        layout.addLayout(lib_sel_row)
        self._library_checkboxes: list[tuple[QCheckBox, Path]] = []

        self.library_scroll = QScrollArea()
        self.library_scroll.setWidgetResizable(True)
        self.library_scroll.setFrameShape(QFrame.NoFrame)
        self.library_scroll.setStyleSheet("background:transparent;")
        self.library_content = QWidget()
        self.library_layout = QVBoxLayout(self.library_content)
        self.library_layout.setContentsMargins(2, 2, 8, 2)
        self.library_layout.setSpacing(10)
        self.library_scroll.setWidget(self.library_content)
        layout.addWidget(self.library_scroll, 1)
        self.library_empty_label = QLabel()
        self.library_empty_label.setObjectName("Muted")
        self.library_empty_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.library_empty_label)
        # Defer scanning downloads and decoding thumbnails until the user opens the Library tab.
        return page

    def _load_download_metadata(self) -> None:
        try:
            data = json.loads(self._download_meta_file.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                self._download_metadata = data
        except (OSError, ValueError):
            self._download_metadata = {}

    def _save_download_metadata(self) -> None:
        try:
            self._download_meta_file.write_text(
                json.dumps(self._download_metadata, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _on_download_metadata(self, data: dict) -> None:
        stem = str(data.get("file_stem") or "")
        if not stem:
            return
        self._download_metadata[stem] = {
            "title": str(data.get("title") or stem),
            "thumbnail_url": str(data.get("thumbnail_url") or ""),
            "thumbnail_path": str(data.get("thumbnail_path") or ""),
        }
        self._save_download_metadata()

    def _thumbnail_cache_path(self, url: str) -> Path:
        key = hashlib.sha256(url.encode("utf-8", errors="ignore")).hexdigest()
        return self._preview_dir / f"{key}.img"

    def _set_thumbnail_pixmap(self, label: QLabel, data: bytes) -> bool:
        pixmap = QPixmap()
        if not pixmap.loadFromData(data):
            return False
        scaled = pixmap.scaled(112, 66, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        x = max(0, (scaled.width() - 112) // 2)
        y = max(0, (scaled.height() - 66) // 2)
        label.setPixmap(scaled.copy(x, y, 112, 66))
        label.setText("")
        return True

    def _request_thumbnail(self, url: str, label: QLabel) -> None:
        if not url.startswith(("http://", "https://")):
            return
        cache_path = self._thumbnail_cache_path(url)
        try:
            if cache_path.is_file() and self._set_thumbnail_pixmap(label, cache_path.read_bytes()):
                return
        except OSError:
            pass

        request = QNetworkRequest(QUrl(url))
        request.setRawHeader(b"User-Agent", b"Mozilla/5.0 DaunLoader/1.0")
        request.setAttribute(QNetworkRequest.RedirectPolicyAttribute, QNetworkRequest.NoLessSafeRedirectPolicy)
        reply = self._thumb_net.get(request)
        self._thumb_replies[reply] = (label, cache_path)
        reply.finished.connect(lambda r=reply: self._on_thumbnail_loaded(r))

    def _on_thumbnail_loaded(self, reply) -> None:
        target = self._thumb_replies.pop(reply, None)
        if target is not None and reply.error() == 0:
            label, cache_path = target
            data = bytes(reply.readAll())
            if data and self._set_thumbnail_pixmap(label, data):
                try:
                    cache_path.parent.mkdir(parents=True, exist_ok=True)
                    cache_path.write_bytes(data)
                except OSError:
                    pass
        reply.deleteLater()

    @staticmethod
    def _format_file_size(num_bytes: int) -> str:
        if num_bytes < 1024:
            return f"{num_bytes} Б"
        if num_bytes < 1024 ** 2:
            return f"{num_bytes / 1024:.1f} КБ"
        if num_bytes < 1024 ** 3:
            return f"{num_bytes / (1024 ** 2):.1f} МБ"
        return f"{num_bytes / (1024 ** 3):.2f} ГБ"

    def _refresh_library(self) -> None:
        if not hasattr(self, "library_layout"):
            return
        while self.library_layout.count():
            item = self.library_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self._library_items = []
        self._library_checkboxes = []
        video_exts = {".mp4", ".mkv", ".webm", ".avi", ".mov"}
        audio_exts = {".mp3", ".m4a", ".opus", ".wav", ".flac"}
        extensions = video_exts | audio_exts
        filter_idx = self.library_filter_combo.currentIndex() if hasattr(self, "library_filter_combo") else 0
        if filter_idx == 1:
            allowed_exts = video_exts
        elif filter_idx == 2:
            allowed_exts = audio_exts
        else:
            allowed_exts = extensions
        query = self.library_search.text().strip().casefold() if hasattr(self, "library_search") else ""
        try:
            all_files = sorted(
                (f for f in self._output_dir.rglob("*") if f.is_file() and f.suffix.lower() in allowed_exts),
                key=lambda f: f.stat().st_mtime, reverse=True
            )
        except OSError:
            all_files = []

        if query:
            files = []
            for f in all_files:
                meta = self._download_metadata.get(f.stem, {})
                haystack = " ".join([
                    str(meta.get("title") or ""),
                    f.stem,
                    str(f.parent.name if f.parent != self._output_dir else ""),
                ]).casefold()
                if query in haystack:
                    files.append(f)
        else:
            files = all_files

        self.library_empty_label.setVisible(not files)
        for file_path in files:
            card = QFrame()
            card.setObjectName("GlassCard")
            row = QHBoxLayout(card)
            row.setContentsMargins(12, 10, 12, 10)
            row.setSpacing(12)

            select_cb = QCheckBox()
            select_cb.setCursor(Qt.PointingHandCursor)
            select_cb.setStyleSheet("""
                QCheckBox { background: transparent; spacing: 0px; }
                QCheckBox::indicator {
                    width: 18px; height: 18px; border-radius: 5px;
                    border: 1px solid rgba(255,255,255,0.28);
                    background: rgba(12,12,16,0.72);
                }
                QCheckBox::indicator:checked { background: #FAFAFA; border: 1px solid #FFFFFF; }
            """)
            select_cb.toggled.connect(lambda _c: self._update_library_selection_ui())
            row.addWidget(select_cb)
            self._library_checkboxes.append((select_cb, file_path))

            cover = QLabel()
            cover.setFixedSize(112, 66)
            cover.setAlignment(Qt.AlignCenter)
            cover.setStyleSheet("background:rgba(255,255,255,0.06);border-radius:8px;color:#A1A1AA;")
            stem = file_path.stem
            meta = self._download_metadata.get(stem, {})
            thumbnail_path = str(meta.get("thumbnail_path") or "")
            thumbnail_url = str(meta.get("thumbnail_url") or "")
            loaded_from_cache = False
            if thumbnail_path:
                cached_pm = self._thumb_pixmap_cache.get(thumbnail_path)
                if cached_pm is not None and not cached_pm.isNull():
                    cover.setPixmap(cached_pm)
                    cover.setText("")
                    loaded_from_cache = True
                else:
                    try:
                        cached = Path(thumbnail_path)
                        if cached.is_file():
                            loaded_from_cache = self._set_thumbnail_pixmap(cover, cached.read_bytes())
                            if loaded_from_cache and cover.pixmap() is not None:
                                self._thumb_pixmap_cache[thumbnail_path] = cover.pixmap()
                    except OSError:
                        loaded_from_cache = False
            if not loaded_from_cache and thumbnail_url:
                cover.setText("Загрузка…")
                self._request_thumbnail(thumbnail_url, cover)
            elif not loaded_from_cache:
                cover.setText("♫" if file_path.suffix.lower() in {".mp3", ".m4a", ".opus", ".wav", ".flac"} else "▶")
            row.addWidget(cover)

            title_col = QVBoxLayout()
            title_col.setSpacing(2)
            title = QLabel(meta.get("title") or file_path.stem)
            title.setWordWrap(True)
            title.setStyleSheet("font-weight:600;color:#F4F4F5;")
            title_col.addWidget(title)
            meta_parts: list[str] = []
            try:
                size_text = self._format_file_size(file_path.stat().st_size)
                ext_text = file_path.suffix.lstrip(".").upper()
                meta_parts.append(f"{ext_text} · {size_text}")
            except OSError:
                pass
            try:
                rel_parent = file_path.parent.relative_to(self._output_dir)
                if str(rel_parent) not in ("", "."):
                    meta_parts.append(f"📁 {rel_parent}")
            except ValueError:
                pass
            if meta_parts:
                info_lbl = QLabel(" · ".join(meta_parts))
                info_lbl.setStyleSheet("color:#A1A1AA;font-size:11px;")
                title_col.addWidget(info_lbl)
            row.addLayout(title_col, 1)

            play_btn = QPushButton("▶")
            play_btn.setFixedSize(38, 36)
            play_btn.setToolTip("Открыть файл")
            play_btn.setObjectName("SecondaryBtn")
            play_btn.clicked.connect(lambda _=False, path=file_path: QDesktopServices.openUrl(QUrl.fromLocalFile(str(path))))
            row.addWidget(play_btn)

            open_btn = QPushButton()
            open_btn.setIcon(QIcon(str(self._project_dir / "assets" / "folder.png")))
            open_btn.setIconSize(QSize(19, 19))
            open_btn.setFixedSize(38, 36)
            open_btn.setToolTip("Открыть папку с файлом")
            open_btn.setObjectName("SecondaryBtn")
            open_btn.clicked.connect(lambda _=False, path=file_path: QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent))))
            row.addWidget(open_btn)

            delete_btn = QPushButton()
            delete_btn.setIcon(QIcon(str(self._project_dir / "assets" / "delete.png")))
            delete_btn.setIconSize(QSize(19, 19))
            delete_btn.setFixedSize(38, 36)
            delete_btn.setToolTip("Удалить файл")
            delete_btn.setObjectName("SecondaryBtn")
            delete_btn.clicked.connect(lambda _=False, path=file_path: self._delete_library_file(path))
            row.addWidget(delete_btn)
            self.library_layout.addWidget(card)
            self._library_items.append(file_path)
        self.library_layout.addStretch()
        self._update_library_selection_ui()

    def _toggle_select_all_library(self, checked: bool) -> None:
        for cb, _path in self._library_checkboxes:
            cb.blockSignals(True)
            cb.setChecked(checked)
            cb.blockSignals(False)
        self._update_library_selection_ui()

    def _update_library_selection_ui(self) -> None:
        if not hasattr(self, "library_delete_selected_btn"):
            return
        total = len(self._library_checkboxes)
        selected = sum(1 for cb, _path in self._library_checkboxes if cb.isChecked())
        self.library_delete_selected_btn.setText(f"{self._tr('library_delete_selected')} ({selected})")
        self.library_delete_selected_btn.setEnabled(selected > 0)
        if hasattr(self, "library_select_all_cb"):
            self.library_select_all_cb.blockSignals(True)
            self.library_select_all_cb.setEnabled(total > 0)
            self.library_select_all_cb.setChecked(total > 0 and selected == total)
            self.library_select_all_cb.blockSignals(False)

    def _delete_selected_library_files(self) -> None:
        paths = [path for cb, path in self._library_checkboxes if cb.isChecked()]
        if not paths:
            return
        is_en = self._lang == "EN"
        answer = QMessageBox.question(
            self,
            "Delete files" if is_en else "Удаление файлов",
            (f"Delete {len(paths)} selected files?" if is_en else f"Удалить выбранные файлы ({len(paths)} шт.)?"),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        errors = 0
        for path in paths:
            try:
                path.unlink(missing_ok=True)
                for thumb in path.parent.glob(path.stem + ".*"):
                    if thumb.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                        thumb.unlink(missing_ok=True)
            except OSError:
                errors += 1
        self._refresh_library()
        if errors:
            QMessageBox.warning(
                self,
                "DaunLoader",
                (f"Could not delete {errors} file(s)." if is_en else f"Не удалось удалить файлов: {errors}"),
            )

    def _delete_library_file(self, path: Path) -> None:
        answer = QMessageBox.question(self, "Удаление файла", f"Удалить «{path.name}»?",
                                      QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        try:
            path.unlink(missing_ok=True)
            for thumb in path.parent.glob(path.stem + ".*"):
                if thumb.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    thumb.unlink(missing_ok=True)
            self._refresh_library()
        except OSError as exc:
            QMessageBox.warning(self, "Не удалось удалить", str(exc))

    def _build_download_page(self) -> QWidget:
        page = QWidget()
        page.setAttribute(Qt.WA_TranslucentBackground, True)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        top = QHBoxLayout()
        self.dl_title = QLabel()
        self.dl_title.setObjectName("PageTitle")
        self.source_badge = QLabel()
        self.source_badge.setObjectName("Badge")
        top.addWidget(self.dl_title)
        top.addStretch()
        top.addWidget(self.source_badge)
        layout.addLayout(top)

        self.dl_hint = QLabel()
        self.dl_hint.setObjectName("Muted")
        layout.addWidget(self.dl_hint)

        glass = QFrame()
        glass.setObjectName("GlassCard")
        d_layout = QVBoxLayout(glass)
        d_layout.setContentsMargins(24, 24, 24, 24)
        d_layout.setSpacing(14)

        url_row = QHBoxLayout()
        url_row.setSpacing(8)
        self.url_input = QLineEdit()
        self.url_input.textChanged.connect(self._on_url_changed)
        self.paste_btn = QPushButton()
        self.paste_btn.setObjectName("SecondaryBtn")
        self.paste_btn.setMinimumHeight(40)
        self.paste_btn.clicked.connect(self._paste_from_clipboard)
        url_row.addWidget(self.url_input, 1)
        url_row.addWidget(self.paste_btn)
        d_layout.addLayout(url_row)

        # Compact metadata preview card shown after pasting a valid link.
        self.preview_card = QFrame(glass)
        self.preview_card.setStyleSheet("""
            QFrame {
                background-color: rgba(12, 12, 16, 0.56);
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 12px;
            }
            QLabel { border: none; background: transparent; }
        """)
        p_row = QHBoxLayout(self.preview_card)
        p_row.setContentsMargins(10, 8, 12, 8)
        p_row.setSpacing(12)
        self.preview_thumb = QLabel()
        self.preview_thumb.setFixedSize(96, 54)
        self.preview_thumb.setAlignment(Qt.AlignCenter)
        self.preview_thumb.setStyleSheet("background:rgba(255,255,255,0.06); border-radius:7px; color:#A1A1AA;")
        p_text = QVBoxLayout()
        p_text.setSpacing(2)
        self.preview_title = QLabel()
        self.preview_title.setWordWrap(True)
        self.preview_title.setStyleSheet("color:#F4F4F5; font-size:13px; font-weight:600;")
        self.preview_meta = QLabel()
        self.preview_meta.setWordWrap(True)
        self.preview_meta.setStyleSheet("color:#A1A1AA; font-size:11px;")
        p_text.addWidget(self.preview_title)
        p_text.addWidget(self.preview_meta)
        p_row.addWidget(self.preview_thumb)
        p_row.addLayout(p_text, 1)
        self.preview_card.setVisible(False)
        d_layout.addWidget(self.preview_card)

        self.mode_bar = LiquidModeBar()
        self.mode_bar.modeChanged.connect(lambda _m: self._apply_mode_opts())
        d_layout.addWidget(self.mode_bar)

        # Обёртка удерживает строку настроек внутри карточки.
        # Переход делаем изменением высоты, а не QGraphicsOpacityEffect:
        # вложенные opacity-эффекты Qt конфликтовали с эффектом страницы.
        self.opts_container = QWidget(glass)
        self.opts_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.opts_container.setMinimumHeight(0)
        self.opts_container.setMaximumHeight(52)
        opts_container_layout = QVBoxLayout(self.opts_container)
        opts_container_layout.setContentsMargins(0, 0, 0, 0)
        opts_container_layout.setSpacing(0)

        self.opts_stack = QStackedWidget(self.opts_container)
        self.opts_stack.setFixedHeight(52)
        self.opts_stack.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.opts_stack.setContentsMargins(0, 0, 0, 0)

        media_page = QWidget()
        media_page.setFixedHeight(52)
        media_page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        media_row = QHBoxLayout(media_page)
        media_row.setContentsMargins(0, 0, 0, 0)
        media_row.setSpacing(10)

        self.quality_label = QLabel()
        self.quality_label.setObjectName("Muted")
        self.quality_combo = QComboBox()
        self.quality_combo.addItems(["Макс", "2160p", "1440p", "1080p", "720p", "480p"])
        self.quality_combo.setCurrentIndex(0)
        self._style_combo_popup(self.quality_combo)

        self.format_label = QLabel()
        self.format_label.setObjectName("Muted")
        self.format_combo = QComboBox()
        self.format_combo.addItems(["H.264 (MP4)", "H.264 (MOV, GPU)", "ProRes (MOV, CPU)", "VFW / Xvid (AVI)"])
        self._style_combo_popup(self.format_combo)
        self.format_combo.currentTextChanged.connect(self._on_video_format_selected)

        self.prores_profile_combo = QComboBox()
        self.prores_profile_combo.addItems(["422 Proxy", "422 LT", "422 Standard", "422 HQ"])
        self.prores_profile_combo.setCurrentIndex(2)
        self.prores_profile_combo.setVisible(False)
        self._style_combo_popup(self.prores_profile_combo)

        media_row.addWidget(self.quality_label)
        media_row.addWidget(self.quality_combo, 1)
        media_row.addWidget(self.format_label)
        media_row.addWidget(self.format_combo, 1)
        media_row.addWidget(self.prores_profile_combo)

        audio_page = QWidget()
        audio_page.setFixedHeight(52)
        audio_page.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        audio_row = QHBoxLayout(audio_page)
        audio_row.setContentsMargins(0, 0, 0, 0)
        audio_row.setSpacing(10)

        self.audio_bitrate_label = QLabel()
        self.audio_bitrate_label.setObjectName("Muted")
        self.bitrate_combo = QComboBox()
        self.bitrate_combo.addItems(["320k", "256k", "192k", "128k"])
        self._style_combo_popup(self.bitrate_combo)

        self.audio_codec_label = QLabel()
        self.audio_codec_label.setObjectName("Muted")
        self.audio_codec_combo = QComboBox()
        self.audio_codec_combo.addItems(["mp3", "m4a", "wav"])
        self._style_combo_popup(self.audio_codec_combo)

        audio_row.addWidget(self.audio_bitrate_label)
        audio_row.addWidget(self.bitrate_combo, 1)
        audio_row.addWidget(self.audio_codec_label)
        audio_row.addWidget(self.audio_codec_combo, 1)

        self.opts_stack.addWidget(media_page)
        self.opts_stack.addWidget(audio_page)

        opts_container_layout.addWidget(self.opts_stack)
        # Анимация сворачивания/раскрытия строки: без вложенных QPainter effects.
        self._opts_fade = QPropertyAnimation(self.opts_container, b"maximumHeight", self)
        self._opts_fade.setDuration(150)
        self._opts_fade.setEasingCurve(QEasingCurve.InOutCubic)
        self._opts_target_index = self.opts_stack.currentIndex()
        self._opts_fade_phase = "idle"
        self._opts_fade.finished.connect(self._finish_opts_transition)

        d_layout.addWidget(self.opts_container)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setFixedHeight(10)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setMaximumHeight(0)
        self.progress_bar.setVisible(False)
        self._progress_anim = QPropertyAnimation(self.progress_bar, b"maximumHeight", self)
        self._progress_anim.setDuration(280)
        self._progress_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._progress_value_anim = QPropertyAnimation(self.progress_bar, b"value", self)
        self._progress_value_anim.setDuration(360)
        self._progress_value_anim.setEasingCurve(QEasingCurve.OutCubic)
        d_layout.addWidget(self.progress_bar)

        toggles_row = QHBoxLayout()
        toggles_row.setSpacing(14)
        checkbox_qss = """
            QCheckBox { color: #D4D4D8; font-size: 12px; spacing: 8px; background: transparent; }
            QCheckBox::indicator {
                width: 16px; height: 16px; border-radius: 4px;
                border: 1px solid rgba(255,255,255,0.28);
                background: rgba(12,12,16,0.72);
            }
            QCheckBox::indicator:checked {
                background: #FAFAFA;
                border: 1px solid #FFFFFF;
            }
        """
        self.playlist_checkbox = QCheckBox()
        self.playlist_checkbox.setCursor(Qt.PointingHandCursor)
        self.playlist_checkbox.setStyleSheet(checkbox_qss)
        self.playlist_checkbox.toggled.connect(self._on_playlist_toggled)
        toggles_row.addWidget(self.playlist_checkbox)

        time_edit_qss = """
            QTimeEdit {
                background-color: rgba(12, 12, 16, 0.72);
                color: #F4F4F5;
                border: 1px solid rgba(255, 255, 255, 0.16);
                border-radius: 9px;
                padding: 5px 8px;
                font-size: 12px;
                font-family: Consolas, monospace;
            }
            QTimeEdit:focus { border-color: rgba(255, 255, 255, 0.52); }
            QTimeEdit:disabled {
                color: #6B6B76;
                border-color: rgba(255, 255, 255, 0.08);
                background-color: rgba(12, 12, 16, 0.35);
            }
            QTimeEdit::up-button, QTimeEdit::down-button { width: 14px; border: none; background: transparent; }
        """
        self.clip_checkbox = QCheckBox()
        self.clip_checkbox.setCursor(Qt.PointingHandCursor)
        self.clip_checkbox.setStyleSheet(checkbox_qss)
        self.clip_start_input = QTimeEdit(QTime(0, 0, 0))
        self.clip_start_input.setDisplayFormat("HH:mm:ss")
        self.clip_start_input.setFixedWidth(96)
        self.clip_start_input.setStyleSheet(time_edit_qss)
        self.clip_start_input.setToolTip("Начало (ЧЧ:ММ:СС)")
        self.clip_end_input = QTimeEdit(QTime(0, 0, 0))
        self.clip_end_input.setDisplayFormat("HH:mm:ss")
        self.clip_end_input.setFixedWidth(96)
        self.clip_end_input.setStyleSheet(time_edit_qss)
        self.clip_end_input.setToolTip("Конец (00:00:00 = до конца видео)")
        self.clip_sep = QLabel("—")
        self.clip_sep.setObjectName("Muted")
        self.clip_start_input.setEnabled(False)
        self.clip_sep.setEnabled(False)
        self.clip_end_input.setEnabled(False)
        self.clip_checkbox.toggled.connect(self._on_clip_toggled)

        toggles_row.addWidget(self.clip_checkbox)
        toggles_row.addWidget(self.clip_start_input)
        toggles_row.addWidget(self.clip_sep)
        toggles_row.addWidget(self.clip_end_input)
        toggles_row.addStretch(1)
        d_layout.addLayout(toggles_row)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.start_btn = QPushButton()
        self.start_btn.setObjectName("PrimaryBtn")
        self.start_btn.clicked.connect(self._toggle_download)
        self.add_queue_btn = QPushButton()
        self.add_queue_btn.setObjectName("SecondaryBtn")
        self.add_queue_btn.setMinimumHeight(44)
        self.add_queue_btn.clicked.connect(self._add_to_queue)
        btn_row.addWidget(self.start_btn, 1)
        btn_row.addWidget(self.add_queue_btn)
        d_layout.addLayout(btn_row)

        layout.addWidget(glass)

        self.status_label = QLabel()
        self.status_label.setObjectName("Muted")
        layout.addWidget(self.status_label)
        layout.addStretch()
        return page

    def _build_logs_page(self) -> QWidget:
        page = QWidget()
        page.setAttribute(Qt.WA_TranslucentBackground, True)
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        queue_card = QFrame()
        queue_card.setObjectName("GlassCard")
        q_layout = QVBoxLayout(queue_card)
        q_layout.setContentsMargins(16, 12, 16, 12)
        q_layout.setSpacing(8)
        q_header = QHBoxLayout()
        self.queue_title = QLabel()
        self.queue_title.setStyleSheet("font-size:15px; font-weight:700; color:#FAFAFA;")
        self.queue_count_badge = QLabel("0")
        self.queue_count_badge.setObjectName("Badge")
        self.queue_remove_btn = QPushButton()
        self.queue_remove_btn.setObjectName("SecondaryBtn")
        self.queue_remove_btn.clicked.connect(self._remove_selected_queue_item)
        self.queue_clear_btn = QPushButton()
        self.queue_clear_btn.setObjectName("SecondaryBtn")
        self.queue_clear_btn.clicked.connect(self._clear_queue)
        q_header.addWidget(self.queue_title)
        q_header.addWidget(self.queue_count_badge)
        q_header.addStretch(1)
        q_header.addWidget(self.queue_remove_btn)
        q_header.addWidget(self.queue_clear_btn)
        q_layout.addLayout(q_header)

        self.queue_list = QListWidget()
        self.queue_list.setMaximumHeight(160)
        self.queue_list.setStyleSheet("""
            QListWidget {
                background-color: rgba(12, 12, 16, 0.72);
                color: #E4E4E7;
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 10px;
                padding: 4px;
                font-size: 12px;
            }
            QListWidget::item { padding: 6px 8px; border-radius: 6px; }
            QListWidget::item:selected { background: rgba(255, 255, 255, 0.14); color: #FFFFFF; }
        """)
        q_layout.addWidget(self.queue_list)
        layout.addWidget(queue_card)

        self.logs_title = QLabel()
        self.logs_title.setObjectName("PageTitle")
        layout.addWidget(self.logs_title)
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumBlockCount(1000)
        layout.addWidget(self.log_box, 1)
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        page.setAttribute(Qt.WA_TranslucentBackground, True)
        layout = QVBoxLayout(page)
        layout.setSpacing(14)

        self.settings_title = QLabel()
        self.settings_title.setObjectName("PageTitle")
        layout.addWidget(self.settings_title)

        dir_card = QFrame()
        dir_card.setObjectName("GlassCard")
        dir_layout = QHBoxLayout(dir_card)
        dir_layout.setContentsMargins(18, 14, 18, 14)
        self.dir_label = QLabel()
        self.dir_label.setObjectName("Muted")
        self.btn_pick_dir = QPushButton()
        self.btn_pick_dir.setObjectName("SecondaryBtn")
        self.btn_pick_dir.clicked.connect(self._pick_dir)
        dir_layout.addWidget(self.dir_label, 1)
        dir_layout.addWidget(self.btn_pick_dir)
        layout.addWidget(dir_card)

        theme_card = QFrame()
        theme_card.setObjectName("GlassCard")
        t_layout = QVBoxLayout(theme_card)
        t_layout.setContentsMargins(18, 16, 18, 16)
        t_layout.setSpacing(12)

        self.theme_title = QLabel()
        self.theme_title.setStyleSheet("font-weight:700; font-size:14px; color:#FAFAFA;")
        bg_row = QHBoxLayout()
        bg_row.addWidget(self.theme_title, 1)
        self.btn_custom_bg = QPushButton()
        self.btn_custom_bg.setObjectName("SecondaryBtn")
        self.btn_custom_bg.clicked.connect(self._pick_bg_image)
        self.btn_reset_bg = QPushButton()
        self.btn_reset_bg.setObjectName("SecondaryBtn")
        self.btn_reset_bg.clicked.connect(self._reset_bg_image)
        bg_row.addWidget(self.btn_custom_bg)
        bg_row.addWidget(self.btn_reset_bg)
        t_layout.addLayout(bg_row)

        dim_row = QHBoxLayout()
        self.dim_lbl = QLabel()
        self.dim_lbl.setObjectName("Muted")
        self.dim_lbl.setFixedWidth(105)
        self.dim_slider = QSlider(Qt.Horizontal)
        self.dim_slider.setRange(0, 95)
        self.dim_val_label = QLabel("55%")
        self.dim_val_label.setObjectName("Muted")
        self.dim_val_label.setFixedWidth(48)
        self.dim_slider.valueChanged.connect(self._on_theme_changed)
        dim_row.addWidget(self.dim_lbl)
        dim_row.addWidget(self.dim_slider, 1)
        dim_row.addWidget(self.dim_val_label)
        t_layout.addLayout(dim_row)


        layout.addWidget(theme_card)

        tray_card = QFrame()
        tray_card.setObjectName("GlassCard")
        tray_row = QHBoxLayout(tray_card)
        tray_row.setContentsMargins(18, 13, 18, 13)
        tray_row.setSpacing(14)
        tray_text_col = QVBoxLayout()
        tray_text_col.setSpacing(3)
        self.tray_title = QLabel()
        self.tray_title.setStyleSheet("font-weight: 700; font-size: 13px; color: #FAFAFA;")
        self.tray_hint = QLabel()
        self.tray_hint.setObjectName("Muted")
        self.tray_hint.setWordWrap(True)
        tray_text_col.addWidget(self.tray_title)
        tray_text_col.addWidget(self.tray_hint)
        tray_row.addLayout(tray_text_col, 1)
        self.tray_checkbox = TraySwitch()
        self.tray_checkbox.setObjectName("TraySwitch")
        self.tray_checkbox.setToolTip("Включить или выключить сворачивание в трей")
        self.tray_checkbox.setChecked(bool(self._ui_cfg.get("minimize_to_tray", True)))
        self.tray_checkbox.toggled.connect(self._on_tray_setting_changed)
        tray_row.addWidget(self.tray_checkbox, 0, Qt.AlignVCenter)
        layout.addWidget(tray_card)

        cookies_card = QFrame()
        cookies_card.setObjectName("GlassCard")
        cookies_row = QHBoxLayout(cookies_card)
        cookies_row.setContentsMargins(18, 13, 18, 13)
        cookies_row.setSpacing(14)
        cookies_text_col = QVBoxLayout()
        cookies_text_col.setSpacing(3)
        self.cookies_title = QLabel()
        self.cookies_title.setStyleSheet("font-weight: 700; font-size: 13px; color: #FAFAFA;")
        self.cookies_hint = QLabel()
        self.cookies_hint.setObjectName("Muted")
        self.cookies_hint.setWordWrap(True)
        cookies_text_col.addWidget(self.cookies_title)
        cookies_text_col.addWidget(self.cookies_hint)
        cookies_row.addLayout(cookies_text_col, 1)
        self.cookies_browser_combo = QComboBox()
        self.cookies_browser_combo.addItems(["Не использовать", "chrome", "edge", "firefox", "brave", "opera", "vivaldi"])
        self.cookies_browser_combo.setFixedWidth(165)
        self._style_combo_popup(self.cookies_browser_combo)
        saved_browser = str(self._ui_cfg.get("cookies_browser", "") or "").strip().lower()
        saved_idx = self.cookies_browser_combo.findText(saved_browser)
        self.cookies_browser_combo.setCurrentIndex(saved_idx if saved_idx > 0 else 0)
        self.cookies_browser_combo.currentIndexChanged.connect(self._on_cookies_browser_changed)
        cookies_row.addWidget(self.cookies_browser_combo, 0, Qt.AlignVCenter)
        layout.addWidget(cookies_card)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)
        self.clear_cache_btn = QPushButton()
        self.clear_cache_btn.setObjectName("SecondaryBtn")
        self.clear_cache_btn.clicked.connect(self._clear_preview_cache)
        self.check_updates_btn = QPushButton()
        self.check_updates_btn.setObjectName("SecondaryBtn")
        self.check_updates_btn.clicked.connect(self._check_ytdlp_updates)
        actions_row.addWidget(self.clear_cache_btn, 1)
        actions_row.addWidget(self.check_updates_btn, 1)
        layout.addLayout(actions_row)
        layout.addStretch()
        return page

    def _apply_mode_opts(self) -> None:
        src = detect_source(self.url_input.text())
        is_sc = src == "SoundCloud"
        self.mode_bar.set_locked(is_sc)
        if is_sc and self.mode_bar.current_mode() != "audio":
            self.mode_bar.set_mode("audio", animate=True)

        mode = self.mode_bar.current_mode()
        target_idx = 1 if (is_sc or mode == "audio") else 0
        self._opts_target_index = target_idx

        if self._opts_fade_phase == "idle" and target_idx == self.opts_stack.currentIndex():
            self.opts_container.setMaximumHeight(52)
            return

        # Если пользователь быстро переключает режимы, продолжаем с текущей высоты.
        self._opts_fade.stop()
        self._opts_fade_phase = "out"
        self._opts_fade.setStartValue(self.opts_container.maximumHeight())
        self._opts_fade.setEndValue(0)
        self._opts_fade.setDuration(210)
        self._opts_fade.start()

    def _finish_opts_transition(self) -> None:
        if self._opts_fade_phase == "out":
            self.opts_stack.setCurrentIndex(self._opts_target_index)
            self.opts_stack.setFixedHeight(52)
            self.opts_stack.updateGeometry()
            self._opts_fade_phase = "in"
            self._opts_fade.setDuration(270)
            self._opts_fade.setStartValue(0)
            self._opts_fade.setEndValue(52)
            self._opts_fade.start()
        else:
            self._opts_fade_phase = "idle"
            self.opts_container.setMaximumHeight(52)

    def _update_format_options_for_source(self, source: str) -> None:
        """Hide AVI for TikTok links, where its audio streams are not reliably convertible."""
        if not hasattr(self, "format_combo"):
            return
        avi_label = "VFW / Xvid (AVI)"
        combo = self.format_combo
        previous_block_state = combo.blockSignals(True)
        try:
            avi_index = combo.findText(avi_label)
            if source == "TikTok":
                if avi_index >= 0:
                    selected_was_avi = combo.currentText() == avi_label
                    combo.removeItem(avi_index)
                    if selected_was_avi:
                        combo.setCurrentIndex(0)
            elif avi_index < 0:
                combo.addItem(avi_label)
        finally:
            combo.blockSignals(previous_block_state)

    def _on_video_format_selected(self, text: str) -> None:
        is_prores = text.startswith("ProRes")
        if hasattr(self, "prores_profile_combo"):
            self.prores_profile_combo.setVisible(is_prores)
        if not is_prores or self._ui_cfg.get("suppress_prores_warning", False):
            return
        dialog = ProResWarningDialog(self._lang, self)
        if dialog.exec() == QDialog.Accepted and dialog.suppress_checkbox.isChecked():
            self._ui_cfg["suppress_prores_warning"] = True
            self._save_settings()

    @staticmethod
    def _format_duration(seconds: int) -> str:
        if seconds <= 0:
            return ""
        h, rem = divmod(seconds, 3600)
        m, s = divmod(rem, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"

    def _apply_quality_items(self, heights: list[int]) -> None:
        if not hasattr(self, "quality_combo"):
            return
        prev_text = self.quality_combo.currentText()
        if heights:
            items = [self._tr("quality_max")] + [f"{h}p" for h in heights]
        else:
            items = [self._tr("quality_max"), "2160p", "1440p", "1080p", "720p", "480p"]
        self.quality_combo.blockSignals(True)
        self.quality_combo.clear()
        self.quality_combo.addItems(items)
        idx = self.quality_combo.findText(prev_text)
        self.quality_combo.setCurrentIndex(idx if idx >= 0 else 0)
        self.quality_combo.blockSignals(False)

    def _on_playlist_toggled(self, _checked: bool) -> None:
        url = self.url_input.text().strip()
        if url.startswith(("http://", "https://")):
            self._last_preview_url = ""
            self._meta_fetch_timer.start()

    def _check_ytdlp_updates(self) -> None:
        if self._update_worker is not None and self._update_worker.isRunning():
            return
        self.check_updates_btn.setEnabled(False)
        self.check_updates_btn.setText(self._tr("checking_updates"))
        self._update_worker = YtDlpUpdateWorker()
        self._update_worker.result.connect(self._on_ytdlp_update_result)
        self._update_worker.start()

    def _on_ytdlp_update_result(self, current: str, latest: str, error: str) -> None:
        self.check_updates_btn.setEnabled(True)
        self.check_updates_btn.setText(self._tr("check_updates"))
        is_en = self._lang == "EN"
        if error or not latest:
            QMessageBox.warning(
                self,
                "yt-dlp",
                (f"Failed to check updates: {error}" if is_en else f"Не удалось проверить обновления: {error}"),
            )
            return
        cur_label = current or ("unknown" if is_en else "неизвестно")
        if current and current == latest:
            QMessageBox.information(
                self,
                "yt-dlp",
                (f"You are using the latest yt-dlp version ({current})." if is_en else f"Установлена актуальная версия yt-dlp ({current})."),
            )
            return
        text = (
            f"Installed: {cur_label}\nLatest: {latest}\n\nOpen the yt-dlp releases page?"
            if is_en else
            f"Установлено: {cur_label}\nАктуальная версия: {latest}\n\nОткрыть страницу релизов yt-dlp?"
        )
        answer = QMessageBox.question(self, "yt-dlp", text, QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if answer == QMessageBox.Yes:
            QDesktopServices.openUrl(QUrl("https://github.com/yt-dlp/yt-dlp/releases/latest"))

    def _on_clip_toggled(self, checked: bool) -> None:
        self.clip_start_input.setEnabled(checked)
        self.clip_sep.setEnabled(checked)
        self.clip_end_input.setEnabled(checked)

    def _paste_from_clipboard(self) -> None:
        cb = QApplication.clipboard()
        if cb is None:
            return
        text = cb.text().strip()
        if text:
            self.url_input.setText(text)

    def _try_autofill_clipboard(self) -> None:
        if self.url_input.text().strip():
            return
        cb = QApplication.clipboard()
        if cb is None:
            return
        text = cb.text().strip()
        if text.startswith(("http://", "https://")) and detect_source(text) != "Другое":
            self.url_input.setText(text)

    def _start_metadata_fetch(self) -> None:
        url = self.url_input.text().strip()
        if not url.startswith(("http://", "https://")):
            return
        allow_pl = bool(hasattr(self, "playlist_checkbox") and self.playlist_checkbox.isChecked())
        cache_key = f"{int(allow_pl)}:{url}"
        if cache_key == self._last_preview_url:
            return
        self._last_preview_url = cache_key

        if self._meta_worker is not None and self._meta_worker.isRunning():
            self._meta_worker.cancel()

        self.preview_thumb.clear()
        self.preview_thumb.setText("…")
        self.preview_title.setText(self._tr("preview_loading"))
        self.preview_meta.setText("")
        self.preview_card.setVisible(True)

        worker = MetadataWorker(
            url,
            self._project_dir,
            self._preview_dir,
            allow_playlist=allow_pl,
            cookies_browser=str(self._ui_cfg.get("cookies_browser", "") or ""),
        )
        worker.loaded.connect(self._on_metadata_loaded)
        worker.failed.connect(self._on_metadata_failed)
        self._meta_worker = worker
        worker.start()

    def _on_metadata_loaded(self, data: dict) -> None:
        current_url = self.url_input.text().strip()
        if str(data.get("url") or "").strip() != current_url:
            return
        title = str(data.get("title") or "Без названия")
        uploader = str(data.get("uploader") or "")
        duration_text = self._format_duration(int(data.get("duration") or 0))
        is_playlist = bool(data.get("is_playlist"))
        entry_count = int(data.get("entry_count") or 0)
        heights = [int(h) for h in (data.get("heights") or []) if isinstance(h, int)]
        self._last_preview_heights = heights
        self._apply_quality_items(heights)

        parts: list[str] = []
        if is_playlist:
            pl_text = self._tr("preview_playlist")
            if entry_count > 0:
                pl_text += f" · {entry_count} {self._tr('preview_items')}"
            parts.append(pl_text)
        if uploader:
            parts.append(uploader)
        if duration_text and not is_playlist:
            parts.append(duration_text)
        if heights:
            shown = ", ".join(f"{h}p" for h in heights[:5])
            parts.append(f"{self._tr('preview_formats')} {shown}")

        self.preview_title.setText(title)
        self.preview_meta.setText(" · ".join(parts))

        thumb_path = str(data.get("thumbnail_path") or "")
        loaded = False
        if thumb_path:
            try:
                cached = Path(thumb_path)
                if cached.is_file():
                    pm = QPixmap()
                    if pm.loadFromData(cached.read_bytes()):
                        scaled = pm.scaled(96, 54, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                        x = max(0, (scaled.width() - 96) // 2)
                        y = max(0, (scaled.height() - 54) // 2)
                        self.preview_thumb.setPixmap(scaled.copy(x, y, 96, 54))
                        self.preview_thumb.setText("")
                        loaded = True
            except OSError:
                pass
        if not loaded:
            self.preview_thumb.clear()
            self.preview_thumb.setText("♫" if self.mode_bar.current_mode() == "audio" else "▶")
        self.preview_card.setVisible(True)

    def _on_metadata_failed(self, _err: str) -> None:
        if hasattr(self, "preview_card"):
            self.preview_card.setVisible(False)

    def _on_url_changed(self, text: str) -> None:
        stripped = text.strip()
        if not stripped:
            self._meta_fetch_timer.stop()
            if self._meta_worker is not None and self._meta_worker.isRunning():
                self._meta_worker.cancel()
            self._last_preview_url = ""
            self._last_preview_heights = []
            if hasattr(self, "preview_card"):
                self.preview_card.setVisible(False)
            self._apply_quality_items([])
            self.source_badge.setText(self._tr("dl_badge_idle"))
            self.mode_bar.set_locked(False)
            self._update_format_options_for_source("")
            self._apply_mode_opts()
            return
        src = detect_source(stripped)
        self._update_format_options_for_source(src)
        label = self._tr("source_other") if src == "Другое" else src
        self.source_badge.setText(label)
        self._apply_mode_opts()
        if stripped.startswith(("http://", "https://")):
            self._meta_fetch_timer.start()

    def _pick_bg_image(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(
            self,
            self._tr("bg_dialog"),
            str(self._project_dir),
            self._tr("bg_filter"),
        )
        if chosen:
            self._ui_cfg["bg_image"] = chosen
            self._apply_bg_settings()
            self._save_settings()
            self._retranslate_ui()

    def _reset_bg_image(self) -> None:
        self._ui_cfg["bg_image"] = str(self._project_dir / "assets" / "default_background.webp")
        self._apply_bg_settings()
        self._save_settings()
        self._retranslate_ui()

    def _on_tray_setting_changed(self, checked: bool) -> None:
        self._ui_cfg["minimize_to_tray"] = bool(checked)
        self._save_settings()

    def _on_cookies_browser_changed(self, index: int) -> None:
        val = "" if index <= 0 else self.cookies_browser_combo.currentText().strip().lower()
        self._ui_cfg["cookies_browser"] = val
        self._save_settings()

    def _on_theme_changed(self) -> None:
        self._ui_cfg["dimness"] = self.dim_slider.value()
        self.dim_val_label.setText(f"{self.dim_slider.value()}%")
        self._apply_bg_settings()
        # Debounce disk writes while dragging the slider.
        self._save_settings_timer.start()

    def dragEnterEvent(self, event) -> None:  # noqa: N802
        mime = event.mimeData()
        if mime.hasUrls() or mime.hasText():
            text = mime.text().strip() if mime.hasText() else ""
            if mime.hasUrls() or text.startswith(("http://", "https://")):
                event.acceptProposedAction()
                return
        event.ignore()

    def dropEvent(self, event) -> None:  # noqa: N802
        mime = event.mimeData()
        url_text = ""
        if mime.hasUrls():
            for qurl in mime.urls():
                candidate = qurl.toString().strip()
                if candidate.startswith(("http://", "https://")):
                    url_text = candidate
                    break
        if not url_text and mime.hasText():
            candidate = mime.text().strip()
            if candidate.startswith(("http://", "https://")):
                url_text = candidate
        if url_text:
            self.url_input.setText(url_text)
            if self.stack.currentIndex() != 0:
                self.nav_bar.set_index(0, animate=True)
                self._switch_page_animated(0)
            event.acceptProposedAction()
        else:
            event.ignore()

    def _on_bar_press(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def _on_bar_move(self, event) -> None:
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            if self._custom_maximized:
                return
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def _on_bar_double_click(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._toggle_max()

    def _run_window_transition(self, start: QRect, end: QRect, duration: int = 280,
                               opacity_start: float | None = None,
                               opacity_end: float | None = None, finished=None,
                               easing=QEasingCurve.InOutCubic) -> None:
        if self._window_action_anim is not None:
            self._window_action_anim.stop()
            self._window_action_anim.deleteLater()
        self.setGeometry(start)
        group = QParallelAnimationGroup(self)
        geometry = QPropertyAnimation(self, b"geometry", group)
        geometry.setDuration(duration)
        geometry.setStartValue(start)
        geometry.setEndValue(end)
        geometry.setEasingCurve(easing)
        group.addAnimation(geometry)
        if opacity_start is not None and opacity_end is not None:
            self.setWindowOpacity(opacity_start)
            opacity = QPropertyAnimation(self, b"windowOpacity", group)
            opacity.setDuration(duration)
            opacity.setStartValue(opacity_start)
            opacity.setEndValue(opacity_end)
            opacity.setEasingCurve(easing)
            group.addAnimation(opacity)
        if finished is not None:
            group.finished.connect(finished)
        self._window_action_anim = group
        group.start()

    @staticmethod
    def _scaled_window_rect(rect: QRect, factor: float) -> QRect:
        result = QRect(rect)
        result.setSize(result.size() * factor)
        result.moveCenter(rect.center())
        return result

    def _animate_minimize(self) -> None:
        if self._closing or self.isMinimized() or (self._window_action_anim and self._window_action_anim.state() == QPropertyAnimation.Running):
            return
        current = QRect(self.geometry())
        self._window_restore_geometry = QRect(current)
        target = self._scaled_window_rect(current, 0.965)
        def finish_minimize():
            self.showMinimized()
            QTimer.singleShot(0, lambda: self.setWindowOpacity(1.0))
            if self._window_action_anim:
                self._window_action_anim.deleteLater()
                self._window_action_anim = None
        self._run_window_transition(current, target, 280, 1.0, 0.0, finish_minimize, QEasingCurve.InCubic)

    def _animate_close(self) -> None:
        if self._closing:
            return
        self._closing = True
        current = QRect(self.geometry())
        target = self._scaled_window_rect(current, 0.965)
        def finish_close():
            self._closing = False
            # The custom title-bar close button uses this animation path,
            # so route it through the same tray behavior as a normal window close.
            if bool(self._ui_cfg.get("minimize_to_tray", True)) and QSystemTrayIcon.isSystemTrayAvailable():
                self._save_settings()
                self.hide()
                if hasattr(self, "_tray"):
                    self._tray.show()
                    self._tray.showMessage(
                        self._tr("tray_tip"),
                        self._tr("tray_show"),
                        QSystemTrayIcon.Information,
                        1600,
                    )
                return
            self._allow_close = True
            self.close()
        self._run_window_transition(current, target, 280, 1.0, 0.0, finish_close, QEasingCurve.InCubic)

    def closeEvent(self, event) -> None:  # noqa: N802
        self._save_settings()
        if not self._allow_close and bool(self._ui_cfg.get("minimize_to_tray", True)) and QSystemTrayIcon.isSystemTrayAvailable():
            event.ignore()
            self._hide_to_tray()
            return
        if not self._allow_close:
            event.ignore()
            self._animate_close()
            return
        event.accept()

    def changeEvent(self, event) -> None:  # noqa: N802
        super().changeEvent(event)
        if event.type() == QEvent.WindowStateChange:
            if self.isMinimized():
                self._was_minimized = True
                self._sync_background_activity()
                return
            if self._was_minimized and not self._closing:
                self._was_minimized = False
                QTimer.singleShot(0, self._animate_restore_from_minimize)
        self._sync_background_activity()

    def _animate_restore_from_minimize(self) -> None:
        if self._closing or self.isMinimized():
            return
        target = QRect(self._window_restore_geometry or self.geometry())
        start = self._scaled_window_rect(target, 0.965)
        self._run_window_transition(start, target, 300, 0.0, 1.0, easing=QEasingCurve.OutCubic)

    def _toggle_max(self) -> None:
        if self._window_action_anim is not None and self._window_action_anim.state() == QPropertyAnimation.Running:
            return
        if self.isMaximized() or self._custom_maximized:
            self._custom_maximized = False
            self.showNormal()
            if self._window_restore_geometry is not None:
                self.setGeometry(QRect(self._window_restore_geometry))
            self._size_grip.show()
            self._size_grip.raise_()
        else:
            self._window_restore_geometry = QRect(self.geometry())
            self._custom_maximized = True
            self._size_grip.hide()
            self.showMaximized()


    def _pick_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, self._tr("dir_dialog"), str(self._output_dir)
        )
        if chosen:
            self._output_dir = Path(chosen)
            self._ui_cfg["output_dir"] = str(self._output_dir)
            self.dir_label.setText(f"{self._tr('dir_prefix')} {self._output_dir}")
            self._save_settings()

    def _build_current_request(self) -> tuple[DownloadRequest, str] | None:
        url = self.url_input.text().strip()
        if not url:
            self.status_label.setText(self._tr("status_need_url"))
            return None

        mode = self.mode_bar.current_mode()
        is_audio = mode == "audio" or detect_source(url) == "SoundCloud"
        quality = (
            "best"
            if self.quality_combo.currentIndex() == 0
            else self.quality_combo.currentText().replace("p", "")
        )
        fmt = self.audio_codec_combo.currentText() if is_audio else self.format_combo.currentText()
        if not is_audio and detect_source(url) == "TikTok" and fmt.startswith("VFW / Xvid"):
            # Defensive guard in case a stale UI state or restored selection bypasses filtering.
            fmt = "H.264 (MP4)"
            safe_index = self.format_combo.findText(fmt)
            if safe_index >= 0:
                self.format_combo.setCurrentIndex(safe_index)
            self.log_box.appendPlainText("TikTok: формат AVI недоступен; выбран H.264 (MP4).")
        if is_audio:
            video_codec = "h264"
        elif fmt.startswith("H.264 (MOV, GPU)") or fmt.startswith("MOV (H.264"):
            # Backward-compatible internal key; actual encoder is auto-selected (NVENC/AMF).
            video_codec = "mov_h264"
        elif fmt.startswith("ProRes"):
            video_codec = "prores"
        elif fmt.startswith("VFW / Xvid"):
            video_codec = "avi"
        else:
            video_codec = "h264"

        download_playlist = bool(hasattr(self, "playlist_checkbox") and self.playlist_checkbox.isChecked())
        audio_bitrate = self.bitrate_combo.currentText().replace("k", "").strip() if hasattr(self, "bitrate_combo") else "192"
        use_clip = bool(hasattr(self, "clip_checkbox") and self.clip_checkbox.isChecked())
        clip_start_time = self.clip_start_input.time() if use_clip else QTime(0, 0, 0)
        clip_end_time = self.clip_end_input.time() if use_clip else QTime(0, 0, 0)
        clip_start = clip_start_time.toString("HH:mm:ss") if (use_clip and clip_start_time > QTime(0, 0, 0)) else ""
        clip_end = clip_end_time.toString("HH:mm:ss") if (use_clip and clip_end_time > QTime(0, 0, 0)) else ""
        prores_profile = self.prores_profile_combo.currentIndex() if hasattr(self, "prores_profile_combo") else 2
        req = DownloadRequest(
            url=url,
            output_dir=self._output_dir,
            mode="audio" if is_audio else mode,
            quality=quality,
            container="mp4" if is_audio else ("mov" if video_codec in ("prores", "mov_h264") else ("avi" if video_codec == "avi" else "mp4")),
            audio_codec=fmt if is_audio else "mp3",
            ffmpeg_dir=self._project_dir,
            video_codec=video_codec,
            preview_dir=self._preview_dir,
            download_playlist=download_playlist,
            audio_bitrate=audio_bitrate,
            clip_start=clip_start,
            clip_end=clip_end,
            prores_profile=prores_profile,
            cookies_browser=str(self._ui_cfg.get("cookies_browser", "") or ""),
        )
        preview_title = self.preview_title.text().strip() if (hasattr(self, "preview_card") and self.preview_card.isVisible() and self.preview_title.text() != self._tr("preview_loading")) else ""
        label = preview_title or url
        if download_playlist:
            label = f"[Playlist] {label}"
        if use_clip and (clip_start or clip_end):
            label = f"{label} [{clip_start or '0:00'}-{clip_end or 'end'}]"
        prores_tag = f" {self.prores_profile_combo.currentText()}" if (video_codec == "prores" and hasattr(self, "prores_profile_combo")) else ""
        fmt_tag = (f"{fmt} · {audio_bitrate}k" if fmt in ("mp3", "m4a") else fmt) if is_audio else f"{quality}{'p' if quality.isdigit() else ''} · {fmt}{prores_tag}"
        return req, f"{label} ({fmt_tag})"

    def _refresh_queue_view(self) -> None:
        if not hasattr(self, "queue_list"):
            return
        self.queue_list.clear()
        self.queue_count_badge.setText(str(len(self._download_queue)))
        if not self._download_queue:
            placeholder = QListWidgetItem(self._tr("queue_empty"))
            placeholder.setFlags(Qt.NoItemFlags)
            self.queue_list.addItem(placeholder)
            return
        for idx, (_req, label) in enumerate(self._download_queue, start=1):
            self.queue_list.addItem(f"{idx}. {label}")

    def _add_to_queue(self) -> None:
        built = self._build_current_request()
        if built is None:
            return
        req, label = built
        self._download_queue.append((req, label))
        self._refresh_queue_view()
        self.log_box.appendPlainText(f"{self._tr('queue_added')} {label}")
        self.status_label.setText(f"{self._tr('queue_added')} {len(self._download_queue)}")
        if not (self._worker and self._worker.isRunning()):
            self._start_next_from_queue()

    def _remove_selected_queue_item(self) -> None:
        row = self.queue_list.currentRow()
        if 0 <= row < len(self._download_queue):
            self._download_queue.pop(row)
            self._refresh_queue_view()

    def _clear_queue(self) -> None:
        self._download_queue.clear()
        self._refresh_queue_view()

    def _start_next_from_queue(self) -> None:
        if (self._worker and self._worker.isRunning()) or not self._download_queue:
            return
        req, _label = self._download_queue.pop(0)
        self._refresh_queue_view()
        self._start_worker(req)

    def _start_worker(self, req: DownloadRequest) -> None:
        self._queue_cancelled_current = False
        self._progress_value_anim.stop()
        self.progress_bar.setValue(0)
        self.progress_bar.setVisible(True)
        self._progress_anim.stop()
        self._progress_anim.setStartValue(self.progress_bar.maximumHeight())
        self._progress_anim.setEndValue(10)
        self._progress_anim.start()
        self.start_btn.setText(self._tr("btn_cancel"))
        self._bg.set_downloading(True)

        self._worker = DownloadWorker(req)
        self._worker.progress.connect(self._on_progress)
        self._worker.log_line.connect(self.log_box.appendPlainText)
        self._worker.finished_ok.connect(self._on_done_ok)
        self._worker.finished_meta.connect(self._on_download_metadata)
        self._worker.finished_err.connect(self._on_done_err)
        self._worker.start()

    def _toggle_download(self) -> None:
        if self._worker and self._worker.isRunning():
            self._queue_cancelled_current = True
            self._worker.cancel()
            self.start_btn.setEnabled(False)
            return

        built = self._build_current_request()
        if built is None:
            return
        req, _label = built
        self._start_worker(req)

    def _on_progress(self, pct: float, status: str) -> None:
        target = max(0, min(100, int(round(pct))))
        if target != self.progress_bar.value():
            self._progress_value_anim.stop()
            self._progress_value_anim.setStartValue(self.progress_bar.value())
            self._progress_value_anim.setEndValue(target)
            self._progress_value_anim.start()
        self.status_label.setText(status)

    def _finish_ui(self) -> None:
        self._bg.set_downloading(False)
        self.start_btn.setEnabled(True)
        self.start_btn.setText(self._tr("btn_download"))

    def _on_done_ok(self, msg: str) -> None:
        self._finish_ui()
        self.status_label.setText(msg)
        self.log_box.appendPlainText(msg)
        self._refresh_library()
        self._queue_completed_count += 1
        is_playlist_done = msg.startswith("Плейлист сохранён:")
        has_more_in_queue = not self._queue_cancelled_current and bool(self._download_queue)
        if has_more_in_queue:
            QTimer.singleShot(150, self._start_next_from_queue)
        else:
            # Notify mainly for playlists or multi-video queue batches.
            if (is_playlist_done or self._queue_completed_count >= 2) and hasattr(self, "_tray") and QSystemTrayIcon.isSystemTrayAvailable():
                notify_text = msg if is_playlist_done else f"Завершено загрузок: {self._queue_completed_count}"
                self._tray.showMessage(self._tr("tray_done_title"), notify_text, QSystemTrayIcon.Information, 4000)
            self._queue_completed_count = 0

    def _on_done_err(self, err: str) -> None:
        self._finish_ui()
        self.status_label.setText(self._tr("status_error"))
        self.log_box.appendPlainText(f"{self._tr('status_error')}: {err}")
        if not self._queue_cancelled_current and self._download_queue:
            QTimer.singleShot(150, self._start_next_from_queue)
        else:
            self._queue_completed_count = 0


def main() -> None:
    app = QApplication(sys.argv)
    win = DaunLoaderWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()