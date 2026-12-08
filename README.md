# ClipDock

<p align="center">
  <img src="/docs/assests/clipdock-logo-with-name.png" alt="ClipDock Logo" width="420">
</p>

<p align="center">
  **Download. Organize. Keep it simple.**
</p>

<p align="center">
  A modern, multi-platform video downloader for Windows.
  <br>
  Built with Python, PySide6 and yt-dlp.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Windows%2010%20%7C%2011-2563EB?style=for-the-badge" alt="Windows">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/Engine-yt--dlp-8B5CF6?style=for-the-badge" alt="yt-dlp">
  <img src="https://img.shields.io/badge/Status-Early%20Development-orange?style=for-the-badge" alt="Development">
</p>

---

## About ClipDock

**ClipDock** is a modern Windows desktop application designed to make downloading and managing online video content straightforward.

Powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp), ClipDock aims to bring support for hundreds of websites into one clean, intuitive desktop experience.

Instead of relying on multiple websites, command-line tools or browser extensions, ClipDock provides a centralized interface for video downloads, format selection, download queues and download history.

Built with a focus on usability, performance, reliability and privacy.

**ClipDock by Sam** — A practical desktop tool designed for everyday use.

## Features

ClipDock is being developed with the following capabilities:

### Multi-platform downloads
- YouTube
- TikTok
- Instagram
- Facebook
- Twitter / X
- Reddit
- Vimeo
- Hundreds of additional websites supported by yt-dlp

*Actual availability depends on yt-dlp extractor support and each platform's restrictions.*

### Video and audio options
- Multiple video resolutions:
  - 360p
  - 480p
  - 720p
  - 1080p
  - 1440p
  - 4K (when available)
- Best available video and audio merging.
- Audio-only downloads.
- MP3 output with 192 kbps and 320 kbps options.
- Optional subtitle downloads.
- Optional thumbnail embedding.

### Download management
- Multiple URL input.
- Playlist information and video selection.
- Download queue.
- Download progress, speed and estimated remaining time.
- Pause, resume and cancel controls.
- Configurable concurrent downloads.
- Retry failed downloads.

### Modern desktop experience
- Windows 11-inspired Fluent interface.
- Dark and light themes.
- Purple-to-blue accent gradient.
- Download history powered by SQLite.
- Clipboard URL detection.
- Drag-and-drop URL support.
- Windows system tray integration.
- Desktop download notifications.

### Engine and reliability
- yt-dlp engine management.
- Automatic engine update checks.
- Backup and rollback support for engine updates.
- FFmpeg detection and setup.
- Browser cookie integration (optional).
- User-friendly error messages.
- Rotating application logs.

## Screenshots

Screenshots will be added as the interface develops.

| Download | Queue |
|---|---|
| Screenshot coming soon | Screenshot coming soon |

| History | Settings |
|---|---|
| Screenshot coming soon | Screenshot coming soon |



## Installation

### Option 1: Windows installer

Download the latest available installer from the GitHub Releases page.

[View ClipDock Releases](../../releases)

Run the installer and follow the setup instructions.

*An installer will be provided once the first packaged release is ready.*

### Option 2: Run from source

**Requirements**

- Windows 10 or Windows 11.
- Python 3.11 or newer.
- Git (optional).
- FFmpeg (required for merging separate video/audio streams and certain post-processing tasks).

**1. Clone the repository**

```powershell
git clone https://github.com/YOUR_USERNAME/ClipDock.git
cd ClipDock
```

**2. Create a virtual environment**

```powershell
py -3.11 -m venv .venv
```

**3. Activate the environment**

```powershell
.\.venv\Scripts\Activate.ps1
```

**4. Install dependencies**

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**5. Start ClipDock**

```powershell
python -m app.main
```

## Development

ClipDock follows a modular architecture to keep the download engine, application logic and user interface independent.

Development priorities include:

- Reliable download processing.
- Non-blocking background operations.
- Safe engine updates and rollback.
- Consistent UI components and theming.
- Maintainable code and type hints.
- Unit testing of core functionality.

### Running tests

```powershell
pytest -v
```

## Application Data and Privacy

ClipDock is designed to keep application data in the current Windows user's profile.

Configuration, download history, logs and engine files are stored under:

```text
%APPDATA%\ClipDock\
```

The application does not require writing application data into the Windows Program Files directory.

Browser cookies, when enabled, are used only for the user's explicitly configured authenticated download operations. Handle authenticated sessions carefully and never share exported cookies.

## Legal Disclaimer

ClipDock is a third-party application and is not affiliated with, endorsed by or officially connected to YouTube, TikTok, Instagram, Facebook, X, Reddit, Vimeo or any other supported platform.

Users are solely responsible for ensuring that their downloads comply with applicable copyright laws, platform Terms of Service and other relevant regulations.

**Only download content that you own or have explicit permission to download.**

ClipDock does not encourage copyright infringement, unauthorized redistribution or bypassing access restrictions.

## Licensing

ClipDock's source code is distributed under the **GNU General Public License v3.0 or later (GPL-3.0-or-later)** when using the GPL-licensed Fluent Widgets dependency.

Third-party components retain their respective licenses:

- [Python](https://www.python.org/) — PSF License.
- [PySide6](https://doc.qt.io/qtforpython-6/) — LGPLv3/GPLv3/commercial licensing options, depending on distribution and configuration.
- [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets) — GPLv3 for non-commercial use; commercial licensing is available from its developer.
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — Unlicense, with additional third-party licenses for certain bundled components.
- [FFmpeg](https://ffmpeg.org/) — LGPL or GPL depending on build configuration and enabled components.

See the respective projects for complete licensing requirements.

## Roadmap

- [x] Project identity and branding.
- [x] Initial project architecture planning.
- [ ] Core yt-dlp download engine.
- [ ] Video and audio format selection.
- [ ] Playlist and batch downloads.
- [ ] Automatic engine updater.
- [ ] FFmpeg detection and setup.
- [ ] Modern Fluent desktop interface.
- [ ] Download queue and history.
- [ ] Dark and light themes.
- [ ] Windows installer.
- [ ] GitHub Actions release automation.
- [ ] GitHub Pages landing page.

## Contributions

Contributions, bug reports and suggestions are welcome.

If you find an issue or have an idea for improvement:

1. Open a GitHub issue.
2. Describe the problem or proposed feature.
3. Include relevant logs or reproduction steps.
4. Submit a pull request if you have implemented a fix.

Please review the project's contribution and licensing requirements before submitting code.

## Acknowledgements

ClipDock is made possible by open-source projects and their contributors, especially:

- [yt-dlp](https://github.com/yt-dlp/yt-dlp)
- [FFmpeg](https://ffmpeg.org/)
- [Qt for Python](https://doc.qt.io/qtforpython-6/)
- [PySide6-Fluent-Widgets](https://github.com/zhiyiYo/PyQt-Fluent-Widgets)

Thank you to everyone maintaining the tools and libraries that make projects like ClipDock possible.

---

<p align="center">
  **ClipDock by Sam**
  <br>
  Download. Organize. Keep it simple.
</p>

<p align="center">
  Made with Python and a focus on simplicity.
</p>
