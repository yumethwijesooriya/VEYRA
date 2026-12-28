import sqlite3
from pathlib import Path
from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPainter, QPen, QImageReader, QPixmap
from PySide6.QtWidgets import *
from .. import backup, system
from ..repository import OLD_WALLPAPERS
from .extras import THEMES, set_theme
from ..stats import PERIODS, export_csv
from .motion import crossfade, toast
from .widgets import WALLPAPERS, Glass, color, label

class SettingsPage(QScrollArea):
    def __init__(self, db, repo, backdrop, restored):
        super().__init__()
        self.db, self.repo, self.backdrop, self.restored = db, repo, backdrop, restored
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.viewport().setAutoFillBackground(False)
        self.verticalScrollBar().valueChanged.connect(lambda *_: self.widget().update())
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(24, 22, 24, 24)
        col.setSpacing(14)
        col.addWidget(label("Settings", "title"))
        card = Glass()
        card.body.addWidget(label("Backup and Restore", "cardTitle"))
        row = QHBoxLayout()
        for text, slot in (("Create Backup", self.create), ("Restore Backup", self.restore)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch()
        card.body.addLayout(row)
        col.addWidget(card)
        card = Glass()
        card.body.addWidget(label("Wallpaper", "cardTitle"))
        grid = QGridLayout()
        self.group = QButtonGroup(self)
        files = [None, *sorted(WALLPAPERS.glob("*.jpg"))]
        for i, f in enumerate(files):
            b = QToolButton(checkable=True, text="Default" if f is None else f"Wallpaper {i}")
            b.setObjectName("thumb")
            b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            b.setIconSize(QSize(128, 72))
            b.setProperty("file", f.name if f else "")
            b.setIcon(self.thumb(f))
            b.clicked.connect(lambda *_, n=b.property("file"): self.choose(n))
            self.group.addButton(b)
            grid.addWidget(b, i // 4, i % 4)
        card.body.addLayout(grid)
        col.addWidget(card)
        col.addStretch()
        self.setWidget(inner)
        inner.setAutoFillBackground(False)
        self.load_preferences = add_preferences(self)
        col.insertWidget(col.count() - 1, attribution())
        self.apply_saved()

    def thumb(self, path):
        if path is None:
            pix = QPixmap(128, 72)
            pix.fill(color("#14315F"))
            return QIcon(pix)
        reader = QImageReader(str(path))
        reader.setScaledSize(reader.size().scaled(128, 72, Qt.KeepAspectRatioByExpanding))
        image = reader.read()
        return QIcon(QPixmap.fromImage(image.copy((image.width() - 128) // 2, (image.height() - 72) // 2, 128, 72)))

    def apply_saved(self):
        row = self.repo.one("SELECT value FROM user_settings WHERE key='wallpaper'")
        name = OLD_WALLPAPERS.get(row[0], row[0]) if row else ""
        for b in self.group.buttons():
            b.setChecked(b.property("file") == name)
        self.backdrop.set_wallpaper(name)

    def choose(self, name):
        with self.db.transaction() as c:
            c.execute("INSERT OR REPLACE INTO user_settings VALUES('wallpaper',?)", (name,))
        crossfade(self, self.apply_saved)

    def create(self):
        path, _ = QFileDialog.getSaveFileName(self, "Create Backup", str(Path.home() / backup.filename()), "Database (*.db)")
        if not path:
            return
        try:
            backup.create(self.db, path)
        except (sqlite3.Error, OSError, ValueError) as e:
            QMessageBox.warning(self, "Backup failed", str(e))
        else:
            toast(self, f"Backup saved to {path}")

    def restore(self):
        path, _ = QFileDialog.getOpenFileName(self, "Restore Backup", str(Path.home()), "Database (*.db)")
        if not path or QMessageBox.question(self, "Restore Backup",
                "Your current data will be replaced. A safety backup is made first. Continue?") != QMessageBox.Yes:
            return
        try:
            safety = backup.restore(self.db, path)
        except (sqlite3.Error, OSError, ValueError) as e:
            QMessageBox.warning(self, "Restore failed", str(e))
            return
        self.apply_saved()
        self.load_preferences()
        set_theme(self.repo.get("theme", "Blue"))
        self.backdrop.resizeEvent(None)
        self.restored()
        QMessageBox.information(self, "Restored", f"Previous data was saved to {safety}")

def add_preferences(page):
    """Reminder days, startup, default graph range and CSV export."""
    repo, col = page.repo, page.widget().layout()
    card = Glass()
    card.body.addWidget(label("Gym reminders and preferences", "cardTitle"))
    days = QHBoxLayout()
    boxes = []
    def toggle(day, on):
        with repo.db.transaction() as c:
            c.execute("INSERT OR IGNORE INTO reminder_config(weekday) VALUES(?)" if on
                      else "DELETE FROM reminder_config WHERE weekday=?", (day,))
    for i, name in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
        box = QCheckBox(name)
        box.toggled.connect(lambda on, d=i: toggle(d, on))
        boxes.append(box)
        days.addWidget(box)
    card.body.addLayout(days)
    period = QComboBox()
    period.addItems(PERIODS)
    def save_period(text):
        with repo.db.transaction() as c:
            c.execute("INSERT OR REPLACE INTO user_settings VALUES('period',?)", (text,))
    period.textActivated.connect(save_period)
    card.body.addWidget(label("Default graph range", "muted"))
    card.body.addWidget(period)
    startup = QCheckBox("Start with Windows (needed for reminders when the PC turns on)")
    startup.setVisible(system.WINDOWS)
    startup.setChecked(system.startup_enabled())
    def set_startup(on):
        if on and QMessageBox.question(page, "Start with Windows", "Allow this app to start when you sign in?") != QMessageBox.Yes:
            startup.setChecked(False)
            return
        try:
            system.set_startup(on)
        except OSError as e:
            QMessageBox.warning(page, "Could not change startup", str(e))
    startup.clicked.connect(set_startup)
    card.body.addWidget(startup)
    def export():
        folder = QFileDialog.getExistingDirectory(page, "Export CSV files to")
        if not folder:
            return
        try:
            count = export_csv(repo, folder)
        except OSError as e:
            QMessageBox.warning(page, "Export failed", str(e))
        else:
            toast(page, f"Exported {count} CSV files.")
    b = QPushButton("Export CSV")
    b.clicked.connect(export)
    card.body.addWidget(b)
    themes = QComboBox()
    themes.addItems(THEMES)
    themes.setCurrentText(repo.get("theme", "Blue"))
    def pick_theme(name):
        repo.put("theme", name)
        def change():
            set_theme(name)
            page.backdrop.resizeEvent(None)
            page.backdrop.update()
        crossfade(page, change)
    themes.textActivated.connect(pick_theme)
    card.body.addWidget(label("Theme", "muted"))
    card.body.addWidget(themes)
    name, age = QLineEdit(maxLength=40), QSpinBox(maximum=120)
    def save_profile():
        if not name.text().strip() or not age.value():
            QMessageBox.warning(page, "Profile", "Enter your name and age.")
            return
        repo.put("name", name.text().strip())
        repo.put("age", str(age.value()))
        toast(page, "Profile saved")
    card.body.addWidget(label("Name and age", "muted"))
    card.body.addWidget(name)
    card.body.addWidget(age)
    save = QPushButton("Save profile")
    save.clicked.connect(save_profile)
    card.body.addWidget(save)
    def reset():
        if QMessageBox.question(page, "Setup", "Run setup again? Your records are kept.") != QMessageBox.Yes:
            return
        repo.put("onboarded", "0")
        QMessageBox.information(page, "Setup", "Setup will run the next time VEYRA opens.")
    again = QPushButton("Run setup again")
    again.clicked.connect(reset)
    card.body.addWidget(again)
    card.body.addWidget(label("About VEYRA 1.0: Track your time. Shape your day.", "muted"))
    col.insertWidget(col.count() - 1, card)
    def load():
        name.setText(repo.get("name", ""))
        age.setValue(int(repo.get("age", 0)))
        themes.setCurrentText(repo.get("theme", "Blue"))
        chosen = {r[0] for r in repo.rows("SELECT weekday FROM reminder_config")}
        for i, box in enumerate(boxes):
            box.blockSignals(True)
            box.setChecked(i in chosen)
            box.blockSignals(False)
        row = repo.one("SELECT value FROM user_settings WHERE key='period'")
        period.setCurrentText(row[0] if row else "Last Month")
    load()
    return load

PROFILE_URL = "https://github.com/yumethwijesooriya"

class CodeMark(QWidget):
    """Small code-branch glyph, painted so it follows the theme."""
    def __init__(self):
        super().__init__()
        self.setFixedSize(18, 18)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(color("#8FA6C8"), 1.5))
        p.drawLine(5, 6, 5, 12)
        p.drawLine(13, 7, 5, 12)
        for x, y in ((5, 4), (5, 14), (13, 5)):
            p.drawEllipse(x - 2, y - 2, 4, 4)

def attribution():
    footer = QWidget()
    col = QVBoxLayout(footer)
    col.setContentsMargins(0, 12, 0, 0)
    divider = QFrame(objectName="divider")
    divider.setFixedHeight(1)
    col.addWidget(divider)
    col.addWidget(label("Developed by Yumeth Wijesooriya", "muted"), 0, Qt.AlignHCenter)
    def link(text):
        b = QPushButton(text, objectName="link")
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(PROFILE_URL)
        b.clicked.connect(lambda *_: QDesktopServices.openUrl(QUrl(PROFILE_URL)))
        return b
    row = QHBoxLayout()
    row.addStretch()
    row.addWidget(CodeMark())
    row.addWidget(label("GitHub:", "muted"))
    row.addWidget(link("@yumethwijesooriya"))
    row.addStretch()
    col.addLayout(row)
    col.addWidget(link(PROFILE_URL), 0, Qt.AlignHCenter)
    return footer
