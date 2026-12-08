"""Application paths, JSON settings persistence, and rotating logging setup."""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


APP_DIR_NAME = "ClipDock"


def get_app_data_dir(
    override_dir: Optional[Path] = None,
    *,
    create: bool = True,
) -> Path:
    """Return the user-writable ClipDock data directory (%APPDATA%/ClipDock)."""
    if override_dir is not None:
        base = Path(override_dir)
    elif os.environ.get("CLIPDOCK_DATA_DIR"):
        base = Path(os.environ["CLIPDOCK_DATA_DIR"])
    else:
        appdata = os.environ.get("APPDATA")
        if appdata:
            base = Path(appdata) / APP_DIR_NAME
        else:
            base = Path.home() / "AppData" / "Roaming" / APP_DIR_NAME
    if create:
        base.mkdir(parents=True, exist_ok=True)
    return base


def get_engine_dir(
    override_dir: Optional[Path] = None,
    *,
    create: bool = True,
) -> Path:
    """Return %APPDATA%/ClipDock/engine for dynamically updated yt-dlp."""
    path = get_app_data_dir(override_dir, create=create) / "engine"
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


def get_bin_dir(
    override_dir: Optional[Path] = None,
    *,
    create: bool = True,
) -> Path:
    """Return %APPDATA%/ClipDock/bin for managed FFmpeg binaries."""
    path = get_app_data_dir(override_dir, create=create) / "bin"
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


def get_logs_dir(
    override_dir: Optional[Path] = None,
    *,
    create: bool = True,
) -> Path:
    """Return %APPDATA%/ClipDock/logs for rotating application logs."""
    path = get_app_data_dir(override_dir, create=create) / "logs"
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


def get_default_downloads_dir() -> Path:
    """Return the user's Downloads/ClipDock directory."""
    downloads = Path.home() / "Downloads"
    if downloads.exists():
        return downloads / "ClipDock"
    return Path.home() / "ClipDock Downloads"


def configure_logging(
    override_dir: Optional[Path] = None,
    level: int = logging.INFO,
) -> logging.Logger:
    """Configure a rotating log file in %APPDATA%/ClipDock/logs/clipdock.log."""
    logger = logging.getLogger("clipdock")
    logger.setLevel(level)

    if not logger.handlers:
        log_file = get_logs_dir(override_dir) / "clipdock.log"
        handler = RotatingFileHandler(
            log_file,
            maxBytes=2 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


@dataclass
class AppSettings:
    """Persistent user preferences stored as JSON in %APPDATA%/ClipDock."""

    download_dir: str = ""
    default_quality: str = "best"
    theme: str = "system"  # "system", "dark", "light"
    concurrent_downloads: int = 2
    filename_template: str = "%(title)s.%(ext)s"
    auto_update_engine: bool = True
    cookies_from_browser: Optional[str] = None
    embed_thumbnail: bool = False
    embed_subtitles: bool = False
    clipboard_auto_detect: bool = True
    disclaimer_accepted: bool = False

    def __post_init__(self) -> None:
        if not self.download_dir:
            self.download_dir = str(get_default_downloads_dir())
        self.concurrent_downloads = max(1, min(5, int(self.concurrent_downloads)))
        if self.theme not in ("system", "dark", "light"):
            self.theme = "system"

    @property
    def download_path(self) -> Path:
        """Return the resolved Path for downloads."""
        return Path(self.download_dir)


class SettingsManager:
    """Loads and saves AppSettings to JSON in %APPDATA%/ClipDock/settings.json."""

    def __init__(self, config_dir: Optional[Path] = None) -> None:
        self._base_dir = get_app_data_dir(config_dir)
        self._settings_path = self._base_dir / "settings.json"

    @property
    def settings_path(self) -> Path:
        """Return path to settings.json."""
        return self._settings_path

    def load(self) -> AppSettings:
        """Load settings from disk, falling back to defaults on missing or corrupt JSON."""
        if not self._settings_path.exists():
            settings = AppSettings()
            self.save(settings)
            return settings

        try:
            raw = json.loads(self._settings_path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                return AppSettings()
            valid_fields = {k: v for k, v in raw.items() if k in AppSettings.__dataclass_fields__}
            return AppSettings(**valid_fields)
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return AppSettings()

    def save(self, settings: AppSettings) -> None:
        """Persist settings atomically to disk."""
        self._base_dir.mkdir(parents=True, exist_ok=True)
        temp_path = self._settings_path.with_suffix(".tmp")
        temp_path.write_text(
            json.dumps(asdict(settings), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        temp_path.replace(self._settings_path)
