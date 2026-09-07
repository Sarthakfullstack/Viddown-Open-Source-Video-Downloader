import os
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

HISTORY_FILE = Path(os.path.expanduser("~")) / ".ytdlp_gui" / "history.json"

class HistoryManager:
    """Manages persistent record of completed and attempted downloads."""

    def __init__(self):
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        self._history: List[Dict[str, Any]] = self._load()

    def _load(self) -> List[Dict[str, Any]]:
        if not HISTORY_FILE.exists():
            return []
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def _save(self) -> None:
        try:
            with open(HISTORY_FILE, "w", encoding="utf-8") as f:
                json.dump(self._history, f, indent=2)
        except Exception as e:
            print(f"Error saving history: {e}")

    def add_entry(self, entry: Dict[str, Any]) -> None:
        # Standardize entry structure
        item = {
            "id": entry.get("id", str(int(time.time() * 1000))),
            "url": entry.get("url", ""),
            "title": entry.get("title", "Untitled"),
            "uploader": entry.get("uploader", "Unknown Channel"),
            "thumbnail": entry.get("thumbnail", ""),
            "duration_string": entry.get("duration_string", "0:00"),
            "format": entry.get("format", "video"),
            "quality": entry.get("quality", "Best"),
            "filepath": entry.get("filepath", ""),
            "filesize_bytes": entry.get("filesize_bytes", 0),
            "filesize_str": entry.get("filesize_str", ""),
            "timestamp": entry.get("timestamp", int(time.time())),
            "status": entry.get("status", "Completed"), # Completed, Failed, Cancelled
            "error_msg": entry.get("error_msg", "")
        }
        # Insert at front
        self._history.insert(0, item)
        # Cap at 500 records
        if len(self._history) > 500:
            self._history = self._history[:500]
        self._save()

    def get_all(self) -> List[Dict[str, Any]]:
        return list(self._history)

    def remove_entry(self, entry_id: str) -> None:
        self._history = [h for h in self._history if h.get("id") != entry_id]
        self._save()

    def clear(self) -> None:
        self._history = []
        self._save()

history = HistoryManager()
