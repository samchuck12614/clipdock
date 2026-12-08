"""Auto-updater for yt-dlp (in %APPDATA%/ClipDock/engine) and FFmpeg (in %APPDATA%/ClipDock/bin)."""

from __future__ import annotations

import importlib
import importlib.util
import io
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Optional

from app import __version__ as APP_VERSION
from app.core.errors import DownloadCancelledError
from app.core.models import CancellationFlag
from app.core.settings import get_bin_dir, get_engine_dir

logger = logging.getLogger("clipdock.updater")

YTDLP_RELEASES_API = "https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest"
FFMPEG_RELEASES_API = "https://api.github.com/repos/yt-dlp/FFmpeg-Builds/releases/latest"
FFMPEG_FALLBACK_URL = (
    "https://github.com/yt-dlp/FFmpeg-Builds/releases/latest/download/"
    "ffmpeg-master-latest-win64-gpl.zip"
)

_ENGINE_LOCK = threading.RLock()


@dataclass(slots=True)
class UpdateCheckResult:
    """Outcome of checking GitHub Releases for a newer yt-dlp version."""

    current_version: str
    latest_version: Optional[str] = None
    update_available: bool = False
    release_url: Optional[str] = None
    asset_url: Optional[str] = None
    asset_name: Optional[str] = None
    offline: bool = False
    error: Optional[str] = None


@dataclass(slots=True)
class UpdateResult:
    """Outcome of attempting to update yt-dlp in %APPDATA%/ClipDock/engine."""

    updated: bool
    previous_version: str
    new_version: str
    rolled_back: bool = False
    offline: bool = False
    message: str = ""
    error: Optional[str] = None


@dataclass(slots=True)
class FFmpegInstallResult:
    """Outcome of checking or downloading FFmpeg into %APPDATA%/ClipDock/bin."""

    installed: bool
    ffmpeg_path: Optional[Path] = None
    version: Optional[str] = None
    offline: bool = False
    message: str = ""
    error: Optional[str] = None


ProgressCallback = Callable[[int, Optional[int], float, str], None]


def _default_headers() -> dict[str, str]:
    return {
        "User-Agent": f"ClipDock/{APP_VERSION}",
        "Accept": "application/vnd.github+json",
    }


def _is_network_exception(exc: BaseException) -> bool:
    return isinstance(
        exc,
        (
            urllib.error.URLError,
            TimeoutError,
            OSError,
            ConnectionError,
        ),
    )


