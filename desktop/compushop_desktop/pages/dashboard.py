"""Admin dashboard (summary)."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from ..widgets import (
    Card, PageHeader, StatCard, button, confirm, fmt_date, make_table, money, run_call, set_table_rows,
    stat_row,
)


class DashboardPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self._data = {}

        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(14)

        header_row = QHBoxLayout()
        header_row.addWidget(PageHeader("Resumen", "Lo importante de hoy, en un vistazo."))
        header_row.addStretch()
        self.backup_btn = button("Backup BD", on_click=self._download_backup)
        self.orders_btn = button("Ver pedidos", style="Primary", on_click=lambda: self.main.navigate_to("orders"))
        header_row.addWidget(self.backup_btn)
        header_row.addWidget(self.orders_btn)
        outer.addLayout(header_row)

        self.c_pending = StatCard("Pedidos pendientes")
        self.c_revenue = StatCard("Ingresos")
        self.c_unread = StatCard("Mensajes sin leer")
        self.c_products = StatCard("Productos")
        outer.addWidget(stat_row([self.c_pending, self.c_revenue, self.c_unread, self.c_products]))

        middle = QHBoxLayout()
        middle.setSpacing(14)

        orders_card = Card()
        orders_card.body.addWidget(QLabel("Pedidos recientes"))
        self.recent_table = make_table(["Nº", "Cliente", "Total", "Estado", "Fecha"], stretch_col=1)
        orders_card.body.addWidget(self.recent_table)
        middle.addWidget(orders_card, 2)

        quote_card = Card()
        quote_title = QLabel("Cotización y márgenes")
        quote_title.setObjectName("SectionTitle")
        quote_card.body.addWidget(quote_title)
        form = QFormLayout()
        form.setSpacing(8)
        self.usd_input = QLineEdit()
        self.usd_input.setPlaceholderText("Ej: 1200")
        self.iibb_input = QLineEdit()
        self.iibb_input.setPlaceholderText("Ej: 3")
        form.addRow("Valor 1 USD (ARS)", self.usd_input)
        form.addRow("IIBB (%)", self.iibb_input)
        quote_card.body.addLayout(form)
        btn_row = QHBoxLayout()
        self.save_btn = button("Guardar", style="Primary", on_click=self._save_settings)
        self.update_prices_btn = button("Actualizar precios USD", on_click=self._update_prices)
        btn_row.addWidget(self.save_btn)
        btn_row.addWidget(self.update_prices_btn)
        btn_row.addStretch()
        quote_card.body.addLayout(btn_row)
        formula = QLabel("Fórmula: (Compra USD × Dólar × (1+IVA) × (1+IIBB) × (1+Gasto Variable)) + Flete + Ganancia")
        formula.setObjectName("Muted")
        formula.setWordWrap(True)
        quote_card.body.addWidget(formula)
        quote_card.body.addStretch()
        middle.addWidget(quote_card, 1)
        outer.addLayout(middle)

        bottom = QHBoxLayout()
        bottom.setSpacing(14)

        stock_card = Card()
        stock_title = QLabel("Stock bajo")
        stock_title.setObjectName("SectionTitle")
        stock_card.body.addWidget(stock_title)
        self.stock_table = make_table(["Producto", "Stock", "Precio"], stretch_col=0)
        stock_card.body.addWidget(self.stock_table)
        bottom.addWidget(stock_card, 2)

        quick_card = Card()
        quick_title = QLabel("Accesos rápidos")
        quick_title.setObjectName("SectionTitle")
        quick_card.body.addWidget(quick_title)
        self.quick_labels = {}
        for key, label in [
            ("products", "Productos"), ("orders", "Pedidos"), ("cash", "Caja"), ("users", "Usuarios"),
            ("repairs", "Servicio técnico"), ("invoicing", "Facturación"),
        ]:
            btn = button(label, on_click=lambda _=False, k=key: self.main.navigate_to(k))
            quick_card.body.addWidget(btn)
        quick_card.body.addStretch()
        bottom.addWidget(quick_card, 1)
        outer.addLayout(bottom, 1)

    def refresh(self):
        data = run_call(self, lambda: self.api.get("/dashboard/stats"))
        if not data:
            return
        self._data = data
        stats = data.get("stats") or {}
        self.c_pending.set_value(stats.get("pendingOrders", 0), "Requieren acción" if stats.get("pendingOrders") else "Al día")
        self.c_revenue.set_value(money(stats.get("revenue")))
        self.c_unread.set_value(stats.get("unreadMessages", 0))
        self.c_products.set_value(stats.get("productsCount", 0))

        settings = data.get("settings") or {}
        self.usd_input.setText(str(settings.get("usd_rate", "") or ""))
        self.iibb_input.setText(str(settings.get("iibb_percent", "") or ""))

        recent = data.get("recentOrders") or []
        rows = [[
            o.get("order_number", ""), o.get("customer_name", ""), money(o.get("total")),
            o.get("status", ""), fmt_date(o.get("created_at")),
        ] for o in recent]
        set_table_rows(self.recent_table, rows)

        low = data.get("lowStock") or []
        rows = [[p.get("name", ""), p.get("stock", 0), money(p.get("price"))] for p in low]
        set_table_rows(self.stock_table, rows)

    def _save_settings(self):
        payload = {"usd_rate": self.usd_input.text().strip(), "iibb_percent": self.iibb_input.text().strip()}
        result = run_call(self, lambda: self.api.put("/settings", payload), success_message="Configuración actualizada")
        if result is not None:
            self.main.set_status("Cotización y márgenes guardados")

    def _update_prices(self):
        if not confirm(self, "¿Actualizar los precios de todos los productos según la fórmula?"):
            return
        result = run_call(self, lambda: self.api.post("/products/update-prices"))
        if result is not None:
            self.main.set_status(f"Precios actualizados: {result.get('actualizados', 0)} productos")

    def _download_backup(self):
        path, _ = QFileDialog.getSaveFileName(self, "Guardar backup", "compushop-backup.sql", "SQL (*.sql)")
        if not path:
            return
        result = run_call(self, lambda: self.api.download("/dashboard/backup"))
        if not result:
            return
        content, _ = result
        try:
            with open(path, "wb") as handle:
                handle.write(content)
        except OSError as exc:
            self.main.set_status(f"No se pudo guardar el backup: {exc}")
            return
        self.main.set_status(f"Backup guardado en {path}")
