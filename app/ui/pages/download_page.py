"""Download page with clipboard detection, drag-and-drop, batch input, video preview, and playlist checklist."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThreadPool, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import (
    CheckBox,
    ComboBox,
    FluentIcon,
    IndeterminateProgressRing,
    LineEdit,
    MessageBoxBase,
    PlainTextEdit,
    SubtitleLabel,
)

from app import __author__, __app_name__
from app.core.engine import parse_batch_urls, validate_url
from app.core.errors import ClipDockError
from app.core.models import DownloadOptions, PlaylistEntry, VideoInfo
from app.core.settings import AppSettings
from app.core.updater import get_installed_yt_dlp_version
from app.ui.widgets.toast import show_error_toast, show_info_toast, show_warning_toast
from app.ui.widgets.video_card import PlaylistPreviewCard, VideoPreviewCard
from app.ui.workers import FetchInfoWorker


class _BatchInputDialog(MessageBoxBase):
    """Dialog for pasting multiple video/playlist URLs at once."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.titleLabel = SubtitleLabel("Batch URL Download", self)
        self.urlEdit = PlainTextEdit(self)
        self.urlEdit.setPlaceholderText(
            "Paste multiple URLs (one per line):\n"
            "https://www.youtube.com/watch?v=...\n"
            "https://vimeo.com/..."
        )
        self.urlEdit.setMinimumSize(480, 180)
        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(self.urlEdit)
        self.yesButton.setText("Load URLs")
        self.cancelButton.setText("Cancel")
        self.widget.setMinimumWidth(520)


