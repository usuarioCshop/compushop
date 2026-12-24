"""Invoicing page (facturación): borradores, emisión, ARCA, PDF y anulación."""

from __future__ import annotations

import os
import tempfile

from PySide6.QtCore import QDate, QRectF, QSize, Qt
from PySide6.QtGui import QPainter
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QFileDialog, QFormLayout, QGridLayout, QHBoxLayout,
    QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QScrollArea, QVBoxLayout, QWidget,
)

from ..widgets import (
    Card, PageHeader, button, confirm, fill_combo, fmt_date, make_table, money, run_call,
    selected_payload, set_table_rows, to_number,
)

STATUS_LABEL = {"borrador": "Borrador", "emitida": "Emitida", "anulada": "Anulada"}
ARCA_LABEL = {"pending": "Pendiente", "approved": "Aprobada", "rejected": "Rechazada"}
PAYMENT_LABEL = {"efectivo": "Efectivo", "transferencia": "Transferencia", "cuenta_corriente": "Cuenta corriente"}


def print_pdf_bytes(parent, content: bytes, doc_name: str) -> None:
    """Open the system print dialog and send a PDF document to the selected printer."""
    if not content:
        QMessageBox.warning(parent, "Sin documento", "No se pudo obtener el PDF para imprimir.")
        return
    handle = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    path = handle.name
    try:
        handle.write(content)
        handle.close()
        document = QPdfDocument(parent)
        error = document.load(path)
        if error != QPdfDocument.Error.None_ or document.pageCount() == 0:
            QMessageBox.warning(parent, "Error", "No se pudo preparar el PDF para imprimir.")
            return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setDocName(doc_name)
        dialog = QPrintDialog(printer, parent)
        dialog.setWindowTitle("Imprimir factura")
        if dialog.exec() != QDialog.Accepted:
            return
        painter = QPainter(printer)
        if not painter.isActive():
            QMessageBox.warning(parent, "No se pudo imprimir", "La impresora seleccionada no está disponible.")
            return
        try:
            page_rect = printer.pageRect(QPrinter.Unit.DevicePixel)
            target_rect = QRectF(0, 0, page_rect.width(), page_rect.height())
            dpi = max(printer.resolution(), 150)
            page_count = document.pageCount()
            for index in range(page_count):
                if index > 0:
                    printer.newPage()
                point_size = document.pagePointSize(index)
                render_size = QSize(
                    max(int(point_size.width() * dpi / 72), 1),
                    max(int(point_size.height() * dpi / 72), 1),
                )
                image = document.render(index, render_size)
                if image.isNull():
                    continue
                painter.drawImage(
                    target_rect,
                    image.scaled(
                        render_size,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    ),
                )
        finally:
            painter.end()
    finally:
        try:
            document.close()
        except Exception:
            pass
        try:
            os.unlink(path)
        except OSError:
            pass


class InvoiceItemDialog(QDialog):
    def __init__(self, parent, source_type="manual"):
        super().__init__(parent)
        self.source_type = source_type
        self.entry: dict | None = None
        self.setWindowTitle({
            "manual": "Agregar ítem manual",
            "product": "Agregar producto",
            "repair": "Agregar reparación",
        }.get(source_type, "Agregar ítem"))
        self.setMinimumWidth(480)
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        form = QFormLayout()
        form.setSpacing(8)
        self.description_input = QLineEdit()
        form.addRow("Descripción *", self.description_input)
        qty_row = QHBoxLayout()
        self.quantity_input = QLineEdit("1")
        self.price_input = QLineEdit("0")
        qty_row.addWidget(QLabel("Cant:"))
        qty_row.addWidget(self.quantity_input)
        qty_row.addWidget(QLabel("Precio:"))
        qty_row.addWidget(self.price_input)
        form.addRow("Cantidad / Precio", qty_row)
        vat_row = QHBoxLayout()
        self.vat_input = QLineEdit("0")
        self.discount_input = QLineEdit("0")
        vat_row.addWidget(QLabel("IVA %:"))
        vat_row.addWidget(self.vat_input)
        vat_row.addWidget(QLabel("Descuento:"))
        vat_row.addWidget(self.discount_input)
        form.addRow("Impuestos", vat_row)
        layout.addLayout(form)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("Cancelar", on_click=self.reject))
        row.addWidget(button("Agregar", style="Primary", on_click=self._accept))
        layout.addLayout(row)

    def _accept(self):
        description = self.description_input.text().strip()
        if not description:
            QMessageBox.warning(self, "Falta descripción", "Ingresá una descripción para el ítem.")
            return
        self.entry = {
            "source_type": self.source_type,
            "product_id": None,
            "repair_id": None,
            "description": description,
            "quantity": to_number(self.quantity_input.text(), 1) or 1,
            "unit_price": to_number(self.price_input.text()),
            "vat_rate": to_number(self.vat_input.text()),
            "discount": to_number(self.discount_input.text()),
            "metadata": None,
        }
        self.accept()


