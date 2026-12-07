import re
import threading
import time
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

import pyperclip

YOUTUBE_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "youtu.be",
    "www.youtu.be",
}

YOUTUBE_URL_RE = re.compile(
    r"^https?://(www\.|m\.)?(youtube\.com/(watch\S+|shorts/\S+|playlist\S+|live/\S+)|"
    r"music\.youtube\.com/(watch\S+|playlist\S+)|"
    r"youtu\.be/[A-Za-z0-9_-]{6,}\S*)$",
    re.IGNORECASE,
)


def normalize_url_input(text: str) -> str:
    """Trim whitespace and prepend https:// if a bare youtube domain was pasted."""
    if not text:
        return ""
    cleaned = text.strip()
    if re.match(r"^(www\.|m\.|music\.)?(youtube\.com|youtu\.be)/", cleaned, re.IGNORECASE):
        cleaned = "https://" + cleaned
    return cleaned


def is_youtube_url(text: str) -> bool:
    cleaned = normalize_url_input(text)
    if not cleaned or " " in cleaned or "\n" in cleaned:
        return False
    return bool(YOUTUBE_URL_RE.match(cleaned))


def classify_youtube_url(url: str) -> str:
    """Classify a YouTube URL into:
    - 'playlist': dedicated /playlist?list=... URL
    - 'video_in_playlist': video URL that also carries a non-Mix list=... parameter
    - 'video': single video / short / live / radio-mix track
    """
    cleaned = normalize_url_input(url)
    parsed = urlparse(cleaned)
    qs = parse_qs(parsed.query)
    list_id = (qs.get("list") or [""])[0]
    path = parsed.path.lower().rstrip("/")

    if path == "/playlist" and list_id:
        return "playlist"

    if list_id:
        # YouTube Radio / Auto-Mixes (RD..., UL...) are infinite/dynamic mixes attached
        # to a single track — treat them as single videos by default so yt-dlp doesn't hang.
        if list_id.upper().startswith(("RD", "UL")):
            return "video"
        return "video_in_playlist"

    return "video"


def is_playlist_url(url: str) -> bool:
    return classify_youtube_url(url) == "playlist"


def strip_playlist_params(url: str) -> str:
    """Return a clean single-video URL without playlist/radio/tracking query params."""
    cleaned = normalize_url_input(url)
    parsed = urlparse(cleaned)
    if not parsed.query:
        return cleaned
    qs = parse_qs(parsed.query, keep_blank_values=False)
    for drop_key in ("list", "index", "start_radio", "pp", "si", "feature"):
        qs.pop(drop_key, None)
    new_query = urlencode(qs, doseq=True)
    return urlunparse(parsed._replace(query=new_query))


def extract_playlist_url(url: str) -> str:
    """Extract a canonical https://www.youtube.com/playlist?list=... URL."""
    cleaned = normalize_url_input(url)
    parsed = urlparse(cleaned)
    qs = parse_qs(parsed.query)
    list_id = (qs.get("list") or [""])[0]
    if not list_id:
        return cleaned
    host = "music.youtube.com" if "music.youtube.com" in parsed.netloc.lower() else "www.youtube.com"
    return f"https://{host}/playlist?list={list_id}"


class ClipboardWatcher:
    """Polls the clipboard on a background thread and fires a callback whenever
    a new YouTube or YouTube Music URL appears."""

    def __init__(self, on_youtube_url, enabled=True, poll_interval=0.4):
        self.on_youtube_url = on_youtube_url
        self.enabled = enabled
        self.poll_interval = poll_interval
        self._last_value = None
        self._stop_event = threading.Event()
        self._thread = None
        self._recent_urls = {}  # url -> timestamp
        self._recent_urls_lock = threading.Lock()
        self._url_cooldown = 2.5

    def start(self):
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop_event.set()

    def set_enabled(self, enabled: bool):
        self.enabled = bool(enabled)

    def _read_clipboard(self):
        try:
            return pyperclip.paste()
        except Exception:
            return None

    def _is_recent_url(self, url: str) -> bool:
        with self._recent_urls_lock:
            now = time.time()
            self._recent_urls = {
                u: t for u, t in self._recent_urls.items() if now - t < self._url_cooldown
            }
            if url in self._recent_urls:
                return True
            self._recent_urls[url] = now
            return False

    def _loop(self):
        # Prime initial clipboard content so launching the app doesn't immediately trigger
        initial = self._read_clipboard()
        self._last_value = initial.strip() if isinstance(initial, str) else None

        while not self._stop_event.is_set():
            time.sleep(self.poll_interval)
            raw = self._read_clipboard()
            current = raw.strip() if isinstance(raw, str) else None
            if not current or current == self._last_value:
                continue

            # Always advance _last_value so re-enabling the watcher won't trigger on old clipboard text
            self._last_value = current
            if not self.enabled:
                continue

            if is_youtube_url(current):
                normalized = normalize_url_input(current)
                if not self._is_recent_url(normalized):
                    try:
                        self.on_youtube_url(normalized)
                    except Exception:
                        pass