class DownloadPage(QWidget):
    """Main Download workspace matching the ClipDock Stitch design."""

    enqueue_download = Signal(str, object, str, object)  # url, DownloadOptions, title, thumb

    def __init__(
        self,
        settings: AppSettings,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._settings = settings
        self._dismissed_clipboard_url = ""
        self._batch_urls: list[str] = []
        self._active_worker: Optional[FetchInfoWorker] = None

        self.setAcceptDrops(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        viewport = QWidget()
        viewport.setObjectName("ScrollViewport")
        scroll.setWidget(viewport)

        root = QVBoxLayout(viewport)
        root.setContentsMargins(28, 22, 28, 22)
        root.setSpacing(18)

        # 1. Clipboard Auto-Detect Banner
        self._clipboard_banner = QFrame()
        self._clipboard_banner.setObjectName("ClipboardBanner")
        self._clipboard_banner.setVisible(False)
        banner_lay = QHBoxLayout(self._clipboard_banner)
        banner_lay.setContentsMargins(14, 10, 14, 10)
        banner_lay.setSpacing(10)

        clip_icon = QLabel("Link detected in clipboard:")
        clip_icon.setStyleSheet("font-weight: 600; font-size: 13px;")
        self._clipboard_url_lbl = QLabel("")
        self._clipboard_url_lbl.setObjectName("BadgeChip")
        self._clipboard_url_lbl.setMaximumWidth(460)

        paste_banner_btn = QPushButton("Paste Link")
        paste_banner_btn.setObjectName("GradientButton")
        paste_banner_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        paste_banner_btn.clicked.connect(self._use_clipboard_banner_url)

        dismiss_banner_btn = QPushButton("×")
        dismiss_banner_btn.setObjectName("SecondaryPillButton")
        dismiss_banner_btn.setFixedWidth(32)
        dismiss_banner_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        dismiss_banner_btn.clicked.connect(self._dismiss_clipboard_banner)

        banner_lay.addWidget(clip_icon)
        banner_lay.addWidget(self._clipboard_url_lbl, 1)
        banner_lay.addWidget(paste_banner_btn)
        banner_lay.addWidget(dismiss_banner_btn)
        root.addWidget(self._clipboard_banner)

        # 2. Page Header
        hdr_row = QHBoxLayout()
        hdr_text = QVBoxLayout()
        hdr_text.setSpacing(4)
        title_line = QHBoxLayout()
        title_line.setSpacing(10)
        title_lbl = QLabel("Download Video")
        title_lbl.setObjectName("PageTitle")
        self._engine_pill = QLabel(f"yt-dlp {get_installed_yt_dlp_version()}")
        self._engine_pill.setObjectName("BadgeChip")
        title_line.addWidget(title_lbl)
        title_line.addWidget(self._engine_pill)
        title_line.addStretch(1)

        subtitle_lbl = QLabel(
            "Paste any video, playlist, or batch URL below to fetch formats and download instantly."
        )
        subtitle_lbl.setObjectName("MutedText")
        hdr_text.addLayout(title_line)
        hdr_text.addWidget(subtitle_lbl)
        hdr_row.addLayout(hdr_text, 1)
        root.addLayout(hdr_row)

        # 3. Large Rounded URL Input Bar
        url_card = QFrame()
        url_card.setObjectName("UrlBarCard")
        url_card.setFixedHeight(60)
        url_lay = QHBoxLayout(url_card)
        url_lay.setContentsMargins(16, 8, 12, 8)
        url_lay.setSpacing(8)

        link_badge = QLabel("🔗")
        link_badge.setStyleSheet("font-size: 16px;")
        self._url_input = QLineEdit()
        self._url_input.setObjectName("CleanUrlInput")
        self._url_input.setPlaceholderText(
            "Paste a link from YouTube, TikTok, Instagram, Facebook, Twitter/X, Reddit, Vimeo..."
        )
        self._url_input.returnPressed.connect(self.fetch_current_url)

        clear_btn = QPushButton("×")
        clear_btn.setObjectName("SecondaryPillButton")
        clear_btn.setFixedSize(32, 34)
        clear_btn.setToolTip("Clear URL")
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self._clear_url)

        paste_btn = QPushButton("Paste")
        paste_btn.setObjectName("SecondaryPillButton")
        paste_btn.setIcon(FluentIcon.PASTE.icon())
        paste_btn.setFixedHeight(36)
        paste_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        paste_btn.clicked.connect(self._paste_from_clipboard)

        batch_btn = QPushButton("Batch")
        batch_btn.setObjectName("SecondaryPillButton")
        batch_btn.setToolTip("Paste multiple URLs at once")
        batch_btn.setFixedHeight(36)
        batch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        batch_btn.clicked.connect(self._open_batch_dialog)

        self._spinner = IndeterminateProgressRing(self)
        self._spinner.setFixedSize(22, 22)
        self._spinner.setVisible(False)

        self._fetch_btn = QPushButton("  Fetch")
        self._fetch_btn.setObjectName("GradientButton")
        self._fetch_btn.setIcon(FluentIcon.SEARCH.icon())
        self._fetch_btn.setFixedHeight(38)
        self._fetch_btn.setMinimumWidth(104)
        self._fetch_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._fetch_btn.clicked.connect(self.fetch_current_url)

        url_lay.addWidget(link_badge)
        url_lay.addWidget(self._url_input, 1)
        url_lay.addWidget(clear_btn)
        url_lay.addWidget(paste_btn)
        url_lay.addWidget(batch_btn)
        url_lay.addWidget(self._spinner)
        url_lay.addWidget(self._fetch_btn)
        root.addWidget(url_card)

        # 4. Supported Platforms Strip
        platforms_row = QHBoxLayout()
        platforms_row.setSpacing(8)
        sup_lbl = QLabel("SUPPORTED:")
        sup_lbl.setObjectName("CaptionText")
        platforms_row.addWidget(sup_lbl)
        for name in ("YouTube", "TikTok", "Instagram", "Facebook", "Twitter/X", "Reddit", "Vimeo"):
            chip = QLabel(name)
            chip.setObjectName("PlatformChip")
            platforms_row.addWidget(chip)
        more_chip = QLabel("+ 1,000+ more supported")
        more_chip.setObjectName("BadgeChip")
        platforms_row.addWidget(more_chip)
        platforms_row.addStretch(1)
        root.addLayout(platforms_row)

        # 5. Content Stack: Empty / Single Video / Playlist / Batch
        self._stack = QStackedWidget()

        self._empty_card = self._build_empty_state()
        self._video_card = VideoPreviewCard(
            default_dir=settings.download_dir,
            default_quality=settings.default_quality,
            embed_thumb=settings.embed_thumbnail,
            embed_subs=settings.embed_subtitles,
        )
        self._video_card.download_requested.connect(self._on_single_download)

        self._playlist_card = PlaylistPreviewCard(default_dir=settings.download_dir)
        self._playlist_card.download_selected_requested.connect(self._on_playlist_download)

        self._batch_card = self._build_batch_card()

        self._stack.addWidget(self._empty_card)     # index 0
        self._stack.addWidget(self._video_card)     # index 1
        self._stack.addWidget(self._playlist_card)  # index 2
        self._stack.addWidget(self._batch_card)     # index 3
        self._stack.setCurrentIndex(0)
        root.addWidget(self._stack)

        root.addStretch(1)

        # 6. Footer + Legal note
        footer_col = QVBoxLayout()
        footer_col.setSpacing(2)
        brand_footer = QLabel(f"{__app_name__} by {__author__}")
        brand_footer.setObjectName("MutedText")
        brand_footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        legal_footer = QLabel(
            "Download only content you own or have permission to download. "
            "Respect creator copyright and platform Terms of Service."
        )
        legal_footer.setObjectName("CaptionText")
        legal_footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        legal_footer.setWordWrap(True)
        footer_col.addWidget(brand_footer)
        footer_col.addWidget(legal_footer)
        root.addLayout(footer_col)

    def _build_empty_state(self) -> QFrame:
        card = QFrame()
        card.setObjectName("GlassCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(32, 46, 32, 46)
        lay.setSpacing(10)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon_lbl = QLabel("⬇")
        icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_lbl.setStyleSheet(
            "font-size: 34px; color: #8B5CF6; "
            "background-color: rgba(139, 92, 246, 0.14); "
            "border-radius: 32px; min-width: 64px; min-height: 64px; max-width: 64px; max-height: 64px;"
        )
        title = QLabel("Paste or Drop a Video Link to Begin")
        title.setObjectName("SectionTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        desc = QLabel(
            "Supports 4K/1440p/1080p MP4 merging, MP3 audio extraction, subtitles, "
            "playlists, and batch URL queues."
        )
        desc.setObjectName("MutedText")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc.setWordWrap(True)
        desc.setMaximumWidth(520)

        lay.addWidget(icon_lbl, 0, Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(title)
        lay.addWidget(desc)
        return card

    def _build_batch_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("GlassCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 20, 20, 20)
        lay.setSpacing(14)

        self._batch_title = QLabel("Batch Download Queue (0 URLs)")
        self._batch_title.setObjectName("SectionTitle")
        lay.addWidget(self._batch_title)

        self._batch_list_preview = PlainTextEdit()
        self._batch_list_preview.setReadOnly(True)
        self._batch_list_preview.setMaximumHeight(160)
        lay.addWidget(self._batch_list_preview)

        opts_row = QHBoxLayout()
        opts_row.setSpacing(12)
        self._batch_quality = ComboBox()
        self._batch_quality.addItems(
            ["Best", "4K (2160p)", "1440p", "1080p", "720p", "480p", "360p", "MP3 (320 kbps)", "MP3 (192 kbps)"]
        )
        self._batch_dir = LineEdit()
        self._batch_dir.setText(self._settings.download_dir)
        browse_btn = QPushButton("Browse...")
        browse_btn.setObjectName("SecondaryPillButton")
        browse_btn.clicked.connect(self._browse_batch_dir)
        opts_row.addWidget(self._batch_quality, 1)
        opts_row.addWidget(self._batch_dir, 2)
        opts_row.addWidget(browse_btn)
        lay.addLayout(opts_row)

        checks = QHBoxLayout()
        self._batch_thumb_cb = CheckBox("Embed Thumbnail")
        self._batch_subs_cb = CheckBox("Embed Subtitles")
        checks.addWidget(self._batch_thumb_cb)
        checks.addWidget(self._batch_subs_cb)
        checks.addStretch(1)
        lay.addLayout(checks)

        queue_btn = QPushButton("  Add All to Download Queue")
        queue_btn.setObjectName("GradientButton")
        queue_btn.setIcon(FluentIcon.DOWNLOAD.icon())
        queue_btn.setFixedHeight(42)
        queue_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        queue_btn.clicked.connect(self._queue_batch_urls)
        lay.addWidget(queue_btn)
        return card

    def update_settings(self, settings: AppSettings) -> None:
        """Apply updated AppSettings to defaults on the Download page."""
        self._settings = settings
        self._batch_dir.setText(settings.download_dir)
        self._engine_pill.setText(f"yt-dlp {get_installed_yt_dlp_version()}")

    def refresh_engine_version(self) -> None:
        """Update the yt-dlp engine pill badge after background/manual updates."""
        self._engine_pill.setText(f"yt-dlp {get_installed_yt_dlp_version()}")

    def load_and_fetch_url(self, url: str) -> None:
        """Populate URL field and trigger fetch (used by Re-download from History)."""
        self._url_input.setText(url)
        self.fetch_current_url()

    def check_clipboard(self) -> None:
        """Inspect system clipboard for a valid media URL and show banner if new."""
        if not self._settings.clipboard_auto_detect:
            self._clipboard_banner.setVisible(False)
            return
        clipboard = QApplication.clipboard()
        if not clipboard:
            return
        text = (clipboard.text() or "").strip()
        if not text or "\n" in text or text == self._dismissed_clipboard_url:
            return
        if text == self._url_input.text().strip():
            return
        try:
            valid = validate_url(text)
        except ClipDockError:
            return
        self._clipboard_url_lbl.setText(valid)
        self._clipboard_url_lbl.setToolTip(valid)
        self._clipboard_banner.setVisible(True)

    def _use_clipboard_banner_url(self) -> None:
        url = self._clipboard_url_lbl.text().strip()
        self._clipboard_banner.setVisible(False)
        if url:
            self._url_input.setText(url)
            self.fetch_current_url()

    def _dismiss_clipboard_banner(self) -> None:
        self._dismissed_clipboard_url = self._clipboard_url_lbl.text().strip()
        self._clipboard_banner.setVisible(False)

    def _clear_url(self) -> None:
        self._url_input.clear()
        self._stack.setCurrentIndex(0)

    def _paste_from_clipboard(self) -> None:
        clipboard = QApplication.clipboard()
        text = (clipboard.text() or "").strip() if clipboard else ""
        if not text:
            show_warning_toast(self.window(), "Clipboard Empty", "Copy a video URL first.")
            return
        urls = parse_batch_urls(text)
        if len(urls) > 1:
            self._activate_batch_mode(urls)
            return
        self._url_input.setText(text)
        self._clipboard_banner.setVisible(False)
        self.fetch_current_url()

    def _open_batch_dialog(self) -> None:
        dlg = _BatchInputDialog(self.window())
        if dlg.exec():
            urls = parse_batch_urls(dlg.urlEdit.toPlainText())
            if not urls:
                show_warning_toast(self.window(), "No URLs Found", "Enter at least one valid URL.")
                return
            if len(urls) == 1:
                self._url_input.setText(urls[0])
                self.fetch_current_url()
            else:
                self._activate_batch_mode(urls)

    def _activate_batch_mode(self, urls: list[str]) -> None:
        valid_urls: list[str] = []
        for u in urls:
            try:
                valid_urls.append(validate_url(u))
            except ClipDockError:
                pass
        if not valid_urls:
            show_error_toast(self.window(), "Invalid URLs", "None of the pasted lines were valid http/https URLs.")
            return
        self._batch_urls = valid_urls
        self._batch_title.setText(f"Batch Download ({len(valid_urls)} URLs)")
        self._batch_list_preview.setPlainText("\n".join(valid_urls))
        self._batch_dir.setText(self._settings.download_dir)
        self._batch_thumb_cb.setChecked(self._settings.embed_thumbnail)
        self._batch_subs_cb.setChecked(self._settings.embed_subtitles)
        self._stack.setCurrentIndex(3)

    def _browse_batch_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Select Download Folder", self._batch_dir.text() or self._settings.download_dir
        )
        if chosen:
            self._batch_dir.setText(chosen)

    def _queue_batch_urls(self) -> None:
        if not self._batch_urls:
            return
        out_dir = Path(self._batch_dir.text().strip() or self._settings.download_dir)
        quality = self._batch_quality.currentText() or self._settings.default_quality
        for url in self._batch_urls:
            opts = DownloadOptions(
                output_dir=out_dir,
                quality=quality,
                filename_template=self._settings.filename_template,
                embed_thumbnail=self._batch_thumb_cb.isChecked(),
                embed_subtitles=self._batch_subs_cb.isChecked(),
                cookies_from_browser=self._settings.cookies_from_browser,
            )
            self.enqueue_download.emit(url, opts, url, None)
        show_info_toast(
            self.window(),
            "Queued Batch",
            f"Added {len(self._batch_urls)} links to the download queue.",
        )

    def fetch_current_url(self) -> None:
        """Fetch metadata for the URL in the input box on a worker thread."""
        raw = self._url_input.text().strip()
        urls = parse_batch_urls(raw)
        if len(urls) > 1:
            self._activate_batch_mode(urls)
            return

        try:
            cleaned = validate_url(raw)
        except ClipDockError as err:
            show_warning_toast(self.window(), "Invalid URL", err.user_message)
            return

        self._set_fetching(True)
        worker = FetchInfoWorker([cleaned], cookies_from_browser=self._settings.cookies_from_browser)
        self._active_worker = worker
        worker.signals.finished.connect(self._on_fetch_finished)
        worker.signals.failed.connect(self._on_fetch_failed)
        QThreadPool.globalInstance().start(worker)

    def _set_fetching(self, fetching: bool) -> None:
        self._spinner.setVisible(fetching)
        self._fetch_btn.setEnabled(not fetching)
        self._fetch_btn.setText("  Fetching..." if fetching else "  Fetch")

    def _on_fetch_finished(self, results: list[VideoInfo]) -> None:
        self._set_fetching(False)
        if not results:
            return
        info = results[0]
        if info.is_playlist and info.entries:
            self._playlist_card.set_playlist_info(
                info=info,
                default_dir=self._settings.download_dir,
                default_quality=self._settings.default_quality,
                embed_thumb=self._settings.embed_thumbnail,
                embed_subs=self._settings.embed_subtitles,
            )
            self._stack.setCurrentIndex(2)
        else:
            self._video_card.set_video_info(
                info=info,
                default_dir=self._settings.download_dir,
                default_quality=self._settings.default_quality,
                embed_thumb=self._settings.embed_thumbnail,
                embed_subs=self._settings.embed_subtitles,
            )
            self._stack.setCurrentIndex(1)

    def _on_fetch_failed(self, err: ClipDockError) -> None:
        self._set_fetching(False)
        show_error_toast(self.window(), "Fetch Failed", err.user_message)

    def _on_single_download(self, info: VideoInfo, opts: DownloadOptions) -> None:
        opts.filename_template = self._settings.filename_template
        opts.cookies_from_browser = self._settings.cookies_from_browser
        self.enqueue_download.emit(info.url, opts, info.title, info.thumbnail)
        show_info_toast(self.window(), "Added to Queue", info.title)

    def _on_playlist_download(
        self,
        info: VideoInfo,
        entries: list[PlaylistEntry],
        opts: DownloadOptions,
    ) -> None:
        for entry in entries:
            item_opts = DownloadOptions(
                output_dir=opts.output_dir,
                quality=opts.quality,
                filename_template=self._settings.filename_template,
                embed_thumbnail=opts.embed_thumbnail,
                embed_subtitles=opts.embed_subtitles,
                cookies_from_browser=self._settings.cookies_from_browser,
            )
            self.enqueue_download.emit(entry.url, item_opts, entry.title, entry.thumbnail)
        show_info_toast(
            self.window(),
            "Playlist Queued",
            f"Added {len(entries)} videos from '{info.title}' to Queue.",
        )

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        mime = event.mimeData()
        text = ""
        if mime.hasUrls():
            text = "\n".join(u.toString() for u in mime.urls())
        elif mime.hasText():
            text = mime.text()
        urls = parse_batch_urls(text)
        if len(urls) > 1:
            self._activate_batch_mode(urls)
        elif len(urls) == 1:
            self._url_input.setText(urls[0])
            self.fetch_current_url()
