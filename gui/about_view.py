import webbrowser
import customtkinter as ctk
from config import APP_NAME, APP_VERSION, GITHUB_URL
from . import style


class AboutView(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self._build_ui()

    def _build_ui(self):
        header_frame = ctk.CTkFrame(self, fg_color="transparent")
        header_frame.pack(
            fill="x",
            padx=style.PADDING_XLARGE,
            pady=(style.PADDING_XLARGE, style.PADDING_SMALL),
        )

        ctk.CTkLabel(
            header_frame,
            text="About",
            font=(style.FONT_FAMILY, style.FONT_SIZE_XLARGE, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")

        content = ctk.CTkFrame(
            self, fg_color=style.BG_CARD, corner_radius=style.CORNER_RADIUS_NORMAL
        )
        content.pack(
            fill="both", expand=True, padx=style.PADDING_XLARGE, pady=style.PADDING_XLARGE
        )

        # App Icon Badge
        badge = ctk.CTkFrame(
            content, fg_color=style.ACCENT_DARK, width=56, height=56, corner_radius=14
        )
        badge.pack(pady=(style.PADDING_XLARGE * 1.5, style.PADDING_NORMAL))
        badge.pack_propagate(False)
        ctk.CTkLabel(
            badge,
            text="⤓",
            font=(style.FONT_FAMILY, 26, "bold"),
            text_color=style.FG_PRIMARY,
        ).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            content,
            text=APP_NAME,
            font=(style.FONT_FAMILY, style.FONT_SIZE_XLARGE, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack()

        ctk.CTkLabel(
            content,
            text=f"Version {APP_VERSION}  •  MIT License",
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            text_color=style.FG_MUTED,
        ).pack(pady=(4, style.PADDING_LARGE))

        desc = (
            "A fast, unobtrusive Windows desktop and system-tray downloader for YouTube\n"
            "and YouTube Music — built with Python, CustomTkinter, and yt-dlp.\n\n"
            "• Instant background clipboard detection (Ask First or Auto Download)\n"
            "• Up to 4K MP4 video merging & 192 kbps MP3 extraction via FFmpeg\n"
            "• Automatic cover-art thumbnail embedding & channel folder organization\n"
            "• Interactive playlist picker, concurrent worker pool & SQLite history"
        )
        ctk.CTkLabel(
            content,
            text=desc,
            justify="center",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
            text_color=style.FG_PRIMARY,
        ).pack(padx=style.PADDING_XLARGE, pady=style.PADDING_NORMAL)

        ctk.CTkLabel(
            content,
            text="Created by AHMED-itsme",
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(pady=(style.PADDING_XLARGE, style.PADDING_SMALL))

        ctk.CTkButton(
            content,
            text="View on GitHub  ↗",
            width=180,
            height=38,
            font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL, "bold"),
            fg_color=style.ACCENT_DARK,
            hover_color=style.ACCENT_LIGHT,
            text_color=style.FG_PRIMARY,
            corner_radius=style.CORNER_RADIUS_SMALL,
            command=lambda: webbrowser.open(GITHUB_URL),
        ).pack(pady=(0, style.PADDING_XLARGE))
