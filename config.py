import json
import os
import sys
from pathlib import Path

try:
    import winreg
except ImportError:
    winreg = None

APP_NAME = "SnatchYT"
GITHUB_URL = "https://github.com/AHMED-itsme"
APP_VERSION = "2.0.0"

_RUN_REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def get_resource_path(relative_path: str) -> str:
    """Resolve bundled asset paths for both source runs and PyInstaller --onefile builds."""
    base_dir = getattr(sys, "_MEIPASS", os.path.abspath(os.path.dirname(__file__)))
    return os.path.join(base_dir, relative_path)


def get_appdata_dir() -> Path:
    appdata = os.environ.get("APPDATA", str(Path.home()))
    d = Path(appdata) / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


CONFIG_PATH = get_appdata_dir() / "config.json"

DEFAULTS = {
    "mode": "ask",                 # "ask" or "auto"
    "clipboard_enabled": True,     # Watch clipboard in background
    "default_quality": "1080p",    # best / 4K / 1080p / 720p / 480p / audio
    "default_format": "mp4",       # mp4 or mp3
    "download_folder": str(Path.home() / "Downloads" / APP_NAME),
    "max_concurrent": 2,
    "start_with_windows": False,
    "start_minimized": False,      # Start hidden in system tray
    "categorize_by_channel": True,
    "embed_thumbnail": True,
    "ffmpeg_path": "",             # empty = auto-detect from PATH / common locations
}


def set_windows_startup(enabled: bool) -> bool:
    """Register or remove SnatchYT from Windows current-user startup registry."""
    if os.name != "nt" or winreg is None:
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, _RUN_REG_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    exe = sys.executable
                    pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
                    runner = pythonw if os.path.isfile(pythonw) else exe
                    main_script = os.path.abspath(
                        os.path.join(os.path.dirname(__file__), "main.py")
                    )
                    cmd = f'"{runner}" "{main_script}"'
                winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, APP_NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError as e:
        print(f"[WARN] Could not update Windows startup registry: {e}")
        return False


class Config:
    """JSON-backed settings store. Every write is persisted immediately."""

    def __init__(self):
        self._data = DEFAULTS.copy()
        self.load()

    def load(self):
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                # Keep only recognized keys or harmless user keys while applying defaults
                for k, v in saved.items():
                    if k in DEFAULTS:
                        self._data[k] = v
            except Exception:
                pass
        try:
            os.makedirs(self._data["download_folder"], exist_ok=True)
        except OSError:
            self._data["download_folder"] = DEFAULTS["download_folder"]
            os.makedirs(self._data["download_folder"], exist_ok=True)

    def save(self):
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2)

    def update_many(self, updates: dict):
        self._data.update(updates)
        if "download_folder" in updates and updates["download_folder"]:
            os.makedirs(updates["download_folder"], exist_ok=True)
        self.save()

    def __getitem__(self, key):
        return self._data[key]

    def __setitem__(self, key, value):
        self._data[key] = value
        self.save()

    def get(self, key, default=None):
        return self._data.get(key, default)

    def as_dict(self):
        return dict(self._data)
