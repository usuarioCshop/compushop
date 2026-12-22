# Operación

## Entornos

| Entorno | Uso | Precauciones |
| --- | --- | --- |
| Local/dev | Desarrollo y validación manual | Usar BD local/prueba; no apuntar tests a BD compartida sensible. |
| Test | Pruebas automatizadas | `TEST_DATABASE_URL` separada; suite destructiva. |
| Producción | Usuarios reales | No seed, no pruebas destructivas, cambios por flujo controlado. |

## Migraciones

```bash
cd backend
npm run migrate:status
npm run migrate
```

- Aplicar antes de validar cambios que dependan de esquema.
- La app no migra al arrancar.
- Revisar el output de migración y verificar cambios críticos en BD cuando la migración incluya updates de datos.
- En producción, aplicar con ventana/control según el cambio.

## Backups

- Endpoint admin: `GET /api/dashboard/backup` (requiere admin/superadmin).
- Implementación: intenta `pg_dump`; si no está disponible, genera backup lógico Node/SQL data-only.
- Caveat conocido: el fallback data-only requiere el mismo esquema para restaurar.

## Deploy

- Frontend y backend tienen configuración Vercel.
- Frontend usa `VITE_API_URL` para apuntar al backend.
- Backend requiere `DATABASE_URL` en variables de entorno.
- Tras merge a `main`, redeploy para tomar commits y variables de entorno.

## Checklist pre-release

- [ ] Migraciones aplicadas y verificadas.
- [ ] Variables de entorno presentes (sin secretos en repo).
- [ ] Build frontend OK.
- [ ] Tests backend OK en BD de test.
- [ ] Flujos críticos validados: login, catálogo, pedidos, caja, facturación, servicio técnico.
- [ ] Backup reciente disponible.
- [ ] Cambios de permisos/roles revisados.

## Troubleshooting

| Síntoma | Posibles causas | Acción |
| --- | --- | --- |
| `GET /api/health` falla DB | `DATABASE_URL` incorrecta, SSL, red, Neon branch | Verificar env, SSL, conectividad. |
| Tests se saltean/fallan por BD | `TEST_DATABASE_URL` ausente o mal configurada | Configurar BD de test separada. |
| Upload falla en Vercel | Falta `BLOB_READ_WRITE_TOKEN` o límite de tamaño | Revisar token, tamaño, logs. |
| Frontend no pega a API | `VITE_API_URL`, proxy, CORS, backend caído | Revisar env, consola, network, CORS. |
| Cambios de estado fallan | Reglas de negocio, caja cerrada, factura vinculada | Revisar controller/validación y estado actual. |
| Datos viejos siguen apareciendo | Catálogo inactivo, caché UI, migración de datos no aplicada | Verificar BD, recargar UI, confirmar `is_active`/estado real. |

## Seguridad operativa

- No commitear `.env`, tokens, credenciales ni dumps con datos sensibles.
- Rotar credenciales ante exposición. Ver [rotacion-password-neon.md](./rotacion-password-neon.md).
- `TEST_DATABASE_URL` nunca apunta a producción.
- `npm run seed` es destructivo; no usar en producción sin procedimiento explícito.

## Rutina de sesión

Seguir [rutina-sesion.md](./rutina-sesion.md) para “buen día” y “hasta mañana”.
