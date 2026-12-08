"""Settings & About page matching the ClipDock Settings Stitch mockup."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from PySide6.QtCore import Qt, QThreadPool, Signal
from PySide6.QtSvgWidgets import QSvgWidget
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
from qfluentwidgets import (
    ComboBox,
    FluentIcon,
    LineEdit,
    Slider,
    SwitchButton,
)

from app import __app_name__, __author__, __version__
from app.core.settings import AppSettings, SettingsManager
from app.core.updater import (
    UpdateResult,
    get_ffmpeg_version,
    get_installed_yt_dlp_version,
    resolve_ffmpeg_path,
)
from app.ui.theme import resource_path
from app.ui.widgets.toast import show_info_toast, show_success_toast, show_warning_toast
from app.ui.workers import EngineUpdateWorker


class SettingsPage(QWidget):
    """Application preferences, engine updates, FFmpeg status, and About/Legal info."""

    settings_saved = Signal(object)  # AppSettings
    theme_changed = Signal(str)  # "system" | "dark" | "light"
    ffmpeg_install_requested = Signal()
    engine_updated = Signal()

    def __init__(
        self,
        settings_manager: SettingsManager,
        settings: AppSettings,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._manager = settings_manager
        self._settings = settings
        self._selected_theme = settings.theme
        self._theme_cards: dict[str, QFrame] = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        viewport = QWidget()
        viewport.setObjectName("ScrollViewport")
        scroll.setWidget(viewport)

        root = QVBoxLayout(viewport)
        root.setContentsMargins(28, 22, 28, 26)
        root.setSpacing(18)

        # Header
        hdr_row = QHBoxLayout()
        hdr_left = QVBoxLayout()
        hdr_left.setSpacing(4)
        title = QLabel("Settings")
        title.setObjectName("PageTitle")
        sub = QLabel("Configure downloads, appearance, cookies, auto-updates, and engine status.")
        sub.setObjectName("MutedText")
        hdr_left.addWidget(title)
        hdr_left.addWidget(sub)
        hdr_row.addLayout(hdr_left, 1)

        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.setObjectName("SecondaryPillButton")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(self._reset_defaults)

        save_btn = QPushButton("Save Changes")
        save_btn.setObjectName("GradientButton")
        save_btn.setIcon(FluentIcon.SAVE.icon())
        save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        save_btn.clicked.connect(self._save)

        hdr_row.addWidget(reset_btn)
        hdr_row.addWidget(save_btn)
        root.addLayout(hdr_row)

        # 1. General Card
        gen_card = self._make_section_card("General", "Default folder, preferred quality, and filename template.")
        gen_lay = gen_card.layout()

        path_lbl = QLabel("Default Storage Path")
        path_lbl.setObjectName("MutedText")
        path_row = QHBoxLayout()
        self._dir_edit = LineEdit()
        browse_btn = QPushButton("Browse")
        browse_btn.setObjectName("SecondaryPillButton")
        browse_btn.clicked.connect(self._browse_dir)
        path_row.addWidget(self._dir_edit, 1)
        path_row.addWidget(browse_btn)
        gen_lay.addWidget(path_lbl)
        gen_lay.addLayout(path_row)

        split_row = QHBoxLayout()
        split_row.setSpacing(14)

        qual_col = QVBoxLayout()
        qual_lbl = QLabel("Default Quality")
        qual_lbl.setObjectName("MutedText")
        self._quality_combo = ComboBox()
        self._quality_combo.addItems(
            ["Best", "4K (2160p)", "1440p", "1080p", "720p", "480p", "360p", "MP3 (320 kbps)", "MP3 (192 kbps)"]
        )
        qual_col.addWidget(qual_lbl)
        qual_col.addWidget(self._quality_combo)

        tmpl_col = QVBoxLayout()
        tmpl_lbl = QLabel("Filename Template")
        tmpl_lbl.setObjectName("MutedText")
        self._tmpl_edit = LineEdit()
        tmpl_col.addWidget(tmpl_lbl)
        tmpl_col.addWidget(self._tmpl_edit)

        split_row.addLayout(qual_col, 1)
        split_row.addLayout(tmpl_col, 1)
        gen_lay.addLayout(split_row)

        toggles_row = QHBoxLayout()
        toggles_row.setSpacing(24)
        self._clipboard_sw = self._make_toggle_row("Clipboard Auto-Detect", toggles_row)
        self._thumb_sw = self._make_toggle_row("Embed Thumbnail", toggles_row)
        self._subs_sw = self._make_toggle_row("Embed Subtitles", toggles_row)
        toggles_row.addStretch(1)
        gen_lay.addLayout(toggles_row)
        root.addWidget(gen_card)

        # 2. Appearance Card
        app_card = self._make_section_card("Appearance", "Choose light, dark, or match your Windows theme.")
        app_lay = app_card.layout()
        theme_row = QHBoxLayout()
        theme_row.setSpacing(12)
        for mode, title_txt, desc_txt in (
            ("system", "System Default", "Follow Windows theme"),
            ("dark", "Dark Mode", "High-focus obsidian"),
            ("light", "Light Mode", "Clean daylight surface"),
        ):
            card = QFrame()
            card.setObjectName("ThemeCard")
            card.setCursor(Qt.CursorShape.PointingHandCursor)
            clay = QVBoxLayout(card)
            clay.setContentsMargins(14, 12, 14, 12)
            clay.setSpacing(2)
            t = QLabel(title_txt)
            t.setStyleSheet("font-weight: 600; font-size: 13px;")
            d = QLabel(desc_txt)
            d.setObjectName("CaptionText")
            clay.addWidget(t)
            clay.addWidget(d)
            card.mousePressEvent = lambda _e, m=mode: self._select_theme(m)  # type: ignore[method-assign]
            self._theme_cards[mode] = card
            theme_row.addWidget(card, 1)
        app_lay.addLayout(theme_row)
        root.addWidget(app_card)

        # 3. Downloads & Network Card
        net_card = self._make_section_card("Downloads & Network", "Concurrent queue limit and browser cookie authentication.")
        net_lay = net_card.layout()

        conc_hdr = QHBoxLayout()
        conc_lbl = QLabel("Concurrent Active Downloads")
        conc_lbl.setObjectName("MutedText")
        self._conc_val_lbl = QLabel("2 Active Downloads")
        self._conc_val_lbl.setObjectName("BadgeChip")
        conc_hdr.addWidget(conc_lbl)
        conc_hdr.addStretch(1)
        conc_hdr.addWidget(self._conc_val_lbl)
        net_lay.addLayout(conc_hdr)

        self._conc_slider = Slider(Qt.Orientation.Horizontal)
        self._conc_slider.setRange(1, 5)
        self._conc_slider.valueChanged.connect(
            lambda v: self._conc_val_lbl.setText(f"{v} Active Download{'s' if v > 1 else ''}")
        )
        net_lay.addWidget(self._conc_slider)

        cook_lbl = QLabel("Import Cookies from Browser (for login-required or age-restricted videos)")
        cook_lbl.setObjectName("MutedText")
        self._cookies_combo = ComboBox()
        self._cookies_combo.addItems(["None", "chrome", "edge", "firefox", "brave", "opera"])
        net_lay.addWidget(cook_lbl)
        net_lay.addWidget(self._cookies_combo)
        root.addWidget(net_card)

        # 4. Extraction Engine & Updates Card
        eng_card = self._make_section_card("Extraction Engine & Updates", "yt-dlp runs from %APPDATA%/ClipDock/engine and updates automatically.")
        eng_lay = eng_card.layout()

        yt_row = QHBoxLayout()
        self._yt_ver_lbl = QLabel("")
        self._yt_ver_lbl.setStyleSheet("font-weight: 600; font-size: 13px;")
        self._check_upd_btn = QPushButton("Check for Updates Now")
        self._check_upd_btn.setObjectName("SecondaryPillButton")
        self._check_upd_btn.setIcon(FluentIcon.SYNC.icon())
        self._check_upd_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._check_upd_btn.clicked.connect(self._check_updates_now)
        yt_row.addWidget(self._yt_ver_lbl, 1)
        yt_row.addWidget(self._check_upd_btn)
        eng_lay.addLayout(yt_row)

        ff_row = QHBoxLayout()
        self._ff_ver_lbl = QLabel("")
        self._ff_ver_lbl.setObjectName("MutedText")
        self._ff_btn = QPushButton("Install / Verify FFmpeg")
        self._ff_btn.setObjectName("SecondaryPillButton")
        self._ff_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self._ff_btn.clicked.connect(self.ffmpeg_install_requested.emit)
        ff_row.addWidget(self._ff_ver_lbl, 1)
        ff_row.addWidget(self._ff_btn)
        eng_lay.addLayout(ff_row)

        auto_row = QHBoxLayout()
        auto_lbl = QLabel("Auto-update yt-dlp on startup")
        auto_lbl.setStyleSheet("font-weight: 500;")
        self._auto_update_sw = SwitchButton()
        self._auto_update_sw.setOnText("On")
        self._auto_update_sw.setOffText("Off")
        auto_row.addWidget(auto_lbl)
        auto_row.addStretch(1)
        auto_row.addWidget(self._auto_update_sw)
        eng_lay.addLayout(auto_row)
        root.addWidget(eng_card)

        # 5. About & Legal Card
        about_card = QFrame()
        about_card.setObjectName("GlassCard")
        ab_lay = QVBoxLayout(about_card)
        ab_lay.setContentsMargins(20, 18, 20, 18)
        ab_lay.setSpacing(12)

        ab_hdr = QHBoxLayout()
        ab_hdr.setSpacing(12)
        svg_path = resource_path("assets/clipdock-icon.svg")
        if svg_path.is_file():
            svg = QSvgWidget(str(svg_path))
            svg.setFixedSize(40, 40)
            ab_hdr.addWidget(svg)
        ab_txt = QVBoxLayout()
        ab_txt.setSpacing(2)
        ab_title = QLabel(f"{__app_name__} v{__version__}")
        ab_title.setObjectName("SectionTitle")
        ab_by = QLabel(f"{__app_name__} by {__author__} • MIT License • UI built with PySide6-Fluent-Widgets (GPLv3)")
        ab_by.setObjectName("MutedText")
        ab_txt.addWidget(ab_title)
        ab_txt.addWidget(ab_by)
        ab_hdr.addLayout(ab_txt, 1)
        ab_lay.addLayout(ab_hdr)

        legal_box = QFrame()
        legal_box.setObjectName("LegalBox")
        lb_lay = QVBoxLayout(legal_box)
        lb_lay.setContentsMargins(14, 10, 14, 10)
        legal_lbl = QLabel(
            "Legal Disclaimer: Users must only download content they own or have explicit "
            "permission to download, and must respect each platform's Terms of Service and copyright laws."
        )
        legal_lbl.setObjectName("MutedText")
        legal_lbl.setWordWrap(True)
        lb_lay.addWidget(legal_lbl)
        ab_lay.addWidget(legal_box)
        root.addWidget(about_card)

        root.addStretch(1)
        self._load_into_widgets(settings)
        self.refresh_versions()

    @staticmethod
    def _make_section_card(title: str, subtitle: str) -> QFrame:
        card = QFrame()
        card.setObjectName("GlassCard")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        s = QLabel(subtitle)
        s.setObjectName("CaptionText")
        lay.addWidget(t)
        lay.addWidget(s)
        return card

    @staticmethod
    def _make_toggle_row(label: str, parent_layout: QHBoxLayout) -> SwitchButton:
        wrap = QHBoxLayout()
        wrap.setSpacing(8)
        lbl = QLabel(label)
        lbl.setObjectName("MutedText")
        sw = SwitchButton()
        sw.setOnText("")
        sw.setOffText("")
        wrap.addWidget(lbl)
        wrap.addWidget(sw)
        parent_layout.addLayout(wrap)
        return sw

    def _load_into_widgets(self, s: AppSettings) -> None:
        self._dir_edit.setText(s.download_dir)
        self._tmpl_edit.setText(s.filename_template)
        self._clipboard_sw.setChecked(s.clipboard_auto_detect)
        self._thumb_sw.setChecked(s.embed_thumbnail)
        self._subs_sw.setChecked(s.embed_subtitles)
        self._auto_update_sw.setChecked(s.auto_update_engine)
        self._conc_slider.setValue(s.concurrent_downloads)
        self._conc_val_lbl.setText(
            f"{s.concurrent_downloads} Active Download{'s' if s.concurrent_downloads > 1 else ''}"
        )

        idx = 0
        for i in range(self._quality_combo.count()):
            if s.default_quality.lower() in self._quality_combo.itemText(i).lower():
                idx = i
                break
        self._quality_combo.setCurrentIndex(idx)

        cookie_val = (s.cookies_from_browser or "None").lower()
        c_idx = 0
        for i in range(self._cookies_combo.count()):
            if self._cookies_combo.itemText(i).lower() == cookie_val:
                c_idx = i
                break
        self._cookies_combo.setCurrentIndex(c_idx)
        self._select_theme(s.theme, emit_signal=False)

    def refresh_versions(self) -> None:
        """Refresh displayed yt-dlp and FFmpeg version labels."""
        self._yt_ver_lbl.setText(f"yt-dlp Engine: v{get_installed_yt_dlp_version()}")
        ff_path = resolve_ffmpeg_path()
        ff_ver = get_ffmpeg_version()
        if ff_path:
            self._ff_ver_lbl.setText(f"FFmpeg: {ff_ver or 'Installed'} ({ff_path})")
        else:
            self._ff_ver_lbl.setText("FFmpeg: Not installed (required for HD merging & MP3)")

    def _select_theme(self, mode: str, emit_signal: bool = True) -> None:
        self._selected_theme = mode
        for k, card in self._theme_cards.items():
            card.setProperty("selected", k == mode)
            card.style().unpolish(card)
            card.style().polish(card)
        if emit_signal:
            self.theme_changed.emit(mode)

    def _browse_dir(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self, "Select Default Download Folder", self._dir_edit.text() or str(Path.home())
        )
        if chosen:
            self._dir_edit.setText(chosen)

    def _reset_defaults(self) -> None:
        defaults = AppSettings(disclaimer_accepted=self._settings.disclaimer_accepted)
        self._load_into_widgets(defaults)
        self.theme_changed.emit(defaults.theme)
        show_info_toast(self.window(), "Defaults Restored", "Click Save Changes to keep these defaults.")

    def _save(self) -> None:
        cookies = self._cookies_combo.currentText()
        updated = AppSettings(
            download_dir=self._dir_edit.text().strip() or self._settings.download_dir,
            default_quality=self._quality_combo.currentText() or "Best",
            theme=self._selected_theme,
            concurrent_downloads=self._conc_slider.value(),
            filename_template=self._tmpl_edit.text().strip() or "%(title)s.%(ext)s",
            auto_update_engine=self._auto_update_sw.isChecked(),
            cookies_from_browser=None if cookies == "None" else cookies,
            embed_thumbnail=self._thumb_sw.isChecked(),
            embed_subtitles=self._subs_sw.isChecked(),
            clipboard_auto_detect=self._clipboard_sw.isChecked(),
            disclaimer_accepted=self._settings.disclaimer_accepted,
        )
        self._settings = updated
        self._manager.save(updated)
        self.settings_saved.emit(updated)
        show_success_toast(self.window(), "Settings Saved", "Preferences updated.")

    def _check_updates_now(self) -> None:
        self._check_upd_btn.setEnabled(False)
        self._check_upd_btn.setText("Checking...")
        worker = EngineUpdateWorker(check_only=False, force=False)
        worker.signals.finished.connect(self._on_update_done)
        QThreadPool.globalInstance().start(worker)

    def _on_update_done(self, res: UpdateResult) -> None:
        self._check_upd_btn.setEnabled(True)
        self._check_upd_btn.setText("Check for Updates Now")
        self.refresh_versions()
        self.engine_updated.emit()

        if res.offline:
            show_warning_toast(self.window(), "Offline", "Cannot check for updates while offline.")
        elif res.updated:
            show_success_toast(self.window(), "Engine Updated", res.message)
        elif res.rolled_back:
            show_warning_toast(self.window(), "Update Rolled Back", res.message)
        elif res.error:
            show_warning_toast(self.window(), "Update Notice", res.message)
        else:
            show_info_toast(self.window(), "Up to Date", res.message)
