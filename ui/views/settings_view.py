import os
from typing import Optional, Dict, Any
import customtkinter as ctk
from tkinter import filedialog, messagebox

from ..theme import *
from core.config import config
from core.ffmpeg_helper import FFmpegHelper

class SettingsView(ctk.CTkFrame):
    """Full settings panel for configuring all yt-dlp preferences, FFmpeg, and Browser Extension."""

    def __init__(self, master, on_settings_changed=None, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.on_settings_changed = on_settings_changed
        self._build_ui()

    def _build_ui(self):
        self.scroll_container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_container.pack(fill="both", expand=True, padx=20, pady=10)

        # Header Title
        ctk.CTkLabel(
            self.scroll_container,
            text="Preferences & Settings",
            font=FONT_HEADING,
            text_color=TEXT_PRIMARY_DARK
        ).pack(anchor="w", pady=(0, 4))

        ctk.CTkLabel(
            self.scroll_container,
            text="Customize default formats, FFmpeg paths, browser extension integration, and network limits",
            font=FONT_BODY,
            text_color=TEXT_SECONDARY_DARK
        ).pack(anchor="w", pady=(0, 15))

        # --- Section 1: Destination & Filenames ---
        self._build_section_card(
            title="📂 Output & File Management",
            widgets_builder=self._build_file_widgets
        )

        # --- Section 2: Video & Audio Defaults ---
        self._build_section_card(
            title="🎬 Video & Audio Defaults",
            widgets_builder=self._build_media_widgets
        )

        # --- Section 3: Subtitles & Metadata ---
        self._build_section_card(
            title="📝 Subtitles & Metadata",
            widgets_builder=self._build_subtitles_widgets
        )

        # --- Section 4: Brave / Browser Extension Bridge ---
        self._build_section_card(
            title="🌐 Browser Extension & Web Bridge",
            widgets_builder=self._build_extension_widgets
        )

        # --- Section 5: Authentication & Cookies ---
        self._build_section_card(
            title="🔐 Authentication & Cookies (Age-Gated / Members)",
            widgets_builder=self._build_auth_widgets
        )

        # --- Section 6: FFmpeg & System ---
        self._build_section_card(
            title="⚡ FFmpeg Engine & Appearance",
            widgets_builder=self._build_ffmpeg_widgets
        )

        # Bottom Action Bar
        btn_bar = ctk.CTkFrame(self.scroll_container, fg_color="transparent")
        btn_bar.pack(fill="x", pady=15)

        btn_reset = ctk.CTkButton(
            btn_bar,
            text="Reset to Defaults",
            width=140,
            height=36,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self._reset_defaults
        )
        btn_reset.pack(side="left")

        btn_save = ctk.CTkButton(
            btn_bar,
            text="💾 Save Preferences",
            font=FONT_BODY_BOLD,
            width=160,
            height=36,
            fg_color=PRIMARY_COLOR,
            hover_color=PRIMARY_HOVER,
            command=self.save_settings
        )
        btn_save.pack(side="right")

    def _build_section_card(self, title: str, widgets_builder):
        card = ctk.CTkFrame(self.scroll_container, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)
        card.pack(fill="x", pady=(0, 15))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=16)

        ctk.CTkLabel(inner, text=title, font=FONT_SUBHEADING, text_color=TEXT_PRIMARY_DARK).pack(anchor="w", pady=(0, 10))
        widgets_builder(inner)

    def _build_file_widgets(self, parent):
        # Default Directory
        row1 = ctk.CTkFrame(parent, fg_color="transparent")
        row1.pack(fill="x", pady=4)
        ctk.CTkLabel(row1, text="Default Download Folder:", font=FONT_BODY, width=180, anchor="w").pack(side="left")
        self.entry_dest = ctk.CTkEntry(row1, height=30, fg_color="#1E1F24", border_width=0)
        self.entry_dest.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_dest.insert(0, config.get("download_directory"))
        ctk.CTkButton(row1, text="Browse", width=80, height=30, fg_color="#374151", hover_color="#4B5563", command=self._browse_dir).pack(side="right")

        # Filename Template
        row2 = ctk.CTkFrame(parent, fg_color="transparent")
        row2.pack(fill="x", pady=4)
        ctk.CTkLabel(row2, text="Filename Template:", font=FONT_BODY, width=180, anchor="w").pack(side="left")
        self.entry_tmpl = ctk.CTkEntry(row2, height=30, fg_color="#1E1F24", border_width=0)
        self.entry_tmpl.pack(side="left", fill="x", expand=True)
        self.entry_tmpl.insert(0, config.get("filename_template", "%(title)s.%(ext)s"))

        # Open folder on completion
        self.chk_auto_open = ctk.CTkCheckBox(parent, text="Automatically open folder when download finishes", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_auto_open.pack(anchor="w", pady=(8, 0))
        if config.get("open_folder_on_finish", False):
            self.chk_auto_open.select()

    def _build_media_widgets(self, parent):
        # Video Quality & Format
        row1 = ctk.CTkFrame(parent, fg_color="transparent")
        row1.pack(fill="x", pady=4)

        ctk.CTkLabel(row1, text="Default Video Quality:", font=FONT_BODY, width=180, anchor="w").pack(side="left")
        self.opt_def_video_quality = ctk.CTkOptionMenu(row1, values=["Best (Auto)", "2160p (4K)", "1440p (2K)", "1080p (FHD)", "720p (HD)", "480p"], fg_color="#1E1F24", button_color="#374151")
        self.opt_def_video_quality.pack(side="left", padx=(0, 20))
        self.opt_def_video_quality.set(config.get("video_quality", "Best (Auto)"))

        ctk.CTkLabel(row1, text="Format:", font=FONT_BODY).pack(side="left", padx=(0, 8))
        self.opt_def_video_fmt = ctk.CTkOptionMenu(row1, values=["mp4", "mkv", "webm"], width=90, fg_color="#1E1F24", button_color="#374151")
        self.opt_def_video_fmt.pack(side="left")
        self.opt_def_video_fmt.set(config.get("video_format", "mp4"))

        # Audio Format & Bitrate
        row2 = ctk.CTkFrame(parent, fg_color="transparent")
        row2.pack(fill="x", pady=4)

        ctk.CTkLabel(row2, text="Default Audio Format:", font=FONT_BODY, width=180, anchor="w").pack(side="left")
        self.opt_def_audio_fmt = ctk.CTkOptionMenu(row2, values=["mp3", "m4a", "flac", "aac", "wav", "opus"], fg_color="#1E1F24", button_color="#374151")
        self.opt_def_audio_fmt.pack(side="left", padx=(0, 20))
        self.opt_def_audio_fmt.set(config.get("audio_format", "mp3"))

        ctk.CTkLabel(row2, text="Bitrate:", font=FONT_BODY).pack(side="left", padx=(0, 8))
        self.opt_def_audio_rate = ctk.CTkOptionMenu(row2, values=["320k", "256k", "192k", "128k"], width=90, fg_color="#1E1F24", button_color="#374151")
        self.opt_def_audio_rate.pack(side="left")
        self.opt_def_audio_rate.set(config.get("audio_quality", "320k"))

    def _build_subtitles_widgets(self, parent):
        # Subtitle checkboxes
        row1 = ctk.CTkFrame(parent, fg_color="transparent")
        row1.pack(fill="x", pady=4)

        self.chk_sub_download = ctk.CTkCheckBox(row1, text="Download Subtitles", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_sub_download.pack(side="left", padx=(0, 20))
        if config.get("download_subtitles", False):
            self.chk_sub_download.select()

        self.chk_sub_embed = ctk.CTkCheckBox(row1, text="Embed Subtitles into Video (MP4/MKV)", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_sub_embed.pack(side="left")
        if config.get("embed_subtitles", False):
            self.chk_sub_embed.select()

        # Languages
        row2 = ctk.CTkFrame(parent, fg_color="transparent")
        row2.pack(fill="x", pady=4)
        ctk.CTkLabel(row2, text="Subtitle Languages (comma-separated):", font=FONT_BODY, width=250, anchor="w").pack(side="left")
        self.entry_sub_langs = ctk.CTkEntry(row2, height=30, fg_color="#1E1F24", border_width=0)
        self.entry_sub_langs.pack(side="left", fill="x", expand=True)
        self.entry_sub_langs.insert(0, config.get("subtitle_languages", "en,es,fr,de,hi,ja,ko"))

        # Metadata & Covers
        row3 = ctk.CTkFrame(parent, fg_color="transparent")
        row3.pack(fill="x", pady=4)

        self.chk_meta_embed = ctk.CTkCheckBox(row3, text="Embed Metadata (Artist, Title, Tags)", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_meta_embed.pack(side="left", padx=(0, 20))
        if config.get("embed_metadata", True):
            self.chk_meta_embed.select()

        self.chk_thumb_embed = ctk.CTkCheckBox(row3, text="Embed Cover Thumbnail", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_thumb_embed.pack(side="left", padx=(0, 20))
        if config.get("embed_thumbnail", True):
            self.chk_thumb_embed.select()

        self.chk_chapters_embed = ctk.CTkCheckBox(row3, text="Embed Video Chapters", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_chapters_embed.pack(side="left")
        if config.get("embed_chapters", True):
            self.chk_chapters_embed.select()

    def _build_extension_widgets(self, parent):
        # Bridge Enable & Port
        row1 = ctk.CTkFrame(parent, fg_color="transparent")
        row1.pack(fill="x", pady=4)

        self.chk_bridge_enable = ctk.CTkCheckBox(row1, text="Enable Local Bridge for Brave / Chrome Extension", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_bridge_enable.pack(side="left", padx=(0, 20))
        if config.get("bridge_enabled", True):
            self.chk_bridge_enable.select()

        ctk.CTkLabel(row1, text="Bridge Port:", font=FONT_BODY).pack(side="left", padx=(0, 8))
        self.entry_bridge_port = ctk.CTkEntry(row1, width=80, height=28, fg_color="#1E1F24", border_width=0)
        self.entry_bridge_port.pack(side="left")
        self.entry_bridge_port.insert(0, str(config.get("bridge_port", 48922)))

        self.chk_auto_start_ext = ctk.CTkCheckBox(parent, text="Auto-start download immediately when sent from browser extension", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_auto_start_ext.pack(anchor="w", pady=(6, 0))
        if config.get("auto_start_from_extension", False):
            self.chk_auto_start_ext.select()

    def _build_auth_widgets(self, parent):
        row1 = ctk.CTkFrame(parent, fg_color="transparent")
        row1.pack(fill="x", pady=4)

        ctk.CTkLabel(row1, text="Import Cookies From Browser:", font=FONT_BODY, width=210, anchor="w").pack(side="left")
        self.opt_cookies = ctk.CTkOptionMenu(row1, values=["none", "brave", "chrome", "edge", "firefox", "opera", "custom"], fg_color="#1E1F24", button_color="#374151")
        self.opt_cookies.pack(side="left")
        self.opt_cookies.set(config.get("cookies_browser", "none"))

        row2 = ctk.CTkFrame(parent, fg_color="transparent")
        row2.pack(fill="x", pady=4)
        ctk.CTkLabel(row2, text="Custom cookies.txt File:", font=FONT_BODY, width=210, anchor="w").pack(side="left")
        self.entry_custom_cookies = ctk.CTkEntry(row2, height=30, fg_color="#1E1F24", border_width=0)
        self.entry_custom_cookies.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_custom_cookies.insert(0, config.get("custom_cookies_file", ""))
        ctk.CTkButton(row2, text="Browse", width=80, height=30, fg_color="#374151", hover_color="#4B5563", command=self._browse_cookies).pack(side="right")

        ctk.CTkLabel(
            parent,
            text="Tip: Selecting your browser (or custom cookies.txt) allows downloading age-restricted and members-only videos.",
            font=FONT_SMALL,
            text_color=TEXT_SECONDARY_DARK
        ).pack(anchor="w", pady=(4, 0))

    def _build_ffmpeg_widgets(self, parent):
        is_avail, ffmpeg_path, status_msg = FFmpegHelper.get_status(config.get("custom_ffmpeg_path"))

        status_color = COLOR_SUCCESS if is_avail else COLOR_DANGER
        status_text = "FFmpeg Detected & Ready" if is_avail else "FFmpeg Missing"

        row1 = ctk.CTkFrame(parent, fg_color="transparent")
        row1.pack(fill="x", pady=4)

        ctk.CTkLabel(row1, text="FFmpeg Status:", font=FONT_BODY_BOLD, width=140, anchor="w").pack(side="left")
        badge = ctk.CTkLabel(row1, text=status_text, font=FONT_SMALL_BOLD, fg_color=status_color, text_color="#FFFFFF", corner_radius=4, padx=8, pady=2)
        badge.pack(side="left", padx=(0, 10))

        if ffmpeg_path:
            ctk.CTkLabel(row1, text=f"Path: {ffmpeg_path[:50]}...", font=FONT_SMALL, text_color=TEXT_SECONDARY_DARK).pack(side="left")

        # Custom FFmpeg Path
        row2 = ctk.CTkFrame(parent, fg_color="transparent")
        row2.pack(fill="x", pady=4)
        ctk.CTkLabel(row2, text="Custom FFmpeg Path:", font=FONT_BODY, width=140, anchor="w").pack(side="left")
        self.entry_custom_ffmpeg = ctk.CTkEntry(row2, height=30, fg_color="#1E1F24", border_width=0)
        self.entry_custom_ffmpeg.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_custom_ffmpeg.insert(0, config.get("custom_ffmpeg_path", ""))
        ctk.CTkButton(row2, text="Browse", width=80, height=30, fg_color="#374151", hover_color="#4B5563", command=self._browse_ffmpeg).pack(side="right")

        # Theme Selector
        row3 = ctk.CTkFrame(parent, fg_color="transparent")
        row3.pack(fill="x", pady=(8, 0))
        ctk.CTkLabel(row3, text="Appearance Mode:", font=FONT_BODY, width=140, anchor="w").pack(side="left")
        self.opt_theme = ctk.CTkOptionMenu(row3, values=["Dark", "Light", "System"], fg_color="#1E1F24", button_color="#374151", command=self._on_theme_change)
        self.opt_theme.pack(side="left")
        self.opt_theme.set(config.get("appearance_mode", "Dark"))

    def _browse_dir(self):
        curr = self.entry_dest.get()
        chosen = filedialog.askdirectory(initialdir=curr, title="Select Default Download Folder")
        if chosen:
            self.entry_dest.delete(0, "end")
            self.entry_dest.insert(0, chosen)

    def _browse_ffmpeg(self):
        chosen = filedialog.askopenfilename(title="Select ffmpeg.exe", filetypes=[("Executable", "*.exe"), ("All Files", "*.*")])
        if chosen:
            self.entry_custom_ffmpeg.delete(0, "end")
            self.entry_custom_ffmpeg.insert(0, chosen)

    def _browse_cookies(self):
        chosen = filedialog.askopenfilename(title="Select cookies.txt", filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")])
        if chosen:
            self.entry_custom_cookies.delete(0, "end")
            self.entry_custom_cookies.insert(0, chosen)

    def _on_theme_change(self, mode: str):
        ctk.set_appearance_mode(mode)
        config.set("appearance_mode", mode)

    def save_settings(self):
        try:
            port = int(self.entry_bridge_port.get().strip() or "48922")
        except ValueError:
            port = 48922

        new_settings = {
            "download_directory": self.entry_dest.get().strip(),
            "filename_template": self.entry_tmpl.get().strip(),
            "open_folder_on_finish": bool(self.chk_auto_open.get()),
            "video_quality": self.opt_def_video_quality.get(),
            "video_format": self.opt_def_video_fmt.get(),
            "audio_format": self.opt_def_audio_fmt.get(),
            "audio_quality": self.opt_def_audio_rate.get(),
            "download_subtitles": bool(self.chk_sub_download.get()),
            "embed_subtitles": bool(self.chk_sub_embed.get()),
            "subtitle_languages": self.entry_sub_langs.get().strip(),
            "embed_metadata": bool(self.chk_meta_embed.get()),
            "embed_thumbnail": bool(self.chk_thumb_embed.get()),
            "embed_chapters": bool(self.chk_chapters_embed.get()),
            "bridge_enabled": bool(self.chk_bridge_enable.get()),
            "bridge_port": port,
            "auto_start_from_extension": bool(self.chk_auto_start_ext.get()),
            "cookies_browser": self.opt_cookies.get(),
            "custom_cookies_file": self.entry_custom_cookies.get().strip(),
            "custom_ffmpeg_path": self.entry_custom_ffmpeg.get().strip(),
            "appearance_mode": self.opt_theme.get()
        }

        config.update_multiple(new_settings)
        messagebox.showinfo("Saved", "Settings saved successfully!")
        if self.on_settings_changed:
            self.on_settings_changed()

    def _reset_defaults(self):
        if messagebox.askyesno("Reset Settings", "Reset all preferences to default values?"):
            config.reset_to_defaults()
            messagebox.showinfo("Reset", "Settings reset to default.")
