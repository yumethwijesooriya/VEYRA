import json
from datetime import datetime
from pathlib import Path
from PySide6.QtCore import QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest
from PySide6.QtWidgets import *
from ..repository import OLD_WALLPAPERS
from ..weather import FORECAST, SEARCH, advice, describe
from .theme import THEMES, stylesheet
from . import theme
from .motion import crossfade
from .welcome import WelcomePage
from .widgets import WALLPAPERS, Glass, label

LOGO = Path(__file__).parent.parent / "assets" / "logo.png"

def set_theme(name):
    theme.current = name if name in THEMES else "Blue"
    QApplication.instance().setStyleSheet(stylesheet())

class TitleBar(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        row = QHBoxLayout(self)
        row.setContentsMargins(10, 2, 4, 2)
        icon = QLabel()
        icon.setPixmap(QPixmap(str(LOGO)).scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        row.addWidget(icon)
        row.addWidget(label("VEYRA", "cardTitle"), 1)
        for text, name, slot in (("–", "win", win.showMinimized), ("□", "win", self.toggle), ("✕", "close", win.close)):
            b = QPushButton(text, objectName=name)
            b.clicked.connect(lambda *_, s=slot: s())
            row.addWidget(b)

    def toggle(self):
        self.win.showNormal() if self.win.isMaximized() else self.win.showMaximized()

    def mousePressEvent(self, e):
        e.accept()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton:
            self.win.windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, e):
        self.toggle()

def greeting(repo, col):
    hour = datetime.now().hour
    part = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
    col.addWidget(label(f"Good {part}, {repo.get('name', 'there')}!", "title"))
    clock = label("", "muted")
    def tick():
        clock.setText(datetime.now().strftime("%A %d %B, %H:%M:%S  |  Track your time. Shape your day."))
    timer = QTimer(clock)
    timer.timeout.connect(tick)
    timer.start(1000)
    tick()
    col.addWidget(clock)

class WeatherCard(Glass):
    def __init__(self, repo):
        super().__init__()
        self.repo, self.net = repo, QNetworkAccessManager(self)
        top = QHBoxLayout()
        self.title, self.status = label("Weather", "cardTitle"), label("", "muted")
        top.addWidget(self.title, 1)
        for text, slot in (("Set location", self.locate), ("Refresh", self.fetch)):
            b = QPushButton(text)
            b.clicked.connect(lambda *_, s=slot: s())
            top.addWidget(b)
        self.body.addLayout(top)
        self.now, self.tips = label("Choose a location to see the forecast."), label("", "muted")
        self.body.addWidget(self.now)
        hours = QGridLayout()
        self.hours = [label("", "muted") for _ in range(24)]
        for i, w in enumerate(self.hours):
            w.setAlignment(Qt.AlignCenter)
            hours.addWidget(w, i // 12, i % 12)
        self.body.addLayout(hours)
        for w in (self.tips, self.status, label('<a href="https://open-meteo.com/">Weather data by Open-Meteo.com</a>', "muted")):
            self.body.addWidget(w)
        w.setOpenExternalLinks(True)
        timer = QTimer(self)
        timer.timeout.connect(self.fetch)
        timer.start(30 * 60 * 1000)
        cache = self.show_cache()
        if not cache or datetime.now().timestamp() - cache["at"] > 1800:
            self.fetch()

    def place(self):
        return json.loads(self.repo.get("location", "null"))

    def get(self, url, done):
        request = QNetworkRequest(QUrl(url))
        request.setTransferTimeout(10000)
        reply = self.net.get(request)
        def finished():
            try:
                if reply.error() != QNetworkReply.NetworkError.NoError:
                    raise ValueError
                done(json.loads(bytes(reply.readAll())))
            except (ValueError, KeyError, IndexError, TypeError):
                self.status.setText("Weather is unavailable. Check your connection or location; saved data is kept.")
            reply.deleteLater()
        reply.finished.connect(finished)

    def locate(self):
        name, ok = QInputDialog.getText(self, "Location", "City or town (sent to Open-Meteo)")
        if not ok or not name.strip():
            return
        def done(data):
            r = data["results"][0]
            self.repo.put("location", json.dumps([f"{r['name']}, {r.get('country', '')}", r["latitude"], r["longitude"]]))
            self.repo.put("weather", "null")
            self.fetch()
        self.get(SEARCH.format(bytes(QUrl.toPercentEncoding(name.strip())).decode()), done)

    def fetch(self):
        place = self.place()
        if not place:
            return
        def done(data):
            advice(data)
            self.repo.put("weather", json.dumps({"at": datetime.now().timestamp(), "place": place[0], "data": data}))
            self.show_cache()
        self.get(FORECAST.format(place[1], place[2]), done)

    def show_cache(self):
        cache = json.loads(self.repo.get("weather", "null"))
        if not cache:
            return None
        data, now, hourly = cache["data"], cache["data"]["current"], cache["data"]["hourly"]
        icon, text = describe(now["weather_code"])
        self.title.setText(f"Weather in {cache['place']}")
        self.now.setText(f"{icon} {now['temperature_2m']}°C, {text}. Feels like {now['apparent_temperature']}°C. "
                         f"Humidity {now['relative_humidity_2m']}%. Wind {now['wind_speed_10m']} km/h.")
        for w, t, temp, code in zip(self.hours, hourly["time"], hourly["temperature_2m"], hourly["weather_code"]):
            w.setText(f"{t[-5:]}\n{describe(code)[0]}\n{temp:.0f}°")
        self.tips.setText(advice(data))
        self.status.setText(f"Updated {datetime.fromtimestamp(cache['at']):%d %b %H:%M}")
        return cache

class Onboarding(QDialog):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        self.setWindowTitle("Welcome to VEYRA")
        self.resize(760, 580)
        self.setMinimumSize(640, 520)
        col = QVBoxLayout(self)
        self.bar = QProgressBar(maximum=5, format="Step %v of %m")
        self.stack = QStackedWidget()
        col.addWidget(self.bar)
        col.addWidget(self.stack, 1)
        self.name = QLineEdit(repo.get("name", ""), maxLength=40)
        self.age = QSpinBox(maximum=120, specialValueText="Choose", value=int(repo.get("age", 0)))
        self.welcome = WelcomePage(lambda: self.forward())
        self.stack.addWidget(self.welcome)
        self.page(label("Your name"), self.name, label("Your age"), self.age)
        self.walls = self.choices("Choose a wallpaper", [(f"{i}.jpg", f"Wallpaper {i}", QIcon(str(WALLPAPERS / f'{i}.jpg'))) for i in range(1, 7)], OLD_WALLPAPERS.get(repo.get("wallpaper"), repo.get("wallpaper", "1.jpg")))
        def swatch(t):
            pix = QPixmap(96, 54)
            pix.fill(theme.tone(theme.QColor("#1565C0"), t))
            return QIcon(pix)
        self.themes = self.choices("Choose a theme", [(t, t, swatch(t)) for t in THEMES], repo.get("theme", "Blue"))
        self.done_text = label("", "title")
        self.page(self.done_text, label("Your setup is ready."))
        row = QHBoxLayout()
        self.back, self.next = QPushButton("Back"), QPushButton("Next")
        self.back.setAutoDefault(False)  # Enter must not go backwards
        self.back.clicked.connect(lambda: self.show_step(self.stack.currentIndex() - 1))
        self.next.clicked.connect(self.forward)
        row.addWidget(self.back)
        row.addStretch()
        row.addWidget(self.next)
        col.addLayout(row)
        self.show_step(0)

    def page(self, *widgets):
        w = QWidget()
        col = QVBoxLayout(w)
        col.addStretch()
        for x in widgets:
            col.addWidget(x)
        col.addStretch()
        self.stack.addWidget(w)

    def choices(self, title, items, chosen):
        holder, group = QWidget(), QButtonGroup(self)
        grid = QGridLayout(holder)
        for i, (key, text, icon) in enumerate(items):
            b = QToolButton(checkable=True, text=text, objectName="thumb")
            b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            b.setIcon(icon)
            b.setIconSize(QSize(128, 72))
            b.setProperty("key", key)
            b.setChecked(key == chosen or (i == 0 and chosen not in [x[0] for x in items]))
            group.addButton(b)
            grid.addWidget(b, i // 3, i % 3)
        self.page(label(title, "cardTitle"), holder)
        return group

    def show_step(self, i):
        def change():
            self.stack.setCurrentIndex(i)
            for w in (self.bar, self.back, self.next):
                w.setVisible(i > 0)
            (self.next if i else self.welcome.button).setDefault(True)
        crossfade(self, change)
        self.bar.setValue(i + 1)
        self.back.setEnabled(i > 0)
        self.next.setText("Get Started" if i == 4 else "Next")
        self.done_text.setText(f"Welcome, {self.name.text().strip()}!")

    def forward(self):
        i = self.stack.currentIndex()
        if i == 1 and (not self.name.text().strip() or not self.age.value()):
            QMessageBox.warning(self, "Missing details", "Enter your name and age.")
            return
        if i < 4:
            self.show_step(i + 1)
            return
        for key, value in (("name", self.name.text().strip()), ("age", self.age.value()), ("onboarded", 1),
                           ("wallpaper", self.walls.checkedButton().property("key")),
                           ("theme", self.themes.checkedButton().property("key"))):
            self.repo.put(key, str(value))
        self.accept()
