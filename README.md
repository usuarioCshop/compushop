# Compushop

Aplicación web para una casa de computación: catálogo de productos y servicios, carrito, pedidos, contacto y panel de administración. Incluye módulos internos de caja, facturación y servicio técnico.

## Stack

- **Frontend:** React 18 + Vite + Chakra UI (tema claro/oscuro)
- **Backend:** Node.js + Express (API REST, JWT)
- **Base de datos:** PostgreSQL (Neon) vía `pg`
- **Deploy:** Vercel (frontend y backend serverless)

## Documentación

La documentación detallada está en [`docs/README.md`](./docs/README.md).

| Documento | Contenido |
| --- | --- |
| [docs/setup.md](./docs/setup.md) | Setup local, variables de entorno, migraciones y tests |
| [docs/arquitectura.md](./docs/arquitectura.md) | Estructura, flujo y decisiones técnicas |
| [docs/api.md](./docs/api.md) | Referencia de endpoints |
| [docs/operacion.md](./docs/operacion.md) | Deploy, backups, troubleshooting y seguridad |
| [docs/modulos/](./docs/modulos/) | Documentación por módulo (caja, facturación, pedidos, servicio técnico, catálogo) |

## Estructura del repositorio

```text
backend/                  # API REST (Express)
  api/                    # Entry point serverless para Vercel
  src/
    arca/                 # Integración ARCA/AFIP
    controllers/          # Lógica por dominio
    db/                   # database.js, migrate.js, seed.js, migrations/
    middleware/           # Auth, roles, validaciones
    routes/               # Router principal
    utils/                # JWT, email, uploads
    validations/          # Esquemas Zod
  test/                   # Tests con node --test

frontend/                 # SPA (React + Vite)
  src/
    api/                  # Cliente axios
    components/
    context/              # AuthContext, CartContext
    pages/                # Públicas y admin/
    theme/                # Tema Chakra

docs/                     # Documentación técnica/operativa
odd/tasks/                # Checklists y tareas ODD
```

## Inicio rápido

> Detalle completo en [docs/setup.md](./docs/setup.md).

### 1) Backend

```bash
cd backend
npm install
cp .env.example .env
# Completar DATABASE_URL, DATABASE_URL_UNPOOLED, JWT_SECRET, etc.
npm run migrate
npm run dev
```

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

- Backend: `http://localhost:4000`
- Frontend: `http://localhost:5173`
- Vite hace proxy de `/api` hacia el backend en desarrollo.

## Scripts principales

| Ubicación | Comando | Descripción |
| --- | --- | --- |
| `backend/` | `npm run dev` | Servidor con recarga (`node --watch`) |
| `backend/` | `npm start` | Servidor sin recarga |
| `backend/` | `npm run migrate` | Aplica migraciones pendientes |
| `backend/` | `npm run migrate:status` | Estado de migraciones |
| `backend/` | `npm run seed` | Carga datos de ejemplo (destructivo; servidor detenido) |
| `backend/` | `npm test` | Tests (requiere `TEST_DATABASE_URL` separada) |
| `frontend/` | `npm run dev` | Servidor de desarrollo Vite |
| `frontend/` | `npm run build` | Build de producción |
| `frontend/` | `npm run preview` | Preview del build |

## API (resumen)

Base: `/api`. El detalle está en [docs/api.md](./docs/api.md).

- **Auth:** registro, login, perfil, recuperación de contraseña.
- **Catálogo:** categorías, productos, servicios.
- **Pedidos:** creación, listado, detalle, cambio de estado.
- **Admin:** usuarios, contacto, settings, dashboard, backup.
- **Servicio Técnico:** reparaciones, catálogos, clientes, reportes.
- **Facturación:** clientes fiscales, facturas, emisión/anulación/PDF/ARCA.
- **Caja:** sesiones, categorías, movimientos, resumen.

## Seguridad y datos

- `.env` nunca se commitea; usar `.env.example` como plantilla.
- `TEST_DATABASE_URL` debe apuntar a una BD distinta: los tests son destructivos.
- `npm run seed` borra y re-siembra la BD apuntada; en producción requiere `SEED_FORCE=true`.
- No exponer credenciales, tokens ni datos reales en código, docs o issues.

## Deploy

Hay configuración de Vercel en `backend/` y `frontend/`. El backend requiere `DATABASE_URL`. El frontend apunta al backend mediante `VITE_API_URL`. Tras merge a `main`, redeploy para tomar commits y variables de entorno.

## Convenciones

- Idioma de interfaz, comentarios y docs del proyecto: español (registro neutral/profesional en documentación técnica).
- Backend en CommonJS; frontend en ESM.
- Commits en Conventional Commits, sin atribución de IA.
