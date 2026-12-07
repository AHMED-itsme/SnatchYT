import sqlite3
import threading
from datetime import datetime
from config import get_appdata_dir

DB_PATH = get_appdata_dir() / "history.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT NOT NULL,
    title TEXT,
    channel TEXT,
    date_added TEXT,
    file_path TEXT,
    status TEXT,
    quality TEXT,
    format TEXT
);
"""


class History:
    """Thread-safe SQLite store for download history."""

    def __init__(self, db_path=None):
        self._lock = threading.Lock()
        target_path = str(db_path or DB_PATH)
        self.conn = sqlite3.connect(target_path, check_same_thread=False)
        with self._lock:
            self.conn.execute(SCHEMA)
            # Any jobs left 'queued' or 'downloading' from a previous session are no longer active
            self.conn.execute(
                "UPDATE history SET status = 'cancelled' WHERE status IN ('queued', 'downloading')"
            )
            self.conn.commit()

    def is_duplicate(self, url: str) -> bool:
        """A URL counts as a duplicate only once it has finished downloading."""
        with self._lock:
            cur = self.conn.execute(
                "SELECT id FROM history WHERE url = ? AND status = 'done'", (url,)
            )
            return cur.fetchone() is not None

    def has_pending(self, url: str) -> bool:
        """Return True only if the URL is currently queued or actively downloading."""
        with self._lock:
            cur = self.conn.execute(
                "SELECT id FROM history WHERE url = ? AND status IN ('queued', 'downloading')",
                (url,),
            )
            return cur.fetchone() is not None

    def add(self, url, title="", channel="", status="queued", quality="", fmt=""):
        with self._lock:
            cur = self.conn.execute(
                "INSERT INTO history (url, title, channel, date_added, file_path, status, quality, format) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (url, title, channel, datetime.now().isoformat(), "", status, quality, fmt),
            )
            self.conn.commit()
            return cur.lastrowid

    def update_status(self, row_id, status, file_path=None, title=None, channel=None):
        if row_id is None:
            return
        fields = ["status = ?"]
        params = [status]
        if file_path is not None:
            fields.append("file_path = ?")
            params.append(file_path)
        if title is not None:
            fields.append("title = ?")
            params.append(title)
        if channel is not None:
            fields.append("channel = ?")
            params.append(channel)
        params.append(row_id)

        with self._lock:
            self.conn.execute(
                f"UPDATE history SET {', '.join(fields)} WHERE id = ?",
                tuple(params),
            )
            self.conn.commit()

    def all(self, limit=500):
        with self._lock:
            cur = self.conn.execute(
                "SELECT id, url, title, channel, date_added, file_path, status, quality, format "
                "FROM history ORDER BY id DESC LIMIT ?",
                (limit,),
            )
            return cur.fetchall()

    def delete_by_id(self, row_id):
        with self._lock:
            self.conn.execute("DELETE FROM history WHERE id = ?", (row_id,))
            self.conn.commit()

    def delete_by_url(self, url):
        with self._lock:
            self.conn.execute("DELETE FROM history WHERE url = ?", (url,))
            self.conn.commit()

    def clear_all(self):
        with self._lock:
            self.conn.execute("DELETE FROM history")
            self.conn.commit()

    def close(self):
        with self._lock:
            self.conn.close()
