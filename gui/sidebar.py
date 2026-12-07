import customtkinter as ctk
from config import APP_NAME
from . import style


class Sidebar(ctk.CTkFrame):
    def __init__(self, master, on_navigate, on_toggle_clipboard=None, on_toggle_mode=None):
        super().__init__(master, fg_color=style.BG_SIDEBAR, width=230, corner_radius=0)
        self.pack_propagate(False)
        self.on_navigate = on_navigate
        self.on_toggle_clipboard = on_toggle_clipboard
        self.on_toggle_mode = on_toggle_mode
        self.buttons = {}
        self.active_item = "Queue"
        self._queue_count = 0
        self._build_ui()

    def _build_ui(self):
        # Brand Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(
            fill="x",
            padx=style.PADDING_LARGE,
            pady=(style.PADDING_XLARGE, style.PADDING_XLARGE),
        )

        logo_box = ctk.CTkFrame(
            header, fg_color=style.ACCENT_DARK, width=34, height=34, corner_radius=9
        )
        logo_box.pack(side="left", padx=(0, style.PADDING_NORMAL))
        logo_box.pack_propagate(False)

        ctk.CTkLabel(
            logo_box,
            text="⤓",
            font=(style.FONT_FAMILY, 16, "bold"),
            text_color=style.FG_PRIMARY,
        ).place(relx=0.5, rely=0.5, anchor="center")

        title_col = ctk.CTkFrame(header, fg_color="transparent")
        title_col.pack(side="left", fill="x")
        ctk.CTkLabel(
            title_col,
            text=APP_NAME,
            font=(style.FONT_FAMILY, 16, "bold"),
            text_color=style.FG_PRIMARY,
        ).pack(anchor="w")

        # Navigation Items
        self._nav_icons = {
            "Queue": "≡",
            "History": "🕘",
            "Settings": "⚙",
            "Open Folder": "📁",
            "About": "ⓘ",
        }

        for name, icon in self._nav_icons.items():
            btn = ctk.CTkButton(
                self,
                text=f"  {icon}   {name}",
                fg_color=style.ACCENT_DARK if name == self.active_item else "transparent",
                text_color=style.FG_PRIMARY if name == self.active_item else style.FG_MUTED,
                hover_color=style.BG_CARD,
                anchor="w",
                height=42,
                corner_radius=style.CORNER_RADIUS_NORMAL,
                font=(style.FONT_FAMILY, style.FONT_SIZE_NORMAL),
                command=lambda n=name: self._handle_click(n),
            )
            btn.pack(fill="x", padx=style.PADDING_NORMAL, pady=3)
            self.buttons[name] = btn

        # Live Status Card at bottom
        status_card = ctk.CTkFrame(
            self, fg_color=style.BG_CARD, corner_radius=style.CORNER_RADIUS_NORMAL
        )
        status_card.pack(
            side="bottom", fill="x", padx=style.PADDING_NORMAL, pady=style.PADDING_NORMAL
        )

        ctk.CTkLabel(
            status_card,
            text="LIVE STATUS",
            font=(style.FONT_FAMILY, style.FONT_SIZE_TINY, "bold"),
            text_color=style.FG_MUTED,
        ).pack(anchor="w", padx=style.PADDING_NORMAL, pady=(style.PADDING_NORMAL, 4))

        self.clipboard_btn = ctk.CTkButton(
            status_card,
            text="●  Clipboard Active",
            height=30,
            anchor="w",
            fg_color=style.BG,
            hover_color=style.BG_LIGHT,
            text_color=style.STATUS_SUCCESS,
            corner_radius=style.CORNER_RADIUS_SMALL,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL, "bold"),
            command=self._on_clip_click,
        )
        self.clipboard_btn.pack(fill="x", padx=style.PADDING_NORMAL, pady=(0, 6))

        self.mode_btn = ctk.CTkButton(
            status_card,
            text="Mode: Ask First",
            height=30,
            anchor="w",
            fg_color=style.BG,
            hover_color=style.BG_LIGHT,
            text_color=style.ACCENT_LIGHT,
            corner_radius=style.CORNER_RADIUS_SMALL,
            font=(style.FONT_FAMILY, style.FONT_SIZE_SMALL),
            command=self._on_mode_click,
        )
        self.mode_btn.pack(
            fill="x", padx=style.PADDING_NORMAL, pady=(0, style.PADDING_NORMAL)
        )

    def _on_clip_click(self):
        if self.on_toggle_clipboard:
            self.on_toggle_clipboard()

    def _on_mode_click(self):
        if self.on_toggle_mode:
            self.on_toggle_mode()

    def _handle_click(self, name):
        if name != "Open Folder":
            self.set_active(name)
        self.on_navigate(name)

    def set_active(self, name):
        self.active_item = name
        for item, btn in self.buttons.items():
            if item == name:
                btn.configure(fg_color=style.ACCENT_DARK, text_color=style.FG_PRIMARY)
            else:
                btn.configure(fg_color="transparent", text_color=style.FG_MUTED)

    def update_queue_badge(self, active_count: int):
        self._queue_count = active_count
        icon = self._nav_icons["Queue"]
        label = f"  {icon}   Queue ({active_count})" if active_count > 0 else f"  {icon}   Queue"
        if "Queue" in self.buttons:
            self.buttons["Queue"].configure(text=label)

    def update_status(self, clipboard_enabled: bool, mode: str):
        if clipboard_enabled:
            self.clipboard_btn.configure(
                text="●  Clipboard Active", text_color=style.STATUS_SUCCESS
            )
        else:
            self.clipboard_btn.configure(
                text="○  Clipboard Paused", text_color=style.FG_MUTED
            )

        mode_text = "Auto Download" if mode == "auto" else "Ask First"
        self.mode_btn.configure(text=f"⚡  Mode: {mode_text}")
