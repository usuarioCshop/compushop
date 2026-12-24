# Manual de Compushop

Manual integral de la aplicación: guía de uso para clientes y operadores, y guía técnica para instalación, desarrollo, operación y mantenimiento.

> Este manual describe la aplicación tal como está implementada en el repositorio. Ante dudas de detalle, la fuente de verdad es el código y las migraciones en `backend/src/db/migrations/`.

## Índice

1. [Introducción](#1-introducción)
2. [Roles y permisos](#2-roles-y-permisos)
3. [Guía de uso: tienda pública](#3-guía-de-uso-tienda-pública)
4. [Guía de uso: cuenta de cliente](#4-guía-de-uso-cuenta-de-cliente)
5. [Panel de administración](#5-panel-de-administración)
6. [Servicio técnico](#6-servicio-técnico)
7. [Facturación](#7-facturación)
8. [Guía técnica: arquitectura e instalación](#8-guía-técnica-arquitectura-e-instalación)
9. [Base de datos y migraciones](#9-base-de-datos-y-migraciones)
10. [API y seguridad](#10-api-y-seguridad)
11. [Operación, deploy y mantenimiento](#11-operación-deploy-y-mantenimiento)
12. [Resolución de problemas](#12-resolución-de-problemas)
13. [Referencia rápida](#13-referencia-rápida)

---

## 1. Introducción

Compushop es una aplicación web para una casa de computación. Combina:

- **Tienda pública:** catálogo de productos y servicios, carrito, pedidos, favoritos y contacto.
- **Cuenta de cliente:** registro, inicio de sesión, recuperación de contraseña, historial de pedidos y favoritos.
- **Panel administrativo:** resumen/estadísticas, productos, servicios, pedidos, caja, mensajes, usuarios y configuración.
- **Servicio técnico:** boletas de reparación, diagnóstico, repuestos, mano de obra, estados, entrega, reportes y comprobantes PDF.
- **Facturación:** clientes fiscales, comprobantes, emisión, anulación, PDF y autorización electrónica ARCA/AFIP.

### Stack tecnológico

| Capa | Tecnología |
| --- | --- |
| Frontend | React 18 + Vite + Chakra UI (tema claro/oscuro), React Router, Axios, React Hook Form |
| Backend | Node.js + Express, JWT, Zod, Multer, PDFKit, Nodemailer, bcryptjs |
| Base de datos | PostgreSQL (Neon recomendado) vía `pg` |
| Almacenamiento de archivos | Vercel Blob (producción) o disco local/efímero (desarrollo) |
| Integración fiscal | ARCA/AFIP (WSAA/WSFE, CAE, QR RG 4291) |
| Deploy | Vercel (frontend y backend serverless) |

### Cómo está organizado este manual

- Las secciones 3 a 7 son **guía de uso** paso a paso para el día a día.
- Las secciones 8 a 12 son **guía técnica** para desarrolladores, administradores y responsables de operación.
- La sección 13 es una **referencia rápida** de rutas, estados y comandos.

---

## 2. Roles y permisos

La aplicación maneja cinco tipos de usuario:

| Rol | Descripción | Acceso principal |
| --- | --- | --- |
| **Visitante** | Usuario sin cuenta. | Tienda pública, carrito como invitado, contacto. |
| **Cliente (`customer`)** | Cuenta registrada. | Tienda, pedidos propios, favoritos, perfil. |
| **Técnico (`tecnico`)** | Personal de servicio técnico y facturación. | `/tecnico`, `/facturacion`. |
| **Admin (`admin`)** | Administración general del negocio. | Todo `/admin`, más `/tecnico` y `/facturacion`. |
| **Superadmin (`superadmin`)** | Administrador con privilegios de cuentas. | Todo lo de admin + gestión de admins/roles. |

### Reglas clave de permisos

- **Admin y Superadmin** pueden acceder a catálogo, pedidos, caja, mensajes, configuración y dashboard.
- **Técnico, Admin y Superadmin** acceden a servicio técnico y facturación.
- **Solo Superadmin** puede:
  - Crear cuentas (`POST /api/users`), incluidos roles `admin`, `customer` y `tecnico`.
  - Modificar o eliminar cuentas `admin`/`superadmin`.
  - Cambiar roles de usuarios.
  - Un Superadmin no puede crear otro `superadmin` por API ni cambiar su propio rol.
- Un `admin` no puede crear admins ni cambiar roles.
- La cuenta `superadmin` se crea/recupera por script (`npm run create-superadmin`), nunca por la API.

### Rutas privadas del frontend

| Ruta | Quién accede | Redirección si no autorizado |
| --- | --- | --- |
| `/admin` y subrutas | Admin, Superadmin | `/login` |
| `/tecnico` | Técnico, Admin, Superadmin | `/login` |
| `/facturacion` | Técnico, Admin, Superadmin | `/login` |

---

## 3. Guía de uso: tienda pública

### 3.1 Navegación

La barra superior (Navbar) ofrece:

- **Inicio** (`/`)
- **Productos** (`/productos`)
- **Servicios** (`/servicios`)
- **Contacto** (`/contacto`)
- **Favoritos** (`/favoritos`)
- **Carrito** (`/carrito`)
- Selector de **tema claro/oscuro**
- **Ingresar** (`/login`) / **Registrarse** (`/registro`)

Si el usuario está autenticado, la barra muestra accesos a su cuenta, pedidos y, si tiene rol administrativo, al panel correspondiente.

### 3.2 Inicio

La página principal presenta:

- Presentación de la tienda y accesos directos a productos, servicios y contacto.
- Sección de propuestas de valor: asesoramiento, servicio técnico y soluciones para oficina.
- Vista previa del catálogo de productos.
- Sección de servicios técnicos (armado, reparación, mantenimiento).
- Llamados a la acción para explorar catálogo o contactar.

### 3.3 Catálogo de productos

En `/productos` se listan los productos activos.

- Búsqueda por nombre, descripción, marca, slug o código de barras.
- Filtros por categoría, marca y disponibilidad.
- Cada producto muestra nombre, precio, imagen y estado.
- Al abrir el detalle (`/producto/:id`) se ve la información completa, imágenes, stock y opciones para agregar al carrito o a favoritos.

### 3.4 Servicios

En `/servicios` se listan los servicios ofrecidos (armado, reparación, mantenimiento, etc.).

- Cada servicio tiene su ficha en `/servicio/:id` con detalle, precio y duración.
- Los servicios activos pueden agregarse al carrito como un ítem más del pedido.
- Desde la página se puede contactar a la tienda para consultas.

### 3.5 Favoritos

- Con sesión iniciada, el usuario puede marcar productos como favoritos.
- En `/favoritos` se listan los productos guardados.
- Requiere autenticación (`GET/POST/DELETE /api/wishlist`).

### 3.6 Carrito y checkout

En `/carrito` el cliente revisa los ítems agregados y completa el pedido.

**Datos solicitados en el checkout:**

- Nombre
- Email
- Teléfono
- Dirección de envío
- Forma de pago
- Notas (opcional)

**Formas de pago disponibles:**

- **Efectivo**
- **Transferencia**

**Reglas del checkout:**

- Nombre y email son obligatorios.
- Si elige **transferencia**, debe subir un **comprobante** (imagen JPG/PNG/WebP/GIF o PDF, hasta 5 MB) o marcar que no pudo subirlo.
- El pedido se crea con estado inicial **`confirmado`**.
- Los pedidos pueden crearse como invitado o con usuario autenticado.
- El stock se descuenta según el flujo de estados (ver sección de pedidos).

### 3.7 Contacto

En `/contacto` el visitante envía una consulta con:

- Nombre
- Email
- Teléfono
- Asunto
- Mensaje

El mensaje se guarda en la base de datos y, si hay SMTP configurado (variables de entorno o ajustes del panel), se envía por correo al destinatario configurado. Si no hay credenciales SMTP, el mensaje se guarda igual y no se envía correo.

Los mensajes recibidos se administran desde **Admin → Mensajes**.

---

## 4. Guía de uso: cuenta de cliente

### 4.1 Registro

En `/registro` el usuario crea su cuenta con:

- Nombre completo
- Email
- DNI (se usa también para recuperar la contraseña)
- Contraseña
- Teléfono
- Dirección

### 4.2 Inicio de sesión

En `/login` se ingresa con **email** y **contraseña**. La sesión usa un token JWT almacenado en el cliente.

### 4.3 Recuperación de contraseña

1. En `/recuperar-clave` el usuario ingresa su **DNI** y, opcionalmente, su email.
2. El sistema genera un enlace/token de restablecimiento.
3. En `/reset-password` se define la nueva contraseña.

> En desarrollo, la pantalla puede mostrar el token para continuar el flujo manualmente.

### 4.4 Pedidos del cliente

El usuario autenticado puede consultar sus pedidos (`GET /api/orders`). Cada pedido incluye:

- Número de pedido
- Estado
- Ítems
- Total
- Método de pago
- Dirección y notas

---

## 5. Panel de administración

### 5.1 Acceso y navegación

Disponible en `/admin` para roles `admin` y `superadmin`. La barra de navegación se organiza en dos grupos:

**Operación**
- Resumen (`/admin`)
- Pedidos (`/admin/pedidos`)
- Productos (`/admin/productos`)
- Servicios (`/admin/servicios`)
- Servicio técnico (`/tecnico`)

**Gestión**
- Caja (`/admin/caja`)
- Facturación (`/facturacion`)
- Usuarios (`/admin/usuarios`)
- Mensajes (`/admin/mensajes`)
- Configuración (`/admin/configuracion`)

El botón **Tienda** (o **Volver a la tienda**) regresa al sitio público.

### 5.2 Resumen (Dashboard)

En `/admin` se muestra un panel con:

- **Pedidos pendientes** (`pendiente`, `confirmado`, `preparando`)
- **Ingresos** acumulados
- **Mensajes sin leer**
- **Cantidad de productos** en catálogo
- Listado de pedidos recientes
- Productos con stock bajo
- Accesos rápidos a los módulos
- Herramientas de administración:
  - **Valor 1 USD (ARS):** tipo de cambio para actualizar precios.
  - **IIBB (%):** porcentaje de Ingresos Brutos.
  - **Actualizar precios:** recalcula precios de productos según costos.
  - **Descargar backup:** respaldo de la base (`GET /api/dashboard/backup`).

### 5.3 Productos

En `/admin/productos` se administra el catálogo.

**Acciones principales:**

- **Nuevo producto**
- **Editar** / **Eliminar**
- **Exportar** (XLSX/XLS/CSV)
- **Importar** (XLSX/XLS/CSV)
- Búsqueda y filtros (categoría, marca, sin imagen, sin stock)
- Indicadores de stock crítico y productos sin código de barras

**Campos del producto:**

| Campo | Notas |
| --- | --- |
| Nombre | Obligatorio |
| Descripción | Texto libre |
| Código de barras | Opcional, único cuando no está vacío; se escanea o escribe |
| Precio | Precio de venta |
| Stock | Cantidad disponible |
| Categoría | Selector con botón `+` para crear una categoría sin salir del formulario |
| Marca | Selector/creación rápida; se guarda como texto libre |
| Imagen | Upload (max 4 MB, JPG/PNG/WebP/GIF) o URL |
| Activo | Visible en la tienda |
| Promoción | Marca de producto en promoción |
| Costos | Precio de compra, flete, ganancia, gasto variable, ingreso bruto, IVA |
| Precio calculado | Se calcula con los costos y se puede aplicar al precio de venta |

**Reglas:**

- La categoría nueva se crea con `POST /api/categories`.
- El código de barras duplicado se rechaza (HTTP 409) en alta/edición y se informa por fila en la importación.
- La importación/exportación incluye el código de barras.
- La actualización masiva de precios se hace por costo (`POST /api/products/update-prices`).

### 5.4 Servicios

En `/admin/servicios` se listan los servicios.

- **Nuevo servicio**, **Editar**, **Eliminar**.
- Campos: nombre, descripción, precio, duración, imagen, estado activo.
- Los servicios activos se publican en la tienda pública.

### 5.5 Pedidos

En `/admin/pedidos` se gestionan los pedidos.

**Estados disponibles:**

| Estado | Significado |
| --- | --- |
| `pendiente` | Pedido pendiente de acción |
| `confirmado` | Pedido confirmado |
| `preparando` | En preparación |
| `enviado` | Enviado |
| `cobrado` | Cobrado |
| `facturado` | Facturado |
| `cancelado` | Cancelado |

**Funcionalidades:**

- KPIs: pedidos visibles, pendientes de acción, cobrados/facturados.
- Filtros por estado, método de pago, fechas y búsqueda.
- Listado paginado con cambio de estado inline.
- Modal de detalle con ítems, datos del cliente, pago y acciones.
- Acciones según estado:
  - **Confirmar pedido** (desde `pendiente`/`preparando`).
  - **Cobrar** (desde `confirmado`).
  - **Facturar** (desde `confirmado` o `cobrado` con transferencia).
  - **Anular factura** (desde `facturado`): anula la factura vinculada, pasa el pedido a `cancelado` y repone stock.

**Reglas de negocio importantes:**

- Un pedido **`facturado`** no permite cambios manuales de estado.
- El estado `facturado` solo se asigna al emitir la factura del pedido.
- El **stock** se descuenta al pasar a `cobrado` y se repone si un pedido cobrado se cancela.
- Para métodos de pago que impactan stock al cobrar, el sistema aplica la misma lógica de descuento/reposición.
- Los pedidos con factura vinculada tienen reglas específicas para anular/cambiar estado.
- Un pedido de invitado no tiene `user_id`.

**Estados de pago del pedido:** el pedido guarda `payment_method` (`efectivo`/`transferencia`), `payment_receipt_url` y `payment_receipt_pending`.

### 5.6 Mensajes

En `/admin/mensajes` se muestra la bandeja de los mensajes enviados desde Contacto.

- Indicadores: total, sin leer, leídos.
- Botón **Marcar como leído** por mensaje.
- Los mensajes se conservan aunque no haya SMTP.

### 5.7 Usuarios

En `/admin/usuarios` se administran las cuentas.

- Indicadores: administradores, técnicos y total.
- Crear usuario (visible para Superadmin; ver reglas de roles).
- Roles disponibles: `customer`, `tecnico`, `admin`, `superadmin` (la API valida la creación según el documento de rol).
- Campos: nombre, email, contraseña, rol, DNI/CUIT, teléfono, dirección.
- Eliminar usuario (con restricciones: no autoeliminarse; cuentas admin/superadmin solo las elimina Superadmin).

### 5.8 Configuración

En `/admin/configuracion` se guardan los datos de la tienda y del correo.

**Datos de la tienda:**
- Nombre de la tienda
- WhatsApp
- Email de contacto
- Dirección
- CUIT
- Condición IVA
- Inicio de actividades
- Ingresos Brutos
- Punto de venta por defecto

**Correo (SMTP):**
- SMTP Host
- SMTP Puerto
- SMTP Usuario
- SMTP Contraseña (dejar vacío para no cambiar)
- Email remitente (From)
- Email que recibe contacto

### 5.9 Caja

En `/admin/caja` se gestiona la caja diaria. Solo roles admin/superadmin (`requireAdmin`).

**Conceptos:**
- **Sesión de caja:** período abierto/cerrado con su `opening_balance`, movimientos y cierre/arqueo.
- **Categoría de caja:** clasificación de egresos.
- **Movimiento:** ingreso o egreso; puede estar `pendiente_verificacion`/`pendiente_cobro`, confirmado o anulado.

**Pestañas:**
- **Resumen**
- **Ingresos por transferencia**
- **Movimientos**
- **Egresos**
- **Cierre diario**

**Operaciones:**

1. **Abrir sesión** (si no hay una abierta). Si queda una sesión abierta de un día anterior, aparece el aviso **"Cierre pendiente de la sesión anterior"** y hay que cerrarla antes de operar.
2. **Ingreso manual** (si está permitido y no hay cierre pendiente).
3. **Registrar egreso** (categoría obligatoria; se pueden crear categorías desde el formulario).
4. **Confirmar cobro** de ingresos por transferencia pendientes.
5. **Anular movimiento** y **eliminar egreso manual** (según regla).
6. **Cerrar caja** con arqueo; el histórico de cierres permite ver el detalle de cada sesión.

**Indicadores del resumen:**
- Ingresos por transferencia (cobrados)
- Transferencias pendientes
- Egresos totales
- Saldo neto (cobrados − egresos)
- Saldo de efectivo esperado: apertura + ingresos efectivo cobrados − egresos efectivo
- Ingresos por medio (efectivo, transferencia, cuenta corriente)
- Ingresos por origen (factura, pedido, reparación, otro)
- Egresos en efectivo

**Reglas de negocio:**
- Las operaciones que afectan caja pueden requerir una caja abierta.
- Pedido cobrado, reparación `cobrado s/facturacion` y facturación pueden generar o sincronizar movimientos de caja.
- Se evitan duplicados de ingreso cuando ya existe uno por factura/reparación.
- La confirmación aplica a movimientos pendientes (por ejemplo, transferencias).

---

## 6. Servicio técnico

### 6.1 Acceso

Disponible en `/tecnico` para roles `tecnico`, `admin` y `superadmin`. También se llega desde el menú admin en **Operación → Servicio técnico**.

### 6.2 Estructura de la pantalla

La pantalla principal tiene KPIs y cuatro pestañas:

1. **Histórico de Órdenes** (`HistoricoTab`)
2. **Entrada** (`EntradaTab`)
3. **Reparación** (`ReparacionTab`)
4. **Informes** (`InformesTab`)

### 6.3 Estados de una boleta

Estados de operación normal:

| Estado | Descripción |
| --- | --- |
| `pendiente` | Ingresada, pendiente de reparación |
| `reparado` | Reparada, lista para entrega |
| `entregado` | Entregada al cliente (con fecha de entrega) |
| `cancelado` | Cancelada |
| `facturado` | Asignado por el flujo de facturación |
| `cobrado s/facturacion` | Cobrada sin factura (requiere forma de cobro) |

Estados históricos retirados: `en_proceso` (reemplazado por `pendiente`) y `listo` (reemplazado por `reparado`). La limpieza de datos y catálogo se hizo en la migración `024_repair_status_cleanup.sql`.

### 6.4 Entrada de una boleta

En la pestaña **Entrada** se registra una reparación nueva o se edita una existente.

**Datos de la boleta:**
- Nº de boleta (se puede obtener el próximo con `GET /technical-repairs/next-ticket`)
- Fecha de recepción
- Fecha probable de reparación
- Cliente: nombre, domicilio, DNI/ID, email, teléfono
  - Búsqueda de clientes existentes (`repair-clients`)
  - Posibilidad de crear un cliente nuevo desde el modal
- Equipo: artículo, marca, modelo, número de serie
  - Catálogos de artículo/marca con creación rápida (`repair-catalogs/:type`)
- Técnico asignado (catálogo de técnicos)
- Daño reportado (mínimo 3 caracteres)
- Notas
- Imagen del equipo (opcional)

**Reglas de la entrada:**
- El campo **Estado** no se muestra en Entrada.
- Una boleta nueva se guarda como `pendiente`.
- Al editar desde Entrada, se **preserva el estado actual** (no se pisa).
- Validaciones: nombre del cliente (mín. 2 caracteres), daño reportado (mín. 3), email válido si se completa.

**Comprobante de entrada:**
- Al crear una orden se genera y **auto-descarga** el comprobante PDF de ingreso.
- El PDF es compacto, en media hoja A4.
- También se puede descargar luego desde el histórico/detalle (`GET /technical-repairs/:id/receipt/intake`).

### 6.5 Reparación y entrega

En la pestaña **Reparación** se trabaja sobre las boletas activas (`pendiente` y `reparado`).

**Campos y acciones:**
- Selector de **Estado**
- **Técnico asignado**
- **Entrega** (checkbox) y **Fecha de entrega** (`delivered_at`)
- **Forma de cobro** (solo si el estado es `cobrado s/facturacion`; valores `efectivo` o `transferencia`)
- **Diagnóstico**
- **Notas**
- **Mano de obra** y **IVA sobre mano de obra**
- **Repuestos** (`RepairPartsEditor`): búsqueda en catálogo de productos/repuestos, cantidades, precios e impacto de stock
- Total calculado de la reparación
- **Guardar reparación**

**Reglas de entrega:**
- Al pasar a `entregado` sin fecha cargada, `delivered_at` se autocompleta con la fecha/hora actual (frontend y backend).
- Al tildar **Entrega**, pasa a `entregado` y fija la fecha/hora actual.
- Al destildar la entrega estando en `entregado`, vuelve a `reparado` y conserva la fecha cargada.
- La fecha de entrega se puede ajustar manualmente.
- Al guardar una reparación legacy con fecha nula, se completa.

**Reglas de cobro sin factura:**
- `cobrado s/facturacion` requiere forma de cobro (`efectivo` o `transferencia`).
- Sincroniza con caja según la lógica del controller; se evitan duplicados cuando ya existe un ingreso por factura.

**Reglas de facturación:**
- Si la reparación está `facturado`, el cambio de estado está restringido; hay que anular la factura vinculada para poder cambiarlo.
- Al facturar una reparación se puede pasar a `facturado`; al anular la factura se restaura el estado previo (`status_before_invoice`).

**Comprobante de entrega:**
- Se descarga desde el histórico/detalle (`GET /technical-repairs/:id/receipt/delivery`), en PDF compacto media hoja A4.

### 6.6 Histórico de órdenes

En la pestaña **Histórico** se consultan todas las boletas.

- Búsqueda por boleta, cliente, artículo, etc.
- Filtros: estado, recibida desde/hasta, probable desde/hasta.
- Ordenamiento por columnas (por ejemplo, estado y fecha de recepción).
- Paginación (20 por página).
- **Exportar CSV**.
- **Ver detalle** con acciones: **Comprobante de entrada**, **Comprobante de entrega**, **Editar**.
- Al presionar **Editar** desde el histórico, se abre la pestaña **Reparación** con la orden seleccionada.

### 6.7 Informes

En la pestaña **Informes** se generan reportes por criterio.

- Criterios y filtros: recibido desde/hasta, estado, cliente, artículo, marca, repuesto.
- Tabla de resultados con totales (repuestos, mano de obra, total).
- **Exportar CSV**.

Endpoints relacionados: `GET /technical-repairs/stats`, `GET /technical-repairs/reports`, `GET /technical-repairs/reports/export`.

### 6.8 API de servicio técnico

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/technical-repairs` | Listar/crear reparaciones |
| GET/PUT/DELETE | `/technical-repairs/:id` | Detalle/actualizar/eliminar |
| GET | `/technical-repairs/next-ticket` | Próximo número de boleta |
| GET | `/technical-repairs/stats` | KPIs |
| GET | `/technical-repairs/export` | Exportar CSV |
| GET | `/technical-repairs/reports` | Reportes |
| GET | `/technical-repairs/reports/export` | Exportar reporte CSV |
| GET/POST | `/technical-repairs/technicians` | Técnicos |
| GET/POST | `/technical-repairs/parts-catalog` | Catálogo de repuestos/productos |
| GET/POST | `/repair-catalogs/:type` | Catálogos (estado, artículo, marca) |
| GET/POST | `/repair-clients` | Clientes de reparación |
| POST | `/upload/repair-image` | Imagen del equipo (JPG/PNG/WebP/GIF, máx. 4 MB) |
| GET | `/technical-repairs/:id/receipt/intake` | Comprobante PDF de entrada |
| GET | `/technical-repairs/:id/receipt/delivery` | Comprobante PDF de entrega |

Todos requieren autenticación con rol `tecnico`, `admin` o `superadmin`.

---

## 7. Facturación

### 7.1 Acceso

Disponible en `/facturacion` para roles `tecnico`, `admin` y `superadmin`. También se llega desde **Gestión → Facturación**.

### 7.2 Pantalla de facturación

**Acciones principales:**
- **Nueva factura**
- Filtros y búsqueda de comprobantes
- Indicadores: comprobantes visibles, borradores, emitidas
- Listado con columnas: Nº, Fiscal, Fecha, Cliente, Estado, ARCA, Total, Acciones
- Acciones por fila: **Ver**, **Editar** (borrador), **PDF**, **Eliminar** (borrador)

**Estados del comprobante:**
| Estado | Descripción |
| --- | --- |
| `borrador` | Editable, no emitido |
| `emitida` | Emitido |
| `anulada` | Anulado |

**Estado ARCA:**
| Estado | Color | Significado |
| --- | --- | --- |
| `pending` | Amarillo | Pendiente |
| `approved` | Verde | Aprobada (con CAE) |
| `rejected` | Rojo | Rechazada |

### 7.3 Crear una factura

1. Presionar **Nueva factura**.
2. Seleccionar o crear el **cliente fiscal** (receptor):
   - Búsqueda entre clientes de facturación, clientes de reparación y fuentes de datos.
   - Campos: nombre, tipo y número de documento (CUIT 80 / DNI 96 / Consumidor Final 99), condición IVA, etc.
3. Agregar ítems:
   - Desde producto (`GET /invoices/preload/product/:id`)
   - Desde reparación (`GET /invoices/preload/repair/:id`)
   - Ítems manuales
   - Cada ítem indica si **descuenta stock al emitir**, si **ya está descontado** o si **ya fue descontado en servicio técnico** (los repuestos consumidos en reparación se facturan sin nuevo descuento).
4. Revisar totales (neto, IVA por alícuota, total).
5. Guardar como **Borrador**.
6. Desde el detalle:
   - **Emitir (interna)**: cambia a `emitida`.
   - **Autorizar ARCA**: solicita CAE (ver más abajo).
   - **PDF**: descarga el comprobante.
   - **Anular** (si está emitida).

**Datos fiscales electrónicos del comprobante:** tipo (Factura A = 1 / Factura B = 6), concepto, documento/condición IVA del receptor, fechas de servicio, CAE, vencimiento CAE, estado ARCA y observaciones.

### 7.4 Reglas de negocio de facturación

- Al emitir una factura vinculada a una reparación, la reparación puede pasar a `facturado`.
- Al anular una factura vinculada, se restaura el estado previo de la reparación (`status_before_invoice`).
- Se evita doble facturación / cobro duplicado.
- La facturación puede impactar caja; se verifica el requisito de caja abierta y el tipo de movimiento.
- Existen migraciones para omitir impacto de caja/stock en ciertos casos (`020_invoice_skip_cash_stock_impact.sql`) y para vincular factura con pedido (`021_invoice_order_id.sql`).
- Los comprobantes **aprobados por ARCA con CAE son fiscalmente irreversibles**; anular en la UI no revierte el efecto fiscal. Ver sección 11.5.

### 7.5 Autorización ARCA/AFIP

En el detalle del comprobante, **Autorizar ARCA** abre un modal para completar:

- Tipo de comprobante: Factura B (6) o Factura A (1)
- Concepto
- Documento del receptor (tipo y número)
- Condición IVA del receptor
- Fechas de servicio (según concepto)

Al confirmar **Solicitar CAE**:

1. Se valida y calcula lo fiscal (neto, IVA, alícuotas soportadas: 0, 2.5, 5, 10.5, 21, 27).
2. Se numera con `FECompUltimoAutorizado + 1`.
3. Se solicita el CAE a ARCA.
4. Se guarda el estado (`pending`/`approved`/`rejected`) y el CAE.
5. El PDF fiscal se descarga como `factura-CAE-{CAE}.pdf` (o `factura-{número}.pdf` sin CAE), con CAE y QR RG 4291.

**Rechazos/pendientes:** si ARCA rechaza o hay error, el comprobante queda en `rejected`/error y puede corregirse y reintentarse. Ante timeout tras envío, reconciliar antes de reintentar para evitar duplicados.

**Requisitos para autorizar:** CUIT emisor, punto de venta y certificados configurados (ver sección 11.5 y `docs/facturacion-arca-homologacion.md`).

### 7.6 API de facturación

| Método | Ruta | Descripción |
| --- | --- | --- |
| GET/POST | `/billing-clients` | Listar/crear clientes fiscales |
| GET | `/billing-clients/sources` | Fuentes de datos para receptor |
| GET/PUT | `/billing-clients/:id` | Detalle/actualizar |
| GET | `/invoices/next-number` | Próximo número |
| GET | `/invoices/preload/product/:id` | Precarga desde producto |
| GET | `/invoices/preload/repair/:id` | Precarga desde reparación |
| GET/POST | `/invoices` | Listar/crear facturas |
| GET/PUT/DELETE | `/invoices/:id` | Detalle/editar/eliminar |
| GET | `/invoices/:id/pdf` | PDF |
| POST | `/invoices/:id/issue` | Emitir |
| POST | `/invoices/:id/void` | Anular |
| POST | `/invoices/:id/arca-authorize` | Autorizar en ARCA |

Todos requieren autenticación con rol `tecnico`, `admin` o `superadmin`.

---

## 8. Guía técnica: arquitectura e instalación

### 8.1 Estructura del repositorio

```text
compushop/
├── backend/
│   ├── api/                  # Entry point serverless (Vercel)
│   ├── src/
│   │   ├── arca/             # Integración ARCA/AFIP (wsaa, wsfe, fiscalCalc, qr)
│   │   ├── config/           # Configuración (arca.js, etc.)
│   │   ├── controllers/      # Lógica por dominio
│   │   ├── db/               # database.js, migrate.js, seed.js, migrations/
│   │   ├── middleware/       # auth, validate, etc.
│   │   ├── routes/           # index.js con el router principal
│   │   ├── utils/            # jwt, email, uploads, helpers
│   │   └── validations/      # Esquemas Zod
│   ├── scripts/              # create-superadmin.js, etc.
│   ├── test/                 # Tests node
│   └── package.json
├── frontend/
│   ├── src/
│   │   ├── api/              # client.js (Axios), uploads.js
│   │   ├── components/       # Navbar, Footer, ProductCard, technical-repairs/
│   │   ├── context/          # AuthContext, CartContext, WishlistContext
│   │   ├── pages/            # páginas públicas, admin/, TechnicalRepairs, Invoicing
│   │   ├── theme/            # tema Chakra
│   │   ├── App.jsx           # rutas y guards
│   │   └── main.jsx
│   └── package.json
├── docs/                     # documentación (este manual y guías por módulo)
├── design/                   # propuestas de diseño
├── docker-compose.yml        # Postgres 16 + Adminer para desarrollo
├── .github/workflows/ci.yml  # CI
└── README.md
```

### 8.2 Requisitos

- Node.js 22 o superior
- npm
- PostgreSQL (Neon recomendado) o Docker para Postgres local
- Git

### 8.3 Instalación

El repositorio no usa workspace en la raíz. Instalar dependencias por separado:

```bash
cd backend
npm install

cd ../frontend
npm install
```

> No copiar `node_modules` entre máquinas o sistemas operativos; los binarios nativos pueden ser incompatibles.

### 8.4 Variables de entorno

#### Backend (`backend/.env`)

Crear desde la plantilla:

```bash
cd backend
cp .env.example .env
```

Variables principales:

| Variable | Obligatoria | Descripción |
| --- | --- | --- |
| `PORT` | No | Puerto del backend (default `4000`) |
| `NODE_ENV` | Recomendada | `development` en local |
| `JWT_SECRET` | Sí | Secreto para firmar JWT; cambiar en producción |
| `JWT_EXPIRES_IN` | No | Vigencia del token (default `7d`) |
| `FRONTEND_URL` | No | Origen adicional permitido por CORS |
| `DATABASE_URL` | Sí | Conexión *pooled* de Neon/Postgres para runtime |
| `DATABASE_URL_UNPOOLED` | Recomendada | Conexión directa para migraciones/seed |
| `NEON_BRANCH` | No | Nombre del branch de Neon (p. ej. `production`) |
| `TEST_DATABASE_URL` | Para tests | BD separada para tests (la suite es destructiva) |
| `PGPOOL_MAX` | No | Máximo de conexiones del pool |
| `PGSSL` / `PG_SSL_NO_VERIFY` | No | Ajustes SSL según entorno |
| `SMTP_*`, `SMTP_FROM`, `CONTACT_TO` | No | Correo saliente; si faltan credenciales, el contacto se guarda pero no se envía |
| `BLOB_READ_WRITE_TOKEN` | No | Uploads persistentes en Vercel Blob; sin token: disco local/efímero |
| `ARCA_*`, `EMISOR_*`, `PTO_VTA` | Según facturación | Configuración ARCA/AFIP |
| `SEED_FORCE` | No | Permite seed con `NODE_ENV=production`; usar solo con procedimiento explícito |

#### Frontend (`frontend/.env`)

Opcional en desarrollo:

```env
VITE_API_URL=http://localhost:4000/api
```

Si no se define, el cliente usa la configuración por defecto (localhost en desarrollo).

### 8.5 Base de datos local con Docker

El repo incluye `docker-compose.yml` con PostgreSQL 16 y Adminer:

```bash
docker compose up -d
```

- Postgres: `localhost:5432`
- Adminer: `http://localhost:8080`
- DB/usuario/password por defecto (solo local): `compushop` / `compushop` / `compushop`

Ajustar `DATABASE_URL` y `DATABASE_URL_UNPOOLED` para apuntar a la base local.

### 8.6 Levantar en desarrollo

Backend:

```bash
cd backend
npm run dev
```

Frontend:

```bash
cd frontend
npm run dev
```

URLs:

- Backend: `http://localhost:4000`
- Frontend: `http://localhost:5173`
- Health check: `http://localhost:4000/api/health`

---

## 9. Base de datos y migraciones

### 9.1 Reglas generales

- La app **no crea el esquema al arrancar**; las migraciones son explícitas.
- `npm run migrate` corre contra `DATABASE_URL_UNPOOLED` (directa).
- `npm run migrate:status` muestra el estado de migraciones.
- `npm run seed` **borra y re-siembra** la base apuntada. No usar en producción.
- Con `NODE_ENV=production`, el seed requiere `SEED_FORCE=true`.

### 9.2 Aplicar migraciones

Con el backend detenido:

```bash
cd backend
npm run migrate:status
npm run migrate
npm run seed   # opcional, solo desarrollo
```

### 9.3 Migraciones del proyecto

Las migraciones viven en `backend/src/db/migrations/`:

| Migración | Tema |
| --- | --- |
| `001_init.sql` | Esquema inicial (usuarios, productos, pedidos, etc.) |
| `002_add_cost_fields.sql`, `002_product_import_fields.sql` | Campos de costos e importación de productos |
| `003_create_wishlist.sql` | Lista de favoritos |
| `003_product_promo.sql` | Promoción de productos |
| `004_product_costs.sql` | Costos de producto |
| `005_product_ingreso_bruto.sql` | Ingreso bruto |
| `006_services_costs.sql` | Costos de servicios |
| `007_superadmin.sql` | Rol `superadmin` |
| `008_order_payment.sql` | Datos de pago del pedido |
| `009_technical_repairs.sql` | Tabla principal de reparaciones |
| `010_repair_catalogs_clients.sql` | Catálogos y clientes de reparación |
| `011_repair_parts.sql` | Repuestos de reparación |
| `012_repair_labor_iva.sql` | IVA sobre mano de obra |
| `013_billing_settings.sql` | Configuración de facturación |
| `014_billing_clients.sql` | Clientes fiscales |
| `015_invoices.sql` | Facturas e ítems |
| `016_arca_tokens.sql` | Caché de Ticket de Acceso (TA) de WSAA |
| `017_invoice_arca_fields.sql` | Campos fiscales ARCA en facturas y clientes |
| `018_caja.sql` | Estructura base de caja |
| `019_order_status_rename.sql` | Renombra estados de pedidos a español e incorpora `facturado` |
| `020_invoice_skip_cash_stock_impact.sql` | Omite impacto de caja/stock en facturas marcadas |
| `021_invoice_order_id.sql` | Vínculo factura ↔ pedido |
| `022_repair_facturado_status.sql` | Estado `facturado` y estado previo a factura |
| `023_repair_delivered_at.sql` | Columna `delivered_at` (fecha de entrega) |
| `024_repair_status_cleanup.sql` | Limpieza de estados `en_proceso`/`listo` |
| `025_products_barcode.sql` | Código de barras en productos e índices |

### 9.4 Tablas clave

- **Usuarios:** `users` (roles `customer`, `tecnico`, `admin`, `superadmin`)
- **Catálogo:** `products`, `categories`, `services`, `wishlist`
- **Pedidos:** `orders`, `order_items`
- **Servicio técnico:** `technical_repairs`, `repair_parts`, `repair_catalog_items`, `repair_clients`
- **Facturación:** `billing_clients`, `invoices`, `invoice_items`, `arca_tokens`, `settings`
- **Caja:** tablas de sesiones, categorías y movimientos definidas en `018_caja.sql`
- **Mensajes:** tabla de contacto

> Para columnas y constraints exactas, revisar la migración correspondiente. Los esquemas pueden evolucionar; las migraciones son la fuente de verdad.

---

## 10. API y seguridad

### 10.1 Convenciones generales

- Base URL en desarrollo: `http://localhost:4000/api`
- Autenticación: header `Authorization: Bearer <token>` (JWT).
- Errores en JSON: `{ "error": "mensaje" }`.
- Roles aplicados por middleware:
  - `authenticate`: exige token válido.
  - `requireAdmin`: `admin` o `superadmin`.
  - `requireSuperAdmin`: solo `superadmin`.
  - `requireTecnico`: `tecnico`, `admin` o `superadmin`.
  - `optionalAuth`: intenta autenticar; si no hay token o es inválido, sigue como anónimo.
- Validación de entrada con Zod (`validate(schema)`).
- Límites de upload:
  - Imagen general: 4 MB (JPG/PNG/WebP/GIF).
  - Comprobante de pago: 5 MB (imagen o PDF).
  - Importación de productos: 10 MB (`.xlsx`, `.xls`, `.csv`).

### 10.2 Endpoints por módulo

#### Auth

| Método | Ruta | Auth |
| --- | --- | --- |
| POST | `/auth/register` | Público |
| POST | `/auth/login` | Público |
| GET | `/auth/me` | Autenticado |
| POST | `/auth/forgot-password` | Público |
| POST | `/auth/reset-password` | Público |

#### Categorías, productos y servicios

| Método | Ruta | Auth |
| --- | --- | --- |
| GET | `/categories` | Público |
| POST/PUT/DELETE | `/categories` | Admin |
| GET | `/products`, `/products/:id` | Público |
| GET | `/products/export` | Admin |
| POST | `/products/update-prices` | Admin |
| POST | `/products/import` | Admin |
| POST/PUT/DELETE | `/products` | Admin |
| GET | `/services`, `/services/:id` | Público |
| POST/PUT/DELETE | `/services` | Admin |

#### Pedidos

| Método | Ruta | Auth |
| --- | --- | --- |
| POST | `/orders` | Opcional |
| GET | `/orders` | Autenticado |
| GET | `/orders/pending-count` | Admin |
| GET | `/orders/:id` | Autenticado |
| PUT | `/orders/:id/status` | Admin |
| POST | `/orders/:id/void-invoice` | Admin |

#### Usuarios, contacto, configuración, dashboard, wishlist

| Método | Ruta | Auth |
| --- | --- | --- |
| GET | `/users` | Admin |
| POST | `/users` | Superadmin |
| PUT | `/users/:id` | Admin (con reglas de superadmin) |
| DELETE | `/users/:id` | Admin (con reglas de superadmin) |
| POST | `/contact` | Público |
| GET | `/contact` | Admin |
| PUT | `/contact/:id/read` | Admin |
| GET/PUT | `/settings` | Admin |
| GET | `/dashboard/stats` | Admin |
| GET | `/dashboard/backup` | Admin |
| GET/POST | `/wishlist` | Autenticado |
| DELETE | `/wishlist/:product_id` | Autenticado |

#### Uploads y salud

| Método | Ruta | Auth |
| --- | --- | --- |
| POST | `/upload` | Admin |
| POST | `/upload/repair-image` | Técnico/Admin/Superadmin |
| POST | `/upload/receipt` | Público/opcional |
| GET | `/health` | Público |

#### Caja

| Método | Ruta | Auth |
| --- | --- | --- |
| GET | `/cash/bootstrap` | Admin |
| GET | `/cash/session/current` | Admin |
| GET | `/cash/sessions` | Admin |
| POST | `/cash/sessions/open` | Admin |
| POST | `/cash/sessions/:id/close` | Admin |
| GET/POST | `/cash/categories` | Admin |
| PUT | `/cash/categories/:id` | Admin |
| GET/POST | `/cash/movements` | Admin |
| PUT | `/cash/movements/:id` | Admin |
| POST | `/cash/movements/:id/void` | Admin |
| POST | `/cash/movements/:id/confirm` | Admin |
| DELETE | `/cash/movements/:id` | Admin |
| GET | `/cash/summary` | Admin |

#### Facturación

Ver sección 7.6. Requiere `requireTecnico` (`tecnico`/`admin`/`superadmin`).

#### Servicio técnico

Ver sección 6.8. Requiere `requireTecnico` (`tecnico`/`admin`/`superadmin`).

### 10.3 Middleware y guards del frontend

- `PrivateAdmin`: valida `isAdmin` (`admin`/`superadmin`).
- `PrivateTecnico`: valida `isTecnico` (`tecnico`/`admin`/`superadmin`).
- `PrivateBilling`: valida `isBilling` (`tecnico`/`admin`/`superadmin`).
- `AuthContext` expone: `user`, `isAdmin`, `isSuperAdmin`, `isTecnico`, `isBilling`.
- `CartContext`: carrito persistido en el cliente.
- `WishlistContext`: favoritos del usuario autenticado.
- Rutas privadas ocultan el footer (`/admin`, `/tecnico`, `/facturacion`).

### 10.4 Seguridad

- No commitear `.env`, tokens, credenciales ni dumps con datos sensibles.
- Cambiar `JWT_SECRET` en producción (el default del código es público).
- Rotar credenciales ante exposición (ver `docs/rotacion-password-neon.md`).
- `TEST_DATABASE_URL` nunca debe apuntar a producción.
- `npm run seed` es destructivo; no usar en producción sin procedimiento explícito.
- Certificados y claves ARCA fuera del repo (`.gitignore`); nunca en Blob.
- Las cuentas admin/superadmin solo las gestiona el superadmin.
- El propio superadmin no puede cambiar su rol; no puede autoeliminarse.
- Helmet y rate-limit están configurados en el backend.
- En Vercel, sin `BLOB_READ_WRITE_TOKEN`, los uploads en disco son efímeros.

---

## 11. Operación, deploy y mantenimiento

### 11.1 Entornos

| Entorno | Uso | Precauciones |
| --- | --- | --- |
| Local/dev | Desarrollo y validación manual | Usar BD local/prueba; no apuntar tests a BD compartida sensible |
| Test | Pruebas automatizadas | `TEST_DATABASE_URL` separada; la suite es destructiva |
| Producción | Usuarios reales | No seed, no pruebas destructivas, cambios por flujo controlado |

### 11.2 Tests

```bash
cd backend
npm test
```

- Requiere `TEST_DATABASE_URL` apuntando a una base **distinta** de la de la app.
- La suite migra, trunca y re-siembra la base de test.
- No ejecutar contra base de desarrollo/productiva.
- En CI (`.github/workflows/ci.yml`) se usa un Postgres efímero en `localhost`, no Neon.
- Si `TEST_DATABASE_URL` falta, los tests se saltean (y en CI falla para evitar verdes falsos).

> En este proyecto, como regla operativa acordada, no se ejecuta `npm test` ni `npm run seed` sin confirmación explícita. Las validaciones manuales se hacen contra la base de prueba correspondiente.

### 11.3 Deploy

- Frontend y backend tienen configuración Vercel.
- El frontend usa `VITE_API_URL` para apuntar al backend.
- El backend requiere `DATABASE_URL` (y `DATABASE_URL_UNPOOLED` para migraciones) en variables de entorno.
- Tras merge a `main`, redeploy para tomar commits y variables de entorno.
- Uploads persistentes: configurar `BLOB_READ_WRITE_TOKEN` en Vercel.

**Checklist pre-release:**

- [ ] Migraciones aplicadas y verificadas.
- [ ] Variables de entorno presentes (sin secretos en el repo).
- [ ] Build del frontend OK (`npm run build` en `frontend`).
- [ ] Tests backend OK en base de test.
- [ ] Flujos críticos validados: login, catálogo, pedidos, caja, facturación, servicio técnico.
- [ ] Backup reciente disponible.
- [ ] Cambios de permisos/roles revisados.

### 11.4 Backups

- Endpoint admin: `GET /api/dashboard/backup` (requiere admin/superadmin).
- Implementación: intenta `pg_dump`; si no está disponible, genera un backup lógico Node/SQL data-only.
- Caveat: el fallback data-only requiere el mismo esquema para restaurar.

### 11.5 Facturación electrónica ARCA (homologación y producción)

#### Componentes

- `backend/src/config/arca.js`: configuración y secretos.
- Variables: `ARCA_ENV`, `ARCA_CERT_PATH`/`ARCA_KEY_PATH` o PEM, `EMISOR_CUIT`, `PTO_VTA`, etc.
- Servicios: `backend/src/arca/wsaa.js` (loginCms, firma CMS, caché de TA), `wsfe.js` (`FECompUltimoAutorizado`, `FECAESolicitar`), `fiscalCalc.js`, `qr.js`.
- API: `POST /api/invoices/:id/arca-authorize`.

#### Requisitos para homologación

1. Generar clave privada y CSR, obtener certificado de homologación en WSASS y autorizar el servicio `wsfe`.
2. Configurar en `backend/.env`: `ARCA_ENV=homologacion`, certificado y clave (`ARCA_CERT_PATH`/`ARCA_KEY_PATH` o PEM), `EMISOR_CUIT` y `PTO_VTA` habilitado en homologación. Completar datos fiscales del emisor en Ajustes.
3. Aplicar migraciones `013–017` en el entorno correspondiente.
4. Emitir un comprobante de prueba desde `/facturacion` → detalle → **Autorizar ARCA** (Factura B, Consumidor Final suele ser el caso más simple).

#### Paso a producción

1. Certificado y clave de producción emitidos en ARCA/AFIP, con `wsfe` autorizado; punto de venta habilitado en producción; datos fiscales del emisor completos.
2. Migraciones `013–017` aplicadas en producción.
3. Configurar variables: `ARCA_ENV=production`, `ARCA_CERT_PEM`/`ARCA_KEY_PEM` (o rutas), `EMISOR_CUIT`, `PTO_VTA` y datos complementarios.
4. Limpiar tokens ARCA en la base del ambiente: `DELETE FROM arca_tokens;` (o `TRUNCATE arca_tokens;`).
5. Redeploy del backend/frontend.
6. Verificar: abrir `/facturacion`, emitir un comprobante de prueba controlado, validar CAE aprobado, PDF con CAE/QR y nombre `factura-CAE-{CAE}.pdf`; monitorear logs iniciales.

#### Cambio de ambiente y tokens

El TA cacheado en `arca_tokens` es específico del ambiente/certificado. Al cambiar de homologación a producción (o viceversa), cambiar certificados o CUIT, se debe limpiar `arca_tokens` para forzar un nuevo login. Ejecutar el `DELETE FROM arca_tokens;` sobre la base del ambiente correspondiente y verificar con un comprobante de prueba.

#### Irreversibilidad

Los comprobantes aprobados por ARCA (con CAE) no pueden "des-aprobarse" ni eliminarse del registro fiscal. La anulación/corrección debe seguir la normativa vigente (por ejemplo, notas de crédito). No asumir que "anular" en la UI revierte el efecto fiscal.

#### Pendientes conocidos

- Numeración/concurrencia/reintento/reconciliación ante timeouts en producción (diferido).
- Reglas fiscales/totales más completas (diferido).
- Verificación de impacto de stock (implementado, pendiente de verificación).

Para el detalle completo, ver `docs/facturacion-arca-homologacion.md`.

### 11.6 Roles y cuenta superadmin

La app tiene roles `customer`, `admin`, `superadmin` y `tecnico` (desde la migración `007_superadmin.sql`).

**Bootstrap/recuperación del superadmin:**

```bash
cd backend
SUPERADMIN_EMAIL=super@compushop.com SUPERADMIN_PASSWORD='una-clave-larga-y-unica' npm run create-superadmin
```

- Si el email existe: resetea su contraseña y lo promueve a `superadmin`.
- Si no existe: crea el usuario.
- Requiere contraseña de al menos 12 caracteres.

**Nota de seguridad:** las credenciales del seed (`admin@compushop.com / admin123`, `cliente123`) son públicas. Crear el superadmin, cambiar esas claves y rotar `JWT_SECRET`.

### 11.7 Rutina de sesión

El proyecto define una rutina operativa (ver `docs/rutina-sesion.md`):

- **Arranque ("buen día"):** verificar ubicación y estado de git, recuperar contexto, confirmar dependencias y `.env`, levantar backend/frontend en terminales y validar contra base de prueba/local (nunca producción ni la base de tests destructiva).
- **Cierre ("hasta mañana"):** detener servidores (`Ctrl+C`), reportar `git status`, actualizar registro/ODD si corresponde, guardar resumen de sesión y despedirse.
- Regla: no ejecutar `npm test`, `npm run seed` ni acciones destructivas contra bases sin confirmación explícita.

### 11.8 Flujo de ramas del repositorio

El flujo de promoción acordado es:

```text
feature → test → dev2 → main
```

Los cambios se integran mediante PRs entre ramas y se promueven hasta `main`; tras el merge se actualiza el fetch y las ramas locales. No recrear ni borrar ramas sin pedido explícito.

---

## 12. Resolución de problemas

| Síntoma | Posibles causas | Acción |
| --- | --- | --- |
| `GET /api/health` falla en DB | `DATABASE_URL` incorrecta, SSL, red, branch de Neon | Verificar env, SSL, conectividad |
| Tests se saltean o fallan por DB | `TEST_DATABASE_URL` ausente o mal configurada | Configurar base de test separada |
| Migraciones fallan | Se usó conexión pooled o falta `DATABASE_URL_UNPOOLED` | Usar conexión directa; revisar `npm run migrate:status` |
| Upload falla en Vercel | Falta `BLOB_READ_WRITE_TOKEN` o límite de tamaño | Revisar token, tamaño y logs |
| Frontend no llega a la API | `VITE_API_URL`, proxy, CORS, backend caído | Revisar env, consola, network y CORS |
| Cambios de estado fallan | Reglas de negocio, caja cerrada, factura vinculada | Revisar controller/validación y estado actual |
| Datos viejos siguen apareciendo | Catálogo inactivo, caché UI, migración no aplicada | Verificar BD, recargar UI, confirmar `is_active`/estado real |
| No se descuentan/descuentan mal precios | Costos, tipo de cambio o IIBB desactualizados | Revisar configuración y actualizar precios |
| El contacto no envía correo | SMTP sin credenciales | Configurar `SMTP_*` o los ajustes del panel; el mensaje igual se guarda |
| ARCA devuelve error de autenticación | TA cacheado de otro ambiente/certificado | Limpiar `arca_tokens` y reintentar |
| Comprobante ARCA rechazado | Datos fiscales inválidos o incompletos | Revisar observaciones, corregir y reintentar |
| Si reaparecen estados `en_proceso`/`listo` | Dato viejo en `repair_catalog_items` | Verificar catálogo activo en BD (migración 024) |
| No se puede cambiar estado de reparación facturada | Factura vinculada emitida | Anular la factura vinculada primero |

---

## 13. Referencia rápida

### 13.1 Rutas del frontend

**Públicas:**

| Ruta | Página |
| --- | --- |
| `/` | Inicio |
| `/productos` | Catálogo de productos |
| `/producto/:id` | Detalle de producto |
| `/servicios` | Servicios |
| `/servicio/:id` | Detalle de servicio |
| `/carrito` | Carrito y checkout |
| `/favoritos` | Favoritos (requiere sesión para operar) |
| `/contacto` | Contacto |
| `/login` | Ingresar |
| `/registro` | Registro |
| `/recuperar-clave` | Recuperar contraseña |
| `/reset-password` | Nueva contraseña |

**Privadas:**

| Ruta | Página | Roles |
| --- | --- | --- |
| `/admin` | Resumen | Admin, Superadmin |
| `/admin/productos` | Productos | Admin, Superadmin |
| `/admin/servicios` | Servicios | Admin, Superadmin |
| `/admin/pedidos` | Pedidos | Admin, Superadmin |
| `/admin/caja` | Caja | Admin, Superadmin |
| `/admin/usuarios` | Usuarios | Admin, Superadmin |
| `/admin/mensajes` | Mensajes | Admin, Superadmin |
| `/admin/configuracion` | Configuración | Admin, Superadmin |
| `/tecnico` | Servicio técnico | Técnico, Admin, Superadmin |
| `/facturacion` | Facturación | Técnico, Admin, Superadmin |

### 13.2 Estados del sistema

**Pedidos:** `pendiente`, `confirmado`, `preparando`, `enviado`, `cobrado`, `facturado`, `cancelado`.

**Reparaciones:** `pendiente`, `reparado`, `entregado`, `cancelado`, `facturado`, `cobrado s/facturacion` (estados retirados: `en_proceso`, `listo`).

**Facturas:** `borrador`, `emitida`, `anulada`.

**ARCA:** `pending`, `approved`, `rejected`.

**Movimientos de caja:** ingreso/egreso; estados pendientes (`pendiente_verificacion`, `pendiente_cobro`), confirmados y anulados.

### 13.3 Comandos principales

**Backend:**

```bash
cd backend
npm install
npm run dev                 # desarrollo con --watch
npm start                   # producción
npm run migrate:status      # estado de migraciones
npm run migrate             # aplicar migraciones
npm run seed                # seed (destructivo, solo desarrollo)
npm run create-superadmin   # bootstrap/recuperación de superadmin
npm test                    # suite (requiere TEST_DATABASE_URL)
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
npm run build
npm run preview
```

**Docker local:**

```bash
docker compose up -d
```

### 13.4 Documentación relacionada

| Documento | Contenido |
| --- | --- |
| `README.md` | Visión general y stack |
| `docs/setup.md` | Setup local detallado |
| `docs/arquitectura.md` | Estructura y decisiones técnicas |
| `docs/api.md` | Referencia de endpoints |
| `docs/operacion.md` | Deploy, backups, troubleshooting y seguridad |
| `docs/superadmin.md` | Rol y bootstrap del superadmin |
| `docs/facturacion-arca-homologacion.md` | Runbook ARCA homologación/producción |
| `docs/rotacion-password-neon.md` | Rotación de credenciales de Neon |
| `docs/rutina-sesion.md` | Rutina de inicio/cierre de sesión |
| `docs/modulos/catalogo.md` | Módulo catálogo |
| `docs/modulos/pedidos.md` | Módulo pedidos |
| `docs/modulos/caja.md` | Módulo caja |
| `docs/modulos/facturacion.md` | Módulo facturación |
| `docs/modulos/servicio-tecnico.md` | Módulo servicio técnico |
