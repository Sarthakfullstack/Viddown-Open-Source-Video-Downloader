import os
import sys
from pathlib import Path

# Ensure project root is in python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# In PyInstaller --noconsole mode on Windows, sys.stdout/sys.stderr are None.
# Redirect them safely to a log file (or os.devnull) so libraries never fail writing to None.
if sys.stdout is None or sys.stderr is None:
    try:
        log_dir = Path(os.path.expanduser("~")) / ".ytdlp_gui"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_file = open(log_dir / "app.log", "a", encoding="utf-8", buffering=1)
        if sys.stdout is None:
            sys.stdout = log_file
        if sys.stderr is None:
            sys.stderr = log_file
    except Exception:
        devnull = open(os.devnull, "w", encoding="utf-8")
        if sys.stdout is None:
            sys.stdout = devnull
        if sys.stderr is None:
            sys.stderr = devnull

from ui.app import MainWindow


def main():
    try:
        app = MainWindow()
        app.mainloop()
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
