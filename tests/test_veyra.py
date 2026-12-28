import tempfile, unittest
from pathlib import Path
from app.db.database import Database
from app.repository import OLD_WALLPAPERS, Repo
from app.weather import advice

class VeyraTest(unittest.TestCase):
    def test_profile_persists_and_keeps_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "t.db")
            Repo(db).save("subjects", {"name": "Maths"})
            Repo(db).put("name", "Sam")
            db.close()
            db = Database(Path(tmp) / "t.db")
            self.assertEqual(Repo(db).get("name"), "Sam")
            self.assertEqual(len(Repo(db).rows("SELECT * FROM subjects")), 1)
            db.close()

    def test_wallpapers_renamed(self):
        folder = Path(__file__).parent.parent / "app/assets/wallpapers"
        self.assertEqual(sorted(p.name for p in folder.glob("*.jpg")), sorted(OLD_WALLPAPERS.values()))

    def test_rain_advice(self):
        data = {"current": {"apparent_temperature": 25, "weather_code": 61, "precipitation": 2, "wind_speed_10m": 5},
                "hourly": {"precipitation_probability": [80]}}
        self.assertIn("Rain expected", advice(data))
