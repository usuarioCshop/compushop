"""Users management page."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QVBoxLayout, QWidget,
)

from ..widgets import (
    Card, PageHeader, button, confirm, fmt_date, make_table, run_call, selected_payload,
    set_table_rows,
)

ROLE_LABEL = {
    "superadmin": "Super administrador",
    "admin": "Administrador",
    "tecnico": "Técnico",
    "customer": "Cliente",
}


class UserDialog(QDialog):
    def __init__(self, parent, api, user: dict | None):
        super().__init__(parent)
        self.api = api
        self.user = user or {}
        self.is_edit = bool(user)
        self.setWindowTitle("Editar usuario" if user else "Nuevo usuario")
        self.setMinimumWidth(480)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        form = QFormLayout()
        form.setSpacing(8)

        self.name_input = QLineEdit(self.user.get("name", "") or "")
        form.addRow("Nombre *", self.name_input)
        self.email_input = QLineEdit(self.user.get("email", "") or "")
        form.addRow("Email *", self.email_input)
        self.dni_input = QLineEdit(str(self.user.get("dni") or ""))
        form.addRow("DNI", self.dni_input)
        self.phone_input = QLineEdit(self.user.get("phone", "") or "")
        form.addRow("Teléfono", self.phone_input)
        self.address_input = QLineEdit(self.user.get("address", "") or "")
        form.addRow("Domicilio", self.address_input)

        self.role_combo = QComboBox()
        roles = ["customer", "tecnico", "admin"]
        if self.is_edit:
            roles = ["customer", "tecnico", "admin", "superadmin"]
        for role in roles:
            self.role_combo.addItem(ROLE_LABEL[role], role)
        current_role = self.user.get("role") or "customer"
        idx = self.role_combo.findData(current_role)
        if idx >= 0:
            self.role_combo.setCurrentIndex(idx)
        elif self.is_edit:
            self.role_combo.addItem(ROLE_LABEL.get(current_role, current_role), current_role)
            self.role_combo.setCurrentIndex(self.role_combo.count() - 1)
        form.addRow("Rol", self.role_combo)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText(
            "Dejar vacío para no cambiar" if self.is_edit else "Mínimo 8 caracteres"
        )
        form.addRow("Contraseña *" if not self.is_edit else "Nueva contraseña", self.password_input)

        layout.addLayout(form)

        hint = QLabel(
            "Solo el super administrador puede crear usuarios, modificar cuentas admin o cambiar roles."
            if not self.is_edit else
            "Las cuentas admin solo las gestiona el super administrador."
        )
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.Save).setObjectName("Primary")
        buttons.button(QDialogButtonBox.Cancel).setText("Cancelar")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _save(self):
        name = self.name_input.text().strip()
        email = self.email_input.text().strip()
        password = self.password_input.text()
        role = self.role_combo.currentData()
        if not name or not email:
            QMessageBox.warning(self, "Faltan datos", "Nombre y email son obligatorios.")
            return
        if not self.is_edit and len(password) < 8:
            QMessageBox.warning(self, "Contraseña inválida", "La contraseña debe tener al menos 8 caracteres.")
            return
        if password and len(password) < 8:
            QMessageBox.warning(self, "Contraseña inválida", "La contraseña debe tener al menos 8 caracteres.")
            return
        payload = {
            "name": name,
            "email": email,
            "dni": self.dni_input.text().strip() or None,
            "phone": self.phone_input.text().strip() or None,
            "address": self.address_input.text().strip() or None,
            "role": role,
        }
        if password:
            payload["password"] = password
        if self.is_edit:
            result = run_call(self, lambda: self.api.put(f"/users/{self.user.get('id')}", payload))
        else:
            result = run_call(self, lambda: self.api.post("/users", payload))
        if result is not None:
            self.accept()


class UsersPage(QWidget):
    def __init__(self, api, main_window):
        super().__init__()
        self.api = api
        self.main = main_window
        self.users: list[dict] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)

        top = QHBoxLayout()
        top.addWidget(PageHeader("Usuarios", "Cuentas, roles y accesos."))
        top.addStretch()
        self.new_btn = button("Nuevo usuario", style="Primary", on_click=self._create)
        top.addWidget(self.new_btn)
        layout.addLayout(top)

        filters = Card()
        row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre, email o DNI...")
        self.search_input.returnPressed.connect(self.refresh)
        self.role_filter = QComboBox()
        self.role_filter.addItem("Todos los roles", "")
        for role, label in ROLE_LABEL.items():
            self.role_filter.addItem(label, role)
        self.role_filter.currentIndexChanged.connect(self.refresh)
        row.addWidget(self.search_input, 2)
        row.addWidget(self.role_filter, 1)
        row.addWidget(button("Buscar", style="Primary", on_click=self.refresh))
        filters.body.addLayout(row)
        layout.addWidget(filters)

        self.table = make_table(
            ["Nombre", "Email", "DNI", "Rol", "Teléfono", "Alta"], stretch_col=0
        )
        self.table.doubleClicked.connect(lambda *_: self._edit())
        layout.addWidget(self.table, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(button("Editar", on_click=self._edit))
        actions.addWidget(button("Eliminar", style="Danger", on_click=self._delete))
        layout.addLayout(actions)

    def refresh(self):
        params = {"limit": 100}
        if self.search_input.text().strip():
            params["search"] = self.search_input.text().strip()
        if self.role_filter.currentData():
            params["role"] = self.role_filter.currentData()
        data = run_call(self, lambda: self.api.get("/users", params))
        if data is None:
            return
        self.users = data.get("users") or []
        rows = [[
            u.get("name", ""),
            u.get("email", ""),
            u.get("dni") or "—",
            ROLE_LABEL.get(u.get("role"), u.get("role", "")),
            u.get("phone") or "—",
            fmt_date(u.get("created_at")),
        ] for u in self.users]
        set_table_rows(self.table, rows, self.users)
        self.new_btn.setVisible(self.api.is_superadmin())
        self.main.set_status(f"{len(self.users)} usuarios cargados")

    def _create(self):
        if not self.api.is_superadmin():
            QMessageBox.information(
                self, "Permiso requerido",
                "Solo el super administrador puede crear usuarios desde la API."
            )
            return
        if UserDialog(self, self.api, None).exec() == QDialog.Accepted:
            self.refresh()
            self.main.set_status("Usuario creado")

    def _edit(self):
        user = selected_payload(self.table)
        if not user:
            return
        if UserDialog(self, self.api, user).exec() == QDialog.Accepted:
            self.refresh()
            self.main.set_status("Usuario actualizado")

    def _delete(self):
        user = selected_payload(self.table)
        if not user:
            return
        if not confirm(self, f"¿Eliminar al usuario «{user.get('name', '')}»?"):
            return
        if run_call(self, lambda: self.api.delete(f"/users/{user.get('id')}")) is not None:
            self.refresh()
            self.main.set_status("Usuario eliminado")
