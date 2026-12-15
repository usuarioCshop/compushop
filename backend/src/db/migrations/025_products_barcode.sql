-- Código de barras del producto. Se carga manualmente o con lector (el lector
-- envía el código como texto). El campo es opcional y se mantiene normalizado
-- (sin espacios alrededor; vacío se guarda como NULL).
ALTER TABLE products
  ADD COLUMN barcode text;

CREATE UNIQUE INDEX products_barcode_unique_idx
  ON products (barcode)
  WHERE barcode IS NOT NULL AND BTRIM(barcode) <> '';

CREATE INDEX products_barcode_idx ON products (barcode);
