"""Core yt-dlp wrapper for ClipDock: metadata fetching, format selection, and downloads."""

from __future__ import annotations

import logging
import re
import threading
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urlparse

from app.core.errors import (
    ClipDockError,
    DownloadCancelledError,
    DownloadPausedError,
    ErrorCode,
    map_error,
)
from app.core.models import (
    CancellationFlag,
    DownloadOptions,
    DownloadProgress,
    FormatOption,
    PlaylistEntry,
    VideoInfo,
)
from app.core.updater import (
    UpdateResult,
    ensure_engine_on_sys_path,
    reload_yt_dlp_modules,
    resolve_ffmpeg_path,
    update_yt_dlp,
)

logger = logging.getLogger("clipdock.engine")

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

STANDARD_RESOLUTIONS: tuple[tuple[int, str], ...] = (
    (2160, "4K (2160p)"),
    (1440, "1440p"),
    (1080, "1080p"),
    (720, "720p"),
    (480, "480p"),
    (360, "360p"),
)

AUDIO_PRESETS: tuple[str, ...] = ("MP3 (320 kbps)", "MP3 (192 kbps)")


def _import_yt_dlp() -> Any:
    """Import yt_dlp, preferring the dynamically updated %APPDATA%/ClipDock/engine copy."""
    ensure_engine_on_sys_path(seed_if_empty=True)
    import yt_dlp  # type: ignore[import-untyped]

    return yt_dlp


def validate_url(url: str) -> str:
    """Validate and normalize a media URL, raising ClipDockError(INVALID_URL) if invalid."""
    cleaned = (url or "").strip()
    if not cleaned:
        raise ClipDockError(
            code=ErrorCode.INVALID_URL,
            user_message="Please enter a video or playlist URL.",
            technical_detail="Empty URL string.",
        )
    parsed = urlparse(cleaned)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        raise ClipDockError(
            code=ErrorCode.INVALID_URL,
            user_message=(
                "That doesn't look like a valid URL. "
                "Include http:// or https:// (e.g., https://www.youtube.com/watch?v=...)."
            ),
            technical_detail=f"Invalid URL structure: {cleaned!r}",
        )
    return cleaned


def parse_batch_urls(raw_text: str) -> list[str]:
    """Split multi-line or whitespace-separated URL input into deduplicated URLs."""
    if not raw_text:
        return []
    seen: set[str] = set()
    urls: list[str] = []
    for line in raw_text.splitlines():
        stripped_line = line.strip()
        if not stripped_line or stripped_line.startswith("#"):
            continue
        for item in re.split(r"[\s,;]+", stripped_line):
            token = item.strip()
            if not token or token.startswith("#"):
                continue
            if token not in seen:
                seen.add(token)
                urls.append(token)
    return urls


def _check_cancellation(
    cancel_flag: Optional[CancellationFlag | threading.Event | Callable[[], bool]],
) -> None:
    """Raise DownloadCancelledError or DownloadPausedError if requested."""
    if cancel_flag is None:
        return
    if isinstance(cancel_flag, CancellationFlag):
        if cancel_flag.is_cancelled():
            raise DownloadCancelledError()
        if cancel_flag.is_paused():
            raise DownloadPausedError()
    elif isinstance(cancel_flag, threading.Event):
        if cancel_flag.is_set():
            raise DownloadCancelledError()
    elif callable(cancel_flag):
        if cancel_flag():
            raise DownloadCancelledError()


def _parse_format_option(raw: dict[str, Any]) -> FormatOption:
    """Convert a raw yt-dlp format dictionary into a FormatOption."""
    vcodec = raw.get("vcodec")
    acodec = raw.get("acodec")
    has_video = bool(vcodec and vcodec != "none")
    has_audio = bool(acodec and acodec != "none")
    height = raw.get("height")
    width = raw.get("width")

    resolution = raw.get("resolution")
    if not resolution:
        if has_video and width and height:
            resolution = f"{width}x{height}"
        elif has_video and height:
            resolution = f"{height}p"
        elif has_audio and not has_video:
            resolution = "audio only"
        else:
            resolution = "unknown"

    filesize = raw.get("filesize") or raw.get("filesize_approx")
    return FormatOption(
        format_id=str(raw.get("format_id", "")),
        ext=str(raw.get("ext", "")),
        resolution=str(resolution),
        height=int(height) if isinstance(height, (int, float)) else None,
        width=int(width) if isinstance(width, (int, float)) else None,
        fps=float(raw["fps"]) if raw.get("fps") is not None else None,
        vcodec=str(vcodec) if vcodec else None,
        acodec=str(acodec) if acodec else None,
        abr=float(raw["abr"]) if raw.get("abr") is not None else None,
        tbr=float(raw["tbr"]) if raw.get("tbr") is not None else None,
        filesize=int(filesize) if isinstance(filesize, (int, float)) else None,
        has_video=has_video,
        has_audio=has_audio,
        format_note=str(raw.get("format_note") or ""),
    )


