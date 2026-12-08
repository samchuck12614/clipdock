"""Unit tests for Phase 2 yt-dlp and FFmpeg auto-updater (mocked network)."""

from __future__ import annotations

import io
import sys
import tarfile
import urllib.error
import zipfile
from pathlib import Path
from typing import Any

import pytest

from app.core.updater import (
    UpdateResult,
    check_yt_dlp_update,
    download_ffmpeg,
    get_installed_yt_dlp_version,
    install_engine_archive,
    is_newer_version,
    parse_version_tuple,
    resolve_ffmpeg_path,
    run_engine_self_test,
    seed_engine_if_empty,
    start_background_update_check,
    update_yt_dlp,
)


def _make_fake_ytdlp_zip(version: str, extra_init_code: str = "") -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "yt_dlp/__init__.py",
            f"from .version import __version__\n"
            f"class YoutubeDL:\n"
            f"    def __init__(self, params=None): self.params = params or {{}}\n"
            f"    def __enter__(self): return self\n"
            f"    def __exit__(self, *a): return None\n"
            f"    def extract_info(self, url, download=False): return {{}}\n"
            f"{extra_init_code}\n",
        )
        zf.writestr("yt_dlp/version.py", f"__version__ = '{version}'\n")
    return buf.getvalue()


def _make_fake_ytdlp_targz(version: str) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        files = {
            "yt-dlp/yt_dlp/__init__.py": (
                "from .version import __version__\n"
                "class YoutubeDL:\n"
                "    def __init__(self, params=None): pass\n"
                "    def __enter__(self): return self\n"
                "    def __exit__(self, *a): return None\n"
                "    def extract_info(self, url, download=False): return {}\n"
            ).encode("utf-8"),
            "yt-dlp/yt_dlp/version.py": f"__version__ = '{version}'\n".encode("utf-8"),
        }
        for name, data in files.items():
            info = tarfile.TarInfo(name=name)
            info.size = len(data)
            tf.addfile(info, io.BytesIO(data))
    return buf.getvalue()


@pytest.fixture(autouse=True)
def _restore_sys_modules_and_path() -> Any:
    orig_path = list(sys.path)
    yield
    for mod in [m for m in list(sys.modules) if m == "yt_dlp" or m.startswith("yt_dlp.")]:
        sys.modules.pop(mod, None)
    sys.path[:] = orig_path


def test_version_parsing_and_comparison() -> None:
    assert parse_version_tuple("2026.11.23") == (2026, 11, 23)
    assert parse_version_tuple("v2026.02.04") == (2026, 2, 4)
    assert is_newer_version("2026.12.01", "2026.11.23") is True
    assert is_newer_version("2026.11.23", "2026.11.23") is False
    assert is_newer_version("2026.10.01", "2026.11.23") is False


def test_seed_engine_if_empty(tmp_path: Path) -> None:
    seed_src = tmp_path / "seed" / "yt_dlp"
    seed_src.mkdir(parents=True)
    (seed_src / "__init__.py").write_text("from .version import __version__\n", encoding="utf-8")
    (seed_src / "version.py").write_text("__version__ = '2026.11.23'\n", encoding="utf-8")

    data_dir = tmp_path / "appdata"
    assert seed_engine_if_empty(override_dir=data_dir, seed_source=seed_src) is True
    assert get_installed_yt_dlp_version(override_dir=data_dir) == "2026.11.23"

    # Second call should be a no-op
    assert seed_engine_if_empty(override_dir=data_dir, seed_source=seed_src) is False


def test_check_yt_dlp_update_available_and_offline(tmp_path: Path) -> None:
    data_dir = tmp_path / "appdata"
    engine_pkg = data_dir / "engine" / "yt_dlp"
    engine_pkg.mkdir(parents=True)
    (engine_pkg / "__init__.py").write_text("", encoding="utf-8")
    (engine_pkg / "version.py").write_text("__version__ = '2026.11.23'\n", encoding="utf-8")

    fake_release = {
        "tag_name": "2026.12.05",
        "html_url": "https://github.com/yt-dlp/yt-dlp/releases/tag/2026.12.05",
        "assets": [
            {"name": "yt-dlp", "browser_download_url": "https://example.com/yt-dlp"},
            {"name": "yt-dlp.tar.gz", "browser_download_url": "https://example.com/yt-dlp.tar.gz"},
        ],
    }

    res = check_yt_dlp_update(override_dir=data_dir, http_get=lambda url, t: fake_release)
    assert res.offline is False
    assert res.update_available is True
    assert res.current_version == "2026.11.23"
    assert res.latest_version == "2026.12.05"
    assert res.asset_name == "yt-dlp"

    def raise_offline(url: str, timeout: float) -> dict[str, Any]:
        raise urllib.error.URLError("No internet")

    offline_res = check_yt_dlp_update(override_dir=data_dir, http_get=raise_offline)
    assert offline_res.offline is True
    assert offline_res.update_available is False
    assert offline_res.current_version == "2026.11.23"


