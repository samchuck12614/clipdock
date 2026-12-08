"""Qt worker runnables and concurrent download queue manager."""

from __future__ import annotations

import logging
import urllib.request
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal

from app.core.engine import download, fetch_info
from app.core.errors import (
    ClipDockError,
    DownloadCancelledError,
    DownloadPausedError,
    map_error,
)
from app.core.history import HistoryStore
from app.core.models import (
    DownloadOptions,
    DownloadProgress,
    DownloadTask,
    VideoInfo,
)
from app.core.updater import (
    FFmpegInstallResult,
    UpdateCheckResult,
    UpdateResult,
    check_yt_dlp_update,
    download_ffmpeg,
    update_yt_dlp,
)

logger = logging.getLogger("clipdock.ui.workers")

_THUMB_CACHE: dict[str, bytes] = {}


class FetchInfoSignals(QObject):
    """Signals emitted by FetchInfoWorker."""

    finished = Signal(list)  # list[VideoInfo]
    failed = Signal(object)  # ClipDockError
    progress = Signal(int, int)  # completed, total


class FetchInfoWorker(QRunnable):
    """Background worker fetching VideoInfo for one or more URLs."""

    def __init__(
        self,
        urls: list[str],
        cookies_from_browser: Optional[str] = None,
    ) -> None:
        super().__init__()
        self.urls = urls
        self.cookies_from_browser = cookies_from_browser
        self.signals = FetchInfoSignals()

    def run(self) -> None:
        results: list[VideoInfo] = []
        total = len(self.urls)
        try:
            for idx, url in enumerate(self.urls, start=1):
                info = fetch_info(url, cookies_from_browser=self.cookies_from_browser)
                results.append(info)
                self.signals.progress.emit(idx, total)
            self.signals.finished.emit(results)
        except ClipDockError as err:
            self.signals.failed.emit(err)
        except Exception as exc:
            self.signals.failed.emit(map_error(exc))


class ThumbnailSignals(QObject):
    """Signals emitted by ThumbnailWorker."""

    loaded = Signal(str, bytes)


class ThumbnailWorker(QRunnable):
    """Fetches thumbnail bytes asynchronously without blocking the UI thread."""

    def __init__(self, url: str) -> None:
        super().__init__()
        self.url = url
        self.signals = ThumbnailSignals()

    def run(self) -> None:
        if not self.url:
            return
        cached = _THUMB_CACHE.get(self.url)
        if cached:
            self.signals.loaded.emit(self.url, cached)
            return
        try:
            req = urllib.request.Request(
                self.url,
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
            )
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                data = resp.read(5 * 1024 * 1024)
            if data:
                if len(_THUMB_CACHE) > 150:
                    _THUMB_CACHE.clear()
                _THUMB_CACHE[self.url] = data
                self.signals.loaded.emit(self.url, data)
        except Exception:
            pass


class DownloadWorkerSignals(QObject):
    """Signals emitted by DownloadWorker."""

    progress_updated = Signal(str, object)  # task_id, DownloadProgress
    completed = Signal(str, list)  # task_id, list[Path]
    paused = Signal(str)
    cancelled = Signal(str)
    failed = Signal(str, object)  # task_id, ClipDockError


class DownloadWorker(QRunnable):
    """Runs a single DownloadTask inside the Qt thread pool."""

    def __init__(self, task: DownloadTask) -> None:
        super().__init__()
        self.task = task
        self.signals = DownloadWorkerSignals()

    def run(self) -> None:
        try:
            files = download(
                url=self.task.url,
                options=self.task.options,
                progress_callback=lambda p: self.signals.progress_updated.emit(self.task.id, p),
                cancel_flag=self.task.cancellation,
                task_id=self.task.id,
            )
            self.signals.completed.emit(self.task.id, files)
        except DownloadPausedError:
            self.signals.paused.emit(self.task.id)
        except DownloadCancelledError:
            self.signals.cancelled.emit(self.task.id)
        except ClipDockError as err:
            self.signals.failed.emit(self.task.id, err)
        except Exception as exc:
            self.signals.failed.emit(self.task.id, map_error(exc))


class UpdateWorkerSignals(QObject):
    """Signals emitted by EngineUpdateWorker."""

    finished = Signal(object)  # UpdateCheckResult | UpdateResult


