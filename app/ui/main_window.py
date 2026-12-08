"""Main Fluent frameless desktop window, system tray, and startup orchestration for ClipDock."""

from __future__ import annotations

import logging
from typing import Optional

from PySide6.QtCore import QEvent, QObject, Qt, QThreadPool, QTimer, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMenu,
    QStackedWidget,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import MessageBox, MessageBoxBase, ProgressBar, SubtitleLabel
from qframelesswindow import FramelessWindow, StandardTitleBar

from app import __app_name__, __author__
from app.core.history import HistoryStore
from app.core.models import DownloadOptions, DownloadTask
from app.core.settings import AppSettings, SettingsManager
from app.core.updater import (
    FFmpegInstallResult,
    UpdateResult,
    resolve_ffmpeg_path,
    start_background_update_check,
)
from app.ui.pages.download_page import DownloadPage
from app.ui.pages.history_page import HistoryPage
from app.ui.pages.queue_page import QueuePage
from app.ui.pages.settings_page import SettingsPage
from app.ui.theme import apply_clipdock_theme, resolve_is_dark, resource_path
from app.ui.widgets.sidebar import SidebarWidget
from app.ui.widgets.toast import show_error_toast, show_info_toast, show_success_toast, show_warning_toast
from app.ui.workers import DownloadQueueManager, FFmpegDownloadWorker

logger = logging.getLogger("clipdock.ui")


