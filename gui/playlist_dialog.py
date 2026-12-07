from tkinter import filedialog
import customtkinter as ctk
from config import APP_NAME, get_resource_path
from . import style

QUALITIES = ["best", "4K", "1080p", "720p", "480p", "audio"]


class PlaylistDialog(ctk.CTkToplevel):
    def __init__(self, master, config, entries=None, playlist_title="Playlist"):
        super().__init__(master)
        self.withdraw()
        self.title(f"{APP_NAME} — Playlist")
        self.geometry("540x640")
        self.configure(fg_color=style.BG)
        self.attributes("-topmost", True)

        icon_path = get_resource_path("myicon.ico")
        try:
            self.after(200, lambda: self.iconbitmap(icon_path))
        except Exception:
            pass

        self.entries = entries or []
        self.playlist_title = playlist_title
        self.config_obj = config
        self.on_confirm = None
        self.checkbox_vars = []

        self.quality_var = ctk.StringVar(value=config["default_quality"])
        self.format_var = ctk.StringVar(value=config["default_format"])
        self.folder_var = ctk.StringVar(value=config["download_folder"])
        self.select_all_var = ctk.BooleanVar(value=True)

        self._build_ui()
        if entries is not None:
            self.populate_entries(self.entries, playlist_title)

    def _build_ui(self):
        self.header_label = ctk.CTkLabel(
            self,
            text="Loading Playlist...",
            font=(style.FONT_FAMILY, style.FONT_SIZE_XLARGE, "bold"),
            text_color=style.FG_PRIMARY,
        )
        self.header_label.pack(
            anchor="w",
            padx=style.PADDING_XLARGE,
            pady=(style.PADDING_XLARGE, style.PADDING_XS),
        )

        self.subtitle_label = ctk.CTkLabel(
            self,
            text="Fetching playlist videos with yt-dlp...",
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        )
        self.subtitle_label.pack(
            anchor="w", padx=style.PADDING_XLARGE, pady=(0, style.PADDING_NORMAL)
        )

        self.select_all_cb = ctk.CTkCheckBox(
            self,
            text="Select All Videos",
            variable=self.select_all_var,
            border_color=style.MUTED,
            hover_color=style.ACCENT_DARK,
            checkmark_color=style.FG_PRIMARY,
            fg_color=style.ACCENT_DARK,
            command=self._toggle_all,
        )
        self.select_all_cb.pack(
            anchor="w", padx=style.PADDING_XLARGE, pady=(0, style.PADDING_NORMAL)
        )

        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color=style.BG_CARD, corner_radius=style.CORNER_RADIUS_NORMAL
        )
        self.scroll.pack(
            fill="both", expand=True, padx=style.PADDING_XLARGE, pady=(0, style.PADDING_NORMAL)
        )

        self.loading_label = ctk.CTkLabel(
            self.scroll,
            text="Please wait, loading video list...",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
            text_color=style.FG_MUTED,
        )
        self.loading_label.pack(pady=80)

        # Options Row
        opts_row = ctk.CTkFrame(self, fg_color="transparent")
        opts_row.pack(fill="x", padx=style.PADDING_XLARGE, pady=style.PADDING_SMALL)

        ctk.CTkLabel(opts_row, text="Quality", text_color=style.FG_PRIMARY).pack(
            side="left", padx=(0, 8)
        )
        self.quality_menu = ctk.CTkOptionMenu(
            opts_row,
            values=QUALITIES,
            variable=self.quality_var,
            width=120,
            fg_color=style.BG_CARD,
            button_color=style.BG_CARD,
            dropdown_fg_color=style.BG_CARD,
        )
        self.quality_menu.pack(side="left")

        ctk.CTkSegmentedButton(
            opts_row,
            values=["mp4", "mp3"],
            variable=self.format_var,
            selected_color=style.ACCENT_DARK,
            selected_hover_color=style.ACCENT_LIGHT,
            command=self._on_format_changed,
        ).pack(side="right")
        self._on_format_changed(self.format_var.get())

        # Save Location
        ctk.CTkLabel(
            self,
            text="Save to",
            text_color=style.FG_MUTED,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
        ).pack(anchor="w", padx=style.PADDING_XLARGE, pady=(style.PADDING_XS, 0))

        path_row = ctk.CTkFrame(self, fg_color="transparent")
        path_row.pack(fill="x", padx=style.PADDING_XLARGE, pady=style.PADDING_SMALL)

        ctk.CTkEntry(
            path_row,
            textvariable=self.folder_var,
            height=36,
            fg_color=style.BG_CARD,
            border_color=style.BG_CARD,
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            path_row,
            text="Browse",
            width=80,
            height=36,
            fg_color=style.BG_CARD,
            hover_color=style.BG_LIGHT,
            command=self._browse,
        ).pack(side="left", padx=(style.PADDING_SMALL, 0))

        # Action Buttons
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(
            fill="x",
            padx=style.PADDING_XLARGE,
            pady=(style.PADDING_NORMAL, style.PADDING_XLARGE),
        )

        ctk.CTkButton(
            btn_row,
            text="Cancel",
            height=38,
            fg_color=style.BG_CARD,
            hover_color=style.DANGER,
            command=self.destroy,
        ).pack(side="left", expand=True, fill="x", padx=(0, style.PADDING_SMALL))

        self.confirm_btn = ctk.CTkButton(
            btn_row,
            text="Download Selected",
            height=38,
            state="disabled",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            fg_color=style.ACCENT_DARK,
            hover_color=style.ACCENT_LIGHT,
            command=self._confirm,
        )
        self.confirm_btn.pack(side="left", expand=True, fill="x", padx=(style.PADDING_SMALL, 0))

    def populate_entries(self, entries, playlist_title="Playlist"):
        if not self.winfo_exists():
            return
        self.entries = entries
        self.playlist_title = playlist_title or "Playlist"
        for child in self.scroll.winfo_children():
            child.destroy()
        self.checkbox_vars.clear()

        if not entries:
            self.header_label.configure(text="Playlist Unavailable")
            self.subtitle_label.configure(
                text="No accessible videos were found (playlist may be private or empty)."
            )
            self.confirm_btn.configure(state="disabled", text="Download Selected (0)")
            return

        self.title(f"{APP_NAME} — {self.playlist_title} ({len(entries)} videos)")
        self.header_label.configure(text=self.playlist_title[:42])
        self.subtitle_label.configure(
            text=f"Found {len(entries)} videos. Choose which ones to queue."
        )

        for idx, entry in enumerate(entries, start=1):
            var = ctk.BooleanVar(value=True)
            title = entry.get("title") or entry.get("id") or f"Video {idx}"
            duration = entry.get("duration_string") or ""
            label = f"{idx}. {title}" + (f"  [{duration}]" if duration else "")

            item_frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
            item_frame.pack(anchor="w", pady=3, fill="x")

            ctk.CTkCheckBox(
                item_frame,
                text=label,
                variable=var,
                border_color=style.MUTED,
                hover_color=style.ACCENT_DARK,
                checkmark_color=style.FG_PRIMARY,
                fg_color=style.ACCENT_DARK,
                font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
                text_color=style.FG_PRIMARY,
                command=self._update_selected_count,
            ).pack(side="left", fill="x", expand=True)
            self.checkbox_vars.append((var, entry))

        self._update_selected_count()

    def show_error(self, message: str):
        if not self.winfo_exists():
            return
        for child in self.scroll.winfo_children():
            child.destroy()
        self.header_label.configure(text="Failed to Load Playlist")
        self.subtitle_label.configure(text="Could not retrieve playlist metadata.")
        ctk.CTkLabel(
            self.scroll,
            text=message[:200],
            wraplength=420,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.STATUS_DANGER,
        ).pack(pady=60, padx=16)

    def _on_format_changed(self, fmt_value):
        if fmt_value == "mp3":
            self.quality_menu.configure(state="disabled")
        else:
            self.quality_menu.configure(state="normal")

    def _update_selected_count(self):
        count = sum(1 for var, _ in self.checkbox_vars if var.get())
        self.confirm_btn.configure(
            text=f"Download Selected ({count})",
            state="normal" if count > 0 else "disabled",
        )
        if self.checkbox_vars:
            self.select_all_var.set(count == len(self.checkbox_vars))

    def _toggle_all(self):
        val = self.select_all_var.get()
        for var, _ in self.checkbox_vars:
            var.set(val)
        self._update_selected_count()

    def _browse(self):
        folder = filedialog.askdirectory(initialdir=self.folder_var.get())
        if folder:
            self.folder_var.set(folder)

    def _confirm(self):
        selected = [entry for var, entry in self.checkbox_vars if var.get()]
        if self.on_confirm and selected:
            self.on_confirm(
                selected,
                self.quality_var.get(),
                self.format_var.get(),
                self.folder_var.get(),
            )
        self.destroy()

    def show(self):
        self.deiconify()
        self.lift()
        self.focus_force()
