"""Packaging configuration and data-directory isolation checks (Phase 4)."""

from __future__ import annotations

from pathlib import Path

from app.core.settings import get_app_data_dir, get_bin_dir, get_engine_dir, get_logs_dir

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_pyinstaller_spec_externalizes_yt_dlp_and_includes_assets() -> None:
    spec_text = (PROJECT_ROOT / "clipdock.spec").read_text(encoding="utf-8")
    assert '"yt_dlp"' in spec_text
    assert "excludes" in spec_text
    assert '"assets"' in spec_text
    assert "engine_seed" in spec_text
    assert "console=False" in spec_text
    assert "exclude_binaries=True" in spec_text
    assert "clipdock.ico" in spec_text
    assert "version_info.txt" in spec_text


def test_inno_setup_script_and_version_info_exist() -> None:
    iss_text = (PROJECT_ROOT / "installer" / "clipdock.iss").read_text(encoding="utf-8")
    assert "OutputBaseFilename=ClipDock-Setup" in iss_text
    assert "SetupIconFile=..\\assets\\clipdock.ico" in iss_text
    assert "desktopicon" in iss_text
    assert "{uninstallexe}" in iss_text
    assert (PROJECT_ROOT / "installer" / "version_info.txt").is_file()
    assert (PROJECT_ROOT / "assets" / "clipdock.ico").is_file()


def test_writable_paths_stay_inside_appdata(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.delenv("CLIPDOCK_DATA_DIR", raising=False)
    fake_appdata = tmp_path / "Roaming"
    monkeypatch.setenv("APPDATA", str(fake_appdata))

    app_dir = get_app_data_dir()
    assert app_dir == fake_appdata / "ClipDock"
    assert get_engine_dir() == fake_appdata / "ClipDock" / "engine"
    assert get_bin_dir() == fake_appdata / "ClipDock" / "bin"
    assert get_logs_dir() == fake_appdata / "ClipDock" / "logs"


def test_github_workflow_readme_and_pages_exist() -> None:
    workflow = (PROJECT_ROOT / ".github" / "workflows" / "build.yml").read_text(encoding="utf-8")
    assert "windows-latest" in workflow
    assert "clipdock.spec" in workflow
    assert "ClipDock-Setup.exe" in workflow
    assert '"v*"' in workflow

    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "clipdock-logo-with-name.png" in readme
    assert "ClipDock by Sam" in readme
    assert "PySide6-Fluent-Widgets" in readme

    pages_html = (PROJECT_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "ClipDock" in pages_html
    assert "releases/latest" in pages_html
    assert (PROJECT_ROOT / "docs" / "assets" / "clipdock-logo-with-name.png").is_file()
