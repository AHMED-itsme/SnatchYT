from tkinter import filedialog
import customtkinter as ctk
from config import APP_NAME, set_windows_startup
from downloader import find_ffmpeg
from . import style

QUALITIES = ["best", "4K", "1080p", "720p", "480p", "audio"]


class SettingsView(ctk.CTkFrame):
    def __init__(self, master, config, on_save=None):
        super().__init__(master, fg_color="transparent")
        self.config_obj = config
        self.on_save = on_save
        self._save_reset_after = None

        self.mode_var = ctk.StringVar()
        self.clipboard_var = ctk.BooleanVar()
        self.quality_var = ctk.StringVar()
        self.format_var = ctk.StringVar()
        self.folder_var = ctk.StringVar()
        self.concurrent_var = ctk.IntVar()
        self.start_win_var = ctk.BooleanVar()
        self.start_min_var = ctk.BooleanVar()
        self.categorize_var = ctk.BooleanVar()
        self.embed_thumbnail_var = ctk.BooleanVar()
        self.ffmpeg_var = ctk.StringVar()

        self.sync_from_config()
        self._build_ui()

    def sync_from_config(self):
        c = self.config_obj
        self.mode_var.set("Auto" if c["mode"] == "auto" else "Ask")
        self.clipboard_var.set(bool(c.get("clipboard_enabled", True)))
        self.quality_var.set(c["default_quality"])
        self.format_var.set(c["default_format"].upper())
        self.folder_var.set(c["download_folder"])
        self.concurrent_var.set(int(c["max_concurrent"]))
        self.start_win_var.set(bool(c.get("start_with_windows", False)))
        self.start_min_var.set(bool(c.get("start_minimized", False)))
        self.categorize_var.set(bool(c.get("categorize_by_channel", True)))
        self.embed_thumbnail_var.set(bool(c.get("embed_thumbnail", True)))
        self.ffmpeg_var.set(c.get("ffmpeg_path", ""))
        if hasattr(self, "ffmpeg_status_label"):
            self._refresh_ffmpeg_status()

    def _build_ui(self):
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(
            fill="x",
            padx=style.PADDING_XLARGE,
            pady=(style.PADDING_XLARGE, style.PADDING_SMALL),
        )

        ctk.CTkLabel(
            header_frame,
            text="Settings",
            font=(style.FONT_FAMILY, style.FONT_SIZE_XLARGE, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")

        ctk.CTkLabel(
            header_frame,
            text=f"Configure how {APP_NAME} watches links, processes media, and integrates with Windows.",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
            text_color=style.FG_MUTED,
        ).pack(anchor="w", pady=(style.PADDING_XS, 0))

        # Bottom Save Bar
        bottom_bar = ctk.CTkFrame(self, fg_color="transparent")
        bottom_bar.pack(
            side="bottom", fill="x", padx=style.PADDING_XLARGE, pady=style.PADDING_LARGE
        )

        self.save_btn = ctk.CTkButton(
            bottom_bar,
            text="Save Changes",
            height=44,
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            fg_color=style.ACCENT_DARK,
            hover_color=style.ACCENT_LIGHT,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_NORMAL,
            command=self.save_settings,
        )
        self.save_btn.pack(fill="x")

        container = ctk.CTkScrollableFrame(self, fg_color="transparent")
        container.pack(
            fill="both", expand=True, padx=style.PADDING_NORMAL, pady=(style.PADDING_SMALL, 0)
        )

        self._build_behavior_section(container)
        self._build_organization_section(container)
        self._build_system_section(container)

    def _build_behavior_section(self, parent):
        box = self._create_card(parent, "BEHAVIOR")

        row_clip = self._create_row(
            box,
            "Clipboard Watcher",
            "Automatically detect copied YouTube and YouTube Music links.",
        )
        ctk.CTkSwitch(
            row_clip,
            text="",
            variable=self.clipboard_var,
            progress_color=style.ACCENT_DARK,
            button_color=style.FG_PRIMARY,
            button_hover_color=style.FG_PRIMARY,
        ).pack(side="right")

        row_mode = self._create_row(
            box,
            "Default Clipboard Mode",
            "Ask for quality & folder each time, or queue immediately with defaults.",
        )
        ctk.CTkSegmentedButton(
            row_mode,
            values=["Ask", "Auto"],
            variable=self.mode_var,
            selected_color=style.ACCENT_DARK,
            selected_hover_color=style.ACCENT_LIGHT,
            fg_color=style.BG,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
        ).pack(side="right")

        row_quality = self._create_row(
            box, "Default Video Quality", "Preferred resolution when downloading MP4 video."
        )
        ctk.CTkOptionMenu(
            row_quality,
            values=QUALITIES,
            variable=self.quality_var,
            fg_color=style.BG,
            button_color=style.BG,
            button_hover_color=style.ACCENT_DARK,
            dropdown_fg_color=style.BG_CARD,
            dropdown_hover_color=style.ACCENT_DARK,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
        ).pack(side="right")

        row_format = self._create_row(
            box, "Default Format", "Choose MP4 video or MP3 audio extraction."
        )
        ctk.CTkSegmentedButton(
            row_format,
            values=["MP4", "MP3"],
            variable=self.format_var,
            selected_color=style.ACCENT_DARK,
            selected_hover_color=style.ACCENT_LIGHT,
            fg_color=style.BG,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
        ).pack(side="right")

        # Concurrent Downloads slider
        slider_frame = ctk.CTkFrame(box, fg_color="transparent")
        slider_frame.pack(fill="x", padx=style.PADDING_NORMAL, pady=style.PADDING_SMALL)

        row_header = ctk.CTkFrame(slider_frame, fg_color="transparent")
        row_header.pack(fill="x")

        text_sub = ctk.CTkFrame(row_header, fg_color="transparent")
        text_sub.pack(side="left")
        ctk.CTkLabel(
            text_sub,
            text="Concurrent Downloads",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            text_sub,
            text="Maximum number of videos downloading in parallel (recommended: 2–4).",
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        ).pack(anchor="w")

        controls = ctk.CTkFrame(row_header, fg_color="transparent")
        controls.pack(side="right")
        ctk.CTkSlider(
            controls,
            from_=1,
            to=8,
            number_of_steps=7,
            variable=self.concurrent_var,
            button_color=style.ACCENT_DARK,
            progress_color=style.ACCENT_DARK,
            fg_color=style.BG,
            width=130,
        ).pack(side="left", padx=(0, style.PADDING_SMALL))

        badge = ctk.CTkFrame(controls, fg_color=style.BG, corner_radius=6, width=32, height=32)
        badge.pack(side="left")
        badge.pack_propagate(False)
        ctk.CTkLabel(
            badge,
            textvariable=self.concurrent_var,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
            text_color=style.FG_PRIMARY,
        ).place(relx=0.5, rely=0.5, anchor="center")

    def _build_organization_section(self, parent):
        box = self._create_card(parent, "ORGANIZATION & MEDIA")

        row_cat = self._create_row(
            box,
            "Organize into channel folders",
            "Group downloaded files inside subfolders named after the channel.",
            icon="📁",
        )
        ctk.CTkSwitch(
            row_cat,
            text="",
            variable=self.categorize_var,
            progress_color=style.ACCENT_DARK,
            button_color=style.FG_PRIMARY,
            button_hover_color=style.FG_PRIMARY,
        ).pack(side="right")

        row_embed = self._create_row(
            box,
            "Embed thumbnail as cover art",
            "Embed the video thumbnail directly inside MP4 and MP3 files (requires FFmpeg).",
            icon="🖼",
        )
        ctk.CTkSwitch(
            row_embed,
            text="",
            variable=self.embed_thumbnail_var,
            progress_color=style.ACCENT_DARK,
            button_color=style.FG_PRIMARY,
            button_hover_color=style.FG_PRIMARY,
        ).pack(side="right")

        loc_frame = ctk.CTkFrame(box, fg_color="transparent")
        loc_frame.pack(fill="x", padx=style.PADDING_NORMAL, pady=style.PADDING_SMALL)

        ctk.CTkLabel(
            loc_frame,
            text="Download Location",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            loc_frame,
            text="Default directory where videos and audio files are saved.",
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        ).pack(anchor="w", pady=(0, style.PADDING_SMALL))

        input_row = ctk.CTkFrame(loc_frame, fg_color="transparent")
        input_row.pack(fill="x")

        ctk.CTkEntry(
            input_row,
            textvariable=self.folder_var,
            height=38,
            fg_color=style.BG,
            border_color=style.BG,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
        ).pack(side="left", fill="x", expand=True)

        ctk.CTkButton(
            input_row,
            text="Browse",
            width=100,
            height=38,
            fg_color=style.BG,
            hover_color=style.ACCENT_DARK,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=self._browse_folder,
        ).pack(side="left", padx=(style.PADDING_SMALL, 0))

    def _build_system_section(self, parent):
        box = self._create_card(parent, "SYSTEM")

        row_start = self._create_row(
            box,
            "Start with Windows",
            f"Automatically launch {APP_NAME} when you sign in to Windows.",
            icon="⏻",
        )
        ctk.CTkSwitch(
            row_start,
            text="",
            variable=self.start_win_var,
            progress_color=style.ACCENT_DARK,
            button_color=style.FG_PRIMARY,
            button_hover_color=style.FG_PRIMARY,
        ).pack(side="right")

        row_min = self._create_row(
            box,
            "Launch minimized to system tray",
            "Start quietly in the background tray without opening the main window.",
            icon="🗕",
        )
        ctk.CTkSwitch(
            row_min,
            text="",
            variable=self.start_min_var,
            progress_color=style.ACCENT_DARK,
            button_color=style.FG_PRIMARY,
            button_hover_color=style.FG_PRIMARY,
        ).pack(side="right")

        ffmpeg_frame = ctk.CTkFrame(box, fg_color="transparent")
        ffmpeg_frame.pack(fill="x", padx=style.PADDING_NORMAL, pady=style.PADDING_SMALL)

        head = ctk.CTkFrame(ffmpeg_frame, fg_color="transparent")
        head.pack(fill="x")

        icon_box = ctk.CTkFrame(head, fg_color=style.BG, width=32, height=32, corner_radius=8)
        icon_box.pack(side="left", padx=(0, style.PADDING_SMALL))
        icon_box.pack_propagate(False)
        ctk.CTkLabel(icon_box, text="⚙", text_color=style.ACCENT_LIGHT).place(
            relx=0.5, rely=0.5, anchor="center"
        )

        txt_box = ctk.CTkFrame(head, fg_color="transparent")
        txt_box.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            txt_box,
            text="FFmpeg Executable (Optional)",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")

        self.ffmpeg_status_label = ctk.CTkLabel(
            txt_box,
            text="",
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        )
        self.ffmpeg_status_label.pack(anchor="w")

        input_row = ctk.CTkFrame(ffmpeg_frame, fg_color="transparent")
        input_row.pack(fill="x", pady=(style.PADDING_SMALL, 0))

        ffmpeg_entry = ctk.CTkEntry(
            input_row,
            textvariable=self.ffmpeg_var,
            height=38,
            placeholder_text="Leave blank to auto-detect from PATH",
            fg_color=style.BG,
            border_color=style.BG,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
        )
        ffmpeg_entry.pack(side="left", fill="x", expand=True)
        ffmpeg_entry.bind("<FocusOut>", lambda _e: self._refresh_ffmpeg_status())

        ctk.CTkButton(
            input_row,
            text="Browse",
            width=100,
            height=38,
            fg_color=style.BG,
            hover_color=style.ACCENT_DARK,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=self._browse_ffmpeg,
        ).pack(side="left", padx=(style.PADDING_SMALL, 0))

        self._refresh_ffmpeg_status()

    def _refresh_ffmpeg_status(self):
        detected = find_ffmpeg(self.ffmpeg_var.get().strip())
        if detected:
            self.ffmpeg_status_label.configure(
                text=f"✓ Detected: {detected}",
                text_color=style.STATUS_SUCCESS,
            )
        else:
            self.ffmpeg_status_label.configure(
                text="⚠ Not detected — install via 'winget install Gyan.FFmpeg' for 1080p+ & MP3",
                text_color=style.STATUS_WARNING,
            )

    def _create_card(self, parent, section_title):
        card = ctk.CTkFrame(parent, fg_color=style.BG_CARD, corner_radius=style.CORNER_RADIUS_NORMAL)
        card.pack(fill="x", pady=style.PADDING_SMALL)

        ctk.CTkLabel(
            card,
            text=section_title,
            font=(style.FONT_FAMILY, 11, "bold"),
            text_color=style.ACCENT_LIGHT,
        ).pack(
            anchor="w",
            padx=style.PADDING_NORMAL,
            pady=(style.PADDING_NORMAL, style.PADDING_SMALL),
        )
        return card

    def _create_row(self, card, title, subtitle, icon=None):
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=style.PADDING_NORMAL, pady=style.PADDING_SMALL)

        if icon:
            icon_box = ctk.CTkFrame(row, fg_color=style.BG, width=32, height=32, corner_radius=8)
            icon_box.pack(side="left", padx=(0, style.PADDING_SMALL))
            icon_box.pack_propagate(False)
            ctk.CTkLabel(
                icon_box, text=icon, font=(style.FONT_FAMILY, 14), text_color=style.ACCENT_LIGHT
            ).place(relx=0.5, rely=0.5, anchor="center")

        text_frame = ctk.CTkFrame(row, fg_color="transparent")
        text_frame.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            text_frame,
            text=title,
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            text_frame,
            text=subtitle,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        ).pack(anchor="w", pady=(2, 0))

        return row

    def _browse_folder(self):
        folder = filedialog.askdirectory(initialdir=self.folder_var.get())
        if folder:
            self.folder_var.set(folder)

    def _browse_ffmpeg(self):
        path = filedialog.askopenfilename(
            title="Select ffmpeg.exe",
            filetypes=[("FFmpeg Executable", "ffmpeg.exe"), ("All Files", "*.*")],
        )
        if path:
            self.ffmpeg_var.set(path)
            self._refresh_ffmpeg_status()

    def save_settings(self):
        start_win = bool(self.start_win_var.get())
        updates = {
            "mode": self.mode_var.get().lower(),
            "clipboard_enabled": bool(self.clipboard_var.get()),
            "default_quality": self.quality_var.get(),
            "default_format": self.format_var.get().lower(),
            "download_folder": self.folder_var.get().strip() or self.config_obj["download_folder"],
            "max_concurrent": int(self.concurrent_var.get()),
            "start_with_windows": start_win,
            "start_minimized": bool(self.start_min_var.get()),
            "categorize_by_channel": bool(self.categorize_var.get()),
            "embed_thumbnail": bool(self.embed_thumbnail_var.get()),
            "ffmpeg_path": self.ffmpeg_var.get().strip(),
        }
        self.config_obj.update_many(updates)
        set_windows_startup(start_win)
        self._refresh_ffmpeg_status()

        if self.on_save:
            self.on_save()

        # Visual confirmation feedback
        if self._save_reset_after:
            try:
                self.after_cancel(self._save_reset_after)
            except Exception:
                pass
        self.save_btn.configure(text="✓   Settings Saved", fg_color=style.STATUS_SUCCESS)
        self._save_reset_after = self.after(
            2000,
            lambda: self.save_btn.configure(text="Save Changes", fg_color=style.ACCENT_DARK),
        )
