"""Download Queue page matching the ClipDock Queue Stitch mockup."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import FluentIcon

from app import __author__, __version__
from app.core.models import DownloadTask
from app.ui.theme import format_speed
from app.ui.widgets.progress_item import QueueItemCard
from app.ui.workers import DownloadQueueManager


class QueuePage(QWidget):
    """Displays queued, active, paused, completed, and failed downloads."""

    def __init__(
        self,
        queue_manager: DownloadQueueManager,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._queue = queue_manager
        self._cards: dict[str, QueueItemCard] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 18)
        root.setSpacing(16)

        # Header
        hdr_row = QHBoxLayout()
        hdr_left = QVBoxLayout()
        hdr_left.setSpacing(4)
        title_line = QHBoxLayout()
        title_line.setSpacing(10)
        title = QLabel("Download Queue")
        title.setObjectName("PageTitle")
        self._counts_pill = QLabel("0 Active • 0 Completed")
        self._counts_pill.setObjectName("BadgeChip")
        self._speed_pill = QLabel("0 KB/s Total")
        self._speed_pill.setObjectName("BadgeChip")
        title_line.addWidget(title)
        title_line.addWidget(self._counts_pill)
        title_line.addWidget(self._speed_pill)
        title_line.addStretch(1)

        subtitle = QLabel("Manage active downloads, pause or resume transfers, and inspect progress.")
        subtitle.setObjectName("MutedText")
        hdr_left.addLayout(title_line)
        hdr_left.addWidget(subtitle)
        hdr_row.addLayout(hdr_left, 1)

        pause_all_btn = QPushButton("Pause All")
        pause_all_btn.setObjectName("SecondaryPillButton")
        pause_all_btn.setIcon(FluentIcon.PAUSE.icon())
        pause_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pause_all_btn.clicked.connect(self._queue.pause_all)

        resume_all_btn = QPushButton("Resume All")
        resume_all_btn.setObjectName("SecondaryPillButton")
        resume_all_btn.setIcon(FluentIcon.PLAY.icon())
        resume_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        resume_all_btn.clicked.connect(self._queue.resume_all)

        clear_btn = QPushButton("Clear Completed")
        clear_btn.setObjectName("SecondaryPillButton")
        clear_btn.setIcon(FluentIcon.DELETE.icon())
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self._queue.clear_completed)

        hdr_row.addWidget(pause_all_btn)
        hdr_row.addWidget(resume_all_btn)
        hdr_row.addWidget(clear_btn)
        root.addLayout(hdr_row)

        # Scroll area for Queue cards
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._viewport = QWidget()
        self._viewport.setObjectName("ScrollViewport")
        self._list_layout = QVBoxLayout(self._viewport)
        self._list_layout.setContentsMargins(0, 0, 4, 0)
        self._list_layout.setSpacing(12)

        self._empty_card = self._build_empty_state()
        self._list_layout.addWidget(self._empty_card)
        self._list_layout.addStretch(1)
        scroll.setWidget(self._viewport)
        root.addWidget(scroll, 1)

        # Bottom status bar
        bottom_row = QHBoxLayout()
        self._concurrency_lbl = QLabel(
            f"Max Concurrent: {self._queue.max_concurrent} Downloads"
        )
        self._concurrency_lbl.setObjectName("CaptionText")
        ver_lbl = QLabel(f"ClipDock v{__version__} • by {__author__}")
        ver_lbl.setObjectName("CaptionText")
        bottom_row.addWidget(self._concurrency_lbl)
        bottom_row.addStretch(1)
        bottom_row.addWidget(ver_lbl)
        root.addLayout(bottom_row)

        # Connect Queue signals
        self._queue.task_added.connect(self._on_task_added)
        self._queue.task_updated.connect(self._on_task_updated)
        self._queue.task_removed.connect(self._on_task_removed)
        self._queue.queue_counts_changed.connect(self._refresh_header_stats)

    def _build_empty_state(self) -> QFrame:
        card = QFrame()
        card.setObjectName("GlassCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(32, 56, 32, 56)
        lay.setSpacing(10)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel("⏳")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            "font-size: 32px; color: #8B5CF6; "
            "background-color: rgba(139, 92, 246, 0.14); "
            "border-radius: 32px; min-width: 64px; min-height: 64px; max-width: 64px; max-height: 64px;"
        )
        title = QLabel("Your Download Queue is Empty")
        title.setObjectName("SectionTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc = QLabel("Fetch a video or playlist on the Download page to start queuing media.")
        desc.setObjectName("MutedText")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lay.addWidget(icon, 0, Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(title)
        lay.addWidget(desc)
        return card

    def refresh_concurrency_label(self) -> None:
        """Sync footer label when max_concurrent changes in Settings."""
        self._concurrency_lbl.setText(
            f"Max Concurrent: {self._queue.max_concurrent} Downloads"
        )

    def _on_task_added(self, task: DownloadTask) -> None:
        self._empty_card.setVisible(False)
        card = QueueItemCard(task)
        card.pause_clicked.connect(self._queue.pause_task)
        card.resume_clicked.connect(self._queue.resume_task)
        card.cancel_clicked.connect(self._queue.cancel_task)
        card.remove_clicked.connect(self._queue.remove_task)
        card.open_file_clicked.connect(self._open_file)
        card.open_folder_clicked.connect(self._open_folder)
        self._cards[task.id] = card
        # Insert before trailing stretch
        self._list_layout.insertWidget(self._list_layout.count() - 1, card)
        self._refresh_header_stats()

    def _on_task_updated(self, task: DownloadTask) -> None:
        card = self._cards.get(task.id)
        if card:
            card.update_task(task)
        self._refresh_header_stats()

    def _on_task_removed(self, task_id: str) -> None:
        card = self._cards.pop(task_id, None)
        if card:
            self._list_layout.removeWidget(card)
            card.deleteLater()
        self._empty_card.setVisible(len(self._cards) == 0)
        self._refresh_header_stats()

    def _refresh_header_stats(self, *_args: object) -> None:
        tasks = self._queue.tasks()
        active = sum(
            1 for t in tasks if t.status in ("pending", "downloading", "processing", "updating")
        )
        completed = sum(1 for t in tasks if t.status == "completed")
        self._counts_pill.setText(f"{active} Active • {completed} Completed")
        spd = self._queue.total_speed()
        self._speed_pill.setText(f"{format_speed(spd)} Total" if spd > 0 else "Idle")

    @staticmethod
    def _open_file(path_str: str) -> None:
        path = Path(path_str)
        if path.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    @staticmethod
    def _open_folder(path_str: str) -> None:
        path = Path(path_str)
        folder = path.parent if path.parent.exists() else Path(os.path.dirname(path_str))
        if folder.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))
