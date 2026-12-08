"""Video preview, playlist checklist, and batch URL cards matching ClipDock mockups."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThreadPool, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)
from qfluentwidgets import CheckBox, ComboBox, FluentIcon, LineEdit

from app.core.models import DownloadOptions, PlaylistEntry, VideoInfo
from app.ui.theme import format_bytes, format_duration
from app.ui.workers import ThumbnailWorker


class RoundedThumbnailLabel(QWidget):
    """16:9 rounded-corner thumbnail widget with optional top-left and bottom-right pills."""

    def __init__(
        self,
        width: int = 310,
        height: int = 174,
        radius: int = 12,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setFixedSize(width, height)
        self._radius = radius
        self._pixmap: Optional[QPixmap] = None
        self._top_badge = ""
        self._bottom_badge = ""
        self._current_url = ""

    def set_badges(self, top_left: str = "", bottom_right: str = "") -> None:
        """Set overlay badges on the thumbnail."""
        self._top_badge = top_left
        self._bottom_badge = bottom_right
        self.update()

    def set_thumbnail_url(self, url: Optional[str]) -> None:
        """Load a remote thumbnail asynchronously via QThreadPool."""
        self._pixmap = None
        self._current_url = url or ""
        self.update()
        if not url:
            return
        worker = ThumbnailWorker(url)
        worker.signals.loaded.connect(self._on_loaded)
        QThreadPool.globalInstance().start(worker)

    def _on_loaded(self, url: str, data: bytes) -> None:
        if url != self._current_url:
            return
        pix = QPixmap()
        if pix.loadFromData(data):
            self._pixmap = pix
            self.update()

    def paintEvent(self, event: object) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect = self.rect()
        path = QPainterPath()
        path.addRoundedRect(rect.toRectF(), self._radius, self._radius)
        painter.setClipPath(path)

        if self._pixmap and not self._pixmap.isNull():
            scaled = self._pixmap.scaled(
                rect.size(),
                Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                Qt.TransformationMode.SmoothTransformation,
            )
            x_off = (scaled.width() - rect.width()) // 2
            y_off = (scaled.height() - rect.height()) // 2
            painter.drawPixmap(0, 0, scaled, x_off, y_off, rect.width(), rect.height())
        else:
            grad = QLinearGradient(0, 0, rect.width(), rect.height())
            grad.setColorAt(0.0, QColor("#1E293B"))
            grad.setColorAt(1.0, QColor("#0F172A"))
            painter.fillRect(rect, grad)
            painter.setPen(QColor("#94A3B8"))
            painter.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "ClipDock Media")

        # Subtle bottom vignette for legibility
        vignette = QLinearGradient(0, rect.height() * 0.55, 0, rect.height())
        vignette.setColorAt(0.0, QColor(0, 0, 0, 0))
        vignette.setColorAt(1.0, QColor(6, 14, 32, 175))
        painter.fillRect(rect, vignette)

        badge_font = QFont("Segoe UI", 8, QFont.Weight.DemiBold)
        painter.setFont(badge_font)
        fm = painter.fontMetrics()

        if self._top_badge:
            tw = fm.horizontalAdvance(self._top_badge) + 14
            th = 20
            painter.setBrush(QColor(11, 19, 38, 210))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(8, 8, tw, th, 6, 6)
            painter.setPen(QColor("#D0BCFF"))
            painter.drawText(8, 8, tw, th, Qt.AlignmentFlag.AlignCenter, self._top_badge)

        if self._bottom_badge:
            bw = fm.horizontalAdvance(self._bottom_badge) + 14
            bh = 20
            bx = rect.width() - bw - 8
            by = rect.height() - bh - 8
            painter.setBrush(QColor(11, 19, 38, 215))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(bx, by, bw, bh, 6, 6)
            painter.setPen(QColor("#F8FAFC"))
            painter.drawText(bx, by, bw, bh, Qt.AlignmentFlag.AlignCenter, self._bottom_badge)


def _make_meta_well(label: str, value: str) -> QFrame:
    """Create a compact metadata box matching the mockup's Codec/Resolution/Size grid."""
    box = QFrame()
    box.setObjectName("InnerWell")
    lay = QVBoxLayout(box)
    lay.setContentsMargins(12, 8, 12, 8)
    lay.setSpacing(2)
    lbl = QLabel(label.upper())
    lbl.setObjectName("CaptionText")
    val = QLabel(value)
    val.setStyleSheet("font-size: 12px; font-weight: 600;")
    lay.addWidget(lbl)
    lay.addWidget(val)
    return box


