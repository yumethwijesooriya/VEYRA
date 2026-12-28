"""Opens every screen in every theme against a temporary database (VEYRA --selftest)."""
import sys, tempfile, traceback
from pathlib import Path

def run():
    errors = []
    sys.excepthook = lambda *e: errors.append("".join(traceback.format_exception(*e)))
    try:
        from PySide6.QtWidgets import QApplication
        from .db.database import Database
        from .repository import Repo
        from .ui.extras import THEMES, Onboarding, set_theme
        from .ui.main_window import MainWindow
        app = QApplication(sys.argv)
        with tempfile.TemporaryDirectory() as tmp:
            db = Database(Path(tmp) / "test.db")
            repo = Repo(db)
            setup = Onboarding(repo)
            setup.show()
            app.processEvents()
            setup.welcome.button.click()
            setup.name.setText("Test")
            setup.age.setValue(20)
            for _ in range(4):
                app.processEvents()
                setup.forward()
            assert repo.get("onboarded") == "1", "setup did not finish"
            subject = repo.save("subjects", {"name": "Test"})
            repo.save("lessons", {"subject_id": subject, "name": "Lesson"})
            repo.save_study(dict(subject_id=subject, date="2026-01-01", start_time="09:00", minutes=30), [])
            window = MainWindow(db)
            window.show()
            for theme in THEMES:
                set_theme(theme)
                for index in (1, 2, 3, 0):
                    window.group.button(index).click()
                    app.processEvents()
                    window.grab()
            window.studies.go(subject)
            window.physical.go("sports")
            app.processEvents()
            window.grab()
            window.close()
            db.close()
    except Exception:
        errors.append(traceback.format_exc())
    Path("selftest.log").write_text("\n".join(errors) or "OK", encoding="utf-8")
    return 1 if errors else 0
