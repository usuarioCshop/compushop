"""Services management page."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QLineEdit,
    QMessageBox, QTextEdit, QVBoxLayout, QWidget,
)

from ..widgets import (
    Card, PageHeader, button, confirm, make_table, money, run_call, selected_payload, set_table_rows,
    to_number,
)


class ServiceDialog(QDialog):
    def __init__(self, parent, api, service: dict | None):
        super().__init__(parent)
        self.api = api
        self.service = service or {}
        self.setWindowTitle("Editar servicio" if service else "Nuevo servicio")
        self.setMinimumWidth(520)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        form = QFormLayout()
        form.setSpacing(8)

        self.name_input = QLineEdit(self.service.get("name", ""))
        form.addRow("Nombre *", self.name_input)

        self.description_input = QTextEdit()
        self.description_input.setPlainText(self.service.get("description", "") or "")
        self.description_input.setFixedHeight(70)
        form.addRow("Descripción", self.description_input)

        price_row = QHBoxLayout()
        self.price_input = QLineEdit(str(self.service.get("price", 0) or 0))
        self.duration_input = QLineEdit(self.service.get("duration", "") or "")
        self.duration_input.setPlaceholderText("Ej: 1-2 horas")
        price_row.addWidget(self.price_input)
        price_row.addWidget(self.duration_input)
        form.addRow("Precio / Duración", price_row)

        image_row = QHBoxLayout()
        self.image_input = QLineEdit(self.service.get("image", "") or "")
        image_row.addWidget(self.image_input, 1)
        image_row.addWidget(button("Subir imagen", on_click=self._upload_image))
        form.addRow("Imagen", image_row)

        layout.addLayout(form)

        self.active_check = QCheckBox("Activo")
        self.active_check.setChecked(bool(self.service.get("is_active", True)))
        layout.addWidget(self.active_check)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.Save).setObjectName("Primary")
        buttons.button(QDialogButtonBox.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _upload_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar imagen", "", "Imágenes (*.jpg *.jpeg *.png *.webp *.gif)")
        if not path:
            return
        result = run_call(self, lambda: self.api.upload("/upload", "image", path))
        if result and (result.get("url") or result.get("path")):
            self.image_input.setText(result.get("url") or result.get("path"))

    def _save(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Falta el nombre", "El nombre del servicio es obligatorio.")
            return
        payload = {
            "name": name,
            "description": self.description_input.toPlainText().strip(),
            "price": to_number(self.price_input.text()),
            "duration": self.duration_input.text().strip(),
            "image": self.image_input.text().strip(),
            "is_active": self.active_check.isChecked(),
        }
        service_id = self.service.get("id")
        if service_id:
            result = run_call(self, lambda: self.api.put(f"/services/{service_id}", payload))
        else:
            result = run_call(self, lambda: self.api.post("/services", payload))
        if result is not None:
            self.accept()


class ServicesPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.services: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Servicios", "Lo que ofrecés, con precio y estado visible."))
        top.addStretch()
        top.addWidget(button("Nuevo servicio", style="Primary", on_click=self._create))
        layout.addLayout(top)

        self.table = make_table(["Nombre", "Duración", "Precio", "Estado"], stretch_col=0)
        self.table.doubleClicked.connect(lambda *_: self._edit())
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button("Editar", on_click=self._edit))
        actions.addWidget(button("Eliminar", style="Danger", on_click=self._delete))
        layout.addLayout(actions)

    def refresh(self):
        data = run_call(self, lambda: self.api.get("/services", {"active": "all"}))
        if data is None:
            return
        self.services = data.get("services") or []
        rows = [[
            s.get("name", ""), s.get("duration") or "—", money(s.get("price")),
            "Activo" if s.get("is_active") else "Inactivo",
        ] for s in self.services]
        set_table_rows(self.table, rows, self.services)
        self.main.set_status(f"{len(self.services)} servicios cargados")

    def _create(self):
        if ServiceDialog(self, self.api, None).exec() == QDialog.Accepted:
            self.refresh()
            self.main.set_status("Servicio creado")

    def _edit(self):
        service = selected_payload(self.table)
        if not service:
            return
        if ServiceDialog(self, self.api, service).exec() == QDialog.Accepted:
            self.refresh()
            self.main.set_status("Servicio actualizado")

    def _delete(self):
        service = selected_payload(self.table)
        if not service:
            return
        if not confirm(self, f"¿Eliminar el servicio «{service.get('name', '')}»?"):
            return
        if run_call(self, lambda: self.api.delete(f"/services/{service.get('id')}")) is not None:
            self.refresh()
            self.main.set_status("Servicio eliminado")
