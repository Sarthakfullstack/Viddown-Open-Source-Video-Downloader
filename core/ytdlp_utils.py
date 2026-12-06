import os
import shutil
from typing import Any, Dict
from .config import config
from .ffmpeg_helper import FFmpegHelper


def detect_js_runtimes() -> Dict[str, Dict[str, str]]:
    """Detects installed JavaScript runtimes (deno, node, bun) for yt-dlp EJS."""
    runtimes: Dict[str, Dict[str, str]] = {}
    fallback_paths = {
        "deno": [os.path.expanduser(r"~\.deno\bin\deno.exe")],
        "node": [
            r"C:\Program Files\nodejs\node.exe",
            r"C:\Program Files (x86)\nodejs\node.exe",
        ],
        "bun": [os.path.expanduser(r"~\.bun\bin\bun.exe")],
    }

    for runtime in ("deno", "node", "bun"):
        exe = shutil.which(runtime)
        if not exe and os.name == "nt":
            for candidate in fallback_paths.get(runtime, []):
                if os.path.exists(candidate):
                    exe = candidate
                    break
        if exe and os.path.exists(exe):
            runtimes[runtime] = {"path": exe}

    return runtimes


def build_base_ydl_opts() -> Dict[str, Any]:
    """Builds shared yt-dlp options for FFmpeg, cookies, proxy, and JS runtimes."""
    opts: Dict[str, Any] = {}

    # FFmpeg location (prefer directory containing both ffmpeg & ffprobe)
    custom_ffmpeg = config.get("custom_ffmpeg_path")
    bin_dir = FFmpegHelper.get_bin_dir()
    ffmpeg_bin = FFmpegHelper.get_ffmpeg_path(custom_ffmpeg)
    if custom_ffmpeg and os.path.exists(custom_ffmpeg):
        opts["ffmpeg_location"] = custom_ffmpeg
    elif bin_dir:
        opts["ffmpeg_location"] = bin_dir
    elif ffmpeg_bin:
        opts["ffmpeg_location"] = ffmpeg_bin

    # JS Runtimes for YouTube challenge solving
    js_runtimes = detect_js_runtimes()
    if js_runtimes:
        opts["js_runtimes"] = js_runtimes

    # Cookies
    browser = config.get("cookies_browser", "none")
    if browser and browser != "none":
        if browser == "custom":
            custom_file = config.get("custom_cookies_file", "")
            if custom_file and os.path.exists(custom_file):
                opts["cookiefile"] = custom_file
        else:
            opts["cookiesfrombrowser"] = (browser,)

    # Proxy
    proxy = config.get("proxy_url", "")
    if proxy:
        opts["proxy"] = proxy

    return opts
