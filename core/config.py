import os
import json
from pathlib import Path
from typing import Any, Dict

CONFIG_DIR = Path(os.path.expanduser("~")) / ".ytdlp_gui"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_DOWNLOAD_DIR = str(Path(os.path.expanduser("~")) / "Downloads" / "YT-Downloader")

DEFAULT_CONFIG: Dict[str, Any] = {
    # Download Destination
    "download_directory": DEFAULT_DOWNLOAD_DIR,
    "filename_template": "%(title)s.%(ext)s",
    "open_folder_on_finish": False,

    # Video Settings
    "video_quality": "Best (Auto)",
    "video_format": "mp4",
    "prefer_codec": "h264", # h264, vp9, av1, any

    # Audio Settings
    "audio_format": "mp3",
    "audio_quality": "320k", # 320k, 256k, 192k, 128k

    # Subtitles
    "download_subtitles": False,
    "embed_subtitles": False,
    "auto_generated_subtitles": True,
    "subtitle_languages": "en,es,fr,de,hi,ja,ko",

    # Metadata & Tags
    "embed_thumbnail": True,
    "embed_metadata": True,
    "embed_chapters": True,

    # Authentication / Cookies (For age-restricted, members, private videos)
    "cookies_browser": "none", # none, brave, chrome, edge, firefox, opera, custom
    "custom_cookies_file": "",

    # Network & Performance
    "speed_limit_mbps": 0, # 0 = Unlimited
    "max_concurrent_downloads": 3,
    "proxy_url": "",

    # External Tools
    "custom_ffmpeg_path": "",

    # Extension Bridge Server
    "bridge_enabled": True,
    "bridge_port": 48922,
    "auto_start_from_extension": False,

    # UI Theme
    "appearance_mode": "Dark", # Dark, Light, System
    "accent_theme": "blue" # blue, green, dark-blue
}

class ConfigManager:
    """Manages persistent application settings via JSON."""

    def __init__(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        # Ensure default download dir exists or can be created
        try:
            Path(DEFAULT_DOWNLOAD_DIR).mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
        self._config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        if not CONFIG_FILE.exists():
            self._save(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()

        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                # Merge defaults for any missing keys
                config = DEFAULT_CONFIG.copy()
                config.update(saved)
                return config
        except Exception:
            return DEFAULT_CONFIG.copy()

    def _save(self, data: Dict[str, Any]) -> None:
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            print(f"Error saving config: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        return self._config.get(key, default if default is not None else DEFAULT_CONFIG.get(key))

    def set(self, key: str, value: Any) -> None:
        self._config[key] = value
        self._save(self._config)

    def update_multiple(self, values: Dict[str, Any]) -> None:
        self._config.update(values)
        self._save(self._config)

    def reset_to_defaults(self) -> None:
        self._config = DEFAULT_CONFIG.copy()
        self._save(self._config)

# Global singleton
config = ConfigManager()