def _http_get_json(url: str, timeout: float = 10.0) -> dict[str, Any]:
    req = urllib.request.Request(url, headers=_default_headers())
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_download_bytes(
    url: str,
    progress_callback: Optional[ProgressCallback] = None,
    cancel_flag: Optional[CancellationFlag | threading.Event] = None,
    timeout: float = 30.0,
    stage_label: str = "Downloading update...",
) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": f"ClipDock/{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        total_hdr = resp.headers.get("Content-Length")
        total_bytes = int(total_hdr) if total_hdr and total_hdr.isdigit() else None
        chunks: list[bytes] = []
        downloaded = 0
        while True:
            _check_cancel(cancel_flag)
            chunk = resp.read(65536)
            if not chunk:
                break
            chunks.append(chunk)
            downloaded += len(chunk)
            if progress_callback is not None:
                pct = (downloaded / total_bytes * 100.0) if total_bytes else 0.0
                progress_callback(downloaded, total_bytes, round(min(100.0, pct), 2), stage_label)
        return b"".join(chunks)


def _check_cancel(cancel_flag: Optional[CancellationFlag | threading.Event]) -> None:
    if cancel_flag is None:
        return
    if isinstance(cancel_flag, CancellationFlag) and cancel_flag.is_cancelled():
        raise DownloadCancelledError("Update cancelled by user.")
    if isinstance(cancel_flag, threading.Event) and cancel_flag.is_set():
        raise DownloadCancelledError("Update cancelled by user.")


def parse_version_tuple(version_str: str) -> tuple[int, ...]:
    """Parse a CalVer/SemVer tag like '2026.11.23' or 'v2026.02.04' into an int tuple."""
    cleaned = (version_str or "").strip().lstrip("vV")
    parts = re.findall(r"\d+", cleaned)
    return tuple(int(p) for p in parts)


def is_newer_version(latest: str, current: str) -> bool:
    """Return True if latest is strictly newer than current."""
    latest_t = parse_version_tuple(latest)
    current_t = parse_version_tuple(current)
    if not latest_t:
        return False
    if not current_t:
        return True
    return latest_t > current_t


def _read_version_from_package(pkg_dir: Path) -> Optional[str]:
    version_file = pkg_dir / "version.py"
    if not version_file.is_file():
        return None
    try:
        text = version_file.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    match = re.search(r"__version__\s*=\s*['\"]([^'\"]+)['\"]", text)
    return match.group(1) if match else None


def find_bundled_yt_dlp_dir(override_dir: Optional[Path] = None) -> Optional[Path]:
    """Locate a bundled or environment yt_dlp package directory outside engine/."""
    engine_dir = get_engine_dir(override_dir, create=False).resolve()
    candidates: list[Path] = []

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "engine_seed" / "yt_dlp")
        candidates.append(Path(meipass) / "assets" / "engine_seed" / "yt_dlp")

    repo_root = Path(__file__).resolve().parents[2]
    candidates.append(repo_root / "engine_seed" / "yt_dlp")
    candidates.append(repo_root / "assets" / "engine_seed" / "yt_dlp")

    for candidate in candidates:
        if (candidate / "__init__.py").is_file():
            return candidate

    # Fallback: locate yt_dlp in site-packages (excluding engine_dir itself)
    for entry in sys.path:
        if not entry:
            continue
        try:
            base = Path(entry).resolve()
        except OSError:
            continue
        if base == engine_dir or engine_dir in base.parents:
            continue
        pkg = base / "yt_dlp"
        if (pkg / "__init__.py").is_file():
            return pkg

    return None


def seed_engine_if_empty(
    override_dir: Optional[Path] = None,
    seed_source: Optional[Path] = None,
) -> bool:
    """Copy bundled yt_dlp into %APPDATA%/ClipDock/engine/ if engine is empty.

    Returns True if seeding was performed, False if engine already contained yt_dlp
    or no bundled copy was found.
    """
    with _ENGINE_LOCK:
        engine_dir = get_engine_dir(override_dir, create=True)
        target_pkg = engine_dir / "yt_dlp"
        if (target_pkg / "__init__.py").is_file() and (target_pkg / "version.py").is_file():
            return False

        source_pkg = seed_source or find_bundled_yt_dlp_dir(override_dir)
        if source_pkg is None or not (source_pkg / "__init__.py").is_file():
            logger.warning("No bundled yt_dlp copy found to seed engine folder.")
            return False

        staging_pkg = engine_dir / "_staging" / "yt_dlp"
        if staging_pkg.parent.exists():
            shutil.rmtree(staging_pkg.parent, ignore_errors=True)
        shutil.copytree(
            source_pkg,
            staging_pkg,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
        )
        if target_pkg.exists():
            shutil.rmtree(target_pkg, ignore_errors=True)
        shutil.move(str(staging_pkg), str(target_pkg))
        shutil.rmtree(staging_pkg.parent, ignore_errors=True)
        logger.info("Seeded yt_dlp engine at %s from %s", target_pkg, source_pkg)
        return True