class VideoPreviewCard(QFrame):
    """Single-video preview and download configuration card."""

    download_requested = Signal(object, object)  # VideoInfo, DownloadOptions

    def __init__(
        self,
        default_dir: str,
        default_quality: str = "best",
        embed_thumb: bool = False,
        embed_subs: bool = False,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("GlassCard")
        self._info: Optional[VideoInfo] = None
        self._default_dir = default_dir
        self._default_quality = default_quality

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(18)

        # Top row: Thumbnail + Info
        top_row = QHBoxLayout()
        top_row.setSpacing(20)

        self._thumb = RoundedThumbnailLabel(320, 180, radius=12)
        top_row.addWidget(self._thumb, 0, Qt.AlignmentFlag.AlignTop)

        info_col = QVBoxLayout()
        info_col.setSpacing(8)

        self._status_lbl = QLabel("● Stream Analysis Complete")
        self._status_lbl.setObjectName("StatusSuccessPill")
        self._status_lbl.setSizePolicy(
            self._status_lbl.sizePolicy().horizontalPolicy(),
            self._status_lbl.sizePolicy().verticalPolicy(),
        )
        status_wrap = QHBoxLayout()
        status_wrap.addWidget(self._status_lbl)
        status_wrap.addStretch(1)
        info_col.addLayout(status_wrap)

        self._title_lbl = QLabel("Video Title")
        self._title_lbl.setObjectName("SectionTitle")
        self._title_lbl.setWordWrap(True)
        self._title_lbl.setStyleSheet("font-size: 18px; font-weight: 700;")
        info_col.addWidget(self._title_lbl)

        self._uploader_lbl = QLabel("Uploader")
        self._uploader_lbl.setObjectName("MutedText")
        info_col.addWidget(self._uploader_lbl)

        self._meta_row = QHBoxLayout()
        self._meta_row.setSpacing(10)
        info_col.addLayout(self._meta_row)
        info_col.addStretch(1)

        top_row.addLayout(info_col, 1)
        root.addLayout(top_row)

        # Controls row: Quality + Output folder
        controls_row = QHBoxLayout()
        controls_row.setSpacing(14)

        qual_col = QVBoxLayout()
        qual_col.setSpacing(6)
        qual_lbl = QLabel("Quality / Format")
        qual_lbl.setObjectName("MutedText")
        self._quality_combo = ComboBox()
        self._quality_combo.setMinimumWidth(220)
        qual_col.addWidget(qual_lbl)
        qual_col.addWidget(self._quality_combo)
        controls_row.addLayout(qual_col, 1)

        dir_col = QVBoxLayout()
        dir_col.setSpacing(6)
        dir_lbl = QLabel("Save to")
        dir_lbl.setObjectName("MutedText")
        dir_input_row = QHBoxLayout()
        dir_input_row.setSpacing(8)
        self._dir_edit = LineEdit()
        self._dir_edit.setText(default_dir)
        self._browse_btn = QPushButton("Browse...")
        self._browse_btn.setObjectName("SecondaryPillButton")
        self._browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._browse_btn.clicked.connect(self._browse_folder)
        dir_input_row.addWidget(self._dir_edit, 1)
        dir_input_row.addWidget(self._browse_btn)
        dir_col.addWidget(dir_lbl)
        dir_col.addLayout(dir_input_row)
        controls_row.addLayout(dir_col, 2)

        root.addLayout(controls_row)

        # Extras + CTA row
        extras_row = QHBoxLayout()
        extras_row.setSpacing(18)
        self._embed_thumb_cb = CheckBox("Embed Thumbnail")
        self._embed_thumb_cb.setChecked(embed_thumb)
        self._embed_subs_cb = CheckBox("Embed Subtitles")
        self._embed_subs_cb.setChecked(embed_subs)
        extras_row.addWidget(self._embed_thumb_cb)
        extras_row.addWidget(self._embed_subs_cb)
        extras_row.addStretch(1)
        root.addLayout(extras_row)

        self._download_btn = QPushButton("  Download Video")
        self._download_btn.setObjectName("GradientButton")
        self._download_btn.setIcon(FluentIcon.DOWNLOAD.icon())
        self._download_btn.setFixedHeight(44)
        self._download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._download_btn.clicked.connect(self._emit_download)
        root.addWidget(self._download_btn)

    def set_video_info(
        self,
        info: VideoInfo,
        default_dir: str,
        default_quality: str,
        embed_thumb: bool,
        embed_subs: bool,
    ) -> None:
        """Populate card widgets from a fetched VideoInfo."""
        self._info = info
        self._dir_edit.setText(default_dir)
        self._embed_thumb_cb.setChecked(embed_thumb)
        self._embed_subs_cb.setChecked(embed_subs)

        max_h = max((f.height or 0 for f in info.formats if f.has_video), default=0)
        res_badge = "4K" if max_h >= 2160 else (f"{max_h}p" if max_h else info.extractor)
        self._thumb.set_badges(res_badge, format_duration(info.duration))
        self._thumb.set_thumbnail_url(info.thumbnail)

        self._status_lbl.setText(
            f"● Stream Analysis Complete • {len(info.formats)} Formats Available"
        )
        self._title_lbl.setText(info.title)
        self._uploader_lbl.setText(
            f"{info.uploader or 'Unknown Creator'}  •  {info.extractor or 'Supported Site'}"
        )

        while self._meta_row.count():
            item = self._meta_row.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        best_size = max((f.filesize or 0 for f in info.formats), default=0)
        subs_text = f"{len(info.subtitles)} langs" if info.subtitles else "None"
        self._meta_row.addWidget(_make_meta_well("Platform", info.extractor or "Web"))
        self._meta_row.addWidget(
            _make_meta_well("Max Res", f"{max_h}p" if max_h else "Auto")
        )
        self._meta_row.addWidget(
            _make_meta_well("Est. Size", format_bytes(best_size) if best_size else "Auto")
        )
        self._meta_row.addWidget(_make_meta_well("Subtitles", subs_text))

        self._quality_combo.clear()
        qualities = info.available_qualities or ["Best", "1080p", "720p", "MP3 (320 kbps)"]
        self._quality_combo.addItems(qualities)

        # Match preferred default quality if available
        target_norm = default_quality.lower()
        idx_to_select = 0
        for idx, q in enumerate(qualities):
            if target_norm in q.lower():
                idx_to_select = idx
                break
        self._quality_combo.setCurrentIndex(idx_to_select)

    def _browse_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Select Download Folder", self._dir_edit.text() or self._default_dir
        )
        if chosen:
            self._dir_edit.setText(chosen)

    def _emit_download(self) -> None:
        if not self._info:
            return
        opts = DownloadOptions(
            output_dir=Path(self._dir_edit.text().strip() or self._default_dir),
            quality=self._quality_combo.currentText() or "Best",
            embed_thumbnail=self._embed_thumb_cb.isChecked(),
            embed_subtitles=self._embed_subs_cb.isChecked(),
        )
        self.download_requested.emit(self._info, opts)


