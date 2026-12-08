"""ClipDock desktop application and CLI entry point."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app import __app_name__, __author__, __version__
from app.core.engine import download, fetch_info, parse_batch_urls
from app.core.errors import ClipDockError
from app.core.models import DownloadOptions, DownloadProgress
from app.core.settings import SettingsManager, configure_logging, get_engine_dir
from app.core.updater import (
    check_yt_dlp_update,
    download_ffmpeg,
    get_ffmpeg_version,
    get_installed_yt_dlp_version,
    resolve_ffmpeg_path,
    start_background_update_check,
    update_yt_dlp,
)


def _format_duration(seconds: int | None) -> str:
    if seconds is None:
        return "--:--"
    mins, secs = divmod(int(seconds), 60)
    hours, mins = divmod(mins, 60)
    if hours:
        return f"{hours}:{mins:02d}:{secs:02d}"
    return f"{mins}:{secs:02d}"


def _print_progress(progress: DownloadProgress) -> None:
    speed_mb = f"{progress.speed / (1024 * 1024):.2f} MB/s" if progress.speed else "--"
    eta = f"{progress.eta}s" if progress.eta is not None else "--"
    sys.stdout.write(
        f"\r[{progress.status.upper()}] {progress.percent:5.1f}% | {speed_mb} | ETA: {eta}   "
    )
    sys.stdout.flush()


def _print_transfer_progress(downloaded: int, total: int | None, percent: float, label: str) -> None:
    if total:
        sys.stdout.write(
            f"\r{label} {percent:5.1f}% ({downloaded // 1024} / {total // 1024} KB)   "
        )
    else:
        sys.stdout.write(f"\r{label} {downloaded // 1024} KB   ")
    sys.stdout.flush()


def launch_gui() -> int:
    """Launch the PySide6 Fluent desktop UI."""
    from PySide6.QtWidgets import QApplication
    from app.ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName(__app_name__)
    app.setOrganizationName(__author__)
    app.setApplicationVersion(__version__)

    window = MainWindow()
    window.show()
    return app.exec()


def main(argv: list[str] | None = None) -> int:
    """Run ClipDock GUI (default when no subcommand) or CLI subcommands."""
    configure_logging()
    args_list = sys.argv[1:] if argv is None else argv
    if not args_list:
        return launch_gui()

    settings = SettingsManager().load()

    parser = argparse.ArgumentParser(
        prog="clipdock",
        description=f"{__app_name__} v{__version__} by {__author__}",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("gui", help="Launch the ClipDock desktop interface")

    fetch_cmd = sub.add_parser("fetch", help="Fetch video or playlist metadata")
    fetch_cmd.add_argument("url", help="Video or playlist URL")
    fetch_cmd.add_argument("--cookies", default=settings.cookies_from_browser, help="Browser name")

    dl_cmd = sub.add_parser("download", help="Download one or more URLs")
    dl_cmd.add_argument("urls", nargs="+", help="One or more video/playlist URLs")
    dl_cmd.add_argument("-q", "--quality", default=settings.default_quality, help="Quality preset")
    dl_cmd.add_argument("-o", "--output", default=settings.download_dir, help="Output folder")
    dl_cmd.add_argument("--embed-thumb", action="store_true", help="Embed thumbnail")
    dl_cmd.add_argument("--embed-subs", action="store_true", help="Embed subtitles")
    dl_cmd.add_argument("--cookies", default=settings.cookies_from_browser, help="Browser name")

    upd_cmd = sub.add_parser("update", help="Check or update yt-dlp in %%APPDATA%%/ClipDock/engine")
    upd_cmd.add_argument("--check", action="store_true", help="Only check for updates")
    upd_cmd.add_argument("--force", action="store_true", help="Force reinstall latest release")

    sub.add_parser("status", help="Show installed yt-dlp, FFmpeg, and engine paths")
    sub.add_parser("ensure-ffmpeg", help="Verify FFmpeg or download it to %%APPDATA%%/ClipDock/bin")

    args = parser.parse_args(args_list)

    if args.command == "gui":
        return launch_gui()

    if args.command in ("fetch", "download"):
        start_background_update_check(auto_update=settings.auto_update_engine)

    if args.command == "status":
        ffmpeg_path = resolve_ffmpeg_path()
        print(f"ClipDock:       v{__version__} by {__author__}")
        print(f"Engine dir:     {get_engine_dir(create=False)}")
        print(f"yt-dlp version: {get_installed_yt_dlp_version()}")
        print(f"Auto-update:    {settings.auto_update_engine}")
        print(f"FFmpeg path:    {ffmpeg_path or 'Not found'}")
        print(f"FFmpeg version: {get_ffmpeg_version() or 'Not installed'}")
        return 0

    if args.command == "update":
        if args.check:
            res = check_yt_dlp_update()
            if res.offline:
                print(f"Offline — cannot check updates (installed: {res.current_version}).")
                return 0
            print(f"Installed: {res.current_version}")
            print(f"Latest:    {res.latest_version or 'Unknown'}")
            print(f"Update available: {'Yes' if res.update_available else 'No'}")
            return 0
        upd = update_yt_dlp(force=args.force, progress_callback=_print_transfer_progress)
        print()
        print(upd.message)
        return 0 if not upd.error or upd.offline else 1

    if args.command == "ensure-ffmpeg":
        res = download_ffmpeg(progress_callback=_print_transfer_progress)
        print()
        print(res.message)
        return 0 if res.installed or res.offline else 1

    if args.command == "fetch":
        try:
            info = fetch_info(args.url, cookies_from_browser=args.cookies)
        except ClipDockError as err:
            print(f"Error [{err.code.value}]: {err.user_message}", file=sys.stderr)
            return 1
        print(f"Title:     {info.title}")
        print(f"Uploader:  {info.uploader or 'Unknown'}")
        print(f"Duration:  {_format_duration(info.duration)}")
        print(f"Extractor: {info.extractor}")
        print(f"Qualities: {', '.join(info.available_qualities)}")
        if info.is_playlist:
            print(f"Playlist:  {info.playlist_count} items")
            for entry in info.entries[:10]:
                print(f"  [{entry.index}] {entry.title} ({_format_duration(entry.duration)})")
        return 0

    if args.command == "download":
        urls = parse_batch_urls(" ".join(args.urls))
        options = DownloadOptions(
            output_dir=Path(args.output),
            quality=args.quality,
            embed_thumbnail=args.embed_thumb,
            embed_subtitles=args.embed_subs,
            cookies_from_browser=args.cookies,
        )
        for url in urls:
            try:
                print(f"Downloading: {url}")
                files = download(url, options, progress_callback=_print_progress)
                print()
                for f in files:
                    print(f"Saved: {f}")
            except ClipDockError as err:
                print(f"\nError [{err.code.value}]: {err.user_message}", file=sys.stderr)
                return 1
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
