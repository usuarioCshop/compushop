# Compushop Desktop (PySide6)

Feature: desktop client in Python/PySide6 consuming the existing Compushop API. Branch: `desktop`. Delivery: uncommitted working tree (user did not request commits). Runner: `.venv/bin/python` + `python3 -m compileall` (no test suite in the desktop app).

## Specs

- S1: Login dialog with server URL (prod/local), email, password; rejects roles other than admin/superadmin/tecnico.
- S2: Role-aware navigation: admin/superadmin see Resumen, Pedidos, Productos, Servicios, Caja, Usuarios, Mensajes, Configuración; admin/superadmin/tecnico see Servicio técnico and Facturación.
- S3: Admin modules: dashboard (stats, USD/IIBB settings, update prices, backup), orders (filters, detail, status change, void linked invoice), products (CRUD, categories, filters, import/export, computed price), services (CRUD), users (CRUD respecting superadmin-only creation/admin edits), contact messages, settings (store, SMTP, fiscal, USD/IIBB).
- S4: Servicio técnico: histórico list/filters, entrada form (catalogs, image upload, next ticket), reparación active editor (diagnosis, status, technician, delivery, parts, labor + IVA, payment method for "cobrado s/facturacion"), informes with grouping and CSV export, receipts and CSV downloads.
- S5: Facturación: invoice list/filters, create/edit draft with receiver snapshot, manual/product/repair items, billing client list, save draft, save & issue (ARCA), issue, ARCA authorize dialog, void, delete draft, PDF download.
- S6: Caja: bootstrap summary, cash balance, movements list/filters, register income/expense, edit expense, confirm pending income, void/delete movement, categories, sessions list, open/close session.
- S7: No backend/frontend behavior changed; only new `desktop/` directory added.

## Tasks

- T1: Scaffold desktop app (config, API client, theme, widgets, login) — done.
- T2: Main window + role navigation — done.
- T3: Dashboard, products, services pages — done.
- T4: Orders, users, messages, settings pages — done.
- T5: Cash page — done.
- T6: Repairs page — done.
- T7: Invoicing page — done.
- T8: Entry point, README, .gitignore — done.
- T9: Offscreen smoke test of pages and main window — done (compileall + offscreen instantiation passed).

## Log

- L1: Build a desktop app in Python/PySide6 for Compushop with login and all role-based functionality (admin panel, servicio técnico, facturación). Chosen scope: "Todo según el rol".

### Progress

- `desktop/` implemented with `compushop_desktop/` package and `pages/` modules.
- PySide6 6.12.1 and requests installed in `desktop/.venv`.
- Syntax compile and offscreen construction of all pages + MainWindow passed.
- No API calls were executed against production/local servers (no credentials requested/available); no commit created.

### Windows installer

- L2: User asked for a Windows installer.
- Built with PyInstaller (Windows Python 3.11, PySide6 6.12.1) into an onedir bundle (`CompushopDesktop.exe` + `_internal`), then packaged with NSIS 3.13 (zlib license) into a per-user installer (`RequestExecutionLevel user`, installs to `%LOCALAPPDATA%\Programs\Compushop Desktop`).
- Installer: `desktop/dist/CompushopDesktop-Setup-1.0.0.exe` (~30.6 MB, SHA-256 `9cb77d0f4a3b1b3b59e5e566a599f5fa45bc30735767cf7b5cffdfe480575fa2`).
- Source script: `desktop/installer/compushop.nsi`; rebuild helper: `desktop/installer/build_windows.ps1`.
- Verified: silent install into a test directory, installed exe offscreen smoke test, silent uninstall leaving no directory.

### Delivery

- L3 (2026-12-24): User requested (verbatim): "realiza el commit y el push". Committed `desktop/`, `.gitignore`, and this feature document as `f34224b feat(desktop): agrega aplicación de escritorio en PySide6 e instalador Windows`; pushed the new branch `desktop` to `origin` (tracking set). Tools caches `.atl/` and `.opencode/` excluded. No PR opened, no merge made.
- L4 (2026-12-24): User requested (verbatim): "Si al instalador lo quiero en el repositorio hasta mañana". Added `desktop/dist/CompushopDesktop-Setup-1.0.0.exe` (32.1 MB) to the repository; `.gitignore` now ignores `desktop/dist/*` except `CompushopDesktop-Setup-*.exe`. Note: GitHub's file size limit is 100 MB, so this fits.

### Known limitations

- Some optional filters/actions from the web (e.g., full billing client management, product image preview, order creation) are intentionally out of the desktop scope; existing web backend endpoints are used as-is.
