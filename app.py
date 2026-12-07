import os
import queue as pyqueue
import subprocess
import threading
import traceback
import customtkinter as ctk

from clipboard_watcher import (
    ClipboardWatcher,
    classify_youtube_url,
    extract_playlist_url,
    is_youtube_url,
    normalize_url_input,
    strip_playlist_params,
)
from config import APP_NAME, Config, get_resource_path
from database import History
from downloader import DownloadManager, clean_error_message, get_playlist_info
from gui import style
from gui.about_view import AboutView
from gui.ask_dialog import AskDialog
from gui.history_view import HistoryView
from gui.playlist_dialog import PlaylistDialog
from gui.queue_view import QueueView
from gui.settings_view import SettingsView
from gui.sidebar import Sidebar
from tray import TrayIcon

try:
    from win11toast import toast
    HAS_TOAST = True
except ImportError:
    HAS_TOAST = False


class App:
    def __init__(self):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.root = ctk.CTk()
        self.root.geometry("1020x740")
        self.root.minsize(880, 620)
        self.root.title(APP_NAME)
        self.root.configure(fg_color=style.BG)

        icon_path = get_resource_path("myicon.ico")
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(default=icon_path)
            except Exception:
                pass

        self.root.protocol("WM_DELETE_WINDOW", self.hide_main_window)

        self.config = Config()
        self.history = History()
        self.event_queue = pyqueue.Queue()

        self.download_manager = DownloadManager(
            self.config,
            self.history,
            on_update=self._queue_event("job_update"),
            on_notify=self._on_download_notify,
        )

        self.clipboard_watcher = ClipboardWatcher(
            self._on_clipboard_url,
            enabled=bool(self.config.get("clipboard_enabled", True)),
        )
        self.tray = TrayIcon(self)

        self._build_main_layout()
        self._sync_status_chrome()
        self.root.after(100, self._poll_events)

    def _build_main_layout(self):
        self.sidebar = Sidebar(
            self.root,
            on_navigate=self._navigate,
            on_toggle_clipboard=self.toggle_clipboard,
            on_toggle_mode=self.toggle_mode,
        )
        self.sidebar.pack(side="left", fill="y")

        self.content_container = ctk.CTkFrame(self.root, fg_color="transparent")
        self.content_container.pack(side="right", fill="both", expand=True)

        self.views = {
            "Queue": QueueView(
                self.content_container,
                self.download_manager,
                on_submit_url=self.submit_manual_url,
                on_queue_changed=self._refresh_sidebar_badge,
            ),
            "History": HistoryView(
                self.content_container,
                self.history,
                self.download_manager,
                on_redownload=self._on_history_redownload,
            ),
            "Settings": SettingsView(
                self.content_container,
                self.config,
                on_save=self._on_settings_saved,
            ),
            "About": AboutView(self.content_container),
        }
        self.current_view = None
        self._navigate("Queue")

    def _navigate(self, destination):
        if destination == "Open Folder":
            self.open_download_folder()
            return
        if self.current_view:
            self.current_view.pack_forget()
        view = self.views.get(destination)
        if view:
            view.pack(fill="both", expand=True)
            self.current_view = view
            self.sidebar.set_active(destination)
            if destination == "Queue":
                view.refresh_queue()
            elif destination == "History":
                view._refresh()
            elif destination == "Settings":
                view.sync_from_config()

    def _refresh_sidebar_badge(self):
        self.sidebar.update_queue_badge(self.download_manager.active_count())

    def _on_history_redownload(self):
        self._refresh_sidebar_badge()
        self._navigate("Queue")

    def _sync_status_chrome(self):
        clip_on = bool(self.config.get("clipboard_enabled", True))
        self.clipboard_watcher.set_enabled(clip_on)
        self.sidebar.update_status(clip_on, self.config["mode"])
        self.tray.refresh_menu()

    def _queue_event(self, kind):
        def cb(payload):
            self.event_queue.put((kind, payload))
        return cb

    def _poll_events(self):
        try:
            while True:
                kind, payload = self.event_queue.get_nowait()
                self._handle_event(kind, payload)
        except pyqueue.Empty:
            pass
        self.root.after(120, self._poll_events)

    def _handle_event(self, kind, payload):
        try:
            if kind == "job_update":
                queue_view = self.views.get("Queue")
                if queue_view:
                    queue_view.update_job(payload)
                self._refresh_sidebar_badge()
                if self.current_view is self.views.get("History") and payload.status in (
                    "done",
                    "failed",
                    "cancelled",
                ):
                    self.views["History"]._refresh()
            elif kind == "clipboard_url":
                self._process_incoming_url(payload, skip_duplicates=True)
        except Exception as e:
            traceback.print_exc()
            print(f"[ERROR] Failed handling event {kind}: {e}")

    def _on_clipboard_url(self, url):
        self.event_queue.put(("clipboard_url", url))

    def submit_manual_url(self, raw_text: str) -> bool:
        """Handle URLs pasted directly into the Queue input box."""
        if not is_youtube_url(raw_text):
            return False
        url = normalize_url_input(raw_text)
        self._process_incoming_url(url, skip_duplicates=False)
        return True

    def _process_incoming_url(self, url: str, skip_duplicates: bool = True):
        kind = classify_youtube_url(url)
        if kind == "playlist":
            self._handle_playlist(url)
            return

        clean_url = strip_playlist_params(url)
        if skip_duplicates:
            if self.history.is_duplicate(clean_url) or self.history.is_duplicate(url):
                return
            if self.history.has_pending(clean_url) or self.history.has_pending(url):
                return

        if self.config["mode"] == "auto":
            self.download_manager.add_job(
                clean_url,
                title=clean_url,
                quality=self.config["default_quality"],
                fmt=self.config["default_format"],
            )
            self._refresh_sidebar_badge()
        else:
            playlist_url = extract_playlist_url(url) if kind == "video_in_playlist" else None
            self._show_ask_dialog(clean_url, playlist_url=playlist_url)

    def _show_ask_dialog(self, url, playlist_url=None):
        try:
            dlg = AskDialog(
                self.root,
                url,
                self.config,
                playlist_url=playlist_url,
                on_switch_playlist=self._handle_playlist,
            )

            def on_confirm(quality, fmt, folder, title, channel):
                self.download_manager.add_job(
                    url,
                    title=title or url,
                    quality=quality,
                    fmt=fmt,
                    folder=folder,
                    channel=channel,
                )
                self._refresh_sidebar_badge()

            dlg.on_confirm = on_confirm
            dlg.protocol("WM_DELETE_WINDOW", dlg._ignore)
            dlg.show()
        except Exception as e:
            traceback.print_exc()
            print(f"[ERROR] Failed to show ask dialog: {e}")

    def _handle_playlist(self, url):
        try:
            dlg = PlaylistDialog(self.root, self.config, entries=None)

            def on_confirm(selected_entries, quality, fmt, folder):
                for e in selected_entries:
                    video_id = e.get("id")
                    raw_url = e.get("url") or ""
                    if raw_url.startswith("http"):
                        video_url = strip_playlist_params(raw_url)
                    elif video_id:
                        video_url = f"https://www.youtube.com/watch?v={video_id}"
                    else:
                        continue
                    self.download_manager.add_job(
                        video_url,
                        title=e.get("title") or video_url,
                        quality=quality,
                        fmt=fmt,
                        folder=folder,
                        channel=e.get("channel") or e.get("uploader") or "",
                    )
                self._refresh_sidebar_badge()

            dlg.on_confirm = on_confirm
            dlg.show()
        except Exception as e:
            traceback.print_exc()
            print(f"[ERROR] Failed to open playlist dialog: {e}")
            return

        def fetch():
            try:
                data = get_playlist_info(url)
                entries = data.get("entries", [])
                pl_title = data.get("title", "Playlist")
                self.root.after(0, lambda: dlg.populate_entries(entries, pl_title))
            except Exception as err:
                msg = clean_error_message(str(err))
                self.root.after(0, lambda: dlg.show_error(msg))

        threading.Thread(target=fetch, daemon=True).start()

    def _on_download_notify(self, kind, title, extra):
        if not HAS_TOAST:
            return

        def _send_toast():
            try:
                if kind == "started":
                    toast(APP_NAME, f"Downloading: {title}")
                elif kind == "finished":
                    toast(APP_NAME, f"Completed: {title}")
                elif kind == "failed":
                    toast(APP_NAME, f"Failed: {title} — click Retry in Queue")
            except Exception as e:
                if "-2143420140" not in str(e):
                    print(f"[TOAST WARN] {e}")

        threading.Thread(target=_send_toast, daemon=True).start()

    def hide_main_window(self):
        self.root.withdraw()

    def show_main_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def show_queue_window(self):
        self.show_main_window()
        self._navigate("Queue")

    def show_history_window(self):
        self.show_main_window()
        self._navigate("History")

    def show_settings_window(self):
        self.show_main_window()
        self._navigate("Settings")

    def _on_settings_saved(self):
        self.download_manager.resize_workers()
        self._sync_status_chrome()

    def toggle_mode(self):
        self.config["mode"] = "auto" if self.config["mode"] == "ask" else "ask"
        self._sync_status_chrome()
        if self.current_view is self.views.get("Settings"):
            self.views["Settings"].sync_from_config()

    def toggle_clipboard(self):
        new_state = not bool(self.config.get("clipboard_enabled", True))
        self.config["clipboard_enabled"] = new_state
        self._sync_status_chrome()
        if self.current_view is self.views.get("Settings"):
            self.views["Settings"].sync_from_config()

    def open_download_folder(self):
        try:
            folder_path = self.config["download_folder"]
            os.makedirs(folder_path, exist_ok=True)
            if os.name == "nt":
                os.startfile(folder_path)
            else:
                subprocess.Popen(["xdg-open", folder_path])
        except Exception as e:
            traceback.print_exc()
            print(f"[ERROR] Failed to open download folder: {e}")

    def quit_app(self):
        self.clipboard_watcher.stop()
        self.download_manager.stop()
        self.tray.stop()
        try:
            self.history.close()
        except Exception:
            pass
        self.root.quit()
        self.root.destroy()

    def run(self):
        self.clipboard_watcher.start()
        self.tray.start()
        if self.config.get("start_minimized", False):
            self.root.withdraw()
        else:
            self.root.deiconify()
        self.root.mainloop()
