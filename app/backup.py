import os, sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

SCHEMA = Path(__file__).parent / "db" / "schema.sql"

def filename(prefix="tracker-backup"):
    return f"{prefix}-{datetime.now():%Y%m%d-%H%M%S-%f}.db"

def shape(conn):
    names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    return {n: {r[1] for r in conn.execute(f'PRAGMA table_info("{n}")')} for n in names}

def create(db, target):
    target = Path(target)
    if target.resolve() == db.path.resolve():
        raise ValueError("Choose a different file from the live database.")
    part = target.with_name(target.name + ".part")
    part.unlink(missing_ok=True)
    try:
        with closing(sqlite3.connect(part)) as out:
            db.conn.backup(out)
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)

def open_valid(path):
    """Return an in-memory copy of a backup, or raise ValueError."""
    mem = sqlite3.connect(":memory:")
    try:
        with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as src:
            src.backup(mem)
        with closing(sqlite3.connect(":memory:")) as ref:
            ref.executescript(SCHEMA.read_text())
            ok = (shape(mem) == shape(ref)
                  and not mem.execute("SELECT 1 FROM sqlite_master WHERE type IN('trigger','view')").fetchone()
                  and mem.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                  and not mem.execute("PRAGMA foreign_key_check").fetchone())
        if not ok:
            raise ValueError("This file is not a valid tracker backup.")
        return mem
    except (sqlite3.Error, OSError) as e:
        mem.close()
        raise ValueError("This file is damaged or is not a database.") from e
    except ValueError:
        mem.close()
        raise

def restore(db, path):
    """Replace current data; returns the automatic safety backup's path."""
    with closing(open_valid(path)) as source:
        folder = db.path.parent / "backups"
        folder.mkdir(exist_ok=True)
        safety = folder / filename("before-restore")
        create(db, safety)
        source.backup(db.conn)
    db.conn.execute("PRAGMA foreign_keys=ON")
    return safety
