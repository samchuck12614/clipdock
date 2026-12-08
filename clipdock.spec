# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller specification for ClipDock (one-folder, windowed, yt-dlp externalized)."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

project_root = Path(SPECPATH).resolve()

# Collect assets/ (icons, SVGs, PNGs, bundled Poppins/Inter fonts)
datas = [
    (str(project_root / "assets"), "assets"),
]

# Include qfluentwidgets non-Python assets if any
datas += collect_data_files("qfluentwidgets")

# Ship yt_dlp as plain data files in engine_seed/yt_dlp (NOT frozen inside the exe),
# so first-run seeding copies it to %APPDATA%/ClipDock/engine/ for live auto-updates.
yt_dlp_spec = importlib.util.find_spec("yt_dlp")
if yt_dlp_spec and yt_dlp_spec.submodule_search_locations:
    yt_dlp_src = Path(next(iter(yt_dlp_spec.submodule_search_locations))).resolve()
    for root_str, dirs, files in os.walk(yt_dlp_src):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        root_path = Path(root_str)
        rel_dir = root_path.relative_to(yt_dlp_src)
        target_dir = str(Path("engine_seed") / "yt_dlp" / rel_dir)
        for fname in files:
            if fname.endswith((".pyc", ".pyo")):
                continue
            datas.append((str(root_path / fname), target_dir))

# Standard library modules dynamically needed by externalized yt_dlp
hiddenimports = [
    "http.cookiejar",
    "html.parser",
    "xml.etree.ElementTree",
    "netrc",
    "mimetypes",
    "sqlite3",
    "ssl",
    "webbrowser",
    "gzip",
    "zlib",
    "hmac",
    "hashlib",
    "ctypes.wintypes",
    "urllib.request",
    "urllib.parse",
    "urllib.error",
    "email.utils",
    "email.message",
]

excludes = [
    "yt_dlp",
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngineQuick",
    "tkinter",
    "pytest",
]

a = Analysis(
    [str(project_root / "app" / "main.py")],
    pathex=[str(project_root)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ClipDock",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(project_root / "assets" / "clipdock.ico"),
    version=str(project_root / "installer" / "version_info.txt"),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="ClipDock",
)
