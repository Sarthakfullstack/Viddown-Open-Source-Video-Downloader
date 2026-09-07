import os
import subprocess
import time
from typing import Optional, List, Dict, Any
import customtkinter as ctk
from tkinter import messagebox

from ..theme import *
from core.history import history

class HistoryView(ctk.CTkFrame):
    """View displaying past download history and quick file management."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._build_ui()

    def _build_ui(self):
        self.container = ctk.CTkFrame(self, fg_color="transparent")
        self.container.pack(fill="both", expand=True, padx=20, pady=10)

        # Header with Search & Clear All
        top_bar = ctk.CTkFrame(self.container, fg_color="transparent")
        top_bar.pack(fill="x", pady=(0, 15))

        title_col = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_col.pack(side="left")

        ctk.CTkLabel(
            title_col,
            text="Download History",
            font=FONT_HEADING,
            text_color=TEXT_PRIMARY_DARK
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_col,
            text="Manage previously downloaded videos and audio files",
            font=FONT_BODY,
            text_color=TEXT_SECONDARY_DARK
        ).pack(anchor="w")

        # Action Buttons
        btn_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        btn_box.pack(side="right")

        self.entry_search = ctk.CTkEntry(
            btn_box,
            placeholder_text="Search history...",
            width=200,
            height=32,
            font=FONT_BODY,
            fg_color=CARD_BG_DARK,
            border_width=1,
            border_color=CARD_BORDER_DARK
        )
        self.entry_search.pack(side="left", padx=(0, 8))
        self.entry_search.bind("<KeyRelease>", lambda e: self.render_history())

        btn_refresh = ctk.CTkButton(
            btn_box,
            text="🔄 Refresh",
            width=80,
            height=32,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self.render_history
        )
        btn_refresh.pack(side="left", padx=(0, 8))

        btn_clear = ctk.CTkButton(
            btn_box,
            text="🗑 Clear All",
            width=85,
            height=32,
            fg_color="#374151",
            hover_color=COLOR_DANGER,
            command=self._clear_all
        )
        btn_clear.pack(side="left")

        # Scrollable items list
        self.scroll_list = ctk.CTkScrollableFrame(self.container, fg_color="transparent")
        self.scroll_list.pack(fill="both", expand=True)

        self.render_history()

    def render_history(self):
        # Clear existing items
        for child in self.scroll_list.winfo_children():
            child.destroy()

        query = self.entry_search.get().lower().strip()
        items = history.get_all()

        if query:
            items = [i for i in items if query in i.get("title", "").lower() or query in i.get("uploader", "").lower() or query in i.get("url", "").lower()]

        if not items:
            empty_card = ctk.CTkFrame(self.scroll_list, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)
            empty_card.pack(fill="x", pady=20)
            ctk.CTkLabel(
                empty_card,
                text="No download history found." if not query else "No matching downloads found.",
                font=FONT_BODY,
                text_color=TEXT_SECONDARY_DARK
            ).pack(padx=20, pady=30)
            return

        for item in items:
            self._create_item_row(item)

    def _create_item_row(self, item: Dict[str, Any]):
        card = ctk.CTkFrame(self.scroll_list, fg_color=CARD_BG_DARK, corner_radius=10, border_width=1, border_color=CARD_BORDER_DARK)
        card.pack(fill="x", pady=(0, 8))

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        # Left Info column
        info_col = ctk.CTkFrame(inner, fg_color="transparent")
        info_col.pack(side="left", fill="both", expand=True)

        title = item.get("title", "Untitled")
        lbl_title = ctk.CTkLabel(info_col, text=title, font=FONT_BODY_BOLD, text_color=TEXT_PRIMARY_DARK, anchor="w", wraplength=450, justify="left")
        lbl_title.pack(anchor="w")

        # Subtitle meta line
        channel = item.get("uploader", "Unknown Channel")
        quality = item.get("quality", "Best")
        size = item.get("filesize_str", "")
        ts = item.get("timestamp", 0)
        date_str = time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else ""

        meta_text = f"{channel} • {quality}"
        if size and size != "N/A":
            meta_text += f" • {size}"
        if date_str:
            meta_text += f" • {date_str}"

        lbl_meta = ctk.CTkLabel(info_col, text=meta_text, font=FONT_SMALL, text_color=TEXT_SECONDARY_DARK, anchor="w")
        lbl_meta.pack(anchor="w", pady=(2, 0))

        # Status badge
        status = item.get("status", "Completed")
        status_color = COLOR_SUCCESS if status == "Completed" else COLOR_DANGER if status == "Failed" else COLOR_WARNING
        badge = ctk.CTkLabel(inner, text=status.upper(), font=FONT_SMALL_BOLD, fg_color=status_color, text_color="#FFFFFF", corner_radius=4, padx=6, pady=1)
        badge.pack(side="left", padx=(10, 15))

        # Action Buttons
        actions_box = ctk.CTkFrame(inner, fg_color="transparent")
        actions_box.pack(side="right")

        filepath = item.get("filepath", "")

        if filepath and os.path.exists(filepath):
            btn_play = ctk.CTkButton(
                actions_box,
                text="▶ Play",
                width=65,
                height=26,
                font=FONT_SMALL_BOLD,
                fg_color=PRIMARY_COLOR,
                hover_color=PRIMARY_HOVER,
                command=lambda p=filepath: self._play_file(p)
            )
            btn_play.pack(side="left", padx=2)

            btn_folder = ctk.CTkButton(
                actions_box,
                text="📁 Folder",
                width=65,
                height=26,
                font=FONT_SMALL_BOLD,
                fg_color="#374151",
                hover_color="#4B5563",
                command=lambda p=filepath: self._open_in_folder(p)
            )
            btn_folder.pack(side="left", padx=2)

        url = item.get("url", "")
        if url:
            btn_copy = ctk.CTkButton(
                actions_box,
                text="🔗 Link",
                width=55,
                height=26,
                font=FONT_SMALL,
                fg_color="#374151",
                hover_color="#4B5563",
                command=lambda u=url: self._copy_url(u)
            )
            btn_copy.pack(side="left", padx=2)

        btn_del = ctk.CTkButton(
            actions_box,
            text="✕",
            width=28,
            height=26,
            font=FONT_SMALL_BOLD,
            fg_color="transparent",
            hover_color=COLOR_DANGER,
            text_color=TEXT_SECONDARY_DARK,
            command=lambda i_id=item.get("id"): self._delete_item(i_id)
        )
        btn_del.pack(side="left", padx=(4, 0))

    def _play_file(self, filepath: str):
        if filepath and os.path.exists(filepath):
            try:
                if os.name == "nt":
                    os.startfile(filepath)
                else:
                    subprocess.run(["open", filepath])
            except Exception as e:
                messagebox.showerror("Error", f"Could not play file: {e}")

    def _open_in_folder(self, filepath: str):
        if filepath and os.path.exists(filepath):
            try:
                if os.name == "nt":
                    subprocess.run(f'explorer /select,"{os.path.abspath(filepath)}"', shell=True)
                else:
                    folder = os.path.dirname(filepath)
                    os.system(f'open "{folder}"')
            except Exception as e:
                messagebox.showerror("Error", f"Could not open directory: {e}")

    def _copy_url(self, url: str):
        self.clipboard_clear()
        self.clipboard_append(url)
        messagebox.showinfo("Copied", "Link copied to clipboard!")

    def _delete_item(self, item_id: Optional[str]):
        if item_id:
            history.remove_entry(item_id)
            self.render_history()

    def _clear_all(self):
        if messagebox.askyesno("Clear History", "Are you sure you want to clear all download history records? (Files on disk will NOT be deleted)"):
            history.clear()
            self.render_history()
