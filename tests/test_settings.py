"""Unit tests for SettingsManager, rotating logging, and HistoryStore."""

from __future__ import annotations

from pathlib import Path

from app.core.history import HistoryStore
from app.core.settings import AppSettings, SettingsManager, configure_logging


def test_settings_load_save_roundtrip(tmp_path: Path) -> None:
    manager = SettingsManager(config_dir=tmp_path)
    default_settings = manager.load()
    assert manager.settings_path.exists()
    assert default_settings.concurrent_downloads == 2
    assert default_settings.theme == "system"

    updated = AppSettings(
        download_dir=str(tmp_path / "downloads"),
        default_quality="1080p",
        theme="dark",
        concurrent_downloads=4,
        filename_template="%(uploader)s - %(title)s.%(ext)s",
        auto_update_engine=False,
        cookies_from_browser="chrome",
        disclaimer_accepted=True,
    )
    manager.save(updated)

    reloaded = manager.load()
    assert reloaded.default_quality == "1080p"
    assert reloaded.theme == "dark"
    assert reloaded.concurrent_downloads == 4
    assert reloaded.cookies_from_browser == "chrome"
    assert reloaded.disclaimer_accepted is True


def test_settings_corrupt_json_falls_back_to_defaults(tmp_path: Path) -> None:
    manager = SettingsManager(config_dir=tmp_path)
    manager.settings_path.write_text("{not valid json", encoding="utf-8")

    loaded = manager.load()
    assert loaded.default_quality == "best"
    assert loaded.theme == "system"


def test_settings_validation_clamps_values() -> None:
    settings = AppSettings(concurrent_downloads=99, theme="neon")
    assert settings.concurrent_downloads == 5
    assert settings.theme == "system"


def test_configure_logging_creates_log_file(tmp_path: Path) -> None:
    logger = configure_logging(override_dir=tmp_path)
    logger.info("Test log line")
    for handler in logger.handlers:
        handler.flush()
    log_path = tmp_path / "logs" / "clipdock.log"
    assert log_path.exists()
    assert "Test log line" in log_path.read_text(encoding="utf-8")


def test_history_store_crud(tmp_path: Path) -> None:
    store = HistoryStore(db_path=tmp_path / "history.db")
    row_id = store.add(
        url="https://example.com/v1",
        title="Sample Video",
        file_path=str(tmp_path / "Sample Video.mp4"),
        uploader="Sam",
        quality="1080p",
        filesize=1024,
    )
    assert row_id > 0

    all_rows = store.list_all()
    assert len(all_rows) == 1
    assert all_rows[0].title == "Sample Video"

    assert len(store.list_all(search="Sam")) == 1
    assert len(store.list_all(search="nonexistent")) == 0

    store.delete(row_id)
    assert store.list_all() == []
