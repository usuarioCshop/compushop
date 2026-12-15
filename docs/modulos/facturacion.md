# Módulo: Facturación

## Objetivo

Gestionar clientes fiscales y facturas, incluyendo emisión, anulación, PDF y autorización electrónica ARCA/AFIP cuando corresponda.

## Componentes principales

### Backend
- `backend/src/controllers/invoicesController.js`
- `backend/src/controllers/billingClientsController.js`
- `backend/src/arca/` — integración ARCA/AFIP
- Validaciones: `backend/src/validations/invoices.js`, `billingClients.js`
- Rutas: `/billing-clients/*`, `/invoices/*`

### Frontend
- `frontend/src/pages/admin/Invoicing.jsx`

## Flujo general

1. Seleccionar o crear cliente fiscal.
2. Precargar ítems desde producto o reparación (si aplica).
3. Crear factura.
4. Emitir factura.
5. Generar/descargar PDF.
6. Autorizar en ARCA si corresponde.
7. Anular factura cuando corresponda.

## Endpoints principales

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/billing-clients` | Listar/crear clientes fiscales |
| GET/PUT | `/billing-clients/:id` | Detalle/actualizar |
| GET | `/billing-clients/sources` | Fuentes de datos |
| GET | `/invoices/next-number` | Próximo número |
| GET | `/invoices/preload/product/:id` | Precarga desde producto |
| GET | `/invoices/preload/repair/:id` | Precarga desde reparación |
| GET/POST | `/invoices` | Listar/crear facturas |
| GET/PUT/DELETE | `/invoices/:id` | Detalle/editar/eliminar |
| GET | `/invoices/:id/pdf` | PDF |
| POST | `/invoices/:id/issue` | Emitir |
| POST | `/invoices/:id/void` | Anular |
| POST | `/invoices/:id/arca-authorize` | Autorizar ARCA |

## Reglas de negocio (conocidas)

- La emisión de factura vinculada a reparación puede cambiar la reparación a `facturado`.
- Al anular factura vinculada, se debe restaurar el estado previo de la reparación (`status_before_invoice`, según implementación).
- Evitar doble facturación/cobro duplicado.
- La facturación puede impactar caja; verificar requisitos de caja abierta y tipo de movimiento.
- Configuración ARCA/emisor: ver [../facturacion-arca-homologacion.md](../facturacion-arca-homologacion.md).

## Datos y migraciones

Relevantes:
- `013_billing_settings.sql`
- `014_billing_clients.sql`
- `015_invoices.sql`
- `016_arca_tokens.sql`
- `017_invoice_arca_fields.sql`
- `020_invoice_skip_cash_stock_impact.sql`
- `021_invoice_order_id.sql`
- `022_repair_facturado_status.sql`

TODO: documentar esquema exacto de tablas `invoices`, `invoice_items`, clientes fiscales y campos ARCA.

## Casos borde

- Borrador vs emitida vs anulada.
- Anulación con reparación vinculada.
- Anulación con pedido vinculado.
- Configuración ARCA incompleta.
- Impacto en caja y stock según tipo de factura.

## Verificación sugerida

- Crear factura borrador.
- Emitir y descargar PDF.
- Anular y verificar efectos en reparación/pedido/caja.
- Probar preload desde producto y reparación en BD de prueba.
