"""Technical service (servicio técnico) page: histórico, entrada, reparación e informes."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QDate, QDateTime, Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDateTimeEdit, QDialog, QFileDialog, QFormLayout, QGridLayout,
    QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QScrollArea,
    QTabWidget, QVBoxLayout, QWidget,
)

from ..widgets import (
    Card, PageHeader, StatCard, button, confirm, fmt_date, make_table, money, run_call,
    selected_payload, set_table_rows, stat_row, to_number,
)

STATUS_LABEL = {
    "pendiente": "Pendiente",
    "reparado": "Reparado",
    "entregado": "Entregado",
    "cancelado": "Cancelado",
    "facturado": "Facturado",
    "cobrado s/facturacion": "Cobrado s/facturación",
}
PAYMENT_LABEL = {"efectivo": "Efectivo", "transferencia": "Transferencia"}


def status_label(value) -> str:
    return STATUS_LABEL.get(value, (value or "").replace("_", " ").capitalize())


def _qdate(value) -> QDate:
    text = str(value or "")[:10]
    parsed = QDate.fromString(text, "yyyy-MM-dd")
    return parsed if parsed.isValid() else QDate.currentDate()


class RepairFormWidget(QWidget):
    """Reusable entrada form for creating or editing a repair ticket."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.api = page.api
        self.editing_id: int | None = None
        self.catalogs: dict[str, list[dict]] = {"article": [], "brand": [], "status": []}
        self.technicians: list[dict] = []

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        title_row = QHBoxLayout()
        self.title_label = QLabel("Nueva boleta de entrada")
        self.title_label.setObjectName("SectionTitle")
        title_row.addWidget(self.title_label)
        title_row.addStretch()
        self.cancel_edit_btn = button("Cancelar edición", on_click=self.reset)
        self.cancel_edit_btn.setVisible(False)
        title_row.addWidget(self.cancel_edit_btn)
        layout.addLayout(title_row)

        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(8)

        self.ticket_input = QLineEdit()
        grid.addWidget(QLabel("Nº de boleta"), 0, 0)
        grid.addWidget(self.ticket_input, 1, 0)

        self.received_input = QLineEdit()
        self.received_input.setReadOnly(True)
        grid.addWidget(QLabel("Fecha de recepción"), 0, 1)
        grid.addWidget(self.received_input, 1, 1)

        self.probable_date = QDateEdit()
        self.probable_date.setCalendarPopup(True)
        self.probable_date.setDisplayFormat("yyyy-MM-dd")
        self.probable_date.setDate(QDate.currentDate())
        grid.addWidget(QLabel("Fecha probable de reparación"), 0, 2)
        grid.addWidget(self.probable_date, 1, 2)

        self.status_combo = QComboBox()
        self.status_combo.setEditable(True)
        grid.addWidget(QLabel("Estado"), 0, 3)
        grid.addWidget(self.status_combo, 1, 3)

        self.client_name = QLineEdit()
        grid.addWidget(QLabel("Cliente *"), 2, 0)
        grid.addWidget(self.client_name, 3, 0)

        self.client_address = QLineEdit()
        grid.addWidget(QLabel("Domicilio"), 2, 1)
        grid.addWidget(self.client_address, 3, 1)

        self.client_id = QLineEdit()
        grid.addWidget(QLabel("DNI / ID"), 2, 2)
        grid.addWidget(self.client_id, 3, 2)

        self.client_phone = QLineEdit()
        grid.addWidget(QLabel("Teléfono"), 2, 3)
        grid.addWidget(self.client_phone, 3, 3)

        self.client_email = QLineEdit()
        grid.addWidget(QLabel("Email"), 4, 0)
        grid.addWidget(self.client_email, 5, 0)

        self.article_combo = QComboBox()
        self.article_combo.setEditable(True)
        grid.addWidget(QLabel("Artículo"), 4, 1)
        grid.addWidget(self.article_combo, 5, 1)

        self.brand_combo = QComboBox()
        self.brand_combo.setEditable(True)
        grid.addWidget(QLabel("Marca"), 4, 2)
        grid.addWidget(self.brand_combo, 5, 2)

        self.model_input = QLineEdit()
        grid.addWidget(QLabel("Modelo"), 4, 3)
        grid.addWidget(self.model_input, 5, 3)

        self.serial_input = QLineEdit()
        grid.addWidget(QLabel("Nº de serie"), 6, 0)
        grid.addWidget(self.serial_input, 7, 0)

        self.technician_combo = QComboBox()
        grid.addWidget(QLabel("Técnico asignado"), 6, 1)
        grid.addWidget(self.technician_combo, 7, 1)

        self.image_input = QLineEdit()
        self.image_input.setPlaceholderText("URL de la imagen del equipo")
        grid.addWidget(QLabel("Imagen del equipo"), 6, 2)
        image_row = QHBoxLayout()
        image_row.addWidget(self.image_input, 1)
        image_row.addWidget(button("Subir", on_click=self._upload_image))
        image_wrap = QWidget()
        image_wrap.setLayout(image_row)
        image_row.setContentsMargins(0, 0, 0, 0)
        grid.addWidget(image_wrap, 7, 2)

        catalog_row = QHBoxLayout()
        catalog_row.addWidget(button("+ Artículo", on_click=lambda: self._add_catalog("article")))
        catalog_row.addWidget(button("+ Marca", on_click=lambda: self._add_catalog("brand")))
        catalog_row.addWidget(button("+ Estado", on_click=lambda: self._add_catalog("status")))
        catalog_row.addWidget(button("+ Técnico", on_click=self._add_technician))
        catalog_row.addStretch()
        catalog_wrap = QWidget()
        catalog_wrap.setLayout(catalog_row)
        catalog_row.setContentsMargins(0, 0, 0, 0)
        grid.addWidget(catalog_wrap, 8, 0, 1, 4)

        layout.addLayout(grid)

        layout.addWidget(QLabel("Daño reportado *"))
        self.damage_input = QPlainTextEdit()
        self.damage_input.setFixedHeight(64)
        layout.addWidget(self.damage_input)

        layout.addWidget(QLabel("Notas"))
        self.notes_input = QPlainTextEdit()
        self.notes_input.setFixedHeight(52)
        layout.addWidget(self.notes_input)

        actions = QHBoxLayout()
        actions.addStretch()
        self.delete_btn = button("Eliminar boleta", style="Danger", on_click=self._delete)
        self.delete_btn.setVisible(False)
        actions.addWidget(self.delete_btn)
        actions.addWidget(button("Guardar boleta", style="Primary", on_click=self._save))
        layout.addLayout(actions)
        layout.addStretch()

    # ------------------------------------------------------------- loading
    def load_catalogs(self):
        for key in ("article", "brand", "status"):
            data = run_call(self, lambda k=key: self.api.get(f"/repair-catalogs/{k}"))
            if data is not None:
                self.catalogs[key] = data.get("items") or []
        data = run_call(self, lambda: self.api.get("/technical-repairs/technicians"))
        if data is not None:
            self.technicians = data.get("technicians") or []
        self._fill_combos()

    def _fill_combos(self):
        current_status = self.status_combo.currentText()
        self.status_combo.clear()
        statuses = [item["name"] for item in self.catalogs["status"]] or ["pendiente", "reparado", "entregado", "cancelado"]
        for item in statuses:
            self.status_combo.addItem(status_label(item), item)
        idx = self.status_combo.findData(current_status)
        if idx >= 0:
            self.status_combo.setCurrentIndex(idx)
        if not self.status_combo.currentText():
            self.status_combo.setCurrentIndex(0)

        for key, combo in (("article", self.article_combo), ("brand", self.brand_combo)):
            current = combo.currentText()
            combo.clear()
            for item in self.catalogs[key]:
                combo.addItem(item.get("name", ""), item.get("name", ""))
            combo.setCurrentText(current)

        current_tech = self.technician_combo.currentData()
        self.technician_combo.clear()
        self.technician_combo.addItem("Sin asignar", None)
        for tech in self.technicians:
            self.technician_combo.addItem(tech.get("name", ""), tech.get("id"))
        if current_tech is not None:
            idx = self.technician_combo.findData(current_tech)
            if idx >= 0:
                self.technician_combo.setCurrentIndex(idx)

    def load_next_ticket(self):
        data = run_call(self, lambda: self.api.get("/technical-repairs/next-ticket"))
        if data is not None and not self.editing_id:
            self.ticket_input.setText(str(data.get("ticket_number", "")))

    def load_repair(self, repair: dict):
        self.editing_id = repair.get("id")
        self.title_label.setText(f"Editar boleta {repair.get('ticket_number', '')}")
        self.ticket_input.setText(repair.get("ticket_number") or "")
        self.received_input.setText(fmt_date(repair.get("received_at"), True))
        self.probable_date.setDate(_qdate(repair.get("probable_repair_date")))
        status = repair.get("status") or "pendiente"
        idx = self.status_combo.findData(status)
        if idx < 0:
            self.status_combo.addItem(status_label(status), status)
            idx = self.status_combo.count() - 1
        self.status_combo.setCurrentIndex(idx)
        self.client_name.setText(repair.get("client_name") or "")
        self.client_address.setText(repair.get("client_address") or "")
        self.client_id.setText(repair.get("client_id") or "")
        self.client_phone.setText(repair.get("client_phone") or "")
        self.client_email.setText(repair.get("client_email") or "")
        self.article_combo.setCurrentText(repair.get("article") or "")
        self.brand_combo.setCurrentText(repair.get("brand") or "")
        self.model_input.setText(repair.get("model") or "")
        self.serial_input.setText(repair.get("serial_number") or "")
        tech_id = repair.get("assigned_to")
        tech_idx = self.technician_combo.findData(tech_id) if tech_id is not None else 0
        self.technician_combo.setCurrentIndex(max(tech_idx, 0))
        self.image_input.setText(repair.get("image_url") or "")
        self.damage_input.setPlainText(repair.get("damage_reported") or "")
        self.notes_input.setPlainText(repair.get("notes") or "")
        self.delete_btn.setVisible(True)
        self.cancel_edit_btn.setVisible(True)

    def reset(self):
        self.editing_id = None
        self.title_label.setText("Nueva boleta de entrada")
        self.ticket_input.clear()
        self.received_input.setText(datetime.now().strftime("%d/%m/%Y %H:%M"))
        self.probable_date.setDate(QDate.currentDate())
        if self.status_combo.count():
            self.status_combo.setCurrentIndex(0)
        for field in (self.client_name, self.client_address, self.client_id, self.client_phone,
                      self.client_email, self.model_input, self.serial_input, self.image_input):
            field.clear()
        self.article_combo.setCurrentText("")
        self.brand_combo.setCurrentText("")
        if self.technician_combo.count():
            self.technician_combo.setCurrentIndex(0)
        self.damage_input.clear()
        self.notes_input.clear()
        self.delete_btn.setVisible(False)
        self.cancel_edit_btn.setVisible(False)
        self.load_next_ticket()

    # ------------------------------------------------------------- actions
    def _upload_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar imagen", "", "Imágenes (*.jpg *.jpeg *.png *.webp *.gif)")
        if not path:
            return
        result = run_call(self, lambda: self.api.upload("/upload/repair-image", "image", path))
        if result:
            self.image_input.setText(result.get("url") or result.get("path") or "")

    def _add_catalog(self, catalog_type: str):
        name, ok = QInputDialog.getText(self, "Agregar al catálogo", "Nombre:")
        if not ok or not name.strip():
            return
        result = run_call(self, lambda: self.api.post(f"/repair-catalogs/{catalog_type}", {"name": name.strip()}))
        if result is None:
            return
        self.load_catalogs()
        if catalog_type == "article":
            self.article_combo.setCurrentText(name.strip())
        elif catalog_type == "brand":
            self.brand_combo.setCurrentText(name.strip())
        elif catalog_type == "status":
            idx = self.status_combo.findData(name.strip())
            if idx >= 0:
                self.status_combo.setCurrentIndex(idx)

    def _add_technician(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Nuevo técnico")
        dialog.setMinimumWidth(420)
        dialog.setModal(True)
        v = QVBoxLayout(dialog)
        form = QFormLayout()
        name_input = QLineEdit()
        email_input = QLineEdit()
        password_input = QLineEdit()
        password_input.setEchoMode(QLineEdit.Password)
        dni_input = QLineEdit()
        phone_input = QLineEdit()
        form.addRow("Nombre *", name_input)
        form.addRow("Email *", email_input)
        form.addRow("Contraseña * (mín. 8)", password_input)
        form.addRow("DNI", dni_input)
        form.addRow("Teléfono", phone_input)
        v.addLayout(form)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("Cancelar", on_click=dialog.reject))
        row.addWidget(button("Crear técnico", style="Primary", on_click=dialog.accept))
        v.addLayout(row)
        if dialog.exec() != QDialog.Accepted:
            return
        payload = {
            "name": name_input.text().strip(),
            "email": email_input.text().strip(),
            "password": password_input.text(),
            "dni": dni_input.text().strip() or None,
            "phone": phone_input.text().strip() or None,
        }
        if run_call(self, lambda: self.api.post("/technical-repairs/technicians", payload)) is not None:
            self.load_catalogs()
            self.page.refresh()

    def _save(self):
        client_name = self.client_name.text().strip()
        damage = self.damage_input.toPlainText().strip()
        if len(client_name) < 2:
            QMessageBox.warning(self, "Falta el cliente", "El nombre del cliente debe tener al menos 2 caracteres.")
            return
        if len(damage) < 3:
            QMessageBox.warning(self, "Falta el daño reportado", "Describí el daño reportado (mínimo 3 caracteres).")
            return
        payload = {
            "ticket_number": self.ticket_input.text().strip() or None,
            "status": self.status_combo.currentData() or self.status_combo.currentText().strip() or "pendiente",
            "client_name": client_name,
            "client_address": self.client_address.text().strip(),
            "client_id": self.client_id.text().strip(),
            "client_email": self.client_email.text().strip(),
            "client_phone": self.client_phone.text().strip(),
            "article": self.article_combo.currentText().strip(),
            "brand": self.brand_combo.currentText().strip(),
            "model": self.model_input.text().strip(),
            "serial_number": self.serial_input.text().strip(),
            "damage_reported": damage,
            "notes": self.notes_input.toPlainText().strip(),
            "image_url": self.image_input.text().strip(),
            "probable_repair_date": self.probable_date.date().toString("yyyy-MM-dd"),
            "assigned_to": self.technician_combo.currentData(),
        }
        if self.editing_id:
            result = run_call(self, lambda: self.api.put(f"/technical-repairs/{self.editing_id}", payload))
            if result is not None:
                self.page.refresh()
                self.page.set_status("Boleta actualizada")
        else:
            result = run_call(self, lambda: self.api.post("/technical-repairs", payload))
            if result is not None:
                created = (result.get("repair") or {}) if isinstance(result, dict) else {}
                self.page.refresh()
                self.page.set_status("Boleta creada")
                self.reset()
                if created.get("id"):
                    self.page.download_receipt(created["id"], "intake")

    def _delete(self):
        if not self.editing_id:
            return
        if not confirm(self, "¿Eliminar esta orden de reparación? Se restaurarán los repuestos al stock."):
            return
        if run_call(self, lambda: self.api.delete(f"/technical-repairs/{self.editing_id}")) is not None:
            self.reset()
            self.page.refresh()
            self.page.set_status("Boleta eliminada")


