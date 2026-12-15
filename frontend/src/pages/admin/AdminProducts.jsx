import { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Box, Heading, Button, Table, Thead, Tbody, Tr, Th, Td, IconButton, useToast, useDisclosure,
  Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, ModalFooter, FormControl, FormLabel,
  Checkbox,
  Input, Textarea, NumberInput, NumberInputField, Select, Switch, HStack, Spinner, Center, Badge,
  VStack, Text, List, ListItem, Image,
} from '@chakra-ui/react';
import { FiPlus, FiEdit, FiTrash2, FiUpload, FiSearch, FiDownload } from 'react-icons/fi';
import api from '../../api/client';
import { resolveUploadUrl } from '../../api/uploads';

const formatPrice = (n) => new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS', maximumFractionDigits: 0 }).format(n);

const empty = { name: '', description: '', price: 0, stock: 0, category_id: '', brand: '', image: '', barcode: '', is_active: true, is_promo: false, flete: 0, ganancia: 0, gasto_variable: 0, ingreso_bruto: 0, purchase_price: 0, vat_rate: 0 };

export default function AdminProducts() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(empty);
  const [editId, setEditId] = useState(null);
  const { isOpen, onOpen, onClose } = useDisclosure();
  const [importing, setImporting] = useState(false);
  const [reporte, setReporte] = useState(null);
  const fileRef = useRef(null);
  const imgRef = useRef(null);
  const [uploadingImg, setUploadingImg] = useState(false);
  const [filterCat, setFilterCat] = useState('');
  const [filterBrand, setFilterBrand] = useState('');
  const [searchTerm, setSearchTerm] = useState('');
  const [filterNoImage, setFilterNoImage] = useState(false);
  const [filterNoStock, setFilterNoStock] = useState(false);
  const [settings, setSettings] = useState({});
  const [showNewCategory, setShowNewCategory] = useState(false);
  const [newCategory, setNewCategory] = useState('');
  const [addingCategory, setAddingCategory] = useState(false);
  const [showNewBrand, setShowNewBrand] = useState(false);
  const [newBrand, setNewBrand] = useState('');
  const [customBrands, setCustomBrands] = useState([]);
  const toast = useToast();
  const bg = 'bg.surface';
  const [searchParams, setSearchParams] = useSearchParams();
  const editHandledRef = useRef(false);

  useEffect(() => {
    api.get('/settings').then(r => setSettings(r.data.settings || {})).catch(() => {});
  }, []);

  const computedPrice = useMemo(() => {
    const compraUsd = Number(form.purchase_price) || 0;
    const usdRate = parseFloat(settings.usd_rate) || 0;
    if (compraUsd <= 0 || usdRate <= 0) return null;

    let base = compraUsd * usdRate;
    const vatRate = Number(form.vat_rate) || 0;
    const gastoVar = Number(form.gasto_variable) || 0;
    const iibb = parseFloat(settings.iibb_percent) || 0;

    base = base * (1 + vatRate / 100);
    base = base * (1 + iibb / 100);
    base = base * (1 + gastoVar / 100);

    const flete = Number(form.flete) || 0;
    const ganancia = Number(form.ganancia) || 0;
    let precio = base + flete + ganancia;
    precio = Math.round(precio);
    return precio;
  }, [form.purchase_price, form.vat_rate, form.flete, form.ganancia, form.gasto_variable, settings.usd_rate, settings.iibb_percent]);

  const load = () => {
    setLoading(true);
    Promise.all([
      api.get('/products?active=all&limit=1000'),
      api.get('/categories'),
    ]).then(([p, c]) => {
      setProducts(p.data.products || []);
      setCategories(c.data.categories || []);
    }).finally(() => setLoading(false));
  };

  useEffect(() => { load(); }, []);

  const openCreate = () => {
    setEditId(null);
    setForm(empty);
    setShowNewCategory(false);
    setNewCategory('');
    setShowNewBrand(false);
    setNewBrand('');
    onOpen();
  };
  const openEdit = (p) => {
    setEditId(p.id);
    setShowNewCategory(false);
    setNewCategory('');
    setShowNewBrand(false);
    setNewBrand('');
    setForm({
      name: p.name,
      description: p.description || '',
      price: p.price,
      stock: p.stock,
      category_id: p.category_id || '',
      brand: p.brand || '',
      image: p.image || '',
      barcode: p.barcode || '',
      is_active: p.is_active,
      is_promo: !!p.is_promo,
      flete: p.flete ?? 0,
      ganancia: p.ganancia ?? 0,
      gasto_variable: p.gasto_variable ?? 0,
      ingreso_bruto: p.ingreso_bruto ?? 0,
      purchase_price: p.purchase_price ?? 0,
      vat_rate: p.vat_rate ?? 0,
    });
    onOpen();
  };

  const addCategory = async () => {
    const name = newCategory.trim();
    if (!name) {
      toast({ title: 'Escribí el nombre de la categoría', status: 'warning' });
      return;
    }
    setAddingCategory(true);
    try {
      const { data } = await api.post('/categories', { name });
      const created = data.category;
      setCategories((prev) => [...prev.filter((c) => String(c.id) !== String(created.id)), created]);
      setForm((f) => ({ ...f, category_id: created.id }));
      setNewCategory('');
      setShowNewCategory(false);
      toast({ title: 'Categoría agregada', status: 'success' });
    } catch (err) {
      toast({ title: 'No se pudo agregar la categoría', description: err.response?.data?.error || err.message, status: 'error' });
    } finally {
      setAddingCategory(false);
    }
  };

  const addBrand = () => {
    const name = newBrand.trim();
    if (!name) {
      toast({ title: 'Escribí el nombre de la marca', status: 'warning' });
      return;
    }
    setCustomBrands((prev) => [...prev.filter((b) => b.toLowerCase() !== name.toLowerCase()), name]);
    setForm((f) => ({ ...f, brand: name }));
    setNewBrand('');
    setShowNewBrand(false);
  };

  const save = async () => {
    try {
      const payload = {
        ...form,
        price: Number(form.price),
        stock: Number(form.stock),
        category_id: form.category_id ? Number(form.category_id) : null,
        flete: Number(form.flete) || 0,
        ganancia: Number(form.ganancia) || 0,
        gasto_variable: Number(form.gasto_variable) || 0,
        ingreso_bruto: Number(form.ingreso_bruto) || 0,
        purchase_price: Number(form.purchase_price) || 0,
        vat_rate: Number(form.vat_rate) || 0,
      };
      if (editId) await api.put(`/products/${editId}`, payload);
      else await api.post('/products', payload);
      toast({ title: editId ? 'Actualizado' : 'Creado', status: 'success' });
      onClose();
      load();
    } catch (err) {
      toast({ title: 'Error', description: err.response?.data?.error, status: 'error' });
    }
  };

  const remove = async (id) => {
    if (!confirm('¿Eliminar producto?')) return;
    await api.delete(`/products/${id}`);
    toast({ title: 'Eliminado', status: 'info' });
    load();
  };

  const onSelectFile = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    setImporting(true);
    setReporte(null);
    try {
      const res = await api.post('/products/import', formData, { headers: { 'Content-Type': undefined } });
      setReporte(res.data.reporte);
      toast({ title: 'Importación finalizada', status: 'success' });
      load();
    } catch (err) {
      toast({ title: 'Error al importar', description: err.response?.data?.error || err.message, status: 'error' });
    } finally {
      setImporting(false);
      if (fileRef.current) fileRef.current.value = '';
    }
  };

  const uploadImage = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('image', file);
    setUploadingImg(true);
    try {
      const res = await api.post('/upload', formData, { headers: { 'Content-Type': undefined } });
      setForm((f) => ({ ...f, image: res.data.url }));
      toast({ title: 'Imagen subida', status: 'success' });
    } catch (err) {
      toast({ title: 'Error al subir imagen', description: err.response?.data?.error || err.message, status: 'error' });
    } finally {
      setUploadingImg(false);
      if (imgRef.current) imgRef.current.value = '';
    }
  };

  const brands = useMemo(() => {
    const set = new Set();
    products.forEach((p) => { if (p.brand) set.add(String(p.brand).trim()); });
    customBrands.forEach((b) => { if (b) set.add(String(b).trim()); });
    return Array.from(set).sort((a, b) => a.localeCompare(b));
  }, [products, customBrands]);

  const filtered = products.filter((p) => {
    const matchCat = filterCat ? String(p.category_id) === String(filterCat) : true;
    const matchBrand = filterBrand ? String(p.brand || '').trim() === filterBrand : true;
    const term = searchTerm.trim().toLowerCase();
    const matchSearch = term
      ? (p.name?.toLowerCase().includes(term) || p.brand?.toLowerCase().includes(term) || p.slug?.toLowerCase().includes(term) || String(p.barcode || '').toLowerCase().includes(term))
      : true;
    const hasImage = Boolean(p.image && String(p.image).trim());
    const matchNoImage = filterNoImage ? !hasImage : true;
    const matchNoStock = filterNoStock ? Number(p.stock || 0) <= 0 : true;
    return matchCat && matchBrand && matchSearch && matchNoImage && matchNoStock;
  });

  const exportProducts = async () => {
    try {
      const params = { active: 'all' };
      if (filterCat) {
        const cat = categories.find((c) => String(c.id) === String(filterCat));
        if (cat?.slug) params.category = cat.slug;
      }
      if (searchTerm.trim()) params.search = searchTerm.trim();
      if (filterBrand) params.brand = filterBrand;
      if (filterNoImage) params.no_image = '1';
      if (filterNoStock) params.no_stock = '1';
      const response = await api.get('/products/export', { params, responseType: 'blob' });
      const blob = new Blob([response.data], {
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `productos-${new Date().toISOString().slice(0, 10).replace(/-/g, '')}.xlsx`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      toast({ title: 'Exportación iniciada', status: 'success', duration: 3000 });
    } catch (err) {
      toast({ title: 'Error al exportar', description: err.response?.data?.error || err.message, status: 'error' });
    }
  };

  useEffect(() => {
    const editIdParam = searchParams.get('edit');
    if (!editIdParam || editHandledRef.current || loading) return;
    const product = products.find((p) => String(p.id) === String(editIdParam));
    if (product) {
      editHandledRef.current = true;
      openEdit(product);
      const next = new URLSearchParams(searchParams);
      next.delete('edit');
      setSearchParams(next, { replace: true });
    }
  }, [searchParams, products, loading]);

  if (loading) return <Center py={10}><Spinner color="brand.500" /></Center>;

  return (
    <Box>
      <HStack justify="space-between" mb={6} flexWrap="wrap" gap={2}>
        <Heading size="lg" fontWeight="700" letterSpacing="-0.02em">Productos</Heading>
        <HStack>
          <input ref={fileRef} type="file" accept=".xlsx,.xls,.csv" hidden onChange={onSelectFile} />
          <Button leftIcon={<FiDownload />} variant="outline" onClick={exportProducts}>Exportar</Button>
          <Button leftIcon={<FiUpload />} variant="outline" onClick={() => fileRef.current?.click()} isLoading={importing}>Importar Productos</Button>
          <Button leftIcon={<FiPlus />} colorScheme="brand" onClick={openCreate} borderRadius="full">Nuevo</Button>
        </HStack>
      </HStack>
      <HStack mb={4} flexWrap="wrap" gap={3} align="center">
        <HStack maxW="320px" w="full">
          <Input placeholder="Buscar por nombre, marca, slug o código..." value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} bg={bg} />
        </HStack>
        <Select maxW="240px" placeholder="Todas las categorías" value={filterCat} onChange={(e) => setFilterCat(e.target.value)} bg={bg}>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </Select>
        <Select maxW="240px" placeholder="Todas las marcas" value={filterBrand} onChange={(e) => setFilterBrand(e.target.value)} bg={bg}>
          {brands.map((b) => <option key={b} value={b}>{b}</option>)}
        </Select>
        <Checkbox isChecked={filterNoImage} onChange={(e) => setFilterNoImage(e.target.checked)}>Sin imágenes</Checkbox>
        <Checkbox isChecked={filterNoStock} onChange={(e) => setFilterNoStock(e.target.checked)}>Sin stock</Checkbox>
        <Text fontSize="sm" color="fg.muted">Mostrando {filtered.length} de {products.length}</Text>
      </HStack>
      <Box bg={bg} borderRadius="lg" borderWidth="1px" borderColor="border.subtle" boxShadow="shadow-card" overflowX="auto">
        <Table size="sm">
          <Thead><Tr><Th>Nombre</Th><Th>Código</Th><Th>Precio</Th><Th>Stock</Th><Th>Promo</Th><Th>Activo</Th><Th></Th></Tr></Thead>
          <Tbody>
            {filtered.map(p => (
              <Tr key={p.id}>
                <Td fontWeight="500">{p.name}</Td>
                <Td>{p.barcode ? <Badge variant="outline" borderRadius="full">{p.barcode}</Badge> : <Text color="fg.muted">—</Text>}</Td>
                <Td fontWeight="600">{formatPrice(p.price)}</Td>
                <Td><Badge colorScheme={p.stock <= 5 ? 'orange' : 'green'} borderRadius="full">{p.stock}</Badge></Td>
                <Td>{p.is_promo ? <Badge colorScheme="accent" variant="subtle" borderRadius="full">Sí</Badge> : <Text color="fg.muted">No</Text>}</Td>
                <Td>{p.is_active ? 'Sí' : <Text color="fg.muted">No</Text>}</Td>
                <Td>
                  <HStack>
                    <IconButton size="sm" icon={<FiEdit />} onClick={() => openEdit(p)} aria-label="Editar" />
                    <IconButton size="sm" icon={<FiTrash2 />} colorScheme="red" variant="ghost" onClick={() => remove(p.id)} aria-label="Eliminar" />
                  </HStack>
                </Td>
              </Tr>
            ))}
          </Tbody>
        </Table>
      </Box>

      <Modal isOpen={isOpen} onClose={onClose} size="xl">
        <ModalOverlay />
        <ModalContent>
          <ModalHeader>{editId ? 'Editar producto' : 'Nuevo producto'}</ModalHeader>
          <ModalBody>
            <FormControl mb={3} isRequired><FormLabel>Nombre</FormLabel><Input value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></FormControl>
            <FormControl mb={3}>
              <FormLabel>Código de barras</FormLabel>
              <Input
                value={form.barcode}
                onChange={e => setForm({ ...form, barcode: e.target.value })}
                placeholder="Escanear o escribir el código"
                autoComplete="off"
              />
              <Text mt={1} fontSize="xs" color="fg.muted">Se puede cargar manualmente o con lector de código de barras.</Text>
            </FormControl>
            <FormControl mb={3}><FormLabel>Descripción</FormLabel><Textarea value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></FormControl>
            <HStack mb={3}>
              <FormControl isRequired><FormLabel>Precio</FormLabel><NumberInput value={form.price} onChange={v => setForm({ ...form, price: v })}><NumberInputField /></NumberInput></FormControl>
              <FormControl><FormLabel>Stock</FormLabel><NumberInput value={form.stock} onChange={v => setForm({ ...form, stock: v })}><NumberInputField /></NumberInput></FormControl>
            </HStack>
            <FormControl mb={3}><FormLabel>Categoría</FormLabel>
              <HStack>
                <Select placeholder="Seleccionar" value={form.category_id} onChange={e => setForm({ ...form, category_id: e.target.value })}>
                  {categories.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
                </Select>
                <IconButton
                  icon={<FiPlus />}
                  aria-label="Agregar categoría"
                  title="Agregar categoría"
                  onClick={() => setShowNewCategory((v) => !v)}
                  flexShrink={0}
                />
              </HStack>
              {showNewCategory && (
                <HStack mt={2}>
                  <Input
                    size="sm"
                    placeholder="Nombre de la categoría"
                    value={newCategory}
                    onChange={e => setNewCategory(e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addCategory(); } }}
                  />
                  <Button size="sm" colorScheme="brand" onClick={addCategory} isLoading={addingCategory} flexShrink={0}>Agregar</Button>
                  <Button size="sm" variant="ghost" onClick={() => { setShowNewCategory(false); setNewCategory(''); }} flexShrink={0}>Cancelar</Button>
                </HStack>
              )}
            </FormControl>
            <FormControl mb={3}><FormLabel>Marca</FormLabel>
              <HStack>
                <Select value={form.brand || ''} onChange={e => setForm({ ...form, brand: e.target.value })}>
                  <option value="">Sin marca</option>
                  {brands.map(b => <option key={b} value={b}>{b}</option>)}
                  {form.brand && !brands.some(b => b.toLowerCase() === String(form.brand).trim().toLowerCase()) && (
                    <option value={form.brand}>{form.brand} (actual)</option>
                  )}
                </Select>
                <IconButton
                  icon={<FiPlus />}
                  aria-label="Agregar marca"
                  title="Agregar marca"
                  onClick={() => setShowNewBrand((v) => !v)}
                  flexShrink={0}
                />
              </HStack>
              {showNewBrand && (
                <HStack mt={2}>
                  <Input
                    size="sm"
                    placeholder="Nombre de la marca"
                    value={newBrand}
                    onChange={e => setNewBrand(e.target.value)}
                    onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addBrand(); } }}
                  />
                  <Button size="sm" colorScheme="brand" onClick={addBrand} flexShrink={0}>Agregar</Button>
                  <Button size="sm" variant="ghost" onClick={() => { setShowNewBrand(false); setNewBrand(''); }} flexShrink={0}>Cancelar</Button>
                </HStack>
              )}
            </FormControl>
            <FormControl mb={3}>
              <FormLabel>Imagen</FormLabel>
              <HStack>
                <Input value={form.image} onChange={e => setForm({ ...form, image: e.target.value })} placeholder="/uploads/imagen.jpg" />
                <input ref={imgRef} type="file" accept="image/*" hidden onChange={uploadImage} />
                <Button leftIcon={<FiUpload />} onClick={() => imgRef.current?.click()} isLoading={uploadingImg} loadingText="Subiendo" flexShrink={0}>
                  Subir imagen
                </Button>
              </HStack>
              {form.image && (
                <Box mt={3} borderWidth="1px" borderRadius="lg" overflow="hidden" w="fit-content">
                  <Image src={resolveUploadUrl(form.image)} alt="Vista previa" maxH="160px" />
                </Box>
              )}
            </FormControl>
            <HStack mb={2}>
              <FormControl flex="1"><FormLabel>Compra USD</FormLabel><NumberInput value={form.purchase_price} onChange={v => setForm({ ...form, purchase_price: v })}><NumberInputField /></NumberInput></FormControl>
              <FormControl flex="1"><FormLabel>IVA (%)</FormLabel><NumberInput value={form.vat_rate} onChange={v => setForm({ ...form, vat_rate: v })}><NumberInputField /></NumberInput></FormControl>
            </HStack>
            <HStack mb={2}>
              <FormControl flex="1"><FormLabel>Flete</FormLabel><NumberInput value={form.flete} onChange={v => setForm({ ...form, flete: v })}><NumberInputField /></NumberInput></FormControl>
              <FormControl flex="1"><FormLabel>Ganancia</FormLabel><NumberInput value={form.ganancia} onChange={v => setForm({ ...form, ganancia: v })}><NumberInputField /></NumberInput></FormControl>
            </HStack>
            <HStack mb={3}>
              <FormControl flex="1"><FormLabel>Gasto variable (%)</FormLabel><NumberInput value={form.gasto_variable} onChange={v => setForm({ ...form, gasto_variable: v })}><NumberInputField /></NumberInput></FormControl>
              <FormControl flex="1"><FormLabel>Ingreso Bruto</FormLabel><NumberInput value={form.ingreso_bruto} onChange={v => setForm({ ...form, ingreso_bruto: v })}><NumberInputField /></NumberInput></FormControl>
            </HStack>
            <Box mb={3} p={3} borderWidth="1px" borderRadius="md" bg="bg.subtle">
              <HStack justify="space-between" align="center" flexWrap="wrap" gap={2}>
                <Text fontWeight="semibold">Precio de venta calculado</Text>
                <HStack>
                  <Text fontSize="lg" fontWeight="bold">{computedPrice !== null ? formatPrice(computedPrice) : 'Completá compra USD + cotización dólar'}</Text>
                  {computedPrice !== null && <Button size="sm" colorScheme="green" onClick={() => setForm({ ...form, price: computedPrice })}>Aplicar al precio</Button>}
                </HStack>
              </HStack>
            </Box>
            <HStack justify="space-between">
              <FormControl display="flex" alignItems="center"><FormLabel mb={0}>Activo</FormLabel><Switch isChecked={form.is_active} onChange={e => setForm({ ...form, is_active: e.target.checked })} /></FormControl>
              <FormControl display="flex" alignItems="center"><FormLabel mb={0}>En promoción</FormLabel><Switch isChecked={!!form.is_promo} onChange={e => setForm({ ...form, is_promo: e.target.checked })} /></FormControl>
            </HStack>
          </ModalBody>
          <ModalFooter>
            <Button variant="ghost" mr={3} onClick={onClose}>Cancelar</Button>
            <Button colorScheme="brand" onClick={save}>Guardar</Button>
          </ModalFooter>
        </ModalContent>
      </Modal>

      {reporte && (
        <Modal isOpen onClose={() => setReporte(null)} size="lg">
          <ModalOverlay />
          <ModalContent>
            <ModalHeader>Informe de importación</ModalHeader>
            <ModalBody>
              <HStack spacing={6} mb={4}>
                <Badge colorScheme="green" p={2}>Creados: {reporte.creados}</Badge>
                <Badge colorScheme="blue" p={2}>Actualizados: {reporte.actualizados}</Badge>
                <Badge colorScheme="red" p={2}>Errores: {reporte.errores?.length || 0}</Badge>
              </HStack>
              {reporte.errores?.length > 0 && (
                <Box>
                  <Text fontWeight="bold" mb={2}>Detalle de errores</Text>
                  <Box maxH="300px" overflowY="auto" borderWidth="1px" borderRadius="md">
                    <List spacing={1}>
                      {reporte.errores.map((e, idx) => (
                        <ListItem key={idx} p={2} borderBottomWidth="1px">
                          <Text fontSize="sm"><strong>Fila {e.fila}:</strong> {e.motivo}</Text>
                        </ListItem>
                      ))}
                    </List>
                  </Box>
                </Box>
              )}
            </ModalBody>
            <ModalFooter>
              <Button onClick={() => setReporte(null)}>Cerrar</Button>
            </ModalFooter>
          </ModalContent>
        </Modal>
      )}
    </Box>
  );
}
