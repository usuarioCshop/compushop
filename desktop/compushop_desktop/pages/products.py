"""Products management page."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout,
    QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton, QTextEdit, QVBoxLayout, QWidget,
)

from ..widgets import (
    Card, PageHeader, button, confirm, fill_combo, make_table, money, run_call, selected_payload,
    set_table_rows, to_number,
)

EMPTY_PRODUCT = {
    "name": "", "description": "", "price": 0, "stock": 0, "category_id": None, "brand": "",
    "image": "", "barcode": "", "is_active": True, "is_promo": False, "flete": 0, "ganancia": 0,
    "gasto_variable": 0, "ingreso_bruto": 0, "purchase_price": 0, "vat_rate": 0,
}


class ProductDialog(QDialog):
    def __init__(self, parent, api, product: dict | None, categories: list[dict], brands: list[str],
                 usd_rate: float, iibb_percent: float):
        super().__init__(parent)
        self.api = api
        self.categories = list(categories)
        self.brands = list(brands)
        self.usd_rate = usd_rate
        self.iibb_percent = iibb_percent
        self.result_payload = None
        self.product = product or {}
        self.setWindowTitle("Editar producto" if product else "Nuevo producto")
        self.setMinimumWidth(640)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(10)

        form = QFormLayout()
        form.setSpacing(8)

        self.name_input = QLineEdit(self.product.get("name", ""))
        form.addRow("Nombre *", self.name_input)

        self.barcode_input = QLineEdit(self.product.get("barcode", "") or "")
        self.barcode_input.setPlaceholderText("Escanear o escribir el código")
        form.addRow("Código de barras", self.barcode_input)

        self.description_input = QTextEdit()
        self.description_input.setPlainText(self.product.get("description", "") or "")
        self.description_input.setFixedHeight(70)
        form.addRow("Descripción", self.description_input)

        price_row = QHBoxLayout()
        self.price_input = QLineEdit(str(self.product.get("price", 0) or 0))
        self.stock_input = QLineEdit(str(self.product.get("stock", 0) or 0))
        price_row.addWidget(self.price_input)
        price_row.addWidget(QLabel("Stock:"))
        price_row.addWidget(self.stock_input)
        form.addRow("Precio *", price_row)

        cat_row = QHBoxLayout()
        self.category_combo = QComboBox()
        self._load_categories(self.product.get("category_id"))
        self.add_category_btn = button("+", on_click=self._add_category)
        self.add_category_btn.setFixedWidth(34)
        cat_row.addWidget(self.category_combo, 1)
        cat_row.addWidget(self.add_category_btn)
        form.addRow("Categoría", cat_row)

        brand_row = QHBoxLayout()
        self.brand_combo = QComboBox()
        self.brand_combo.setEditable(True)
        self.brand_combo.addItem("")
        for brand in self.brands:
            self.brand_combo.addItem(brand)
        current_brand = self.product.get("brand", "") or ""
        self.brand_combo.setCurrentText(current_brand)
        brand_row.addWidget(self.brand_combo, 1)
        form.addRow("Marca", brand_row)

        image_row = QHBoxLayout()
        self.image_input = QLineEdit(self.product.get("image", "") or "")
        self.image_input.setPlaceholderText("/uploads/imagen.jpg")
        upload_btn = button("Subir imagen", on_click=self._upload_image)
        image_row.addWidget(self.image_input, 1)
        image_row.addWidget(upload_btn)
        form.addRow("Imagen", image_row)

        costs_row = QHBoxLayout()
        self.purchase_input = QLineEdit(str(self.product.get("purchase_price", 0) or 0))
        self.vat_input = QLineEdit(str(self.product.get("vat_rate", 0) or 0))
        costs_row.addWidget(QLabel("Compra USD:"))
        costs_row.addWidget(self.purchase_input)
        costs_row.addWidget(QLabel("IVA %:"))
        costs_row.addWidget(self.vat_input)
        form.addRow("Costos", costs_row)

        margins_row = QHBoxLayout()
        self.flete_input = QLineEdit(str(self.product.get("flete", 0) or 0))
        self.ganancia_input = QLineEdit(str(self.product.get("ganancia", 0) or 0))
        margins_row.addWidget(QLabel("Flete:"))
        margins_row.addWidget(self.flete_input)
        margins_row.addWidget(QLabel("Ganancia:"))
        margins_row.addWidget(self.ganancia_input)
        form.addRow("Márgenes", margins_row)

        extra_row = QHBoxLayout()
        self.gasto_input = QLineEdit(str(self.product.get("gasto_variable", 0) or 0))
        self.ingreso_bruto_input = QLineEdit(str(self.product.get("ingreso_bruto", 0) or 0))
        extra_row.addWidget(QLabel("Gasto variable %:"))
        extra_row.addWidget(self.gasto_input)
        extra_row.addWidget(QLabel("Ingreso bruto:"))
        extra_row.addWidget(self.ingreso_bruto_input)
        form.addRow("Otros", extra_row)

        layout.addLayout(form)

        computed_row = QHBoxLayout()
        self.computed_label = QLabel("")
        self.apply_price_btn = button("Aplicar al precio", on_click=self._apply_computed)
        computed_row.addWidget(QLabel("Precio de venta calculado:"))
        computed_row.addWidget(self.computed_label, 1)
        computed_row.addWidget(self.apply_price_btn)
        layout.addLayout(computed_row)
        for field in (self.purchase_input, self.vat_input, self.gasto_input, self.flete_input, self.ganancia_input):
            field.textChanged.connect(self._update_computed)

        checks = QHBoxLayout()
        self.active_check = QCheckBox("Activo")
        self.active_check.setChecked(bool(self.product.get("is_active", True)))
        self.promo_check = QCheckBox("En promoción")
        self.promo_check.setChecked(bool(self.product.get("is_promo", False)))
        checks.addWidget(self.active_check)
        checks.addWidget(self.promo_check)
        checks.addStretch()
        layout.addLayout(checks)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.Save).setObjectName("Primary")
        buttons.button(QDialogButtonBox.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self._update_computed()

    def _load_categories(self, selected):
        self.category_combo.clear()
        self.category_combo.addItem("Sin categoría", None)
        for cat in self.categories:
            self.category_combo.addItem(cat.get("name", ""), cat.get("id"))
        if selected is not None:
            idx = self.category_combo.findData(selected)
            if idx >= 0:
                self.category_combo.setCurrentIndex(idx)

    def _add_category(self):
        name, ok = QInputDialog.getText(self, "Nueva categoría", "Nombre de la categoría:")
        if not ok or not name.strip():
            return
        result = run_call(self, lambda: self.api.post("/categories", {"name": name.strip()}))
        if not result:
            return
        cat = result.get("category") or {}
        self.categories.append(cat)
        self.category_combo.addItem(cat.get("name", ""), cat.get("id"))
        self.category_combo.setCurrentIndex(self.category_combo.count() - 1)

    def _upload_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Seleccionar imagen", "", "Imágenes (*.jpg *.jpeg *.png *.webp *.gif)")
        if not path:
            return
        result = run_call(self, lambda: self.api.upload("/upload", "image", path))
        if result and (result.get("url") or result.get("path")):
            self.image_input.setText(result.get("url") or result.get("path"))

    def _computed_price(self):
        purchase = to_number(self.purchase_input.text())
        if purchase <= 0 or not self.usd_rate:
            return None
        vat = to_number(self.vat_input.text())
        gv = to_number(self.gasto_input.text())
        base = purchase * self.usd_rate * (1 + vat / 100) * (1 + self.iibb_percent / 100) * (1 + gv / 100)
        return round(base + to_number(self.flete_input.text()) + to_number(self.ganancia_input.text()), 2)

    def _update_computed(self):
        computed = self._computed_price()
        if computed is None:
            self.computed_label.setText("Completá compra USD + cotización dólar")
            self.apply_price_btn.setEnabled(False)
        else:
            self.computed_label.setText(money(computed, 2))
            self.apply_price_btn.setEnabled(True)

    def _apply_computed(self):
        computed = self._computed_price()
        if computed is not None:
            self.price_input.setText(f"{computed:.2f}")

    def _save(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Falta el nombre", "El nombre del producto es obligatorio.")
            return
        payload = {
            "name": name,
            "description": self.description_input.toPlainText().strip(),
            "price": to_number(self.price_input.text()),
            "stock": int(to_number(self.stock_input.text())),
            "category_id": self.category_combo.currentData(),
            "brand": self.brand_combo.currentText().strip(),
            "image": self.image_input.text().strip(),
            "barcode": self.barcode_input.text().strip(),
            "is_active": self.active_check.isChecked(),
            "is_promo": self.promo_check.isChecked(),
            "flete": to_number(self.flete_input.text()),
            "ganancia": to_number(self.ganancia_input.text()),
            "gasto_variable": to_number(self.gasto_input.text()),
            "ingreso_bruto": to_number(self.ingreso_bruto_input.text()),
            "purchase_price": to_number(self.purchase_input.text()),
            "vat_rate": to_number(self.vat_input.text()),
        }
        product_id = self.product.get("id")
        if product_id:
            result = run_call(self, lambda: self.api.put(f"/products/{product_id}", payload))
        else:
            result = run_call(self, lambda: self.api.post("/products", payload))
        if result is not None:
            self.result_payload = payload
            self.accept()


class ProductsPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.products: list[dict] = []
        self.categories: list[dict] = []
        self.usd_rate = 0.0
        self.iibb_percent = 0.0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Productos", "Catálogo, stock y precios en un solo lugar."))
        top.addStretch()
        top.addWidget(button("Exportar", on_click=self._export))
        top.addWidget(button("Importar", on_click=self._import))
        top.addWidget(button("Nuevo producto", style="Primary", on_click=self._create))
        layout.addLayout(top)

        filters = Card()
        frow = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre, marca, slug o código de barras...")
        self.search_input.textChanged.connect(self._apply_filters)
        self.category_filter = QComboBox()
        self.category_filter.currentIndexChanged.connect(self._apply_filters)
        self.brand_filter = QComboBox()
        self.brand_filter.currentIndexChanged.connect(self._apply_filters)
        self.no_image_check = QCheckBox("Sin imagen")
        self.no_image_check.stateChanged.connect(self._apply_filters)
        self.no_stock_check = QCheckBox("Sin stock")
        self.no_stock_check.stateChanged.connect(self._apply_filters)
        frow.addWidget(self.search_input, 2)
        frow.addWidget(self.category_filter, 1)
        frow.addWidget(self.brand_filter, 1)
        frow.addWidget(self.no_image_check)
        frow.addWidget(self.no_stock_check)
        filters.body.addLayout(frow)
        layout.addWidget(filters)

        self.table = make_table(["Producto", "Código", "Categoría", "Precio", "Stock", "Estado", "Marca"], stretch_col=0)
        self.table.doubleClicked.connect(lambda *_: self._edit())
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button("Editar", on_click=self._edit))
        actions.addWidget(button("Eliminar", style="Danger", on_click=self._delete))
        layout.addLayout(actions)

    def refresh(self):
        products = run_call(self, lambda: self.api.get("/products", {"active": "all", "limit": 1000}))
        if products is None:
            return
        self.products = products.get("products") or []
        cats = run_call(self, lambda: self.api.get("/categories"))
        if cats is not None:
            self.categories = cats.get("categories") or []
        settings = run_call(self, lambda: self.api.get("/settings"))
        if settings is not None:
            s = settings.get("settings") or {}
            self.usd_rate = to_number(s.get("usd_rate"))
            self.iibb_percent = to_number(s.get("iibb_percent"))
        self._populate_filters()
        self._apply_filters()

    def _populate_filters(self):
        self.category_filter.blockSignals(True)
        self.brand_filter.blockSignals(True)
        self.category_filter.clear()
        self.category_filter.addItem("Todas las categorías", None)
        for cat in self.categories:
            self.category_filter.addItem(cat.get("name", ""), cat.get("id"))
        brands = sorted({str(p.get("brand") or "").strip() for p in self.products if str(p.get("brand") or "").strip()}, key=str.lower)
        self.brand_filter.clear()
        self.brand_filter.addItem("Todas las marcas", "")
        for brand in brands:
            self.brand_filter.addItem(brand, brand)
        self.category_filter.blockSignals(False)
        self.brand_filter.blockSignals(False)

    def _apply_filters(self):
        query = self.search_input.text().strip().lower()
        cat_id = self.category_filter.currentData()
        brand = self.brand_filter.currentData()
        no_image = self.no_image_check.isChecked()
        no_stock = self.no_stock_check.isChecked()

        rows = []
        payloads = []
        for p in self.products:
            haystack = " ".join(str(p.get(k) or "") for k in ("name", "slug", "brand", "barcode")).lower()
            if query and query not in haystack:
                continue
            if cat_id is not None and str(p.get("category_id")) != str(cat_id):
                continue
            if brand and str(p.get("brand") or "").strip().lower() != str(brand).strip().lower():
                continue
            if no_image and p.get("image"):
                continue
            if no_stock and to_number(p.get("stock")) != 0:
                continue
            state = "Activo" if p.get("is_active") else "Inactivo"
            if p.get("is_promo"):
                state += " · Promo"
            rows.append([
                p.get("name", ""), p.get("barcode") or "—", p.get("category_name") or "—",
                money(p.get("price")), p.get("stock", 0), state, p.get("brand") or "—",
            ])
            payloads.append(p)
        set_table_rows(self.table, rows, payloads)
        self.main.set_status(f"Mostrando {len(rows)} de {len(self.products)} productos")

    def _create(self):
        dialog = ProductDialog(self, self.api, None, self.categories, self._brands(), self.usd_rate, self.iibb_percent)
        if dialog.exec() == QDialog.Accepted:
            self.refresh()
            self.main.set_status("Producto creado")

    def _edit(self):
        product = selected_payload(self.table)
        if not product:
            return
        dialog = ProductDialog(self, self.api, product, self.categories, self._brands(), self.usd_rate, self.iibb_percent)
        if dialog.exec() == QDialog.Accepted:
            self.refresh()
            self.main.set_status("Producto actualizado")

    def _brands(self):
        return sorted({str(p.get("brand") or "").strip() for p in self.products if str(p.get("brand") or "").strip()}, key=str.lower)

    def _delete(self):
        product = selected_payload(self.table)
        if not product:
            return
        if not confirm(self, f"¿Eliminar el producto «{product.get('name', '')}»?"):
            return
        if run_call(self, lambda: self.api.delete(f"/products/{product.get('id')}")) is not None:
            self.refresh()
            self.main.set_status("Producto eliminado")

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(self, "Exportar productos", "productos.xlsx", "Excel (*.xlsx)")
        if not path:
            return
        result = run_call(self, lambda: self.api.download("/products/export"))
        if not result:
            return
        content, _ = result
        try:
            with open(path, "wb") as handle:
                handle.write(content)
        except OSError as exc:
            QMessageBox.warning(self, "Error", str(exc))
            return
        self.main.set_status(f"Productos exportados a {path}")

    def _import(self):
        path, _ = QFileDialog.getOpenFileName(self, "Importar productos", "", "Planillas (*.xlsx *.xls *.csv)")
        if not path:
            return
        result = run_call(self, lambda: self.api.upload("/products/import", "file", path))
        if result is None:
            return
        reporte = result.get("reporte") or {}
        errors = reporte.get("errores") or []
        message = f"Creados: {reporte.get('creados', 0)}\nActualizados: {reporte.get('actualizados', 0)}\nErrores: {len(errors)}"
        if errors:
            message += "\n\n" + "\n".join(f"Fila {e.get('fila')}: {e.get('motivo')}" for e in errors[:20])
        QMessageBox.information(self, "Informe de importación", message)
        self.refresh()
