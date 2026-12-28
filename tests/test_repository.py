import tempfile, unittest
from datetime import date
from pathlib import Path
from app.db.database import Database
from app.repository import Repo, dot_colour

class RepoTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Database(Path(self.tmp.name) / "t.db")
        self.r = Repo(self.db)

    def tearDown(self):
        self.db.close()
        self.tmp.cleanup()

    def test_study_flow(self):
        r = self.r
        s = r.save("subjects", {"name": "Maths"})
        a = r.save("lessons", {"subject_id": s, "name": "A", "marks": 40, "status": "covered"})
        b = r.save("lessons", {"subject_id": s, "name": "B"})
        data = dict(subject_id=s, date="2026-12-01", start_time="09:00", minutes=60)
        one = r.save_study(data, [a, b])
        r.save_study(data, [a])
        st = r.subject_stats(s)
        self.assertEqual((st["minutes"], st["sessions"], st["covered"], st["marks"]), (120, 2, 1, 40))
        r.save_study({**data, "minutes": 30}, [b], one)
        self.assertEqual(len(r.sessions(s, a)), 1)
        r.delete("lessons", a)
        self.assertIsNone(r.subject_stats(s)["marks"])
        r.delete("subjects", s)
        self.assertEqual(r.rows("SELECT * FROM study_sessions"), [])

    def test_gym_is_atomic(self):
        with self.assertRaises(Exception):
            self.r.save_gym(dict(date="2026-12-01", start_time="09:00", minutes=30), [{"exercise_id": 99}])
        self.assertEqual(self.r.rows("SELECT * FROM gym_sessions"), [])

    def test_dot(self):
        today = date(2026, 12, 28)
        got = [dot_colour(d, today) for d in (None, "2026-11-30", "2026-11-29", "2026-10-13", "2026-10-12")]
        self.assertEqual(got, ["#7F8EA8", "#3DDC97", "#FFC857", "#FFC857", "#FF5D6C"])
