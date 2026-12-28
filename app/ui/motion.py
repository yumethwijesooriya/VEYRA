import sys
from PySide6.QtCore import QAbstractAnimation, QEasingCurve, QEvent, QObject, Qt, QTimer, QVariantAnimation
from PySide6.QtWidgets import QDialog, QGraphicsOpacityEffect, QLabel, QMenu

def duration(ms):
    """Zero when Windows animation effects are switched off."""
    if sys.platform == "win32":
        import ctypes
        on = ctypes.c_int(1)
        ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0)
        if not on.value:
            return 0
    return ms

def animate(owner, start, end, setter, ms=220, done=None):
    a = QVariantAnimation(owner)
    a.setStartValue(float(start))
    a.setEndValue(float(end))
    a.setDuration(duration(ms))
    a.setEasingCurve(QEasingCurve.OutCubic)
    a.valueChanged.connect(setter)
    if done:
        a.finished.connect(done)
    a.start(QAbstractAnimation.DeleteWhenStopped)

def crossfade(widget, change, ms=240):
    """Apply a change under a fading snapshot of the old view."""
    window = widget.window()
    target = window.centralWidget() if hasattr(window, "centralWidget") else window
    if not target.isVisible():
        change()
        return
    snapshot = target.grab()
    change()
    cover = QLabel(target)
    cover.setPixmap(snapshot)
    cover.setGeometry(target.rect())
    cover.setAttribute(Qt.WA_TransparentForMouseEvents)
    fade = QGraphicsOpacityEffect(cover)
    cover.setGraphicsEffect(fade)
    cover.show()
    animate(cover, 1, 0, fade.setOpacity, ms, cover.deleteLater)

class PopupFader(QObject):
    def eventFilter(self, obj, event):
        if event.type() == QEvent.Show and isinstance(obj, (QDialog, QMenu)):
            obj.setWindowOpacity(0)
            animate(obj, 0, 1, obj.setWindowOpacity, 160)
        return False

def toast(widget, text):
    window = widget.window()
    note = QLabel(text, window, objectName="toast")
    note.adjustSize()
    note.move((window.width() - note.width()) // 2, window.height() - note.height() - 24)
    fade = QGraphicsOpacityEffect(note)
    note.setGraphicsEffect(fade)
    note.show()
    animate(note, 0, 1, fade.setOpacity)
    QTimer.singleShot(3000, note, lambda: animate(note, 1, 0, fade.setOpacity, done=note.deleteLater))
