<p align="center">
  <img src="assets/clipdock-logo-with-name.png" alt="ClipDock Banner" width="520" />
</p>

<h1 align="center">ClipDock</h1>

<p align="center">
  <strong>Modern Multi-Platform Desktop Video Downloader for Windows</strong><br/>
  Built with Python, PySide6, Fluent Widgets, yt-dlp, and FFmpeg — <em>ClipDock by Sam</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Windows%2010%2F11-2563EB?style=for-the-badge&logo=windows" alt="Windows" />
  <img src="https://img.shields.io/badge/Python-3.11%2B-8B5CF6?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/UI-PySide6%20Fluent-6D28D9?style=for-the-badge" alt="PySide6 Fluent" />
  <img src="https://img.shields.io/badge/License-MIT-10B981?style=for-the-badge" alt="MIT License" />
</p>

---

## Features

- **1,000+ Supported Sites**: Download from YouTube, TikTok, Instagram, Facebook, Twitter/X, Reddit, Vimeo, and any site supported by `yt-dlp`.
- **Flexible Quality & Audio Presets**: Best available, **4K (2160p)**, **1440p**, **1080p**, **720p**, **480p**, **360p**, plus **MP3 (320 / 192 kbps)** audio extraction via FFmpeg.
- **Playlists & Batch URLs**: Preview playlist entries with a **Select All** checklist, or paste/drag-and-drop multiple URLs at once.
- **Self-Healing Auto-Updater**:
  - `yt-dlp` is stored outside the executable in `%APPDATA%\ClipDock\engine\` (never frozen inside `ClipDock.exe`).
  - Automatically checks GitHub Releases on startup in a non-blocking background thread, backs up the previous engine, runs a self-test, and rolls back automatically on failure.
  - Automatically updates and retries once if a download hits an extractor/403 error.
  - Automatically detects system FFmpeg or downloads it to `%APPDATA%\ClipDock\bin\` with a progress dialog.
- **Windows 11 Fluent Interface**:
  - Dark & Light themes (follows Windows theme by default) with ClipDock purple-to-blue gradient accents (`#8B5CF6` → `#2563EB`) and bundled `Poppins` / `Inter` typography.
  - Clipboard auto-detect banner, drag-and-drop links, concurrent download queue (pause/resume/cancel/retry), searchable SQLite download history, toast notifications, and system tray integration.

---

## Screenshots

> Replace these placeholders with captured app screenshots in `docs/screenshots/` once published.

| Download Screen (Dark) | Download Queue |
| :---: | :---: |
| ![Download Screen](design/stitch_clipdock_desktop_video_downloader_ui/clipdock_download_video/screen.png) | ![Queue Screen](design/stitch_clipdock_desktop_video_downloader_ui/clipdock_download_queue/screen.png) |

| Download History | Settings & Engine Diagnostics |
| :---: | :---: |
| ![History Screen](design/stitch_clipdock_desktop_video_downloader_ui/clipdock_download_history/screen.png) | ![Settings Screen](design/stitch_clipdock_desktop_video_downloader_ui/clipdock_settings/screen.png) |

---

## Installation

### Option 1: Windows Installer (Recommended)
1. Download **`ClipDock-Setup.exe`** from the [Latest GitHub Release](../../releases/latest).
2. Run the installer and launch **ClipDock** from the Start Menu or Desktop shortcut.

### Option 2: Run from Source
```powershell
git clone https://github.com/sam/clipdock.git
cd clipdock

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# Launch the desktop UI
.\.venv\Scripts\python.exe -m app.main
```

### Option 3: Build Executable & Installer Locally
```powershell
# 1. Build one-folder PyInstaller bundle (dist\ClipDock\ClipDock.exe)
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm clipdock.spec

# 2. Compile Windows installer (requires Inno Setup 6)
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" .\installer\clipdock.iss
```

---

## Usage

- **Desktop GUI**: Run `ClipDock.exe` (or `python -m app.main`). Paste or drop a link, click **Fetch**, pick a quality/folder, and click **Download Video**.
- **CLI Utilities**:
  ```powershell
  python -m app.main fetch "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  python -m app.main download "https://www.youtube.com/watch?v=dQw4w9WgXcQ" -q 1080p --embed-thumb
  python -m app.main status
  python -m app.main update --check
  ```

### Running Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## FAQ

**Where does ClipDock store settings, logs, history, and updates?**  
Everything is stored strictly in `%APPDATA%\ClipDock\` (`settings.json`, `history.db`, `logs\clipdock.log`, `engine\`, `bin\`). Installed builds never write to `Program Files`.

**How do I download age-restricted or members-only videos I have access to?**  
Open **Settings → Downloads & Network → Import Cookies from Browser** and choose the browser where you are signed in (Chrome, Edge, Firefox, etc.).

**What if a site updates its video player and downloads fail?**  
ClipDock automatically detects outdated-extractor / HTTP 403 errors, updates `yt-dlp` into `%APPDATA%\ClipDock\engine\`, and retries once. You can also trigger **Check for Updates Now** in Settings.

---

## Open-Source & Third-Party Licenses

- **ClipDock** source code is licensed under the [MIT License](LICENSE).
- **PySide6-Fluent-Widgets**: Licensed under **GPLv3** (open-source).
- **PySide6**: Licensed under **LGPLv3**.
- **yt-dlp**: Released under **The Unlicense**.
- **FFmpeg**: Licensed under **GPL / LGPL** (downloaded externally on demand if not already on your system).

---

## Legal Disclaimer

**ClipDock by Sam** is provided strictly for personal archiving and authorized offline access. Users must only download content they own or have explicit permission to download, and must respect copyright laws and each platform's Terms of Service.