class PartsDialog(QDialog):
    def __init__(self, parent, api):
        super().__init__(parent)
        self.api = api
        self.products: list[dict] = []
        self.setWindowTitle("Agregar repuesto")
        self.setMinimumWidth(520)
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(8)
        row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre o marca...")
        self.search_input.returnPressed.connect(self._search)
        row.addWidget(self.search_input, 1)
        row.addWidget(button("Buscar", on_click=self._search))
        layout.addLayout(row)
        self.table = make_table(["Producto", "Marca", "Stock", "Precio"], stretch_col=0)
        self.table.doubleClicked.connect(lambda *_: self._pick())
        layout.addWidget(self.table, 1)
        form = QFormLayout()
        self.qty_input = QLineEdit("1")
        self.price_input = QLineEdit("")
        self.price_input.setPlaceholderText("Precio unitario (opcional)")
        form.addRow("Cantidad", self.qty_input)
        form.addRow("Precio unitario", self.price_input)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(button("Cancelar", on_click=self.reject))
        buttons.addWidget(button("Agregar", style="Primary", on_click=self._pick))
        layout.addLayout(buttons)
        self._search()

    def _search(self):
        params = {}
        if self.search_input.text().strip():
            params["search"] = self.search_input.text().strip()
        data = run_call(self, lambda: self.api.get("/technical-repairs/parts-catalog", params))
        if data is None:
            return
        self.products = data.get("products") or []
        rows = [[p.get("name", ""), p.get("brand") or "—", p.get("stock", 0), money(p.get("price"))] for p in self.products]
        set_table_rows(self.table, rows, self.products)

    def _pick(self):
        product = selected_payload(self.table)
        if not product:
            QMessageBox.warning(self, "Seleccioná un repuesto", "Elegí un producto de la lista.")
            return
        quantity = int(to_number(self.qty_input.text(), 0))
        if quantity <= 0:
            QMessageBox.warning(self, "Cantidad inválida", "La cantidad debe ser mayor a 0.")
            return
        price_text = self.price_input.text().strip()
        entry = {
            "product_id": product.get("id"),
            "product_name": product.get("name", ""),
            "product_stock": product.get("stock", 0),
            "quantity": quantity,
            "unit_price": to_number(price_text, to_number(product.get("price"))) if price_text else to_number(product.get("price")),
        }
        self.selected_part = entry
        self.accept()


