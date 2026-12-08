"""ClipDock theme palette, bundled fonts, formatting helpers, and Fluent QSS."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import darkdetect
from PySide6.QtGui import QColor, QFont, QFontDatabase
from PySide6.QtWidgets import QApplication
from qfluentwidgets import Theme, setTheme, setThemeColor

ACCENT_PURPLE = "#8B5CF6"
ACCENT_BLUE = "#2563EB"


def resource_path(relative_path: str) -> Path:
    """Resolve an asset path whether running from source or a PyInstaller bundle."""
    meipass = getattr(sys, "_MEIPASS", None)
    base = Path(meipass) if meipass else Path(__file__).resolve().parents[2]
    return base / relative_path


def load_bundled_fonts() -> tuple[str, str]:
    """Load bundled Poppins & Inter TTF fonts, falling back to Segoe UI."""
    fonts_dir = resource_path("assets/fonts")
    heading_family = "Segoe UI"
    body_family = "Segoe UI"

    if fonts_dir.is_dir():
        for font_file in sorted(fonts_dir.glob("*.ttf")):
            font_id = QFontDatabase.addApplicationFont(str(font_file))
            if font_id < 0:
                continue
            families = QFontDatabase.applicationFontFamilies(font_id)
            if not families:
                continue
            fam = families[0]
            if "poppins" in fam.lower():
                heading_family = fam
            elif "inter" in fam.lower():
                body_family = fam

    return heading_family, body_family


def resolve_is_dark(theme_mode: str) -> bool:
    """Return True if dark theme should be active for 'system', 'dark', or 'light'."""
    mode = (theme_mode or "system").lower()
    if mode == "dark":
        return True
    if mode == "light":
        return False
    try:
        return bool(darkdetect.isDark())
    except Exception:
        return True


def format_duration(seconds: Optional[int]) -> str:
    """Format duration in seconds as MM:SS or HH:MM:SS."""
    if seconds is None or seconds < 0:
        return "--:--"
    mins, secs = divmod(int(seconds), 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def format_bytes(num_bytes: Optional[int]) -> str:
    """Format a byte count cleanly (KB, MB, GB)."""
    if num_bytes is None or num_bytes <= 0:
        return "--"
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if value < 1024.0 or unit == "TB":
            if unit in ("B", "KB"):
                return f"{int(round(value))} {unit}"
            return f"{value:.2f} {unit}"
        value /= 1024.0
    return "--"


def format_speed(bytes_per_sec: Optional[float]) -> str:
    """Format download speed in KB/s or MB/s."""
    if bytes_per_sec is None or bytes_per_sec <= 0:
        return "--"
    mb = bytes_per_sec / (1024.0 * 1024.0)
    if mb >= 1.0:
        return f"{mb:.2f} MB/s"
    return f"{bytes_per_sec / 1024.0:.0f} KB/s"


def format_eta(seconds: Optional[int]) -> str:
    """Format ETA seconds as human-readable countdown."""
    if seconds is None or seconds < 0:
        return "--"
    if seconds < 60:
        return f"{int(seconds)}s"
    mins, secs = divmod(int(seconds), 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}h {mins}m"
    return f"{mins}m {secs:02d}s"


def build_stylesheet(is_dark: bool, heading_font: str, body_font: str) -> str:
    """Generate dark or light QSS matching the ClipDock Stitch mockups."""
    if is_dark:
        bg_window = "#0B1326"
        bg_sidebar = "#11182B"
        bg_card = "#171F33"
        bg_card_elevated = "#1E293B"
        bg_input = "#0F1629"
        bg_chip = "#222A3D"
        bg_chip_hover = "#2D3449"
        border_subtle = "rgba(148, 163, 184, 0.16)"
        border_strong = "rgba(139, 92, 246, 0.45)"
        text_primary = "#F8FAFC"
        text_secondary = "#94A3B8"
        text_muted = "#64748B"
        pill_text = "#D0BCFF"
        banner_bg = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(139,92,246,0.20), stop:1 rgba(37,99,235,0.14))"
    else:
        bg_window = "#F1F5F9"
        bg_sidebar = "#FFFFFF"
        bg_card = "#FFFFFF"
        bg_card_elevated = "#F8FAFC"
        bg_input = "#F8FAFC"
        bg_chip = "#EEF2FF"
        bg_chip_hover = "#E0E7FF"
        border_subtle = "rgba(15, 23, 42, 0.10)"
        border_strong = "rgba(139, 92, 246, 0.45)"
        text_primary = "#0F172A"
        text_secondary = "#475569"
        text_muted = "#64748B"
        pill_text = "#6D28D9"
        banner_bg = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(139,92,246,0.12), stop:1 rgba(37,99,235,0.08))"

    gradient_cta = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #8B5CF6, stop:1 #2563EB)"
    gradient_cta_hover = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #9D74F7, stop:1 #3B82F6)"
    gradient_cta_pressed = "qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #7C3AED, stop:1 #1D4ED8)"

    return f"""
    QWidget {{
        font-family: "{body_font}", "Segoe UI", sans-serif;
        color: {text_primary};
    }}
    QWidget#MainContentArea, QScrollArea, QWidget#ScrollViewport {{
        background-color: {bg_window};
        border: none;
    }}
    QWidget#SidebarPanel {{
        background-color: {bg_sidebar};
        border-right: 1px solid {border_subtle};
    }}
    QWidget#TitleBarPanel {{
        background-color: {bg_sidebar};
        border-bottom: 1px solid {border_subtle};
    }}
    QLabel#PageTitle {{
        font-family: "{heading_font}", "Segoe UI", sans-serif;
        font-size: 24px;
        font-weight: 700;
        color: {text_primary};
    }}
    QLabel#SectionTitle {{
        font-family: "{heading_font}", "Segoe UI", sans-serif;
        font-size: 16px;
        font-weight: 600;
        color: {text_primary};
    }}
    QLabel#BrandTitle {{
        font-family: "{heading_font}", "Segoe UI", sans-serif;
        font-size: 17px;
        font-weight: 700;
        color: {text_primary};
    }}
    QLabel#MutedText {{
        color: {text_secondary};
        font-size: 13px;
    }}
    QLabel#CaptionText {{
        color: {text_muted};
        font-size: 12px;
    }}
    QFrame#GlassCard, QFrame#UrlBarCard {{
        background-color: {bg_card};
        border: 1px solid {border_subtle};
        border-radius: 16px;
    }}
    QFrame#UrlBarCard:focus-within {{
        border: 1px solid {border_strong};
    }}
    QFrame#InnerWell {{
        background-color: {bg_input};
        border: 1px solid {border_subtle};
        border-radius: 12px;
    }}
    QFrame#StatCard {{
        background-color: {bg_card};
        border: 1px solid {border_subtle};
        border-radius: 14px;
    }}
    QFrame#ClipboardBanner {{
        background: {banner_bg};
        border: 1px solid {border_strong};
        border-radius: 14px;
    }}
    QFrame#LegalBox {{
        background-color: {bg_card_elevated};
        border: 1px solid {border_subtle};
        border-radius: 12px;
    }}
    QLabel#BadgeChip {{
        background-color: {bg_chip};
        color: {pill_text};
        border-radius: 8px;
        padding: 3px 8px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#PlatformChip {{
        background-color: {bg_chip};
        color: {text_primary};
        border: 1px solid {border_subtle};
        border-radius: 8px;
        padding: 4px 10px;
        font-size: 12px;
        font-weight: 500;
    }}
    QLabel#StatusSuccessPill {{
        background-color: rgba(16, 185, 129, 0.16);
        color: #10B981;
        border-radius: 8px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#StatusWarningPill {{
        background-color: rgba(245, 158, 11, 0.16);
        color: #F59E0B;
        border-radius: 8px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#StatusErrorPill {{
        background-color: rgba(239, 68, 68, 0.16);
        color: #EF4444;
        border-radius: 8px;
        padding: 3px 9px;
        font-size: 11px;
        font-weight: 600;
    }}
    QPushButton#GradientButton {{
        background: {gradient_cta};
        color: #FFFFFF;
        border: none;
        border-radius: 11px;
        padding: 9px 18px;
        font-family: "{heading_font}", "Segoe UI", sans-serif;
        font-size: 13px;
        font-weight: 600;
    }}
    QPushButton#GradientButton:hover {{
        background: {gradient_cta_hover};
    }}
    QPushButton#GradientButton:pressed {{
        background: {gradient_cta_pressed};
    }}
    QPushButton#GradientButton:disabled {{
        background: {bg_chip};
        color: {text_muted};
    }}
    QPushButton#SecondaryPillButton {{
        background-color: {bg_chip};
        color: {text_primary};
        border: 1px solid {border_subtle};
        border-radius: 10px;
        padding: 7px 14px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton#SecondaryPillButton:hover {{
        background-color: {bg_chip_hover};
    }}
    QPushButton#NavButton {{
        background-color: transparent;
        color: {text_secondary};
        border: none;
        border-radius: 12px;
        padding: 10px 14px;
        text-align: left;
        font-size: 13px;
        font-weight: 500;
    }}
    QPushButton#NavButton:hover {{
        background-color: {bg_chip};
        color: {text_primary};
    }}
    QPushButton#NavButton[active="true"] {{
        background: {gradient_cta};
        color: #FFFFFF;
        font-weight: 600;
    }}
    QLineEdit#CleanUrlInput {{
        background: transparent;
        border: none;
        color: {text_primary};
        font-size: 14px;
        padding: 6px 4px;
        selection-background-color: #8B5CF6;
    }}
    QFrame#ThemeCard {{
        background-color: {bg_input};
        border: 1px solid {border_subtle};
        border-radius: 12px;
    }}
    QFrame#ThemeCard[selected="true"] {{
        background-color: {bg_chip};
        border: 1.5px solid #8B5CF6;
    }}
    QProgressBar#ClipProgressBar {{
        background-color: {bg_input};
        border: none;
        border-radius: 4px;
        height: 8px;
        text-align: center;
    }}
    QProgressBar#ClipProgressBar::chunk {{
        background: {gradient_cta};
        border-radius: 4px;
    }}
    """


def apply_clipdock_theme(app: QApplication, theme_mode: str = "system") -> bool:
    """Apply Fluent theme, ClipDock accent color, bundled fonts, and QSS."""
    is_dark = resolve_is_dark(theme_mode)
    setTheme(Theme.DARK if is_dark else Theme.LIGHT)
    setThemeColor(QColor(ACCENT_PURPLE))

    heading_font, body_font = load_bundled_fonts()
    app.setFont(QFont(body_font, 10))
    app.setStyleSheet(build_stylesheet(is_dark, heading_font, body_font))
    return is_dark