class FFmpegSetupDialog(MessageBoxBase):
    """Modal Fluent progress dialog for downloading FFmpeg into %APPDATA%/ClipDock/bin."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.titleLabel = SubtitleLabel("Installing FFmpeg", self)
        self.statusLabel = QLabel(
            "Downloading FFmpeg for high-definition video merging and MP3 conversion...",
            self,
        )
        self.statusLabel.setWordWrap(True)
        self.progressBar = ProgressBar(self)
        self.progressBar.setRange(0, 100)
        self.progressBar.setValue(0)

        self.viewLayout.addWidget(self.titleLabel)
        self.viewLayout.addWidget(self.statusLabel)
        self.viewLayout.addWidget(self.progressBar)

        self.yesButton.setText("Close")
        self.yesButton.setEnabled(False)
        self.cancelButton.setVisible(False)
        self.widget.setMinimumWidth(440)

        self._worker = FFmpegDownloadWorker()
        self._worker.signals.progress.connect(self._on_progress)
        self._worker.signals.finished.connect(self._on_finished)
        QThreadPool.globalInstance().start(self._worker)

    def _on_progress(self, downloaded: int, total: Optional[int], pct: float, label: str) -> None:
        self.progressBar.setValue(int(round(pct)))
        if total:
            self.statusLabel.setText(
                f"{label} {pct:.1f}% ({downloaded // (1024 * 1024)} / {total // (1024 * 1024)} MB)"
            )
        else:
            self.statusLabel.setText(label)

    def _on_finished(self, result: FFmpegInstallResult) -> None:
        self.yesButton.setEnabled(True)
        if result.installed:
            self.progressBar.setValue(100)
            self.statusLabel.setText(result.message)
        elif result.offline:
            self.statusLabel.setText("Offline — FFmpeg download skipped. You can retry later in Settings.")
        else:
            self.statusLabel.setText(f"FFmpeg setup issue: {result.message}")


class MainWindow(FramelessWindow):
    """Primary ClipDock desktop window."""

    _bg_update_done = Signal(object)  # UpdateResult

    def __init__(
        self,
        settings_manager: Optional[SettingsManager] = None,
        history_store: Optional[HistoryStore] = None,
        skip_startup_tasks: bool = False,
    ) -> None:
        super().__init__()
        self._settings_manager = settings_manager or SettingsManager()
        self._settings: AppSettings = self._settings_manager.load()
        self._history_store = history_store or HistoryStore()
        self._queue_manager = DownloadQueueManager(
            history_store=self._history_store,
            max_concurrent=self._settings.concurrent_downloads,
            parent=self,
        )

        # Frameless title bar
        self.setTitleBar(StandardTitleBar(self))
        self.setWindowTitle(f"{__app_name__} — Video Downloader")
        ico_path = resource_path("assets/clipdock.ico")
        if ico_path.is_file():
            app_icon = QIcon(str(ico_path))
            self.setWindowIcon(app_icon)
        else:
            app_icon = QIcon()

        self.resize(1220, 800)
        self.setMinimumSize(980, 660)

        app = QApplication.instance()
        is_dark = resolve_is_dark(self._settings.theme)
        if isinstance(app, QApplication):
            is_dark = apply_clipdock_theme(app, self._settings.theme)

        # Main container below title bar
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 32, 0, 0)
        outer.setSpacing(0)

        shell = QWidget()
        shell.setObjectName("MainContentArea")
        shell_lay = QHBoxLayout(shell)
        shell_lay.setContentsMargins(0, 0, 0, 0)
        shell_lay.setSpacing(0)

        self._sidebar = SidebarWidget(is_dark=is_dark)
        self._sidebar.page_selected.connect(self.switch_page)
        self._sidebar.theme_toggled.connect(self._on_sidebar_theme_toggled)
        shell_lay.addWidget(self._sidebar)

        self._stack = QStackedWidget()
        self._stack.setObjectName("MainContentArea")

        self._download_page = DownloadPage(self._settings)
        self._queue_page = QueuePage(self._queue_manager)
        self._history_page = HistoryPage(self._history_store, self._settings)
        self._settings_page = SettingsPage(self._settings_manager, self._settings)

        self._pages = {
            "download": self._download_page,
            "queue": self._queue_page,
            "history": self._history_page,
            "settings": self._settings_page,
        }
        for page in self._pages.values():
            self._stack.addWidget(page)

        shell_lay.addWidget(self._stack, 1)
        outer.addWidget(shell, 1)
        self.titleBar.raise_()

        # Wire cross-component signals
        self._download_page.enqueue_download.connect(self._on_enqueue_download)
        self._history_page.redownload_requested.connect(self._on_redownload)
        self._settings_page.settings_saved.connect(self._on_settings_saved)
        self._settings_page.theme_changed.connect(self._apply_theme_mode)
        self._settings_page.ffmpeg_install_requested.connect(self._open_ffmpeg_dialog)
        self._settings_page.engine_updated.connect(self._download_page.refresh_engine_version)

        self._queue_manager.queue_counts_changed.connect(self._on_queue_counts_changed)
        self._queue_manager.task_completed.connect(self._on_download_completed)
        self._queue_manager.task_failed.connect(self._on_download_failed)
        self._bg_update_done.connect(self._on_background_update_done)

        # System tray icon
        self._tray: Optional[QSystemTrayIcon] = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self._init_tray(app_icon)

        # Clipboard monitoring
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.dataChanged.connect(self._download_page.check_clipboard)

        self.switch_page("download")

        if not skip_startup_tasks:
            QTimer.singleShot(150, self._run_startup_sequence)

    def _init_tray(self, icon: QIcon) -> None:
        tray = QSystemTrayIcon(icon, self)
        tray.setToolTip(f"{__app_name__} by {__author__}")
        menu = QMenu()
        show_action = menu.addAction("Open ClipDock")
        show_action.triggered.connect(self._restore_from_tray)
        menu.addSeparator()
        quit_action = menu.addAction("Quit")
        quit_action.triggered.connect(QApplication.quit)
        tray.setContextMenu(menu)
        tray.activated.connect(self._on_tray_activated)
        tray.show()
        self._tray = tray

    def _restore_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._restore_from_tray()

    def switch_page(self, key: str) -> None:
        """Switch the active content page and update sidebar selection."""
        widget = self._pages.get(key)
        if not widget:
            return
        self._stack.setCurrentWidget(widget)
        self._sidebar.set_active(key)
        if key == "history":
            self._history_page.refresh()
        elif key == "settings":
            self._settings_page.refresh_versions()

    def _on_enqueue_download(
        self,
        url: str,
        options: DownloadOptions,
        title: str,
        thumbnail: Optional[str],
    ) -> None:
        self._queue_manager.enqueue(url=url, options=options, title=title, thumbnail=thumbnail)

    def _on_redownload(self, url: str) -> None:
        self.switch_page("download")
        self._download_page.load_and_fetch_url(url)

    def _on_queue_counts_changed(self, active_count: int, _total: int) -> None:
        self._sidebar.set_queue_count(active_count)

    def _on_download_completed(self, task: DownloadTask) -> None:
        self._history_page.refresh()
        show_success_toast(self, "Download Complete", task.title)
        if self._tray and self._tray.isVisible():
            self._tray.showMessage(
                "ClipDock — Download Complete",
                task.title,
                QSystemTrayIcon.MessageIcon.Information,
                4000,
            )

    def _on_download_failed(self, task: DownloadTask, error_msg: str) -> None:
        show_error_toast(self, "Download Failed", f"{task.title}: {error_msg}")

    def _on_sidebar_theme_toggled(self, is_dark: bool) -> None:
        mode = "dark" if is_dark else "light"
        self._settings.theme = mode
        self._settings_manager.save(self._settings)
        self._apply_theme_mode(mode)
        self._settings_page._select_theme(mode, emit_signal=False)

    def _apply_theme_mode(self, mode: str) -> None:
        app = QApplication.instance()
        if isinstance(app, QApplication):
            is_dark = apply_clipdock_theme(app, mode)
            self._sidebar.set_dark_mode_state(is_dark)

    def _on_settings_saved(self, updated: AppSettings) -> None:
        self._settings = updated
        self._queue_manager.set_max_concurrent(updated.concurrent_downloads)
        self._queue_page.refresh_concurrency_label()
        self._download_page.update_settings(updated)
        self._history_page.update_settings(updated)
        self._apply_theme_mode(updated.theme)

    def _open_ffmpeg_dialog(self) -> None:
        if resolve_ffmpeg_path() is not None:
            show_info_toast(self, "FFmpeg Ready", "FFmpeg is already installed and available.")
            self._settings_page.refresh_versions()
            return
        dlg = FFmpegSetupDialog(self)
        dlg.exec()
        self._settings_page.refresh_versions()

    def _run_startup_sequence(self) -> None:
        if not self._settings.disclaimer_accepted:
            dlg = MessageBox(
                "Legal Disclaimer & Terms of Use",
                (
                    "ClipDock is intended for personal archiving and authorized downloads only.\n\n"
                    "You must only download content that you own or have explicit permission to "
                    "download, and you must respect each platform's Terms of Service and copyright laws."
                ),
                self,
            )
            dlg.yesButton.setText("I Agree & Continue")
            dlg.cancelButton.setText("Exit")
            if not dlg.exec():
                QApplication.quit()
                return
            self._settings.disclaimer_accepted = True
            self._settings_manager.save(self._settings)

        start_background_update_check(
            auto_update=self._settings.auto_update_engine,
            on_complete=self._bg_update_done.emit,
        )

        if resolve_ffmpeg_path() is None:
            self._open_ffmpeg_dialog()

        self._download_page.check_clipboard()

    def _on_background_update_done(self, res: UpdateResult) -> None:
        self._download_page.refresh_engine_version()
        self._settings_page.refresh_versions()
        if res.updated:
            show_success_toast(self, "Engine Updated", res.message)
        elif res.rolled_back:
            show_warning_toast(self, "Update Rolled Back", res.message)

    def changeEvent(self, event: QEvent) -> None:
        if event.type() == QEvent.Type.ActivationChange and self.isActiveWindow():
            self._download_page.check_clipboard()
        super().changeEvent(event)
