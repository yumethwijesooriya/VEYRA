import sqlite3
from datetime import date, timedelta
from PySide6.QtCore import QDate, Qt, QTime
from PySide6.QtWidgets import *
from ..repository import hm
from ..stats import SQL
from .motion import crossfade
from .chart import Chart, PeriodChart
from .extras import WeatherCard, greeting
from .studies import button, line
from .widgets import Glass, label

def setting(repo, key, default):
    row = repo.one("SELECT value FROM user_settings WHERE key=?", key)
    return row[0] if row else default

def cards(col, items):
    grid = QGridLayout()
    for i, (title, value) in enumerate(items):
        c = Glass()
        c.body.addWidget(label(title, "muted"))
        c.body.addWidget(label(str(value), "value"))
        grid.addWidget(c, i // 4, i % 4)
    col.addLayout(grid)

def panel(col, text, *buttons):
    c = Glass()
    w = label(text)
    w.setTextFormat(Qt.PlainText)
    c.body.addWidget(w)
    if buttons:
        c.body.addLayout(line(None, *buttons))
    col.addWidget(c)

class Page(QScrollArea):
    def __init__(self, repo):
        super().__init__()
        self.repo = repo
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.viewport().setAutoFillBackground(False)
        self.verticalScrollBar().valueChanged.connect(lambda *_: self.widget().update())

    def refresh(self):
        old = self.takeWidget()
        if old:
            old.deleteLater()
        page = QWidget()
        col = QVBoxLayout(page)
        col.setContentsMargins(24, 22, 24, 24)
        col.setSpacing(14)
        self.build(col)
        col.addStretch()
        self.setWidget(page)
        page.setAutoFillBackground(False)

    def period(self):
        return setting(self.repo, "period", "Last Month")

class HomePage(Page):
    day = None

    def build(self, col):
        r = self.repo
        self.day = self.day or date.today()
        data = {k: [tuple(x) for x in r.rows(q)] for k, q in SQL.items()}
        every = [x for rows in data.values() for x in rows]
        greeting(r, col)
        col.addWidget(WeatherCard(r))
        picker = QDateEdit(QDate(self.day.year, self.day.month, self.day.day), calendarPopup=True)
        picker.dateChanged.connect(self.pick)
        col.addLayout(line(label("Your activity", "cardTitle"), None, picker))
        if not every:
            panel(col, "Add your first study, gym or sport record to see your dashboard.")
            return
        totals = QHBoxLayout()
        for name, rows, target in (*((k, v, 1 if k == "Study" else 2) for k, v in data.items()), ("All activity", every, 0)):
            card = Glass()
            card.body.addWidget(label(f"{name} time", "muted"))
            card.body.addWidget(label(hm(sum(m for _, m in rows)), "value"))
            card.body.addWidget(label(f"{len(rows)} sessions", "muted"))
            if target:
                card.body.addWidget(button("Open", lambda t=target: self.navigate(t)))
            totals.addWidget(card)
        col.addLayout(totals)
        def since(n):
            return hm(sum(m for d, m in every if str(self.day - timedelta(n - 1)) <= d <= str(self.day)))
        cards(col, [("Selected day", since(1)), ("7 days to date", since(7)), ("30 days to date", since(30))])
        split = Glass()
        split.body.addWidget(label("Time by activity, all records", "cardTitle"))
        split.body.addWidget(Chart([(k, sum(m for _, m in v)) for k, v in data.items()], height=140))
        col.addWidget(split)
        charts = QHBoxLayout()
        charts.addWidget(PeriodChart("This week", every, "Last Week"))
        charts.addWidget(PeriodChart("Study trend", data["Study"], self.period(), True))
        col.addLayout(charts)
        col.addWidget(PeriodChart("Physical activity", data["Gym"] + data["Sports"], self.period()))
        progress = Glass()
        progress.body.addWidget(label("Study progress", "cardTitle"))
        for s_ in r.rows("""SELECT s.name,COUNT(l.id) n,COALESCE(SUM(l.status='covered'),0) done
                FROM subjects s JOIN lessons l ON l.subject_id=s.id GROUP BY s.id ORDER BY s.name"""):
            progress.body.addWidget(label(s_["name"]))
            progress.body.addWidget(QProgressBar(maximum=s_["n"], value=s_["done"], format="%v of %m lessons"))
        if progress.body.count() == 1:
            progress.body.addWidget(label("Add lessons to see your progress.", "muted"))
        col.addWidget(progress)
        col.addWidget(label("Recent activity", "cardTitle"))
        recent = r.rows("""SELECT s.name n,date,start_time,minutes FROM study_sessions x JOIN subjects s ON s.id=subject_id
          UNION ALL SELECT 'Gym',date,start_time,minutes FROM gym_sessions
          UNION ALL SELECT s.name,date,start_time,minutes FROM sport_sessions x JOIN sports s ON s.id=sport_id
          ORDER BY date DESC,start_time DESC LIMIT 8""")
        for x in recent:
            panel(col, f"{x['date']} {x['start_time']}  {x['n']}, {hm(x['minutes'])}")

    def pick(self, d):
        self.day = date(d.year(), d.month(), d.day())
        self.refresh()

class RecordDialog(QDialog):
    def __init__(self, parent, repo, sport=None, row=None):
        super().__init__(parent)
        self.repo, self.sport, self.id = repo, sport, row["id"] if row else None
        self.setWindowTitle("Sport record" if sport else "Gym session")
        self.resize(720, 500)
        form = QFormLayout(self)
        self.date = QDateEdit(QDate.currentDate(), calendarPopup=True, displayFormat="dd MMM yyyy")
        self.date.setMaximumDate(QDate.currentDate())
        self.time = QTimeEdit(QTime.currentTime(), displayFormat="HH:mm")
        self.h, self.m = QSpinBox(maximum=23, suffix=" h"), QSpinBox(maximum=59, suffix=" min")
        form.addRow("Date", self.date)
        form.addRow("Start time", self.time)
        form.addRow("Duration", line(self.h, self.m))
        if row:
            self.date.setDate(QDate.fromString(row["date"], Qt.ISODate))
            self.time.setTime(QTime.fromString(row["start_time"], "HH:mm"))
            self.h.setValue(row["minutes"] // 60)
            self.m.setValue(row["minutes"] % 60)
        if sport:
            self.notes = QPlainTextEdit(row["notes"] if row else "")
            form.addRow("Notes", self.notes)
        else:
            old = {e["exercise_id"]: e for e in repo.rows("SELECT * FROM gym_session_exercises WHERE session_id=?", self.id)}
            exercises = [e for e in repo.rows("SELECT * FROM gym_exercises ORDER BY name") if not e["archived"] or e["id"] in old]
            self.table = QTableWidget(len(exercises), 6)
            self.table.setHorizontalHeaderLabels(["Exercise", "Sets", "Reps", "Weight", "Minutes", "Notes"])
            for i, e in enumerate(exercises):
                item = QTableWidgetItem(e["name"])
                item.setData(Qt.UserRole, e["id"])
                item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
                item.setCheckState(Qt.Checked if e["id"] in old else Qt.Unchecked)
                self.table.setItem(i, 0, item)
                for c, k in enumerate(("sets", "reps", "weight", "minutes", "notes"), 1):
                    v = old[e["id"]][k] if e["id"] in old else None
                    self.table.setItem(i, c, QTableWidgetItem("" if v is None else str(v)))
            form.addRow(label("Tick exercises, then double-click cells to fill details.", "muted"))
            form.addRow(self.table)
        box = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        box.accepted.connect(self.save)
        box.rejected.connect(self.reject)
        form.addRow(box)

    def save(self):
        data = dict(date=self.date.date().toString(Qt.ISODate), start_time=self.time.time().toString("HH:mm"),
                    minutes=self.h.value() * 60 + self.m.value())
        try:
            if not data["minutes"]:
                raise ValueError("Enter a duration.")
            if self.sport:
                data.update(sport_id=self.sport, notes=self.notes.toPlainText().strip())
                self.repo.save("sport_sessions", data, self.id)
            else:
                chosen = []
                for i in range(self.table.rowCount()):
                    if self.table.item(i, 0).checkState() != Qt.Checked:
                        continue
                    text = [self.table.item(i, c).text().strip() for c in range(1, 6)]
                    nums = [kind(t) if t else None for kind, t in zip((int, int, float, int), text)]
                    chosen.append(dict(zip(("sets", "reps", "weight", "minutes"), nums),
                                       notes=text[4], exercise_id=self.table.item(i, 0).data(Qt.UserRole)))
                self.repo.save_gym(data, chosen, self.id)
        except (ValueError, sqlite3.Error) as e:
            QMessageBox.warning(self, "Check your entries", str(e))
            return
        self.accept()

class PhysicalPage(Page):
    view = "gym"

    def go(self, view="gym"):
        self.view = view
        crossfade(self, self.refresh)

    def build(self, col):
        col.addLayout(line(label("Physical Activities", "title"), None,
                           button("Gym", self.go), button("Sports", lambda: self.go("sports"))))
        if self.view == "gym":
            self.gym(col)
        elif self.view == "sports":
            self.sports(col)
        else:
            self.sport(col, self.view)

    def name(self, table, row=None):
        text, ok = QInputDialog.getText(self, "Name", "Name", text=row["name"] if row else "")
        if not ok:
            return
        try:
            old = self.repo.one("SELECT * FROM gym_exercises WHERE name=? AND archived=1", text.strip())
            if table == "gym_exercises" and old and not row:
                self.repo.save(table, {"archived": 0}, old["id"])
            else:
                self.repo.save(table, {"name": text.strip()}, row["id"] if row else None)
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Could not save", "That name is empty or already used.")
        self.refresh()

    def remove(self, table, id_):
        if QMessageBox.question(self, "Delete", "Delete this item and its records?") != QMessageBox.Yes:
            return
        if table == "gym_exercises" and self.repo.one("SELECT 1 FROM gym_session_exercises WHERE exercise_id=?", id_):
            self.repo.save(table, {"archived": 1}, id_)  # keeps history intact
        else:
            self.repo.delete(table, id_)
        self.go("sports" if table == "sports" else self.view)

    def record(self, sport=None, row=None):
        if RecordDialog(self, self.repo, sport, row).exec():
            self.refresh()

    def history(self, col, rows, sport=None):
        for x in rows:
            if sport:
                detail = x["notes"]
            else:
                detail = "\n".join(
                    f"{e['name']}: {e['sets'] or '-'} x {e['reps'] or '-'}, weight {e['weight'] if e['weight'] is not None else '-'}. {e['notes']}"
                    for e in self.repo.rows("""SELECT * FROM gym_session_exercises g JOIN gym_exercises e
                                              ON e.id=g.exercise_id WHERE session_id=?""", x["id"]))
            panel(col, f"{x['date']} {x['start_time']}, {hm(x['minutes'])}\n{detail}",
                  button("Edit", lambda x=x: self.record(sport, x)),
                  button("Delete", lambda t="sport_sessions" if sport else "gym_sessions", i=x["id"]: self.remove(t, i)))

    def gym(self, col):
        rows = self.repo.rows("SELECT * FROM gym_sessions ORDER BY date DESC,start_time DESC,id DESC")
        col.addLayout(line(button("Record Gym Session", self.record),
                           button("Add Activity", lambda: self.name("gym_exercises")), None))
        total = sum(x["minutes"] for x in rows)
        def last(n):
            return sum(x["date"] >= str(date.today() - timedelta(n - 1)) for x in rows)
        cards(col, [("Visits", len(rows)), ("Gym time", hm(total)), ("Visits, last 7 days", last(7)),
                    ("Visits, last 30 days", last(30)), ("Average session", hm(total // len(rows) if rows else 0))])
        col.addWidget(PeriodChart("Gym attendance and duration", [(x["date"], x["minutes"]) for x in rows], self.period()))
        col.addWidget(label("Exercises", "cardTitle"))
        for e in self.repo.rows("""SELECT e.id,e.name,COUNT(g.id) n,COALESCE(SUM(g.sets),0) sets,COALESCE(SUM(g.minutes),0) mins
                FROM gym_exercises e LEFT JOIN gym_session_exercises g ON g.exercise_id=e.id
                WHERE archived=0 GROUP BY e.id ORDER BY n DESC,e.name"""):
            panel(col, f"{e['name']}: {e['n']} times, {e['sets']} sets, {hm(e['mins'])}",
                  button("Rename", lambda e=e: self.name("gym_exercises", e)),
                  button("Delete", lambda i=e["id"]: self.remove("gym_exercises", i)))
        col.addWidget(label("Sessions", "cardTitle"))
        self.history(col, rows)

    def sports(self, col):
        col.addLayout(line(button("Add Sport", lambda: self.name("sports")), None))
        rows = [tuple(x) for x in self.repo.rows(SQL["Sports"])]
        col.addWidget(PeriodChart("All sports", rows, self.period()))
        totals = self.repo.rows("SELECT name,SUM(minutes) FROM sports s JOIN sport_sessions x ON x.sport_id=s.id GROUP BY s.id")
        if totals:
            compare = Glass()
            compare.body.addWidget(label("Time by sport, all records", "cardTitle"))
            compare.body.addWidget(Chart([tuple(x) for x in totals]))
            col.addWidget(compare)
        for s in self.repo.rows("""SELECT s.*,COUNT(x.id) n,COALESCE(SUM(minutes),0) mins FROM sports s
                LEFT JOIN sport_sessions x ON x.sport_id=s.id GROUP BY s.id ORDER BY s.name"""):
            panel(col, f"{s['name']}: {s['n']} sessions, {hm(s['mins'])}",
                  button("Open", lambda i=s["id"]: self.go(i)),
                  button("Rename", lambda s=s: self.name("sports", s)),
                  button("Delete", lambda i=s["id"]: self.remove("sports", i)))

    def sport(self, col, sid):
        s = self.repo.one("SELECT * FROM sports WHERE id=?", sid)
        rows = self.repo.rows("SELECT * FROM sport_sessions WHERE sport_id=? ORDER BY date DESC,start_time DESC,id DESC", sid)
        col.addLayout(line(label(s["name"], "cardTitle"), None, button("Add record", lambda: self.record(sid))))
        total = sum(x["minutes"] for x in rows)
        cards(col, [("Total time", hm(total)), ("Sessions", len(rows)),
                    ("Average", hm(total // len(rows) if rows else 0)), ("Latest", rows[0]["date"] if rows else "never")])
        col.addWidget(PeriodChart("Time played", [(x["date"], x["minutes"]) for x in rows], self.period()))
        self.history(col, rows, sid)
