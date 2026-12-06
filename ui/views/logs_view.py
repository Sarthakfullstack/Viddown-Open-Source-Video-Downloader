import time
import threading
import tkinter as tk
import customtkinter as ctk
from tkinter import messagebox
from ..theme import *

class LogsView(ctk.CTkFrame):
    """Real-time console logs and activity monitor."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build_ui()

    def _build_ui(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=20, pady=10)

        # Top Bar
        top_bar = ctk.CTkFrame(container, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 10))

        title_col = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_col.pack(side="left")

        ctk.CTkLabel(
            title_col,
            text="Console & Activity Logs",
            font=FONT_HEADING,
            text_color=TEXT_PRIMARY_DARK
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_col,
            text="Live output from yt-dlp engine and network hooks",
            font=FONT_BODY,
            text_color=TEXT_SECONDARY_DARK
        ).pack(anchor="w")

        # Action Buttons
        btn_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        btn_box.pack(side="right")

        self.chk_autoscroll = ctk.CTkCheckBox(btn_box, text="Auto-scroll", font=FONT_BODY, fg_color=PRIMARY_COLOR)
        self.chk_autoscroll.pack(side="left", padx=(0, 10))
        self.chk_autoscroll.select()

        btn_copy = ctk.CTkButton(
            btn_box,
            text="📋 Copy All",
            width=90,
            height=30,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self._copy_logs
        )
        btn_copy.pack(side="left", padx=(0, 8))

        btn_clear = ctk.CTkButton(
            btn_box,
            text="🗑 Clear",
            width=75,
            height=30,
            fg_color="#374151",
            hover_color=COLOR_DANGER,
            command=self._clear_logs
        )
        btn_clear.pack(side="left")

        # Log Text Box
        self.txt_logs = ctk.CTkTextbox(
            container,
            font=FONT_MONO,
            fg_color="#0D0E11",
            text_color="#A3E635", # Terminal green text
            border_width=1,
            border_color=CARD_BORDER_DARK,
            wrap="word"
        )
        self.txt_logs.pack(fill="both", expand=True)

        # Initial Welcome Log
        self.append_log("[System] Application initialized and ready.")

    def append_log(self, message: str):
        timestamp = time.strftime("%H:%M:%S")
        formatted = f"[{timestamp}] {message}\n"
        if threading.current_thread() is not threading.main_thread():
            try:
                self.after(0, lambda text=formatted: self._append_log_ui(text))
            except (tk.TclError, RuntimeError):
                pass
        else:
            self._append_log_ui(formatted)

    def _append_log_ui(self, formatted: str):
        try:
            self.txt_logs.insert("end", formatted)
            if bool(self.chk_autoscroll.get()):
                self.txt_logs.see("end")
        except tk.TclError:
            pass

    def _copy_logs(self):
        text = self.txt_logs.get("1.0", "end")
        self.clipboard_clear()
        self.clipboard_append(text)
        messagebox.showinfo("Copied", "Logs copied to clipboard!")

    def _clear_logs(self):
        self.txt_logs.delete("1.0", "end")