def test_update_yt_dlp_installs_and_passes_self_test(tmp_path: Path) -> None:
    data_dir = tmp_path / "appdata"
    engine_pkg = data_dir / "engine" / "yt_dlp"
    engine_pkg.mkdir(parents=True)
    (engine_pkg / "__init__.py").write_text("from .version import __version__\n", encoding="utf-8")
    (engine_pkg / "version.py").write_text("__version__ = '2026.11.23'\n", encoding="utf-8")

    new_zip = _make_fake_ytdlp_zip("2026.12.10")
    fake_release = {
        "tag_name": "2026.12.10",
        "assets": [{"name": "yt-dlp", "browser_download_url": "https://example.com/yt-dlp"}],
    }
    progress_calls: list[tuple[int, int | None, float, str]] = []

    def fake_download(url: str, **kwargs: Any) -> bytes:
        cb = kwargs.get("progress_callback")
        if cb:
            cb(len(new_zip), len(new_zip), 100.0, "Downloading yt-dlp 2026.12.10...")
        return new_zip

    result = update_yt_dlp(
        override_dir=data_dir,
        progress_callback=lambda d, t, p, s: progress_calls.append((d, t, p, s)),
        http_get=lambda u, t: fake_release,
        http_download=fake_download,
    )

    assert result.updated is True
    assert result.rolled_back is False
    assert result.previous_version == "2026.11.23"
    assert result.new_version == "2026.12.10"
    assert get_installed_yt_dlp_version(override_dir=data_dir) == "2026.12.10"
    assert len(progress_calls) == 1
    assert (data_dir / "engine" / "_backup" / "yt_dlp" / "version.py").exists()


def test_update_yt_dlp_rolls_back_on_self_test_failure(tmp_path: Path) -> None:
    data_dir = tmp_path / "appdata"
    old_zip = _make_fake_ytdlp_zip("2026.11.23")
    ok, _, ver, _ = install_engine_archive(old_zip, "yt-dlp", override_dir=data_dir)
    assert ok is True
    assert ver == "2026.11.23"

    # Broken new version raises SyntaxError/ImportError during self-test
    broken_zip = _make_fake_ytdlp_zip("2026.12.99", extra_init_code="raise RuntimeError('broken build')")
    fake_release = {
        "tag_name": "2026.12.99",
        "assets": [{"name": "yt-dlp", "browser_download_url": "https://example.com/yt-dlp"}],
    }

    result = update_yt_dlp(
        override_dir=data_dir,
        http_get=lambda u, t: fake_release,
        http_download=lambda u, **kw: broken_zip,
    )

    assert result.updated is False
    assert result.rolled_back is True
    assert result.new_version == "2026.11.23"
    assert get_installed_yt_dlp_version(override_dir=data_dir) == "2026.11.23"
    ok_after, ver_after = run_engine_self_test(data_dir / "engine")
    assert ok_after is True
    assert ver_after == "2026.11.23"


def test_install_engine_archive_supports_tar_gz(tmp_path: Path) -> None:
    data_dir = tmp_path / "appdata"
    targz = _make_fake_ytdlp_targz("2026.12.15")
    ok, rolled_back, ver, _ = install_engine_archive(
        targz,
        asset_name="yt-dlp.tar.gz",
        override_dir=data_dir,
    )
    assert ok is True
    assert rolled_back is False
    assert ver == "2026.12.15"


def test_start_background_update_check_disabled_and_enabled(tmp_path: Path) -> None:
    data_dir = tmp_path / "appdata"
    seed_src = tmp_path / "seed" / "yt_dlp"
    seed_src.mkdir(parents=True)
    (seed_src / "__init__.py").write_text("from .version import __version__\n", encoding="utf-8")
    (seed_src / "version.py").write_text("__version__ = '2026.11.23'\n", encoding="utf-8")
    seed_engine_if_empty(override_dir=data_dir, seed_source=seed_src)

    assert start_background_update_check(override_dir=data_dir, auto_update=False) is None

    results: list[UpdateResult] = []
    # Run against empty/mocked network by monkeypatching via check_yt_dlp_update?
    # Here we just ensure the thread completes cleanly without raising even if offline/mocked.
    thread = start_background_update_check(
        override_dir=data_dir,
        auto_update=True,
        on_complete=results.append,
    )
    assert thread is not None
    thread.join(timeout=15)
    assert len(results) == 1


def test_download_ffmpeg_extracts_binaries_and_handles_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    data_dir = tmp_path / "appdata"
    monkeypatch.setattr("app.core.updater.shutil.which", lambda name: None)
    monkeypatch.setattr(
        "app.core.updater.get_ffmpeg_version",
        lambda override_dir=None: "ffmpeg-test-7.1",
    )

    # First verify offline handling
    def fail_download(*args: Any, **kwargs: Any) -> bytes:
        raise urllib.error.URLError("offline")

    offline_res = download_ffmpeg(
        override_dir=data_dir,
        http_get=lambda u, t: {},
        http_download=fail_download,
    )
    assert offline_res.installed is False
    assert offline_res.offline is True

    # Build a fake FFmpeg release zip containing nested bin/ffmpeg.exe & bin/ffprobe.exe
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("ffmpeg-master-win64-gpl/bin/ffmpeg.exe", b"fake-ffmpeg-binary")
        zf.writestr("ffmpeg-master-win64-gpl/bin/ffprobe.exe", b"fake-ffprobe-binary")
        zf.writestr("ffmpeg-master-win64-gpl/LICENSE.txt", b"GPL")

    res = download_ffmpeg(
        override_dir=data_dir,
        http_get=lambda u, t: {
            "assets": [
                {
                    "name": "ffmpeg-master-latest-win64-gpl.zip",
                    "browser_download_url": "https://example.com/ffmpeg.zip",
                }
            ]
        },
        http_download=lambda u, **kw: zip_buf.getvalue(),
    )

    assert res.installed is True
    assert res.ffmpeg_path == data_dir / "bin" / "ffmpeg.exe"
    assert (data_dir / "bin" / "ffmpeg.exe").read_bytes() == b"fake-ffmpeg-binary"
    assert (data_dir / "bin" / "ffprobe.exe").read_bytes() == b"fake-ffprobe-binary"
    assert resolve_ffmpeg_path(override_dir=data_dir) == data_dir / "bin" / "ffmpeg.exe"
