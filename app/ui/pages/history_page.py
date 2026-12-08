"""Download History page backed by SQLite matching the ClipDock History Stitch mockup."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QUrl, Signal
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
from qfluentwidgets import FluentIcon, MessageBox, SearchLineEdit

from app.core.history import HistoryRecord, HistoryStore
from app.core.settings import AppSettings
from app.ui.theme import format_bytes
from app.ui.widgets.toast import show_info_toast, show_warning_toast
from app.ui.widgets.video_card import RoundedThumbnailLabel


class HistoryPage(QWidget):
    """Searchable SQLite history view with Open File, Open Folder, Re-download, and Delete."""

    redownload_requested = Signal(str)  # url

    def __init__(
        self,
        history_store: HistoryStore,
        settings: AppSettings,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._store = history_store
        self._settings = settings
        self._filter_mode = "all"  # "all", "video", "audio"

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 22, 28, 20)
        root.setSpacing(16)

        # Header
        hdr_row = QHBoxLayout()
        hdr_left = QVBoxLayout()
        hdr_left.setSpacing(4)
        title = QLabel("Download History")
        title.setObjectName("PageTitle")
        subtitle = QLabel("Browse, open, re-download, or clean up completed downloads.")
        subtitle.setObjectName("MutedText")
        hdr_left.addWidget(title)
        hdr_left.addWidget(subtitle)
        hdr_row.addLayout(hdr_left, 1)

        clear_btn = QPushButton("Clear History")
        clear_btn.setObjectName("SecondaryPillButton")
        clear_btn.setIcon(FluentIcon.DELETE.icon())
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self._confirm_clear_all)
        hdr_row.addWidget(clear_btn)
        root.addLayout(hdr_row)

        # Stat cards row
        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)
        self._count_stat = self._make_stat_card("Files Downloaded", "0")
        self._size_stat = self._make_stat_card("Total Media Saved", "0 B")
        self._disk_stat = self._make_stat_card("Free Disk Space", "--")
        stats_row.addWidget(self._count_stat[0], 1)
        stats_row.addWidget(self._size_stat[0], 1)
        stats_row.addWidget(self._disk_stat[0], 1)
        root.addLayout(stats_row)

        # Search + filter pills
        search_row = QHBoxLayout()
        search_row.setSpacing(10)
        self._search_edit = SearchLineEdit()
        self._search_edit.setPlaceholderText("Search downloads by title, URL, or uploader...")
        self._search_edit.textChanged.connect(self.refresh)
        search_row.addWidget(self._search_edit, 1)

        self._filter_btns: dict[str, QPushButton] = {}
        for mode, label in (("all", "All Downloads"), ("video", "Videos"), ("audio", "Audio")):
            btn = QPushButton(label)
            btn.setObjectName("SecondaryPillButton")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _c=False, m=mode: self._set_filter(m))
            self._filter_btns[mode] = btn
            search_row.addWidget(btn)
        root.addLayout(search_row)

        # Scroll list
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        viewport = QWidget()
        viewport.setObjectName("ScrollViewport")
        self._list_layout = QVBoxLayout(viewport)
        self._list_layout.setContentsMargins(0, 0, 4, 0)
        self._list_layout.setSpacing(10)
        scroll.setWidget(viewport)
        root.addWidget(scroll, 1)

        self._set_filter("all")

    @staticmethod
    def _make_stat_card(label: str, value: str) -> tuple[QFrame, QLabel]:
        card = QFrame()
        card.setObjectName("StatCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 12, 16, 12)
        lay.setSpacing(2)
        val_lbl = QLabel(value)
        val_lbl.setStyleSheet("font-size: 20px; font-weight: 700;")
        txt_lbl = QLabel(label)
        txt_lbl.setObjectName("MutedText")
        lay.addWidget(val_lbl)
        lay.addWidget(txt_lbl)
        return card, val_lbl

    def update_settings(self, settings: AppSettings) -> None:
        """Update settings reference (for disk free space target path)."""
        self._settings = settings
        self.refresh()

    def _set_filter(self, mode: str) -> None:
        self._filter_mode = mode
        for k, btn in self._filter_btns.items():
            btn.setObjectName("GradientButton" if k == mode else "SecondaryPillButton")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.refresh()

    def refresh(self) -> None:
        """Reload records from SQLite matching search & filter."""
        query = self._search_edit.text().strip()
        all_records = self._store.list_all()
        filtered = self._store.list_all(search=query)

        if self._filter_mode == "audio":
            filtered = [
                r
                for r in filtered
                if "mp3" in r.quality.lower() or r.file_path.lower().endswith((".mp3", ".m4a", ".opus"))
            ]
        elif self._filter_mode == "video":
            filtered = [
                r
                for r in filtered
                if "mp3" not in r.quality.lower() and not r.file_path.lower().endswith((".mp3", ".m4a", ".opus"))
            ]

        total_bytes = sum(r.filesize or 0 for r in all_records)
        self._count_stat[1].setText(str(len(all_records)))
        self._size_stat[1].setText(format_bytes(total_bytes) if total_bytes else "0 B")

        try:
            target = Path(self._settings.download_dir)
            probe = target if target.exists() else Path.home()
            free = shutil.disk_usage(probe).free
            self._disk_stat[1].setText(format_bytes(free))
        except OSError:
            self._disk_stat[1].setText("--")

        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not filtered:
            self._list_layout.addWidget(self._build_empty_state(bool(query)))
            self._list_layout.addStretch(1)
            return

        for rec in filtered:
            self._list_layout.addWidget(self._build_record_card(rec))
        self._list_layout.addStretch(1)

    def _build_empty_state(self, searching: bool) -> QFrame:
        card = QFrame()
        card.setObjectName("GlassCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(32, 48, 32, 48)
        lay.setSpacing(8)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        icon = QLabel("🗂")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet("font-size: 30px;")
        title = QLabel("No matching downloads" if searching else "No Download History Yet")
        title.setObjectName("SectionTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc = QLabel(
            "Try a different search keyword."
            if searching
            else "Completed downloads will automatically appear here for quick access."
        )
        desc.setObjectName("MutedText")
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(icon)
        lay.addWidget(title)
        lay.addWidget(desc)
        return card

    def _build_record_card(self, rec: HistoryRecord) -> QFrame:
        card = QFrame()
        card.setObjectName("GlassCard")
        row = QHBoxLayout(card)
        row.setContentsMargins(16, 12, 16, 12)
        row.setSpacing(14)

        thumb = RoundedThumbnailLabel(164, 92, radius=10)
        thumb.set_badges(rec.quality or "Media", "")
        thumb.set_thumbnail_url(rec.thumbnail)
        row.addWidget(thumb)

        info_col = QVBoxLayout()
        info_col.setSpacing(5)
        title_lbl = QLabel(rec.title)
        title_lbl.setStyleSheet("font-size: 14px; font-weight: 600;")
        info_col.addWidget(title_lbl)

        meta_row = QHBoxLayout()
        meta_row.setSpacing(8)
        if rec.quality:
            q_pill = QLabel(rec.quality)
            q_pill.setObjectName("BadgeChip")
            meta_row.addWidget(q_pill)
        if rec.filesize:
            s_pill = QLabel(format_bytes(rec.filesize))
            s_pill.setObjectName("BadgeChip")
            meta_row.addWidget(s_pill)
        date_lbl = QLabel(rec.downloaded_at[:10])
        date_lbl.setObjectName("CaptionText")
        meta_row.addWidget(date_lbl)
        meta_row.addStretch(1)
        info_col.addLayout(meta_row)

        path_lbl = QLabel(rec.file_path)
        path_lbl.setObjectName("CaptionText")
        info_col.addWidget(path_lbl)
        row.addLayout(info_col, 1)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        open_btn = QPushButton("Open File")
        open_btn.setObjectName("GradientButton")
        open_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        open_btn.clicked.connect(lambda _c=False, p=rec.file_path: self._open_file(p))

        folder_btn = QPushButton("Folder")
        folder_btn.setObjectName("SecondaryPillButton")
        folder_btn.setIcon(FluentIcon.FOLDER.icon())
        folder_btn.setToolTip("Open containing folder")
        folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        folder_btn.clicked.connect(lambda _c=False, p=rec.file_path: self._open_folder(p))

        redl_btn = QPushButton("Re-download")
        redl_btn.setObjectName("SecondaryPillButton")
        redl_btn.setIcon(FluentIcon.SYNC.icon())
        redl_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        redl_btn.clicked.connect(lambda _c=False, u=rec.url: self.redownload_requested.emit(u))

        del_btn = QPushButton("Delete")
        del_btn.setObjectName("SecondaryPillButton")
        del_btn.setIcon(FluentIcon.DELETE.icon())
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.clicked.connect(lambda _c=False, rid=rec.id: self._delete_record(rid))

        actions.addWidget(open_btn)
        actions.addWidget(folder_btn)
        actions.addWidget(redl_btn)
        actions.addWidget(del_btn)
        row.addLayout(actions)
        return card

    def _open_file(self, path_str: str) -> None:
        path = Path(path_str)
        if not path.exists():
            show_warning_toast(self.window(), "File Missing", f"Could not find:\n{path_str}")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _open_folder(self, path_str: str) -> None:
        path = Path(path_str)
        folder = path.parent if path.parent.exists() else Path.home()
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))

    def _delete_record(self, record_id: Optional[int]) -> None:
        if record_id is not None:
            self._store.delete(record_id)
            self.refresh()

    def _confirm_clear_all(self) -> None:
        records = self._store.list_all()
        if not records:
            return
        dlg = MessageBox(
            "Clear Download History",
            "Remove all entries from ClipDock history? Files on disk will not be deleted.",
            self.window(),
        )
        if dlg.exec():
            for rec in records:
                if rec.id is not None:
                    self._store.delete(rec.id)
            self.refresh()
            show_info_toast(self.window(), "History Cleared", "All history records removed.")
