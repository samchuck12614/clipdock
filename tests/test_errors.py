"""Unit tests for user-friendly error mapping in app.core.errors."""

from __future__ import annotations

import pytest

from app.core.errors import (
    ClipDockError,
    DownloadCancelledError,
    DownloadPausedError,
    ErrorCode,
    is_extractor_error,
    map_error,
)


@pytest.mark.parametrize(
    ("raw_message", "expected_code", "expected_recoverable"),
    [
        ("ERROR: 'not-a-url' is not a valid URL.", ErrorCode.INVALID_URL, False),
        ("ERROR: [generic] Unsupported URL: https://example.com/x", ErrorCode.EXTRACTOR_OUTDATED, True),
        ("ERROR: [youtube] abc: Private video. Sign in if you've been granted access", ErrorCode.PRIVATE_OR_LOGIN_REQUIRED, False),
        ("ERROR: Sign in to confirm you're not a bot", ErrorCode.PRIVATE_OR_LOGIN_REQUIRED, False),
        ("ERROR: Sign in to confirm your age. This video may be inappropriate", ErrorCode.AGE_RESTRICTED, False),
        ("ERROR: This video is age-restricted and only available on YouTube", ErrorCode.AGE_RESTRICTED, False),
        ("ERROR: The uploader has not made this video available in your country", ErrorCode.GEO_BLOCKED, False),
        ("ERROR: Video unavailable. This video has been removed by the uploader", ErrorCode.VIDEO_UNAVAILABLE, False),
        ("ERROR: HTTP Error 404: Not Found", ErrorCode.VIDEO_UNAVAILABLE, False),
        ("ERROR: Unable to download webpage: <urlopen error [Errno 11001] getaddrinfo failed>", ErrorCode.NETWORK_ERROR, False),
        ("ERROR: Read operation timed out", ErrorCode.NETWORK_ERROR, False),
        ("ERROR: You have requested merging of multiple formats but ffmpeg is not installed", ErrorCode.FFMPEG_MISSING, False),
        ("ERROR: ffprobe and ffmpeg not found. Please install one.", ErrorCode.FFMPEG_MISSING, False),
        ("ERROR: Unable to extract uploader id; please report this issue on https://github.com/yt-dlp/yt-dlp", ErrorCode.EXTRACTOR_OUTDATED, True),
        ("ERROR: unable to download video data: HTTP Error 403: Forbidden", ErrorCode.EXTRACTOR_OUTDATED, True),
        ("Some completely unexpected failure xyz", ErrorCode.UNKNOWN_ERROR, False),
    ],
)
def test_map_error_categories(
    raw_message: str,
    expected_code: ErrorCode,
    expected_recoverable: bool,
) -> None:
    err = map_error(Exception(raw_message))
    assert isinstance(err, ClipDockError)
    assert err.code == expected_code
    assert err.recoverable_with_update is expected_recoverable
    assert err.user_message
    assert raw_message in err.technical_detail


def test_map_error_preserves_existing_clipdock_error() -> None:
    original = DownloadCancelledError()
    assert map_error(original) is original

    paused = DownloadPausedError()
    assert map_error(paused) is paused


def test_is_extractor_error_helper() -> None:
    assert is_extractor_error("Unable to extract video data") is True
    assert is_extractor_error("HTTP Error 403: Forbidden") is True
    assert is_extractor_error("Private video") is False
