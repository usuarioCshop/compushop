# Compushop Desktop

Aplicación de escritorio en Python + PySide6 para administrar Compushop consumiendo la API existente del backend.

## Roles

- **admin / superadmin**: resumen, pedidos, productos, servicios, servicio técnico, facturación, caja, usuarios, mensajes y configuración.
- **tecnico**: servicio técnico y facturación (más acceso a lo que habiliten los guards del backend).

## Requisitos

- Python 3.10+ (probado con 3.14).
- Acceso a la API (por defecto `https://compushop-backend.vercel.app/api`; local `http://localhost:4000/api`).

## Instalación

```bash
cd desktop
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Ejecución

```bash
.venv/bin/python main.py
```

La URL del servidor y el último email usado se guardan con `QSettings` y se pueden cambiar en el diálogo de login.

## Instalador para Windows

- Instalador generado: `dist/CompushopDesktop-Setup-1.0.0.exe` (instalación por usuario en `%LOCALAPPDATA%\Programs\Compushop Desktop`, sin permisos de administrador).
- Para regenerarlo: `powershell -ExecutionPolicy Bypass -File installer\build_windows.ps1 -NsisDir <carpeta de NSIS 3>` (requiere Python en Windows y NSIS).
- Script NSIS: `installer/compushop.nsi`.

## Estructura

- `main.py`: punto de entrada.
- `compushop_desktop/config.py`: persistencia de configuración (servidor, email, geometría de ventana).
- `compushop_desktop/api.py`: cliente HTTP con JWT, uploads y descargas.
- `compushop_desktop/theme.py`: estilos y paleta.
- `compushop_desktop/widgets.py`: componentes y helpers compartidos.
- `compushop_desktop/login.py`: diálogo de login.
- `compushop_desktop/main_window.py`: ventana principal con navegación por rol.
- `compushop_desktop/pages/`:
  - `dashboard.py`: resumen, cotización/márgenes, stock bajo y backup de BD.
  - `orders.py`: pedidos, detalle, cambio de estado y anulación de factura vinculada.
  - `products.py`: catálogo, filtros, alta/edición, importación/exportación y cálculo de precio.
  - `services.py`: alta/edición de servicios.
  - `repairs.py`: histórico, entrada de boletas, reparación activa e informes.
  - `invoicing.py`: facturación (borradores, emisión, ARCA, PDF, anulación).
  - `cash.py`: caja (resumen, movimientos, pendientes, categorías y sesiones).
  - `users.py`: usuarios y roles.
  - `messages.py`: mensajes de contacto.
  - `settings.py`: configuración de tienda, SMTP, datos fiscales y cotización.
