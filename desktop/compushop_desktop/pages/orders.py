"""Orders management page."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox, QPlainTextEdit, QVBoxLayout,
    QWidget,
)

from ..widgets import (
    Card, PageHeader, button, confirm, fmt_date, make_table, money, run_call, selected_payload,
    set_table_rows,
)

STATUS_LABEL = {
    "pendiente": "Pendiente",
    "confirmado": "Confirmado",
    "preparando": "Preparando",
    "enviado": "Enviado",
    "cobrado": "Cobrado",
    "facturado": "Facturado",
    "cancelado": "Cancelado",
}
EDITABLE_STATUSES = ["pendiente", "confirmado", "preparando", "enviado", "cobrado", "cancelado"]
PAYMENT_LABEL = {"efectivo": "Efectivo", "transferencia": "Transferencia", "cuenta_corriente": "Cuenta corriente"}


class OrderDetailDialog(QDialog):
    def __init__(self, parent, api, order_id: int, main_window):
        super().__init__(parent)
        self.api = api
        self.main = main_window
        self.order_id = order_id
        self.order: dict | None = None
        self.setWindowTitle(f"Pedido #{order_id}")
        self.setMinimumSize(760, 560)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        self.title_label = QLabel("")
        self.title_label.setObjectName("PageTitle")
        layout.addWidget(self.title_label)

        self.info_label = QLabel("")
        self.info_label.setObjectName("Muted")
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)

        self.items_table = make_table(
            ["Producto", "Cantidad", "Precio unit.", "Subtotal"], stretch_col=0
        )
        layout.addWidget(self.items_table, 1)

        self.notes_label = QLabel("")
        self.notes_label.setWordWrap(True)
        self.notes_label.setObjectName("Muted")
        layout.addWidget(self.notes_label)

        controls = QHBoxLayout()
        controls.addWidget(QLabel("Estado:"))
        self.status_combo = QComboBox()
        for status in EDITABLE_STATUSES:
            self.status_combo.addItem(STATUS_LABEL[status], status)
        controls.addWidget(self.status_combo)
        self.save_status_btn = button("Cambiar estado", style="Primary", on_click=self._change_status)
        controls.addWidget(self.save_status_btn)
        self.void_invoice_btn = button("Anular factura", style="Danger", on_click=self._void_invoice)
        controls.addWidget(self.void_invoice_btn)
        controls.addStretch()
        controls.addWidget(button("Cerrar", on_click=self.accept))
        layout.addLayout(controls)

        self.load()

    def load(self):
        data = run_call(self, lambda: self.api.get(f"/orders/{self.order_id}"))
        if not data:
            return
        self.order = data.get("order") or {}
        order = self.order
        self.title_label.setText(f"Pedido {order.get('order_number', '')}")
        info = [
            f"Cliente: {order.get('customer_name', '—')} · {order.get('customer_email', '')} · {order.get('customer_phone', '') or '—'}",
            f"Estado: {STATUS_LABEL.get(order.get('status'), order.get('status'))} · Pago: {PAYMENT_LABEL.get(order.get('payment_method'), order.get('payment_method') or '—')}",
            f"Total: {money(order.get('total'))} · Fecha: {fmt_date(order.get('created_at'), True)}",
        ]
        if order.get("shipping_address"):
            info.append(f"Envío: {order['shipping_address']}")
        self.info_label.setText("\n".join(info))

        items = order.get("items") or []
        rows = [[
            item.get("product_name") or item.get("name") or item.get("type") or "Ítem",
            item.get("quantity", 0),
            money(item.get("unit_price")),
            money(item.get("subtotal") if item.get("subtotal") is not None else float(item.get("unit_price") or 0) * float(item.get("quantity") or 0)),
        ] for item in items]
        set_table_rows(self.items_table, rows)
        self.notes_label.setText(f"Notas: {order.get('notes')}" if order.get("notes") else "")

        status = order.get("status")
        if status in EDITABLE_STATUSES:
            idx = self.status_combo.findData(status)
            if idx >= 0:
                self.status_combo.setCurrentIndex(idx)
            self.status_combo.setEnabled(True)
            self.save_status_btn.setEnabled(True)
        else:
            self.status_combo.setEnabled(False)
            self.save_status_btn.setEnabled(False)
        self.void_invoice_btn.setVisible(status == "facturado")

    def _change_status(self):
        if not self.order:
            return
        status = self.status_combo.currentData()
        if status == self.order.get("status"):
            return
        if status == "cancelado" and not confirm(self, "¿Cancelar este pedido? Se ajustará el stock."):
            return
        if status == "cobrado" and not confirm(
            self, "¿Marcar el pedido como cobrado? Requiere una sesión de caja abierta del día."
        ):
            return
        result = run_call(self, lambda: self.api.put(f"/orders/{self.order_id}/status", {"status": status}))
        if result is None:
            return
        self.main.set_status("Estado del pedido actualizado")
        self.load()
        self.main.notify_orders_changed()

    def _void_invoice(self):
        if not self.order:
            return
        if not confirm(self, "¿Anular la factura vinculada a este pedido? El pedido volverá al estado anterior."):
            return
        result = run_call(self, lambda: self.api.post(f"/orders/{self.order_id}/void-invoice", {"reason": "Anulada desde escritorio"}))
        if result is None:
            return
        self.main.set_status("Factura vinculada anulada")
        self.load()
        self.main.notify_orders_changed()


class OrdersPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.orders: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Pedidos", "Seguimiento de pedidos y su estado de cobro."))
        top.addStretch()
        top.addWidget(button("Actualizar", on_click=self.refresh))
        layout.addLayout(top)

        filters = Card()
        row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por número, cliente o email...")
        self.search_input.returnPressed.connect(self.refresh)
        self.status_filter = QComboBox()
        self.status_filter.addItem("Todos los estados", "")
        for status, label in STATUS_LABEL.items():
            self.status_filter.addItem(label, status)
        self.status_filter.currentIndexChanged.connect(self.refresh)
        self.payment_filter = QComboBox()
        self.payment_filter.addItem("Todos los pagos", "")
        for key, label in PAYMENT_LABEL.items():
            self.payment_filter.addItem(label, key)
        self.payment_filter.currentIndexChanged.connect(self.refresh)
        row.addWidget(self.search_input, 2)
        row.addWidget(self.status_filter, 1)
        row.addWidget(self.payment_filter, 1)
        row.addWidget(button("Buscar", style="Primary", on_click=self.refresh))
        filters.body.addLayout(row)
        layout.addWidget(filters)

        self.table = make_table(
            ["Nº", "Cliente", "Email", "Total", "Pago", "Estado", "Fecha"], stretch_col=1
        )
        self.table.doubleClicked.connect(lambda *_: self._open_detail())
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button("Ver detalle", style="Primary", on_click=self._open_detail))
        layout.addLayout(actions)

        self._loaded = False

    def refresh(self):
        params = {"limit": 100}
        if self.search_input.text().strip():
            params["search"] = self.search_input.text().strip()
        if self.status_filter.currentData():
            params["status"] = self.status_filter.currentData()
        if self.payment_filter.currentData():
            params["payment_method"] = self.payment_filter.currentData()
        data = run_call(self, lambda: self.api.get("/orders", params))
        if data is None:
            return
        self.orders = data.get("orders") or []
        rows = [[
            o.get("order_number", ""),
            o.get("customer_name", ""),
            o.get("customer_email", ""),
            money(o.get("total")),
            PAYMENT_LABEL.get(o.get("payment_method"), o.get("payment_method") or "—"),
            STATUS_LABEL.get(o.get("status"), o.get("status", "")),
            fmt_date(o.get("created_at")),
        ] for o in self.orders]
        set_table_rows(self.table, rows, self.orders)
        total = (data.get("pagination") or {}).get("total", len(rows))
        self.main.set_status(f"Mostrando {len(rows)} de {total} pedidos")

    def _open_detail(self):
        order = selected_payload(self.table)
        if not order:
            return
        OrderDetailDialog(self, self.api, order.get("id"), self.main).exec()
        self.refresh()


class OrderDialogPlaceholder(QDialog):
    """Kept for future order creation flows (orders are created from the storefront)."""
