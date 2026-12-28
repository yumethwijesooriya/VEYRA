ACCENT = "#0984FF"
CYAN = "#38D5FF"
STYLE = """
* { font-family: "Segoe UI Variable Text","Segoe UI"; font-size: 13px; color: #F2F7FF; }
#brand { font-size: 17px; font-weight: 600; }
#title { font-size: 24px; font-weight: 600; }
#muted { color: #8FA6C8; }
#cardTitle { font-size: 14px; font-weight: 600; }
#value { font-size: 30px; font-weight: 300; }
"""
STYLE += """
QDialog, QMessageBox, QMenu, QCalendarWidget QWidget { background: #0D1A33; }
QPushButton, QComboBox, QDateEdit, QTimeEdit, QSpinBox, QLineEdit, QPlainTextEdit, QListWidget {
  background: rgba(20,60,120,110); border: 1px solid rgba(56,213,255,70); border-radius: 8px; padding: 6px 10px; }
QPushButton:hover { background: rgba(9,132,255,130); }
QMenu::item { padding: 6px 18px; }
QMenu::item:selected, QComboBox QAbstractItemView { background: #12407A; }
QProgressBar { background: rgba(255,255,255,18); border: none; border-radius: 7px; text-align: center; }
QProgressBar::chunk { background: #0984FF; border-radius: 7px; }
"""
STYLE += """
QPushButton#more { background: transparent; border: 1px solid transparent; font-size: 18px; padding: 2px 10px; }
QPushButton#more:hover { background: rgba(56,213,255,45); border-color: rgba(56,213,255,100); }
QPushButton#more::menu-indicator { width: 0; }
QMenu { border: 1px solid #245C99; padding: 5px; }
QToolButton#thumb { background: transparent; border: 2px solid transparent; border-radius: 8px; padding: 4px; }
QToolButton#thumb:hover { border-color: #245C99; }
QToolButton#thumb:checked { border-color: #38D5FF; }
"""

import re
from PySide6.QtGui import QColor

THEMES = ("Blue", "Gray-White", "Green")
BASE_STYLE = STYLE + """
QPushButton#link { background: transparent; border: none; color: #38D5FF; padding: 1px; }
QPushButton#link:hover, QPushButton#link:focus { text-decoration: underline; }
QFrame#divider { background: rgba(140,190,255,45); border: none; }
"""
current = "Blue"

def tone(c, theme=None):
    """Map the blue palette onto a theme; other hues (status colours) are untouched."""
    theme = theme or current
    h, s, v, a = c.getHsv()
    if theme == "Blue" or not 170 <= h <= 260:
        return c
    if theme == "Green":
        return QColor.fromHsv((h - 65) % 360, s, v, a)
    return QColor.fromHsv(h, s // 10, v, a)

def stylesheet():
    css = re.sub(r"#[0-9A-Fa-f]{6}", lambda m: tone(QColor(m[0])).name(), BASE_STYLE)
    def rgba(m):
        c = tone(QColor(int(m[1]), int(m[2]), int(m[3])))
        return f"rgba({c.red()},{c.green()},{c.blue()},{m[4]})"
    css += "\nQLabel#toast { background: #12407A; border-radius: 9px; padding: 10px 18px; }"
    return re.sub(r"rgba\((\d+),(\d+),(\d+),(\d+)\)", rgba, css) + """
QPushButton#win, QPushButton#close { background: transparent; border: none; border-radius: 6px; min-width: 24px; }
QPushButton#win:hover { background: rgba(255,255,255,35); }
QPushButton#win:pressed { background: rgba(255,255,255,60); }
QPushButton#close:hover { background: #D93A4A; }
"""
