import os
import re
import sys
import time
import threading
from typing import Callable, Optional, Dict, Any, List
import yt_dlp
from .config import config
from .history import history
from .ytdlp_utils import build_base_ydl_opts

class DownloadTask:
    """Represents an active or queued download job."""

    def __init__(
        self,
        url: str,
        mode: str = "video", # "video" or "audio"
        quality: str = "Best (Auto)",
        format_ext: str = "mp4",
        audio_quality: str = "320k",
        custom_outdir: Optional[str] = None,
        subtitles: Optional[bool] = None,
        embed_subs: Optional[bool] = None,
        embed_thumb: Optional[bool] = None,
        playlist_items: Optional[str] = None, # e.g. "1,2,5-10"
        title: str = "",
        thumbnail: str = "",
        on_progress: Optional[Callable[[Dict[str, Any]], None]] = None,
        on_finish: Optional[Callable[[Dict[str, Any]], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
        on_log: Optional[Callable[[str], None]] = None
    ):
        self.url = url
        self.mode = mode
        self.quality = quality
        self.format_ext = format_ext
        self.audio_quality = audio_quality
        self.custom_outdir = custom_outdir
        self.subtitles = subtitles
        self.embed_subs = embed_subs
        self.embed_thumb = embed_thumb
        self.playlist_items = playlist_items
        self.title = title
        self.thumbnail = thumbnail
        self.on_progress = on_progress
        self.on_finish = on_finish
        self.on_error = on_error
        self.on_log = on_log

        self.is_cancelled = False
        self.thread: Optional[threading.Thread] = None
        self.status = "Queued"
        self.downloaded_file = ""
        self.error_message = ""
        self._last_filename = ""  # Tracked from progress hooks

    def cancel(self):
        self.is_cancelled = True
        self.status = "Cancelled"
        if self.on_log:
            self.on_log("[System] Download cancelled by user.")

    def start(self):
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _build_ydl_opts(self, out_dir: str, logger: "YtDlpCustomLogger", allow_subs: bool = True) -> Dict[str, Any]:
        filename_tmpl = config.get("filename_template", "%(title)s.%(ext)s")
        outtmpl = os.path.join(out_dir, filename_tmpl)

        is_playlist_job = bool(self.playlist_items) or ("/playlist?" in self.url.lower())

        ydl_opts: Dict[str, Any] = {
            "outtmpl": outtmpl,
            "quiet": False,
            "no_warnings": False,
            "nocheckcertificate": False,
            "noplaylist": not is_playlist_job,
            "ignoreerrors": is_playlist_job,
            "progress_hooks": [self._progress_hook],
            "postprocessor_hooks": [self._postprocessor_hook],
            "logger": logger,
        }
        ydl_opts.update(build_base_ydl_opts())

        # Rate Limit
        speed_limit = config.get("speed_limit_mbps", 0)
        if speed_limit and speed_limit > 0:
            ydl_opts["ratelimit"] = int(speed_limit * 1024 * 1024)

        # Playlist range
        if self.playlist_items:
            ydl_opts["playlist_items"] = self.playlist_items

        # Subtitles
        download_subs = allow_subs and (self.subtitles if self.subtitles is not None else config.get("download_subtitles", False))
        embed_subs = allow_subs and (self.embed_subs if self.embed_subs is not None else config.get("embed_subtitles", False))
        if download_subs or embed_subs:
            ydl_opts["writesubtitles"] = True
            ydl_opts["writeautomaticsub"] = config.get("auto_generated_subtitles", True)
            langs = [l.strip() for l in config.get("subtitle_languages", "en").split(",") if l.strip()]
            ydl_opts["subtitleslangs"] = langs

        postprocessors = []

        # Mode setup
        if self.mode == "audio":
            ydl_opts["format"] = "bestaudio/best"
            audio_fmt = self.format_ext.lower()
            bitrate = self.audio_quality.replace("k", "").strip() if self.audio_quality else "320"

            postprocessors.append({
                "key": "FFmpegExtractAudio",
                "preferredcodec": audio_fmt,
                "preferredquality": bitrate,
            })
        else:
            res = self.quality
            if res and res != "Best (Auto)":
                match = re.search(r"(\d+)\s*p", res)
                if match:
                    h = match.group(1)
                    ydl_opts["format"] = f"bestvideo[height<={h}]+bestaudio/best[height<={h}]/best"
                else:
                    ydl_opts["format"] = "bestvideo+bestaudio/best"
            else:
                ydl_opts["format"] = "bestvideo+bestaudio/best"

            video_fmt = self.format_ext.lower()
            ydl_opts["merge_output_format"] = video_fmt

        # Metadata Embedding
        if config.get("embed_metadata", True):
            postprocessors.append({"key": "FFmpegMetadata", "add_chapters": config.get("embed_chapters", True)})

        # Thumbnail Embedding
        embed_thumb = self.embed_thumb if self.embed_thumb is not None else config.get("embed_thumbnail", True)
        if embed_thumb:
            ydl_opts["writethumbnail"] = True
            postprocessors.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})

        # Subtitle embedding postprocessor
        if embed_subs and self.mode == "video":
            postprocessors.append({"key": "FFmpegEmbedSubtitle"})

        if postprocessors:
            ydl_opts["postprocessors"] = postprocessors

        return ydl_opts

    def _run(self):
        self.status = "Starting"
        out_dir = self.custom_outdir or config.get("download_directory")
        os.makedirs(out_dir, exist_ok=True)

        logger = YtDlpCustomLogger(self.on_log)
        ydl_opts = self._build_ydl_opts(out_dir, logger, allow_subs=True)

        # Run extraction and download
        try:
            info = None
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    if self.is_cancelled:
                        return

                    self.status = "Downloading"
                    info = ydl.extract_info(self.url, download=True)
            except yt_dlp.utils.DownloadError as sub_err:
                # Retry without subtitles if subtitle download was rate-limited / unavailable
                err_lower = str(sub_err).lower()
                subs_enabled = ydl_opts.get("writesubtitles", False)
                if subs_enabled and ("subtitle" in err_lower or "429" in err_lower):
                    if self.on_log:
                        self.on_log("[Warning] Subtitle download failed/rate-limited; retrying download without subtitles...")
                    retry_opts = self._build_ydl_opts(out_dir, logger, allow_subs=False)
                    with yt_dlp.YoutubeDL(retry_opts) as ydl:
                        if self.is_cancelled:
                            return
                        info = ydl.extract_info(self.url, download=True)
                else:
                    raise

            if not info:
                if ydl_opts.get("ignoreerrors"):
                    info = {}
                else:
                    raise RuntimeError(logger.last_error or "Download failed: no media information returned.")

            # Determine output path using multiple strategies
            filepath = self._resolve_filepath(info, out_dir)
            if not filepath or not os.path.exists(filepath):
                raise RuntimeError(logger.last_error or "Download completed without creating an output file.")

            filesize = os.path.getsize(filepath)
            filesize_mb = f"{filesize / (1024 * 1024):.2f} MB" if filesize else "N/A"

            self.downloaded_file = filepath
            self.status = "Completed"

            # Record in history
            history_entry = {
                "url": self.url,
                "title": info.get("title", self.title or "Downloaded Media"),
                "uploader": info.get("uploader", "Unknown"),
                "thumbnail": info.get("thumbnail", self.thumbnail),
                "duration_string": info.get("duration_string", ""),
                "format": self.mode,
                "quality": self.quality if self.mode == "video" else f"{self.format_ext} ({self.audio_quality})",
                "filepath": filepath,
                "filesize_bytes": filesize,
                "filesize_str": filesize_mb,
                "status": "Completed"
            }
            history.add_entry(history_entry)

            if config.get("open_folder_on_finish", False) and filepath:
                try:
                    if os.name == "nt":
                        os.system(f'explorer /select,"{filepath}"')
                except Exception:
                    pass

            if self.on_finish:
                self.on_finish({
                    "status": "Completed",
                    "filepath": filepath,
                    "title": info.get("title", self.title),
                    "filesize_str": filesize_mb
                })

        except Exception as e:
            if self.is_cancelled:
                self.status = "Cancelled"
                return

            self.status = "Error"
            self.error_message = str(e)
            if self.on_log:
                self.on_log(f"[Error] {str(e)}")
            if self.on_error:
                self.on_error(str(e))

            # Record failed download in history
            history.add_entry({
                "url": self.url,
                "title": self.title or "Failed Download",
                "format": self.mode,
                "quality": self.quality,
                "filepath": "",
                "status": "Failed",
                "error_msg": str(e)
            })

    def _progress_hook(self, d: Dict[str, Any]):
        if self.is_cancelled:
            raise yt_dlp.utils.DownloadCancelled("Download cancelled by user.")

        status = d.get("status")
        if status == "downloading":
            self.status = "Downloading"
            downloaded = d.get("downloaded_bytes", 0)
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0

            percent = (downloaded / total * 100.0) if total > 0 else 0.0
            speed = d.get("speed") or 0
            eta = d.get("eta") or 0

            speed_str = f"{speed / (1024 * 1024):.2f} MB/s" if speed > 1024 * 1024 else f"{speed / 1024:.1f} KB/s" if speed else "0 KB/s"
            downloaded_str = f"{downloaded / (1024 * 1024):.1f} MB"
            total_str = f"{total / (1024 * 1024):.1f} MB" if total else "Unknown"

            eta_str = f"{int(eta // 60):02d}:{int(eta % 60):02d}" if eta else "--:--"

            if self.on_progress:
                self.on_progress({
                    "status": "downloading",
                    "percent": percent,
                    "speed_bytes": speed,
                    "speed_mbps": speed / (1024 * 1024) if speed else 0.0,
                    "speed_str": speed_str,
                    "downloaded_str": downloaded_str,
                    "total_str": total_str,
                    "eta_str": eta_str,
                    "filename": d.get("filename", "")
                })

        elif status == "finished":
            self.status = "Processing"
            # Track the filename from the finished hook
            fname = d.get("filename", "")
            if fname:
                self._last_filename = fname
            if self.on_progress:
                self.on_progress({
                    "status": "processing",
                    "percent": 100.0,
                    "speed_str": "Processing...",
                    "downloaded_str": "Done",
                    "total_str": "Converting / Merging",
                    "eta_str": "00:00",
                    "filename": fname
                })

    def _resolve_filepath(self, info: Dict[str, Any], out_dir: str) -> str:
        """Multi-strategy filepath resolution after download completes."""
        filepath = ""

        # Strategy 1: requested_downloads (most reliable when present)
        rd = info.get("requested_downloads")
        if rd and isinstance(rd, list) and len(rd) > 0:
            filepath = rd[0].get("filepath", "") or rd[0].get("filename", "")
            if filepath and os.path.exists(filepath):
                return filepath

        # Strategy 2: _filename key
        filepath = info.get("_filename", "")
        if filepath and os.path.exists(filepath):
            return filepath

        # Strategy 3: entries (playlist wrapper with single entry)
        entries = info.get("entries")
        if entries:
            entries_list = list(entries)
            if entries_list:
                entry = entries_list[0] if isinstance(entries_list[0], dict) else None
                if entry:
                    rd2 = entry.get("requested_downloads")
                    if rd2 and isinstance(rd2, list) and len(rd2) > 0:
                        filepath = rd2[0].get("filepath", "") or rd2[0].get("filename", "")
                        if filepath and os.path.exists(filepath):
                            return filepath
                    filepath = entry.get("_filename", "")
                    if filepath and os.path.exists(filepath):
                        return filepath

        # Strategy 4: filename tracked from progress hook
        media_exts = (".mp4", ".mkv", ".webm", ".mp3", ".m4a", ".flac", ".aac", ".wav", ".opus")
        if self._last_filename:
            hook_dir = os.path.dirname(self._last_filename)
            hook_base = os.path.splitext(os.path.basename(self._last_filename))[0]
            # Strip any yt-dlp format suffix like .f399, .f251, .f140, etc.
            hook_base = re.sub(r"\.f\d+$", "", hook_base)

            search_dir = hook_dir or out_dir
            preferred_file = os.path.join(search_dir, f"{hook_base}.{self.format_ext.lower()}")
            if os.path.isfile(preferred_file):
                return preferred_file

            if os.path.isdir(search_dir):
                fallback_temp = ""
                for fname in os.listdir(search_dir):
                    full = os.path.join(search_dir, fname)
                    if os.path.isfile(full) and fname.startswith(hook_base):
                        stem, ext = os.path.splitext(fname)
                        if ext.lower() in media_exts:
                            if re.search(r"\.f\d+$", stem):
                                if not fallback_temp:
                                    fallback_temp = full
                            else:
                                return full
                if fallback_temp:
                    return fallback_temp

        # Strategy 5: scan output directory for recently created media file matching title
        title = info.get("title", "") or self.title
        if title and os.path.isdir(out_dir):
            norm_prefix = re.sub(r"[^a-zA-Z0-9]+", "", title[:30]).lower()
            candidates = []
            for fname in os.listdir(out_dir):
                full = os.path.join(out_dir, fname)
                stem, ext = os.path.splitext(fname)
                if os.path.isfile(full) and ext.lower() in media_exts:
                    norm_fname = re.sub(r"[^a-zA-Z0-9]+", "", fname).lower()
                    if (title[:30] in fname) or (norm_prefix and norm_prefix in norm_fname):
                        is_temp = 1 if re.search(r"\.f\d+$", stem) else 0
                        candidates.append((is_temp, -os.path.getmtime(full), full))
            if candidates:
                candidates.sort()
                return candidates[0][2]

        return filepath

    def _postprocessor_hook(self, d: Dict[str, Any]):
        if self.is_cancelled:
            raise yt_dlp.utils.DownloadCancelled("Download cancelled by user.")

        status = d.get("status")
        pp = d.get("postprocessor", "")
        if self.on_log:
            self.on_log(f"[Processing] {pp}: {status}")


class YtDlpCustomLogger:
    """Redirects yt-dlp internal messages to callback."""

    def __init__(self, callback: Optional[Callable[[str], None]]):
        self.callback = callback
        self.last_error: str = ""

    def debug(self, msg: str):
        if self.callback and not msg.startswith("[debug] "):
            self.callback(f"[Debug] {msg}")

    def info(self, msg: str):
        if self.callback:
            self.callback(f"[Info] {msg}")

    def warning(self, msg: str):
        if self.callback:
            self.callback(f"[Warning] {msg}")

    def error(self, msg: str):
        self.last_error = msg
        if self.callback:
            self.callback(f"[Error] {msg}")