def _compute_available_qualities(formats: list[FormatOption], is_playlist: bool) -> list[str]:
    """Build ordered UI quality preset labels matching available video heights."""
    qualities = ["Best"]
    if is_playlist or not formats:
        qualities.extend(label for _, label in STANDARD_RESOLUTIONS)
        qualities.extend(AUDIO_PRESETS)
        return qualities

    max_height = max(
        (f.height for f in formats if f.has_video and f.height is not None),
        default=0,
    )
    if max_height > 0:
        for res_height, label in STANDARD_RESOLUTIONS:
            if max_height >= res_height or any(f.height == res_height for f in formats):
                qualities.append(label)
        if not any(q in qualities for _, q in STANDARD_RESOLUTIONS):
            qualities.append("360p")

    qualities.extend(AUDIO_PRESETS)
    return qualities


def _extract_thumbnail(info: dict[str, Any]) -> Optional[str]:
    """Return the best thumbnail URL from a yt-dlp info dict."""
    thumb = info.get("thumbnail")
    if thumb:
        return str(thumb)
    thumbs = info.get("thumbnails")
    if isinstance(thumbs, list) and thumbs:
        last = thumbs[-1]
        if isinstance(last, dict) and last.get("url"):
            return str(last["url"])
    return None


def _build_base_ydl_opts(
    cookies_from_browser: Optional[str] = None,
    ffmpeg_location: Optional[Path] = None,
) -> dict[str, Any]:
    """Create common yt-dlp options with stable headers, retries, and cookies."""
    opts: dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "retries": 5,
        "fragment_retries": 5,
        "socket_timeout": 20,
        "http_headers": {"User-Agent": DEFAULT_USER_AGENT},
    }
    if cookies_from_browser:
        opts["cookiesfrombrowser"] = (cookies_from_browser.strip().lower(),)
    if ffmpeg_location is not None:
        opts["ffmpeg_location"] = str(ffmpeg_location)
    return opts


def fetch_info(
    url: str,
    cookies_from_browser: Optional[str] = None,
    ydl_factory: Optional[Callable[[dict[str, Any]], Any]] = None,
) -> VideoInfo:
    """Fetch metadata, thumbnail, uploader, formats, or playlist entries for a URL."""
    cleaned_url = validate_url(url)
    factory = ydl_factory or _import_yt_dlp().YoutubeDL

    ydl_opts = _build_base_ydl_opts(cookies_from_browser=cookies_from_browser)
    ydl_opts["extract_flat"] = "in_playlist"
    ydl_opts["skip_download"] = True

    try:
        with factory(ydl_opts) as ydl:
            info = ydl.extract_info(cleaned_url, download=False)
    except Exception as exc:
        logger.warning("fetch_info failed for %s: %s", cleaned_url, exc)
        raise map_error(exc) from exc

    if not info or not isinstance(info, dict):
        raise ClipDockError(
            code=ErrorCode.VIDEO_UNAVAILABLE,
            user_message="No metadata was returned for this URL.",
            technical_detail=f"extract_info returned {info!r}",
        )

    is_playlist = info.get("_type") == "playlist" or isinstance(info.get("entries"), list)
    entries: list[PlaylistEntry] = []
    if is_playlist:
        raw_entries = [e for e in (info.get("entries") or []) if isinstance(e, dict)]
        for idx, entry in enumerate(raw_entries, start=1):
            entry_url = entry.get("webpage_url") or entry.get("url") or ""
            entry_id = str(entry.get("id") or idx)
            if not str(entry_url).startswith(("http://", "https://")):
                if entry.get("id") and "youtube" in str(info.get("extractor_key") or info.get("extractor") or "").lower():
                    entry_url = f"https://www.youtube.com/watch?v={entry['id']}"
                else:
                    entry_url = cleaned_url
            dur = entry.get("duration")
            entries.append(
                PlaylistEntry(
                    index=idx,
                    id=entry_id,
                    url=str(entry_url),
                    title=str(entry.get("title") or f"Video {idx}"),
                    duration=int(dur) if isinstance(dur, (int, float)) else None,
                    uploader=entry.get("uploader") or entry.get("channel") or info.get("uploader"),
                    thumbnail=_extract_thumbnail(entry),
                    selected=True,
                )
            )

    raw_formats = info.get("formats") or []
    formats = [
        _parse_format_option(f)
        for f in raw_formats
        if isinstance(f, dict) and f.get("format_id")
    ]

    sub_langs: set[str] = set()
    for key in ("subtitles", "automatic_captions"):
        sub_map = info.get(key)
        if isinstance(sub_map, dict):
            sub_langs.update(str(lang) for lang in sub_map.keys())

    duration_val = info.get("duration")
    title = str(info.get("title") or "Untitled Video")
    uploader = info.get("uploader") or info.get("channel") or info.get("uploader_id")

    return VideoInfo(
        id=str(info.get("id") or ""),
        url=str(info.get("webpage_url") or cleaned_url),
        title=title,
        thumbnail=_extract_thumbnail(info),
        duration=int(duration_val) if isinstance(duration_val, (int, float)) else None,
        uploader=str(uploader) if uploader else None,
        extractor=str(info.get("extractor_key") or info.get("extractor") or ""),
        is_playlist=is_playlist,
        playlist_title=title if is_playlist else None,
        playlist_count=len(entries) if is_playlist else 0,
        entries=entries,
        formats=formats,
        available_qualities=_compute_available_qualities(formats, is_playlist),
        subtitles=sorted(sub_langs),
    )


