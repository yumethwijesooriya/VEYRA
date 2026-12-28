import os, sqlite3
from contextlib import contextmanager
from pathlib import Path

def default_path():
    base = Path(os.getenv("APPDATA") or Path.home() / ".local/share")
    return base / "ActivityTracker" / "tracker.db"

class Database:
    def __init__(self, path=None):
        path = Path(path or default_path())
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.executescript((Path(__file__).parent / "schema.sql").read_text())

    @contextmanager
    def transaction(self):
        with self.conn:
            yield self.conn

    def close(self):
        self.conn.close()
