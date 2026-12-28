from pathlib import Path
from PySide6.QtCore import QByteArray, QPoint, QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImageReader, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout, QWidget
from .motion import animate
from .theme import ACCENT, CYAN, tone

WALLPAPERS = Path(__file__).parent.parent / 'assets' / 'wallpapers'

def color(hex_, alpha=255):
    c = QColor(hex_)
    c.setAlpha(alpha)
    return tone(c)

def label(text, name=""):
    w = QLabel(text)
    w.setObjectName(name)
    w.setWordWrap(True)
    return w

class Backdrop(QWidget):
    """Paints the ambient light and caches a blurred copy for the glass panels."""
    def __init__(self):
        super().__init__()
        self.sharp = self.soft = QPixmap()
        self.image = None

    def set_wallpaper(self, name):
        path = WALLPAPERS / name
        image = None
        if name and path.is_file():
            reader = QImageReader(str(path))
            reader.setAutoTransform(True)
            image = reader.read()
            if image.width() > 2560:
                image = image.scaledToWidth(2560, Qt.SmoothTransformation)
        self.image = None if image is None or image.isNull() else image
        self.resizeEvent(None)
        self.update()

    def resizeEvent(self, event):
        w, h = max(self.width(), 1), max(self.height(), 1)
        dpr = self.devicePixelRatioF()
        pw, ph = round(w * dpr), round(h * dpr)
        self.sharp = QPixmap(pw, ph)
        self.sharp.setDevicePixelRatio(dpr)
        self.sharp.fill(color("#050B1A"))
        p = QPainter(self.sharp)
        p.setRenderHint(QPainter.Antialiasing)
        if self.image:
            # cover: scale with aspect ratio kept, then crop the centre
            scaled = self.image.scaled(pw, ph, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
            crop = scaled.copy((scaled.width() - pw) // 2, (scaled.height() - ph) // 2, pw, ph)
            p.drawImage(QRectF(0, 0, w, h), crop)
            p.fillRect(QRectF(0, 0, w, h), color("#050B1A", 140))
        for x, y, r, hex_, a in () if self.image else ((.22, .05, .55, ACCENT, 150), (.92, .35, .45, CYAN, 80),
                                 (.55, 1.05, .60, "#2447D8", 150), (0, .80, .35, ACCENT, 70)):
            g = QRadialGradient(QPointF(w * x, h * y), w * r)
            g.setColorAt(0, color(hex_, a))
            g.setColorAt(1, color(hex_, 0))
            p.fillRect(QRectF(0, 0, w, h), g)
        # thin light arcs give the blur something visible to soften
        for i, a in enumerate(() if self.image else (60, 38, 22)):
            p.setPen(QPen(color(CYAN, a), 3))
            p.drawEllipse(QPointF(w * .78, h * .05), w * (.22 + i * .09), w * (.22 + i * .09))
        p.end()
        small = self.sharp
        for div in (2, 4, 8, 16):
            small = small.scaled(max(pw // div, 1), max(ph // div, 1), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        for div in (8, 4, 2, 1):
            small = small.scaled(max(pw // div, 1), max(ph // div, 1), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
        small.setDevicePixelRatio(dpr)
        self.soft = small

    def paintEvent(self, event):
        QPainter(self).drawPixmap(0, 0, self.sharp)

class Glass(QFrame):
    def __init__(self, radius=14):
        super().__init__()
        self.radius, self.glow = radius, 0.0
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(18, 16, 18, 16)
        self.body.setSpacing(6)

    def lift(self, value):
        self.glow = value
        self.update()

    def enterEvent(self, event):
        animate(self, self.glow, 1, self.lift)

    def leaveEvent(self, event):
        animate(self, self.glow, 0, self.lift)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        path = QPainterPath()
        path.addRoundedRect(rect, self.radius, self.radius)
        p.setClipPath(path)
        root = self.window().centralWidget()
        p.drawPixmap(-self.mapTo(root, QPoint(0, 0)), root.soft)
        tint = QLinearGradient(rect.topLeft(), rect.bottomRight())
        tint.setColorAt(0, color("#8CBEFF", 30))
        tint.setColorAt(1, color("#081432", 105))
        p.fillPath(path, tint)
        edge = QLinearGradient(rect.topLeft(), rect.bottomRight())
        edge.setColorAt(0, color(CYAN, 130 + int(110 * self.glow)))
        edge.setColorAt(.45, color(ACCENT, 45))
        edge.setColorAt(1, color(ACCENT, 80))
        p.setPen(QPen(edge, 1))
        p.drawPath(path)

ICONS = {
    "Home": '<path d="M3 11 12 4l9 7M5 10v10h14V10"/>',
    "Studies": '<path d="M12 6C9 4 5 4 3 5v14c2-1 6-1 9 1 3-2 7-2 9-1V5c-2-1-6-1-9 1v14"/>',
    "Physical Activities": '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
    "Settings": '<path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="2.5"/><circle cx="15" cy="17" r="2.5"/>',
}

class NavButton(QPushButton):
    def __init__(self, name):
        super().__init__(name, checkable=True)
        self.setCursor(Qt.PointingHandCursor)
        self.setAttribute(Qt.WA_Hover)
        self.icon_path, self.level = ICONS[name], 0.0
        self.toggled.connect(lambda on: animate(self, self.level, float(on), self.set_level))

    def set_level(self, value):
        self.level = value
        self.update()

    def sizeHint(self):
        return QSize(200, 44)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(4, 4, -4, -4)
        p.setPen(Qt.NoPen)
        if self.level > 0:
            for i in (4, 3, 2, 1):
                p.setBrush(color(ACCENT, int(16 * self.level)))
                p.drawRoundedRect(r.adjusted(-i, -i, i, i), 9 + i, 9 + i)
            p.setBrush(color(ACCENT, int(85 * self.level)))
        else:
            p.setBrush(color("#9CC8FF", 22 if self.underMouse() else 0))
        p.drawRoundedRect(r, 9, 9)
        if self.isChecked() or self.hasFocus():
            p.setPen(QPen(color(CYAN, 150), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r, 9, 9)
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
               f'stroke="{color("#CFE6FF").name()}" stroke-width="1.7">{self.icon_path}</svg>')
        QSvgRenderer(QByteArray(svg.encode())).render(p, QRectF(16, (self.height() - 18) / 2, 18, 18))
        p.setPen(color("#F2F7FF" if self.isChecked() else "#B7C9E6"))
        p.drawText(self.rect().adjusted(46, 0, -6, 0), Qt.AlignVCenter, self.text())

class StatCard(Glass):
    def __init__(self, title):
        super().__init__()
        for text, name in ((title, "muted"), ("—", "value"), ("No records yet", "muted")):
            self.body.addWidget(label(text, name))

class EmptyState(Glass):
    def __init__(self, title, hint):
        super().__init__()
        self.setMinimumHeight(200)
        self.body.addWidget(label(title, "cardTitle"))
        self.body.addStretch()
        w = label(hint, "muted")
        w.setAlignment(Qt.AlignCenter)
        self.body.addWidget(w)
        self.body.addStretch()