def build_format_selector(quality: str) -> tuple[str, list[dict[str, Any]], bool]:
    """Return (yt-dlp format string, postprocessors, is_audio_only) for a quality key."""
    norm = (quality or "best").strip().lower()

    if norm in ("best", "highest", "auto"):
        return "bestvideo+bestaudio/best", [], False

    if norm in ("mp3_320", "mp3 320", "mp3 (320 kbps)", "mp3 320kbps", "audio_320"):
        return (
            "bestaudio/best",
            [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "320",
                }
            ],
            True,
        )

    if norm in ("mp3_192", "mp3 192", "mp3 (192 kbps)", "mp3 192kbps", "audio_192", "mp3"):
        return (
            "bestaudio/best",
            [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ],
            True,
        )

    resolution_map = {
        "4k": 2160,
        "4k (2160p)": 2160,
        "2160p": 2160,
        "1440p": 1440,
        "2k": 1440,
        "1080p": 1080,
        "720p": 720,
        "480p": 480,
        "360p": 360,
    }
    if norm in resolution_map:
        h = resolution_map[norm]
        return f"bestvideo[height<={h}]+bestaudio/best[height<={h}]/best", [], False

    # Fallback: treat as explicit yt-dlp format_id
    return quality.strip(), [], False


def download(
    url: str,
    options: DownloadOptions,
    progress_callback: Optional[Callable[[DownloadProgress], None]] = None,
    cancel_flag: Optional[CancellationFlag | threading.Event | Callable[[], bool]] = None,
    task_id: str = "",
    ydl_factory: Optional[Callable[[dict[str, Any]], Any]] = None,
    auto_update_on_extractor_error: bool = True,
    updater_fn: Optional[Callable[[], UpdateResult]] = None,
) -> list[Path]:
    """Download a video or selected playlist items with progress, FFmpeg merge, and cancel/pause."""
    cleaned_url = validate_url(url)
    _check_cancellation(cancel_flag)

    output_dir = Path(options.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg_path = options.ffmpeg_location or resolve_ffmpeg_path()
    format_str, postprocessors, is_audio_only = build_format_selector(options.quality)

    requires_ffmpeg = (
        is_audio_only
        or options.embed_thumbnail
        or options.embed_subtitles
    )
    if requires_ffmpeg and ffmpeg_path is None:
        raise ClipDockError(
            code=ErrorCode.FFMPEG_MISSING,
            user_message=(
                "FFmpeg is required for MP3 conversion or embedding thumbnails/subtitles, "
                "but FFmpeg was not found."
            ),
            technical_detail="resolve_ffmpeg_path() returned None.",
        )

    factory = ydl_factory or _import_yt_dlp().YoutubeDL

    ydl_opts = _build_base_ydl_opts(
        cookies_from_browser=options.cookies_from_browser,
        ffmpeg_location=ffmpeg_path,
    )
    ydl_opts["format"] = format_str
    ydl_opts["outtmpl"] = str(output_dir / options.filename_template)
    ydl_opts["concurrent_fragment_downloads"] = max(1, int(options.concurrent_fragments))

    if not is_audio_only and ffmpeg_path is not None:
        ydl_opts["merge_output_format"] = options.merge_output_format

    if options.playlist_items:
        ydl_opts["playlist_items"] = ",".join(str(i) for i in options.playlist_items)

    pp_list = list(postprocessors)
    if options.embed_subtitles or options.write_subtitles:
        ydl_opts["writesubtitles"] = True
        ydl_opts["writeautomaticsub"] = True
        ydl_opts["subtitleslangs"] = options.subtitle_langs or ["en"]
        if options.embed_subtitles and not is_audio_only:
            pp_list.append({"key": "FFmpegEmbedSubtitle"})

    if options.embed_thumbnail:
        ydl_opts["writethumbnail"] = True
        pp_list.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})

    if pp_list:
        ydl_opts["postprocessors"] = pp_list

    downloaded_files: list[Path] = []
    seen_files: set[str] = set()

    def _record_file(path_str: Optional[str]) -> None:
        if not path_str:
            return
        resolved = str(Path(path_str))
        if resolved not in seen_files:
            seen_files.add(resolved)
            downloaded_files.append(Path(resolved))

    def _emit(progress: DownloadProgress) -> None:
        if progress_callback is not None:
            progress_callback(progress)

    def _progress_hook(data: dict[str, Any]) -> None:
        _check_cancellation(cancel_flag)
        status = str(data.get("status") or "downloading")
        downloaded = int(data.get("downloaded_bytes") or 0)
        total = data.get("total_bytes") or data.get("total_bytes_estimate")
        total_int = int(total) if isinstance(total, (int, float)) and total > 0 else None
        speed = float(data["speed"]) if isinstance(data.get("speed"), (int, float)) else None
        eta = int(data["eta"]) if isinstance(data.get("eta"), (int, float)) else None
        filename = data.get("filename")
        info_dict = data.get("info_dict") or {}

        if status == "finished":
            percent = 100.0
            _record_file(filename)
            mapped_status = "processing"
            msg = "Processing media..."
        elif status == "downloading":
            percent = (downloaded / total_int * 100.0) if total_int else 0.0
            percent = max(0.0, min(100.0, percent))
            mapped_status = "downloading"
            msg = "Downloading..."
        else:
            percent = 0.0
            mapped_status = status
            msg = ""

        _emit(
            DownloadProgress(
                task_id=task_id,
                status=mapped_status,
                percent=round(percent, 2),
                downloaded_bytes=downloaded,
                total_bytes=total_int,
                speed=speed,
                eta=eta,
                filename=str(filename) if filename else None,
                current_item_index=info_dict.get("playlist_index"),
                total_items=info_dict.get("n_entries"),
                message=msg,
            )
        )

    def _postprocessor_hook(data: dict[str, Any]) -> None:
        _check_cancellation(cancel_flag)
        status = str(data.get("status") or "")
        info_dict = data.get("info_dict") or {}
        filepath = info_dict.get("filepath")
        if status == "finished" and filepath:
            # Replace intermediate path if FFmpeg produced final merged/converted file
            final_path = Path(str(filepath))
            if final_path not in downloaded_files:
                downloaded_files.append(final_path)
            _emit(
                DownloadProgress(
                    task_id=task_id,
                    status="processing",
                    percent=100.0,
                    filename=str(final_path),
                    message=f"Finished {data.get('postprocessor', 'processing')}",
                )
            )

    ydl_opts["progress_hooks"] = [_progress_hook]
    ydl_opts["postprocessor_hooks"] = [_postprocessor_hook]

    max_attempts = 2 if auto_update_on_extractor_error else 1
    for attempt in range(max_attempts):
        try:
            with factory(ydl_opts) as ydl:
                ydl.download([cleaned_url])
            break
        except (DownloadCancelledError, DownloadPausedError):
            raise
        except Exception as exc:
            mapped = map_error(exc)
            if (
                attempt == 0
                and auto_update_on_extractor_error
                and mapped.recoverable_with_update
            ):
                _check_cancellation(cancel_flag)
                logger.info(
                    "Extractor error for %s (%s); triggering one-time yt-dlp update & retry.",
                    cleaned_url,
                    mapped.code.value,
                )
                _emit(
                    DownloadProgress(
                        task_id=task_id,
                        status="updating",
                        percent=0.0,
                        message="Extractor outdated — updating yt-dlp and retrying...",
                    )
                )
                update_runner = updater_fn or (lambda: update_yt_dlp(force=False))
                update_res = update_runner()
                if update_res.updated:
                    if ydl_factory is None:
                        factory = reload_yt_dlp_modules().YoutubeDL
                    continue
            logger.warning("download failed for %s: %s", cleaned_url, exc)
            raise mapped from exc

    # Prefer final files that actually exist if postprocessors ran, else return recorded list
    existing_final = [p for p in downloaded_files if p.exists()]
    final_list = existing_final if existing_final else downloaded_files

    _emit(
        DownloadProgress(
            task_id=task_id,
            status="completed",
            percent=100.0,
            filename=str(final_list[-1]) if final_list else None,
            message="Download completed",
        )
    )
    return final_list
