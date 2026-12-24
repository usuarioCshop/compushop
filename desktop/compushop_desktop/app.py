"""Application bootstrap and login loop."""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication, QDialog

from .config import Config
from .login import LoginDialog
from .main_window import MainWindow
from .theme import apply_theme


def run() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Compushop Desktop")
    app.setOrganizationName("Compushop")
    apply_theme(app)

    config = Config()
    while True:
        login = LoginDialog(config)
        if login.exec() != QDialog.Accepted or login.api is None:
            return 0
        window = MainWindow(login.api, config)
        logged_out = {"value": False}

        def on_logout():
            logged_out["value"] = True

        window.logged_out.connect(on_logout)
        window.show()
        app.exec()
        if not logged_out["value"]:
            return 0


if __name__ == "__main__":
    sys.exit(run())
