"""Data models and cancellation primitives for ClipDock."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


class CancellationFlag:
    """Thread-safe cancellation and pause signal for download tasks."""

    def __init__(self) -> None:
        self._cancel_event = threading.Event()
        self._pause_event = threading.Event()

    def cancel(self) -> None:
        """Signal that the task should be cancelled immediately."""
        self._cancel_event.set()

    def pause(self) -> None:
        """Signal that the task should pause (abort current transfer cleanly)."""
        self._pause_event.set()

    def resume(self) -> None:
        """Clear the pause flag so the task can be restarted."""
        self._pause_event.clear()

    def reset(self) -> None:
        """Reset both cancellation and pause flags."""
        self._cancel_event.clear()
        self._pause_event.clear()

    def is_cancelled(self) -> bool:
        """Return True if cancellation has been requested."""
        return self._cancel_event.is_set()

    def is_paused(self) -> bool:
        """Return True if pause has been requested."""
        return self._pause_event.is_set()


@dataclass(slots=True)
class FormatOption:
    """Represents a single downloadable media format returned by yt-dlp."""

    format_id: str
    ext: str
    resolution: str = "unknown"
    height: Optional[int] = None
    width: Optional[int] = None
    fps: Optional[float] = None
    vcodec: Optional[str] = None
    acodec: Optional[str] = None
    abr: Optional[float] = None
    tbr: Optional[float] = None
    filesize: Optional[int] = None
    has_video: bool = True
    has_audio: bool = True
    format_note: str = ""

    @property
    def quality_label(self) -> str:
        """Return a human-readable quality label for UI display."""
        if not self.has_video and self.has_audio:
            kbps = f"{int(round(self.abr))} kbps" if self.abr else "Audio"
            return f"Audio ({self.ext.upper()} {kbps})"
        if self.height:
            if self.height >= 2160:
                return f"4K ({self.height}p)"
            return f"{self.height}p"
        return self.resolution or self.format_id


@dataclass(slots=True)
class PlaylistEntry:
    """Represents a single entry inside a playlist or multi-video feed."""

    index: int
    id: str
    url: str
    title: str
    duration: Optional[int] = None
    uploader: Optional[str] = None
    thumbnail: Optional[str] = None
    selected: bool = True


@dataclass(slots=True)
class VideoInfo:
    """Metadata and available formats for a video URL or playlist."""

    id: str
    url: str
    title: str
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    uploader: Optional[str] = None
    extractor: str = ""
    is_playlist: bool = False
    playlist_title: Optional[str] = None
    playlist_count: int = 0
    entries: list[PlaylistEntry] = field(default_factory=list)
    formats: list[FormatOption] = field(default_factory=list)
    available_qualities: list[str] = field(default_factory=list)
    subtitles: list[str] = field(default_factory=list)


@dataclass(slots=True)
class DownloadOptions:
    """User-selected options controlling how a download is executed."""

    output_dir: Path
    quality: str = "best"
    filename_template: str = "%(title)s.%(ext)s"
    embed_thumbnail: bool = False
    embed_subtitles: bool = False
    write_subtitles: bool = False
    subtitle_langs: list[str] = field(default_factory=lambda: ["en"])
    cookies_from_browser: Optional[str] = None
    playlist_items: Optional[list[int]] = None
    concurrent_fragments: int = 4
    merge_output_format: str = "mp4"
    ffmpeg_location: Optional[Path] = None


@dataclass(slots=True)
class DownloadProgress:
    """Live progress snapshot emitted during a download."""

    task_id: str = ""
    status: str = "pending"
    percent: float = 0.0
    downloaded_bytes: int = 0
    total_bytes: Optional[int] = None
    speed: Optional[float] = None
    eta: Optional[int] = None
    filename: Optional[str] = None
    current_item_index: Optional[int] = None
    total_items: Optional[int] = None
    message: str = ""


@dataclass(slots=True)
class DownloadTask:
    """Tracks a queued, active, completed, or failed download job."""

    url: str
    options: DownloadOptions
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    title: str = ""
    thumbnail: Optional[str] = None
    status: str = "pending"
    progress: DownloadProgress = field(default_factory=DownloadProgress)
    output_path: Optional[Path] = None
    downloaded_files: list[Path] = field(default_factory=list)
    error: Optional[str] = None
    cancellation: CancellationFlag = field(default_factory=CancellationFlag)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        if not self.progress.task_id:
            self.progress.task_id = self.id
