import sqlite3, tempfile, unittest
from pathlib import Path
from app.db.database import Database

class SchemaTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "t.db"
        self.db = Database(self.path)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def add(self):
        with self.db.transaction() as c:
            c.execute("INSERT INTO subjects(id,name) VALUES(1,'Maths')")
            c.execute("INSERT INTO lessons(id,subject_id,name) VALUES(1,1,'Sets')")
            c.execute("INSERT INTO study_sessions(id,subject_id,date,start_time,minutes) VALUES(1,1,'2026-12-01','09:00',60)")
            c.execute("INSERT INTO study_session_lessons VALUES(1,1)")

    def count(self, t):
        return self.db.conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]

    def test_persists_and_cascades(self):
        self.add()
        self.db.close()
        self.db = Database(self.path)
        self.assertEqual(self.count("lessons"), 1)
        with self.db.transaction() as c:
            c.execute("DELETE FROM subjects")
        for t in ("lessons", "study_sessions", "study_session_lessons"):
            self.assertEqual(self.count(t), 0)

    def test_rejects_bad_input(self):
        self.add()
        for date, mins in (("2026-02-30", 10), ("2026-12-01", 0)):
            with self.assertRaises(sqlite3.IntegrityError):
                with self.db.transaction() as c:
                    c.execute("INSERT INTO study_sessions(subject_id,date,start_time,minutes) VALUES(1,?,'09:00',?)", (date, mins))

if __name__ == "__main__":
    unittest.main()
