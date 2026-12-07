import threading
from tkinter import filedialog
import customtkinter as ctk
from config import APP_NAME, get_resource_path
from downloader import get_single_video_info
from . import style

QUALITIES = ["best", "4K", "1080p", "720p", "480p", "audio"]


class AskDialog(ctk.CTkToplevel):
    def __init__(self, master, url, config, playlist_url=None, on_switch_playlist=None):
        super().__init__(master)
        self.withdraw()
        self.title(f"{APP_NAME} — Download Video")
        self.geometry("520x470" if playlist_url else "520x430")
        self.configure(fg_color=style.BG)
        self.resizable(False, False)
        self.attributes("-topmost", True)

        icon_path = get_resource_path("myicon.ico")
        try:
            self.after(200, lambda: self.iconbitmap(icon_path))
        except Exception:
            pass

        self.url = url
        self.playlist_url = playlist_url
        self.on_switch_playlist = on_switch_playlist
        self.config_obj = config
        self.on_confirm = None  # callback(quality, fmt, folder, resolved_title, resolved_channel)

        self.resolved_title = ""
        self.resolved_channel = ""

        self.folder_var = ctk.StringVar(value=config["download_folder"])
        self.quality_var = ctk.StringVar(value=config["default_quality"])
        self.format_var = ctk.StringVar(value=config["default_format"])

        self._build_ui()
        self._start_metadata_fetch()

    def _build_ui(self):
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(
            fill="both", expand=True, padx=style.PADDING_XLARGE, pady=style.PADDING_LARGE
        )

        # Header
        ctk.CTkLabel(
            main_frame,
            text="YouTube Link Detected",
            font=(style.FONT_FAMILY, style.FONT_SIZE_LARGE, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")

        # Live video metadata card
        info_card = ctk.CTkFrame(
            main_frame, fg_color=style.BG_CARD, corner_radius=style.CORNER_RADIUS_NORMAL
        )
        info_card.pack(fill="x", pady=(style.PADDING_SMALL, style.PADDING_NORMAL))

        self.video_title_label = ctk.CTkLabel(
            info_card,
            text="Fetching video details...",
            wraplength=445,
            justify="left",
            anchor="w",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            text_color=style.FG_PRIMARY,
        )
        self.video_title_label.pack(
            fill="x", padx=style.PADDING_NORMAL, pady=(style.PADDING_NORMAL, 2)
        )

        self.video_meta_label = ctk.CTkLabel(
            info_card,
            text=self.url,
            wraplength=445,
            justify="left",
            anchor="w",
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        )
        self.video_meta_label.pack(
            fill="x", padx=style.PADDING_NORMAL, pady=(0, style.PADDING_NORMAL)
        )

        # Optional banner when copied URL belongs to a playlist
        if self.playlist_url and self.on_switch_playlist:
            pl_bar = ctk.CTkFrame(
                main_frame, fg_color="#1a1829", corner_radius=style.CORNER_RADIUS_SMALL
            )
            pl_bar.pack(fill="x", pady=(0, style.PADDING_NORMAL))
            ctk.CTkLabel(
                pl_bar,
                text="Playlist detected in this link",
                font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
                text_color=style.ACCENT_LIGHT,
            ).pack(side="left", padx=style.PADDING_NORMAL, pady=6)
            ctk.CTkButton(
                pl_bar,
                text="Select from Playlist →",
                width=145,
                height=26,
                font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
                fg_color=style.ACCENT_DARK,
                hover_color=style.ACCENT_LIGHT,
                corner_radius=style.CORNER_RADIUS_SMALL,
                command=self._switch_to_playlist,
            ).pack(side="right", padx=style.PADDING_SMALL, pady=6)

        # Controls
        controls_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        controls_frame.pack(fill="x", pady=(0, style.PADDING_NORMAL))

        self.format_seg = ctk.CTkSegmentedButton(
            controls_frame,
            values=["mp4", "mp3"],
            variable=self.format_var,
            selected_color=style.ACCENT_DARK,
            selected_hover_color=style.ACCENT_LIGHT,
            unselected_color=style.BG_CARD,
            unselected_hover_color=style.BG_LIGHT,
            command=self._on_format_changed,
        )
        self._create_row(controls_frame, "Format", self.format_seg)

        self.quality_menu = ctk.CTkOptionMenu(
            controls_frame,
            values=QUALITIES,
            variable=self.quality_var,
            fg_color=style.BG_CARD,
            button_color=style.BG_CARD,
            dropdown_fg_color=style.BG_CARD,
            button_hover_color=style.BG_LIGHT,
        )
        self._create_row(controls_frame, "Quality", self.quality_menu)
        self._on_format_changed(self.format_var.get())

        # Folder Picker
        folder_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        folder_frame.pack(fill="x", pady=(0, style.PADDING_LARGE))

        ctk.CTkLabel(
            folder_frame,
            text="Save to",
            text_color=style.FG_MUTED,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
        ).pack(anchor="w", pady=(0, 4))

        path_row = ctk.CTkFrame(folder_frame, fg_color="transparent")
        path_row.pack(fill="x")

        ctk.CTkEntry(
            path_row,
            textvariable=self.folder_var,
            height=36,
            fg_color=style.BG_CARD,
            border_color=style.BG_CARD,
            border_width=1,
        ).pack(side="left", fill="x", expand=True, padx=(0, style.PADDING_SMALL))

        ctk.CTkButton(
            path_row,
            text="Browse",
            width=84,
            height=36,
            fg_color=style.BG_CARD,
            hover_color=style.BG_LIGHT,
            command=self._browse,
        ).pack(side="left")

        # Bottom Action Buttons
        btn_row = ctk.CTkFrame(main_frame, fg_color="transparent")
        btn_row.pack(fill="x", side="bottom")

        ctk.CTkButton(
            btn_row,
            text="Ignore",
            height=38,
            fg_color=style.BG_CARD,
            hover_color=style.DANGER,
            command=self._ignore,
        ).pack(side="left", expand=True, fill="x", padx=(0, style.PADDING_SMALL))

        ctk.CTkButton(
            btn_row,
            text="Download",
            height=38,
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            fg_color=style.ACCENT_DARK,
            hover_color=style.ACCENT_LIGHT,
            command=self._confirm,
        ).pack(side="left", expand=True, fill="x", padx=(style.PADDING_SMALL, 0))

    def _create_row(self, parent, label, widget):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=5)
        ctk.CTkLabel(row, text=label, text_color=style.FG_PRIMARY, width=75, anchor="w").pack(
            side="left", padx=(0, style.PADDING_NORMAL)
        )
        widget.pack(side="right", fill="x", expand=True)

    def _on_format_changed(self, fmt_value):
        if fmt_value == "mp3":
            self.quality_menu.configure(state="disabled")
        else:
            self.quality_menu.configure(state="normal")

    def _start_metadata_fetch(self):
        def worker():
            try:
                meta = get_single_video_info(self.url)
            except Exception:
                meta = {}
            self.after(0, lambda: self._apply_metadata(meta))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_metadata(self, meta: dict):
        if not self.winfo_exists():
            return
        title = meta.get("title")
        channel = meta.get("channel")
        duration = meta.get("duration_string")
        if title:
            self.resolved_title = title
            self.resolved_channel = channel or ""
            self.video_title_label.configure(text=title)
            parts = [p for p in (channel, duration) if p]
            if parts:
                self.video_meta_label.configure(text="  •  ".join(parts))
        else:
            self.video_title_label.configure(text="Ready to download")

    def _switch_to_playlist(self):
        pl_url = self.playlist_url
        cb = self.on_switch_playlist
        self.destroy()
        if cb and pl_url:
            cb(pl_url)

    def _browse(self):
        folder = filedialog.askdirectory(initialdir=self.folder_var.get())
        if folder:
            self.folder_var.set(folder)

    def _confirm(self):
        if self.on_confirm:
            self.on_confirm(
                self.quality_var.get(),
                self.format_var.get(),
                self.folder_var.get(),
                self.resolved_title,
                self.resolved_channel,
            )
        self.destroy()

    def show(self):
        self.deiconify()
        self.lift()
        self.focus_force()

    def _ignore(self):
        self.destroy()
