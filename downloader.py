import os
import queue
import re
import shutil
import threading

import yt_dlp

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

# Formats below require merging separate video+audio streams via FFmpeg.
QUALITY_MAP_MERGE = {
    "best": "bestvideo+bestaudio/best",
    "4K": "bestvideo[height<=2160]+bestaudio/best[height<=2160]",
    "1080p": "bestvideo[height<=1080]+bestaudio/best[height<=1080]",
    "720p": "bestvideo[height<=720]+bestaudio/best[height<=720]",
    "480p": "bestvideo[height<=480]+bestaudio/best[height<=480]",
    "audio": "bestaudio/best",
}

# Single pre-merged fallback stream when FFmpeg isn't installed.
QUALITY_MAP_SINGLE = {
    "best": "best",
    "4K": "best[height<=2160]",
    "1080p": "best[height<=1080]",
    "720p": "best[height<=720]",
    "480p": "best[height<=480]",
    "audio": "bestaudio/best",
}

_COMMON_FFMPEG_LOCATIONS = [
    r"C:\ffmpeg\bin\ffmpeg.exe",
    r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
    r"C:\Program Files (x86)\ffmpeg\bin\ffmpeg.exe",
]


class _CancelledError(Exception):
    """Internal signal raised from yt-dlp progress_hook when user cancels a job."""


def clean_error_message(msg: str) -> str:
    """Strip ANSI escape sequences and noisy prefixes from yt-dlp errors."""
    cleaned = _ANSI_RE.sub("", msg or "").strip()
    if cleaned.lower().startswith("error:"):
        cleaned = cleaned[6:].strip()
    return cleaned


def find_ffmpeg(configured_path: str = ""):
    """Return a usable FFmpeg path (exe or folder) or None if unavailable."""
    if configured_path:
        expanded = os.path.expandvars(os.path.expanduser(configured_path.strip()))
        if os.path.isfile(expanded) or os.path.isdir(expanded):
            return expanded
    on_path = shutil.which("ffmpeg")
    if on_path:
        return on_path
    for candidate in _COMMON_FFMPEG_LOCATIONS:
        if os.path.isfile(candidate):
            return candidate
    return None


class DownloadJob:
    def __init__(self, job_id, url, title, quality, fmt, folder, history_row_id=None, channel=""):
        self.job_id = job_id
        self.url = url
        self.title = title or url
        self.channel = channel or ""
        self.quality = "audio" if fmt == "mp3" else quality
        self.fmt = fmt  # "mp4" or "mp3"
        self.folder = folder
        self.history_row_id = history_row_id
        self.status = "queued"  # queued | downloading | processing | done | failed | cancelled
        self.progress = 0.0
        self.speed = ""
        self.eta = ""
        self.error = ""
        self.file_path = ""
        self.cancel_requested = False


