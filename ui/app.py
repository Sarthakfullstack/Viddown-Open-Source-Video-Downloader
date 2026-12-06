import os
import sys
import queue
import tkinter as tk
from typing import Dict, Any, Optional
import customtkinter as ctk

from .theme import *
from .views.download_view import DownloadView
from .views.batch_view import BatchView
from .views.history_view import HistoryView
from .views.settings_view import SettingsView
from .views.logs_view import LogsView
from core.config import config
from core.bridge_server import BridgeServer

class MainWindow(ctk.CTk):
    """Main application window with modern sidebar layout."""

    def __init__(self):
        super().__init__()

        # Appearance & Theme
        ctk.set_appearance_mode(config.get("appearance_mode", "Dark"))
        ctk.set_default_color_theme("blue")

        self.title("YT-DLP Universal Media Downloader")
        self.geometry("1100x720")
        self.minsize(940, 620)

        # Configure root grid layout
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)

        # Views dictionary
        self.views = {}
        self.nav_buttons = {}
        self.current_view_key = "download"
        self._ui_queue: "queue.Queue[tuple]" = queue.Queue()

        # Initialize Bridge Server for Browser Extensions
        self.bridge = None
        if config.get("bridge_enabled", True):
            port = config.get("bridge_port", 48922)
            self.bridge = BridgeServer(
                port=port,
                on_new_url=self._on_extension_url_received,
                on_batch_urls=self._on_extension_batch_received,
            )
            self.bridge.start()

        self._build_sidebar()
        self._build_views()
        self.show_view("download")
        self.after(100, self._poll_ui_queue)

        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _build_sidebar(self):
        self.sidebar_frame = ctk.CTkFrame(self, width=220, corner_radius=0, fg_color=SURFACE_DARK)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(7, weight=1)

        # Logo / Title
        logo_frame = ctk.CTkFrame(self.sidebar_frame, fg_color="transparent")
        logo_frame.grid(row=0, column=0, padx=20, pady=(24, 20), sticky="w")

        lbl_logo = ctk.CTkLabel(
            logo_frame,
            text="▶  YT-DLP",
            font=("Segoe UI", 20, "bold"),
            text_color=PRIMARY_COLOR
        )
        lbl_logo.pack(side="left")

        lbl_sub = ctk.CTkLabel(
            logo_frame,
            text="PRO",
            font=("Segoe UI", 10, "bold"),
            fg_color=PRIMARY_COLOR,
            text_color="#FFFFFF",
            corner_radius=4,
            padx=4,
            pady=1
        )
        lbl_sub.pack(side="left", padx=(8, 0))

        # Nav Buttons
        nav_items = [
            ("download", "📥  Downloader"),
            ("batch", "📋  Batch & Playlist"),
            ("history", "📜  History"),
            ("settings", "⚙️  Settings"),
            ("logs", "📟  Console Logs"),
        ]

        for idx, (key, text) in enumerate(nav_items, start=1):
            btn = ctk.CTkButton(
                self.sidebar_frame,
                text=text,
                font=FONT_BODY_BOLD,
                anchor="w",
                height=42,
                corner_radius=8,
                fg_color="transparent",
                text_color=TEXT_PRIMARY_DARK,
                hover_color="#2A2D34",
                command=lambda k=key: self.show_view(k)
            )
            btn.grid(row=idx, column=0, padx=14, pady=4, sticky="ew")
            self.nav_buttons[key] = btn

        # Bottom Bridge Status Card
        self.status_card = ctk.CTkFrame(self.sidebar_frame, fg_color="#18191D", corner_radius=8)
        self.status_card.grid(row=8, column=0, padx=14, pady=(10, 20), sticky="sew")

        status_inner = ctk.CTkFrame(self.status_card, fg_color="transparent")
        status_inner.pack(fill="x", padx=10, pady=10)

        bridge_port = config.get("bridge_port", 48922)
        bridge_active = self.bridge and self.bridge.is_running

        self.bridge_dot = ctk.CTkLabel(
            status_inner,
            text="●",
            font=("Segoe UI", 14),
            text_color=COLOR_SUCCESS if bridge_active else COLOR_WARNING
        )
        self.bridge_dot.pack(side="left", padx=(0, 6))

        self.bridge_lbl = ctk.CTkLabel(
            status_inner,
            text=f"Brave Bridge: :{bridge_port}" if bridge_active else "Bridge: Offline",
            font=FONT_SMALL,
            text_color=TEXT_SECONDARY_DARK
        )
        self.bridge_lbl.pack(side="left")

    def _build_views(self):
        self.content_container = ctk.CTkFrame(self, fg_color=BG_DARK, corner_radius=0)
        self.content_container.grid(row=0, column=1, sticky="nsew")
        self.content_container.grid_rowconfigure(0, weight=1)
        self.content_container.grid_columnconfigure(0, weight=1)

        # 1. Logs View (Built first so other views can log to it)
        self.views["logs"] = LogsView(self.content_container)

        def logger(msg: str):
            self.views["logs"].append_log(msg)

        # 2. Downloader View
        self.views["download"] = DownloadView(self.content_container, log_callback=logger)

        # 3. Batch View
        self.views["batch"] = BatchView(self.content_container, log_callback=logger)

        # 4. History View
        self.views["history"] = HistoryView(self.content_container)

        # 5. Settings View
        self.views["settings"] = SettingsView(self.content_container, on_settings_changed=self._on_settings_reloaded)

        for view in self.views.values():
            view.grid(row=0, column=0, sticky="nsew")

    def show_view(self, key: str):
        self.current_view_key = key
        for k, v in self.views.items():
            if k == key:
                v.tkraise()
                if k == "history":
                    v.render_history()
            else:
                pass

        # Update button highlights
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.configure(fg_color="#2A2D34", text_color="#FFFFFF")
            else:
                btn.configure(fg_color="transparent", text_color=TEXT_PRIMARY_DARK)

    def _poll_ui_queue(self):
        """Processes queued extension events safely on the main Tk thread."""
        self.process_ui_queue()
        try:
            self.after(100, self._poll_ui_queue)
        except tk.TclError:
            pass

    def process_ui_queue(self):
        """Drains pending UI actions from background threads."""
        while True:
            try:
                kind, data = self._ui_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "download":
                self._handle_extension_url(data)
            elif kind == "batch":
                self._handle_extension_batch(data)

    def _on_extension_url_received(self, data: Dict[str, Any]):
        """Triggered asynchronously when a URL arrives from the Brave Extension."""
        if data.get("url", "").strip():
            self._ui_queue.put(("download", data))

    def _handle_extension_url(self, data: Dict[str, Any]):
        url = data.get("url", "").strip()
        if not url:
            return

        auto_start = data.get("auto_start", config.get("auto_start_from_extension", False))
        mode = data.get("mode")
        quality = data.get("quality")
        format_ext = data.get("format_ext")
        embed_subs = data.get("embed_subs")

        self.deiconify()
        self.lift()
        self.focus_force()

        self.show_view("download")
        dl_view: DownloadView = self.views["download"]
        dl_view.load_url_from_external(
            url,
            auto_start=auto_start,
            mode=mode,
            quality=quality,
            format_ext=format_ext,
            embed_subs=embed_subs,
        )
        self.views["logs"].append_log(f"[Extension] Received URL ({mode or 'video'} / {quality or 'auto'}): {url}")

    def _on_extension_batch_received(self, data: Dict[str, Any]):
        """Triggered asynchronously when a batch of URLs arrives from the extension."""
        if data.get("urls"):
            self._ui_queue.put(("batch", data))

    def _handle_extension_batch(self, data: Dict[str, Any]):
        urls = data.get("urls", [])
        if not urls:
            return

        mode = data.get("mode", "video")
        format_ext = data.get("format_ext", "mp4")
        auto_start = data.get("auto_start", False)

        self.deiconify()
        self.lift()
        self.focus_force()

        self.show_view("batch")
        batch_view: BatchView = self.views["batch"]
        batch_view.load_urls_from_external(
            urls=urls,
            mode=mode,
            format_ext=format_ext,
            auto_start=auto_start,
        )
        self.views["logs"].append_log(f"[Extension] Queued {len(urls)} URLs into Batch view.")

    def _on_settings_reloaded(self):
        # Refresh download view defaults when settings are saved
        dl_view = self.views.get("download")
        if dl_view and hasattr(dl_view, "refresh_defaults"):
            dl_view.refresh_defaults()

    def _on_close(self):
        if self.bridge:
            self.bridge.stop()
        self.destroy()
