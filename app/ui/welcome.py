from pathlib import Path
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen, QPixmap, QRadialGradient
from PySide6.QtWidgets import QPushButton, QWidget
from .motion import animate
from .widgets import color

LOGO = Path(__file__).parent.parent / "assets" / "logo.png"

def step(progress, start):
    return max(0.0, min(1.0, (progress - start) / .4))

class GlowButton(QPushButton):
    def __init__(self, text, parent):
        super().__init__(text, parent)
        self.glow, self.fade = 0.0, 1.0
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(220, 66)

    def lift(self, value):
        self.glow = value
        self.update()

    def enterEvent(self, event):
        animate(self, self.glow, 1, self.lift, 180)

    def leaveEvent(self, event):
        animate(self, self.glow, 0, self.lift, 180)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self.fade)
        r = QRectF(10, 9, 200, 48).translated(0, -2 * self.glow + (1 if self.isDown() else 0))
        p.setPen(Qt.NoPen)
        for i in range(8, 0, -1):
            p.setBrush(color("#0984FF", int(7 + 11 * self.glow)))
            p.drawRoundedRect(r.adjusted(-i, -i, i, i), 24 + i, 24 + i)
        fill = QLinearGradient(r.topLeft(), r.topRight())
        fill.setColorAt(0, color("#0A66D9"))
        fill.setColorAt(1, color("#1AA9E8"))
        p.setBrush(fill)
        if self.hasFocus():
            p.setPen(QPen(QColor("white"), 1))
        p.drawRoundedRect(r, 24, 24)
        font = QFont(self.font())
        font.setPixelSize(16)
        font.setWeight(QFont.DemiBold)
        p.setFont(font)
        light = color("#1AA9E8").lightness() > 170  # pale fill in the gray theme needs dark text
        p.setPen(QColor("#101820" if light else "#FFFFFF"))
        p.drawText(r, Qt.AlignCenter, self.text())

class WelcomePage(QWidget):
    def __init__(self, start):
        super().__init__()
        self.logo, self.progress = QPixmap(str(LOGO)), 0.0
        self.button = GlowButton("Get Started", self)
        self.button.clicked.connect(lambda *_: start())

    def showEvent(self, event):
        animate(self, 0, 1, self.advance, 1100)

    def advance(self, value):
        self.progress = value
        self.button.fade = step(value, .6)
        self.button.update()
        self.update()

    def metrics(self):
        """Logo size, headline size and top edge, all scaled to the window."""
        logo = int(max(90, min(150, self.height() * .28)))
        title = int(max(22, min(36, self.width() / 22)))
        top = max(8, (self.height() - (logo + title * 2 + 190)) // 2)
        return logo, title, top

    def resizeEvent(self, event):
        logo, title, top = self.metrics()
        self.button.move((self.width() - self.button.width()) // 2, top + logo + title * 2 + 110)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        w, h = self.width(), self.height()
        base = QLinearGradient(0, 0, w, h)
        base.setColorAt(0, color("#07112A"))
        base.setColorAt(1, color("#0B2150"))
        p.setPen(QPen(color("#38D5FF", 60), 1))
        p.setBrush(base)
        panel = QRectF(self.rect()).adjusted(.5, .5, -.5, -.5)
        p.drawRoundedRect(panel, 22, 22)
        p.setPen(Qt.NoPen)
        for x, y, r, hex_, a in ((.5, .2, .55, "#0984FF", 115), (.05, .95, .5, "#2447D8", 100), (.98, .1, .4, "#38D5FF", 60)):
            glow = QRadialGradient(QPointF(w * x, h * y), w * r)
            glow.setColorAt(0, color(hex_, a))
            glow.setColorAt(1, color(hex_, 0))
            p.setBrush(glow)
            p.drawRoundedRect(panel, 22, 22)
        logo, title, top = self.metrics()
        pix = self.logo.scaled(logo, logo, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        p.setOpacity(step(self.progress, 0))
        p.drawPixmap(int((w - pix.width()) / 2), int(top + 16 * (1 - step(self.progress, 0))), pix)
        y = top + logo + 22
        for text, size, weight, shade, delay, height in (
                ("Your day. Your progress. Your story.", title, QFont.Bold, "#F5F9FF", .2, title * 2),
                ("A smarter way to track your studies, fitness, and everyday activities.", 15, QFont.Normal, "#A9C0E4", .4, 48)):
            shown = step(self.progress, delay)
            font = QFont(self.font())
            font.setPixelSize(size)
            font.setWeight(weight)
            p.setFont(font)
            p.setOpacity(shown)
            p.setPen(color(shade))
            p.drawText(QRectF(24, y + 14 * (1 - shown), w - 48, height), Qt.AlignHCenter | Qt.AlignVCenter | Qt.TextWordWrap, text)
            y += height + 6
