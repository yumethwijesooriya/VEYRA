import tempfile, unittest
from pathlib import Path
from app import backup
from app.db.database import Database
from app.repository import Repo

class BackupTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.db = Database(self.dir / "live.db")
        self.r = Repo(self.db)
        self.sid = self.r.save("subjects", {"name": "Maths"})

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def names(self):
        return [r["name"] for r in self.r.rows("SELECT name FROM subjects")]

    def test_roundtrip_and_safety_copy(self):
        backup.create(self.db, self.dir / "b.db")
        self.r.save("subjects", {"name": "Art"})
        safety = backup.restore(self.db, self.dir / "b.db")
        self.assertEqual(self.names(), ["Maths"])
        backup.restore(self.db, safety)
        self.assertEqual(sorted(self.names()), ["Art", "Maths"])

    def test_bad_files_leave_data_alone(self):
        (self.dir / "junk.db").write_text("not a database" * 100)
        (self.dir / "empty.db").touch()
        for name in ("junk.db", "empty.db", "missing.db"):
            with self.assertRaises(ValueError):
                backup.restore(self.db, self.dir / name)
        self.assertEqual(self.names(), ["Maths"])

    def test_backdated_records_sort_newest_first(self):
        for day, time in (("2026-12-10", "09:00"), ("2026-12-20", "08:00"), ("2026-12-01", "23:00"), ("2026-12-20", "18:00")):
            self.r.save_study(dict(subject_id=self.sid, date=day, start_time=time, minutes=5), [])
        got = [(s["date"][-2:], s["start_time"]) for s in self.r.sessions(self.sid)]
        self.assertEqual(got, [("20", "18:00"), ("20", "08:00"), ("10", "09:00"), ("01", "23:00")])
