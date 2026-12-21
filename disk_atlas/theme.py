"""Dashboard-Design: dunkel, Amber-/Teal-Akzente, Großbuchstaben-Labels."""
from PySide6.QtGui import QColor

BG = "#0b0e12"
PANEL = "#11161c"
PANEL2 = "#171d25"
BORDER = "#232b35"
TEXT = "#d9e0e8"
MUTED = "#7f8b99"
AMBER = "#f2a900"
TEAL = "#1fc8b6"
DANGER = "#e5534b"

FONT_FAMILY = "Segoe UI"


def hsl(h: float, s: float, l: float) -> QColor:
    return QColor.fromHslF((h % 360) / 360.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, l)))


STYLE = f"""
* {{ font-family: "{FONT_FAMILY}", "Inter", "Helvetica Neue", Arial, sans-serif; font-size: 13px; }}
QWidget {{ background: {BG}; color: {TEXT}; }}
QLabel {{ background: transparent; }}
QLabel#kicker {{ color: {AMBER}; font-size: 11px; font-weight: 600; letter-spacing: 2px; }}
QLabel#title {{ font-size: 26px; font-weight: 600; }}
QLabel#h2 {{ font-size: 15px; font-weight: 600; }}
QLabel#muted {{ color: {MUTED}; }}
QLabel#big {{ font-size: 30px; font-weight: 600; color: {TEXT}; }}
QFrame#header {{ background: {PANEL}; border-bottom: 1px solid {BORDER}; }}
QFrame#card, QFrame#panel {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 10px; }}
QFrame#card:hover {{ border-color: {AMBER}; }}
QFrame#drop {{ background: transparent; border: 1px dashed {BORDER}; border-radius: 10px; }}
QFrame#drop[active="true"] {{ border-color: {TEAL}; background: {PANEL}; }}
QFrame#card QLabel, QFrame#panel QLabel, QFrame#drop QLabel {{ background: transparent; }}
QPushButton {{ background: {PANEL2}; border: 1px solid {BORDER}; border-radius: 6px;
  padding: 7px 14px; color: {TEXT}; }}
QPushButton:hover {{ border-color: {AMBER}; }}
QPushButton:disabled {{ color: {MUTED}; border-color: {BORDER}; }}
QPushButton[accent="true"] {{ background: {AMBER}; color: #111; border-color: {AMBER}; font-weight: 600; }}
QPushButton[accent="true"]:hover {{ background: #ffbb2e; }}
QPushButton[accent="true"]:disabled {{ background: {PANEL2}; color: {MUTED}; border-color: {BORDER}; }}
QPushButton[danger="true"] {{ border-color: {DANGER}; color: {DANGER}; }}
QPushButton[danger="true"]:hover {{ background: {DANGER}; color: #fff; }}
QPushButton[danger="true"]:disabled {{ border-color: {BORDER}; color: {MUTED}; background: {PANEL2}; }}
QPushButton[crumb="true"] {{ background: transparent; border: none; padding: 4px 6px; color: {MUTED}; }}
QPushButton[crumb="true"]:hover {{ color: {AMBER}; }}
QPushButton[crumb="current"] {{ background: transparent; border: none; padding: 4px 6px; color: {TEXT}; font-weight: 600; }}
QLineEdit {{ background: {PANEL2}; border: 1px solid {BORDER}; border-radius: 6px; padding: 6px 10px; }}
QLineEdit:focus {{ border-color: {TEAL}; }}
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 8px; background: {PANEL}; top: -1px; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{ background: transparent; color: {MUTED}; padding: 8px 14px; margin-right: 2px;
  border: none; border-bottom: 2px solid transparent; font-size: 12px; letter-spacing: 1px; }}
QTabBar::tab:selected {{ color: {AMBER}; border-bottom: 2px solid {AMBER}; }}
QTabBar::tab:hover {{ color: {TEXT}; }}
QTreeWidget {{ background: {PANEL}; border: none; outline: 0; alternate-background-color: {PANEL}; }}
QTreeWidget::item {{ padding: 3px 2px; border: none; }}
QTreeWidget::item:selected {{ background: {PANEL2}; color: {TEXT}; }}
QTreeWidget::item:hover {{ background: {PANEL2}; }}
QHeaderView::section {{ background: {PANEL}; color: {MUTED}; border: none; border-bottom: 1px solid {BORDER};
  padding: 6px 4px; font-size: 11px; letter-spacing: 1px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {BORDER}; border-radius: 5px; min-height: 28px; }}
QScrollBar::handle:vertical:hover {{ background: {MUTED}; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle:horizontal {{ background: {BORDER}; border-radius: 5px; min-width: 28px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: {PANEL2}; color: {AMBER}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 4px 6px; }}
QToolTip {{ background: {PANEL2}; color: {TEXT}; border: 1px solid {BORDER}; padding: 4px; }}
QMessageBox {{ background: {PANEL}; }}
QStatusBar {{ background: {PANEL}; color: {MUTED}; border-top: 1px solid {BORDER}; }}
QStatusBar::item {{ border: none; }}
QSplitter::handle {{ background: {BG}; }}
"""
