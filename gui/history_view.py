import os
from datetime import datetime
from tkinter import messagebox
import customtkinter as ctk
from . import style
from .queue_view import reveal_in_explorer


class HistoryView(ctk.CTkFrame):
    def __init__(self, master, history, download_manager, on_redownload=None):
        super().__init__(master, fg_color="transparent")
        self.history = history
        self.download_manager = download_manager
        self.on_redownload = on_redownload

        # Header
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(
            fill="x",
            padx=style.PADDING_XLARGE,
            pady=(style.PADDING_XLARGE, style.PADDING_SMALL),
        )

        header_content = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_content.pack(fill="x")

        ctk.CTkLabel(
            header_content,
            text="Download History",
            font=(style.FONT_FAMILY, style.FONT_SIZE_XLARGE, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(side="left")

        ctk.CTkButton(
            header_content,
            text="Clear All",
            width=100,
            height=32,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
            fg_color=style.BG_CARD,
            hover_color=style.DANGER,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=self._delete_all_history,
        ).pack(side="right")

        ctk.CTkLabel(
            header_frame,
            text="Search, open, or re-download your previous videos and audio tracks.",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
            text_color=style.FG_MUTED,
        ).pack(anchor="w", pady=(style.PADDING_XS, 0))

        # Search bar
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.pack(
            fill="x",
            padx=style.PADDING_XLARGE,
            pady=(style.PADDING_NORMAL, style.PADDING_NORMAL),
        )

        self.search_var = ctk.StringVar()
        entry = ctk.CTkEntry(
            top,
            textvariable=self.search_var,
            placeholder_text="Search by title, channel, or URL...",
            fg_color=style.BG_CARD,
            border_color=style.BG_CARD,
            text_color=style.FG_PRIMARY,
            height=38,
            corner_radius=style.CORNER_RADIUS_SMALL,
        )
        entry.pack(side="left", fill="x", expand=True)
        entry.bind("<KeyRelease>", lambda _e: self._refresh())

        ctk.CTkButton(
            top,
            text="Refresh",
            width=90,
            height=38,
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            fg_color=style.BG_CARD,
            hover_color=style.ACCENT_DARK,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=self._refresh,
        ).pack(side="left", padx=(style.PADDING_SMALL, 0))

        # History scrollable container
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll.pack(
            fill="both", expand=True, padx=style.PADDING_NORMAL, pady=(0, style.PADDING_NORMAL)
        )

        self.placeholder = ctk.CTkLabel(
            self.scroll,
            text="No download history yet.",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
            text_color=style.FG_MUTED,
        )

        self._refresh()

    def _refresh(self):
        for widget in self.scroll.winfo_children():
            widget.destroy()

        query = self.search_var.get().lower().strip()
        rows = self.history.all()

        visible_rows = 0
        for row in rows:
            (rid, url, title, channel, date_added, file_path, status, quality, fmt) = row
            haystack = f"{title or ''} {channel or ''} {url or ''} {fmt or ''}".lower()
            if query and query not in haystack:
                continue
            self._add_row(
                rid, title or url, channel, date_added, file_path, status, url, quality, fmt
            )
            visible_rows += 1

        if visible_rows == 0:
            msg = f"No results matching '{query}'" if query else "No download history yet."
            self.placeholder = ctk.CTkLabel(
                self.scroll,
                text=msg,
                font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
                text_color=style.FG_MUTED,
            )
            self.placeholder.pack(expand=True, pady=100)

    def _add_row(self, rid, title, channel, date_added, file_path, status, url, quality, fmt):
        frame = ctk.CTkFrame(
            self.scroll, fg_color=style.BG_CARD, corner_radius=style.CORNER_RADIUS_NORMAL
        )
        frame.pack(fill="x", pady=style.PADDING_XS)

        text_container = ctk.CTkFrame(frame, fg_color="transparent")
        text_container.pack(
            side="left",
            fill="both",
            expand=True,
            padx=style.PADDING_NORMAL,
            pady=style.PADDING_NORMAL,
        )

        try:
            formatted_date = datetime.fromisoformat(date_added).strftime("%Y-%m-%d %H:%M")
        except Exception:
            formatted_date = (date_added or "")[:16].replace("T", " ") or "Unknown date"

        ctk.CTkLabel(
            text_container,
            text=title,
            anchor="w",
            justify="left",
            wraplength=360,
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")

        fmt_display = (fmt or "mp4").upper()
        qual_display = "Audio" if fmt_display == "MP3" else (quality or "1080p")
        channel_display = channel or "YouTube"
        meta_text = f"{channel_display}  •  {qual_display} {fmt_display}  •  {formatted_date}"

        ctk.CTkLabel(
            text_container,
            text=meta_text,
            anchor="w",
            justify="left",
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        ).pack(anchor="w", pady=(style.PADDING_XS, 0))

        # Status badge
        badge_color = style.FG_MUTED
        if status == "done":
            badge_color = style.STATUS_SUCCESS
        elif status == "failed":
            badge_color = style.STATUS_DANGER
        elif status == "cancelled":
            badge_color = style.STATUS_WARNING
        elif status in ("queued", "downloading"):
            badge_color = style.ACCENT_LIGHT

        ctk.CTkLabel(
            frame,
            text=(status or "unknown").upper(),
            font=(style.FONT_FAMILY, style.FONT_SIZE_TINY, "bold"),
            text_color=badge_color,
        ).pack(side="left", padx=style.PADDING_SMALL)

        # Delete button
        ctk.CTkButton(
            frame,
            text="Delete",
            width=72,
            height=30,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
            fg_color="#1a1a24",
            hover_color=style.DANGER,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=lambda r=rid: self._delete_entry(r),
        ).pack(side="right", padx=(4, style.PADDING_NORMAL))

        # Re-download button
        ctk.CTkButton(
            frame,
            text="Re-download",
            width=102,
            height=30,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
            fg_color="#1a1a24",
            hover_color=style.ACCENT_DARK,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=lambda u=url, t=title, q=quality, f=fmt, c=channel: self._handle_redownload(
                u, t, q, f, c
            ),
        ).pack(side="right", padx=4)

        # Show File button when file is present on disk
        if status == "done" and file_path and os.path.exists(file_path):
            ctk.CTkButton(
                frame,
                text="Show File",
                width=84,
                height=30,
                font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
                fg_color="#1a1a24",
                hover_color=style.BG_LIGHT,
                text_color=style.FG_PRIMARY,
                corner_radius=style.CORNER_RADIUS_SMALL,
                command=lambda fp=file_path: reveal_in_explorer(fp),
            ).pack(side="right", padx=4)

    def _handle_redownload(self, url, title, quality, fmt, channel):
        self.download_manager.add_job(
            url, title, quality or "1080p", fmt or "mp4", channel=channel or ""
        )
        if self.on_redownload:
            self.on_redownload()

    def _delete_entry(self, row_id):
        self.history.delete_by_id(row_id)
        self._refresh()

    def _delete_all_history(self):
        if messagebox.askyesno(
            "Confirm Clear History",
            "Clear all download history entries?\n\n"
            "Your downloaded video and audio files on disk will NOT be deleted.",
            icon="warning",
        ):
            self.history.clear_all()
            self._refresh()
