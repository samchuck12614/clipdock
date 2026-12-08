"""Unit tests for ClipDock core engine (fetch_info, download, formats, cancel/pause)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from app.core.engine import (
    DEFAULT_USER_AGENT,
    build_format_selector,
    download,
    fetch_info,
    parse_batch_urls,
    validate_url,
)
from app.core.errors import (
    ClipDockError,
    DownloadCancelledError,
    DownloadPausedError,
    ErrorCode,
)
from app.core.models import CancellationFlag, DownloadOptions, DownloadProgress
from app.core.updater import UpdateResult


class FakeYoutubeDL:
    """In-memory mock replacement for yt_dlp.YoutubeDL."""

    def __init__(
        self,
        opts: dict[str, Any],
        *,
        info_result: dict[str, Any] | None = None,
        extract_exc: Exception | None = None,
        download_exc: Exception | None = None,
        progress_events: list[dict[str, Any]] | None = None,
        postprocessor_events: list[dict[str, Any]] | None = None,
        create_output_file: Path | None = None,
    ) -> None:
        self.opts = opts
        self._info_result = info_result
        self._extract_exc = extract_exc
        self._download_exc = download_exc
        self._progress_events = progress_events or []
        self._postprocessor_events = postprocessor_events or []
        self._create_output_file = create_output_file

    def __enter__(self) -> FakeYoutubeDL:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None

    def extract_info(self, url: str, download: bool = False) -> dict[str, Any]:
        if self._extract_exc is not None:
            raise self._extract_exc
        assert download is False
        return self._info_result or {}

    def download(self, urls: list[str]) -> int:
        if self._download_exc is not None:
            raise self._download_exc
        if self._create_output_file is not None:
            self._create_output_file.parent.mkdir(parents=True, exist_ok=True)
            self._create_output_file.write_bytes(b"fake-media")
        for event in self._progress_events:
            for hook in self.opts.get("progress_hooks", []):
                hook(event)
        for event in self._postprocessor_events:
            for hook in self.opts.get("postprocessor_hooks", []):
                hook(event)
        return 0


def test_validate_url() -> None:
    assert validate_url("  https://www.youtube.com/watch?v=dQw4w9WgXcQ ") == (
        "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
    )
    with pytest.raises(ClipDockError) as exc_info:
        validate_url("")
    assert exc_info.value.code == ErrorCode.INVALID_URL

    with pytest.raises(ClipDockError) as exc_info2:
        validate_url("not-a-valid-url")
    assert exc_info2.value.code == ErrorCode.INVALID_URL


def test_parse_batch_urls() -> None:
    raw = """
    # Comment line
    https://youtube.com/watch?v=1
    https://youtube.com/watch?v=2, https://youtube.com/watch?v=1
    https://vimeo.com/3
    """
    assert parse_batch_urls(raw) == [
        "https://youtube.com/watch?v=1",
        "https://youtube.com/watch?v=2",
        "https://vimeo.com/3",
    ]


@pytest.mark.parametrize(
    ("quality", "expected_prefix", "expected_audio"),
    [
        ("best", "bestvideo+bestaudio/best", False),
        ("4K (2160p)", "bestvideo[height<=2160]+bestaudio", False),
        ("1440p", "bestvideo[height<=1440]+bestaudio", False),
        ("1080p", "bestvideo[height<=1080]+bestaudio", False),
        ("720p", "bestvideo[height<=720]+bestaudio", False),
        ("480p", "bestvideo[height<=480]+bestaudio", False),
        ("360p", "bestvideo[height<=360]+bestaudio", False),
        ("MP3 (320 kbps)", "bestaudio/best", True),
        ("mp3_192", "bestaudio/best", True),
    ],
)
def test_build_format_selector(
    quality: str, expected_prefix: str, expected_audio: bool
) -> None:
    fmt, pps, is_audio = build_format_selector(quality)
    assert fmt.startswith(expected_prefix)
    assert is_audio is expected_audio
    if is_audio:
        assert pps and pps[0]["key"] == "FFmpegExtractAudio"


def test_fetch_info_single_video() -> None:
    captured_opts: list[dict[str, Any]] = []
    raw_info = {
        "id": "vid123",
        "webpage_url": "https://www.youtube.com/watch?v=vid123",
        "title": "Demo Clip",
        "thumbnail": "https://img.example.com/thumb.jpg",
        "duration": 125,
        "uploader": "Sam",
        "extractor_key": "Youtube",
        "subtitles": {"en": [], "es": []},
        "formats": [
            {"format_id": "140", "ext": "m4a", "vcodec": "none", "acodec": "mp4a", "abr": 128},
            {"format_id": "136", "ext": "mp4", "width": 1280, "height": 720, "vcodec": "avc1", "acodec": "none", "filesize_approx": 5000000},
            {"format_id": "137", "ext": "mp4", "width": 1920, "height": 1080, "vcodec": "avc1", "acodec": "none", "filesize": 12000000},
        ],
    }

    def factory(opts: dict[str, Any]) -> FakeYoutubeDL:
        captured_opts.append(opts)
        return FakeYoutubeDL(opts, info_result=raw_info)

    info = fetch_info(
        "https://www.youtube.com/watch?v=vid123",
        cookies_from_browser="chrome",
        ydl_factory=factory,
    )
    assert info.id == "vid123"
    assert info.title == "Demo Clip"
    assert info.uploader == "Sam"
    assert info.duration == 125
    assert info.is_playlist is False
    assert len(info.formats) == 3
    assert "1080p" in info.available_qualities
    assert "4K (2160p)" not in info.available_qualities
    assert "MP3 (320 kbps)" in info.available_qualities
    assert info.subtitles == ["en", "es"]
    assert captured_opts[0]["cookiesfrombrowser"] == ("chrome",)
    assert captured_opts[0]["http_headers"]["User-Agent"] == DEFAULT_USER_AGENT


def test_fetch_info_playlist() -> None:
    raw_playlist = {
        "_type": "playlist",
        "id": "pl_1",
        "title": "My Playlist",
        "uploader": "Channel X",
        "extractor_key": "YoutubeTab",
        "entries": [
            {"id": "v1", "title": "First", "duration": 60},
            {"id": "v2", "title": "Second", "url": "https://www.youtube.com/watch?v=v2", "duration": 90},
        ],
    }

    info = fetch_info(
        "https://www.youtube.com/playlist?list=pl_1",
        ydl_factory=lambda opts: FakeYoutubeDL(opts, info_result=raw_playlist),
    )
    assert info.is_playlist is True
    assert info.playlist_count == 2
    assert info.entries[0].index == 1
    assert info.entries[0].url == "https://www.youtube.com/watch?v=v1"
    assert info.entries[1].index == 2


def test_download_success_and_progress(tmp_path: Path) -> None:
    final_file = tmp_path / "Demo Clip.mp4"
    captured_opts: list[dict[str, Any]] = []
    progress_updates: list[DownloadProgress] = []

    events = [
        {
            "status": "downloading",
            "downloaded_bytes": 500,
            "total_bytes": 1000,
            "speed": 250.0,
            "eta": 2,
            "filename": str(tmp_path / "Demo Clip.f137.mp4"),
            "info_dict": {},
        },
        {
            "status": "finished",
            "downloaded_bytes": 1000,
            "total_bytes": 1000,
            "filename": str(tmp_path / "Demo Clip.f137.mp4"),
            "info_dict": {},
        },
    ]
    pp_events = [
        {
            "status": "finished",
            "postprocessor": "Merger",
            "info_dict": {"filepath": str(final_file)},
        }
    ]

    def factory(opts: dict[str, Any]) -> FakeYoutubeDL:
        captured_opts.append(opts)
        return FakeYoutubeDL(
            opts,
            progress_events=events,
            postprocessor_events=pp_events,
            create_output_file=final_file,
        )

    opts = DownloadOptions(
        output_dir=tmp_path,
        quality="1080p",
        embed_thumbnail=True,
        embed_subtitles=True,
        playlist_items=[1, 3],
        ffmpeg_location=tmp_path / "ffmpeg.exe",
    )

    files = download(
        "https://www.youtube.com/watch?v=vid123",
        opts,
        progress_callback=progress_updates.append,
        task_id="task-1",
        ydl_factory=factory,
    )

    assert files == [final_file]
    assert captured_opts[0]["playlist_items"] == "1,3"
    assert captured_opts[0]["writesubtitles"] is True
    assert captured_opts[0]["writethumbnail"] is True
    assert captured_opts[0]["retries"] == 5
    assert captured_opts[0]["fragment_retries"] == 5
    assert [p.status for p in progress_updates] == [
        "downloading",
        "processing",
        "processing",
        "completed",
    ]
    assert progress_updates[0].percent == 50.0
    assert progress_updates[-1].percent == 100.0


def test_download_cancel_and_pause_mid_transfer(tmp_path: Path) -> None:
    flag = CancellationFlag()

    def factory(opts: dict[str, Any]) -> FakeYoutubeDL:
        def trigger_cancel_then_hook(event: dict[str, Any]) -> None:
            flag.cancel()
            for hook in opts["progress_hooks"]:
                hook(event)

        fake = FakeYoutubeDL(opts, progress_events=[{"status": "downloading", "downloaded_bytes": 10}])
        fake.download = lambda urls: trigger_cancel_then_hook(fake._progress_events[0])  # type: ignore[method-assign]
        return fake

    with pytest.raises(DownloadCancelledError):
        download(
            "https://www.youtube.com/watch?v=vid123",
            DownloadOptions(output_dir=tmp_path, ffmpeg_location=tmp_path / "ffmpeg.exe"),
            cancel_flag=flag,
            ydl_factory=factory,
        )

    flag.reset()
    flag.pause()
    with pytest.raises(DownloadPausedError):
        download(
            "https://www.youtube.com/watch?v=vid123",
            DownloadOptions(output_dir=tmp_path, ffmpeg_location=tmp_path / "ffmpeg.exe"),
            cancel_flag=flag,
            ydl_factory=factory,
        )


def test_download_requires_ffmpeg_for_mp3(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.core.engine.resolve_ffmpeg_path", lambda: None)
    with pytest.raises(ClipDockError) as exc_info:
        download(
            "https://www.youtube.com/watch?v=vid123",
            DownloadOptions(output_dir=tmp_path, quality="MP3 (320 kbps)"),
        )
    assert exc_info.value.code == ErrorCode.FFMPEG_MISSING


def test_download_maps_extractor_403_error(tmp_path: Path) -> None:
    def factory(opts: dict[str, Any]) -> FakeYoutubeDL:
        return FakeYoutubeDL(opts, download_exc=RuntimeError("HTTP Error 403: Forbidden"))

    with pytest.raises(ClipDockError) as exc_info:
        download(
            "https://www.youtube.com/watch?v=vid123",
            DownloadOptions(output_dir=tmp_path, ffmpeg_location=tmp_path / "ffmpeg.exe"),
            ydl_factory=factory,
            auto_update_on_extractor_error=False,
        )
    assert exc_info.value.code == ErrorCode.EXTRACTOR_OUTDATED
    assert exc_info.value.recoverable_with_update is True


def test_download_auto_updates_and_retries_once_on_extractor_error(tmp_path: Path) -> None:
    final_file = tmp_path / "Recovered.mp4"
    attempts = {"count": 0}
    update_calls = {"count": 0}
    statuses: list[str] = []

    def factory(opts: dict[str, Any]) -> FakeYoutubeDL:
        attempts["count"] += 1
        if attempts["count"] == 1:
            return FakeYoutubeDL(opts, download_exc=RuntimeError("Unable to extract video data"))
        return FakeYoutubeDL(
            opts,
            progress_events=[
                {
                    "status": "finished",
                    "downloaded_bytes": 100,
                    "total_bytes": 100,
                    "filename": str(final_file),
                    "info_dict": {},
                }
            ],
            create_output_file=final_file,
        )

    def fake_updater() -> UpdateResult:
        update_calls["count"] += 1
        return UpdateResult(
            updated=True,
            previous_version="2026.11.01",
            new_version="2026.12.01",
            message="Updated",
        )

    files = download(
        "https://www.youtube.com/watch?v=vid123",
        DownloadOptions(output_dir=tmp_path, ffmpeg_location=tmp_path / "ffmpeg.exe"),
        progress_callback=lambda p: statuses.append(p.status),
        ydl_factory=factory,
        auto_update_on_extractor_error=True,
        updater_fn=fake_updater,
    )

    assert files == [final_file]
    assert attempts["count"] == 2
    assert update_calls["count"] == 1
    assert "updating" in statuses


def test_download_extractor_error_retries_at_most_once(tmp_path: Path) -> None:
    attempts = {"count": 0}
    update_calls = {"count": 0}

    def factory(opts: dict[str, Any]) -> FakeYoutubeDL:
        attempts["count"] += 1
        return FakeYoutubeDL(opts, download_exc=RuntimeError("HTTP Error 403: Forbidden"))

    def fake_updater() -> UpdateResult:
        update_calls["count"] += 1
        return UpdateResult(
            updated=True,
            previous_version="2026.11.01",
            new_version="2026.12.01",
        )

    with pytest.raises(ClipDockError) as exc_info:
        download(
            "https://www.youtube.com/watch?v=vid123",
            DownloadOptions(output_dir=tmp_path, ffmpeg_location=tmp_path / "ffmpeg.exe"),
            ydl_factory=factory,
            auto_update_on_extractor_error=True,
            updater_fn=fake_updater,
        )

    assert exc_info.value.code == ErrorCode.EXTRACTOR_OUTDATED
    assert attempts["count"] == 2
    assert update_calls["count"] == 1


def test_real_yt_dlp_library_importable(tmp_path: Path) -> None:
    import yt_dlp  # type: ignore[import-untyped]
    from yt_dlp.postprocessor import get_postprocessor  # type: ignore[import-untyped]

    assert hasattr(yt_dlp, "YoutubeDL")
    assert get_postprocessor("FFmpegExtractAudio").__name__ == "FFmpegExtractAudioPP"
    assert get_postprocessor("FFmpegEmbedSubtitle").__name__ == "FFmpegEmbedSubtitlePP"
    assert get_postprocessor("EmbedThumbnail").__name__ == "EmbedThumbnailPP"

    with yt_dlp.YoutubeDL(
        {
            "quiet": True,
            "writethumbnail": True,
            "writesubtitles": True,
            "postprocessors": [
                {"key": "FFmpegEmbedSubtitle"},
                {"key": "EmbedThumbnail", "already_have_thumbnail": False},
            ],
        }
    ) as ydl:
        assert ydl is not None

    with yt_dlp.YoutubeDL(
        {
            "quiet": True,
            "postprocessors": [
                {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"},
                {"key": "EmbedThumbnail", "already_have_thumbnail": False},
            ],
        }
    ) as ydl_mp3:
        assert ydl_mp3 is not None

