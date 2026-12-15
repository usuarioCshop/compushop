# API

Referencia de endpoints REST. Fuente de verdad: `backend/src/routes/index.js`, controllers y validaciones.

## Base

- Local: `http://localhost:4000/api`
- Auth: `Authorization: Bearer <token>`
- Formato: JSON, salvo uploads (`multipart/form-data`) y descargas (CSV/PDF).

## Leyenda

- **Público:** no requiere token.
- **🔒:** requiere usuario autenticado.
- **👑:** requiere admin (o superadmin según ruta).
- **🔧:** requiere técnico o admin (`requireTecnico`).
- **Opcional:** acepta token opcional.

## Health

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/health` | Público | Estado de API y conexión a DB. |

## Auth

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| POST | `/auth/register` | Público | Registro de cliente. |
| POST | `/auth/login` | Público | Login. |
| GET | `/auth/me` | 🔒 | Perfil autenticado. |
| POST | `/auth/forgot-password` | Público | Solicitud de recuperación. |
| POST | `/auth/reset-password` | Público | Restablecer contraseña. |

## Categorías

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/categories` | Público | Listar categorías. |
| POST | `/categories` | 👑 | Crear categoría. |
| PUT | `/categories/:id` | 👑 | Actualizar categoría. |
| DELETE | `/categories/:id` | 👑 | Eliminar categoría. |

## Productos

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/products` | Público | Listar productos. `search` incluye código de barras. |
| GET | `/products/export` | 👑 | Exportar productos. |
| POST | `/products/update-prices` | 👑 | Actualizar precios por costo. |
| POST | `/products/import` | 👑 | Importar productos (archivo). |
| POST | `/products` | 👑 | Crear producto. |
| GET | `/products/:id` | Público | Detalle de producto. |
| PUT | `/products/:id` | 👑 | Actualizar producto. |
| DELETE | `/products/:id` | 👑 | Eliminar producto. |

## Servicios

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/services` | Público | Listar servicios. |
| POST | `/services` | 👑 | Crear servicio. |
| GET | `/services/:id` | Público | Detalle de servicio. |
| PUT | `/services/:id` | 👑 | Actualizar servicio. |
| DELETE | `/services/:id` | 👑 | Eliminar servicio. |

## Pedidos

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| POST | `/orders` | Opcional | Crear pedido. |
| GET | `/orders` | 🔒 | Listar pedidos. |
| GET | `/orders/pending-count` | 👑 | Cantidad de pendientes. |
| POST | `/orders/:id/void-invoice` | 👑 | Anular factura vinculada. |
| GET | `/orders/:id` | 🔒 | Detalle de pedido. |
| PUT | `/orders/:id/status` | 👑 | Cambiar estado. |

## Usuarios

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/users` | 👑 | Listar usuarios. |
| POST | `/users` | Superadmin | Crear usuario. |
| PUT | `/users/:id` | 👑 | Actualizar usuario. |
| DELETE | `/users/:id` | 👑 | Eliminar usuario. |

## Servicio Técnico

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/technical-repairs` | 🔧 | Listar reparaciones. |
| POST | `/technical-repairs` | 🔧 | Crear reparación. |
| GET | `/technical-repairs/next-ticket` | 🔧 | Próximo número de boleta. |
| GET | `/technical-repairs/technicians` | 🔧 | Listar técnicos. |
| POST | `/technical-repairs/technicians` | 🔧 | Crear técnico. |
| GET | `/technical-repairs/export` | 🔧 | Exportar CSV. |
| GET | `/technical-repairs/stats` | 🔧 | Estadísticas/KPIs. |
| GET | `/technical-repairs/parts-catalog` | 🔧 | Catálogo de repuestos. |
| POST | `/technical-repairs/parts-catalog` | 🔧 | Crear repuesto/producto. |
| GET | `/technical-repairs/reports/export` | 🔧 | Exportar reporte CSV. |
| GET | `/technical-repairs/reports` | 🔧 | Obtener reporte. |
| GET | `/technical-repairs/:id` | 🔧 | Detalle de reparación. |
| PUT | `/technical-repairs/:id` | 🔧 | Actualizar reparación. |
| DELETE | `/technical-repairs/:id` | 🔧 | Eliminar reparación. |
| GET | `/repair-catalogs/:type` | 🔧 | Listar catálogo por tipo. |
| POST | `/repair-catalogs/:type` | 🔧 | Crear ítem de catálogo. |
| GET | `/repair-clients` | 🔧 | Listar clientes de reparación. |
| POST | `/repair-clients` | 🔧 | Crear cliente de reparación. |
| POST | `/upload/repair-image` | 🔧 | Subir imagen de equipo. |

