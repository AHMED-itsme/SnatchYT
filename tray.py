import os
import threading
import pystray
from PIL import Image, ImageDraw
from config import APP_NAME, get_resource_path


def _load_icon_image():
    """Load myicon.ico via PyInstaller-safe resource lookup, or draw a fallback icon."""
    try:
        icon_path = get_resource_path("myicon.ico")
        if os.path.exists(icon_path):
            img = Image.open(icon_path)
            if img.mode != "RGBA":
                img = img.convert("RGBA")
            return img.resize((64, 64), Image.Resampling.LANCZOS)
    except Exception:
        pass

    size = 64
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((0, 0, size, size), radius=16, fill=(124, 58, 237, 255))
    draw.polygon([(26, 18), (26, 46), (48, 32)], fill=(255, 255, 255, 255))
    draw.rectangle((18, 52, 46, 56), fill=(255, 255, 255, 255))
    return img


class TrayIcon:
    def __init__(self, app):
        self.app = app
        self.icon = pystray.Icon(
            APP_NAME, _load_icon_image(), APP_NAME, menu=self._build_menu()
        )
        self._thread = None

    def _dispatch(self, fn):
        """Schedule GUI actions safely onto the Tkinter main thread."""
        try:
            self.app.root.after(0, fn)
        except Exception:
            pass

    def _mode_label(self):
        mode = self.app.config["mode"]
        return f"Mode: {'Auto Download' if mode == 'auto' else 'Ask First'}"

    def _clipboard_label(self):
        enabled = bool(self.app.config.get("clipboard_enabled", True))
        return f"Clipboard Watcher: {'On' if enabled else 'Off'}"

    def _build_menu(self):
        return pystray.Menu(
            pystray.MenuItem(
                f"Open {APP_NAME}",
                lambda: self._dispatch(self.app.show_main_window),
                default=True,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                self._clipboard_label(),
                lambda: self._dispatch(self.app.toggle_clipboard),
            ),
            pystray.MenuItem(
                self._mode_label(),
                lambda: self._dispatch(self.app.toggle_mode),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Show Queue",
                lambda: self._dispatch(self.app.show_queue_window),
            ),
            pystray.MenuItem(
                "History",
                lambda: self._dispatch(self.app.show_history_window),
            ),
            pystray.MenuItem(
                "Settings",
                lambda: self._dispatch(self.app.show_settings_window),
            ),
            pystray.MenuItem(
                "Open Download Folder",
                lambda: self._dispatch(self.app.open_download_folder),
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                "Quit",
                lambda: self._dispatch(self.app.quit_app),
            ),
        )

    def refresh_menu(self):
        try:
            self.icon.menu = self._build_menu()
            self.icon.update_menu()
        except Exception:
            pass

    def start(self):
        self._thread = threading.Thread(target=self.icon.run, daemon=True)
        self._thread.start()

    def stop(self):
        try:
            self.icon.stop()
        except Exception:
            pass