class RepairWorkWidget(QWidget):
    """Resolución de reparaciones activas: diagnóstico, repuestos, mano de obra y estado."""

    def __init__(self, page):
        super().__init__()
        self.page = page
        self.api = page.api
        self.repairs: list[dict] = []
        self.selected_id: int | None = None
        self.current: dict | None = None
        self.parts: list[dict] = []
        self.statuses: list[str] = ["pendiente", "reparado", "entregado", "cancelado"]
        self.technicians: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        left = QVBoxLayout()
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar boleta activa...")
        self.search_input.textChanged.connect(self._apply_filter)
        search_row.addWidget(self.search_input, 1)
        search_row.addWidget(button("Recargar", on_click=self.refresh))
        left.addLayout(search_row)
        self.list_table = make_table(["Boleta", "Cliente", "Artículo", "Estado"], stretch_col=1)
        self.list_table.itemSelectionChanged.connect(self._on_select)
        left.addWidget(self.list_table, 1)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(8)

        self.detail_title = QLabel("Seleccioná una boleta activa")
        self.detail_title.setObjectName("SectionTitle")
        right_layout.addWidget(self.detail_title)

        form_grid = QGridLayout()
        form_grid.setHorizontalSpacing(12)
        form_grid.setVerticalSpacing(6)
        self.status_combo = QComboBox()
        self.tech_combo = QComboBox()
        self.delivered_check = QCheckBox("Marcar como entregado")
        self.delivered_input = QDateTimeEdit()
        self.delivered_input.setCalendarPopup(True)
        self.delivered_input.setDisplayFormat("yyyy-MM-dd HH:mm")
        self.payment_combo = QComboBox()
        self.payment_combo.addItem("Seleccionar forma de cobro", None)
        for key in ("efectivo", "transferencia"):
            self.payment_combo.addItem(PAYMENT_LABEL[key], key)
        form_grid.addWidget(QLabel("Estado"), 0, 0)
        form_grid.addWidget(self.status_combo, 1, 0)
        form_grid.addWidget(QLabel("Técnico asignado"), 0, 1)
        form_grid.addWidget(self.tech_combo, 1, 1)
        form_grid.addWidget(QLabel("Entrega"), 0, 2)
        form_grid.addWidget(self.delivered_check, 1, 2)
        form_grid.addWidget(QLabel("Fecha de entrega"), 0, 3)
        form_grid.addWidget(self.delivered_input, 1, 3)
        right_layout.addLayout(form_grid)
        self.payment_row = QWidget()
        payment_layout = QHBoxLayout(self.payment_row)
        payment_layout.setContentsMargins(0, 0, 0, 0)
        payment_layout.addWidget(QLabel("Forma de cobro (sin factura):"))
        payment_layout.addWidget(self.payment_combo, 1)
        payment_layout.addStretch()
        self.payment_row.setVisible(False)
        right_layout.addWidget(self.payment_row)

        right_layout.addWidget(QLabel("Diagnóstico"))
        self.diagnosis_input = QPlainTextEdit()
        self.diagnosis_input.setFixedHeight(60)
        right_layout.addWidget(self.diagnosis_input)
        right_layout.addWidget(QLabel("Notas"))
        self.notes_input = QPlainTextEdit()
        self.notes_input.setFixedHeight(48)
        right_layout.addWidget(self.notes_input)

        parts_header = QHBoxLayout()
        parts_header.addWidget(QLabel("Repuestos"))
        parts_header.addStretch()
        self.add_part_btn = button("Agregar repuesto", on_click=self._add_part)
        self.remove_part_btn = button("Quitar seleccionado", on_click=self._remove_part)
        parts_header.addWidget(self.add_part_btn)
        parts_header.addWidget(self.remove_part_btn)
        right_layout.addLayout(parts_header)
        self.parts_table = make_table(["Repuesto", "Cantidad", "Precio unit.", "Subtotal"], stretch_col=0)
        self.parts_table.setMaximumHeight(150)
        right_layout.addWidget(self.parts_table)

        labor_row = QHBoxLayout()
        self.labor_input = QLineEdit("0")
        self.labor_iva_check = QCheckBox("Agregar IVA")
        self.labor_iva_rate = QLineEdit("21")
        self.labor_iva_rate.setFixedWidth(60)
        labor_row.addWidget(QLabel("Mano de obra:"))
        labor_row.addWidget(self.labor_input)
        labor_row.addWidget(self.labor_iva_check)
        labor_row.addWidget(self.labor_iva_rate)
        labor_row.addWidget(QLabel("%"))
        labor_row.addStretch()
        right_layout.addLayout(labor_row)

        self.total_label = QLabel("Total: —")
        self.total_label.setObjectName("SectionTitle")
        right_layout.addWidget(self.total_label)

        save_row = QHBoxLayout()
        save_row.addStretch()
        save_row.addWidget(button("Guardar reparación", style="Primary", on_click=self._save))
        right_layout.addLayout(save_row)
        right_layout.addStretch()

        split = QHBoxLayout()
        split.addLayout(left, 1)
        split.addWidget(right, 2)
        layout.addLayout(split)

        for field in (self.labor_input, self.labor_iva_rate):
            field.textChanged.connect(self._update_total)
        self.labor_iva_check.stateChanged.connect(self._update_total)
        self.status_combo.currentIndexChanged.connect(self._on_status_changed)

        self._set_enabled(False)

    def _set_enabled(self, enabled: bool):
        for widget in (self.status_combo, self.tech_combo, self.delivered_check, self.delivered_input,
                       self.diagnosis_input, self.notes_input, self.add_part_btn, self.remove_part_btn,
                       self.parts_table, self.labor_input, self.labor_iva_check, self.labor_iva_rate):
            widget.setEnabled(enabled)

    def refresh(self):
        params = {"limit": 100, "sort_by": "received_at", "sort_dir": "desc"}
        data = run_call(self, lambda: self.api.get("/technical-repairs", params))
        if data is None:
            return
        self.repairs = data.get("repairs") or []
        self._fill_combos()
        self._apply_filter()

    def _fill_combos(self):
        data = run_call(self, lambda: self.api.get("/repair-catalogs/status"))
        if data is not None:
            items = data.get("items") or []
            self.statuses = [i["name"] for i in items] or self.statuses
        tech_data = run_call(self, lambda: self.api.get("/technical-repairs/technicians"))
        if tech_data is not None:
            self.technicians = tech_data.get("technicians") or []
        current_status = self.status_combo.currentData()
        self.status_combo.clear()
        for name in self.statuses:
            self.status_combo.addItem(status_label(name), name)
        if current_status:
            idx = self.status_combo.findData(current_status)
            if idx >= 0:
                self.status_combo.setCurrentIndex(idx)
        current_tech = self.tech_combo.currentData()
        self.tech_combo.clear()
        self.tech_combo.addItem("Sin asignar", None)
        for tech in self.technicians:
            self.tech_combo.addItem(tech.get("name", ""), tech.get("id"))
        if current_tech is not None:
            idx = self.tech_combo.findData(current_tech)
            if idx >= 0:
                self.tech_combo.setCurrentIndex(idx)

    def _apply_filter(self):
        term = self.search_input.text().strip().lower()
        active = []
        for r in self.repairs:
            if r.get("status") in ("entregado", "cancelado", "facturado", "cobrado s/facturacion"):
                continue
            haystack = " ".join(str(r.get(k) or "") for k in ("ticket_number", "client_name", "client_id", "article", "brand", "model")).lower()
            if term and term not in haystack:
                continue
            active.append(r)
        self._active = active
        rows = [[
            r.get("ticket_number", ""),
            r.get("client_name", ""),
            " ".join(x for x in (r.get("article"), r.get("brand"), r.get("model")) if x) or "—",
            status_label(r.get("status")),
        ] for r in active]
        set_table_rows(self.list_table, rows, active)

    def _on_select(self):
        payload = selected_payload(self.list_table)
        if not payload:
            return
        repair_id = payload.get("id")
        if repair_id == self.selected_id:
            return
        self.selected_id = repair_id
        self._load_detail(repair_id)

    def _load_detail(self, repair_id: int):
        data = run_call(self, lambda: self.api.get(f"/technical-repairs/{repair_id}"))
        if data is None:
            return
        self.current = data.get("repair") or {}
        self._render_detail()

    def _render_detail(self):
        repair = self.current or {}
        self._set_enabled(True)
        self.detail_title.setText(f"Boleta {repair.get('ticket_number', '')} · {repair.get('client_name', '')}")
        idx = self.status_combo.findData(repair.get("status"))
        if idx >= 0:
            self.status_combo.setCurrentIndex(idx)
        facturado = repair.get("status") == "facturado"
        self.status_combo.setEnabled(not facturado)
        self.delivered_check.setEnabled(not facturado)
        tech_idx = self.tech_combo.findData(repair.get("assigned_to"))
        self.tech_combo.setCurrentIndex(max(tech_idx, 0))
        self.delivered_check.setChecked(repair.get("status") == "entregado")
        self.delivered_check.blockSignals(True)
        self.delivered_check.setChecked(repair.get("status") == "entregado")
        self.delivered_check.blockSignals(False)
        if repair.get("delivered_at"):
            text = str(repair["delivered_at"]).replace("Z", "")[:19]
            dt = QDateTime.fromString(text, "yyyy-MM-ddTHH:mm:ss")
            if not dt.isValid():
                dt = QDateTime.fromString(text[:16], "yyyy-MM-ddTHH:mm")
            if dt.isValid():
                self.delivered_input.setDateTime(dt)
        self.diagnosis_input.setPlainText(repair.get("diagnosis") or "")
        self.notes_input.setPlainText(repair.get("notes") or "")
        self.labor_input.setText(str(repair.get("labor_price") if repair.get("labor_price") is not None else 0))
        self.labor_iva_check.setChecked(bool(repair.get("labor_iva_enabled")))
        self.labor_iva_rate.setText(str(repair.get("labor_iva_rate") if repair.get("labor_iva_rate") is not None else 21))
        self.parts = [{
            "product_id": part.get("product_id"),
            "product_name": part.get("product_name") or part.get("description") or f"Producto #{part.get('product_id')}",
            "product_stock": part.get("product_stock", 0),
            "quantity": part.get("quantity", 1),
            "unit_price": part.get("unit_price", 0),
        } for part in (repair.get("parts") or [])]
        self._render_parts()
        self._on_status_changed()
        self._update_total()

    def _render_parts(self):
        rows = []
        for part in self.parts:
            subtotal = to_number(part.get("quantity")) * to_number(part.get("unit_price"))
            rows.append([part.get("product_name", ""), part.get("quantity", 1), money(part.get("unit_price"), 2), money(subtotal, 2)])
        set_table_rows(self.parts_table, rows, self.parts)

    def _on_status_changed(self):
        status = self.status_combo.currentData()
        show_payment = status == "cobrado s/facturacion"
        self.payment_row.setVisible(show_payment)
        if status == "entregado" and not self.delivered_check.isChecked():
            self.delivered_check.blockSignals(True)
            self.delivered_check.setChecked(True)
            self.delivered_input.setDateTime(QDateTime.currentDateTime())
            self.delivered_check.blockSignals(False)

    def _add_part(self):
        dialog = PartsDialog(self, self.api)
        if dialog.exec() != QDialog.Accepted:
            return
        entry = getattr(dialog, "selected_part", None)
        if not entry:
            return
        for existing in self.parts:
            if existing.get("product_id") == entry.get("product_id"):
                existing["quantity"] = int(to_number(existing.get("quantity"))) + int(entry["quantity"])
                self._render_parts()
                self._update_total()
                return
        self.parts.append(entry)
        self._render_parts()
        self._update_total()

    def _remove_part(self):
        part = selected_payload(self.parts_table)
        if not part:
            return
        self.parts = [p for p in self.parts if p.get("product_id") != part.get("product_id")]
        self._render_parts()
        self._update_total()

    def _update_total(self):
        if not self.has_control_inputs():
            return
        labor = to_number(self.labor_input.text())
        iva_rate = to_number(self.labor_iva_rate.text(), 21)
        iva = labor * iva_rate / 100 if self.labor_iva_check.isChecked() else 0
        parts_total = sum(to_number(p.get("quantity")) * to_number(p.get("unit_price")) for p in self.parts)
        self.total_label.setText(f"Total: {money(labor + iva + parts_total, 2)}")

    def has_control_inputs(self):
        return hasattr(self, "labor_input")

    def _save(self):
        if not self.selected_id or not self.current:
            return
        status = self.status_combo.currentData()
        payment = self.payment_combo.currentData() if self.payment_row.isVisible() else None
        if status == "cobrado s/facturacion" and payment not in ("efectivo", "transferencia"):
            QMessageBox.warning(self, "Falta forma de cobro", "Seleccioná efectivo o transferencia para 'Cobrado s/facturación'.")
            return
        delivered_at = None
        if self.delivered_check.isChecked() or self.delivered_input.dateTime().isValid():
            if self.delivered_check.isChecked():
                delivered_at = self.delivered_input.dateTime().toUTC().toString(Qt.ISODate)
        payload = {
            "diagnosis": self.diagnosis_input.toPlainText().strip(),
            "labor_price": to_number(self.labor_input.text()),
            "labor_iva_enabled": self.labor_iva_check.isChecked(),
            "labor_iva_rate": to_number(self.labor_iva_rate.text(), 21),
            "notes": self.notes_input.toPlainText().strip(),
            "status": status,
            "assigned_to": self.tech_combo.currentData(),
            "delivered_at": delivered_at,
            "parts": [{
                "product_id": p["product_id"],
                "quantity": int(to_number(p.get("quantity"))),
                **({"unit_price": to_number(p.get("unit_price"))} if p.get("unit_price") not in ("", None) else {}),
            } for p in self.parts],
        }
        if status == "cobrado s/facturacion":
            payload["payment_method"] = payment
        if run_call(self, lambda: self.api.put(f"/technical-repairs/{self.selected_id}", payload)) is not None:
            self.page.set_status("Reparación guardada")
            self._load_detail(self.selected_id)
            self.refresh()
            self.page.refresh_stats()