class DownloadManager:
    """Manages the download queue and background worker threads.
    Delivers state updates via on_update(job) and notifications via on_notify(kind, title, extra).
    """

    def __init__(self, config, history, on_update=None, on_notify=None):
        self.config = config
        self.history = history
        self.on_update = on_update
        self.on_notify = on_notify
        self.jobs = {}
        self.job_queue = queue.Queue()
        self._job_counter = 0
        self._lock = threading.Lock()
        self._workers = []
        self._stop = False
        self._start_workers()

    def _start_workers(self):
        max_workers = max(1, int(self.config.get("max_concurrent", 2)))
        for _ in range(max_workers):
            t = threading.Thread(target=self._worker_loop, daemon=True)
            t.start()
            self._workers.append(t)

    def resize_workers(self):
        max_workers = max(1, int(self.config.get("max_concurrent", 2)))
        while len(self._workers) < max_workers:
            t = threading.Thread(target=self._worker_loop, daemon=True)
            t.start()
            self._workers.append(t)

    def active_count(self) -> int:
        return sum(
            1 for j in list(self.jobs.values())
            if j.status in ("queued", "downloading", "processing")
        )

    def add_job(self, url, title="", quality=None, fmt=None, folder=None, channel=""):
        quality = quality or self.config["default_quality"]
        fmt = fmt or self.config["default_format"]
        folder = folder or self.config["download_folder"]
        display_title = title or url
        effective_quality = "audio" if fmt == "mp3" else quality

        with self._lock:
            self._job_counter += 1
            job_id = self._job_counter

        row_id = self.history.add(
            url,
            title=display_title,
            channel=channel,
            status="queued",
            quality=effective_quality,
            fmt=fmt,
        )
        job = DownloadJob(
            job_id, url, display_title, effective_quality, fmt, folder,
            history_row_id=row_id, channel=channel,
        )
        self.jobs[job_id] = job
        self.job_queue.put(job_id)
        self._notify_update(job)
        return job_id

    def retry(self, job_id):
        old = self.jobs.get(job_id)
        if not old:
            return None
        folder = old.folder
        quality = old.quality
        fmt = old.fmt
        url = old.url
        title = old.title
        channel = old.channel
        # Remove the failed/cancelled card before adding the fresh job
        self.jobs.pop(job_id, None)
        return self.add_job(url, title, quality, fmt, folder, channel=channel)

    def cancel(self, job_id):
        job = self.jobs.get(job_id)
        if not job:
            return
        job.cancel_requested = True
        if job.status == "queued":
            job.status = "cancelled"
            self.history.update_status(job.history_row_id, "cancelled")
            self._notify_update(job)

    def remove_job(self, job_id) -> bool:
        job = self.jobs.get(job_id)
        if not job or job.status in ("queued", "downloading", "processing"):
            return False
        self.jobs.pop(job_id, None)
        return True

    def clear_finished(self) -> int:
        to_remove = [
            jid for jid, job in list(self.jobs.items())
            if job.status in ("done", "cancelled")
        ]
        for jid in to_remove:
            self.jobs.pop(jid, None)
        return len(to_remove)

    def stop(self):
        self._stop = True
        for job in list(self.jobs.values()):
            if job.status in ("queued", "downloading", "processing"):
                job.cancel_requested = True

    def _notify_update(self, job):
        if self.on_update:
            self.on_update(job)

    def _worker_loop(self):
        while not self._stop:
            try:
                job_id = self.job_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            job = self.jobs.get(job_id)
            if not job:
                continue
            if job.cancel_requested or job.status == "cancelled":
                job.status = "cancelled"
                self.history.update_status(job.history_row_id, "cancelled")
                self._notify_update(job)
                continue
            self._run_download(job)

    def _run_download(self, job: DownloadJob):
        job.status = "downloading"
        self._notify_update(job)
        if self.on_notify:
            self.on_notify("started", job.title, "")

        os.makedirs(job.folder, exist_ok=True)

        if self.config.get("categorize_by_channel", True):
            outtmpl = os.path.join(job.folder, "%(uploader)s", "%(title)s.%(ext)s")
        else:
            outtmpl = os.path.join(job.folder, "%(title)s.%(ext)s")

        ffmpeg_path = find_ffmpeg(self.config.get("ffmpeg_path", ""))
        has_ffmpeg = ffmpeg_path is not None

        if job.fmt == "mp3" and not has_ffmpeg:
            job.status = "failed"
            job.error = (
                "FFmpeg not found. Install it (winget install Gyan.FFmpeg) "
                "or set its path in Settings, then click Retry."
            )
            self.history.update_status(job.history_row_id, "failed")
            self._notify_update(job)
            if self.on_notify:
                self.on_notify("failed", job.title, job.error)
            return

        def progress_hook(d):
            if job.cancel_requested:
                raise _CancelledError("Cancelled by user")
            status = d.get("status")
            if status == "downloading":
                total = d.get("total_bytes") or d.get("total_bytes_estimate")
                downloaded = d.get("downloaded_bytes", 0)
                if total:
                    job.progress = downloaded / total * 100
                job.speed = clean_error_message(d.get("_speed_str", "") or "")
                job.eta = clean_error_message(d.get("_eta_str", "") or "")
                info_dict = d.get("info_dict") or {}
                live_title = info_dict.get("title")
                if live_title and job.title == job.url:
                    job.title = live_title
                self._notify_update(job)
            elif status == "finished":
                job.progress = 100.0
                job.status = "processing"
                job.speed = ""
                job.eta = ""
                self._notify_update(job)

        ydl_opts = {
            "outtmpl": outtmpl,
            "progress_hooks": [progress_hook],
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "windowsfilenames": True,
        }

        postprocessors = []

        if job.fmt == "mp3":
            ydl_opts["format"] = "bestaudio/best"
            postprocessors.append({
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            })
        elif has_ffmpeg:
            ydl_opts["format"] = QUALITY_MAP_MERGE.get(job.quality, QUALITY_MAP_MERGE["1080p"])
            ydl_opts["merge_output_format"] = "mp4"
        else:
            ydl_opts["format"] = QUALITY_MAP_SINGLE.get(job.quality, QUALITY_MAP_SINGLE["1080p"])

        embed_thumbnail = bool(self.config.get("embed_thumbnail", True))
        if embed_thumbnail and has_ffmpeg:
            ydl_opts["writethumbnail"] = True
            postprocessors.append({
                "key": "EmbedThumbnail",
                "already_have_thumbnail": False,
            })
        else:
            ydl_opts["writethumbnail"] = False

        if postprocessors:
            ydl_opts["postprocessors"] = postprocessors

        if ffmpeg_path:
            ydl_opts["ffmpeg_location"] = ffmpeg_path

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(job.url, download=True)
                filepath = self._resolve_final_filepath(ydl, info, job, has_ffmpeg)
                job.file_path = filepath
                job.title = info.get("title") or job.title
                job.channel = info.get("channel") or info.get("uploader") or job.channel

            job.status = "done"
            job.progress = 100.0
            self.history.update_status(
                job.history_row_id,
                "done",
                file_path=job.file_path,
                title=job.title,
                channel=job.channel,
            )
            if self.on_notify:
                self.on_notify("finished", job.title, job.file_path)
        except _CancelledError:
            job.status = "cancelled"
            job.speed = ""
            job.eta = ""
            self.history.update_status(job.history_row_id, "cancelled")
        except Exception as e:
            err_msg = clean_error_message(str(e))
            if job.cancel_requested or "cancelled by user" in err_msg.lower():
                job.status = "cancelled"
                self.history.update_status(job.history_row_id, "cancelled")
            else:
                job.status = "failed"
                job.error = err_msg
                self.history.update_status(
                    job.history_row_id, "failed", title=job.title, channel=job.channel
                )
                if self.on_notify:
                    self.on_notify("failed", job.title, err_msg)
        finally:
            self._notify_update(job)

    @staticmethod
    def _resolve_final_filepath(ydl, info: dict, job: DownloadJob, has_ffmpeg: bool) -> str:
        req = info.get("requested_downloads")
        if isinstance(req, list) and req:
            candidate = req[0].get("filepath")
            if candidate and os.path.exists(candidate):
                return candidate

        prepared = ydl.prepare_filename(info)
        base, _ = os.path.splitext(prepared)
        if job.fmt == "mp3":
            return base + ".mp3"
        if has_ffmpeg and os.path.exists(base + ".mp4"):
            return base + ".mp4"
        return prepared


def get_single_video_info(url: str) -> dict:
    """Quickly fetch single-video title, channel, and duration without downloading."""
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "skip_download": True,
        "extract_flat": False,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False) or {}
    return {
        "title": info.get("title") or "",
        "channel": info.get("channel") or info.get("uploader") or "",
        "duration_string": info.get("duration_string") or "",
    }


def get_playlist_info(url: str) -> dict:
    """Fetch playlist title and flat video entries without downloading media."""
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
        "playlistend": 200,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False) or {}
    return {
        "title": info.get("title") or "Playlist",
        "entries": [e for e in (info.get("entries") or []) if e],
    }
