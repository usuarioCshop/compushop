"""Cash management page (resumen, movimientos, egresos, categorías, sesiones)."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPlainTextEdit, QTabWidget, QVBoxLayout, QWidget,
)

from ..widgets import (
    Card, PageHeader, StatCard, button, confirm, fill_combo, fmt_date, make_table, money,
    run_call, selected_payload, set_table_rows, stat_row, to_number,
)

STATUS_LABEL = {
    "cobrado": "Cobrado",
    "pendiente_verificacion": "Pendiente de verificación",
    "pendiente_cobro": "Pendiente de cobro",
    "registrado": "Registrado",
    "anulado": "Anulado",
}
ORIGIN_LABEL = {
    "factura": "Factura",
    "pedido": "Pedido",
    "reparacion": "Reparación",
    "ingreso_manual": "Ingreso manual",
    "egreso_manual": "Egreso manual",
}
PAYMENT_LABEL = {"efectivo": "Efectivo", "transferencia": "Transferencia", "cuenta_corriente": "Cuenta corriente", "otro": "Otro"}


def _today() -> str:
    return date.today().isoformat()


class MovementDialog(QDialog):
    def __init__(self, parent, api, movement: dict | None, categories: list[dict], default_type: str = "ingreso"):
        super().__init__(parent)
        self.api = api
        self.movement = movement or {}
        self.categories = categories
        self.default_type = default_type
        self.is_edit = bool(movement)
        self.movement_type = default_type
        self.setWindowTitle("Editar egreso" if movement else ("Nuevo ingreso" if default_type == "ingreso" else "Nuevo egreso"))
        self.setMinimumWidth(500)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        form = QFormLayout()
        form.setSpacing(8)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.setDate(QDate.fromString(str(self.movement.get("movement_date") or _today())[:10], "yyyy-MM-dd"))
        form.addRow("Fecha", self.date_edit)

        self.amount_input = QLineEdit(str(self.movement.get("amount", "") or ""))
        form.addRow("Monto *", self.amount_input)

        self.description_input = QLineEdit(self.movement.get("description", "") or "")
        form.addRow("Concepto *", self.description_input)

        self.payment_combo = QComboBox()
        if default_type == "egreso":
            for key in ("efectivo", "transferencia", "otro"):
                self.payment_combo.addItem(PAYMENT_LABEL[key], key)
        else:
            for key in ("efectivo", "transferencia", "cuenta_corriente"):
                self.payment_combo.addItem(PAYMENT_LABEL[key], key)
        current_pm = self.movement.get("payment_method")
        idx = self.payment_combo.findData(current_pm)
        if idx >= 0:
            self.payment_combo.setCurrentIndex(idx)
        form.addRow("Medio de pago *", self.payment_combo)

        self.category_combo = QComboBox()
        self.category_combo.addItem("Sin categoría", None)
        for cat in categories:
            self.category_combo.addItem(cat.get("name", ""), cat.get("id"))
        cat_idx = self.category_combo.findData(self.movement.get("category_id"))
        if cat_idx >= 0:
            self.category_combo.setCurrentIndex(cat_idx)
        if default_type == "egreso":
            form.addRow("Categoría *", self.category_combo)
        else:
            form.addRow("Categoría", self.category_combo)

        self.counterparty_input = QLineEdit(self.movement.get("counterparty", "") or "")
        form.addRow("Contraparte", self.counterparty_input)
        self.reference_input = QLineEdit(self.movement.get("reference", "") or "")
        form.addRow("Referencia", self.reference_input)
        self.notes_input = QPlainTextEdit(self.movement.get("notes", "") or "")
        self.notes_input.setFixedHeight(60)
        form.addRow("Notas", self.notes_input)
        layout.addLayout(form)

        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("Cancelar", on_click=self.reject))
        row.addWidget(button("Guardar", style="Primary", on_click=self._save))
        layout.addLayout(row)

    def _save(self):
        description = self.description_input.text().strip()
        amount = to_number(self.amount_input.text())
        if not description:
            QMessageBox.warning(self, "Falta el concepto", "Ingresá el concepto del movimiento.")
            return
        if amount <= 0:
            QMessageBox.warning(self, "Monto inválido", "El monto debe ser mayor a 0.")
            return
        payment = self.payment_combo.currentData()
        category_id = self.category_combo.currentData()
        if self.default_type == "egreso" and not category_id:
            QMessageBox.warning(self, "Falta la categoría", "Seleccioná una categoría para el egreso.")
            return
        payload = {
            "movement_date": self.date_edit.date().toString("yyyy-MM-dd"),
            "amount": amount,
            "description": description,
            "payment_method": payment,
            "category_id": category_id,
            "reference": self.reference_input.text().strip() or None,
            "counterparty": self.counterparty_input.text().strip() or None,
            "notes": self.notes_input.toPlainText().strip() or None,
        }
        if self.is_edit:
            result = run_call(self, lambda: self.api.put(f"/cash/movements/{self.movement.get('id')}", payload))
        else:
            payload["movement_type"] = self.default_type
            result = run_call(self, lambda: self.api.post("/cash/movements", payload))
        if result is not None:
            self.accept()


class CashPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.bootstrap: dict = {}
        self.categories: list[dict] = []
        self.movements: list[dict] = []
        self.session: dict | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Caja", "Ingresos, egresos, arqueo y cierre diario."))
        top.addStretch()
        self.session_label = QLabel("")
        self.session_label.setObjectName("Muted")
        top.addWidget(self.session_label)
        top.addWidget(button("Actualizar", on_click=self.refresh))
        self.open_btn = button("Abrir caja", style="Success", on_click=self._open_session_dialog)
        self.close_btn = button("Cerrar caja", style="Warning", on_click=self._close_session_dialog)
        top.addWidget(self.open_btn)
        top.addWidget(self.close_btn)
        layout.addLayout(top)

        # Filters + stats shared by bootstrap
        filter_card = Card()
        frow = QHBoxLayout()
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        self.date_from.setDisplayFormat("yyyy-MM-dd")
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDisplayFormat("yyyy-MM-dd")
        self.date_from.dateChanged.connect(self._date_filter_changed)
        self.date_to.dateChanged.connect(self._date_filter_changed)
        frow.addWidget(QLabel("Desde:"))
        frow.addWidget(self.date_from)
        frow.addWidget(QLabel("Hasta:"))
        frow.addWidget(self.date_to)
        frow.addStretch()
        frow.addWidget(button("Aplicar", style="Primary", on_click=self.refresh))
        filter_card.body.addLayout(frow)
        layout.addWidget(filter_card)

        self.c_collected = StatCard("Ingresos cobrados")
        self.c_pending = StatCard("Ingresos pendientes")
        self.c_expenses = StatCard("Egresos")
        self.c_net = StatCard("Saldo neto")
        self.c_cash = StatCard("Efectivo en caja")
        layout.addWidget(stat_row([self.c_collected, self.c_pending, self.c_expenses, self.c_net, self.c_cash]))

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        # ------------------------------------------------ Movimientos tab
        mov_page = QWidget()
        mov_layout = QVBoxLayout(mov_page)
        mov_layout.setContentsMargins(12, 12, 12, 12)
        mov_layout.setSpacing(8)
        mrow = QHBoxLayout()
        self.type_filter = QComboBox()
        self.type_filter.addItem("Todos", "")
        self.type_filter.addItem("Ingresos", "ingreso")
        self.type_filter.addItem("Egresos", "egreso")
        self.type_filter.currentIndexChanged.connect(self._load_movements)
        self.status_filter = QComboBox()
        self.status_filter.addItem("Todos los estados", "")
        for key, label in STATUS_LABEL.items():
            self.status_filter.addItem(label, key)
        self.status_filter.currentIndexChanged.connect(self._load_movements)
        self.payment_filter = QComboBox()
        self.payment_filter.addItem("Todos los medios", "")
        for key, label in PAYMENT_LABEL.items():
            self.payment_filter.addItem(label, key)
        self.payment_filter.currentIndexChanged.connect(self._load_movements)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar concepto, referencia o contraparte...")
        self.search_input.returnPressed.connect(self._load_movements)
        mrow.addWidget(self.type_filter)
        mrow.addWidget(self.status_filter)
        mrow.addWidget(self.payment_filter)
        mrow.addWidget(self.search_input, 1)
        mrow.addWidget(button("Filtrar", on_click=self._load_movements))
        mov_layout.addLayout(mrow)

        self.mov_table = make_table(
            ["Fecha", "Tipo", "Concepto", "Origen", "Medio", "Estado", "Monto", "Categoría"],
            stretch_col=2,
        )
        mov_layout.addWidget(self.mov_table, 1)

        actions = QHBoxLayout()
        actions.addWidget(button("Nuevo ingreso", style="Success", on_click=lambda: self._new_movement("ingreso")))
        actions.addWidget(button("Nuevo egreso", style="Danger", on_click=lambda: self._new_movement("egreso")))
        actions.addStretch()
        self.edit_mov_btn = button("Editar egreso", on_click=self._edit_movement)
        self.confirm_mov_btn = button("Confirmar cobro", on_click=self._confirm_movement)
        self.void_mov_btn = button("Anular", on_click=self._void_movement)
        self.delete_mov_btn = button("Eliminar", on_click=self._delete_movement)
        for btn in (self.edit_mov_btn, self.confirm_mov_btn, self.void_mov_btn, self.delete_mov_btn):
            actions.addWidget(btn)
        mov_layout.addLayout(actions)
        self.tabs.addTab(mov_page, "Movimientos")

        # ------------------------------------------------ Pending incomes tab
        pend_page = QWidget()
        pend_layout = QVBoxLayout(pend_page)
        pend_layout.setContentsMargins(12, 12, 12, 12)
        self.pending_table = make_table(
            ["Fecha", "Concepto", "Origen", "Medio", "Estado", "Monto"], stretch_col=1
        )
        pend_layout.addWidget(self.pending_table, 1)
        pend_actions = QHBoxLayout()
        pend_actions.addStretch()
        pend_actions.addWidget(button("Confirmar cobro seleccionado", style="Primary", on_click=self._confirm_pending))
        pend_layout.addLayout(pend_actions)
        self.tabs.addTab(pend_page, "Ingresos pendientes")

        # ------------------------------------------------ Resumen por origen
        origin_page = QWidget()
        origin_layout = QVBoxLayout(origin_page)
        origin_layout.setContentsMargins(12, 12, 12, 12)
        self.origin_table = make_table(["Origen", "Cobrado", "Pendiente"], stretch_col=0)
        origin_layout.addWidget(self.origin_table, 1)
        self.tabs.addTab(origin_page, "Por origen")

        # ------------------------------------------------ Categorías
        cat_page = QWidget()
        cat_layout = QVBoxLayout(cat_page)
        cat_layout.setContentsMargins(12, 12, 12, 12)
        self.cat_table = make_table(["Nombre", "Estado"], stretch_col=0)
        cat_layout.addWidget(self.cat_table, 1)
        cat_actions = QHBoxLayout()
        cat_actions.addWidget(button("Nueva categoría", style="Primary", on_click=self._create_category))
        cat_actions.addStretch()
        cat_layout.addLayout(cat_actions)
        self.tabs.addTab(cat_page, "Categorías")

        # ------------------------------------------------ Sesiones
        sess_page = QWidget()
        sess_layout = QVBoxLayout(sess_page)
        sess_layout.setContentsMargins(12, 12, 12, 12)
        self.sess_table = make_table(
            ["Fecha", "Estado", "Saldo inicial", "Abierta", "Cerrada", "Observaciones"], stretch_col=5
        )
        sess_layout.addWidget(self.sess_table, 1)
        self.tabs.addTab(sess_page, "Sesiones")

    # ------------------------------------------------------------- loading
    def refresh(self):
        params = {
            "date_from": self.date_from.date().toString("yyyy-MM-dd"),
            "date_to": self.date_to.date().toString("yyyy-MM-dd"),
            "limit": 100,
        }
        data = run_call(self, lambda: self.api.get("/cash/bootstrap", params))
        if data is None:
            return
        self.bootstrap = data
        default_dates = data.get("default_dates") or {}
        if not self._dates_initialized:
            self._set_dates(default_dates.get("date_from"), default_dates.get("date_to"))
            self._dates_initialized = True
        self.categories = data.get("categories") or []
        self.session = data.get("session")
        self._render()

    _dates_initialized = False

    def _set_dates(self, date_from, date_to):
        today = _today()
        if not date_from:
            date_from = self.session.get("session_date") if self.session else today
        if not date_to:
            date_to = date_from or today
        self.date_from.blockSignals(True)
        self.date_to.blockSignals(True)
        self.date_from.setDate(QDate.fromString(str(date_from)[:10], "yyyy-MM-dd"))
        self.date_to.setDate(QDate.fromString(str(date_to)[:10], "yyyy-MM-dd"))
        self.date_from.blockSignals(False)
        self.date_to.blockSignals(False)

    def _date_filter_changed(self):
        if self._dates_initialized:
            self._load_movements()
            self.refresh()

    def _render(self):
        summary = self.bootstrap.get("summary") or {}
        cash_balance = self.bootstrap.get("cash_balance") or {}
        self.c_collected.set_value(money(summary.get("ingresos_cobrados")))
        self.c_pending.set_value(money(summary.get("ingresos_pendientes")))
        self.c_expenses.set_value(money(summary.get("egresos_total")))
        self.c_net.set_value(money(summary.get("saldo_neto")))
        expected = cash_balance.get("expected_cash", cash_balance.get("saldo_esperado"))
        if expected is None:
            expected = cash_balance.get("cash_expected")
        self.c_cash.set_value(money(expected) if expected is not None else "—")

        session = self.session
        is_open = bool(session and session.get("status") == "abierta")
        if is_open:
            self.session_label.setText(
                f"Caja abierta · {fmt_date(session.get('session_date'))} · saldo inicial {money(session.get('opening_balance'))}"
            )
        else:
            self.session_label.setText("Caja cerrada")
        self.open_btn.setEnabled(not is_open)
        self.close_btn.setEnabled(is_open)

        movements = self.bootstrap.get("movements") or []
        self._set_movements(movements)

        pending = self.bootstrap.get("pendingIncomes") or []
        rows = [[
            fmt_date(m.get("movement_date")),
            m.get("description", ""),
            ORIGIN_LABEL.get(m.get("origin_type"), m.get("origin_type", "")),
            PAYMENT_LABEL.get(m.get("payment_method"), m.get("payment_method", "")),
            STATUS_LABEL.get(m.get("status"), m.get("status", "")),
            money(m.get("amount")),
        ] for m in pending]
        set_table_rows(self.pending_table, rows, pending)

        by_origin = self.bootstrap.get("by_origin") or []
        rows = [[
            ORIGIN_LABEL.get(item.get("origin_type"), item.get("origin_type", "")),
            money(item.get("cobrado")),
            money(item.get("pendiente")),
        ] for item in by_origin]
        set_table_rows(self.origin_table, rows)

        cat_rows = [[c.get("name", ""), "Activa" if c.get("is_active", True) else "Inactiva"] for c in self.categories]
        set_table_rows(self.cat_table, cat_rows, self.categories)

        sessions = self.bootstrap.get("sessions") or []
        rows = [[
            fmt_date(s.get("session_date")),
            "Abierta" if s.get("status") == "abierta" else "Cerrada",
            money(s.get("opening_balance")),
            fmt_date(s.get("opened_at"), True),
            fmt_date(s.get("closed_at"), True),
            s.get("notes") or "—",
        ] for s in sessions]
        set_table_rows(self.sess_table, rows)

    def _set_movements(self, movements: list[dict]):
        self.movements = movements
        rows = [[
            fmt_date(m.get("movement_date")),
            "Ingreso" if m.get("movement_type") == "ingreso" else "Egreso",
            m.get("description", ""),
            ORIGIN_LABEL.get(m.get("origin_type"), m.get("origin_type", "")),
            PAYMENT_LABEL.get(m.get("payment_method"), m.get("payment_method", "")),
            STATUS_LABEL.get(m.get("status"), m.get("status", "")),
            money(m.get("amount")),
            m.get("category_name") or "—",
        ] for m in movements]
        set_table_rows(self.mov_table, rows, movements)
        self.main.set_status(f"{len(movements)} movimientos en el período")

    def _load_movements(self):
        params = {
            "limit": 200,
            "date_from": self.date_from.date().toString("yyyy-MM-dd"),
            "date_to": self.date_to.date().toString("yyyy-MM-dd"),
        }
        if self.type_filter.currentData():
            params["movement_type"] = self.type_filter.currentData()
        if self.status_filter.currentData():
            params["status"] = self.status_filter.currentData()
        if self.payment_filter.currentData():
            params["payment_method"] = self.payment_filter.currentData()
        if self.search_input.text().strip():
            params["search"] = self.search_input.text().strip()
        data = run_call(self, lambda: self.api.get("/cash/movements", params))
        if data is None:
            return
        self._set_movements(data.get("movements") or [])

    # ------------------------------------------------------------- actions
    def _new_movement(self, movement_type: str):
        dialog = MovementDialog(self, self.api, None, self._active_categories(), movement_type)
        if dialog.exec() == QDialog.Accepted:
            self.refresh()

    def _edit_movement(self):
        movement = selected_payload(self.mov_table)
        if not movement:
            return
        if movement.get("movement_type") != "egreso":
            QMessageBox.information(self, "Solo egresos", "Solo los egresos manuales se pueden editar.")
            return
        if movement.get("origin_type") != "egreso_manual":
            QMessageBox.information(self, "No editable", "Este movimiento no es un egreso manual editable.")
            return
        dialog = MovementDialog(self, self.api, movement, self._active_categories(), "egreso")
        if dialog.exec() == QDialog.Accepted:
            self.refresh()

    def _confirm_movement(self):
        movement = selected_payload(self.mov_table)
        if not movement:
            return
        if movement.get("status") not in ("pendiente_verificacion", "pendiente_cobro"):
            QMessageBox.information(self, "Sin acción", "Solo los ingresos pendientes se pueden confirmar.")
            return
        if not confirm(self, f"¿Confirmar el cobro de {money(movement.get('amount'))} — {movement.get('description', '')}?"):
            return
        if run_call(self, lambda: self.api.post(f"/cash/movements/{movement.get('id')}/confirm")) is not None:
            self.refresh()
            self.main.set_status("Cobro confirmado")

    def _confirm_pending(self):
        movement = selected_payload(self.pending_table)
        if not movement:
            return
        if not confirm(self, f"¿Confirmar el cobro de {money(movement.get('amount'))}?"):
            return
        if run_call(self, lambda: self.api.post(f"/cash/movements/{movement.get('id')}/confirm")) is not None:
            self.refresh()
            self.main.set_status("Cobro confirmado")

    def _void_movement(self):
        movement = selected_payload(self.mov_table)
        if not movement:
            return
        if not confirm(self, f"¿Anular el movimiento «{movement.get('description', '')}»?"):
            return
        if run_call(self, lambda: self.api.post(f"/cash/movements/{movement.get('id')}/void", {"reason": "Anulado desde escritorio"})) is not None:
            self.refresh()
            self.main.set_status("Movimiento anulado")

    def _delete_movement(self):
        movement = selected_payload(self.mov_table)
        if not movement:
            return
        if not confirm(self, f"¿Eliminar definitivamente el movimiento «{movement.get('description', '')}»?"):
            return
        if run_call(self, lambda: self.api.delete(f"/cash/movements/{movement.get('id')}")) is not None:
            self.refresh()
            self.main.set_status("Movimiento eliminado")

    def _create_category(self):
        from PySide6.QtWidgets import QInputDialog
        name, ok = QInputDialog.getText(self, "Nueva categoría de egreso", "Nombre:")
        if not ok or not name.strip():
            return
        if run_call(self, lambda: self.api.post("/cash/categories", {"name": name.strip()})) is not None:
            self.refresh()
            self.main.set_status("Categoría creada")

    def _open_session_dialog(self):
        layout_dialog = QDialog(self)
        layout_dialog.setWindowTitle("Abrir caja")
        layout_dialog.setMinimumWidth(420)
        layout_dialog.setModal(True)
        v = QVBoxLayout(layout_dialog)
        form = QFormLayout()
        balance_input = QLineEdit("0")
        notes_input = QLineEdit()
        form.addRow("Saldo inicial (efectivo)", balance_input)
        form.addRow("Observaciones", notes_input)
        v.addLayout(form)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("Cancelar", on_click=layout_dialog.reject))
        row.addWidget(button("Abrir caja", style="Success", on_click=layout_dialog.accept))
        v.addLayout(row)
        if layout_dialog.exec() != QDialog.Accepted:
            return
        balance = to_number(balance_input.text())
        if balance < 0:
            QMessageBox.warning(self, "Saldo inválido", "El saldo inicial no puede ser negativo.")
            return
        payload = {"session_date": _today(), "opening_balance": balance, "notes": notes_input.text().strip() or None}
        if run_call(self, lambda: self.api.post("/cash/sessions/open", payload)) is not None:
            self._dates_initialized = False
            self.refresh()
            self.main.set_status("Sesión de caja abierta")

    def _close_session_dialog(self):
        if not self.session or self.session.get("status") != "abierta":
            return
        layout_dialog = QDialog(self)
        layout_dialog.setWindowTitle("Cerrar caja")
        layout_dialog.setMinimumWidth(440)
        layout_dialog.setModal(True)
        v = QVBoxLayout(layout_dialog)
        form = QFormLayout()
        counted_input = QLineEdit()
        counted_input.setPlaceholderText("Efectivo contado (arqueo)")
        notes_input = QLineEdit()
        form.addRow("Efectivo contado *", counted_input)
        form.addRow("Observaciones", notes_input)
        v.addLayout(form)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(button("Cancelar", on_click=layout_dialog.reject))
        row.addWidget(button("Cerrar caja", style="Warning", on_click=layout_dialog.accept))
        v.addLayout(row)
        if layout_dialog.exec() != QDialog.Accepted:
            return
        counted = to_number(counted_input.text(), -1)
        if counted < 0 or not counted_input.text().strip():
            QMessageBox.warning(self, "Arqueo inválido", "Ingresá el efectivo contado.")
            return
        payload = {"counted_cash": counted, "notes": notes_input.text().strip() or None}
        if run_call(self, lambda: self.api.post(f"/cash/sessions/{self.session.get('id')}/close", payload)) is not None:
            self.refresh()
            self.main.set_status("Sesión de caja cerrada")

    def _active_categories(self):
        return [c for c in self.categories if c.get("is_active", True)]
