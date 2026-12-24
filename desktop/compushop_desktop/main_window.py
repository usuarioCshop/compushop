"""Main application window with role-aware navigation."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QMainWindow, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from .api import ApiClient
from .config import Config
from .theme import PRIMARY

ROLE_LABELS = {
    "admin": "Administrador",
    "superadmin": "Super administrador",
    "tecnico": "Técnico",
}


class MainWindow(QMainWindow):
    logged_out = Signal()

    def __init__(self, api: ApiClient, config: Config):
        super().__init__()
        self.api = api
        self.config = config
        self.pages: dict[str, QWidget] = {}
        self.nav_entries: list[tuple[str, str]] = []

        user = api.user or {}
        self.setWindowTitle(f"Compushop Desktop — {user.get('name', '')}")
        self.resize(1360, 860)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ------------------------------------------------------------ sidebar
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(12, 18, 12, 14)
        side_layout.setSpacing(10)

        brand = QLabel("Compushop")
        brand.setObjectName("Brand")
        brand.setAlignment(Qt.AlignLeft)
        side_layout.addWidget(brand)

        role_label = QLabel(ROLE_LABELS.get(user.get("role"), user.get("role", "")))
        role_label.setObjectName("UserInfo")
        side_layout.addWidget(role_label)

        self.nav = QListWidget()
        self.nav.setObjectName("Nav")
        self.nav.currentRowChanged.connect(self._on_nav_changed)
        side_layout.addWidget(self.nav, 1)

        user_label = QLabel(f"{user.get('name', '')}\n{user.get('email', '')}")
        user_label.setObjectName("UserInfo")
        user_label.setWordWrap(True)
        side_layout.addWidget(user_label)

        logout_btn = QPushButton("Cerrar sesión")
        logout_btn.clicked.connect(self._logout)
        side_layout.addWidget(logout_btn)

        root.addWidget(sidebar)

        # ------------------------------------------------------------ content
        self.stack = QStackedWidget()
        self.stack.setObjectName("Content")
        root.addWidget(self.stack, 1)

        self._build_nav()

        self.statusBar().showMessage("Listo")
        geometry = config.window_geometry
        if geometry:
            try:
                self.restoreGeometry(geometry)
            except Exception:
                pass

    # ----------------------------------------------------------------- nav
    def _build_nav(self):
        entries: list[tuple[str, str]] = []
        if self.api.is_admin():
            entries += [
                ("Resumen", "dashboard"),
                ("Pedidos", "orders"),
                ("Productos", "products"),
                ("Servicios", "services"),
            ]
        if self.api.is_tecnico():
            entries.append(("Servicio técnico", "repairs"))
            entries.append(("Facturación", "invoicing"))
        if self.api.is_admin():
            entries += [
                ("Caja", "cash"),
                ("Usuarios", "users"),
                ("Mensajes", "messages"),
                ("Configuración", "settings"),
            ]

        for label, key in entries:
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, key)
            self.nav.addItem(item)

        self.nav.setCurrentRow(0)

    def _on_nav_changed(self, row: int):
        if row < 0:
            return
        key = self.nav.item(row).data(Qt.UserRole)
        page = self._get_page(key)
        if page is None:
            return
        self.stack.setCurrentWidget(page)
        if hasattr(page, "refresh"):
            page.refresh()

    def _get_page(self, key: str):
        if key in self.pages:
            return self.pages[key]
        page = self._create_page(key)
        if page is None:
            return None
        self.pages[key] = page
        self.stack.addWidget(page)
        return page

    def _create_page(self, key: str):
        from .pages import cash, dashboard, invoicing, messages, orders, products, repairs, services, settings, users

        factories = {
            "dashboard": dashboard.DashboardPage,
            "orders": orders.OrdersPage,
            "products": products.ProductsPage,
            "services": services.ServicesPage,
            "repairs": repairs.RepairsPage,
            "invoicing": invoicing.InvoicingPage,
            "cash": cash.CashPage,
            "users": users.UsersPage,
            "messages": messages.MessagesPage,
            "settings": settings.SettingsPage,
        }
        factory = factories.get(key)
        if not factory:
            return None
        return factory(self.api, self)

    def navigate_to(self, key: str):
        for row in range(self.nav.count()):
            if self.nav.item(row).data(Qt.UserRole) == key:
                self.nav.setCurrentRow(row)
                return

    # -------------------------------------------------------------- helpers
    def set_status(self, message: str):
        self.statusBar().showMessage(message, 6000)

    def notify_orders_changed(self):
        page = self.pages.get("orders")
        if page is not None and hasattr(page, "refresh"):
            page.refresh()

    def _logout(self):
        self.config.window_geometry = self.saveGeometry()
        self.api.logout()
        self.logged_out.emit()
        self.close()

    def closeEvent(self, event):
        try:
            self.config.window_geometry = self.saveGeometry()
        except Exception:
            pass
        super().closeEvent(event)