def ensure_engine_on_sys_path(
    override_dir: Optional[Path] = None,
    *,
    seed_if_empty: bool = False,
) -> Path:
    """Ensure %APPDATA%/ClipDock/engine is at sys.path[0] when yt_dlp is installed there."""
    if seed_if_empty:
        try:
            seed_engine_if_empty(override_dir)
        except OSError as exc:
            logger.warning("Failed to seed engine directory: %s", exc)

    engine_dir = get_engine_dir(override_dir, create=False)
    try:
        if (engine_dir / "yt_dlp" / "__init__.py").is_file():
            engine_str = str(engine_dir)
            if engine_str in sys.path:
                sys.path.remove(engine_str)
            sys.path.insert(0, engine_str)
    except OSError:
        pass
    return engine_dir


def reload_yt_dlp_modules(override_dir: Optional[Path] = None) -> Any:
    """Unload cached yt_dlp modules and re-import from %APPDATA%/ClipDock/engine."""
    with _ENGINE_LOCK:
        for mod_name in [m for m in list(sys.modules) if m == "yt_dlp" or m.startswith("yt_dlp.")]:
            sys.modules.pop(mod_name, None)
        importlib.invalidate_caches()
        ensure_engine_on_sys_path(override_dir)
        return importlib.import_module("yt_dlp")


def get_installed_yt_dlp_version(override_dir: Optional[Path] = None) -> str:
    """Return the version of yt-dlp installed in engine/ (or environment fallback)."""
    engine_dir = get_engine_dir(override_dir, create=False)
    disk_ver = _read_version_from_package(engine_dir / "yt_dlp")
    if disk_ver:
        return disk_ver

    bundled = find_bundled_yt_dlp_dir(override_dir)
    if bundled is not None:
        bundled_ver = _read_version_from_package(bundled)
        if bundled_ver:
            return bundled_ver

    try:
        import yt_dlp.version  # type: ignore[import-untyped]

        return str(yt_dlp.version.__version__)
    except Exception:
        return "Not installed"


def run_engine_self_test(engine_dir: Path) -> tuple[bool, str]:
    """Verify the yt_dlp package in engine_dir imports cleanly and instantiates YoutubeDL."""
    with _ENGINE_LOCK:
        pkg_dir = engine_dir / "yt_dlp"
        if not (pkg_dir / "__init__.py").is_file() or not (pkg_dir / "version.py").is_file():
            return False, "Missing yt_dlp/__init__.py or version.py"

        try:
            yt_dlp = reload_yt_dlp_modules(override_dir=engine_dir.parent)
            mod_file = Path(getattr(yt_dlp, "__file__", "")).resolve()
            if not mod_file.is_relative_to(engine_dir.resolve()):
                return False, f"Imported yt_dlp from unexpected path: {mod_file}"

            version = str(getattr(yt_dlp.version, "__version__", "")).strip()
            if not version:
                return False, "Empty yt_dlp.__version__"

            with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
                if not hasattr(ydl, "extract_info"):
                    return False, "YoutubeDL missing extract_info"
            return True, version
        except Exception as exc:
            return False, f"{type(exc).__name__}: {exc}"


