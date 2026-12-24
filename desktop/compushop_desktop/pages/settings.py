"""Store, email and fiscal settings page."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QScrollArea,
    QTabWidget, QVBoxLayout, QWidget,
)

from ..widgets import Card, PageHeader, button, run_call

SECTIONS = [
    ("Tienda", [
        ("store_name", "Nombre de la tienda"),
        ("store_phone", "Teléfono"),
        ("store_address", "Domicilio"),
        ("store_email", "Email"),
    ]),
    ("Email / SMTP", [
        ("smtp_host", "Host SMTP"),
        ("smtp_port", "Puerto SMTP"),
        ("smtp_user", "Usuario SMTP"),
        ("smtp_pass", "Contraseña SMTP"),
        ("smtp_from", "Remitente (From)"),
        ("contact_to", "Destinatario de contacto"),
    ]),
    ("Fiscal (emisor)", [
        ("emisor_razon_social", "Razón social"),
        ("emisor_nombre_fantasia", "Nombre de fantasía"),
        ("emisor_cuit", "CUIT"),
        ("emisor_domicilio", "Domicilio"),
        ("emisor_condicion_iva", "Condición IVA"),
        ("emisor_iibb", "IIBB"),
        ("emisor_inicio_actividades", "Inicio de actividades"),
        ("emisor_telefono", "Teléfono"),
        ("emisor_email", "Email"),
        ("emisor_logo", "Logo (URL)"),
    ]),
    ("Cotización y márgenes", [
        ("usd_rate", "Valor 1 USD (ARS)"),
        ("iibb_percent", "IIBB (%)"),
    ]),
]


class SettingsPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.inputs: dict[str, QLineEdit] = {}
        self.settings: dict = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Configuración", "Datos del negocio, email y facturación."))
        top.addStretch()
        top.addWidget(button("Recargar", on_click=self.refresh))
        top.addWidget(button("Guardar cambios", style="Primary", on_click=self._save))
        layout.addLayout(top)

        self.tabs = QTabWidget()
        for section_name, fields in SECTIONS:
            page = QWidget()
            page_layout = QVBoxLayout(page)
            page_layout.setContentsMargins(16, 16, 16, 16)
            form = QFormLayout()
            form.setSpacing(10)
            for key, label in fields:
                line = QLineEdit()
                if key == "smtp_pass":
                    line.setEchoMode(QLineEdit.Password)
                    line.setPlaceholderText("Dejar vacío para no cambiar")
                self.inputs[key] = line
                form.addRow(label, line)
            page_layout.addLayout(form)
            if section_name == "Fiscal (emisor)":
                logo_row = QHBoxLayout()
                logo_row.addWidget(button("Subir logo", on_click=self._upload_logo))
                logo_row.addStretch()
                page_layout.addLayout(logo_row)
            page_layout.addStretch()
            self.tabs.addTab(page, section_name)
        layout.addWidget(self.tabs, 1)

        self.hint = QLabel("Los cambios se aplican a la tienda, el email y los comprobantes.")
        self.hint.setObjectName("Muted")
        layout.addWidget(self.hint)

    def refresh(self):
        data = run_call(self, lambda: self.api.get("/settings"))
        if data is None:
            return
        self.settings = data.get("settings") or {}
        for key, line in self.inputs.items():
            if key == "smtp_pass":
                line.clear()
            else:
                line.setText(str(self.settings.get(key, "") or ""))
        self.main.set_status("Configuración cargada")

    def _upload_logo(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar logo", "", "Imágenes (*.jpg *.jpeg *.png *.webp *.gif)")
        if not path:
            return
        result = run_call(self, lambda: self.api.upload("/upload", "image", path))
        if result:
            self.inputs["emisor_logo"].setText(result.get("url") or result.get("path") or "")

    def _save(self):
        payload = {}
        for key, line in self.inputs.items():
            value = line.text().strip()
            if key == "smtp_pass" and not value:
                continue
            payload[key] = value
        if not payload:
            QMessageBox.information(self, "Sin cambios", "No hay cambios para guardar.")
            return
        result = run_call(self, lambda: self.api.put("/settings", payload), success_message="Configuración guardada")
        if result is None:
            return
        self.refresh()
        self.main.set_status("Configuración guardada")
