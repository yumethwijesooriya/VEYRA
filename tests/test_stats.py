import tempfile, unittest
from datetime import date, datetime
from pathlib import Path
from app.db.database import Database
from app.repository import Repo
from app.stats import export_csv, reminder_due, series

class StatsTest(unittest.TestCase):
    def test_ranges_and_bins(self):
        rows = [("2026-12-28", 10), ("2026-12-22", 20), ("2026-12-21", 40), ("2025-01-01", 5)]
        today = date(2026, 12, 28)
        for period, total in (("Last Week", 30), ("Last Month", 70), ("Last Year", 70), ("Whole Time", 75)):
            bins, _ = series(rows, period, today)
            self.assertEqual(sum(v for _, v in bins), total, period)
        self.assertEqual(series([], "Whole Time", today)[1], [])

    def test_reminder_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "t.db")
            r = Repo(db)
            r.save("reminder_config", {"weekday": 0})  # Monday
            at = lambda h: datetime(2026, 12, 28, h)
            self.assertEqual([reminder_due(r, at(h)) for h in (8, 10, 22)], [False, True, False])
            r.save_gym(dict(date="2026-12-28", start_time="07:00", minutes=30), [])
            self.assertFalse(reminder_due(r, at(10)))
            r.save("sports", {"name": "=bad"})
            self.assertGreater(export_csv(r, tmp), 5)
            self.assertIn("'=bad", (Path(tmp) / "sports.csv").read_text(encoding="utf-8-sig"))
            db.close()
