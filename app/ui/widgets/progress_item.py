"""Download queue progress item widget matching the ClipDock Queue mockup."""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget
from qfluentwidgets import FluentIcon

from app.core.models import DownloadTask
from app.ui.theme import format_bytes, format_eta, format_speed
from app.ui.widgets.video_card import RoundedThumbnailLabel


class QueueItemCard(QFrame):
    """Queue card showing thumbnail, status pill, progress bar, speed, ETA, and controls."""

    pause_clicked = Signal(str)
    resume_clicked = Signal(str)
    cancel_clicked = Signal(str)
    remove_clicked = Signal(str)
    open_file_clicked = Signal(str)
    open_folder_clicked = Signal(str)

    def __init__(self, task: DownloadTask, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("GlassCard")
        self.task_id = task.id
        self._file_path: str = ""

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(16)

        self._thumb = RoundedThumbnailLabel(176, 100, radius=10)
        self._thumb.set_thumbnail_url(task.thumbnail)
        root.addWidget(self._thumb)

        center = QVBoxLayout()
        center.setSpacing(6)

        badges_row = QHBoxLayout()
        badges_row.setSpacing(8)
        self._quality_pill = QLabel(task.options.quality)
        self._quality_pill.setObjectName("BadgeChip")
        self._status_pill = QLabel("Queued")
        self._status_pill.setObjectName("BadgeChip")
        badges_row.addWidget(self._quality_pill)
        badges_row.addWidget(self._status_pill)
        badges_row.addStretch(1)
        center.addLayout(badges_row)

        self._title_lbl = QLabel(task.title or task.url)
        self._title_lbl.setStyleSheet("font-size: 14px; font-weight: 600;")
        center.addWidget(self._title_lbl)

        self._progress_bar = QProgressBar()
        self._progress_bar.setObjectName("ClipProgressBar")
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setTextVisible(False)
        self._progress_bar.setFixedHeight(8)
        center.addWidget(self._progress_bar)

        stats_row = QHBoxLayout()
        self._left_stat = QLabel("Waiting in queue...")
        self._left_stat.setObjectName("MutedText")
        self._right_stat = QLabel("")
        self._right_stat.setObjectName("CaptionText")
        stats_row.addWidget(self._left_stat, 1)
        stats_row.addWidget(self._right_stat)
        center.addLayout(stats_row)

        root.addLayout(center, 1)

        # Right-hand action buttons
        actions = QVBoxLayout()
        actions.setSpacing(6)
        actions.setAlignment(Qt.AlignmentFlag.AlignVCenter)

        self._primary_btn = QPushButton("Pause")
        self._primary_btn.setObjectName("SecondaryPillButton")
        self._primary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._primary_btn.setFixedWidth(104)
        self._primary_btn.clicked.connect(self._on_primary_clicked)

        self._secondary_btn = QPushButton("Cancel")
        self._secondary_btn.setObjectName("SecondaryPillButton")
        self._secondary_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._secondary_btn.setFixedWidth(104)
        self._secondary_btn.clicked.connect(self._on_secondary_clicked)

        actions.addWidget(self._primary_btn)
        actions.addWidget(self._secondary_btn)
        root.addLayout(actions)

        self._current_status = ""
        self.update_task(task)

    def update_task(self, task: DownloadTask) -> None:
        """Refresh card state from a DownloadTask snapshot."""
        self._current_status = task.status
        self._title_lbl.setText(task.title or task.url)
        if task.output_path:
            self._file_path = str(task.output_path)

        p = task.progress
        pct = int(round(p.percent))
        self._progress_bar.setValue(pct)

        if task.status == "downloading":
            self._set_status_pill("Downloading", "BadgeChip")
            self._thumb.set_badges(f"{pct}%", "")
            dl = format_bytes(p.downloaded_bytes)
            tot = format_bytes(p.total_bytes)
            spd = format_speed(p.speed)
            self._left_stat.setText(f"{p.percent:.1f}%  •  {dl} / {tot}  •  ↓ {spd}")
            self._right_stat.setText(f"ETA: {format_eta(p.eta)}")
            self._primary_btn.setText("Pause")
            self._primary_btn.setObjectName("SecondaryPillButton")
            self._primary_btn.setIcon(FluentIcon.PAUSE.icon())
            self._primary_btn.setVisible(True)
            self._secondary_btn.setText("Cancel")

        elif task.status == "processing":
            self._set_status_pill("Processing", "BadgeChip")
            self._thumb.set_badges("FFmpeg", "")
            self._left_stat.setText(p.message or "Merging / converting media...")
            self._right_stat.setText("Almost done")
            self._primary_btn.setVisible(False)
            self._secondary_btn.setText("Cancel")

        elif task.status == "updating":
            self._set_status_pill("Updating Engine", "StatusWarningPill")
            self._left_stat.setText(p.message or "Updating yt-dlp and retrying...")
            self._right_stat.setText("")
            self._primary_btn.setVisible(False)
            self._secondary_btn.setText("Cancel")

        elif task.status == "paused":
            self._set_status_pill("Paused", "StatusWarningPill")
            self._thumb.set_badges("Paused", "")
            self._left_stat.setText(f"{p.percent:.1f}% • Download suspended")
            self._right_stat.setText("")
            self._primary_btn.setText("Resume")
            self._primary_btn.setObjectName("GradientButton")
            self._primary_btn.setIcon(FluentIcon.PLAY.icon())
            self._primary_btn.setVisible(True)
            self._secondary_btn.setText("Cancel")

        elif task.status == "completed":
            self._set_status_pill("Completed", "StatusSuccessPill")
            self._thumb.set_badges("100%", "")
            self._progress_bar.setValue(100)
            self._left_stat.setText(self._file_path or "Saved to downloads folder")
            self._right_stat.setText("Ready")
            self._primary_btn.setText("Open File")
            self._primary_btn.setObjectName("GradientButton")
            self._primary_btn.setIcon(FluentIcon.PLAY.icon())
            self._primary_btn.setVisible(bool(self._file_path))
            self._secondary_btn.setText("Folder")

        elif task.status in ("error", "cancelled"):
            label = "Cancelled" if task.status == "cancelled" else "Error"
            self._set_status_pill(label, "StatusErrorPill")
            self._thumb.set_badges(label, "")
            self._left_stat.setText(task.error or "Cancelled by user.")
            self._right_stat.setText("")
            self._primary_btn.setText("Retry")
            self._primary_btn.setObjectName("GradientButton")
            self._primary_btn.setIcon(FluentIcon.SYNC.icon())
            self._primary_btn.setVisible(True)
            self._secondary_btn.setText("Remove")

        else:
            self._set_status_pill("Queued", "BadgeChip")
            self._left_stat.setText("Waiting in queue...")
            self._right_stat.setText("")
            self._primary_btn.setText("Pause")
            self._primary_btn.setObjectName("SecondaryPillButton")
            self._primary_btn.setVisible(True)
            self._secondary_btn.setText("Remove")

        self._primary_btn.style().unpolish(self._primary_btn)
        self._primary_btn.style().polish(self._primary_btn)

    def _set_status_pill(self, text: str, object_name: str) -> None:
        self._status_pill.setText(text)
        self._status_pill.setObjectName(object_name)
        self._status_pill.style().unpolish(self._status_pill)
        self._status_pill.style().polish(self._status_pill)

    def _on_primary_clicked(self) -> None:
        if self._current_status in ("downloading", "pending"):
            self.pause_clicked.emit(self.task_id)
        elif self._current_status in ("paused", "error", "cancelled"):
            self.resume_clicked.emit(self.task_id)
        elif self._current_status == "completed" and self._file_path:
            self.open_file_clicked.emit(self._file_path)

    def _on_secondary_clicked(self) -> None:
        if self._current_status in ("downloading", "processing", "updating", "paused"):
            self.cancel_clicked.emit(self.task_id)
        elif self._current_status == "completed" and self._file_path:
            self.open_folder_clicked.emit(self._file_path)
        else:
            self.remove_clicked.emit(self.task_id)
