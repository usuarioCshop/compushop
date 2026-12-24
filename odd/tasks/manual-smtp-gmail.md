# Manual integral y SMTP Gmail — Compushop
Branch: `dev2`. Delivery: changes left uncommitted by explicit user constraint; no commit, push, PR or merge without a new explicit request.
Checks: no `npm test`, no `npm run seed`; validación manual solo contra la BD de prueba correspondiente. Verify with `node --check` and schema parse smoke.

## Specs

S1 — Manual integral de la aplicación (uso + técnico)
Petición literal: "bien podrias armar un manual de la aplicacion".
Alcance elegido por el usuario: "3" = Completo (uso + técnico).
Aceptación: documento en español que cubra tienda pública, cuenta, panel admin, servicio técnico, facturación, más arquitectura, instalación, variables de entorno, base de datos/migraciones, API, operación, deploy y resolución de problemas. Debe quedar indexado en `docs/README.md`. Hecho en `docs/manual.md`.

S2 — Configuración SMTP con Gmail para correo saliente
Petición literal: "quisiera ver si podesmos configurar el servidor smtp para el correo usando una cuenta de gmail o vercel tiene alguna forma de configurar uno".
Decisión del usuario: seguir con Gmail ("ok siguamos con gmail"). Para probar, el usuario puede cargar los datos desde el panel ("para probar podria ponerlas no mas en configuracion").
Alcance implementado: link de recuperación usa `FRONTEND_URL` (fallback producción `https://compushopvo.vercel.app`, dev `http://localhost:5173`) y la ruta correcta `/reset-password`; timeouts de conexión SMTP; validaciones de auth alineadas con el frontend (`dni` obligatorio + `email` opcional; `newPassword`). Configuración Gmail: `smtp.gmail.com`, puerto 587/465, cuenta Gmail, contraseña de aplicación de 16 caracteres, From igual a la cuenta o alias verificado, y `contact_to`.
Aceptación: schemas válidos, `node --check`, y prueba manual de contacto y recuperación cuando el usuario cargue la contraseña de aplicación.

## Tasks

- T1 [S1] route=inline status=implemented commit=823d642 : crear `docs/manual.md` (1247 líneas) y agregarlo a `docs/README.md`.
- T2 [S2] route=inline status=implemented commit=982a844 : corregir `backend/src/utils/email.js` (link de recuperación + timeouts) y `backend/src/validations/auth.js` (esquemas alineados al frontend).
- T3 [S2] route=inline status=pending commit=- : el usuario carga SMTP de Gmail en Admin → Configuración → Correo (SMTP) (o variables de entorno) y se prueba contacto + recuperación.

## Log

- L1 (2026-12-22): "bien podrias armar un manual de la aplicacion"
- L2 (2026-12-22): alcance elegido: "3" (Completo: uso + técnico).
- L3 (2026-12-22): "quisiera ver si podesmos configurar el servidor smtp para el correo usando una cuenta de gmail o vercel tiene alguna forma de configurar uno"
- L4 (2026-12-22): "que crees mejor?"
- L5 (2026-12-22): "ok siguamos con gmail"
- L6 (2026-12-22): "para probar podria ponerlas no mas en configuracion"
- L7 (2026-12-22): "bueno hasta mañana no termine pero seguimos mañana"
- L8 (2026-12-24): "ok dejemos esto como pendiente y crea una nueva rama llamada desktop y pasate a ella". Se creó la rama local `desktop` desde `dev2` (`git checkout -b desktop`) conservando los cambios pendientes sin commitear. T3 (SMTP) sigue pendiente.

Hallazgos: `getSetting` prioriza la tabla `settings` sobre las variables de entorno; la contraseña SMTP cargada por panel queda en texto plano y `GET /settings` la devuelve a admins. La recuperación de contraseña tenía dos bugs preexistentes: link a `localhost:5173/recuperar-clave` y schemas Zod con campos (`email` obligatorio, `password`) que no coincidían con el frontend (`dni` + email opcional, `newPassword`). Vercel no ofrece SMTP propio; permite salida SMTP por 465/587 en Node con `await`; Resend/HTTP API queda como opción futura si hay dominio verificado.

Validado: `node --check src/validations/auth.js src/utils/email.js` y parseo de schemas con Node (casos válidos y rechazados). No se ejecutó `npm test` ni `npm run seed`. Sin cambios commiteados.

Próximo paso: el usuario carga la contraseña de aplicación de Gmail en el panel y se prueban `/contacto` y `/recuperar-clave`.

- L9 (2026-12-24): User requested (verbatim): "realiza el commit y el push". Committed the SMTP/auth fixes as `982a844 fix(auth): alinea recuperación de contraseña y timeouts SMTP con el frontend`, and the manual (`docs/manual.md`, `docs/manual_compushop_ilustrado.docx`, `docs/README.md`, this document) as `823d642 docs: agrega manual integral de la aplicación`. Pushed branch `desktop` to `origin`. T3 (SMTP Gmail) remains pending user configuration.
