import os
import queue
import threading
import tkinter as tk
from typing import Optional, List, Dict, Any
import customtkinter as ctk
from tkinter import messagebox

from ..theme import *
from ..components.progress_card import ProgressCard
from core.config import config
from core.info_fetcher import InfoFetcher
from core.downloader import DownloadTask

class BatchView(ctk.CTkFrame):
    """View for multi-URL batch queues and YouTube Playlist downloads."""

    def __init__(self, master, log_callback=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.log_callback = log_callback
        self.playlist_data: Optional[Dict[str, Any]] = None
        self.tasks: List[DownloadTask] = []
        self._ui_queue: "queue.Queue" = queue.Queue()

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
                    self.log_callback(f"[Batch UI Error] {e}")
        try:
            self.after(50, self._poll_ui_queue)
        except tk.TclError:
            pass

    def _build_ui(self):
        self.scroll_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_container.pack(fill="both", expand=True, padx=20, pady=10)

        # Header Title
        ctk.CTkLabel(
            self.scroll_container,
            text="Batch & Playlist Downloader",
            font=FONT_HEADING,
            text_color=TEXT_PRIMARY_DARK
        ).pack(anchor="w", pady=(0, 4))

        ctk.CTkLabel(
            self.scroll_container,
            text="Download entire playlists, channels, or paste a list of multiple video links",
            font=FONT_BODY,
            text_color=TEXT_SECONDARY_DARK
        ).pack(anchor="w", pady=(0, 15))

        # Mode Tabs: Multi-Link vs Playlist
        self.seg_batch_mode = ctk.CTkSegmentedButton(
            self.scroll_container,
            values=["Multiple URLs List", "YouTube Playlist / Channel"],
            command=self._on_batch_mode_switch,
            selected_color=PRIMARY_COLOR,
            selected_hover_color=PRIMARY_HOVER,
            height=34
        )
        self.seg_batch_mode.set("Multiple URLs List")
        self.seg_batch_mode.pack(fill="x", pady=(0, 15))

        # --- Tab 1: Multiple URLs Frame ---
        self.multi_frame = ctk.CTkFrame(self.scroll_container, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)
        self.multi_frame.pack(fill="x", pady=(0, 15))

        multi_inner = ctk.CTkFrame(self.multi_frame, fg_color="transparent")
        multi_inner.pack(fill="x", padx=15, pady=15)

        ctk.CTkLabel(multi_inner, text="Paste Multiple URLs (One per line):", font=FONT_BODY_BOLD, text_color=TEXT_PRIMARY_DARK).pack(anchor="w", pady=(0, 6))

        self.txt_urls = ctk.CTkTextbox(
            multi_inner,
            height=130,
            font=FONT_MONO,
            fg_color="#1E1F24",
            border_width=0
        )
        self.txt_urls.pack(fill="x", pady=(0, 10))

        # --- Tab 2: Playlist Frame (Initially Hidden) ---
        self.playlist_frame = ctk.CTkFrame(self.scroll_container, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)

        pl_inner = ctk.CTkFrame(self.playlist_frame, fg_color="transparent")
        pl_inner.pack(fill="x", padx=15, pady=15)

        ctk.CTkLabel(pl_inner, text="YouTube Playlist / Channel URL:", font=FONT_BODY_BOLD, text_color=TEXT_PRIMARY_DARK).pack(anchor="w", pady=(0, 6))

        pl_input_row = ctk.CTkFrame(pl_inner, fg_color="transparent")
        pl_input_row.pack(fill="x", pady=(0, 10))

        self.entry_playlist_url = ctk.CTkEntry(
            pl_input_row,
            placeholder_text="https://www.youtube.com/playlist?list=...",
            height=38,
            font=FONT_BODY,
            fg_color="#1E1F24",
            border_width=0
        )
        self.entry_playlist_url.pack(side="left", fill="x", expand=True, padx=(0, 10))

        self.btn_load_playlist = ctk.CTkButton(
            pl_input_row,
            text="Load Playlist",
            font=FONT_BODY_BOLD,
            width=120,
            height=38,
            fg_color=PRIMARY_COLOR,
            hover_color=PRIMARY_HOVER,
            command=self._load_playlist
        )
        self.btn_load_playlist.pack(side="right")

        # Playlist Info & Range filter
        self.pl_summary_lbl = ctk.CTkLabel(pl_inner, text="No playlist loaded yet.", font=FONT_BODY, text_color=TEXT_SECONDARY_DARK)
        self.pl_summary_lbl.pack(anchor="w", pady=(0, 6))

        range_row = ctk.CTkFrame(pl_inner, fg_color="transparent")
        range_row.pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(range_row, text="Download Range (e.g. 1-10 or 1,3,5):", font=FONT_BODY, text_color=TEXT_PRIMARY_DARK).pack(side="left", padx=(0, 10))

        self.entry_range = ctk.CTkEntry(range_row, placeholder_text="All", width=120, height=28, fg_color="#1E1F24", border_width=0)
        self.entry_range.pack(side="left")

        # --- Batch Options & Execution ---
        batch_opts = ctk.CTkFrame(self.scroll_container, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)
        batch_opts.pack(fill="x", pady=(0, 15))

        opts_inner = ctk.CTkFrame(batch_opts, fg_color="transparent")
        opts_inner.pack(fill="x", padx=15, pady=15)

        opt_row = ctk.CTkFrame(opts_inner, fg_color="transparent")
        opt_row.pack(fill="x")

        ctk.CTkLabel(opt_row, text="Format:", font=FONT_BODY_BOLD, text_color=TEXT_PRIMARY_DARK).pack(side="left", padx=(0, 8))
        self.opt_batch_format = ctk.CTkOptionMenu(
            opt_row,
            values=["Video (MP4 - Best)", "Video (MKV - Best)", "Audio (MP3 - 320k)", "Audio (M4A)"],
            width=180,
            fg_color="#1E1F24",
            button_color="#374151"
        )
        self.opt_batch_format.pack(side="left", padx=(0, 20))

        self.chk_batch_meta = ctk.CTkCheckBox(opt_row, text="Embed Metadata & Covers", font=FONT_BODY, fg_color=PRIMARY_COLOR, hover_color=PRIMARY_HOVER)
        self.chk_batch_meta.pack(side="left")
        self.chk_batch_meta.select()

        # Batch Start Button
        self.btn_start_batch = ctk.CTkButton(
            self.scroll_container,
            text="⬇  START BATCH DOWNLOAD",
            font=FONT_SUBHEADING,
            height=44,
            fg_color=PRIMARY_COLOR,
            hover_color=PRIMARY_HOVER,
            corner_radius=8,
            command=self.start_batch
        )
        self.btn_start_batch.pack(fill="x", pady=(0, 15))

        # Progress Queue Container
        self.queue_container = ctk.CTkFrame(self.scroll_container, fg_color="transparent")
        self.queue_container.pack(fill="x", pady=(0, 20))

    def load_urls_from_external(
        self,
        urls: List[str],
        mode: str = "video",
        format_ext: str = "mp4",
        auto_start: bool = False,
    ):
        """Loads a list of URLs received from the browser extension into the batch queue."""
        self.seg_batch_mode.set("Multiple URLs List")
        self._on_batch_mode_switch("Multiple URLs List")

        self.txt_urls.delete("1.0", "end")
        self.txt_urls.insert("1.0", "\n".join(urls))

        if mode == "audio":
            self.opt_batch_format.set("Audio (M4A)" if format_ext == "m4a" else "Audio (MP3 - 320k)")
        else:
            self.opt_batch_format.set("Video (MKV - Best)" if format_ext == "mkv" else "Video (MP4 - Best)")

        if auto_start:
            self.start_batch()

    def _on_batch_mode_switch(self, mode: str):
        if "Playlist" in mode:
            self.multi_frame.pack_forget()
            self.playlist_frame.pack(fill="x", pady=(0, 15), after=self.seg_batch_mode)
        else:
            self.playlist_frame.pack_forget()
            self.multi_frame.pack(fill="x", pady=(0, 15), after=self.seg_batch_mode)

    def _load_playlist(self):
        url = self.entry_playlist_url.get().strip()
        if not url:
            messagebox.showwarning("No URL", "Please enter a playlist URL.")
            return

        self.btn_load_playlist.configure(state="disabled", text="Loading...")
        self.pl_summary_lbl.configure(text="Extracting playlist entries...")

        def on_success(data: Dict[str, Any]):
            self._ui_queue.put(lambda d=data: self._apply_playlist(d))

        def on_error(err: str):
            self._ui_queue.put(lambda e=err: self._apply_playlist_error(e))

        InfoFetcher.fetch_info_async(url, on_success, on_error, allow_playlist=True)

    def _apply_playlist(self, data: Dict[str, Any]):
        self.btn_load_playlist.configure(state="normal", text="Load Playlist")
        self.playlist_data = data
        count = data.get("entries_count", 0)
        title = data.get("title", "Playlist")
        self.pl_summary_lbl.configure(text=f"Loaded '{title}' ({count} items found)")

    def _apply_playlist_error(self, err: str):
        self.btn_load_playlist.configure(state="normal", text="Load Playlist")
        self.pl_summary_lbl.configure(text=f"Failed to load playlist: {err[:80]}...")
        if self.log_callback:
            self.log_callback(f"[Playlist Error] {err}")

    def start_batch(self):
        mode_select = self.seg_batch_mode.get()
        fmt_choice = self.opt_batch_format.get()
        is_audio = "Audio" in fmt_choice
        fmt = "mp3" if "MP3" in fmt_choice else "m4a" if "M4A" in fmt_choice else "mp4" if "MP4" in fmt_choice else "mkv"

        if "Playlist" in mode_select:
            url = self.entry_playlist_url.get().strip()
            if not url:
                messagebox.showwarning("Empty", "Please provide a playlist URL.")
                return

            pl_items = self.entry_range.get().strip() or None

            card = ProgressCard(self.queue_container, title=f"Playlist: {self.playlist_data.get('title', 'Playlist') if self.playlist_data else url}")
            card.pack(fill="x", pady=(0, 10))

            task = DownloadTask(
                url=url,
                mode="audio" if is_audio else "video",
                quality="Best (Auto)",
                format_ext=fmt,
                audio_quality="320k",
                playlist_items=pl_items,
                embed_thumb=bool(self.chk_batch_meta.get()),
                on_progress=lambda d, c=card: self._ui_queue.put(lambda d=d, c=c: c.update_progress(d.get("percent", 0), d.get("speed_str", ""), d.get("downloaded_str", ""), d.get("total_str", ""), d.get("eta_str", ""), d.get("speed_mbps", 0.0))),
                on_finish=lambda res, c=card: self._ui_queue.put(lambda res=res, c=c: c.set_completed(res.get("filepath", ""))),
                on_error=lambda err, c=card: self._ui_queue.put(lambda err=err, c=c: c.set_failed(err)),
                on_log=self.log_callback
            )
            card.on_cancel = task.cancel
            task.start()
            self.tasks.append(task)

        else:
            raw_text = self.txt_urls.get("1.0", "end").strip()
            urls = [line.strip() for line in raw_text.splitlines() if line.strip()]
            if not urls:
                messagebox.showwarning("Empty", "Please enter at least one URL.")
                return

            # Start downloading sequential or batch
            for u in urls:
                card = ProgressCard(self.queue_container, title=f"Link: {u[:40]}...")
                card.pack(fill="x", pady=(0, 10))

                task = DownloadTask(
                    url=u,
                    mode="audio" if is_audio else "video",
                    quality="Best (Auto)",
                    format_ext=fmt,
                    audio_quality="320k",
                    embed_thumb=bool(self.chk_batch_meta.get()),
                    on_progress=lambda d, c=card: self._ui_queue.put(lambda d=d, c=c: c.update_progress(d.get("percent", 0), d.get("speed_str", ""), d.get("downloaded_str", ""), d.get("total_str", ""), d.get("eta_str", ""), d.get("speed_mbps", 0.0))),
                    on_finish=lambda res, c=card: self._ui_queue.put(lambda res=res, c=c: c.set_completed(res.get("filepath", ""))),
                    on_error=lambda err, c=card: self._ui_queue.put(lambda err=err, c=c: c.set_failed(err)),
                    on_log=self.log_callback
                )
                card.on_cancel = task.cancel
                task.start()
                self.tasks.append(task)