class RepairReportsWidget(QWidget):
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.api = page.api

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        filters = Card()
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        self.group_combo = QComboBox()
        for key, label in [("status", "Por estado"), ("client", "Por cliente"), ("equipment", "Por equipo"), ("part", "Por repuesto")]:
            self.group_combo.addItem(label, key)
        self.group_combo.currentIndexChanged.connect(self.run_report)
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDisplayFormat("yyyy-MM-dd")
        self.from_date.setDate(QDate.currentDate().addMonths(-1))
        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDisplayFormat("yyyy-MM-dd")
        self.to_date.setDate(QDate.currentDate())
        self.status_input = QLineEdit()
        self.status_input.setPlaceholderText("Estado (opcional)")
        self.client_input = QLineEdit()
        self.client_input.setPlaceholderText("Cliente (opcional)")
        self.article_input = QLineEdit()
        self.article_input.setPlaceholderText("Artículo (opcional)")
        self.brand_input = QLineEdit()
        self.brand_input.setPlaceholderText("Marca (opcional)")
        self.part_input = QLineEdit()
        self.part_input.setPlaceholderText("Repuesto (opcional)")

        grid.addWidget(QLabel("Agrupar por"), 0, 0)
        grid.addWidget(self.group_combo, 0, 1)
        grid.addWidget(QLabel("Recibidas desde"), 0, 2)
        grid.addWidget(self.from_date, 0, 3)
        grid.addWidget(QLabel("Hasta"), 0, 4)
        grid.addWidget(self.to_date, 0, 5)
        grid.addWidget(QLabel("Estado"), 1, 0)
        grid.addWidget(self.status_input, 1, 1)
        grid.addWidget(QLabel("Cliente"), 1, 2)
        grid.addWidget(self.client_input, 1, 3)
        grid.addWidget(QLabel("Artículo"), 1, 4)
        grid.addWidget(self.article_input, 1, 5)
        grid.addWidget(QLabel("Marca"), 2, 0)
        grid.addWidget(self.brand_input, 2, 1)
        grid.addWidget(QLabel("Repuesto"), 2, 2)
        grid.addWidget(self.part_input, 2, 3)
        btn_row = QHBoxLayout()
        btn_row.addWidget(button("Generar informe", style="Primary", on_click=self.run_report))
        btn_row.addWidget(button("Exportar CSV", on_click=self._export))
        btn_row.addStretch()
        grid.addLayout(btn_row, 2, 4, 1, 2)
        filters.body.addLayout(grid)
        layout.addWidget(filters)

        self.totals_label = QLabel("")
        self.totals_label.setObjectName("Muted")
        layout.addWidget(self.totals_label)

        self.table = make_table(["—"], stretch_col=0)
        layout.addWidget(self.table, 1)

    def _params(self) -> dict:
        params = {"group_by": self.group_combo.currentData()}
        mapping = {
            "received_from": self.from_date.date().toString("yyyy-MM-dd"),
            "received_to": self.to_date.date().toString("yyyy-MM-dd"),
            "status": self.status_input.text().strip(),
            "client": self.client_input.text().strip(),
            "article": self.article_input.text().strip(),
            "brand": self.brand_input.text().strip(),
            "part": self.part_input.text().strip(),
        }
        for key, value in mapping.items():
            if value:
                params[key] = value
        return params

    def run_report(self):
        params = self._params()
        data = run_call(self, lambda: self.api.get("/technical-repairs/reports", params))
        if data is None:
            return
        group = data.get("group_by") or params["group_by"]
        rows = data.get("rows") or []
        totals = data.get("totals") or {}
        if group == "part":
            headers = ["Repuesto", "Marca", "Cantidad", "Reparaciones", "Total repuestos"]
            table_rows = [[
                r.get("description", ""), r.get("brand") or "—", r.get("quantity", 0), r.get("repairs", 0),
                money(r.get("parts_total"), 2),
            ] for r in rows]
            self.totals_label.setText(
                f"Total: {totals.get('quantity', 0)} unidades en {totals.get('repairs', 0)} reparaciones · {money(totals.get('parts_total'), 2)}"
            )
        else:
            headers = ["Grupo", "Cantidad", "Repuestos", "Mano de obra", "Total"]
            table_rows = []
            for r in rows:
                if group == "client":
                    label = f"{r.get('client_name', '')} {r.get('client_id') or ''}".strip()
                elif group == "equipment":
                    label = " ".join(x for x in (r.get("article"), r.get("brand"), r.get("model")) if x)
                else:
                    label = status_label(r.get("status"))
                table_rows.append([
                    label, r.get("count", 0), money(r.get("parts_total"), 2),
                    money(r.get("labor_total"), 2), money(r.get("total"), 2),
                ])
            self.totals_label.setText(
                f"Total: {totals.get('count', 0)} boletas · Repuestos {money(totals.get('parts_total'), 2)} · "
                f"Mano de obra {money(totals.get('labor_total'), 2)} · Total {money(totals.get('total'), 2)}"
            )
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        set_table_rows(self.table, table_rows)

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar informe", "informe-servicio-tecnico.csv", "CSV (*.csv)")
        if not path:
            return
        result = run_call(self, lambda: self.api.download("/technical-repairs/reports/export", self._params()))
        if not result:
            return
        content, _ = result
        try:
            with open(path, "wb") as handle:
                handle.write(content)
        except OSError as exc:
            QMessageBox.warning(self, "Error", str(exc))
            return
        self.page.set_status(f"Informe exportado a {path}")


class RepairsPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.repairs: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Servicio técnico", "Boletas de entrada, reparaciones activas e informes."))
        top.addStretch()
        top.addWidget(button("Recargar", on_click=self.refresh))
        layout.addLayout(top)

        self.c_total = StatCard("Total boletas")
        self.c_pending = StatCard("Pendientes")
        self.c_repaired = StatCard("Reparadas")
        self.c_delivered = StatCard("Entregadas")
        self.c_income = StatCard("Ingresos del mes")
        layout.addWidget(stat_row([self.c_total, self.c_pending, self.c_repaired, self.c_delivered, self.c_income]))

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        # Histórico
        hist_page = QWidget()
        hist_layout = QVBoxLayout(hist_page)
        hist_layout.setContentsMargins(12, 12, 12, 12)
        hist_layout.setSpacing(8)
        hist_filters = QHBoxLayout()
        self.hist_search = QLineEdit()
        self.hist_search.setPlaceholderText("Buscar por boleta, cliente, artículo, marca o modelo...")
        self.hist_search.returnPressed.connect(self.refresh)
        self.hist_status = QComboBox()
        self.hist_status.addItem("Todos los estados", "")
        for key, label in STATUS_LABEL.items():
            self.hist_status.addItem(label, key)
        self.hist_status.currentIndexChanged.connect(self.refresh)
        hist_filters.addWidget(self.hist_search, 2)
        hist_filters.addWidget(self.hist_status, 1)
        hist_filters.addWidget(button("Buscar", style="Primary", on_click=self.refresh))
        hist_layout.addLayout(hist_filters)

        self.hist_table = make_table(
            ["Boleta", "Cliente", "Artículo", "Estado", "Técnico", "Recibida", "Total"], stretch_col=1
        )
        self.hist_table.doubleClicked.connect(lambda *_: self._edit_selected())
        hist_layout.addWidget(self.hist_table, 1)

        hist_actions = QHBoxLayout()
        hist_actions.addWidget(button("Editar", on_click=self._edit_selected))
        hist_actions.addWidget(button("Comprobante entrada", on_click=lambda: self._receipt_selected("intake")))
        hist_actions.addWidget(button("Comprobante entrega", on_click=lambda: self._receipt_selected("delivery")))
        hist_actions.addWidget(button("Exportar CSV", on_click=self._export_csv))
        hist_actions.addStretch()
        hist_actions.addWidget(button("Eliminar", style="Danger", on_click=self._delete_selected))
        hist_layout.addLayout(hist_actions)
        self.tabs.addTab(hist_page, "Histórico")

        # Entrada
        entrada_scroll_holder = QWidget()
        entrada_layout = QVBoxLayout(entrada_scroll_holder)
        entrada_layout.setContentsMargins(0, 0, 0, 0)
        self.form_widget = RepairFormWidget(self)
        entrada_layout.addWidget(self.form_widget)
        self.tabs.addTab(entrada_scroll_holder, "Entrada")

        # Reparación
        self.work_widget = RepairWorkWidget(self)
        self.tabs.addTab(self.work_widget, "Reparación")

        # Informes
        self.reports_widget = RepairReportsWidget(self)
        self.tabs.addTab(self.reports_widget, "Informes")

        self.tabs.currentChanged.connect(self._on_tab_changed)
        self._prepared = False

    def set_status(self, message: str):
        self.main.set_status(message)

    def refresh_stats(self):
        data = run_call(self, lambda: self.api.get("/technical-repairs/stats"))
        if data is None:
            return
        stats = data.get("stats") or {}
        self.c_total.set_value(stats.get("total", 0))
        self.c_pending.set_value(stats.get("pendientes", 0))
        self.c_repaired.set_value(stats.get("reparados", 0))
        self.c_delivered.set_value(stats.get("entregados", 0))
        self.c_income.set_value(money(stats.get("month_income")))

    def refresh(self):
        if not self._prepared:
            self.form_widget.load_catalogs()
            self.form_widget.reset()
            self._prepared = True
        self.refresh_stats()
        params = {"limit": 100}
        if self.hist_search.text().strip():
            params["search"] = self.hist_search.text().strip()
        if self.hist_status.currentData():
            params["status"] = self.hist_status.currentData()
        data = run_call(self, lambda: self.api.get("/technical-repairs", params))
        if data is None:
            return
        self.repairs = data.get("repairs") or []
        rows = [[
            r.get("ticket_number", ""),
            r.get("client_name", ""),
            " ".join(x for x in (r.get("article"), r.get("brand"), r.get("model")) if x) or "—",
            status_label(r.get("status")),
            r.get("assigned_to_name") or "—",
            fmt_date(r.get("received_at")),
            money(r.get("total"), 2),
        ] for r in self.repairs]
        set_table_rows(self.hist_table, rows, self.repairs)
        total = (data.get("pagination") or {}).get("total", len(rows))
        self.main.set_status(f"Mostrando {len(rows)} de {total} boletas")
        if self.tabs.currentWidget() is self.work_widget:
            self.work_widget.refresh()

    def _on_tab_changed(self, index: int):
        if self.tabs.widget(index) is self.work_widget:
            self.work_widget.refresh()
        elif self.tabs.widget(index) is self.reports_widget and not getattr(self, "_report_done", False):
            self._report_done = True
            self.reports_widget.run_report()

    def _edit_selected(self):
        repair = selected_payload(self.hist_table)
        if not repair:
            return
        self.form_widget.load_repair(repair)
        self.tabs.setCurrentIndex(1)

    def _receipt_selected(self, kind: str):
        repair = selected_payload(self.hist_table)
        if not repair:
            return
        self.download_receipt(repair.get("id"), kind)

    def download_receipt(self, repair_id: int, kind: str):
        suffix = "entrada" if kind == "intake" else "entrega"
        path, _ = QFileDialog.getSaveFileName(self, "Guardar comprobante", f"comprobante-{suffix}-{repair_id}.pdf", "PDF (*.pdf)")
        if not path:
            return
        result = run_call(self, lambda: self.api.download(f"/technical-repairs/{repair_id}/receipt/{kind}"))
        if not result:
            return
        content, _ = result
        try:
            with open(path, "wb") as handle:
                handle.write(content)
        except OSError as exc:
            QMessageBox.warning(self, "Error", str(exc))
            return
        self.main.set_status(f"Comprobante guardado en {path}")

    def _delete_selected(self):
        repair = selected_payload(self.hist_table)
        if not repair:
            return
        if not confirm(
            self,
            f"¿Eliminar la boleta {repair.get('ticket_number', '')} de {repair.get('client_name', '')}? "
            "Se restaurarán los repuestos al stock.",
        ):
            return
        if run_call(self, lambda: self.api.delete(f"/technical-repairs/{repair.get('id')}")) is not None:
            self.refresh()
            self.main.set_status("Boleta eliminada")

    def _export_csv(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar boletas", "servicio-tecnico.csv", "CSV (*.csv)")
        if not path:
            return
        params = {}
        if self.hist_search.text().strip():
            params["search"] = self.hist_search.text().strip()
        if self.hist_status.currentData():
            params["status"] = self.hist_status.currentData()
        result = run_call(self, lambda: self.api.download("/technical-repairs/export", params))
        if not result:
            return
        content, _ = result
        try:
            with open(path, "wb") as handle:
                handle.write(content)
        except OSError as exc:
            QMessageBox.warning(self, "Error", str(exc))
            return
        self.main.set_status(f"Boletas exportadas a {path}")