## Contacto

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| POST | `/contact` | Público | Enviar mensaje. |
| GET | `/contact` | 👑 | Listar mensajes. |
| PUT | `/contact/:id/read` | 👑 | Marcar como leído. |

## Configuración / Dashboard / Wishlist

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/settings` | 👑 | Obtener settings. |
| PUT | `/settings` | 👑 | Actualizar settings. |
| GET | `/dashboard/stats` | 👑 | Estadísticas dashboard. |
| GET | `/dashboard/backup` | 👑 | Backup de BD. |
| GET | `/wishlist` | 🔒 | Obtener wishlist. |
| POST | `/wishlist` | 🔒 | Agregar a wishlist. |
| DELETE | `/wishlist/:product_id` | 🔒 | Quitar de wishlist. |

## Uploads

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| POST | `/upload` | 👑 | Subir imagen general. |
| POST | `/upload/receipt` | Opcional | Subir comprobante de pago. |
| POST | `/upload/repair-image` | 🔧 | Subir imagen de reparación. |

## Caja

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/cash/session/current` | 👑 | Sesión actual. |
| GET | `/cash/sessions` | 👑 | Listar sesiones. |
| POST | `/cash/sessions/open` | 👑 | Abrir sesión. |
| POST | `/cash/sessions/:id/close` | 👑 | Cerrar sesión. |
| GET | `/cash/categories` | 👑 | Listar categorías. |
| POST | `/cash/categories` | 👑 | Crear categoría. |
| PUT | `/cash/categories/:id` | 👑 | Actualizar categoría. |
| GET | `/cash/movements` | 👑 | Listar movimientos. |
| POST | `/cash/movements` | 👑 | Crear movimiento. |
| PUT | `/cash/movements/:id` | 👑 | Actualizar movimiento. |
| POST | `/cash/movements/:id/void` | 👑 | Anular movimiento. |
| POST | `/cash/movements/:id/confirm` | 👑 | Confirmar movimiento. |
| DELETE | `/cash/movements/:id` | 👑 | Eliminar movimiento. |
| GET | `/cash/summary` | 👑 | Resumen de caja. |

## Facturación

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| GET | `/billing-clients` | 🔧 | Listar clientes fiscales. |
| GET | `/billing-clients/sources` | 🔧 | Fuentes de clientes. |
| GET | `/billing-clients/:id` | 🔧 | Detalle cliente fiscal. |
| POST | `/billing-clients` | 🔧 | Crear cliente fiscal. |
| PUT | `/billing-clients/:id` | 🔧 | Actualizar cliente fiscal. |
| GET | `/invoices/next-number` | 🔧 | Próximo número de factura. |
| GET | `/invoices/preload/product/:id` | 🔧 | Precarga desde producto. |
| GET | `/invoices/preload/repair/:id` | 🔧 | Precarga desde reparación. |
| GET | `/invoices` | 🔧 | Listar facturas. |
| POST | `/invoices` | 🔧 | Crear factura. |
| GET | `/invoices/:id/pdf` | 🔧 | Obtener PDF. |
| GET | `/invoices/:id` | 🔧 | Detalle factura. |
| PUT | `/invoices/:id` | 🔧 | Actualizar factura. |
| POST | `/invoices/:id/issue` | 🔧 | Emitir factura. |
| POST | `/invoices/:id/void` | 🔧 | Anular factura. |
| POST | `/invoices/:id/arca-authorize` | 🔧 | Autorizar ARCA. |
| DELETE | `/invoices/:id` | 🔧 | Eliminar factura. |

## Notas

- Los permisos exactos pueden variar por implementación interna; ante duda, revisar middleware y controller.
- Validaciones de entrada se aplican con Zod en rutas seleccionadas.
- Para detalles de payload/response, revisar `backend/src/validations/` y controllers correspondientes.
