"""Contact messages page."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QDialog, QHBoxLayout, QLabel, QPlainTextEdit, QVBoxLayout, QWidget,
)

from ..widgets import (
    Card, PageHeader, button, fmt_date, make_table, run_call, selected_payload, set_table_rows,
)


class MessageDialog(QDialog):
    def __init__(self, parent, api, message: dict):
        super().__init__(parent)
        self.api = api
        self.message = message
        self.setWindowTitle("Mensaje de contacto")
        self.setMinimumSize(560, 420)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        header = QLabel(f"{message.get('name', '')} <{message.get('email', '')}>")
        header.setObjectName("SectionTitle")
        layout.addWidget(header)

        meta_parts = [f"Fecha: {fmt_date(message.get('created_at'), True)}"]
        if message.get("phone"):
            meta_parts.append(f"Teléfono: {message['phone']}")
        if message.get("subject"):
            meta_parts.append(f"Asunto: {message['subject']}")
        meta = QLabel(" · ".join(meta_parts))
        meta.setObjectName("Muted")
        meta.setWordWrap(True)
        layout.addWidget(meta)

        body = QPlainTextEdit()
        body.setReadOnly(True)
        body.setPlainText(message.get("message", "") or "")
        layout.addWidget(body, 1)

        row = QHBoxLayout()
        self.read_check = QCheckBox("Marcado como leído")
        self.read_check.setChecked(bool(message.get("is_read")))
        row.addWidget(self.read_check)
        row.addStretch()
        row.addWidget(button("Cerrar", on_click=self.accept))
        layout.addLayout(row)

        if not message.get("is_read"):
            self._mark_read()

    def _mark_read(self):
        result = run_call(self, lambda: self.api.put(f"/contact/{self.message.get('id')}/read"))
        if result is not None:
            self.message["is_read"] = True
            self.read_check.setChecked(True)


class MessagesPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.messages: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Mensajes", "Consultas recibidas desde el formulario de contacto."))
        top.addStretch()
        self.unread_check = QCheckBox("Solo sin leer")
        self.unread_check.stateChanged.connect(self.refresh)
        top.addWidget(self.unread_check)
        top.addWidget(button("Actualizar", on_click=self.refresh))
        layout.addLayout(top)

        self.table = make_table(
            ["Nombre", "Email", "Asunto", "Mensaje", "Estado", "Fecha"], stretch_col=3
        )
        self.table.doubleClicked.connect(lambda *_: self._open())
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button("Abrir mensaje", style="Primary", on_click=self._open))
        layout.addLayout(actions)

    def refresh(self):
        params = {"limit": 100}
        if self.unread_check.isChecked():
            params["unread"] = "true"
        data = run_call(self, lambda: self.api.get("/contact", params))
        if data is None:
            return
        self.messages = data.get("messages") or []
        rows = [[
            m.get("name", ""),
            m.get("email", ""),
            m.get("subject") or "—",
            " ".join((m.get("message") or "").split())[:80],
            "Leído" if m.get("is_read") else "Nuevo",
            fmt_date(m.get("created_at"), True),
        ] for m in self.messages]
        set_table_rows(self.table, rows, self.messages)
        self.main.set_status(f"{len(self.messages)} mensajes")

    def _open(self):
        message = selected_payload(self.table)
        if not message:
            return
        MessageDialog(self, self.api, message).exec()
        self.refresh()