class LineTotals:
    @staticmethod
    def compute(item: dict) -> tuple[float, float, float]:
        quantity = to_number(item.get("quantity"), 0)
        unit_price = to_number(item.get("unit_price"), 0)
        vat_rate = to_number(item.get("vat_rate"), 0)
        discount = to_number(item.get("discount"), 0)
        subtotal = max(quantity * unit_price - discount, 0)
        vat = subtotal * vat_rate / 100
        return subtotal, vat, subtotal + vat


class InvoiceDialog(QDialog):
    def __init__(self, parent, api, invoice: dict | None = None):
        super().__init__(parent)
        self.api = api
        self.invoice = invoice or {}
        self.invoice_id = self.invoice.get("id")
        self.items: list[dict] = []
        self.clients: list[dict] = []
        self.setWindowTitle("Editar factura" if invoice else "Nueva factura")
        self.setMinimumSize(880, 720)
        self.setModal(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 14)
        outer.setSpacing(8)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll, 1)
        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(10)

        receiver_snapshot = self.invoice.get("receiver_snapshot") or {}
        if isinstance(receiver_snapshot, str):
            receiver_snapshot = {}

        # ---------------------------------------------- receptor
        layout.addWidget(QLabel("Receptor"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        self.client_combo = QComboBox()
        self.client_combo.blockSignals(True)
        self.client_combo.addItem("Cliente manual (sin ficha)", None)
        for client in self._load_clients():
            self.client_combo.addItem(client.get("name", "—"), client.get("id"))
        if self.invoice.get("billing_client_id"):
            idx = self.client_combo.findData(self.invoice["billing_client_id"])
            if idx >= 0:
                self.client_combo.setCurrentIndex(idx)
        self.client_combo.blockSignals(False)
        grid.addWidget(QLabel("Cliente de facturación"), 0, 0)
        grid.addWidget(self.client_combo, 1, 0)

        self.name_input = QLineEdit(receiver_snapshot.get("name", "") or self.invoice.get("billing_client_name", "") or "")
        grid.addWidget(QLabel("Nombre del receptor *"), 0, 1)
        grid.addWidget(self.name_input, 1, 1)

        self.doc_type_input = QLineEdit(receiver_snapshot.get("doc_type", "") or "")
        self.doc_type_input.setPlaceholderText("DNI / CUIT")
        grid.addWidget(QLabel("Tipo doc."), 0, 2)
        grid.addWidget(self.doc_type_input, 1, 2)

        self.doc_number_input = QLineEdit(str(receiver_snapshot.get("doc_number") or ""))
        grid.addWidget(QLabel("Nº documento"), 0, 3)
        grid.addWidget(self.doc_number_input, 1, 3)

        self.cond_iva_input = QLineEdit(receiver_snapshot.get("condicion_iva", "") or "")
        self.cond_iva_input.setPlaceholderText("Ej: Consumidor Final")
        grid.addWidget(QLabel("Condición IVA"), 2, 0)
        grid.addWidget(self.cond_iva_input, 3, 0)

        self.address_input = QLineEdit(receiver_snapshot.get("address", "") or "")
        grid.addWidget(QLabel("Domicilio"), 2, 1)
        grid.addWidget(self.address_input, 3, 1)

        self.email_input = QLineEdit(receiver_snapshot.get("email", "") or "")
        grid.addWidget(QLabel("Email"), 2, 2)
        grid.addWidget(self.email_input, 3, 2)

        self.phone_input = QLineEdit(receiver_snapshot.get("phone", "") or "")
        grid.addWidget(QLabel("Teléfono"), 2, 3)
        grid.addWidget(self.phone_input, 3, 3)
        layout.addLayout(grid)
        self.client_combo.currentIndexChanged.connect(self._client_selected)

        self.order_input = QLineEdit(str(self.invoice.get("order_id") or ""))
        self.order_input.setPlaceholderText("ID de pedido cobrado (opcional)")
        self.notes_input = QPlainTextEdit(self.invoice.get("notes") or "")
        self.notes_input.setFixedHeight(48)
        extra = QHBoxLayout()
        extra.addWidget(QLabel("Pedido vinculado:"))
        extra.addWidget(self.order_input, 1)
        layout.addLayout(extra)
        layout.addWidget(QLabel("Notas"))
        layout.addWidget(self.notes_input)

        pay_row = QHBoxLayout()
        self.payment_combo = QComboBox()
        self.payment_combo.addItem("Sin forma de cobro", None)
        for key, label in PAYMENT_LABEL.items():
            self.payment_combo.addItem(label, key)
        idx = self.payment_combo.findData(self.invoice.get("payment_method"))
        if idx >= 0:
            self.payment_combo.setCurrentIndex(idx)
        self.skip_check = QCheckBox("No descontar stock ni generar movimientos de caja al emitir")
        self.skip_check.setChecked(bool(self.invoice.get("skip_cash_stock_impact")))
        pay_row.addWidget(QLabel("Forma de cobro"))
        pay_row.addWidget(self.payment_combo)
        pay_row.addWidget(self.skip_check)
        pay_row.addStretch()
        layout.addLayout(pay_row)

        # ---------------------------------------------- items
        items_header = QHBoxLayout()
        items_header.addWidget(QLabel("Ítems"))
        items_header.addStretch()
        items_header.addWidget(button("+ Ítem manual", on_click=lambda: self._add_item("manual")))
        items_header.addWidget(button("+ Producto", on_click=lambda: self._add_item("product")))
        items_header.addWidget(button("+ Reparación", on_click=lambda: self._add_item("repair")))
        items_header.addWidget(button("Quitar", on_click=self._remove_item))
        layout.addLayout(items_header)

        self.items_table = make_table(
            ["Descripción", "Cant.", "Precio", "IVA %", "Desc.", "Total"], stretch_col=0
        )
        self.items_table.setMinimumHeight(160)
        layout.addWidget(self.items_table)

        self.total_label = QLabel("Total: $ 0")
        self.total_label.setObjectName("SectionTitle")
        layout.addWidget(self.total_label)

        # ---------------------------------------------- footer
        footer = QHBoxLayout()
        footer.addStretch()
        footer.addWidget(button("Cancelar", on_click=self.reject))
        footer.addWidget(button("Guardar borrador", style="Primary", on_click=lambda: self._save(False)))
        footer.addWidget(button("Guardar y emitir (ARCA)", style="Success", on_click=lambda: self._save(True)))
        outer.addLayout(footer)

        self._load_items()
        self._render_items()

    def _load_clients(self) -> list[dict]:
        data = run_call(self, lambda: self.api.get("/billing-clients", {"limit": 200}))
        if data is None:
            return []
        self.clients = data.get("clients") or []
        return self.clients

    def _client_selected(self):
        client_id = self.client_combo.currentData()
        if not client_id:
            return
        cached = next((c for c in self.clients if c.get("id") == client_id), None)
        data = run_call(self, lambda: self.api.get(f"/billing-clients/{client_id}"))
        client = (data or {}).get("client") or cached or {}
        if not client:
            return
        self.name_input.setText(client.get("name", "") or "")
        self.doc_type_input.setText(client.get("doc_type", "") or "")
        self.doc_number_input.setText(str(client.get("doc_number") or ""))
        self.cond_iva_input.setText(client.get("condicion_iva", "") or "")
        self.address_input.setText(client.get("address", "") or "")
        self.email_input.setText(client.get("email", "") or "")
        self.phone_input.setText(client.get("phone", "") or "")

    def _load_items(self):
        if not self.invoice_id:
            return
        data = run_call(self, lambda: self.api.get(f"/invoices/{self.invoice_id}"))
        if not data:
            return
        detail = data.get("invoice") or {}
        for item in detail.get("items") or []:
            self.items.append({
                "source_type": item.get("source_type") or "manual",
                "product_id": item.get("product_id"),
                "repair_id": item.get("repair_id"),
                "description": item.get("description", ""),
                "quantity": item.get("quantity", 1),
                "unit_price": item.get("unit_price", 0),
                "vat_rate": item.get("vat_rate", 0),
                "discount": item.get("discount", 0),
                "metadata": item.get("metadata"),
            })

    def _add_item(self, source_type: str):
        if source_type == "manual":
            dialog = InvoiceItemDialog(self, "manual")
            if dialog.exec() == QDialog.Accepted and dialog.entry:
                self.items.append(dialog.entry)
        elif source_type == "product":
            self._pick_product()
        else:
            self._pick_repair()
        self._render_items()

    def _pick_product(self):
        search = self._prompt_search("Buscar producto", "Nombre o marca del producto:")
        if search is None:
            return
        data = run_call(self, lambda: self.api.get("/products", {"search": search, "limit": 20})) if search else \
            run_call(self, lambda: self.api.get("/products", {"limit": 20}))
        if not data:
            return
        products = data.get("products") or []
        if not products:
            QMessageBox.information(self, "Sin resultados", "No se encontraron productos.")
            return
        labels = [f"{p.get('name', '')} — {money(p.get('price'))}" for p in products]
        choice, ok = self._choose("Elegir producto", labels)
        if not ok:
            return
        product = products[choice]
        preload = run_call(self, lambda: self.api.get(f"/invoices/preload/product/{product.get('id')}"))
        if preload and preload.get("item"):
            self.items.append(preload["item"])
        else:
            self.items.append({
                "source_type": "product", "product_id": product.get("id"), "repair_id": None,
                "description": product.get("name", ""), "quantity": 1,
                "unit_price": to_number(product.get("price")), "vat_rate": 0, "discount": 0, "metadata": None,
            })

    def _pick_repair(self):
        search = self._prompt_search("Buscar reparación", "Boleta, cliente o equipo:")
        if search is None:
            return
        params = {"search": search, "limit": 20} if search else {"limit": 20}
        data = run_call(self, lambda: self.api.get("/technical-repairs", params))
        if not data:
            return
        repairs = data.get("repairs") or []
        if not repairs:
            QMessageBox.information(self, "Sin resultados", "No se encontraron reparaciones.")
            return
        labels = [f"{r.get('ticket_number', '')} — {r.get('client_name', '')} — {r.get('article') or 'Equipo'}" for r in repairs]
        choice, ok = self._choose("Elegir reparación", labels)
        if not ok:
            return
        repair = repairs[choice]
        preload = run_call(self, lambda: self.api.get(f"/invoices/preload/repair/{repair.get('id')}"))
        if not preload:
            return
        receiver = preload.get("receiver") or {}
        if receiver.get("name") and not self.name_input.text().strip():
            self.name_input.setText(receiver.get("name", ""))
            self.doc_type_input.setText(receiver.get("doc_type", "") or "DNI")
            self.doc_number_input.setText(str(receiver.get("doc_number") or ""))
            self.address_input.setText(receiver.get("address", "") or "")
            self.email_input.setText(receiver.get("email", "") or "")
            self.phone_input.setText(receiver.get("phone", "") or "")
        for item in preload.get("items") or []:
            self.items.append(item)

    def _prompt_search(self, title: str, prompt: str):
        from PySide6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getText(self, title, prompt)
        return text.strip() if ok else None

    def _choose(self, title: str, labels: list[str]):
        from PySide6.QtWidgets import QInputDialog
        choice, ok = QInputDialog.getItem(self, title, "Seleccionar:", labels, 0, False)
        if not ok:
            return 0, False
        return labels.index(choice), True

    def _remove_item(self):
        row = self.items_table.currentRow()
        if row < 0 or row >= len(self.items):
            return
        self.items.pop(row)
        self._render_items()

    def _render_items(self):
        rows = []
        subtotal_total = 0.0
        vat_total = 0.0
        total = 0.0
        for item in self.items:
            subtotal, vat, line_total = LineTotals.compute(item)
            subtotal_total += subtotal
            vat_total += vat
            total += line_total
            rows.append([
                item.get("description", ""), item.get("quantity", 1), money(item.get("unit_price"), 2),
                item.get("vat_rate", 0), money(item.get("discount"), 2), money(line_total, 2),
            ])
        set_table_rows(self.items_table, rows)
        self.total_label.setText(
            f"Subtotal: {money(subtotal_total, 2)} · IVA: {money(vat_total, 2)} · Total: {money(total, 2)}"
        )

    def _build_payload(self) -> dict | None:
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Falta el receptor", "Ingresá el nombre del receptor.")
            return None
        if not self.items:
            QMessageBox.warning(self, "Sin ítems", "Agregá al menos un ítem a la factura.")
            return None
        receiver = {
            "name": name,
            "doc_type": self.doc_type_input.text().strip() or None,
            "doc_number": self.doc_number_input.text().strip() or None,
            "condicion_iva": self.cond_iva_input.text().strip() or None,
            "address": self.address_input.text().strip() or None,
            "email": self.email_input.text().strip() or None,
            "phone": self.phone_input.text().strip() or None,
        }
        order_text = self.order_input.text().strip()
        payload = {
            "billing_client_id": self.client_combo.currentData(),
            "order_id": int(order_text) if order_text.isdigit() else None,
            "receiver_snapshot": receiver,
            "notes": self.notes_input.toPlainText().strip() or None,
            "payment_method": self.payment_combo.currentData(),
            "skip_cash_stock_impact": self.skip_check.isChecked(),
            "items": [{
                "source_type": i.get("source_type") or "manual",
                "product_id": i.get("product_id"),
                "repair_id": i.get("repair_id"),
                "description": i.get("description", ""),
                "quantity": to_number(i.get("quantity"), 1),
                "unit_price": to_number(i.get("unit_price")),
                "vat_rate": to_number(i.get("vat_rate")),
                "discount": to_number(i.get("discount")),
                "metadata": i.get("metadata"),
            } for i in self.items],
        }
        return payload

    def _save(self, issue_after: bool):
        payload = self._build_payload()
        if payload is None:
            return
        if issue_after and not payload.get("payment_method"):
            QMessageBox.warning(self, "Falta forma de cobro", "Seleccioná una forma de cobro para emitir la factura.")
            return
        if self.invoice_id:
            result = run_call(self, lambda: self.api.put(f"/invoices/{self.invoice_id}", payload))
        else:
            result = run_call(self, lambda: self.api.post("/invoices", payload))
        if result is None:
            return
        invoice_id = self.invoice_id or ((result.get("invoice") or {}).get("id"))
        if issue_after and invoice_id:
            arca_payload = {
                "cbte_tipo": 6,
                "concepto": 1,
                "payment_method": payload.get("payment_method"),
                "skip_cash_stock_impact": payload.get("skip_cash_stock_impact"),
                "receptor": {
                    "docTipo": 99 if not self.doc_number_input.text().strip() else (80 if "cuit" in self.doc_type_input.text().lower() else 96),
                    "docNro": self.doc_number_input.text().strip() or "0",
                    "condIva": 5,
                    "name": payload["receiver_snapshot"]["name"],
                    "address": payload["receiver_snapshot"].get("address") or "",
                },
            }
            arca_result = run_call(self, lambda: self.api.post(f"/invoices/{invoice_id}/arca-authorize", arca_payload))
            if arca_result is None:
                QMessageBox.information(
                    self, "Borrador guardado",
                    "La factura quedó guardada como borrador, pero no se pudo autorizar en ARCA. "
                    "Podés reintentar desde el detalle (Autorizar ARCA)."
                )
        self.accept()


class ArcaDialog(QDialog):
    def __init__(self, parent, invoice: dict):
        super().__init__(parent)
        self.invoice = invoice
        self.payload: dict | None = None
        self.setWindowTitle("Autorizar en ARCA")
        self.setMinimumWidth(520)
        self.setModal(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        form = QFormLayout()
        form.setSpacing(8)
        snapshot = invoice.get("receiver_snapshot") or {}
        if isinstance(snapshot, str):
            snapshot = {}

        self.cbte_combo = QComboBox()
        for value, label in [(6, "Factura B"), (1, "Factura A"), (11, "Factura C")]:
            self.cbte_combo.addItem(label, value)
        self.concepto_combo = QComboBox()
        for value, label in [(1, "Productos"), (2, "Servicios"), (3, "Productos y servicios")]:
            self.concepto_combo.addItem(label, value)
        self.doc_tipo_combo = QComboBox()
        for value, label in [(99, "Consumidor final"), (96, "DNI"), (80, "CUIT")]:
            self.doc_tipo_combo.addItem(label, value)
        self.doc_nro_input = QLineEdit(str(snapshot.get("doc_number") or "0"))
        self.cond_iva_combo = QComboBox()
        for value, label in [(5, "Consumidor Final"), (1, "Responsable Inscripto"), (4, "Exento"), (6, "Monotributo")]:
            self.cond_iva_combo.addItem(label, value)

        form.addRow("Tipo de comprobante", self.cbte_combo)
        form.addRow("Concepto", self.concepto_combo)
        form.addRow("Tipo de documento", self.doc_tipo_combo)
        form.addRow("Nº de documento", self.doc_nro_input)
        form.addRow("Condición IVA", self.cond_iva_combo)
        layout.addLayout(form)

        self.service_row = QWidget()
        srow = QGridLayout(self.service_row)
        srow.setContentsMargins(0, 0, 0, 0)
        self.desde = QDateEdit(QDate.currentDate())
        self.hasta = QDateEdit(QDate.currentDate())
        self.vto = QDateEdit(QDate.currentDate())
        for widget in (self.desde, self.hasta, self.vto):
            widget.setCalendarPopup(True)
            widget.setDisplayFormat("yyyy-MM-dd")
        srow.addWidget(QLabel("Servicio desde"), 0, 0)
        srow.addWidget(self.desde, 0, 1)
        srow.addWidget(QLabel("Hasta"), 0, 2)
        srow.addWidget(self.hasta, 0, 3)
        srow.addWidget(QLabel("Vto. pago"), 1, 0)
        srow.addWidget(self.vto, 1, 1)
        layout.addWidget(self.service_row)
        self.concepto_combo.currentIndexChanged.connect(self._concepto_changed)
        self._concepto_changed()

        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("Cancelar", on_click=self.reject))
        row.addWidget(button("Solicitar CAE", style="Primary", on_click=self._accept))
        layout.addLayout(row)

    def _concepto_changed(self):
        self.service_row.setVisible(self.concepto_combo.currentData() != 1)

    def _accept(self):
        snapshot = self.invoice.get("receiver_snapshot") or {}
        if isinstance(snapshot, str):
            snapshot = {}
        payload = {
            "cbte_tipo": self.cbte_combo.currentData(),
            "concepto": self.concepto_combo.currentData(),
            "payment_method": self.invoice.get("payment_method"),
            "skip_cash_stock_impact": bool(self.invoice.get("skip_cash_stock_impact")),
            "receptor": {
                "docTipo": self.doc_tipo_combo.currentData(),
                "docNro": self.doc_nro_input.text().strip() or "0",
                "condIva": self.cond_iva_combo.currentData(),
                "name": snapshot.get("name", "") or "",
                "address": snapshot.get("address", "") or "",
            },
        }
        if self.concepto_combo.currentData() != 1:
            payload["servicio"] = {
                "desde": self.desde.date().toString("yyyy-MM-dd"),
                "hasta": self.hasta.date().toString("yyyy-MM-dd"),
                "vtoPago": self.vto.date().toString("yyyy-MM-dd"),
            }
        self.payload = payload
        self.accept()


class InvoiceDetailDialog(QDialog):
    def __init__(self, parent, api, invoice_id: int, main_window, on_changed=None):
        super().__init__(parent)
        self.api = api
        self.main = main_window
        self.invoice_id = invoice_id
        self.on_changed = on_changed
        self.invoice: dict | None = None
        self.setWindowTitle("Detalle de factura")
        self.setMinimumSize(780, 560)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(8)
        self.title_label = QLabel("")
        self.title_label.setObjectName("PageTitle")
        layout.addWidget(self.title_label)
        self.info_label = QLabel("")
        self.info_label.setObjectName("Muted")
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)
        self.items_table = make_table(["Descripción", "Cant.", "Precio", "IVA %", "Total"], stretch_col=0)
        layout.addWidget(self.items_table, 1)
        self.arca_label = QLabel("")
        self.arca_label.setWordWrap(True)
        layout.addWidget(self.arca_label)

        actions = QHBoxLayout()
        actions.addWidget(button("Descargar PDF", on_click=self._download_pdf))
        self.print_btn = button("Imprimir", on_click=self._print)
        actions.addWidget(self.print_btn)
        self.edit_btn = button("Editar", on_click=self._edit)
        actions.addWidget(self.edit_btn)
        self.issue_btn = button("Emitir", style="Success", on_click=self._issue)
        actions.addWidget(self.issue_btn)
        self.arca_btn = button("Autorizar ARCA", style="Primary", on_click=self._authorize)
        actions.addWidget(self.arca_btn)
        self.void_btn = button("Anular", style="Warning", on_click=self._void)
        actions.addWidget(self.void_btn)
        self.delete_btn = button("Eliminar borrador", style="Danger", on_click=self._delete)
        actions.addWidget(self.delete_btn)
        actions.addStretch()
        actions.addWidget(button("Cerrar", on_click=self.accept))
        layout.addLayout(actions)
        self.load()

    def load(self):
        data = run_call(self, lambda: self.api.get(f"/invoices/{self.invoice_id}"))
        if not data:
            return
        self.invoice = data.get("invoice") or {}
        inv = self.invoice
        snapshot = inv.get("receiver_snapshot") or {}
        if isinstance(snapshot, str):
            snapshot = {}
        self.title_label.setText(f"Factura {inv.get('number', '')} · {STATUS_LABEL.get(inv.get('status'), inv.get('status'))}")
        lines = [
            f"Receptor: {snapshot.get('name') or inv.get('billing_client_name') or '—'} · {snapshot.get('doc_type') or ''} {snapshot.get('doc_number') or ''}".strip(),
            f"Total: {money(inv.get('total'), 2)} · Subtotal: {money(inv.get('subtotal'), 2)} · IVA: {money(inv.get('tax_total'), 2)}",
            f"Forma de cobro: {PAYMENT_LABEL.get(inv.get('payment_method'), inv.get('payment_method') or '—')} · Creada: {fmt_date(inv.get('created_at'), True)} · Emitida: {fmt_date(inv.get('issued_at'), True)}",
        ]
        if inv.get("notes"):
            lines.append(f"Notas: {inv['notes']}")
        self.info_label.setText("\n".join(lines))
        rows = [[
            item.get("description", ""), item.get("quantity", 1), money(item.get("unit_price"), 2),
            item.get("vat_rate", 0), money(item.get("line_total"), 2),
        ] for item in (inv.get("items") or [])]
        set_table_rows(self.items_table, rows)
        arca_text = ""
        if inv.get("arca_status"):
            arca_text = f"ARCA: {ARCA_LABEL.get(inv.get('arca_status'), inv.get('arca_status'))}"
            if inv.get("arca_cae"):
                arca_text += f" · CAE {inv['arca_cae']} · Vto. {fmt_date(inv.get('arca_cae_vto'))}"
            if inv.get("arca_errors"):
                arca_text += f"\nError: {inv['arca_errors']}"
        self.arca_label.setText(arca_text)

        status = inv.get("status")
        self.edit_btn.setVisible(status == "borrador")
        self.delete_btn.setVisible(status == "borrador")
        self.issue_btn.setVisible(status == "borrador")
        self.void_btn.setVisible(status == "emitida")
        self.arca_btn.setVisible(status != "anulada" and inv.get("arca_status") != "approved")
        self.print_btn.setVisible(status != "anulada" and inv.get("arca_status") == "approved")

    def _changed(self):
        self.load()
        if self.on_changed:
            self.on_changed()

    def _download_pdf(self):
        path, _ = QFileDialog.getSaveFileName(self, "Guardar factura PDF", f"factura-{self.invoice.get('number', self.invoice_id)}.pdf", "PDF (*.pdf)")
        if not path:
            return
        result = run_call(self, lambda: self.api.download(f"/invoices/{self.invoice_id}/pdf"))
        if not result:
            return
        content, _ = result
        try:
            with open(path, "wb") as handle:
                handle.write(content)
        except OSError as exc:
            QMessageBox.warning(self, "Error", str(exc))
            return
        self.main.set_status(f"Factura guardada en {path}")

    def _print(self):
        result = run_call(self, lambda: self.api.download(f"/invoices/{self.invoice_id}/pdf"))
        if not result:
            return
        content, _ = result
        print_pdf_bytes(self, content, f"Factura {self.invoice.get('number', self.invoice_id)}")
        self.main.set_status("Factura enviada a impresión")

    def _edit(self):
        if InvoiceDialog(self, self.api, self.invoice).exec() == QDialog.Accepted:
            self._changed()

    def _issue(self):
        payment = self.invoice.get("payment_method")
        if payment not in ("efectivo", "transferencia", "cuenta_corriente"):
            QMessageBox.warning(self, "Falta forma de cobro", "Editá el borrador y seleccioná una forma de cobro.")
            return
        if not confirm(self, "¿Emitir la factura? Se descontará stock y se generará el movimiento de caja."):
            return
        payload = {"payment_method": payment, "skip_cash_stock_impact": bool(self.invoice.get("skip_cash_stock_impact"))}
        if run_call(self, lambda: self.api.post(f"/invoices/{self.invoice_id}/issue", payload)) is not None:
            self.main.set_status("Factura emitida")
            self._changed()

    def _authorize(self):
        if self.invoice.get("payment_method") not in ("efectivo", "transferencia", "cuenta_corriente"):
            QMessageBox.warning(self, "Falta forma de cobro", "Editá el borrador y seleccioná una forma de cobro.")
            return
        dialog = ArcaDialog(self, self.invoice)
        if dialog.exec() != QDialog.Accepted or not dialog.payload:
            return
        result = run_call(self, lambda: self.api.post(f"/invoices/{self.invoice_id}/arca-authorize", dialog.payload))
        if result is not None:
            self.main.set_status("Comprobante autorizado por ARCA")
            self._changed()

    def _void(self):
        from PySide6.QtWidgets import QInputDialog
        reason, ok = QInputDialog.getText(self, "Anular factura", "Motivo de anulación (opcional):")
        if not ok:
            return
        if not confirm(self, "¿Anular esta factura? Se restaurará el stock y se anulará el movimiento de caja."):
            return
        if run_call(self, lambda: self.api.post(f"/invoices/{self.invoice_id}/void", {"reason": reason.strip() or None})) is not None:
            self.main.set_status("Factura anulada")
            self._changed()

    def _delete(self):
        if not confirm(self, "¿Eliminar este borrador de factura?"):
            return
        if run_call(self, lambda: self.api.delete(f"/invoices/{self.invoice_id}")) is not None:
            self.main.set_status("Borrador eliminado")
            if self.on_changed:
                self.on_changed()
            self.accept()


class InvoicingPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.invoices: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Facturación", "Borradores, emisión, ARCA y comprobantes."))
        top.addStretch()
        top.addWidget(button("Nueva factura", style="Primary", on_click=self._create))
        layout.addLayout(top)

        filters = Card()
        row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por número o receptor...")
        self.search_input.returnPressed.connect(self.refresh)
        self.status_filter = QComboBox()
        self.status_filter.addItem("Todos los estados", "")
        for key, label in STATUS_LABEL.items():
            self.status_filter.addItem(label, key)
        self.status_filter.currentIndexChanged.connect(self.refresh)
        self.from_date = QDateEdit()
        self.from_date.setCalendarPopup(True)
        self.from_date.setDisplayFormat("yyyy-MM-dd")
        self.from_date.setDate(QDate.currentDate().addMonths(-1))
        self.to_date = QDateEdit()
        self.to_date.setCalendarPopup(True)
        self.to_date.setDisplayFormat("yyyy-MM-dd")
        self.to_date.setDate(QDate.currentDate())
        row.addWidget(self.search_input, 2)
        row.addWidget(self.status_filter, 1)
        row.addWidget(QLabel("Desde"))
        row.addWidget(self.from_date)
        row.addWidget(QLabel("Hasta"))
        row.addWidget(self.to_date)
        row.addWidget(button("Buscar", style="Primary", on_click=self.refresh))
        filters.body.addLayout(row)
        layout.addWidget(filters)

        self.table = make_table(
            ["Número", "Receptor", "Estado", "ARCA", "Total", "Forma de pago", "Fecha"], stretch_col=1
        )
        self.table.doubleClicked.connect(lambda *_: self._open_detail())
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button("Ver detalle", style="Primary", on_click=self._open_detail))
        layout.addLayout(actions)

    def refresh(self):
        params = {
            "limit": 100,
            "date_from": self.from_date.date().toString("yyyy-MM-dd"),
            "date_to": self.to_date.date().toString("yyyy-MM-dd"),
        }
        if self.search_input.text().strip():
            params["search"] = self.search_input.text().strip()
        if self.status_filter.currentData():
            params["status"] = self.status_filter.currentData()
        data = run_call(self, lambda: self.api.get("/invoices", params))
        if data is None:
            return
        self.invoices = data.get("invoices") or []
        rows = []
        for inv in self.invoices:
            snapshot = inv.get("receiver_snapshot") or {}
            if isinstance(snapshot, str):
                snapshot = {}
            rows.append([
                inv.get("number", ""),
                inv.get("billing_client_name") or snapshot.get("name") or "—",
                STATUS_LABEL.get(inv.get("status"), inv.get("status", "")),
                ARCA_LABEL.get(inv.get("arca_status"), inv.get("arca_status") or "—"),
                money(inv.get("total"), 2),
                PAYMENT_LABEL.get(inv.get("payment_method"), inv.get("payment_method") or "—"),
                fmt_date(inv.get("created_at")),
            ])
        set_table_rows(self.table, rows, self.invoices)
        total = (data.get("pagination") or {}).get("total", len(rows))
        self.main.set_status(f"Mostrando {len(rows)} de {total} facturas")

    def _create(self):
        if InvoiceDialog(self, self.api, None).exec() == QDialog.Accepted:
            self.refresh()
            self.main.set_status("Factura guardada")

    def _open_detail(self):
        invoice = selected_payload(self.table)
        if not invoice:
            return
        InvoiceDetailDialog(self, self.api, invoice.get("id"), self.main, on_changed=self.refresh).exec()
        self.refresh()
