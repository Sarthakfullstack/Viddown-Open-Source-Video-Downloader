import os
import queue
import threading
import tkinter as tk
from typing import Optional, Dict, Any
import customtkinter as ctk
from tkinter import filedialog, messagebox

from ..theme import *
from ..components.thumbnail_loader import ThumbnailLoader, create_placeholder_image
from ..components.progress_card import ProgressCard
from core.config import config
from core.info_fetcher import InfoFetcher
from core.downloader import DownloadTask

class DownloadView(ctk.CTkFrame):
    """Main view for fetching video info and downloading single media items."""

    def __init__(self, master, log_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.log_callback = log_callback
        self.current_video_info: Optional[Dict[str, Any]] = None
        self.active_task: Optional[DownloadTask] = None
        self.tasks = []
        self._fetch_gen = 0
        self._ui_queue: "queue.Queue[tuple]" = queue.Queue()
        self.placeholder_img = create_placeholder_image(200, 112)

        self._build_ui()
        self.after(50, self._poll_ui_queue)

    def _poll_ui_queue(self):
        while True:
            try:
                fn = self._ui_queue.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception as e:
                if self.log_callback:
                    self.log_callback(f"[UI Error] {e}")
        try:
            self.after(50, self._poll_ui_queue)
        except tk.TclError:
            pass

    def _build_ui(self):
        # Scrollable container for flexible screen sizes
        self.scroll_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_container.pack(fill="both", expand=True, padx=20, pady=10)

        # Header Title
        header_lbl = ctk.CTkLabel(
            self.scroll_container,
            text="Universal Media Downloader",
            font=FONT_HEADING,
            text_color=TEXT_PRIMARY_DARK
        )
        header_lbl.pack(anchor="w", pady=(0, 4))

        subtitle_lbl = ctk.CTkLabel(
            self.scroll_container,
            text="Download 4K/HD video or crystal-clear audio from YouTube, Twitch, TikTok, and 1000+ sites",
            font=FONT_BODY,
            text_color=TEXT_SECONDARY_DARK
        )
        subtitle_lbl.pack(anchor="w", pady=(0, 15))

        # --- 1. URL Input Bar ---
        url_frame = ctk.CTkFrame(self.scroll_container, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)
        url_frame.pack(fill="x", pady=(0, 15))

        self.url_entry = ctk.CTkEntry(
            url_frame,
            placeholder_text="Paste YouTube or video link here (e.g. https://www.youtube.com/watch?v=...)",
            height=42,
            font=FONT_BODY,
            fg_color="#1E1F24",
            border_width=0
        )
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(12, 8), pady=8)
        self.url_entry.bind("<Return>", lambda e: self.fetch_info())

        btn_paste = ctk.CTkButton(
            url_frame,
            text="📋 Paste",
            font=FONT_BODY_BOLD,
            width=80,
            height=34,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self._paste_clipboard
        )
        btn_paste.pack(side="left", padx=4, pady=8)

        self.btn_fetch = ctk.CTkButton(
            url_frame,
            text="🔍 Fetch Info",
            font=FONT_BODY_BOLD,
            width=100,
            height=34,
            fg_color=PRIMARY_COLOR,
            hover_color=PRIMARY_HOVER,
            command=self.fetch_info
        )
        self.btn_fetch.pack(side="left", padx=(4, 12), pady=8)

        # --- 2. Video Preview Card ---
        self.preview_card = ctk.CTkFrame(self.scroll_container, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)
        self.preview_card.pack(fill="x", pady=(0, 15))

        preview_inner = ctk.CTkFrame(self.preview_card, fg_color="transparent")
        preview_inner.pack(fill="x", padx=15, pady=15)

        # Thumbnail Label
        self.thumb_label = ctk.CTkLabel(preview_inner, text="", image=self.placeholder_img, width=200, height=112, corner_radius=8)
        self.thumb_label.pack(side="left", padx=(0, 16))

        # Details Column
        details_col = ctk.CTkFrame(preview_inner, fg_color="transparent")
        details_col.pack(side="left", fill="both", expand=True)

        self.video_title_lbl = ctk.CTkLabel(
            details_col,
            text="Ready to download",
            font=FONT_SUBHEADING,
            text_color=TEXT_PRIMARY_DARK,
            anchor="w",
            wraplength=480,
            justify="left"
        )
        self.video_title_lbl.pack(anchor="w", fill="x")

        self.video_meta_lbl = ctk.CTkLabel(
            details_col,
            text="Paste a link above or use the Brave extension to begin",
            font=FONT_BODY,
            text_color=TEXT_SECONDARY_DARK,
            anchor="w"
        )
        self.video_meta_lbl.pack(anchor="w", fill="x", pady=(4, 8))

        # Meta pills (Duration & Views)
        self.pills_frame = ctk.CTkFrame(details_col, fg_color="transparent")
        self.pills_frame.pack(anchor="w")

        self.pill_duration = ctk.CTkLabel(
            self.pills_frame,
            text="⏱ --:--",
            font=FONT_SMALL_BOLD,
            fg_color="#374151",
            text_color="#E5E7EB",
            corner_radius=4,
            padx=8,
            pady=2
        )
        self.pill_duration.pack(side="left", padx=(0, 8))

        self.pill_views = ctk.CTkLabel(
            self.pills_frame,
            text="👁 -- views",
            font=FONT_SMALL_BOLD,
            fg_color="#374151",
            text_color="#E5E7EB",
            corner_radius=4,
            padx=8,
            pady=2
        )
        self.pill_views.pack(side="left")

        # --- 3. Download Configuration Card ---
        options_card = ctk.CTkFrame(self.scroll_container, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)
        options_card.pack(fill="x", pady=(0, 15))

        options_inner = ctk.CTkFrame(options_card, fg_color="transparent")
        options_inner.pack(fill="x", padx=16, pady=16)

        # Mode Selection (Video / Audio)
        mode_row = ctk.CTkFrame(options_inner, fg_color="transparent")
        mode_row.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(mode_row, text="Download Mode:", font=FONT_BODY_BOLD, text_color=TEXT_PRIMARY_DARK, width=130, anchor="w").pack(side="left")

        self.mode_var = ctk.StringVar(value="video")
        self.seg_mode = ctk.CTkSegmentedButton(
            mode_row,
            values=["Video (MP4/MKV)", "Audio Only (MP3/FLAC)"],
            command=self._on_mode_change,
            selected_color=PRIMARY_COLOR,
            selected_hover_color=PRIMARY_HOVER,
            height=32
        )
        self.seg_mode.set("Video (MP4/MKV)")
        self.seg_mode.pack(side="left", fill="x", expand=True)

        # Quality & Format Row
        self.format_row = ctk.CTkFrame(options_inner, fg_color="transparent")
        self.format_row.pack(fill="x", pady=(0, 12))

        self.lbl_quality = ctk.CTkLabel(self.format_row, text="Quality / Resolution:", font=FONT_BODY_BOLD, text_color=TEXT_PRIMARY_DARK, width=130, anchor="w")
        self.lbl_quality.pack(side="left")

        self.opt_quality = ctk.CTkOptionMenu(
            self.format_row,
            values=["Best (Auto)", "2160p (4K)", "1440p (2K)", "1080p (FHD)", "720p (HD)", "480p", "360p"],
            width=160,
            fg_color="#1E1F24",
            button_color="#374151",
            button_hover_color="#4B5563"
        )
        self.opt_quality.pack(side="left", padx=(0, 16))

        self.lbl_format = ctk.CTkLabel(self.format_row, text="Format:", font=FONT_BODY_BOLD, text_color=TEXT_PRIMARY_DARK)
        self.lbl_format.pack(side="left", padx=(0, 8))

        self.opt_format = ctk.CTkOptionMenu(
            self.format_row,
            values=["mp4", "mkv", "webm"],
            width=100,
            fg_color="#1E1F24",
            button_color="#374151",
            button_hover_color="#4B5563"
        )
        self.opt_format.pack(side="left")

        # Destination Folder Row
        dest_row = ctk.CTkFrame(options_inner, fg_color="transparent")
        dest_row.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(dest_row, text="Save Folder:", font=FONT_BODY_BOLD, text_color=TEXT_PRIMARY_DARK, width=130, anchor="w").pack(side="left")

        self.dest_path_lbl = ctk.CTkLabel(
            dest_row,
            text=config.get("download_directory"),
            font=FONT_SMALL,
            text_color=TEXT_SECONDARY_DARK,
            anchor="w",
            fg_color="#1E1F24",
            corner_radius=6,
            padx=10,
            pady=6
        )
        self.dest_path_lbl.pack(side="left", fill="x", expand=True, padx=(0, 10))

        btn_browse = ctk.CTkButton(
            dest_row,
            text="📂 Browse",
            width=90,
            height=30,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self._choose_destination
        )
        btn_browse.pack(side="right")

        # Quick toggles (Thumbnail embed, Subtitles)
        toggles_row = ctk.CTkFrame(options_inner, fg_color="transparent")
        toggles_row.pack(fill="x", pady=(8, 0))

        self.chk_thumb = ctk.CTkCheckBox(toggles_row, text="Embed Cover Art & Metadata", font=FONT_BODY, fg_color=PRIMARY_COLOR, hover_color=PRIMARY_HOVER)
        self.chk_thumb.pack(side="left", padx=(130, 20))
        if config.get("embed_thumbnail", True):
            self.chk_thumb.select()

        self.chk_subs = ctk.CTkCheckBox(toggles_row, text="Embed Subtitles (CC)", font=FONT_BODY, fg_color=PRIMARY_COLOR, hover_color=PRIMARY_HOVER)
        self.chk_subs.pack(side="left")
        if config.get("embed_subtitles", False):
            self.chk_subs.select()

        # --- 4. Large Action Download Button ---
        self.btn_download = ctk.CTkButton(
            self.scroll_container,
            text="⬇  START DOWNLOAD",
            font=FONT_SUBHEADING,
            height=48,
            fg_color=PRIMARY_COLOR,
            hover_color=PRIMARY_HOVER,
            corner_radius=8,
            command=self.start_download
        )
        self.btn_download.pack(fill="x", pady=(5, 15))

        # --- 5. Active Progress Section ---
        self.progress_container = ctk.CTkFrame(self.scroll_container, fg_color="transparent")
        self.progress_container.pack(fill="x", pady=(0, 20))

    def _paste_clipboard(self):
        try:
            text = self.clipboard_get()
            if text:
                self.url_entry.delete(0, "end")
                self.url_entry.insert(0, text.strip())
                self.fetch_info()
        except Exception:
            pass

    def load_url_from_external(
        self,
        url: str,
        auto_start: bool = False,
        mode: Optional[str] = None,
        quality: Optional[str] = None,
        format_ext: Optional[str] = None,
        embed_subs: Optional[bool] = None,
    ):
        """Called when extension or external command sends a URL with optional preset."""
        self.url_entry.delete(0, "end")
        self.url_entry.insert(0, url)

        # Apply mode/format/quality presets if provided by extension
        if mode == "audio":
            self.seg_mode.set("Audio Only (MP3/FLAC)")
            self._on_mode_change("Audio Only (MP3/FLAC)")
            if format_ext and format_ext in ["mp3", "m4a", "flac", "aac", "wav", "opus"]:
                self.opt_format.set(format_ext)
            if quality:
                for opt in ["320 kbps (High)", "256 kbps", "192 kbps (Medium)", "128 kbps (Standard)"]:
                    if quality.replace("k", "").strip() in opt:
                        self.opt_quality.set(opt)
                        break
        elif mode == "video":
            self.seg_mode.set("Video (MP4/MKV)")
            self._on_mode_change("Video (MP4/MKV)")
            if format_ext and format_ext in ["mp4", "mkv", "webm"]:
                self.opt_format.set(format_ext)
            if quality:
                self.opt_quality.set(quality)

        if embed_subs is not None:
            if embed_subs:
                self.chk_subs.select()
            else:
                self.chk_subs.deselect()

        self._pending_ext_quality = quality if mode == "video" else None
        self.fetch_info(auto_start=auto_start)

    def fetch_info(self, auto_start: bool = False):
        url = self.url_entry.get().strip()
        if not url:
            return

        self._fetch_gen += 1
        gen = self._fetch_gen

        self.btn_fetch.configure(state="disabled", text="Loading...")
        self.video_title_lbl.configure(text="Fetching stream information...")
        self.video_meta_lbl.configure(text="Contacting extractor...")
        if self.log_callback:
            self.log_callback(f"[Fetch] Extracting stream info: {url}")

        def on_success(data: Dict[str, Any]):
            self._ui_queue.put(lambda g=gen, d=data, a=auto_start: self._apply_info(d, a) if g == self._fetch_gen else None)

        def on_error(err: str):
            self._ui_queue.put(lambda g=gen, e=err: self._apply_info_error(e) if g == self._fetch_gen else None)

        InfoFetcher.fetch_info_async(url, on_success, on_error, allow_playlist=False)

    def _apply_info(self, data: Dict[str, Any], auto_start: bool = False):
        self.btn_fetch.configure(state="normal", text="🔍 Fetch Info")
        self.current_video_info = data

        title = data.get("title", "Untitled")
        self.video_title_lbl.configure(text=title)

        uploader = data.get("uploader", "Unknown Channel")
        self.video_meta_lbl.configure(text=f"Channel: {uploader}")

        dur = data.get("duration_str", "--:--")
        if data.get("is_playlist"):
            count = data.get("entries_count", 0)
            self.pill_duration.configure(text=f"📋 Playlist")
            self.pill_views.configure(text=f"🎬 {count} videos")
        else:
            self.pill_duration.configure(text=f"⏱ {dur}")
            views = data.get("view_count_str", "0")
            self.pill_views.configure(text=f"👁 {views} views")

        # Load Thumbnail (marshal back to main Tk thread via queue)
        thumb_url = data.get("thumbnail")
        if thumb_url:
            ThumbnailLoader.load_async(
                thumb_url,
                target_size=(200, 112),
                on_loaded=lambda img: self._ui_queue.put(lambda i=img: self.thumb_label.configure(image=i)),
                placeholder=self.placeholder_img
            )
        else:
            self.thumb_label.configure(image=self.placeholder_img)

        # Update available resolutions (only in video mode, preserving any extension-requested target)
        resolutions = data.get("available_resolutions", [])
        is_audio = "Audio" in self.seg_mode.get()
        if resolutions and not is_audio:
            self.opt_quality.configure(values=resolutions)
            pending_q = getattr(self, "_pending_ext_quality", None)
            self._pending_ext_quality = None
            if pending_q:
                # Match e.g. "1080p" inside "1080p (FHD)" or pick closest match
                matched = next((r for r in resolutions if r == pending_q or r.split()[0] in pending_q), None)
                self.opt_quality.set(matched or resolutions[0])
            else:
                self.opt_quality.set(resolutions[0])

        if auto_start:
            self.start_download()

    def _apply_info_error(self, err: str):
        self.btn_fetch.configure(state="normal", text="🔍 Fetch Info")
        self.video_title_lbl.configure(text="Error Fetching Info")
        self.video_meta_lbl.configure(text=f"{err[:120]}...")
        if self.log_callback:
            self.log_callback(f"[Error Fetching Info] {err}")

    def _on_mode_change(self, mode_val: str):
        if "Audio" in mode_val:
            self.lbl_quality.configure(text="Audio Quality:")
            self.opt_quality.configure(values=["320 kbps (High)", "256 kbps", "192 kbps (Medium)", "128 kbps (Standard)"])
            self.opt_quality.set("320 kbps (High)")
            self.lbl_format.configure(text="Audio Format:")
            self.opt_format.configure(values=["mp3", "m4a", "flac", "aac", "wav", "opus"])
            self.opt_format.set("mp3")
        else:
            self.lbl_quality.configure(text="Quality / Resolution:")
            res_list = self.current_video_info.get("available_resolutions", ["Best (Auto)", "1080p", "720p", "480p", "360p"]) if self.current_video_info else ["Best (Auto)", "2160p (4K)", "1440p (2K)", "1080p (FHD)", "720p (HD)", "480p", "360p"]
            self.opt_quality.configure(values=res_list)
            self.opt_quality.set(res_list[0])
            self.lbl_format.configure(text="Format:")
            self.opt_format.configure(values=["mp4", "mkv", "webm"])
            self.opt_format.set("mp4")

    def _choose_destination(self):
        curr = config.get("download_directory")
        chosen = filedialog.askdirectory(initialdir=curr, title="Select Output Folder")
        if chosen:
            config.set("download_directory", chosen)
            self.dest_path_lbl.configure(text=chosen)

    def start_download(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Please enter or paste a valid video URL.")
            return

        is_audio = "Audio" in self.seg_mode.get()
        mode = "audio" if is_audio else "video"

        quality_val = self.opt_quality.get()
        format_val = self.opt_format.get()
        embed_thumb = bool(self.chk_thumb.get())
        embed_subs = bool(self.chk_subs.get())

        title = self.current_video_info.get("title", "Media Download") if self.current_video_info else "Media Download"
        thumb = self.current_video_info.get("thumbnail", "") if self.current_video_info else ""

        # Create progress card and bind task directly so Cancel targets this specific job
        card = ProgressCard(
            self.progress_container,
            title=title
        )
        card.pack(fill="x", pady=(0, 10))

        # Build download task
        task = DownloadTask(
            url=url,
            mode=mode,
            quality=quality_val,
            format_ext=format_val,
            audio_quality="320k" if "320" in quality_val else "256k" if "256" in quality_val else "192k" if "192" in quality_val else "128k",
            embed_thumb=embed_thumb,
            embed_subs=embed_subs,
            title=title,
            thumbnail=thumb,
            on_progress=lambda d, c=card: self._ui_queue.put(lambda d=d, c=c: self._on_task_progress(c, d)),
            on_finish=lambda res, c=card: self._ui_queue.put(lambda res=res, c=c: self._on_task_finish(c, res)),
            on_error=lambda err, c=card: self._ui_queue.put(lambda err=err, c=c: self._on_task_error(c, err)),
            on_log=self.log_callback
        )
        card.on_cancel = task.cancel
        self.active_task = task
        self.tasks.append(task)

        task.start()
        card.set_status("STARTING", COLOR_INFO)

    def refresh_defaults(self):
        """Refreshes folder and defaults after settings are changed."""
        self.dest_path_lbl.configure(text=config.get("download_directory"))
        if config.get("embed_thumbnail", True):
            self.chk_thumb.select()
        else:
            self.chk_thumb.deselect()
        if config.get("embed_subtitles", False):
            self.chk_subs.select()
        else:
            self.chk_subs.deselect()

    def _on_task_progress(self, card: ProgressCard, d: Dict[str, Any]):
        card.update_progress(
            percent=d.get("percent", 0.0),
            speed_str=d.get("speed_str", ""),
            downloaded_str=d.get("downloaded_str", ""),
            total_str=d.get("total_str", ""),
            eta_str=d.get("eta_str", ""),
            speed_mbps=d.get("speed_mbps", 0.0)
        )

    def _on_task_finish(self, card: ProgressCard, res: Dict[str, Any]):
        card.set_completed(res.get("filepath", ""))
        if self.log_callback:
            self.log_callback(f"[Success] Download finished: {res.get('title')}")

    def _on_task_error(self, card: ProgressCard, err: str):
        card.set_failed(err)
        if self.log_callback:
            self.log_callback(f"[Download Error] {err}")

    def _cancel_current_task(self):
        if self.active_task:
            self.active_task.cancel()
