"""Shared widgets and helpers."""

from __future__ import annotations

from datetime import datetime
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor
from PySide6.QtWidgets import (
    QApplication, QComboBox, QFrame, QHBoxLayout, QHeaderView, QLabel, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .api import ApiError


def run_call(parent, fn: Callable, *, wait: bool = True, success_message: str | None = None):
    """Run an API call, showing a busy cursor and friendly error dialog."""
    if wait:
        QApplication.setOverrideCursor(QCursor(Qt.WaitCursor))
    try:
        result = fn()
    except ApiError as exc:
        if wait:
            QApplication.restoreOverrideCursor()
        QMessageBox.warning(parent, "Error", exc.message)
        return None
    except Exception as exc:  # pragma: no cover - defensive
        if wait:
            QApplication.restoreOverrideCursor()
        QMessageBox.warning(parent, "Error inesperado", str(exc))
        return None
    if wait:
        QApplication.restoreOverrideCursor()
    if success_message:
        window = parent.window()
        if hasattr(window, "set_status"):
            window.set_status(success_message)
    return result


def confirm(parent, text: str, title: str = "Confirmar") -> bool:
    answer = QMessageBox.question(
        parent, title, text, QMessageBox.Yes | QMessageBox.No, QMessageBox.No
    )
    return answer == QMessageBox.Yes


def warn(parent, text: str, title: str = "Aviso"):
    QMessageBox.information(parent, title, text)


def info(parent, text: str, title: str = "Listo"):
    QMessageBox.information(parent, title, text)


def money(value, decimals: int = 0) -> str:
    try:
        number = float(value or 0)
    except (TypeError, ValueError):
        number = 0.0
    formatted = f"{number:,.{decimals}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"$ {formatted}"


def fmt_date(value, with_time: bool = False) -> str:
    if not value:
        return "—"
    text = str(value)
    if len(text) >= 10 and text[4] == "-" and text[7] == "-":
        if not with_time:
            return f"{text[8:10]}/{text[5:7]}/{text[0:4]}"
        if "T" in text:
            try:
                dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
                return dt.astimezone().strftime("%d/%m/%Y %H:%M")
            except ValueError:
                pass
        date_part = text[:10]
        return f"{date_part[8:10]}/{date_part[5:7]}/{date_part[0:4]}"
    return text


def to_number(value, default=0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return default


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = ""):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        label = QLabel(title)
        label.setObjectName("PageTitle")
        layout.addWidget(label)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("PageSubtitle")
            layout.addWidget(sub)


class Card(QFrame):
    def __init__(self, layout_type=QVBoxLayout, margins=(16, 16, 16, 16), spacing=10):
        super().__init__()
        self.setObjectName("Card")
        self.body = layout_type(self)
        self.body.setContentsMargins(*margins)
        self.body.setSpacing(spacing)


class StatCard(QFrame):
    def __init__(self, label: str, value_text: str = "—", note: str = ""):
        super().__init__()
        self.setObjectName("StatCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)
        row = QHBoxLayout()
        self.label = QLabel(label)
        self.label.setObjectName("StatLabel")
        row.addWidget(self.label)
        row.addStretch()
        self.note = QLabel(note)
        self.note.setObjectName("Muted")
        row.addWidget(self.note)
        layout.addLayout(row)
        self.value = QLabel(value_text)
        self.value.setObjectName("StatValue")
        layout.addWidget(self.value)

    def set_value(self, value_text: str, note: str | None = None):
        self.value.setText(str(value_text))
        if note is not None:
            self.note.setText(note)


def stat_row(cards: list[StatCard]) -> QWidget:
    container = QWidget()
    layout = QHBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(12)
    for card in cards:
        layout.addWidget(card, 1)
    return container


def make_table(headers: list[str], *, stretch_col: int | None = None) -> QTableWidget:
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setAlternatingRowColors(True)
    table.setSelectionBehavior(QTableWidget.SelectRows)
    table.setSelectionMode(QTableWidget.SingleSelection)
    table.setEditTriggers(QTableWidget.NoEditTriggers)
    table.verticalHeader().setVisible(False)
    table.verticalHeader().setDefaultSectionSize(34)
    header = table.horizontalHeader()
    header.setStretchLastSection(True)
    header.setSectionResizeMode(QHeaderView.Interactive)
    if stretch_col is not None:
        header.setSectionResizeMode(stretch_col, QHeaderView.Stretch)
    return table


def set_table_rows(table: QTableWidget, rows: list[list], payloads: list | None = None):
    table.setRowCount(0)
    for index, row in enumerate(rows):
        table.insertRow(index)
        for col, value in enumerate(row):
            item = QTableWidgetItem("" if value is None else str(value))
            if col == 0 and payloads is not None:
                item.setData(Qt.UserRole, payloads[index])
            table.setItem(index, col, item)
    if rows:
        table.selectRow(0)


def selected_payload(table: QTableWidget):
    row = table.currentRow()
    if row < 0:
        return None
    item = table.item(row, 0)
    return item.data(Qt.UserRole) if item else None


def fill_combo(combo: QComboBox, items: list[dict], label_key: str, value_key: str, *,
               empty_label: str | None = None, select_value=None):
    combo.clear()
    if empty_label is not None:
        combo.addItem(empty_label, None)
    for entry in items:
        combo.addItem(str(entry.get(label_key, "")), entry.get(value_key))
    if select_value is not None:
        combo.setCurrentIndex(combo.findData(select_value))


def button(text: str, *, style: str | None = None, on_click=None) -> QPushButton:
    btn = QPushButton(text)
    if style:
        btn.setObjectName(style)
    if on_click:
        btn.clicked.connect(on_click)
    return btn


def hbox(*widgets, spacing: int = 8) -> QWidget:
    container = QWidget()
    layout = QHBoxLayout(container)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(spacing)
    for widget in widgets:
        if widget is None:
            layout.addStretch()
        else:
            layout.addWidget(widget)
    return container


def scroll_wrap(widget: QWidget):
    from PySide6.QtWidgets import QScrollArea
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(widget)
    return area
