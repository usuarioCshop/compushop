# Módulo: Pedidos

## Objetivo

Gestionar el ciclo de compra: creación de pedido, seguimiento, cambio de estado administrativo e integraciones con caja/facturación.

## Componentes principales

### Backend
- `backend/src/controllers/ordersController.js`
- Rutas: `/orders/*`

### Frontend
- Carrito/checkout (páginas públicas).
- Admin de pedidos: `frontend/src/pages/admin/AdminOrders.jsx`.

## Flujo general

1. Cliente o invitado crea pedido.
2. El pedido entra en el flujo de estados definido por el negocio.
3. Admin consulta, revisa pendientes y actualiza estado.
4. Según estado/reglas, puede impactar caja, stock o facturación.

## Endpoints principales

| Método | Ruta | Auth | Descripción |
| --- | --- | --- | --- |
| POST | `/orders` | Opcional | Crear pedido |
| GET | `/orders` | 🔒 | Listar pedidos |
| GET | `/orders/pending-count` | 👑 | Cantidad de pendientes |
| GET | `/orders/:id` | 🔒 | Detalle |
| PUT | `/orders/:id/status` | 👑 | Cambiar estado |
| POST | `/orders/:id/void-invoice` | 👑 | Anular factura vinculada |

## Estados y reglas (conocidas)

> Verificar fuente de verdad en controller/migraciones antes de modificar.

- Migración `019_order_status_rename.sql` renombró estados a español e incorporó `facturado`.
- `cobrado` mantiene efecto de caja/stock equivalente al antiguo `delivered` (según nota de migración).
- Cambios de estado pueden requerir caja abierta si afectan caja.
- Pedidos con factura vinculada tienen reglas específicas al anular/cambiar.

## Datos y migraciones

- `001_init.sql` — esquema inicial (incluye orders).
- `008_order_payment.sql`
- `019_order_status_rename.sql`
- `021_invoice_order_id.sql`

TODO: documentar tabla `orders`, `order_items`, campos de pago, estados válidos y transiciones.

## Casos borde

- Pedido de invitado sin usuario.
- Stock insuficiente al crear/confirmar.
- Cambio de estado con caja cerrada.
- Pedido facturado/anulación de factura vinculada.
- Comprobante de pago (`/upload/receipt`).

## Verificación sugerida

- Crear pedido como invitado y usuario autenticado.
- Cambiar estados en BD de prueba.
- Verificar contador de pendientes.
- Verificar integración con caja/facturación en escenarios relevantes.
