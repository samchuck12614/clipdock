"""Left navigation sidebar matching the ClipDock Stitch design."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from qfluentwidgets import FluentIcon, SwitchButton

from app import __author__, __version__
from app.ui.theme import resource_path


class SidebarWidget(QWidget):
    """Sidebar with ClipDock SVG logo, gradient active nav pills, Queue badge, and theme toggle."""

    page_selected = Signal(str)
    theme_toggled = Signal(bool)  # True = dark

    def __init__(self, is_dark: bool = True, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SidebarPanel")
        self.setFixedWidth(228)

        self._nav_buttons: dict[str, QPushButton] = {}
        self._queue_badge: QLabel

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 18, 16, 16)
        root.setSpacing(18)

        # Brand Header
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        svg_path = resource_path("assets/clipdock-icon.svg")
        if svg_path.is_file():
            logo = QSvgWidget(str(svg_path))
            logo.setFixedSize(34, 34)
            brand_row.addWidget(logo)

        title_lbl = QLabel("ClipDock")
        title_lbl.setObjectName("BrandTitle")
        brand_row.addWidget(title_lbl)

        pro_chip = QLabel("PRO")
        pro_chip.setObjectName("BadgeChip")
        brand_row.addWidget(pro_chip)
        brand_row.addStretch(1)
        root.addLayout(brand_row)

        # Navigation items
        nav_layout = QVBoxLayout()
        nav_layout.setSpacing(6)

        items = [
            ("download", "Download", FluentIcon.DOWNLOAD.icon()),
            ("queue", "Queue", FluentIcon.HISTORY.icon()),
            ("history", "History", FluentIcon.FOLDER.icon()),
            ("settings", "Settings", FluentIcon.SETTING.icon()),
        ]
        for key, label, icon in items:
            if key == "queue":
                row_wrap = QWidget()
                row_layout = QHBoxLayout(row_wrap)
                row_layout.setContentsMargins(0, 0, 0, 0)
                row_layout.setSpacing(0)

                btn = self._create_nav_btn(key, f"  {label}", icon)
                self._queue_badge = QLabel("0")
                self._queue_badge.setObjectName("BadgeChip")
                self._queue_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
                self._queue_badge.setVisible(False)
                self._queue_badge.setFixedHeight(20)
                self._queue_badge.setMinimumWidth(24)

                # Overlay badge cleanly inside button's layout
                btn_inner = QHBoxLayout(btn)
                btn_inner.setContentsMargins(0, 0, 12, 0)
                btn_inner.addStretch(1)
                btn_inner.addWidget(self._queue_badge)

                nav_layout.addWidget(btn)
            else:
                btn = self._create_nav_btn(key, f"  {label}", icon)
                nav_layout.addWidget(btn)

        root.addLayout(nav_layout)
        root.addStretch(1)

        # Bottom Theme Toggle & Footer
        theme_row = QHBoxLayout()
        theme_row.setContentsMargins(6, 4, 6, 4)
        self._theme_label = QLabel("Dark Mode" if is_dark else "Light Mode")
        self._theme_label.setObjectName("MutedText")
        self._theme_switch = SwitchButton()
        self._theme_switch.setOnText("")
        self._theme_switch.setOffText("")
        self._theme_switch.setChecked(is_dark)
        self._theme_switch.checkedChanged.connect(self._on_switch_changed)

        theme_row.addWidget(self._theme_label)
        theme_row.addStretch(1)
        theme_row.addWidget(self._theme_switch)
        root.addLayout(theme_row)

        footer_row = QHBoxLayout()
        footer_row.setContentsMargins(6, 0, 6, 0)
        ver_lbl = QLabel(f"v{__version__}")
        ver_lbl.setObjectName("CaptionText")
        author_lbl = QLabel(f"by {__author__}")
        author_lbl.setObjectName("CaptionText")
        footer_row.addWidget(ver_lbl)
        footer_row.addStretch(1)
        footer_row.addWidget(author_lbl)
        root.addLayout(footer_row)

        self.set_active("download")

    def _create_nav_btn(self, key: str, text: str, icon: QIcon) -> QPushButton:
        btn = QPushButton(text)
        btn.setObjectName("NavButton")
        btn.setIcon(icon)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setFixedHeight(42)
        btn.clicked.connect(lambda: self.page_selected.emit(key))
        self._nav_buttons[key] = btn
        return btn

    def set_active(self, key: str) -> None:
        """Highlight the selected navigation pill with the ClipDock gradient."""
        for k, btn in self._nav_buttons.items():
            btn.setProperty("active", k == key)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def set_queue_count(self, active_count: int) -> None:
        """Update the Queue badge pill visibility and count."""
        self._queue_badge.setText(str(active_count))
        self._queue_badge.setVisible(active_count > 0)

    def set_dark_mode_state(self, is_dark: bool) -> None:
        """Sync the sidebar Dark Mode switch without re-emitting a signal."""
        self._theme_switch.blockSignals(True)
        self._theme_switch.setChecked(is_dark)
        self._theme_switch.blockSignals(False)
        self._theme_label.setText("Dark Mode" if is_dark else "Light Mode")

    def _on_switch_changed(self, checked: bool) -> None:
        self._theme_label.setText("Dark Mode" if checked else "Light Mode")
        self.theme_toggled.emit(checked)
