-- 024_repair_status_cleanup.sql
-- Servicio Técnico: "en_proceso" pasa a "pendiente" y "listo" pasa a "reparado".

UPDATE technical_repairs
SET status = 'pendiente'
WHERE status = 'en_proceso';

UPDATE technical_repairs
SET status = 'reparado'
WHERE status = 'listo';

-- Catálogo de estados: desactivar estados reemplazados.
UPDATE repair_catalog_items
SET is_active = false
WHERE type = 'status'
  AND name IN ('en_proceso', 'listo');
