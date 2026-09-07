import threading
from typing import Callable, Optional, Dict, Any, List
import yt_dlp
from .config import config
from .ffmpeg_helper import FFmpegHelper

def format_duration(seconds: Optional[int]) -> str:
    if not seconds:
        return "00:00"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"

def format_views(count: Optional[int]) -> str:
    if not count:
        return "0"
    if count >= 1_000_000_000:
        return f"{count / 1_000_000_000:.1f}B"
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M"
    if count >= 1_000:
        return f"{count / 1_000:.1f}K"
    return str(count)

class InfoFetcher:
    """Fetches media information and available stream formats asynchronously."""

    @staticmethod
    def _build_ydl_opts(extract_flat: bool = False) -> Dict[str, Any]:
        opts: Dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "extract_flat": "in_playlist" if extract_flat else False,
            "socket_timeout": 15,
        }

        # FFmpeg location
        custom_ffmpeg = config.get("custom_ffmpeg_path")
        bin_dir = FFmpegHelper.get_bin_dir()
        ffmpeg_bin = FFmpegHelper.get_ffmpeg_path(custom_ffmpeg)
        if bin_dir:
            opts["ffmpeg_location"] = bin_dir
        elif ffmpeg_bin:
            opts["ffmpeg_location"] = ffmpeg_bin

        # Cookies
        browser = config.get("cookies_browser", "none")
        if browser and browser != "none":
            if browser == "custom":
                custom_file = config.get("custom_cookies_file", "")
                if custom_file:
                    opts["cookiefile"] = custom_file
            else:
                opts["cookiesfrombrowser"] = (browser,)

        # Proxy
        proxy = config.get("proxy_url", "")
        if proxy:
            opts["proxy"] = proxy

        return opts

    @classmethod
    def fetch_info_sync(cls, url: str, is_playlist_check: bool = True) -> Dict[str, Any]:
        """Synchronously extracts video or playlist info."""
        ydl_opts = cls._build_ydl_opts()

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            if not info:
                raise ValueError("Could not retrieve information for this URL.")

            # Check if it's a playlist
            if "entries" in info:
                entries_raw = list(info.get("entries", []))
                entries = []
                for idx, entry in enumerate(entries_raw):
                    if not entry:
                        continue
                    entries.append({
                        "index": idx + 1,
                        "id": entry.get("id", ""),
                        "title": entry.get("title", f"Video {idx + 1}"),
                        "url": entry.get("url") or entry.get("webpage_url") or f"https://www.youtube.com/watch?v={entry.get('id')}",
                        "duration": entry.get("duration", 0),
                        "duration_str": format_duration(entry.get("duration")),
                        "uploader": entry.get("uploader", "Unknown"),
                        "thumbnail": entry.get("thumbnail", "")
                    })

                return {
                    "is_playlist": True,
                    "id": info.get("id", ""),
                    "title": info.get("title", "Playlist"),
                    "uploader": info.get("uploader", "Various Artists"),
                    "entries_count": len(entries),
                    "entries": entries,
                    "thumbnail": entries[0]["thumbnail"] if entries else "",
                    "webpage_url": info.get("webpage_url", url)
                }

            # Single Video or Stream
            formats = info.get("formats", [])
            resolutions = set()
            audio_only = []

            for f in formats:
                h = f.get("height")
                vcodec = f.get("vcodec", "none")
                acodec = f.get("acodec", "none")

                if h and vcodec != "none":
                    resolutions.add(h)
                elif vcodec == "none" and acodec != "none":
                    audio_only.append(f)

            sorted_res = sorted(list(resolutions), reverse=True)
            res_labels = [f"{r}p" for r in sorted_res]
            if "Best (Auto)" not in res_labels:
                res_labels.insert(0, "Best (Auto)")

            return {
                "is_playlist": False,
                "id": info.get("id", ""),
                "title": info.get("title", "Unknown Title"),
                "uploader": info.get("uploader", info.get("channel", "Unknown Channel")),
                "uploader_url": info.get("uploader_url", ""),
                "duration": info.get("duration", 0),
                "duration_str": format_duration(info.get("duration")),
                "view_count": info.get("view_count", 0),
                "view_count_str": format_views(info.get("view_count")),
                "upload_date": info.get("upload_date", ""),
                "thumbnail": info.get("thumbnail", ""),
                "description": info.get("description", "")[:300] if info.get("description") else "",
                "available_resolutions": res_labels,
                "webpage_url": info.get("webpage_url", url),
                "extractor": info.get("extractor_key", "Generic"),
                "raw_info": info
            }

    @classmethod
    def fetch_info_async(cls, url: str, on_success: Callable[[Dict[str, Any]], None], on_error: Callable[[str], None]) -> threading.Thread:
        """Runs fetch_info in a worker thread."""
        def worker():
            try:
                data = cls.fetch_info_sync(url)
                on_success(data)
            except Exception as e:
                on_error(str(e))

        t = threading.Thread(target=worker, daemon=True)
        t.start()
        return t
