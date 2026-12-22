# Módulo: Servicio Técnico

## Objetivo

Gestionar boletas de reparación: ingreso del equipo, diagnóstico, repuestos, mano de obra, estados, entrega, reportes y exportación.

## Componentes principales

### Backend
- `backend/src/controllers/technicalRepairsController.js`
- `backend/src/controllers/repairCatalogsController.js`
- `backend/src/controllers/repairClientsController.js`
- Validaciones: `backend/src/validations/technicalRepairs.js`
- Rutas: `/technical-repairs/*`, `/repair-catalogs/*`, `/repair-clients/*`, `/upload/repair-image`

### Frontend
- Página: `frontend/src/pages/TechnicalRepairs.jsx`
- Componentes: `frontend/src/components/technical-repairs/`
  - `EntradaTab.jsx` — alta/edición de boleta
  - `ReparacionTab.jsx` — diagnóstico, repuestos, estado, entrega
  - `HistoricoTab.jsx` — histórico (verificar alcance actual)
  - `InformesTab.jsx` — reportes/exportes
  - `KpiCards.jsx`, `RepairPartsEditor.jsx`, `constants.js`

## Flujo general

1. **Entrada:** se registra boleta con datos de cliente, equipo, daño reportado e imagen opcional.
2. **Reparación:** se asigna técnico, se carga diagnóstico, repuestos y mano de obra.
3. **Estado:** avanza según el trabajo realizado.
4. **Entrega:** al marcar entregado se registra fecha/hora de entrega.
5. **Facturación/Cobro:** puede integrarse con facturación y caja según reglas de negocio.

## Estados

Estados usados por la operación normal:
- `pendiente`
- `reparado`
- `entregado`
- `cancelado`
- `facturado` (asignado por flujo de facturación)
- `cobrado s/facturacion` (según flujo)

Estados removidos de la operación normal:
- `en_proceso` → reemplazado por `pendiente`
- `listo` → reemplazado por `reparado`

> Migración `024_repair_status_cleanup.sql`: migra datos y desactiva `en_proceso/listo` en `repair_catalog_items`.

## Reglas de negocio

### Entrada
- El campo **Estado** no se muestra en Entrada.
- Una boleta nueva se guarda como `pendiente`.
- Al editar desde Entrada, se preserva el estado actual (no se pisa).

### Reparación
- Selector de **Estado** disponible en Reparación.
- **Fecha de entrega (`delivered_at`)**: visible/editable en la fila Estado/Técnico.
- Al pasar a `entregado`, si no hay `delivered_at`, se autocompleta con la fecha/hora actual (frontend y backend).
- **Checkbox Entrega**: al tildar, pasa a `entregado` y setea fecha/hora actual; al destildar en `entregado`, vuelve a `reparado` conservando la fecha cargada.
- Si la reparación está `facturada`, el cambio de estado está restringido; se debe anular la factura vinculada para cambiar estado.

### Cobro sin factura
- Estado `cobrado s/facturacion` requiere forma de cobro.
- Sincroniza con caja según lógica del controller (verificar casos de efectivo/transferencia y duplicados por factura).

## Datos y migraciones

Migraciones relevantes:
- `009_technical_repairs.sql` — tabla principal.
- `010_repair_catalogs_clients.sql` — catálogos y clientes.
- `011_repair_parts.sql` — repuestos.
- `012_repair_labor_iva.sql` — IVA mano de obra.
- `022_repair_facturado_status.sql` — estado facturado / estado previo a factura.
- `023_repair_delivered_at.sql` — `delivered_at`.
- `024_repair_status_cleanup.sql` — limpieza `en_proceso/listo`.

Tablas clave (verificar nombres/campos exactos en migraciones):
- `technical_repairs`
- `repair_parts`
- `repair_catalog_items`
- `repair_clients`

## Endpoints principales

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/technical-repairs` | Listar/crear reparaciones |
| GET/PUT/DELETE | `/technical-repairs/:id` | Detalle/actualizar/eliminar |
| GET | `/technical-repairs/next-ticket` | Próximo número de boleta |
| GET | `/technical-repairs/stats` | KPIs |
| GET | `/technical-repairs/export` | Export CSV |
| GET | `/technical-repairs/reports` | Reportes |
| GET | `/technical-repairs/technicians` | Técnicos |
| POST | `/technical-repairs/technicians` | Crear técnico |
| GET/POST | `/technical-repairs/parts-catalog` | Repuestos/productos |
| GET/POST | `/repair-catalogs/:type` | Catálogos (estado, artículo, marca) |
| GET/POST | `/repair-clients` | Clientes de reparación |
| POST | `/upload/repair-image` | Imagen del equipo |

## Catálogos

- `GET /repair-catalogs/:type` devuelve ítems activos (`is_active=true`).
- Si estados viejos reaparecen en UI, verificar `repair_catalog_items` en BD.
- `statusExists` en backend valida contra catálogo activo.

## Casos borde

- Editar desde Entrada no debe cambiar estado.
- Reparación facturada: no permitir cambio manual de estado.
- `cobrado s/facturacion`: requiere forma de cobro; evitar duplicado si ya hay ingreso por factura.
- `delivered_at`: se setea en transición a `entregado`; se puede ajustar manualmente.
- Catálogo con estados inactivos/históricos: no mostrar en selects.

## Verificación sugerida

- Crear boleta nueva: queda `pendiente`, sin campo Estado en Entrada.
- Editar boleta existente desde Entrada: conserva estado.
- En Reparación, marcar Entrega: estado `entregado` y fecha/hora cargada.
- Destildar Entrega: vuelve a `reparado`, conserva fecha.
- Export CSV incluye fecha de entrega.
- Confirmar que selects de estado no muestren `en_proceso` ni `listo`.
