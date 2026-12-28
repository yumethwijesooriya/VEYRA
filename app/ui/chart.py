from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QComboBox, QToolTip, QWidget
from ..repository import hm
from ..stats import PERIODS, series
from .motion import animate
from .widgets import Glass, color, label

class Chart(QWidget):
    def __init__(self, data, line=False, height=190):
        super().__init__()
        self.data, self.line = data, line
        self.setMinimumHeight(height)
        self.setMouseTracking(True)
        self.play()

    def play(self):
        self.grow = 0.0
        animate(self, 0, 1, self.set_grow, 450)

    def set_grow(self, value):
        self.grow = value
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width() - 46, self.height() - 22
        top = max((v for _, v in self.data), default=0)
        if not top:
            p.drawText(self.rect(), Qt.AlignCenter, "No records in this range")
            return
        step = w / len(self.data)
        for f in (0, .5, 1):
            y = h - f * (h - 12)
            p.setPen(color("#8CBEFF", 40))
            p.drawLine(46, int(y), self.width(), int(y))
            p.setPen(color("#8FA6C8"))
            p.drawText(0, int(y) + 4, f"{top * f / 60:.1f} h")
        points = [QPointF(46 + step * (i + .5), h - v / top * (h - 12) * self.grow) for i, (_, v) in enumerate(self.data)]
        if self.line:
            p.setPen(QPen(color("#38D5FF"), 2))
            p.drawPolyline(points)
            for pt in points:
                p.drawEllipse(pt, 2, 2)
        else:
            p.setPen(Qt.NoPen)
            p.setBrush(color("#0984FF", 210))
            for pt in points:
                p.drawRoundedRect(QRectF(pt.x() - step * .3, pt.y(), step * .6, h - pt.y()), 3, 3)
        p.setPen(color("#8FA6C8"))
        every = max(1, int(70 / step) + 1)
        for i in range(0, len(self.data), every):
            p.drawText(int(46 + step * i), self.height() - 4, self.data[i][0])

    def mouseMoveEvent(self, event):
        i = int((event.position().x() - 46) / max((self.width() - 46) / max(len(self.data), 1), .001))
        if event.position().x() >= 46 and i < len(self.data):
            name, value = self.data[i]
            QToolTip.showText(event.globalPosition().toPoint(), f"{name}: {hm(value)}", self)

class PeriodChart(Glass):
    def __init__(self, title, rows, period="Last Month", line=False):
        super().__init__()
        self.rows = [tuple(r) for r in rows]
        self.body.addWidget(label(title, "cardTitle"))
        combo = QComboBox()
        combo.addItems(PERIODS)
        combo.setCurrentText(period)
        self.info, self.chart = label("", "muted"), Chart([], line)
        for w in (combo, self.info, self.chart):
            self.body.addWidget(w)
        combo.currentTextChanged.connect(self.load)
        self.load(combo.currentText())

    def load(self, period):
        self.chart.data, used = series(self.rows, period)
        total, days, n = sum(m for _, m in used), len({d for d, _ in used}), len(used)
        self.info.setText(f"Total {hm(total)}, average {hm(total // n if n else 0)}, {n} sessions on {days} days")
        self.chart.play()
