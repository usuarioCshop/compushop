-- 023_repair_delivered_at.sql
-- Fecha de entrega de la reparación (se setea al pasar a estado "entregado").

ALTER TABLE technical_repairs
  ADD COLUMN IF NOT EXISTS delivered_at timestamptz;
