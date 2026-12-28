from PySide6.QtCore import QEasingCurve, QEvent, QPropertyAnimation, Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QButtonGroup, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout,
    QLabel, QMainWindow, QStackedWidget, QVBoxLayout, QWidget)
from ..repository import Repo
from .pages import HomePage, PhysicalPage
from .motion import crossfade
from .extras import LOGO, TitleBar
from .settings import SettingsPage
from .studies import StudiesPage
from .widgets import Backdrop, Glass, NavButton, label

PAGES = ["Home", "Studies", "Physical Activities", "Settings"]

class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.setWindowTitle("VEYRA")
        self.setWindowFlags(Qt.Window | Qt.FramelessWindowHint)
        self.resize(1180, 760)
        self.setMinimumSize(900, 600)
        root = Backdrop()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(5, 5, 5, 5)
        outer.addWidget(TitleBar(self))
        row = QHBoxLayout()
        outer.addLayout(row, 1)
        root.setMouseTracking(True)
        root.installEventFilter(self)
        side = Glass(radius=0)
        side.setFixedWidth(220)
        nav = side.body
        nav.setContentsMargins(10, 22, 10, 20)
        logo = QLabel()
        logo.setPixmap(QPixmap(str(LOGO)).scaled(44, 44, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        nav.addWidget(logo)
        nav.addWidget(label("VEYRA", "brand"))
        nav.addSpacing(18)
        self.stack = QStackedWidget()
        self.group = QButtonGroup(self)
        repo = Repo(db)
        self.home, self.studies, self.physical = HomePage(repo), StudiesPage(repo), PhysicalPage(repo)
        def restored():
            self.studies.go()
            self.physical.go()
        pages = [self.home, self.studies, self.physical, SettingsPage(db, repo, root, restored)]
        for i, (name, page) in enumerate(zip(PAGES, pages)):
            button = NavButton(name)
            self.group.addButton(button, i)
            nav.addWidget(button)
            self.stack.addWidget(page)
        self.home.navigate = lambda i: self.group.button(i).click()
        self.home.refresh()
        self.physical.refresh()
        nav.addStretch()
        row.addWidget(side)
        row.addWidget(self.stack, 1)
        self.setCentralWidget(root)
        self.group.idClicked.connect(self.go)
        self.group.button(0).setChecked(True)
        self.anim = None
        side.setCursor(Qt.ArrowCursor)
        self.stack.setCursor(Qt.ArrowCursor)

    def eventFilter(self, obj, e):
        if e.type() in (QEvent.MouseMove, QEvent.MouseButtonPress) and not self.isMaximized():
            x, y, edges = e.position().x(), e.position().y(), Qt.Edge(0)
            if x < 8: edges |= Qt.LeftEdge
            if x > obj.width() - 8: edges |= Qt.RightEdge
            if y < 8: edges |= Qt.TopEdge
            if y > obj.height() - 8: edges |= Qt.BottomEdge
            if e.type() == QEvent.MouseButtonPress and edges:
                self.windowHandle().startSystemResize(edges)
                return True
            diagonal = edges in (Qt.LeftEdge | Qt.TopEdge, Qt.RightEdge | Qt.BottomEdge)
            obj.setCursor(Qt.ArrowCursor if not edges else
                          Qt.SizeHorCursor if edges in (Qt.LeftEdge, Qt.RightEdge) else
                          Qt.SizeVerCursor if edges in (Qt.TopEdge, Qt.BottomEdge) else
                          Qt.SizeFDiagCursor if diagonal else Qt.SizeBDiagCursor)
        return super().eventFilter(obj, e)

    def go(self, index):
        def change():
            self.stack.setCurrentIndex(index)
            if hasattr(self.stack.currentWidget(), "refresh"):
                self.stack.currentWidget().refresh()
        if index != self.stack.currentIndex():
            crossfade(self, change)