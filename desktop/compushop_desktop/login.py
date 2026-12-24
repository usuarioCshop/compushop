"""Login dialog."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QFormLayout, QLabel, QLineEdit, QMessageBox, QPushButton, QVBoxLayout,
)

from .api import ApiClient, ApiError
from .config import Config, LOCAL_API_URL, PROD_API_URL
from .theme import PRIMARY


class LoginDialog(QDialog):
    def __init__(self, config: Config):
        super().__init__()
        self.config = config
        self.api: ApiClient | None = None
        self.setWindowTitle("Compushop — Acceso administrativo")
        self.setMinimumWidth(430)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 26, 28, 24)
        layout.setSpacing(14)

        brand = QLabel("Compushop")
        brand.setStyleSheet(f"font-size: 26px; font-weight: 800; color: {PRIMARY};")
        layout.addWidget(brand)
        subtitle = QLabel("Aplicación de escritorio para administración")
        subtitle.setObjectName("Muted")
        layout.addWidget(subtitle)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        form.setVerticalSpacing(10)

        self.server_combo = QComboBox()
        self.server_combo.setEditable(True)
        self.server_combo.addItems([PROD_API_URL, LOCAL_API_URL])
        self.server_combo.setCurrentText(self.config.api_url)
        form.addRow("Servidor (API)", self.server_combo)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("usuario@ejemplo.com")
        self.email_input.setText(self.config.last_email)
        form.addRow("Email", self.email_input)

        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.Password)
        self.password_input.setPlaceholderText("Contraseña")
        self.password_input.returnPressed.connect(self._submit)
        form.addRow("Contraseña", self.password_input)

        layout.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #dc2626; font-weight: 600;")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

        self.login_button = QPushButton("Iniciar sesión")
        self.login_button.setObjectName("Primary")
        self.login_button.setMinimumHeight(38)
        self.login_button.clicked.connect(self._submit)
        layout.addWidget(self.login_button)

        hint = QLabel("Roles habilitados: admin, superadmin y técnico.")
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        layout.addWidget(hint)

    def _submit(self):
        email = self.email_input.text().strip()
        password = self.password_input.text()
        server = self.server_combo.currentText().strip().rstrip("/")
        if not server.startswith("http"):
            self.error_label.setText("Ingresá una URL de servidor válida (http:// o https://).")
            return
        if not email or not password:
            self.error_label.setText("Completá email y contraseña.")
            return

        self.login_button.setEnabled(False)
        self.login_button.setText("Ingresando...")
        self.error_label.setText("")
        try:
            api = ApiClient(server)
            data = api.login(email, password)
            role = (data.get("user") or {}).get("role")
            if role not in ("admin", "superadmin", "tecnico"):
                api.logout()
                self.error_label.setText(
                    "Tu cuenta no tiene permisos para esta aplicación (se requiere rol admin, superadmin o técnico)."
                )
                return
            self.api = api
            self.config.api_url = server
            self.config.last_email = email
            self.accept()
        except ApiError as exc:
            self.error_label.setText(exc.message)
        except Exception as exc:  # pragma: no cover
            self.error_label.setText(str(exc))
        finally:
            self.login_button.setEnabled(True)
            self.login_button.setText("Iniciar sesión")
