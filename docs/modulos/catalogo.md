# Módulo: Catálogo

## Objetivo

Administrar productos, categorías y servicios ofrecidos por la tienda, incluyendo imágenes, precios, stock e importación/exportación.

## Componentes principales

### Backend
- `backend/src/controllers/productsController.js`
- `backend/src/controllers/categoriesController.js`
- `backend/src/controllers/servicesController.js`
- Rutas: `/products`, `/categories`, `/services`, `/upload`

### Frontend
- Páginas públicas: `Products.jsx`, `ProductDetail.jsx`, `Services.jsx`
- Admin: `AdminProducts.jsx`, `AdminServices.jsx`, `AdminCategories.jsx` (verificar nombre exacto)

## Funcionalidades

### Productos
- Listado y detalle público.
- CRUD admin.
- En alta/edición, los botones `+` permiten agregar una categoría o una marca sin salir del formulario. La categoría se crea con `POST /categories`; la marca se guarda como texto libre en el producto.
- Código de barras opcional (`barcode`), cargable manualmente o con lector; se guarda sin espacios externos y es único cuando no está vacío.
- Búsqueda por nombre, descripción, marca, slug o código de barras.
- Exportación e importación (XLSX/XLS/CSV), incluyendo código de barras.
- Actualización de precios por costo.
- Imágenes por upload o URL.

### Categorías
- Listado público.
- CRUD admin.

### Servicios
- Listado y detalle público.
- CRUD admin.

## Endpoints principales

| Grupo | Rutas | Notas |
| --- | --- | --- |
| Products | `/products`, `/products/:id`, `/products/export`, `/products/import`, `/products/update-prices` | Mutaciones admin |
| Categories | `/categories`, `/categories/:id` | Mutaciones admin |
| Services | `/services`, `/services/:id` | Mutaciones admin |
| Upload | `/upload` | Imagen admin; Blob o disco |

## Reglas y consideraciones

- Mutaciones requieren permisos admin.
- Upload de imágenes: máximo según middleware (4MB para imagen general).
- En Vercel, sin `BLOB_READ_WRITE_TOKEN` el almacenamiento en disco es efímero.
- Import de productos: validar formato/columnas; probar en BD de prueba.
- El código de barras duplicado se rechaza con error 409 en alta/edición y se reporta por fila en importación.

## Datos

- Migraciones iniciales y posteriores relacionadas a productos/servicios/categorías.
- `025_products_barcode.sql` agrega `products.barcode` y sus índices.
- TODO: documentar tablas/campos exactos y relaciones.

## Casos borde

- Producto sin stock.
- Producto/servicio inactivo.
- Imagen inválida o demasiado grande.
- Import con datos inválidos.
- Actualización masiva de precios.

## Verificación sugerida

- CRUD de producto/categoría/servicio.
- Upload de imagen.
- Import/export en BD de prueba.
- Visualización pública y detalle.
