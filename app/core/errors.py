"""User-friendly error definitions and yt-dlp error mapping for ClipDock."""

from __future__ import annotations

import re
from enum import Enum


class ErrorCode(str, Enum):
    """Categorized error codes for ClipDock operations."""

    INVALID_URL = "invalid_url"
    PRIVATE_OR_LOGIN_REQUIRED = "private_or_login_required"
    AGE_RESTRICTED = "age_restricted"
    GEO_BLOCKED = "geo_blocked"
    VIDEO_UNAVAILABLE = "video_unavailable"
    NETWORK_ERROR = "network_error"
    FFMPEG_MISSING = "ffmpeg_missing"
    EXTRACTOR_OUTDATED = "extractor_outdated"
    CANCELLED = "cancelled"
    PAUSED = "paused"
    UNKNOWN_ERROR = "unknown_error"


class ClipDockError(Exception):
    """Base application exception carrying a user-friendly explanation."""

    def __init__(
        self,
        code: ErrorCode,
        user_message: str,
        technical_detail: str = "",
        recoverable_with_update: bool = False,
    ) -> None:
        super().__init__(user_message)
        self.code = code
        self.user_message = user_message
        self.technical_detail = technical_detail
        self.recoverable_with_update = recoverable_with_update


class DownloadCancelledError(ClipDockError):
    """Raised when a download is cancelled by the user."""

    def __init__(self, detail: str = "Download cancelled by user.") -> None:
        super().__init__(
            code=ErrorCode.CANCELLED,
            user_message="Download cancelled.",
            technical_detail=detail,
            recoverable_with_update=False,
        )


class DownloadPausedError(ClipDockError):
    """Raised when a download is paused by the user."""

    def __init__(self, detail: str = "Download paused by user.") -> None:
        super().__init__(
            code=ErrorCode.PAUSED,
            user_message="Download paused.",
            technical_detail=detail,
            recoverable_with_update=False,
        )


