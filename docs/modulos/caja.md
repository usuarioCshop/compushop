# Módulo: Caja

## Objetivo

Controlar sesiones de caja y registrar movimientos (ingresos/egresos), con soporte para confirmación/anulación y resumen.

## Componentes principales

### Backend
- `backend/src/controllers/cashController.js`
- Validaciones: `backend/src/validations/cash.js`
- Rutas: `/cash/*`

### Frontend
- `frontend/src/pages/admin/AdminCash.jsx`

## Conceptos

- **Sesión de caja:** período abierto/cerrado donde se registran movimientos.
- **Categoría de caja:** clasifica movimientos.
- **Movimiento:** ingreso, egreso u otro tipo según modelo; puede requerir confirmación o permitir anulación.

## Endpoints principales

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET | `/cash/session/current` | Sesión actual |
| GET | `/cash/sessions` | Listado de sesiones |
| POST | `/cash/sessions/open` | Abrir sesión |
| POST | `/cash/sessions/:id/close` | Cerrar sesión |
| GET/POST | `/cash/categories` | Listar/crear categorías |
| PUT | `/cash/categories/:id` | Actualizar categoría |
| GET/POST | `/cash/movements` | Listar/crear movimientos |
| PUT | `/cash/movements/:id` | Actualizar movimiento/egreso |
| POST | `/cash/movements/:id/void` | Anular movimiento |
| POST | `/cash/movements/:id/confirm` | Confirmar movimiento |
| DELETE | `/cash/movements/:id` | Eliminar movimiento (verificar regla) |
| GET | `/cash/summary` | Resumen |

## Reglas de negocio (conocidas)

- Operaciones que afectan caja pueden requerir caja abierta.
- Pedido cobrado, reparación `cobrado s/facturacion` y facturación pueden generar o sincronizar movimientos de caja.
- Evitar duplicados de ingreso cuando ya existe ingreso por factura/reparación.
- Confirmación puede aplicar a movimientos pendientes (p. ej. transferencia, según flujo).

## Datos y migraciones

- `018_caja.sql` — estructura base de caja.
- TODO: documentar tablas, estados, tipos de movimiento y constraints exactas.

## Casos borde

- Caja cerrada al intentar registrar movimiento.
- Anular movimiento ya anulado.
- Confirmar movimiento ya confirmado.
- Movimiento generado por origen externo (pedido/factura/reparación) vs manual.

## Verificación sugerida

- Abrir sesión en BD de prueba.
- Registrar ingreso y egreso.
- Confirmar movimiento pendiente.
- Anular movimiento.
- Verificar resumen y consistencia ante cobros/facturas vinculadas.
