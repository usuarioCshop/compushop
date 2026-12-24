# Documentación — Compushop

Índice de documentación técnica y operativa del proyecto.

## Guías

| Documento | Descripción |
| --- | --- |
| [manual.md](./manual.md) | Manual integral: uso de la aplicación (tienda, clientes, admin, servicio técnico, facturación) y guía técnica. |
| [setup.md](./setup.md) | Puesta en marcha local, variables de entorno y prerrequisitos. |
| [arquitectura.md](./arquitectura.md) | Estructura del proyecto, stack, flujo general y decisiones clave. |
| [api.md](./api.md) | Referencia de endpoints, auth, roles y convenciones de la API. |
| [operacion.md](./operacion.md) | Deploy, backups, migraciones, troubleshooting y rutina de sesión. |

## Módulos

| Documento | Descripción |
| --- | --- |
| [modulos/catalogo.md](./modulos/catalogo.md) | Productos, categorías, servicios, imágenes e import/export. |
| [modulos/pedidos.md](./modulos/pedidos.md) | Carrito, checkout, pedidos, estados y cobros. |
| [modulos/caja.md](./modulos/caja.md) | Sesiones de caja, movimientos, egresos, confirmaciones y resumen. |
| [modulos/facturacion.md](./modulos/facturacion.md) | Clientes fiscales, facturas, emisión, anulación, PDF y ARCA. |
| [modulos/servicio-tecnico.md](./modulos/servicio-tecnico.md) | Reparaciones, estados, repuestos, clientes, catálogos e informes. |

## Documentos existentes

| Documento | Descripción |
| --- | --- |
| [rutina-sesion.md](./rutina-sesion.md) | Rutina “buen día” / “hasta mañana”. |
| [superadmin.md](./superadmin.md) | Bootstrap y recuperación de superadmin. |
| [facturacion-arca-homologacion.md](./facturacion-arca-homologacion.md) | Homologación ARCA/AFIP. |
| [rotacion-password-neon.md](./rotacion-password-neon.md) | Rotación de credenciales Neon. |

## Convenciones de documentación

- Idioma: español, registro neutral/profesional.
- No incluir secretos, tokens, contraseñas ni datos reales sensibles.
- Actualizar la documentación del módulo cuando cambie su comportamiento.
- Preferir ejemplos reales, comandos exactos y reglas de negocio verificables.
- Si algo no está confirmado, marcarlo como `TODO` o `Por verificar`.