_ERROR_RULES: list[tuple[ErrorCode, str, bool, tuple[re.Pattern[str], ...]]] = [
    (
        ErrorCode.FFMPEG_MISSING,
        (
            "FFmpeg is required to merge video/audio or convert to MP3, but it was not found. "
            "Please install FFmpeg or let ClipDock download it from Settings."
        ),
        False,
        (
            re.compile(r"ffmpeg\s+(is\s+)?not\s+(installed|found)", re.I),
            re.compile(r"ffprobe\s+(and|or)\s+ffmpeg", re.I),
            re.compile(r"postprocessing:\s*ffmpeg", re.I),
            re.compile(r"you have requested merging of multiple formats but ffmpeg", re.I),
        ),
    ),
    (
        ErrorCode.AGE_RESTRICTED,
        (
            "This video is age-restricted. Try selecting your browser in "
            "Settings -> Cookies from Browser (where you are signed in) and retry."
        ),
        False,
        (
            re.compile(r"sign in to confirm your age", re.I),
            re.compile(r"age[- ]restricted", re.I),
            re.compile(r"confirm your age", re.I),
        ),
    ),
    (
        ErrorCode.PRIVATE_OR_LOGIN_REQUIRED,
        (
            "This video is private or requires login. If you have access in your browser, "
            "enable 'Cookies from Browser' in Settings and try again."
        ),
        False,
        (
            re.compile(r"private video", re.I),
            re.compile(r"this video is private", re.I),
            re.compile(r"sign in to confirm you.?re not a bot", re.I),
            re.compile(r"login required|requires authentication|must be logged in", re.I),
            re.compile(r"members[- ]only|join this channel", re.I),
            re.compile(r"http error 401|unauthorized", re.I),
            re.compile(r"cookies are required|requested format is not available.*sign in", re.I),
        ),
    ),
    (
        ErrorCode.GEO_BLOCKED,
        (
            "This video is blocked or not available in your country/region "
            "by the uploader or platform."
        ),
        False,
        (
            re.compile(r"geo[- ]?blocked|geo[- ]?restricted", re.I),
            re.compile(r"not available in your country", re.I),
            re.compile(r"uploader has not made this video available in your country", re.I),
            re.compile(r"blocked it in your country", re.I),
        ),
    ),
    (
        ErrorCode.VIDEO_UNAVAILABLE,
        (
            "This video is unavailable — it may have been deleted, removed for copyright, "
            "or the link may have expired."
        ),
        False,
        (
            re.compile(r"video unavailable", re.I),
            re.compile(r"has been removed|was deleted|no longer available", re.I),
            re.compile(r"account associated with this video has been terminated", re.I),
            re.compile(r"copyright claim|terms of service", re.I),
            re.compile(r"http error 404|404 not found|410 gone", re.I),
        ),
    ),
    (
        ErrorCode.EXTRACTOR_OUTDATED,
        (
            "The site changed its video format and the download engine needs an update. "
            "ClipDock can update the engine automatically and retry."
        ),
        True,
        (
            re.compile(r"unable to extract", re.I),
            re.compile(r"http error 403|403:\s*forbidden", re.I),
            re.compile(r"signature extraction failed|nsig extraction failed", re.I),
            re.compile(r"please report this issue on\s+https://github\.com/yt-dlp", re.I),
            re.compile(r"extractor error|unsupported url", re.I),
        ),
    ),
    (
        ErrorCode.INVALID_URL,
        (
            "That doesn't look like a supported media URL. "
            "Please paste a valid video or playlist link (including https://)."
        ),
        False,
        (
            re.compile(r"is not a valid url", re.I),
            re.compile(r"invalid url", re.I),
            re.compile(r"no video formats found", re.I),
            re.compile(r"unsupported url", re.I),
        ),
    ),
    (
        ErrorCode.NETWORK_ERROR,
        (
            "A network error occurred while connecting to the site. "
            "Check your internet connection or VPN and try again."
        ),
        False,
        (
            re.compile(r"getaddrinfo failed|name resolution|temporary failure in name resolution", re.I),
            re.compile(r"timed out|timeout|read operation timed out", re.I),
            re.compile(r"connection refused|connection reset|connection aborted", re.I),
            re.compile(r"unable to download webpage|network is unreachable", re.I),
            re.compile(r"sslerror|certificate verify failed|max retries exceeded", re.I),
            re.compile(r"http error 50[0234]|http error 429|too many requests", re.I),
        ),
    ),
]


def is_extractor_error(detail: str) -> bool:
    """Return True if the raw error text looks like an outdated extractor / HTTP 403 failure."""
    text = detail or ""
    for code, _msg, recoverable, patterns in _ERROR_RULES:
        if code == ErrorCode.EXTRACTOR_OUTDATED and recoverable:
            if any(p.search(text) for p in patterns):
                return True
    return False


def map_error(exc: BaseException | str) -> ClipDockError:
    """Map a raw yt-dlp/Python exception or message into a friendly ClipDockError."""
    if isinstance(exc, ClipDockError):
        return exc

    raw = str(exc).strip() if exc is not None else ""
    cleaned = re.sub(r"^ERROR:\s*", "", raw, flags=re.I)

    # Check explicit extractor patterns before generic INVALID_URL if both appear
    for code, user_msg, recoverable, patterns in _ERROR_RULES:
        for pattern in patterns:
            if pattern.search(cleaned):
                return ClipDockError(
                    code=code,
                    user_message=user_msg,
                    technical_detail=raw,
                    recoverable_with_update=recoverable,
                )

    return ClipDockError(
        code=ErrorCode.UNKNOWN_ERROR,
        user_message=(
            "Something went wrong while processing this video. "
            "Check the details or try updating the engine in Settings."
        ),
        technical_detail=raw,
        recoverable_with_update=False,
    )
