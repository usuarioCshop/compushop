# Setup local

Guía para levantar Compushop en entorno de desarrollo.

## Requisitos

- Node.js 22 o superior.
- npm.
- PostgreSQL (Neon recomendado) o Docker para Postgres local.
- Git.

## Instalación

El repositorio no usa workspace en la raíz. Instalar dependencias por separado:

```bash
cd backend
npm install

cd ../frontend
npm install
```

> No copiar `node_modules` entre máquinas/sistemas operativos; los binarios nativos pueden ser incompatibles.

## Variables de entorno

### Backend (`backend/.env`)

Crear desde plantilla:

```bash
cd backend
cp .env.example .env
```

Variables principales (ver `backend/.env.example` para la lista completa):

| Variable | Obligatoria | Descripción |
| --- | --- | --- |
| `PORT` | No | Puerto del backend (default `4000`). |
| `NODE_ENV` | Recomendada | `development` en local. |
| `JWT_SECRET` | Sí | Secreto para firmar JWT. Cambiar en producción. |
| `JWT_EXPIRES_IN` | No | Vigencia del token (default `7d`). |
| `FRONTEND_URL` | No | Origen adicional permitido por CORS. |
| `DATABASE_URL` | Sí | Conexión pooled de Neon/Postgres para runtime. |
| `DATABASE_URL_UNPOOLED` | Recomendada | Conexión directa para migraciones/seed. |
| `TEST_DATABASE_URL` | Para tests | BD separada para tests. La suite es destructiva. |
| `PGPOOL_MAX` | No | Máximo de conexiones del pool. |
| `PGSSL` / `PG_SSL_NO_VERIFY` | No | Ajustes SSL según entorno. |
| `SMTP_*`, `SMTP_FROM`, `CONTACT_TO` | No | Correo saliente. Si faltan credenciales SMTP, el contacto se guarda pero no se envía. |
| `BLOB_READ_WRITE_TOKEN` | No | Uploads persistentes en Vercel Blob. Sin token: disco local/efímero. |
| `ARCA_*`, `EMISOR_*`, `PTO_VTA` | Según facturación | Configuración ARCA/AFIP. Ver [facturacion-arca-homologacion.md](./facturacion-arca-homologacion.md). |
| `SEED_FORCE` | No | Permite seed con `NODE_ENV=production`; usar solo con procedimiento explícito. |

### Frontend (`frontend/.env`)

Opcional en desarrollo. Plantilla: `frontend/.env.example`.

```env
VITE_API_URL=http://localhost:4000/api
```

Si no se define, el cliente usa la configuración por defecto del proyecto (localhost en desarrollo).

## Base de datos

### Opción A: Neon (recomendado)

Configurar `DATABASE_URL` (pooled) y `DATABASE_URL_UNPOOLED` (directa) en `backend/.env`.

### Opción B: Postgres local con Docker

El repo incluye `docker-compose.yml` con Postgres 16 y Adminer:

```bash
docker compose up -d
```

- Postgres: `localhost:5432`
- Adminer: `http://localhost:8080`
- DB/user/password por defecto del compose: `compushop` / `compushop` / `compushop` (solo local).

> Ajustar `DATABASE_URL`/`DATABASE_URL_UNPOOLED` para apuntar a la BD local.

## Migraciones y seed

Con el backend detenido:

```bash
cd backend
npm run migrate:status
npm run migrate
npm run seed   # opcional, solo desarrollo
```

Reglas:
- La app no crea el esquema al arrancar; las migraciones son explícitas.
- `npm run seed` borra y re-siembra la BD apuntada. No usar en producción.
- Con `NODE_ENV=production`, el seed requiere `SEED_FORCE=true`.

## Levantar en desarrollo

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

## Tests

```bash
cd backend
npm test
```

- Requiere `TEST_DATABASE_URL` apuntando a una BD **distinta** a la de la app.
- La suite migra, trunca y re-siembra la BD de test.
- No ejecutar contra BD de desarrollo/productiva.

## Problemas comunes

- **Error de conexión DB:** revisar `DATABASE_URL`, SSL, puerto, credenciales y que la BD exista.
- **Migraciones fallan:** usar `DATABASE_URL_UNPOOLED` directa; revisar estado con `npm run migrate:status`.
- **CORS en local:** confirmar que el frontend corre en `5173` o configurar `FRONTEND_URL`.
- **Uploads no persisten en Vercel:** configurar `BLOB_READ_WRITE_TOKEN`.
- **Tests se saltean:** falta `TEST_DATABASE_URL`.
