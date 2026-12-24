"""HTTP client for the Compushop API."""

from __future__ import annotations

import os
from urllib.parse import quote

import requests


class ApiError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.message = message
        self.status = status


class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})
        self.token: str | None = None
        self.user: dict | None = None

    # ------------------------------------------------------------------ auth
    def login(self, email: str, password: str) -> dict:
        data = self.request("POST", "/auth/login", json={"email": email, "password": password})
        if not data.get("token") or not data.get("user"):
            raise ApiError("Respuesta inválida del servidor")
        self.token = data["token"]
        self.user = data["user"]
        self.session.headers["Authorization"] = f"Bearer {self.token}"
        return data

    def logout(self):
        self.token = None
        self.user = None
        self.session.headers.pop("Authorization", None)

    def is_admin(self) -> bool:
        return bool(self.user and self.user.get("role") in ("admin", "superadmin"))

    def is_superadmin(self) -> bool:
        return bool(self.user and self.user.get("role") == "superadmin")

    def is_tecnico(self) -> bool:
        return bool(self.user and self.user.get("role") in ("tecnico", "admin", "superadmin"))

    # --------------------------------------------------------------- request
    def _url(self, path: str) -> str:
        if path.startswith("http"):
            return path
        return f"{self.base_url}{path if path.startswith('/') else '/' + path}"

    @staticmethod
    def _extract_error(response: requests.Response) -> str:
        try:
            data = response.json()
        except ValueError:
            text = (response.text or "").strip()
            return text[:300] or f"Error {response.status_code}"
        if isinstance(data, dict):
            if data.get("error"):
                return str(data["error"])
            detalles = data.get("detalles") or data.get("details")
            if isinstance(detalles, list) and detalles:
                parts = []
                for item in detalles:
                    if isinstance(item, dict):
                        parts.append(f"{item.get('campo', '')}: {item.get('mensaje', '')}".strip(": "))
                    else:
                        parts.append(str(item))
                return " · ".join(parts)
            if isinstance(detalles, str) and detalles:
                return detalles
            if data.get("message"):
                return str(data["message"])
        return f"Error {response.status_code}"

    def request(self, method: str, path: str, *, params=None, json=None, data=None, files=None,
                timeout: int = 30) -> dict:
        try:
            response = self.session.request(
                method,
                self._url(path),
                params={k: v for k, v in (params or {}).items() if v not in (None, "")},
                json=json,
                data=data,
                files=files,
                timeout=timeout,
            )
        except requests.RequestException as exc:
            raise ApiError(f"No se pudo conectar con el servidor: {exc}") from exc

        if response.status_code == 401 and not path.startswith("/auth/login"):
            self.logout()
        if not response.ok:
            raise ApiError(self._extract_error(response), response.status_code)
        if response.status_code == 204 or not response.content:
            return {}
        try:
            return response.json()
        except ValueError:
            return {}

    def get(self, path, params=None, timeout=30):
        return self.request("GET", path, params=params, timeout=timeout)

    def post(self, path, json=None, params=None, timeout=30):
        return self.request("POST", path, json=json if json is not None else {}, params=params, timeout=timeout)

    def put(self, path, json=None, params=None, timeout=30):
        return self.request("PUT", path, json=json if json is not None else {}, params=params, timeout=timeout)

    def delete(self, path, json=None, params=None, timeout=30):
        return self.request("DELETE", path, json=json, params=params, timeout=timeout)

    # ---------------------------------------------------------------- files
    def upload(self, path: str, field: str, file_path: str, extra: dict | None = None) -> dict:
        filename = os.path.basename(file_path)
        with open(file_path, "rb") as handle:
            files = {field: (filename, handle)}
            return self.request("POST", path, files=files, data=extra or {}, timeout=120)

    def download(self, path: str, params=None, timeout=120) -> tuple[bytes, str]:
        try:
            response = self.session.get(self._url(path), params=params, timeout=timeout)
        except requests.RequestException as exc:
            raise ApiError(f"No se pudo conectar con el servidor: {exc}") from exc
        if not response.ok:
            raise ApiError(self._extract_error(response), response.status_code)
        filename = ""
        disposition = response.headers.get("Content-Disposition", "")
        if "filename=" in disposition:
            filename = disposition.split("filename=", 1)[1].strip().strip('"').strip("'")
        return response.content, filename

    @staticmethod
    def quote(value) -> str:
        return quote(str(value), safe="")