def _extract_yt_dlp_from_archive(
    archive_bytes: bytes,
    asset_name: str,
    staging_root: Path,
) -> Path:
    """Extract the yt_dlp/ package directory from zip/zipapp/whl or tar.gz bytes."""
    if staging_root.exists():
        shutil.rmtree(staging_root, ignore_errors=True)
    staging_root.mkdir(parents=True, exist_ok=True)
    staging_resolved = staging_root.resolve()

    lower_name = (asset_name or "").lower()
    if lower_name.endswith((".tar.gz", ".tgz")):
        with tarfile.open(fileobj=io.BytesIO(archive_bytes), mode="r:gz") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                parts = Path(member.name).parts
                if "yt_dlp" not in parts:
                    continue
                idx = parts.index("yt_dlp")
                rel = Path(*parts[idx:])
                dest = (staging_root / rel).resolve()
                if not dest.is_relative_to(staging_resolved):
                    raise ValueError(f"Unsafe archive path: {member.name}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                extracted = tf.extractfile(member)
                if extracted is not None:
                    dest.write_bytes(extracted.read())
    else:
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                parts = Path(info.filename).parts
                if "yt_dlp" not in parts:
                    continue
                idx = parts.index("yt_dlp")
                rel = Path(*parts[idx:])
                dest = (staging_root / rel).resolve()
                if not dest.is_relative_to(staging_resolved):
                    raise ValueError(f"Unsafe archive path: {info.filename}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(zf.read(info))

    pkg_dir = staging_root / "yt_dlp"
    if not (pkg_dir / "__init__.py").is_file() or not (pkg_dir / "version.py").is_file():
        raise ValueError("Archive did not contain a valid yt_dlp package.")
    return pkg_dir


def install_engine_archive(
    archive_bytes: bytes,
    asset_name: str = "yt-dlp",
    override_dir: Optional[Path] = None,
    self_test_fn: Optional[Callable[[Path], tuple[bool, str]]] = None,
) -> tuple[bool, bool, str, str]:
    """Install yt_dlp from archive bytes with backup & automatic rollback on self-test failure.

    Returns (success, rolled_back, installed_version, detail_message).
    """
    with _ENGINE_LOCK:
        engine_dir = get_engine_dir(override_dir, create=True)
        staging_root = engine_dir / "_staging"
        backup_root = engine_dir / "_backup"
        target_pkg = engine_dir / "yt_dlp"
        backup_pkg = backup_root / "yt_dlp"

        staged_pkg = _extract_yt_dlp_from_archive(archive_bytes, asset_name, staging_root)
        staged_version = _read_version_from_package(staged_pkg) or "unknown"

        had_previous = target_pkg.exists()
        if had_previous:
            if backup_root.exists():
                shutil.rmtree(backup_root, ignore_errors=True)
            backup_root.mkdir(parents=True, exist_ok=True)
            shutil.move(str(target_pkg), str(backup_pkg))

        shutil.move(str(staged_pkg), str(target_pkg))
        shutil.rmtree(staging_root, ignore_errors=True)

        tester = self_test_fn or run_engine_self_test
        ok, test_detail = tester(engine_dir)
        if ok:
            logger.info("yt_dlp engine updated and verified: %s", staged_version)
            return True, False, staged_version, f"Updated yt-dlp to {staged_version}."

        # Roll back to previous working backup
        logger.error("New yt_dlp %s failed self-test (%s); rolling back.", staged_version, test_detail)
        shutil.rmtree(target_pkg, ignore_errors=True)
        if had_previous and backup_pkg.exists():
            shutil.move(str(backup_pkg), str(target_pkg))
            reload_yt_dlp_modules(override_dir)
            restored_ver = _read_version_from_package(target_pkg) or "previous"
            return (
                False,
                True,
                restored_ver,
                f"Update failed self-test ({test_detail}); rolled back to {restored_ver}.",
            )

        return False, False, "Not installed", f"Update failed self-test ({test_detail})."


def _select_yt_dlp_asset(assets: list[dict[str, Any]]) -> tuple[Optional[str], Optional[str]]:
    """Choose the best downloadable yt-dlp asset from GitHub Release assets."""
    preferred_names = ("yt-dlp", "yt-dlp.tar.gz")
    by_name = {str(a.get("name", "")): a for a in assets if isinstance(a, dict)}
    for name in preferred_names:
        asset = by_name.get(name)
        if asset and asset.get("browser_download_url"):
            return name, str(asset["browser_download_url"])
    return None, None


def check_yt_dlp_update(
    override_dir: Optional[Path] = None,
    timeout: float = 10.0,
    http_get: Optional[Callable[[str, float], dict[str, Any]]] = None,
) -> UpdateCheckResult:
    """Check GitHub Releases for a newer yt-dlp release, handling offline mode gracefully."""
    current = get_installed_yt_dlp_version(override_dir)
    getter = http_get or _http_get_json

    try:
        release = getter(YTDLP_RELEASES_API, timeout)
    except Exception as exc:
        if _is_network_exception(exc):
            logger.info("Skipping yt-dlp update check (offline/network error): %s", exc)
            return UpdateCheckResult(
                current_version=current,
                offline=True,
                error=str(exc),
            )
        logger.warning("Failed to check yt-dlp updates: %s", exc)
        return UpdateCheckResult(current_version=current, error=str(exc))

    latest = str(release.get("tag_name") or "").strip().lstrip("vV")
    release_url = release.get("html_url")
    asset_name, asset_url = _select_yt_dlp_asset(release.get("assets") or [])

    if not latest:
        return UpdateCheckResult(
            current_version=current,
            error="GitHub release response did not include tag_name.",
        )

    available = is_newer_version(latest, current) or current == "Not installed"
    return UpdateCheckResult(
        current_version=current,
        latest_version=latest,
        update_available=available,
        release_url=str(release_url) if release_url else None,
        asset_url=asset_url,
        asset_name=asset_name,
        offline=False,
    )


def update_yt_dlp(
    override_dir: Optional[Path] = None,
    *,
    force: bool = False,
    progress_callback: Optional[ProgressCallback] = None,
    cancel_flag: Optional[CancellationFlag | threading.Event] = None,
    http_get: Optional[Callable[[str, float], dict[str, Any]]] = None,
    http_download: Optional[Callable[..., bytes]] = None,
    self_test_fn: Optional[Callable[[Path], tuple[bool, str]]] = None,
) -> UpdateResult:
    """Seed engine if empty, check GitHub for newer yt-dlp, install, and verify with rollback."""
    with _ENGINE_LOCK:
        seed_engine_if_empty(override_dir)
        ensure_engine_on_sys_path(override_dir)

        check = check_yt_dlp_update(override_dir=override_dir, http_get=http_get)
        current = check.current_version

        if check.offline:
            return UpdateResult(
                updated=False,
                previous_version=current,
                new_version=current,
                offline=True,
                message="Offline — update check skipped.",
                error=check.error,
            )

        if check.error and not check.latest_version:
            return UpdateResult(
                updated=False,
                previous_version=current,
                new_version=current,
                message="Could not check for updates.",
                error=check.error,
            )

        if not check.update_available and not force:
            return UpdateResult(
                updated=False,
                previous_version=current,
                new_version=current,
                message=f"yt-dlp {current} is up to date.",
            )

        if not check.asset_url or not check.asset_name:
            return UpdateResult(
                updated=False,
                previous_version=current,
                new_version=current,
                message="No compatible yt-dlp asset found in release.",
                error="Missing yt-dlp asset URL",
            )

        downloader = http_download or _http_download_bytes
        try:
            archive_bytes = downloader(
                check.asset_url,
                progress_callback=progress_callback,
                cancel_flag=cancel_flag,
                stage_label=f"Downloading yt-dlp {check.latest_version}...",
            )
        except DownloadCancelledError:
            raise
        except Exception as exc:
            if _is_network_exception(exc):
                logger.info("yt-dlp update download failed (offline/network): %s", exc)
                return UpdateResult(
                    updated=False,
                    previous_version=current,
                    new_version=current,
                    offline=True,
                    message="Offline — update download skipped.",
                    error=str(exc),
                )
            return UpdateResult(
                updated=False,
                previous_version=current,
                new_version=current,
                message=f"Failed to download update: {exc}",
                error=str(exc),
            )

        try:
            ok, rolled_back, resulting_ver, detail = install_engine_archive(
                archive_bytes=archive_bytes,
                asset_name=check.asset_name,
                override_dir=override_dir,
                self_test_fn=self_test_fn,
            )
        except Exception as exc:
            logger.exception("Failed to extract/install yt-dlp update: %s", exc)
            return UpdateResult(
                updated=False,
                previous_version=current,
                new_version=current,
                message=f"Failed to install update: {exc}",
                error=str(exc),
            )

        return UpdateResult(
            updated=ok,
            previous_version=current,
            new_version=resulting_ver,
            rolled_back=rolled_back,
            message=detail,
            error=None if ok else detail,
        )


def start_background_update_check(
    override_dir: Optional[Path] = None,
    *,
    auto_update: bool = True,
    on_complete: Optional[Callable[[UpdateResult], None]] = None,
) -> Optional[threading.Thread]:
    """Run first-run engine seeding and non-blocking yt-dlp update check on a daemon thread."""
    # Always ensure engine is seeded & on sys.path even when auto_update is disabled
    try:
        seed_engine_if_empty(override_dir)
        ensure_engine_on_sys_path(override_dir)
    except OSError as exc:
        logger.warning("Engine initialization warning: %s", exc)

    if not auto_update:
        return None

    def _worker() -> None:
        try:
            result = update_yt_dlp(override_dir=override_dir)
            if on_complete is not None:
                on_complete(result)
        except Exception as exc:
            logger.warning("Background yt-dlp update check failed silently: %s", exc)

    thread = threading.Thread(
        target=_worker,
        name="clipdock-ytdlp-updater",
        daemon=True,
    )
    thread.start()
    return thread


def resolve_ffmpeg_path(override_dir: Optional[Path] = None) -> Optional[Path]:
    """Return a path to ffmpeg.exe if available in %APPDATA%/ClipDock/bin, bundled bin/, or PATH."""
    managed = get_bin_dir(override_dir, create=False) / "ffmpeg.exe"
    try:
        if managed.is_file():
            return managed
    except OSError:
        pass

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = Path(meipass) / "bin" / "ffmpeg.exe"
        if bundled.is_file():
            return bundled

    repo_bin = Path(__file__).resolve().parents[2] / "bin" / "ffmpeg.exe"
    if repo_bin.is_file():
        return repo_bin

    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return Path(system_ffmpeg)

    return None


def get_ffmpeg_version(override_dir: Optional[Path] = None) -> Optional[str]:
    """Return installed FFmpeg version string, or None if FFmpeg is unavailable."""
    ffmpeg_path = resolve_ffmpeg_path(override_dir)
    if ffmpeg_path is None:
        return None

    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(
            [str(ffmpeg_path), "-version"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=creationflags,
        )
        if proc.returncode == 0 and proc.stdout:
            first_line = proc.stdout.splitlines()[0]
            match = re.search(r"ffmpeg version\s+(\S+)", first_line, re.I)
            return match.group(1) if match else first_line.strip()
    except Exception:
        return None
    return None


def _select_ffmpeg_asset_url(
    http_get: Optional[Callable[[str, float], dict[str, Any]]] = None,
) -> str:
    getter = http_get or _http_get_json
    try:
        release = getter(FFMPEG_RELEASES_API, 10.0)
        for asset in release.get("assets") or []:
            if not isinstance(asset, dict):
                continue
            name = str(asset.get("name", ""))
            if name == "ffmpeg-master-latest-win64-gpl.zip" and asset.get("browser_download_url"):
                return str(asset["browser_download_url"])
    except Exception:
        pass
    return FFMPEG_FALLBACK_URL


def download_ffmpeg(
    override_dir: Optional[Path] = None,
    *,
    progress_callback: Optional[ProgressCallback] = None,
    cancel_flag: Optional[CancellationFlag | threading.Event] = None,
    http_get: Optional[Callable[[str, float], dict[str, Any]]] = None,
    http_download: Optional[Callable[..., bytes]] = None,
) -> FFmpegInstallResult:
    """Download FFmpeg + FFprobe Windows binaries into %APPDATA%/ClipDock/bin."""
    existing = resolve_ffmpeg_path(override_dir)
    if existing is not None:
        return FFmpegInstallResult(
            installed=True,
            ffmpeg_path=existing,
            version=get_ffmpeg_version(override_dir),
            message=f"FFmpeg already available at {existing}",
        )

    bin_dir = get_bin_dir(override_dir, create=True)
    asset_url = _select_ffmpeg_asset_url(http_get=http_get)
    archive_path: Optional[Path] = None
    archive_bytes = b""

    try:
        try:
            if http_download is not None:
                archive_bytes = http_download(
                    asset_url,
                    progress_callback=progress_callback,
                    cancel_flag=cancel_flag,
                    stage_label="Downloading FFmpeg...",
                )
            else:
                # Stream large FFmpeg archive to a temp file to keep RAM usage low
                req = urllib.request.Request(asset_url, headers={"User-Agent": f"ClipDock/{APP_VERSION}"})
                fd, tmp_name = tempfile.mkstemp(prefix="clipdock-ffmpeg-", suffix=".zip")
                os.close(fd)
                archive_path = Path(tmp_name)
                with urllib.request.urlopen(req, timeout=60.0) as resp, archive_path.open("wb") as out:
                    total_hdr = resp.headers.get("Content-Length")
                    total_bytes = int(total_hdr) if total_hdr and total_hdr.isdigit() else None
                    downloaded = 0
                    while True:
                        _check_cancel(cancel_flag)
                        chunk = resp.read(131072)
                        if not chunk:
                            break
                        out.write(chunk)
                        downloaded += len(chunk)
                        if progress_callback is not None:
                            pct = (downloaded / total_bytes * 100.0) if total_bytes else 0.0
                            progress_callback(
                                downloaded,
                                total_bytes,
                                round(min(100.0, pct), 2),
                                "Downloading FFmpeg...",
                            )
        except DownloadCancelledError:
            raise
        except Exception as exc:
            if _is_network_exception(exc):
                return FFmpegInstallResult(
                    installed=False,
                    offline=True,
                    message="Offline — could not download FFmpeg.",
                    error=str(exc),
                )
            return FFmpegInstallResult(
                installed=False,
                message=f"Failed to download FFmpeg: {exc}",
                error=str(exc),
            )

        try:
            if progress_callback is not None:
                progress_callback(0, None, 100.0, "Extracting FFmpeg...")
            zf_source: Any = archive_path if archive_path is not None else io.BytesIO(archive_bytes)
            extracted_ffmpeg = False
            with zipfile.ZipFile(zf_source) as zf:
                for info in zf.infolist():
                    if info.is_dir():
                        continue
                    fname = Path(info.filename).name.lower()
                    if fname in ("ffmpeg.exe", "ffprobe.exe"):
                        dest = bin_dir / fname
                        tmp_dest = bin_dir / f".{fname}.tmp"
                        with zf.open(info) as src, tmp_dest.open("wb") as dst:
                            shutil.copyfileobj(src, dst)
                        tmp_dest.replace(dest)
                        if fname == "ffmpeg.exe":
                            extracted_ffmpeg = True
        except Exception as exc:
            return FFmpegInstallResult(
                installed=False,
                message=f"Failed to extract FFmpeg: {exc}",
                error=str(exc),
            )
    finally:
        if archive_path is not None and archive_path.exists():
            archive_path.unlink(missing_ok=True)

    ffmpeg_exe = bin_dir / "ffmpeg.exe"
    if not extracted_ffmpeg or not ffmpeg_exe.is_file():
        return FFmpegInstallResult(
            installed=False,
            message="FFmpeg archive did not contain ffmpeg.exe.",
            error="Missing ffmpeg.exe in archive",
        )

    ver = get_ffmpeg_version(override_dir)
    logger.info("Installed FFmpeg (%s) to %s", ver or "unknown", ffmpeg_exe)
    return FFmpegInstallResult(
        installed=True,
        ffmpeg_path=ffmpeg_exe,
        version=ver,
        message="FFmpeg installed successfully.",
    )
