import os
import sys
import shutil
import subprocess
from typing import Optional, Tuple

class FFmpegHelper:
    """Detects, locates, and validates FFmpeg and FFprobe on the system."""

    @staticmethod
    def get_bin_dir() -> Optional[str]:
        """Returns directory containing ffmpeg and ffprobe."""
        # 1. Check PyInstaller bundled temp dir or local bin/
        base_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        local_bin = os.path.join(base_dir, "bin")
        if os.path.exists(local_bin):
            ffmpeg_file = os.path.join(local_bin, "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
            if os.path.exists(ffmpeg_file):
                return local_bin

        # 2. Check static_ffmpeg
        try:
            import static_ffmpeg
            ffmpeg_exe, ffprobe_exe = static_ffmpeg.run.get_or_fetch_platform_executables_else_raise()
            if ffmpeg_exe and os.path.exists(ffmpeg_exe):
                return os.path.dirname(ffmpeg_exe)
        except Exception:
            pass

        # 3. Check imageio_ffmpeg
        try:
            import imageio_ffmpeg
            bundled = imageio_ffmpeg.get_ffmpeg_exe()
            if bundled and os.path.exists(bundled):
                return os.path.dirname(bundled)
        except Exception:
            pass

        return None

    @classmethod
    def get_ffmpeg_path(cls, custom_path: Optional[str] = None) -> Optional[str]:
        # 1. Custom path specified in settings
        if custom_path and os.path.exists(custom_path):
            if os.path.isfile(custom_path) and (custom_path.lower().endswith("ffmpeg.exe") or custom_path.lower().endswith("ffmpeg")):
                cls._add_to_path(os.path.dirname(custom_path))
                return custom_path
            exe_in_dir = os.path.join(custom_path, "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
            if os.path.exists(exe_in_dir):
                cls._add_to_path(custom_path)
                return exe_in_dir

        # 2. Check bin directory
        bin_dir = cls.get_bin_dir()
        if bin_dir:
            cls._add_to_path(bin_dir)
            ffmpeg_file = os.path.join(bin_dir, "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
            if os.path.exists(ffmpeg_file):
                return ffmpeg_file

        # 3. System PATH
        which_path = shutil.which("ffmpeg")
        if which_path and os.path.exists(which_path):
            return which_path

        # 4. Common Windows installation directories
        common_paths = [
            r"C:\ffmpeg\bin\ffmpeg.exe",
            r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
            os.path.expanduser(r"~\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"),
            os.path.expanduser(r"~\scoop\apps\ffmpeg\current\bin\ffmpeg.exe"),
        ]
        for path in common_paths:
            if os.path.exists(path):
                cls._add_to_path(os.path.dirname(path))
                return path

        return None

    @staticmethod
    def _add_to_path(directory: str):
        if directory and os.path.exists(directory):
            curr_path = os.environ.get("PATH", "")
            if directory not in curr_path:
                os.environ["PATH"] = directory + os.pathsep + curr_path

    @classmethod
    def get_status(cls, custom_path: Optional[str] = None) -> Tuple[bool, str, str]:
        """Returns (is_available, ffmpeg_path, version_or_message)"""
        path = cls.get_ffmpeg_path(custom_path)
        if not path:
            return False, "", "FFmpeg not detected. Some formats (1080p+, MP3) require FFmpeg."

        try:
            result = subprocess.run(
                [path, "-version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                timeout=5
            )
            first_line = result.stdout.splitlines()[0] if result.stdout else "FFmpeg available"
            return True, path, first_line
        except Exception as e:
            return True, path, f"FFmpeg found at {path} ({str(e)})"
