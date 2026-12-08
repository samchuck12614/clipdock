"""Headless UI smoke tests verifying MainWindow, pages, theme toggle, and queue integration."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from app.core.history import HistoryStore
from app.core.models import DownloadOptions, PlaylistEntry, VideoInfo
from app.core.settings import SettingsManager
from app.ui.main_window import MainWindow


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    assert isinstance(app, QApplication)
    return app


def test_main_window_pages_and_theme_switch(qapp: QApplication, tmp_path: Path) -> None:
    sm = SettingsManager(config_dir=tmp_path)
    hs = HistoryStore(db_path=tmp_path / "history.db")
    hs.add(
        url="https://example.com/v1",
        title="Test History Entry",
        file_path=str(tmp_path / "video.mp4"),
        quality="1080p",
        filesize=2048,
    )

    win = MainWindow(settings_manager=sm, history_store=hs, skip_startup_tasks=True)

    # Switch through all 4 sidebar pages
    for page_key in ("download", "queue", "history", "settings"):
        win.switch_page(page_key)
        assert win._stack.currentWidget() is win._pages[page_key]

    # Toggle dark/light theme
    win._apply_theme_mode("light")
    assert win._sidebar._theme_switch.isChecked() is False
    win._apply_theme_mode("dark")
    assert win._sidebar._theme_switch.isChecked() is True

    # Populate single video preview and playlist checklist
    sample_info = VideoInfo(
        id="v1",
        url="https://example.com/v1",
        title="Sample 4K Clip",
        duration=95,
        uploader="Sam",
        extractor="Youtube",
        available_qualities=["Best", "1080p", "720p", "MP3 (320 kbps)"],
    )
    win._download_page._on_fetch_finished([sample_info])
    assert win._download_page._stack.currentIndex() == 1

    playlist_info = VideoInfo(
        id="pl1",
        url="https://example.com/pl",
        title="Sample Playlist",
        is_playlist=True,
        playlist_title="Sample Playlist",
        playlist_count=2,
        entries=[
            PlaylistEntry(index=1, id="a", url="https://example.com/a", title="Item A"),
            PlaylistEntry(index=2, id="b", url="https://example.com/b", title="Item B"),
        ],
    )
    win._download_page._on_fetch_finished([playlist_info])
    assert win._download_page._stack.currentIndex() == 2

    # Verify queue card addition & cancellation without starting network
    opts = DownloadOptions(output_dir=tmp_path)
    task = win._queue_manager.enqueue("https://example.com/a", opts, title="Queued Item")
    assert task.id in win._queue_page._cards
    win._queue_manager.cancel_task(task.id)
    win._queue_manager.remove_task(task.id)
    assert task.id not in win._queue_page._cards

    win.close()
