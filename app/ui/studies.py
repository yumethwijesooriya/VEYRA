import sqlite3
from PySide6.QtCore import QDate, Qt, QTime
from PySide6.QtWidgets import *
from ..repository import dot_colour, hm
from .motion import crossfade
from .chart import Chart, PeriodChart
from .widgets import Glass, label
from ..stats import series

STATUS = {"not_started": "Not started", "in_progress": "In progress", "covered": "Fully covered"}

def button(text, slot):
    b = QPushButton(text)
    b.clicked.connect(lambda *_: slot())
    return b

def line(*widgets):
    row = QHBoxLayout()
    for w in widgets:
        row.addStretch() if w is None else row.addWidget(w)
    return row

class SessionDialog(QDialog):
    def __init__(self, parent, repo, sid, session=None):
        super().__init__(parent)
        self.repo, self.id = repo, session["id"] if session else None
        self.setWindowTitle("Edit study session" if session else "Record study session")
        self.resize(440, 560)
        form = QFormLayout(self)
        self.subject = QComboBox()
        for s in repo.rows("SELECT * FROM subjects ORDER BY name"):
            self.subject.addItem(s["name"], s["id"])
        self.date = QDateEdit(QDate.currentDate(), calendarPopup=True, displayFormat="dd MMM yyyy")
        self.date.setMaximumDate(QDate.currentDate())
        self.time = QTimeEdit(QTime.currentTime(), displayFormat="HH:mm")
        self.h, self.m = QSpinBox(maximum=23, suffix=" h"), QSpinBox(maximum=59, suffix=" min")
        self.notes, self.list = QPlainTextEdit(), QListWidget()
        for title, w in (("Subject", self.subject), ("Date", self.date), ("Start time", self.time)):
            form.addRow(title, w)
        form.addRow("Duration", line(self.h, self.m))
        form.addRow("What did you learn?", self.notes)
        form.addRow("Lessons studied", self.list)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)
        self.subject.setCurrentIndex(self.subject.findData(sid))
        self.subject.currentIndexChanged.connect(lambda *_: self.fill(set()))
        chosen = set()
        if session:
            self.date.setDate(QDate.fromString(session["date"], Qt.ISODate))
            self.time.setTime(QTime.fromString(session["start_time"], "HH:mm"))
            self.h.setValue(session["minutes"] // 60)
            self.m.setValue(session["minutes"] % 60)
            self.notes.setPlainText(session["notes"])
            chosen = {r[0] for r in repo.rows("SELECT lesson_id FROM study_session_lessons WHERE session_id=?", self.id)}
        self.fill(chosen)

    def fill(self, chosen):
        self.list.clear()
        for l in self.repo.lessons(self.subject.currentData()):
            item = QListWidgetItem(l["name"], self.list)
            item.setData(Qt.UserRole, l["id"])
            item.setCheckState(Qt.Checked if l["id"] in chosen else Qt.Unchecked)

    def save(self):
        minutes = self.h.value() * 60 + self.m.value()
        if not minutes:
            QMessageBox.warning(self, "Add a duration", "Enter how long you studied.")
            return
        items = [self.list.item(i) for i in range(self.list.count())]
        data = dict(subject_id=self.subject.currentData(), date=self.date.date().toString(Qt.ISODate),
                    start_time=self.time.time().toString("HH:mm"), minutes=minutes, notes=self.notes.toPlainText().strip())
        try:
            self.repo.save_study(data, [i.data(Qt.UserRole) for i in items if i.checkState() == Qt.Checked], self.id)
        except (sqlite3.Error, ValueError) as e:
            QMessageBox.warning(self, "Could not save", str(e))
            return
        self.accept()

class StudiesPage(QScrollArea):
    def __init__(self, repo):
        super().__init__()
        self.repo, self.sid, self.lid = repo, None, None
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.viewport().setAutoFillBackground(False)
        self.verticalScrollBar().valueChanged.connect(lambda *_: self.widget().update())
        self.refresh()

    def go(self, sid=None, lid=None):
        self.sid, self.lid = sid, lid
        crossfade(self, self.refresh)

    def name_dialog(self, table, title, row=None, **extra):
        text, ok = QInputDialog.getText(self, title, "Name", text=row["name"] if row else "")
        if not ok:
            return
        try:
            self.repo.save(table, {"name": text.strip(), **extra}, row["id"] if row else None)
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Could not save", "Enter a name that is not empty or already used.")
        self.refresh()

    def remove(self, table, id_, what, after):
        if QMessageBox.question(self, "Delete", f"Delete {what}? This cannot be undone.") == QMessageBox.Yes:
            self.repo.delete(table, id_)
            after()

    def record(self, session=None):
        if SessionDialog(self, self.repo, self.sid, session).exec():
            self.refresh()

    def set_value(self, lesson_id, **data):
        self.repo.save("lessons", data, lesson_id)
        self.refresh()

    def marks(self, l):
        value, ok = QInputDialog.getText(self, "Test marks", "Marks (leave empty for none)",
                                         text="" if l["marks"] is None else f"{l['marks']:g}")
        if not ok:
            return
        try:
            number = float(value) if value.strip() else None
            if number is not None and not 0 <= number < float("inf"):
                raise ValueError
        except ValueError:
            QMessageBox.warning(self, "Invalid marks", "Enter a number of 0 or more.")
            return
        self.set_value(l["id"], marks=number)

    def refresh(self):
        old = self.takeWidget()
        if old:
            old.deleteLater()
        page = QWidget()
        col = QVBoxLayout(page)
        col.setContentsMargins(24, 22, 24, 24)
        col.setSpacing(14)
        self.subject_view(col) if self.sid else self.overview(col)
        col.addStretch()
        self.setWidget(page)
        page.setAutoFillBackground(False)

    def overview(self, col):
        col.addLayout(line(label("Studies", "title"), None,
                           button("Add subject", lambda: self.name_dialog("subjects", "Add subject"))))
        subjects = self.repo.rows("SELECT * FROM subjects ORDER BY name")
        if not subjects:
            col.addWidget(label("Add your first subject to start tracking.", "muted"))
        grid = QGridLayout()
        grid.setSpacing(14)
        for i, s in enumerate(subjects):
            st = self.repo.subject_stats(s["id"])
            last = self.repo.one("SELECT MAX(date) FROM study_sessions WHERE subject_id=?", s["id"])[0]
            card = Glass()
            card.body.addWidget(label(s["name"], "cardTitle"))
            card.body.addWidget(label(hm(st["minutes"]), "value"))
            card.body.addWidget(label(f"{st['covered']} of {st['lessons']} lessons covered. Last studied: {last or 'never'}", "muted"))
            month = self.repo.rows("SELECT date,minutes FROM study_sessions WHERE subject_id=?", s["id"])
            card.body.addWidget(Chart(series(month, "Last Month")[0], True, 90))
            card.body.addWidget(button("Open", lambda x=s["id"]: self.go(x)))
            grid.addWidget(card, i // 2, i % 2)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        col.addLayout(grid)

    def subject_view(self, col):
        s = self.repo.one("SELECT * FROM subjects WHERE id=?", self.sid)
        st = self.repo.subject_stats(self.sid)
        lessons = self.repo.lessons(self.sid)
        more = QPushButton("⋮")
        menu = QMenu(more)
        menu.addAction("Edit subject name", lambda: self.name_dialog("subjects", "Rename subject", s))
        menu.addAction("Add lessons", lambda: self.name_dialog("lessons", "Add lesson", subject_id=self.sid))
        menu.addAction("Delete subject", lambda: self.remove("subjects", self.sid, "this subject and all its records", self.go))
        more.setMenu(menu)
        col.addLayout(line(button("Back", lambda: self.go(self.sid if self.lid else None)), label(s["name"], "title"),
                           None, button("Record Study Session", self.record), more))
        marks = "none yet" if st["marks"] is None else f"{st['marks']:g}"
        col.addWidget(label(f"Marks from covered lessons: {marks}.  Covered: {st['covered']}.  "
                            f"Remaining: {st['lessons'] - st['covered']}.", "cardTitle"))
        col.addWidget(label(f"{hm(st['minutes'])} across {st['sessions']} sessions", "muted"))
        bar = QProgressBar(maximum=max(st["lessons"], 1), value=st["covered"], format="%v of %m covered")
        bar.setVisible(bool(st["lessons"]))
        col.addWidget(bar)
        col.addWidget(label("Dot: green within 4 weeks, yellow within 2.5 months, red older, grey never studied.", "muted"))
        rows = [(r["date"], r["minutes"]) for r in self.repo.sessions(self.sid, self.lid)]
        col.addWidget(PeriodChart("Lesson study time" if self.lid else "Study time", rows))
        for l in lessons:
            if self.lid and l["id"] != self.lid:
                continue
            card = Glass()
            dot = QLabel("●")
            dot.setStyleSheet(f"color: {dot_colour(l['last'])}; font-size: 16px")
            top = line(label(l["name"], "cardTitle"), None, dot)
            card.body.addLayout(top)
            card.body.addWidget(label(f"{hm(l['minutes'])}, {l['sessions']} sessions. Last studied: {l['last'] or 'never'}. "
                                      f"Marks: {'none' if l['marks'] is None else format(l['marks'], 'g')}", "muted"))
            more = QPushButton("⋮", objectName="more")
            more.setCursor(Qt.PointingHandCursor)
            menu = QMenu(more)
            menu.addAction("Edit lesson name", lambda *_, l=l: self.name_dialog("lessons", "Rename lesson", l, subject_id=self.sid))
            menu.addAction("Edit test marks", lambda *_, l=l: self.marks(l))
            states = menu.addMenu("Change completion status")
            for key, text in STATUS.items():
                action = states.addAction(text, lambda *_, i=l["id"], k=key: self.set_value(i, status=k))
                action.setCheckable(True)
                action.setChecked(key == l["status"])
            menu.addAction("Delete lesson", lambda *_, i=l["id"]: self.remove("lessons", i, "this lesson", lambda: self.go(self.sid)))
            more.setMenu(menu)
            top.addWidget(more)
            card.body.addLayout(line(label(STATUS[l["status"]], "muted"), None,
                                     button("History", lambda i=l["id"]: self.go(self.sid, i))))
            col.addWidget(card)
        col.addWidget(label("Study records", "cardTitle"))
        for r in self.repo.sessions(self.sid, self.lid):
            card = Glass()
            card.body.addLayout(line(label(f"{r['date']} at {r['start_time']}, {hm(r['minutes'])}"), None,
                button("Edit", lambda r=r: self.record(r)),
                button("Delete", lambda i=r["id"]: self.remove("study_sessions", i, "this record", self.refresh))))
            if r["notes"]:
                text = label(r["notes"], "muted")
                text.setTextFormat(Qt.PlainText)
                card.body.addWidget(text)
            col.addWidget(card)
