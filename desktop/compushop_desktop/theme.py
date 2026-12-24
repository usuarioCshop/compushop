"""Application look and feel."""

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

PRIMARY = "#1f6feb"
PRIMARY_DARK = "#1657bd"
DANGER = "#dc2626"
SUCCESS = "#16a34a"
WARNING = "#d97706"
BG = "#f3f6fb"
SURFACE = "#ffffff"
BORDER = "#dfe6f0"
TEXT = "#0f172a"
MUTED = "#64748b"

STYLESHEET = f"""
* {{ font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif; font-size: 13px; }}
QMainWindow, QDialog {{ background: {BG}; }}
QWidget#Sidebar {{ background: #0f1b2d; }}
QWidget#Sidebar QLabel {{ color: #cbd5e1; }}
QWidget#Sidebar QLabel#Brand {{ color: white; font-size: 18px; font-weight: 800; }}
QWidget#Sidebar QLabel#UserInfo {{ color: #94a3b8; font-size: 12px; }}
QListWidget#Nav {{ background: transparent; border: none; outline: none; }}
QListWidget#Nav::item {{ color: #cbd5e1; padding: 10px 14px; border-radius: 10px; margin: 2px 8px; }}
QListWidget#Nav::item:selected {{ background: {PRIMARY}; color: white; font-weight: 700; }}
QListWidget#Nav::item:hover:!selected {{ background: #1c2b44; }}
QWidget#Content, QScrollArea {{ background: {BG}; }}
QScrollArea {{ border: none; }}
QLabel#PageTitle {{ font-size: 22px; font-weight: 800; color: {TEXT}; }}
QLabel#PageSubtitle {{ color: {MUTED}; }}
QLabel#SectionTitle {{ font-size: 15px; font-weight: 700; color: {TEXT}; }}
QLabel#Muted {{ color: {MUTED}; }}
QFrame#Card {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px; }}
QFrame#StatCard {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 14px; }}
QLabel#StatLabel {{ color: {MUTED}; font-weight: 600; }}
QLabel#StatValue {{ font-size: 24px; font-weight: 800; color: {TEXT}; }}
QPushButton {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 9px; padding: 7px 14px; color: {TEXT}; }}
QPushButton:hover {{ background: #eef4ff; border-color: #b9d2ff; }}
QPushButton:disabled {{ color: #94a3b8; background: #f1f5f9; }}
QPushButton#Primary {{ background: {PRIMARY}; border-color: {PRIMARY}; color: white; font-weight: 700; }}
QPushButton#Primary:hover {{ background: {PRIMARY_DARK}; }}
QPushButton#Danger {{ background: {DANGER}; border-color: {DANGER}; color: white; font-weight: 700; }}
QPushButton#Success {{ background: {SUCCESS}; border-color: {SUCCESS}; color: white; font-weight: 700; }}
QPushButton#Warning {{ background: {WARNING}; border-color: {WARNING}; color: white; font-weight: 700; }}
QPushButton#Ghost {{ background: transparent; border: none; color: {PRIMARY}; padding: 4px 8px; }}
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QDateTimeEdit, QTimeEdit {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 8px; padding: 6px 9px; color: {TEXT};
    min-height: 18px;
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {{
    border-color: {PRIMARY};
}}
QComboBox::drop-down {{ border: none; width: 22px; }}
QTableWidget, QTableView {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 10px; gridline-color: #eef2f8;
    alternate-background-color: #f8fafc; selection-background-color: #dbeafe; selection-color: {TEXT};
}}
QHeaderView::section {{
    background: #f1f5fb; color: {MUTED}; font-weight: 700; padding: 8px; border: none;
    border-bottom: 1px solid {BORDER};
}}
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 10px; background: {SURFACE}; top: -1px; }}
QTabBar::tab {{ padding: 8px 16px; margin-right: 4px; border-radius: 8px 8px 0 0; background: #e8eef8; color: {MUTED}; }}
QTabBar::tab:selected {{ background: {SURFACE}; color: {PRIMARY}; font-weight: 700; border: 1px solid {BORDER}; border-bottom: none; }}
QCheckBox {{ spacing: 6px; }}
QStatusBar {{ background: {SURFACE}; border-top: 1px solid {BORDER}; color: {MUTED}; }}
QGroupBox {{ border: 1px solid {BORDER}; border-radius: 10px; margin-top: 14px; padding-top: 10px; background: {SURFACE}; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 12px; padding: 0 4px; color: {MUTED}; font-weight: 700; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar::handle:vertical {{ background: #cbd5e1; border-radius: 5px; min-height: 30px; }}
"""


def apply_theme(app: QApplication):
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(BG))
    palette.setColor(QPalette.WindowText, QColor(TEXT))
    palette.setColor(QPalette.Base, QColor(SURFACE))
    palette.setColor(QPalette.AlternateBase, QColor("#f8fafc"))
    palette.setColor(QPalette.Text, QColor(TEXT))
    palette.setColor(QPalette.Button, QColor(SURFACE))
    palette.setColor(QPalette.ButtonText, QColor(TEXT))
    palette.setColor(QPalette.Highlight, QColor(PRIMARY))
    palette.setColor(QPalette.HighlightedText, QColor("white"))
    app.setPalette(palette)
    app.setStyleSheet(STYLESHEET)
