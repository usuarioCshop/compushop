# Arquitectura

## Visión general

Compushop es una aplicación web para e-commerce y gestión interna de una casa de computación. Combina tienda pública (catálogo, carrito, pedidos, contacto) con panel administrativo (productos, pedidos, caja, facturación, servicio técnico, usuarios, configuración).

## Stack

| Capa | Tecnología |
| --- | --- |
| Frontend | React 18, Vite, Chakra UI, React Router, Axios, React Hook Form |
| Backend | Node.js, Express, JWT, Zod, Multer, PDFKit, Nodemailer |
| Base de datos | PostgreSQL (Neon) vía `pg` |
| Storage | Vercel Blob para uploads persistentes; fallback a disco local/efímero |
| Deploy | Vercel (frontend y backend serverless) |

## Estructura del repositorio

```text
backend/
  api/                  # Entry point serverless (Vercel)
  src/
    arca/               # Integración ARCA/AFIP
    config/             # Configuración
    controllers/        # Lógica por dominio
    db/                 # database.js, migrate.js, seed.js, migrations/
    middleware/         # auth, validate, etc.
    routes/             # Router principal
    utils/              # jwt, email, uploads, helpers
    validations/        # Esquemas Zod
  test/                 # Tests node --test

frontend/
  src/
    api/                # Cliente axios
    components/         # Componentes reutilizables
    context/            # AuthContext, CartContext
    pages/              # Páginas públicas y admin/
    theme/              # Tema Chakra claro/oscuro

docs/                   # Documentación técnica y operativa
odd/tasks/              # Checklists ODD
```

## Flujo general

```mermaid
flowchart LR
  U[Usuario / Admin / Técnico] --> FE[Frontend React SPA]
  FE -->|HTTP /api + JWT| BE[Backend Express]
  BE --> DB[(PostgreSQL / Neon)]
  BE --> BLOB[Vercel Blob / Disco]
  BE --> MAIL[SMTP opcional]
  BE --> ARCA[ARCA / AFIP]
```

## Backend

### Organización

- **Routes (`src/routes/index.js`):** define endpoints, middlewares de auth/rol, validación y uploads.
- **Validations (`src/validations/`):** esquemas Zod para body/query/params.
- **Controllers (`src/controllers/`):** reglas de negocio y acceso a datos.
- **DB (`src/db/`):** conexión, migraciones explícitas, seed.
- **Middleware (`src/middleware/`):** autenticación, autorización por rol, validación.

### Autenticación y roles

- Auth basada en JWT (`Authorization: Bearer <token>`).
- Roles observados en el código: `customer`, `tecnico`, `admin`, `superadmin`.
- El control de acceso se aplica en backend mediante middlewares (`authenticate`, `requireAdmin`, `requireSuperAdmin`, `requireTecnico`, `optionalAuth`).

### Módulos backend

| Dominio | Controller principal | Notas |
| --- | --- | --- |
| Auth | `authController` | Registro, login, perfil, recuperación |
| Catálogo | `products`, `categories`, `services` | CRUD y operaciones de catálogo |
| Pedidos | `ordersController` | Creación y gestión de estados |
| Usuarios | `usersController` | Administración de usuarios |
| Contacto | `contactController` | Mensajes de contacto |
| Configuración | `settingsController` | Settings de tienda |
| Dashboard | `dashboardController` | Métricas y backup |
| Wishlist | `wishlistController` | Favoritos de usuario |
| Servicio Técnico | `technicalRepairs`, `repairCatalogs`, `repairClients` | Reparaciones, catálogos, clientes |
| Facturación | `invoices`, `billingClients` | Facturas, clientes fiscales, ARCA |
| Caja | `cashController` | Sesiones, movimientos, resumen |

## Frontend

- SPA con React Router.
- Contextos para autenticación y carrito.
- Chakra UI con tema custom, soporte claro/oscuro y tokens.
- Formularios con React Hook Form en áreas migradas.
- En desarrollo, Vite proxya `/api` al backend.

## Datos y migraciones

- Esquema versionado en `backend/src/db/migrations/001..024+`.
- `npm run migrate` aplica migraciones pendientes.
- `npm run migrate:status` muestra estado.
- La app no crea/modifica esquema automáticamente al arrancar.
- Seed de desarrollo es destructivo y está protegido en producción.

## Uploads

- Imágenes generales: `POST /upload` (admin).
- Comprobantes: `POST /upload/receipt` (opcional auth).
- Imágenes de reparación: `POST /upload/repair-image` (técnico/admin).
- Con `BLOB_READ_WRITE_TOKEN`: almacenamiento persistente en Vercel Blob.
- Sin token: disco local; en Vercel puede ser efímero.

## Decisiones y consideraciones

- **Postgres como fuente de verdad:** compatible con serverless.
- **Validación en borde:** Zod en rutas sensibles.
- **Autorización server-side:** no depender solo de ocultar UI.
- **Módulos con impacto contable/stock:** caja, facturación, pedidos y servicio técnico requieren cuidado en cambios de estado.
- **Documentación viva:** actualizar docs del módulo junto con el cambio.

## TODO

- Agregar diagrama ER de tablas principales.
- Documentar matriz de permisos por endpoint.
- Documentar máquinas de estado (pedido, reparación, factura, caja).
- Documentar observabilidad/logs y estrategia de errores en producción.