class EngineUpdateWorker(QRunnable):
    """Runs yt-dlp check/update on a background thread."""

    def __init__(self, check_only: bool = False, force: bool = False) -> None:
        super().__init__()
        self.check_only = check_only
        self.force = force
        self.signals = UpdateWorkerSignals()

    def run(self) -> None:
        result: UpdateCheckResult | UpdateResult
        if self.check_only:
            result = check_yt_dlp_update()
        else:
            result = update_yt_dlp(force=self.force)
        self.signals.finished.emit(result)


class FFmpegWorkerSignals(QObject):
    """Signals emitted by FFmpegDownloadWorker."""

    progress = Signal(int, object, float, str)  # downloaded, total, percent, label
    finished = Signal(object)  # FFmpegInstallResult


class FFmpegDownloadWorker(QRunnable):
    """Downloads and installs FFmpeg in the background with progress callbacks."""

    def __init__(self) -> None:
        super().__init__()
        self.signals = FFmpegWorkerSignals()

    def run(self) -> None:
        res: FFmpegInstallResult = download_ffmpeg(
            progress_callback=lambda d, t, p, lbl: self.signals.progress.emit(d, t, p, lbl)
        )
        self.signals.finished.emit(res)


class DownloadQueueManager(QObject):
    """Manages concurrent downloads, pause/resume/cancel/retry, and history recording."""

    task_added = Signal(object)  # DownloadTask
    task_updated = Signal(object)  # DownloadTask
    task_removed = Signal(str)  # task_id
    task_completed = Signal(object)  # DownloadTask
    task_failed = Signal(object, str)  # DownloadTask, error message
    queue_counts_changed = Signal(int, int)  # active_count, total_count

    def __init__(
        self,
        history_store: HistoryStore,
        max_concurrent: int = 2,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._history = history_store
        self._max_concurrent = max(1, min(5, max_concurrent))
        self._pool = QThreadPool.globalInstance()
        self._tasks: dict[str, DownloadTask] = {}
        self._order: list[str] = []
        self._active_workers: dict[str, DownloadWorker] = {}

    @property
    def max_concurrent(self) -> int:
        """Maximum number of simultaneous active downloads."""
        return self._max_concurrent

    def set_max_concurrent(self, count: int) -> None:
        """Update concurrency limit and immediately schedule waiting tasks."""
        self._max_concurrent = max(1, min(5, int(count)))
        self._schedule_next()

    def tasks(self) -> list[DownloadTask]:
        """Return tasks in insertion order."""
        return [self._tasks[tid] for tid in self._order if tid in self._tasks]

    def enqueue(
        self,
        url: str,
        options: DownloadOptions,
        title: str = "",
        thumbnail: Optional[str] = None,
    ) -> DownloadTask:
        """Create and queue a new DownloadTask."""
        task = DownloadTask(
            url=url,
            options=options,
            title=title or url,
            thumbnail=thumbnail,
            status="pending",
        )
        self._tasks[task.id] = task
        self._order.append(task.id)
        self.task_added.emit(task)
        self._emit_counts()
        self._schedule_next()
        return task

    def pause_task(self, task_id: str) -> None:
        """Pause a pending or active download task."""
        task = self._tasks.get(task_id)
        if not task:
            return
        if task.status in ("pending", "downloading", "updating", "processing"):
            task.cancellation.pause()
            if task.status == "pending":
                task.status = "paused"
                task.progress.status = "paused"
                self.task_updated.emit(task)
                self._emit_counts()

    def resume_task(self, task_id: str) -> None:
        """Resume a paused or failed task."""
        task = self._tasks.get(task_id)
        if not task or task.status not in ("paused", "error", "cancelled"):
            return
        task.cancellation.reset()
        task.error = None
        task.status = "pending"
        task.progress.status = "pending"
        self.task_updated.emit(task)
        self._emit_counts()
        self._schedule_next()

    def cancel_task(self, task_id: str) -> None:
        """Cancel a task cleanly."""
        task = self._tasks.get(task_id)
        if not task:
            return
        task.cancellation.cancel()
        if task.status in ("pending", "paused"):
            task.status = "cancelled"
            task.progress.status = "cancelled"
            self.task_updated.emit(task)
            self._emit_counts()

    def remove_task(self, task_id: str) -> None:
        """Cancel if running and remove a task from the queue list."""
        task = self._tasks.get(task_id)
        if not task:
            return
        if task_id in self._active_workers:
            task.cancellation.cancel()
        self._tasks.pop(task_id, None)
        if task_id in self._order:
            self._order.remove(task_id)
        self.task_removed.emit(task_id)
        self._emit_counts()

    def pause_all(self) -> None:
        """Pause every active or pending task."""
        for tid in list(self._order):
            self.pause_task(tid)

    def resume_all(self) -> None:
        """Resume every paused task."""
        for tid in list(self._order):
            task = self._tasks.get(tid)
            if task and task.status == "paused":
                self.resume_task(tid)

    def clear_completed(self) -> None:
        """Remove completed and cancelled items from the queue list."""
        to_remove = [
            tid
            for tid in self._order
            if self._tasks.get(tid) and self._tasks[tid].status in ("completed", "cancelled")
        ]
        for tid in to_remove:
            self.remove_task(tid)

    def total_speed(self) -> float:
        """Return aggregate speed in bytes/sec across active tasks."""
        total = 0.0
        for tid in self._active_workers:
            task = self._tasks.get(tid)
            if task and task.progress.speed:
                total += task.progress.speed
        return total

    def _schedule_next(self) -> None:
        while len(self._active_workers) < self._max_concurrent:
            next_task = next(
                (
                    self._tasks[tid]
                    for tid in self._order
                    if tid in self._tasks
                    and self._tasks[tid].status == "pending"
                    and tid not in self._active_workers
                ),
                None,
            )
            if next_task is None:
                break
            self._start_task(next_task)
        self._emit_counts()

    def _start_task(self, task: DownloadTask) -> None:
        task.status = "downloading"
        task.progress.status = "downloading"
        worker = DownloadWorker(task)
        self._active_workers[task.id] = worker

        worker.signals.progress_updated.connect(self._on_progress)
        worker.signals.completed.connect(self._on_completed)
        worker.signals.paused.connect(self._on_paused)
        worker.signals.cancelled.connect(self._on_cancelled)
        worker.signals.failed.connect(self._on_failed)

        self.task_updated.emit(task)
        self._pool.start(worker)

    def _on_progress(self, task_id: str, progress: DownloadProgress) -> None:
        task = self._tasks.get(task_id)
        if not task:
            return
        task.progress = progress
        if progress.status in ("downloading", "processing", "updating"):
            task.status = progress.status
        self.task_updated.emit(task)

    def _on_completed(self, task_id: str, files: list[Path]) -> None:
        self._active_workers.pop(task_id, None)
        task = self._tasks.get(task_id)
        if task:
            task.status = "completed"
            task.progress.status = "completed"
            task.progress.percent = 100.0
            task.downloaded_files = files
            if files:
                task.output_path = files[-1]
                try:
                    size = files[-1].stat().st_size if files[-1].exists() else None
                except OSError:
                    size = None
                self._history.add(
                    url=task.url,
                    title=task.title or files[-1].stem,
                    file_path=str(files[-1]),
                    quality=task.options.quality,
                    thumbnail=task.thumbnail or "",
                    filesize=size,
                )
            self.task_updated.emit(task)
            self.task_completed.emit(task)
        self._schedule_next()

    def _on_paused(self, task_id: str) -> None:
        self._active_workers.pop(task_id, None)
        task = self._tasks.get(task_id)
        if task:
            task.status = "paused"
            task.progress.status = "paused"
            self.task_updated.emit(task)
        self._schedule_next()

    def _on_cancelled(self, task_id: str) -> None:
        self._active_workers.pop(task_id, None)
        task = self._tasks.get(task_id)
        if task:
            task.status = "cancelled"
            task.progress.status = "cancelled"
            self.task_updated.emit(task)
        self._schedule_next()

    def _on_failed(self, task_id: str, err: ClipDockError) -> None:
        self._active_workers.pop(task_id, None)
        task = self._tasks.get(task_id)
        if task:
            task.status = "error"
            task.progress.status = "error"
            task.error = err.user_message
            self.task_updated.emit(task)
            self.task_failed.emit(task, err.user_message)
        self._schedule_next()

    def _emit_counts(self) -> None:
        active = sum(
            1
            for t in self._tasks.values()
            if t.status in ("pending", "downloading", "processing", "updating")
        )
        self.queue_counts_changed.emit(active, len(self._tasks))
