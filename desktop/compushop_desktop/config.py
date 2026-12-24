"""Persistent client configuration (server URL and last login email)."""

from PySide6.QtCore import QSettings

ORGANIZATION = "Compushop"
APPLICATION = "Desktop"

PROD_API_URL = "https://compushop-backend.vercel.app/api"
LOCAL_API_URL = "http://localhost:4000/api"


class Config:
    def __init__(self):
        self._settings = QSettings(ORGANIZATION, APPLICATION)

    @property
    def api_url(self):
        return self._settings.value("api_url", PROD_API_URL) or PROD_API_URL

    @api_url.setter
    def api_url(self, value):
        self._settings.setValue("api_url", value.strip().rstrip("/"))

    @property
    def last_email(self):
        return self._settings.value("last_email", "") or ""

    @last_email.setter
    def last_email(self, value):
        self._settings.setValue("last_email", value)

    @property
    def window_geometry(self):
        return self._settings.value("window_geometry")

    @window_geometry.setter
    def window_geometry(self, value):
        self._settings.setValue("window_geometry", value)
