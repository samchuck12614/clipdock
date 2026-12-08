"""Toast notification helpers backed by Fluent Widgets InfoBar."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget
from qfluentwidgets import InfoBar, InfoBarPosition


def show_success_toast(parent: QWidget, title: str, content: str, duration: int = 3500) -> None:
    """Show a top-right success toast notification."""
    InfoBar.success(
        title=title,
        content=content,
        orient=Qt.Orientation.Horizontal,
        isClosable=True,
        position=InfoBarPosition.TOP_RIGHT,
        duration=duration,
        parent=parent,
    )


def show_info_toast(parent: QWidget, title: str, content: str, duration: int = 3500) -> None:
    """Show a top-right informational toast notification."""
    InfoBar.info(
        title=title,
        content=content,
        orient=Qt.Orientation.Horizontal,
        isClosable=True,
        position=InfoBarPosition.TOP_RIGHT,
        duration=duration,
        parent=parent,
    )


def show_warning_toast(parent: QWidget, title: str, content: str, duration: int = 4500) -> None:
    """Show a top-right warning toast notification."""
    InfoBar.warning(
        title=title,
        content=content,
        orient=Qt.Orientation.Horizontal,
        isClosable=True,
        position=InfoBarPosition.TOP_RIGHT,
        duration=duration,
        parent=parent,
    )


def show_error_toast(parent: QWidget, title: str, content: str, duration: int = 6000) -> None:
    """Show a top-right error toast notification."""
    InfoBar.error(
        title=title,
        content=content,
        orient=Qt.Orientation.Horizontal,
        isClosable=True,
        position=InfoBarPosition.TOP_RIGHT,
        duration=duration,
        parent=parent,
    )