class PlaylistPreviewCard(QFrame):
    """Playlist summary and selectable video checklist matching the Playlist mockup."""

    download_selected_requested = Signal(object, list, object)  # VideoInfo, list[PlaylistEntry], DownloadOptions

    def __init__(self, default_dir: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("GlassCard")
        self._info: Optional[VideoInfo] = None
        self._default_dir = default_dir
        self._entry_checkboxes: list[tuple[PlaylistEntry, CheckBox]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        # Playlist header
        hdr_row = QHBoxLayout()
        hdr_row.setSpacing(18)
        self._thumb = RoundedThumbnailLabel(240, 136, radius=12)
        hdr_row.addWidget(self._thumb, 0, Qt.AlignmentFlag.AlignTop)

        hdr_info = QVBoxLayout()
        hdr_info.setSpacing(8)
        self._title_lbl = QLabel("Playlist Title")
        self._title_lbl.setObjectName("SectionTitle")
        self._title_lbl.setStyleSheet("font-size: 18px; font-weight: 700;")
        self._title_lbl.setWordWrap(True)
        self._meta_lbl = QLabel("")
        self._meta_lbl.setObjectName("MutedText")
        hdr_info.addWidget(self._title_lbl)
        hdr_info.addWidget(self._meta_lbl)

        opts_row = QHBoxLayout()
        opts_row.setSpacing(10)
        self._quality_combo = ComboBox()
        self._quality_combo.addItems(
            ["Best", "4K (2160p)", "1440p", "1080p", "720p", "480p", "360p", "MP3 (320 kbps)", "MP3 (192 kbps)"]
        )
        self._dir_edit = LineEdit()
        self._dir_edit.setText(default_dir)
        browse_btn = QPushButton("Browse")
        browse_btn.setObjectName("SecondaryPillButton")
        browse_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        browse_btn.clicked.connect(self._browse_folder)
        opts_row.addWidget(self._quality_combo, 1)
        opts_row.addWidget(self._dir_edit, 2)
        opts_row.addWidget(browse_btn)
        hdr_info.addLayout(opts_row)

        checks_row = QHBoxLayout()
        checks_row.setSpacing(16)
        self._embed_thumb_cb = CheckBox("Embed Thumbnail")
        self._embed_subs_cb = CheckBox("Embed Subtitles")
        checks_row.addWidget(self._embed_thumb_cb)
        checks_row.addWidget(self._embed_subs_cb)
        checks_row.addStretch(1)
        hdr_info.addLayout(checks_row)

        hdr_row.addLayout(hdr_info, 1)
        root.addLayout(hdr_row)

        # Selection toolbar
        sel_bar = QHBoxLayout()
        self._select_all_cb = CheckBox("Select All")
        self._select_all_cb.setChecked(True)
        self._select_all_cb.stateChanged.connect(self._on_select_all_toggled)
        self._count_lbl = QLabel("0 of 0 chosen")
        self._count_lbl.setObjectName("MutedText")
        deselect_btn = QPushButton("Deselect All")
        deselect_btn.setObjectName("SecondaryPillButton")
        deselect_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        deselect_btn.clicked.connect(lambda: self._set_all_selected(False))
        sel_bar.addWidget(self._select_all_cb)
        sel_bar.addWidget(self._count_lbl)
        sel_bar.addStretch(1)
        sel_bar.addWidget(deselect_btn)
        root.addLayout(sel_bar)

        # Checklist area
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setMaximumHeight(320)
        self._list_host = QWidget()
        self._list_host.setObjectName("ScrollViewport")
        self._list_layout = QVBoxLayout(self._list_host)
        self._list_layout.setContentsMargins(0, 0, 4, 0)
        self._list_layout.setSpacing(8)
        self._scroll.setWidget(self._list_host)
        root.addWidget(self._scroll)

        # Sticky bottom CTA bar
        bottom_row = QHBoxLayout()
        self._selected_summary = QLabel("0 videos selected")
        self._selected_summary.setStyleSheet("font-weight: 600; font-size: 13px;")
        self._download_btn = QPushButton("  Download Selected (0)")
        self._download_btn.setObjectName("GradientButton")
        self._download_btn.setIcon(FluentIcon.DOWNLOAD.icon())
        self._download_btn.setFixedHeight(42)
        self._download_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._download_btn.clicked.connect(self._emit_download)
        bottom_row.addWidget(self._selected_summary)
        bottom_row.addStretch(1)
        bottom_row.addWidget(self._download_btn)
        root.addLayout(bottom_row)

    def set_playlist_info(
        self,
        info: VideoInfo,
        default_dir: str,
        default_quality: str,
        embed_thumb: bool,
        embed_subs: bool,
    ) -> None:
        """Populate checklist rows for a fetched playlist."""
        self._info = info
        self._dir_edit.setText(default_dir)
        self._embed_thumb_cb.setChecked(embed_thumb)
        self._embed_subs_cb.setChecked(embed_subs)

        self._title_lbl.setText(info.playlist_title or info.title)
        self._meta_lbl.setText(
            f"{info.uploader or 'Playlist'} • {info.playlist_count} videos • {info.extractor}"
        )
        first_thumb = info.thumbnail or (info.entries[0].thumbnail if info.entries else None)
        self._thumb.set_badges(f"PLAYLIST • {info.playlist_count}", "")
        self._thumb.set_thumbnail_url(first_thumb)

        for idx in range(self._quality_combo.count()):
            if default_quality.lower() in self._quality_combo.itemText(idx).lower():
                self._quality_combo.setCurrentIndex(idx)
                break

        self._entry_checkboxes.clear()
        while self._list_layout.count():
            item = self._list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for entry in info.entries:
            row = QFrame()
            row.setObjectName("InnerWell")
            rlay = QHBoxLayout(row)
            rlay.setContentsMargins(12, 8, 12, 8)
            rlay.setSpacing(12)

            cb = CheckBox("")
            cb.setChecked(True)
            cb.stateChanged.connect(self._refresh_counts)

            idx_lbl = QLabel(f"{entry.index:02d}")
            idx_lbl.setObjectName("BadgeChip")
            idx_lbl.setFixedWidth(34)
            idx_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

            title_lbl = QLabel(entry.title)
            title_lbl.setStyleSheet("font-size: 13px; font-weight: 600;")
            title_lbl.setWordWrap(False)

            dur_lbl = QLabel(format_duration(entry.duration))
            dur_lbl.setObjectName("CaptionText")

            rlay.addWidget(cb)
            rlay.addWidget(idx_lbl)
            rlay.addWidget(title_lbl, 1)
            rlay.addWidget(dur_lbl)
            self._list_layout.addWidget(row)
            self._entry_checkboxes.append((entry, cb))

        self._list_layout.addStretch(1)
        self._select_all_cb.blockSignals(True)
        self._select_all_cb.setChecked(True)
        self._select_all_cb.blockSignals(False)
        self._refresh_counts()

    def _on_select_all_toggled(self, state: int) -> None:
        self._set_all_selected(state == Qt.CheckState.Checked.value)

    def _set_all_selected(self, checked: bool) -> None:
        for _entry, cb in self._entry_checkboxes:
            cb.blockSignals(True)
            cb.setChecked(checked)
            cb.blockSignals(False)
        self._select_all_cb.blockSignals(True)
        self._select_all_cb.setChecked(checked)
        self._select_all_cb.blockSignals(False)
        self._refresh_counts()

    def _refresh_counts(self) -> None:
        total = len(self._entry_checkboxes)
        chosen = sum(1 for _e, cb in self._entry_checkboxes if cb.isChecked())
        self._count_lbl.setText(f"{chosen} of {total} chosen")
        self._selected_summary.setText(f"{chosen} of {total} videos selected")
        self._download_btn.setText(f"  Download Selected ({chosen})")
        self._download_btn.setEnabled(chosen > 0)

    def _browse_folder(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Select Download Folder", self._dir_edit.text() or self._default_dir
        )
        if chosen:
            self._dir_edit.setText(chosen)

    def _emit_download(self) -> None:
        if not self._info:
            return
        selected = [entry for entry, cb in self._entry_checkboxes if cb.isChecked()]
        if not selected:
            return
        opts = DownloadOptions(
            output_dir=Path(self._dir_edit.text().strip() or self._default_dir),
            quality=self._quality_combo.currentText() or "Best",
            embed_thumbnail=self._embed_thumb_cb.isChecked(),
            embed_subtitles=self._embed_subs_cb.isChecked(),
        )
        self.download_selected_requested.emit(self._info, selected, opts)
