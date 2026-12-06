import os
import subprocess
from typing import Optional, Callable, Dict, Any
import customtkinter as ctk
from ..theme import *

class ProgressCard(ctk.CTkFrame):
    """Reusable visual card displaying real-time progress, stats, and a dedicated live Speed Meter bar."""

    def __init__(
        self,
        master,
        title: str = "Media Download",
        subtitle: str = "",
        on_cancel: Optional[Callable[[], None]] = None,
        **kwargs
    ):
        super().__init__(master, corner_radius=10, fg_color=CARD_BG_DARK, border_width=1, border_color=CARD_BORDER_DARK, **kwargs)
        self.on_cancel = on_cancel
        self.filepath: Optional[str] = None
        self.peak_speed_mbps = 0.0

        # Top row: Title and Status badge
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.pack(fill="x", padx=14, pady=(12, 4))

        self.title_lbl = ctk.CTkLabel(
            self.header_frame,
            text=title,
            font=FONT_BODY_BOLD,
            anchor="w",
            text_color=TEXT_PRIMARY_DARK
        )
        self.title_lbl.pack(side="left", fill="x", expand=True)

        self.status_badge = ctk.CTkLabel(
            self.header_frame,
            text="QUEUED",
            font=FONT_SMALL_BOLD,
            fg_color="#374151",
            text_color="#9CA3AF",
            corner_radius=6,
            padx=8,
            pady=2
        )
        self.status_badge.pack(side="right", padx=(8, 0))

        # 1. Main Download Progress Bar (0 to 100%)
        self.prog_bar = ctk.CTkProgressBar(self, height=8, corner_radius=4, progress_color=PRIMARY_COLOR, fg_color="#18191E")
        self.prog_bar.pack(fill="x", padx=14, pady=(6, 2))
        self.prog_bar.set(0.0)

        # Download Stats Row (Percent, Size, ETA, Cancel Button)
        self.stats_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.stats_frame.pack(fill="x", padx=14, pady=(2, 6))

        self.percent_lbl = ctk.CTkLabel(self.stats_frame, text="0.0%", font=FONT_SMALL_BOLD, text_color=TEXT_PRIMARY_DARK)
        self.percent_lbl.pack(side="left")

        self.size_lbl = ctk.CTkLabel(self.stats_frame, text="0 MB / 0 MB", font=FONT_SMALL, text_color=TEXT_SECONDARY_DARK)
        self.size_lbl.pack(side="left", padx=12)

        self.eta_lbl = ctk.CTkLabel(self.stats_frame, text="ETA: --:--", font=FONT_SMALL, text_color=TEXT_SECONDARY_DARK)
        self.eta_lbl.pack(side="left", padx=12)

        # Action button container (Cancel / Open)
        self.btn_cancel = ctk.CTkButton(
            self.stats_frame,
            text="Cancel",
            font=FONT_SMALL_BOLD,
            width=65,
            height=24,
            fg_color="#374151",
            hover_color=COLOR_DANGER,
            command=self._handle_cancel
        )
        self.btn_cancel.pack(side="right")

        self.btn_open = ctk.CTkButton(
            self.stats_frame,
            text="Open Folder",
            font=FONT_SMALL_BOLD,
            width=85,
            height=24,
            fg_color=PRIMARY_COLOR,
            hover_color=PRIMARY_HOVER,
            command=self._handle_open_folder
        )
        # Not packed initially, only on complete

        # 2. Dedicated Live Speed Meter Section
        self.speed_box = ctk.CTkFrame(self, fg_color="#181A20", corner_radius=6, border_width=1, border_color="#2A2D36")
        self.speed_box.pack(fill="x", padx=14, pady=(2, 12))

        speed_header_row = ctk.CTkFrame(self.speed_box, fg_color="transparent")
        speed_header_row.pack(fill="x", padx=10, pady=(6, 2))

        self.speed_icon_lbl = ctk.CTkLabel(
            speed_header_row,
            text="⚡ Download Speed:",
            font=FONT_SMALL_BOLD,
            text_color="#06B6D4" # Cyan accent
        )
        self.speed_icon_lbl.pack(side="left")

        self.speed_val_lbl = ctk.CTkLabel(
            speed_header_row,
            text="0.00 MB/s",
            font=FONT_SMALL_BOLD,
            text_color="#FFFFFF"
        )
        self.speed_val_lbl.pack(side="left", padx=6)

        self.peak_lbl = ctk.CTkLabel(
            speed_header_row,
            text="(Peak: 0.00 MB/s)",
            font=FONT_SMALL,
            text_color=TEXT_SECONDARY_DARK
        )
        self.peak_lbl.pack(side="left", padx=4)

        # Dynamic Speed Intensity Gauge Bar
        self.speed_bar = ctk.CTkProgressBar(
            self.speed_box,
            height=5,
            corner_radius=3,
            progress_color="#06B6D4",
            fg_color="#242731"
        )
        self.speed_bar.pack(fill="x", padx=10, pady=(2, 8))
        self.speed_bar.set(0.0)

    def update_progress(
        self,
        percent: float,
        speed_str: str,
        downloaded_str: str,
        total_str: str,
        eta_str: str,
        speed_mbps: float = 0.0
    ):
        # Update Main Progress Bar
        self.prog_bar.set(percent / 100.0)
        self.percent_lbl.configure(text=f"{percent:.1f}%")
        self.size_lbl.configure(text=f"{downloaded_str} / {total_str}")
        self.eta_lbl.configure(text=f"ETA: {eta_str}")
        if speed_str == "Processing...":
            self.set_status("PROCESSING", COLOR_WARNING)
        else:
            self.set_status("DOWNLOADING", COLOR_INFO)

        # Track Peak Speed
        if speed_mbps > self.peak_speed_mbps:
            self.peak_speed_mbps = speed_mbps

        # Update Live Speed Meter
        self.speed_val_lbl.configure(text=speed_str)
        if self.peak_speed_mbps > 0:
            self.peak_lbl.configure(text=f"(Peak: {self.peak_speed_mbps:.2f} MB/s)")

        # Calculate speed bar fraction (auto-scales with headroom)
        max_scale = max(15.0, self.peak_speed_mbps * 1.2)
        speed_fraction = min(1.0, max(0.0, speed_mbps / max_scale)) if max_scale > 0 else 0.0
        self.speed_bar.set(speed_fraction)

        # Dynamic Speed Bar Color based on intensity
        if speed_mbps >= 15.0:
            self.speed_bar.configure(progress_color="#A855F7") # Ultra fast: Cyber Purple
            self.speed_icon_lbl.configure(text_color="#A855F7")
        elif speed_mbps >= 5.0:
            self.speed_bar.configure(progress_color="#10B981") # Fast: Emerald Green
            self.speed_icon_lbl.configure(text_color="#10B981")
        else:
            self.speed_bar.configure(progress_color="#06B6D4") # Normal: Cyan
            self.speed_icon_lbl.configure(text_color="#06B6D4")

    def set_status(self, text: str, color: str = "#374151", text_color: str = "#FFFFFF"):
        self.status_badge.configure(text=text.upper(), fg_color=color, text_color=text_color)

    def set_completed(self, filepath: str = ""):
        self.filepath = filepath
        self.prog_bar.set(1.0)
        self.percent_lbl.configure(text="100%")
        self.eta_lbl.configure(text="Finished")
        self.set_status("COMPLETED", COLOR_SUCCESS)
        self.speed_bar.set(1.0)
        self.speed_bar.configure(progress_color=COLOR_SUCCESS)
        self.speed_val_lbl.configure(text="Done")
        self.btn_cancel.pack_forget()
        self.btn_open.pack(side="right")

    def set_failed(self, error_msg: str):
        self.set_status("FAILED", COLOR_DANGER)
        short_err = (error_msg or "Unknown error").strip().splitlines()[-1]
        if len(short_err) > 75:
            short_err = short_err[:72] + "..."
        self.speed_val_lbl.configure(text=short_err)
        self.eta_lbl.configure(text="Failed")
        self.btn_cancel.pack_forget()

    def set_cancelled(self):
        self.set_status("CANCELLED", COLOR_WARNING)
        self.speed_val_lbl.configure(text="Cancelled")
        self.btn_cancel.pack_forget()

    def _handle_cancel(self):
        if self.on_cancel:
            self.on_cancel()
        self.set_cancelled()

    def _handle_open_folder(self):
        if self.filepath and os.path.exists(self.filepath):
            try:
                if os.name == "nt":
                    subprocess.run(f'explorer /select,"{os.path.abspath(self.filepath)}"', shell=True)
                else:
                    folder = os.path.dirname(self.filepath)
                    os.system(f'open "{folder}"')
            except Exception:
                pass
        else:
            from core.config import config
            outdir = config.get("download_directory")
            if os.path.exists(outdir):
                if os.name == "nt":
                    os.startfile(outdir)
