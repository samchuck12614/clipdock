# ClipDock

<p align="center">
  <img src="docs/assests/clipdock-logo-with-name.png" alt="ClipDock Logo" width="420">
</p>

<p align="center">
  <strong>Download. Organize. Keep it simple.</strong>
</p>

<p align="center">
  A modern, multi-platform video downloader for <strong>Windows</strong> and <strong>Android</strong>.
  <br>
  Built with Python (PySide6), Kotlin (Jetpack Compose), yt-dlp, and FFmpeg.
</p>

<p align="center">
  <a href="https://github.com/samchuck12614/clipdock/releases/latest/download/ClipDock-Setup.exe">
    <img src="https://img.shields.io/badge/Download%20for%20Windows-ClipDock--Setup.exe-2563EB?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows">
  </a>
  &nbsp;
  <a href="https://github.com/samchuck12614/clipdock/releases/latest/download/app-release.apk">
    <img src="https://img.shields.io/badge/Download%20for%20Android-app--release.apk-10B981?style=for-the-badge&logo=android&logoColor=white" alt="Download for Android">
  </a>
  &nbsp;
  <a href="https://github.com/samchuck12614/clipdock/releases/latest">
    <img src="https://img.shields.io/badge/All%20Releases-GitHub-8B5CF6?style=for-the-badge&logo=github&logoColor=white" alt="All Releases">
  </a>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Windows-10%20%7C%2011-2563EB?style=flat-square" alt="Windows">
  <img src="https://img.shields.io/badge/Android-7.0%2B%20APK-10B981?style=flat-square" alt="Android">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Kotlin-Compose-7F52FF?style=flat-square&logo=kotlin&logoColor=white" alt="Kotlin">
  <img src="https://img.shields.io/badge/Engine-yt--dlp-8B5CF6?style=flat-square" alt="yt-dlp">
</p>

---

## About ClipDock

**ClipDock** is a modern cross-platform video downloader for **Windows Desktop** and **Android Mobile**, designed to make downloading and managing online media straightforward.

Powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [FFmpeg](https://ffmpeg.org/), ClipDock brings support for 1,000+ websites into one clean, unified experience across your PC and phone.

**ClipDock by Sam** — A practical tool designed for everyday use.

---

## Features

### Multi-platform downloads
- YouTube
- TikTok
- Instagram
- Facebook
- Twitter / X
- Reddit
- Vimeo
- 1,000+ additional websites supported by `yt-dlp`

*Actual availability depends on yt-dlp extractor support and each platform's restrictions.*

### Video and audio options
- Multiple video resolutions:
  - 360p, 480p, 720p, 1080p, 1440p, and 4K (when available)
- Best available video and audio merging via FFmpeg
- Audio-only downloads with **MP3 (192 kbps / 320 kbps)**
- Optional subtitle downloads and embedding
- Optional thumbnail embedding

### Download management
- Multiple / batch URL input
- Playlist information and **Select All** checklist
- Download queue with live progress, speed, and ETA
- Pause, resume, cancel, and retry controls (Windows)
- Cancel, retry, and completion notifications (Android)
- Configurable concurrent downloads (Windows) and optional **Aria2c** acceleration (Android)

### Windows Desktop Experience
- Windows 11-inspired Fluent interface (`PySide6-Fluent-Widgets`)
- Dark, Light, and System themes with purple-to-blue accent gradient (`#8B5CF6` → `#2563EB`)
- Searchable download history powered by SQLite
- Clipboard URL detection & drag-and-drop URL support
- Windows system tray integration & desktop notifications
- Externalized `yt-dlp` in `%APPDATA%\ClipDock\engine\` with backup, self-test, and automatic rollback

### Android Mobile Experience (`ClipDock.apk`)
- Native **Kotlin + Jetpack Compose + Material 3** interface
- **Share-to-ClipDock**: share links directly from YouTube, TikTok, Instagram, and browsers
- Clipboard auto-detect banner
- In-app `yt-dlp` updater with offline detection and one-time retry on extractor/403 errors
- Bundled `yt-dlp`, `FFmpeg`, and `Aria2c` via `youtubedl-android`
- Searchable SQLite history with **Open**, **Share** (`FileProvider`), **Re-download**, and **Delete**
- **Universal signed APK** (v2 + v3 signatures, Android 7.0+ / `minSdk 24`, `targetSdk 35`, all 4 CPU types: `arm64-v8a`, `armeabi-v7a`, `x86`, `x86_64`)

---

## Screenshots

| Download (Windows) | Queue (Windows) |
|---|---|
| Screenshot coming soon | Screenshot coming soon |

| History (Windows) | Settings (Windows) |
|---|---|
| Screenshot coming soon | Screenshot coming soon |

---

## Installation

### Windows Desktop

#### Option 1: Windows Installer / Portable Build
Download the latest Windows release from the [ClipDock Releases](https://github.com/samchuck12614/clipdock/releases/latest) page, run the installer (or extract the portable archive), and launch **ClipDock**.

#### Option 2: Run from source
**Requirements:** Windows 10/11, Python 3.11+, FFmpeg (auto-downloaded if missing).

```powershell
git clone https://github.com/samchuck12614/clipdock.git
cd clipdock

python -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt

# Launch desktop UI
python -m app.main
```

### Android Mobile (`.apk`)

#### Option 1: Install the APK (Recommended)
1. Download **`ClipDock-setup.apk`** from the [ClipDock Releases](https://github.com/samchuck12614/clipdock/releases/latest) page.
2. Uninstall any older debug copy of ClipDock if installed.
3. Tap `app-release.apk` on your phone, enable **Install unknown apps** if prompted, and tap **Install**.
4. *(If Google Play Protect warns about an unknown developer, tap **More details → Install anyway**.)*

#### Option 2: Build Android from source
1. Open the **`ClipDock-Android`** project in **Android Studio**.
2. Wait for **Gradle Sync** (`Gradle 9.6.0`) to finish.
3. Build via **Build → Generate App Bundles or APKs → Generate APKs** (or run `gradle assembleRelease`).
4. Output APK: `app\build\outputs\apk\release\app-release.apk`.

---

## Development

### Running Windows unit tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

### Application Data and Privacy
- **Windows**: configuration, history, logs, and engine files are stored under `%APPDATA%\ClipDock\` (never written to `Program Files`).
- **Android**: downloaded media is saved to `Downloads/ClipDock` (configurable in Settings), with history and settings stored privately in app storage.
- Browser cookies (optional on Windows) are used strictly for the user's explicitly configured authenticated downloads.

---

## Legal Disclaimer

ClipDock is a third-party application and is not affiliated with, endorsed by, or officially connected to YouTube, TikTok, Instagram, Facebook, X, Reddit, Vimeo, or any other supported platform.

Users are solely responsible for ensuring that their downloads comply with applicable copyright laws, platform Terms of Service, and other relevant regulations.

**Only download content that you own or have explicit permission to download.**

ClipDock does not encourage copyright infringement, unauthorized redistribution, or bypassing access restrictions.

---

## Licensing

ClipDock's Windows desktop source code is distributed under the **GNU General Public License v3.0 or later (GPL-3.0-or-later)** when distributed with the GPL-licensed Fluent Widgets dependency.

Third-party components retain their respective licenses:
- [Python](https://www.python.org/) — PSF License
- [PySide6](https://doc.qt.io/qtforpython-6/) — LGPLv3 / GPLv3
- [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets) — GPLv3 (commercial license available)
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — Unlicense
- [FFmpeg](https://ffmpeg.org/) — LGPL / GPL
- [youtubedl-android](https://github.com/junkfood02/youtubedl-android) — GPLv3
- [Jetpack Compose](https://developer.android.com/compose) & [Coil](https://coil-kt.github.io/coil/) — Apache 2.0

---

## Roadmap

- [x] Project identity and branding
- [x] Core `yt-dlp` download engine (Windows & Android)
- [x] Video and audio format selection (360p–4K, MP3 192/320 kbps)
- [x] Playlist and batch downloads
- [x] Automatic engine updater with rollback (Windows) & retry (Windows + Android)
- [x] FFmpeg detection and auto-setup
- [x] Modern Fluent desktop interface (Windows)
- [x] Jetpack Compose mobile interface (Android)
- [x] Download queue and SQLite history
- [x] Dark, Light, and System themes
- [x] Signed universal Android APK (`v1.0.0`)
- [x] PyInstaller Windows build & Inno Setup script
- [x] GitHub Actions release automation
- [x] GitHub Pages landing page
- [ ] Add live screenshots for Windows and Android

---

## Acknowledgements

ClipDock is made possible by open-source projects and their contributors:
- [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- [FFmpeg](https://ffmpeg.org/)
- [Qt for Python](https://doc.qt.io/qtforpython-6/)
- [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)
- [youtubedl-android](https://github.com/junkfood02/youtubedl-android)

---

<p align="center">
  <strong>ClipDock by Sam</strong>
  <br>
  Download. Organize. Keep it simple.
</p>
