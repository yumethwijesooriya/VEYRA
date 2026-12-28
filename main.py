import sys
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon
from app.repository import Repo
from app.stats import reminder_due
from app.db.database import Database
from app.ui.motion import PopupFader
from app.ui.main_window import MainWindow
from app.ui.extras import LOGO, Onboarding, set_theme

def main():
    if sys.platform == "win32":
        import ctypes  # must run before any window so the taskbar uses our icon
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("YumethWijesooriya.VEYRA")
    if "--selftest" in sys.argv:
        from app.selftest import run
        return run()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("VEYRA")
    app.setApplicationVersion("1.0.0")
    app.setWindowIcon(QIcon(str(LOGO.with_suffix(".ico"))))
    set_theme("Blue")
    fader = PopupFader(app)
    app.installEventFilter(fader)
    try:
        db = Database()
    except Exception as e:
        QMessageBox.critical(None, "Database could not be opened", str(e))
        return 1
    repo = Repo(db)
    set_theme(repo.get("theme", "Blue"))
    if repo.get("onboarded") != "1":
        if not Onboarding(repo).exec():
            db.close()
            return 0
        set_theme(repo.get("theme", "Blue"))
    win = MainWindow(db)
    win.show()
    if reminder_due(repo):
        tray = QSystemTrayIcon(app.windowIcon(), app)
        tray.show()
        tray.showMessage("Gym day", "You have no gym session recorded today.")
        with db.transaction() as c:
            c.execute("UPDATE reminder_config SET last_notified=date('now','localtime')")
    code = app.exec()
    db.close()
    return code

if __name__ == "__main__":
    sys.exit(main())
