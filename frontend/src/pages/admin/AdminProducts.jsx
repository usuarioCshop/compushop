import { useEffect, useMemo, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Box, Heading, Button, Table, Thead, Tbody, Tr, Th, Td, IconButton, useToast, useDisclosure,
  Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, ModalFooter, FormControl, FormLabel,
  Checkbox, Input, Textarea, NumberInput, NumberInputField, Select, Switch, HStack, VStack, Spinner, Center, Badge,
  Text, List, ListItem, Image, SimpleGrid, Flex, useColorModeValue,
} from '@chakra-ui/react';
import { FiPlus, FiEdit, FiTrash2, FiUpload, FiDownload, FiSearch } from 'react-icons/fi';
import api from '../../api/client';
import { resolveUploadUrl } from '../../api/uploads';

const formatPrice = (n) => new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS', maximumFractionDigits: 0 }).format(n);

const empty = { name: '', description: '', price: 0, stock: 0, category_id: '', brand: '', image: '', barcode: '', is_active: true, is_promo: false, flete: 0, ganancia: 0, gasto_variable: 0, ingreso_bruto: 0, purchase_price: 0, vat_rate: 0 };

function StatCard({ label, value, note, tone = 'brand' }) {
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const labelColor = useColorModeValue('gray.600', 'gray.400');
  const toneMap = {
    brand: { bg: 'brand.50', color: 'brand.700', darkBg: 'whiteAlpha.100', darkColor: 'brand.200' },
    warn: { bg: 'orange.50', color: 'orange.700', darkBg: 'rgba(251,146,60,0.12)', darkColor: 'orange.200' },
    danger: { bg: 'red.50', color: 'red.700', darkBg: 'rgba(248,113,113,0.12)', darkColor: 'red.200' },
    ok: { bg: 'green.50', color: 'green.700', darkBg: 'rgba(74,222,128,0.12)', darkColor: 'green.200' },
  };
  const t = toneMap[tone] || toneMap.brand;
  return (
    <Box bg={bg} border="1px solid" borderColor={border} borderRadius="16px" p={5} boxShadow="0 8px 24px rgba(16,32,51,0.04)">
      <Flex justify="space-between" align="flex-start" gap={3}>
        <Text fontSize="sm" color={labelColor} fontWeight="600">{label}</Text>
        {note && <Badge bg={t.bg} color={t.color} _dark={{ bg: t.darkBg, color: t.darkColor }} borderRadius="full" px={2.5} py={1} fontSize="11px" textTransform="none">{note}</Badge>}
      </Flex>
      <Text mt={2} fontSize="30px" fontWeight="800" letterSpacing="-0.03em" lineHeight="1.1">{value}</Text>
    </Box>
  );
}

export default function AdminProducts() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(empty);
  const [editId, setEditId] = useState(null);
  const [showNewCategory, setShowNewCategory] = useState(false);
  const [newCategory, setNewCategory] = useState('');
  const [addingCategory, setAddingCategory] = useState(false);
  const [newBrand, setNewBrand] = useState('');
  const [showNewBrand, setShowNewBrand] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterCat, setFilterCat] = useState('');
  const [filterBrand, setFilterBrand] = useState('');
  const [filterNoImage, setFilterNoImage] = useState(false);
  const [filterNoStock, setFilterNoStock] = useState(false);
  const [searchParams, setSearchParams] = useSearchParams();
  const editHandledRef = useRef(false);
  const { isOpen, onOpen, onClose } = useDisclosure();
  const toast = useToast();
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const muted = useColorModeValue('gray.600', 'gray.400');
  const soft = useColorModeValue('gray.50', 'whiteAlpha.50');
  const fileRef = useRef(null);
  const imgRef = useRef(null);
  const [reporte, setReporte] = useState(null);
  const [importing, setImporting] = useState(false);
  const [uploadingImg, setUploadingImg] = useState(false);
  const [usdRate, setUsdRate] = useState(null);
  const [iibbPercent, setIibbPercent] = useState(0);

  const load = async () => {
    setLoading(true);
    try {
      const [p, c, s] = await Promise.all([api.get('/products?active=all'), api.get('/categories'), api.get('/settings')]);
      setProducts(p.data.products || []);
      setCategories(c.data.categories || []);
      setUsdRate(Number(s.data.settings?.usd_rate) || null);
      setIibbPercent(Number(s.data.settings?.iibb_percent) || 0);
    } finally { setLoading(false); }
  };
  useEffect(() => { load(); }, []);

  const brands = useMemo(() => {
    const set = new Set();
    products.forEach((p) => { const b = String(p.brand || '').trim(); if (b) set.add(b); });
    return [...set].sort((a, b) => a.localeCompare(b));
  }, [products]);

  const filtered = useMemo(() => {
    const q = searchTerm.trim().toLowerCase();
    return products.filter((p) => {
      const name = String(p.name || '').toLowerCase();
      const slug = String(p.slug || '').toLowerCase();
      const brand = String(p.brand || '').toLowerCase();
      const barcode = String(p.barcode || '').toLowerCase();
      const matchesSearch = !q || name.includes(q) || slug.includes(q) || brand.includes(q) || barcode.includes(q);
      const matchesCat = !filterCat || String(p.category_id) === String(filterCat);
      const matchesBrand = !filterBrand || String(p.brand || '').trim().toLowerCase() === filterBrand.trim().toLowerCase();
      const matchesNoImage = !filterNoImage || !p.image;
      const matchesNoStock = !filterNoStock || Number(p.stock) === 0;
      return matchesSearch && matchesCat && matchesBrand && matchesNoImage && matchesNoStock;
    });
  }, [products, searchTerm, filterCat, filterBrand, filterNoImage, filterNoStock]);

  const stats = useMemo(() => {
    const active = products.filter((p) => p.is_active).length;
    const critical = products.filter((p) => Number(p.stock) > 0 && Number(p.stock) <= 5).length;
    const noBarcode = products.filter((p) => !String(p.barcode || '').trim()).length;
    const totalValue = products.reduce((acc, p) => acc + (Number(p.price) || 0) * (Number(p.stock) || 0), 0);
    return { active, critical, noBarcode, totalValue };
  }, [products]);

  const openCreate = () => { setForm(empty); setEditId(null); setShowNewCategory(false); setNewCategory(''); setShowNewBrand(false); setNewBrand(''); onOpen(); };
  const openEdit = (p) => {
    setForm({ name: p.name, description: p.description || '', price: p.price, stock: p.stock, category_id: p.category_id || '', brand: p.brand || '', image: p.image || '', barcode: p.barcode || '', is_active: p.is_active, is_promo: !!p.is_promo, flete: p.flete || 0, ganancia: p.ganancia || 0, gasto_variable: p.gasto_variable || 0, ingreso_bruto: p.ingreso_bruto || 0, purchase_price: p.purchase_price || 0, vat_rate: p.vat_rate || 0 });
    setEditId(p.id);
    setShowNewCategory(false);
    setNewCategory('');
    setShowNewBrand(false);
    setNewBrand('');
    onOpen();
  };

  const save = async () => {
    try {
      if (!form.name.trim()) return toast({ title: 'Nombre requerido', status: 'warning' });
      const fd = new FormData();
      Object.entries({ ...form, barcode: String(form.barcode || '').trim() || '' }).forEach(([k, v]) => fd.append(k, v ?? ''));
      if (editId) await api.put(`/products/${editId}`, fd);
      else await api.post('/products', fd);
      toast({ title: editId ? 'Producto actualizado' : 'Producto creado', status: 'success' });
      onClose(); load();
    } catch (err) {
      toast({ title: 'Error', description: err.response?.data?.error, status: 'error' });
    }
  };

  const remove = async (id) => {
    if (!window.confirm('¿Eliminar producto?')) return;
    await api.delete(`/products/${id}`);
    toast({ title: 'Producto eliminado', status: 'info' }); load();
  };

  const addCategory = async () => {
    const name = newCategory.trim();
    if (!name) return toast({ title: 'Escribí el nombre de la categoría', status: 'warning' });
    const exists = categories.find((c) => c.name.toLowerCase() === name.toLowerCase());
    if (exists) {
      setForm((f) => ({ ...f, category_id: String(exists.id) }));
      setShowNewCategory(false);
      setNewCategory('');
      return toast({ title: `La categoría "${exists.name}" ya existe, se seleccionó`, status: 'info' });
    }
    setAddingCategory(true);
    try {
      const { data } = await api.post('/categories', { name });
      const created = data.category;
      setCategories((prev) => [...prev, created].sort((a, b) => a.name.localeCompare(b.name)));
      setForm((f) => ({ ...f, category_id: String(created.id) }));
      setShowNewCategory(false);
      setNewCategory('');
      toast({ title: `Categoría "${created.name}" creada`, status: 'success' });
    } catch (err) {
      toast({ title: 'Error al crear categoría', description: err.response?.data?.error, status: 'error' });
    } finally {
      setAddingCategory(false);
    }
  };

  const addBrand = () => {
    const name = newBrand.trim();
    if (!name) return toast({ title: 'Escribí el nombre de la marca', status: 'warning' });
    const exists = brands.find((b) => b.toLowerCase() === name.toLowerCase());
    const value = exists || name;
    setForm((f) => ({ ...f, brand: value }));
    setShowNewBrand(false);
    setNewBrand('');
    toast({ title: exists ? `Marca "${value}" seleccionada` : `Marca "${value}" agregada`, status: exists ? 'info' : 'success' });
  };

  const computedPrice = useMemo(() => {
    const purchase = Number(form.purchase_price);
    if (!purchase || !usdRate) return null;
    const rate = usdRate;
    const vat = Number(form.vat_rate) || 0;
    const iibb = iibbPercent;
    const gv = Number(form.gasto_variable) || 0;
    const base = purchase * rate * (1 + vat / 100) * (1 + iibb / 100) * (1 + gv / 100);
    return Math.round((base + (Number(form.flete) || 0) + (Number(form.ganancia) || 0)) * 100) / 100;
  }, [form.purchase_price, form.vat_rate, form.gasto_variable, form.flete, form.ganancia, usdRate, iibbPercent]);

  const uploadImage = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    const fd = new FormData();
    fd.append('image', file);
    setUploadingImg(true);
    try {
      const { data } = await api.post('/upload/image', fd);
      const url = data.url || data.path || '';
      if (!url) throw new Error('Sin URL');
      setForm((f) => ({ ...f, image: url }));
      toast({ title: 'Imagen cargada', status: 'success', duration: 2000 });
    } catch (err) {
      toast({ title: 'Error al subir imagen', description: err.response?.data?.error || err.message, status: 'error' });
    } finally {
      setUploadingImg(false);
    }
  };

  const onSelectFile = async (e) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    const fd = new FormData();
    fd.append('file', file);
    setImporting(true);
    try {
      const { data } = await api.post('/products/import', fd);
      setReporte(data.reporte);
      load();
    } catch (err) {
      toast({ title: 'Error al importar', description: err.response?.data?.error || err.message, status: 'error' });
    } finally {
      setImporting(false);
    }
  };

  const exportProducts = async () => {
    try {
      const response = await api.get('/products/export', { responseType: 'blob' });
      const blob = new Blob([response.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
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

  if (loading) return <Center py={16}><Spinner size="xl" color="brand.500" thickness="3px" /></Center>;

  return (
    <Box>
      <Flex justify="space-between" align={{ base: 'flex-start', md: 'center' }} gap={4} mb={6} wrap="wrap">
        <Box>
          <Heading size="lg" fontWeight="800" letterSpacing="-0.03em">Productos</Heading>
          <Text mt={1} color={muted} fontSize="sm">Catálogo, stock y precios en un solo lugar.</Text>
        </Box>
        <HStack spacing={3} wrap="wrap">
          <input ref={fileRef} type="file" accept=".xlsx,.xls,.csv" hidden onChange={onSelectFile} />
          <Button leftIcon={<FiDownload />} variant="outline" onClick={exportProducts} bg={bg}>Exportar</Button>
          <Button leftIcon={<FiUpload />} variant="outline" onClick={() => fileRef.current?.click()} isLoading={importing} bg={bg}>Importar</Button>
          <Button leftIcon={<FiPlus />} colorScheme="brand" onClick={openCreate}>Nuevo producto</Button>
        </HStack>
      </Flex>

      <SimpleGrid columns={{ base: 1, sm: 2, xl: 4 }} spacing={4} mb={5}>
        <StatCard label="Productos activos" value={stats.active} note="Catálogo" tone="ok" />
        <StatCard label="Stock crítico" value={stats.critical} note={stats.critical > 0 ? 'Reponer' : 'Al día'} tone={stats.critical > 0 ? 'danger' : 'ok'} />
        <StatCard label="Sin código de barras" value={stats.noBarcode} note={stats.noBarcode > 0 ? 'Completar' : 'Completo'} tone={stats.noBarcode > 0 ? 'warn' : 'ok'} />
        <StatCard label="Valor en stock" value={formatPrice(stats.totalValue)} note="Estimado" tone="brand" />
      </SimpleGrid>

      <Box bg={bg} border="1px solid" borderColor={border} borderRadius="16px" boxShadow="0 8px 24px rgba(16,32,51,0.04)" overflow="hidden">
        <Flex px={5} py={4} borderBottom="1px solid" borderColor={border} justify="space-between" gap={4} wrap="wrap" align="flex-end">
          <Box>
            <Heading size="sm" fontSize="16px">Listado de productos</Heading>
            <Text mt={1} fontSize="13px" color={muted}>Buscá por nombre, marca, slug o código de barras.</Text>
          </Box>
          <HStack spacing={3} wrap="wrap" align="flex-end">
            <HStack maxW="320px" w="full" bg={soft} border="1px solid" borderColor={border} borderRadius="10px" px={3}>
              <FiSearch color="gray" />
              <Input placeholder="Buscar o escanear código..." value={searchTerm} onChange={(e) => setSearchTerm(e.target.value)} border="0" _focusVisible={{ boxShadow: 'none' }} px={0} />
            </HStack>
            <Select maxW="220px" placeholder="Todas las categorías" value={filterCat} onChange={(e) => setFilterCat(e.target.value)} bg={soft}>
              {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </Select>
            <Select maxW="200px" placeholder="Todas las marcas" value={filterBrand} onChange={(e) => setFilterBrand(e.target.value)} bg={soft}>
              {brands.map((b) => <option key={b} value={b}>{b}</option>)}
            </Select>
            <Checkbox isChecked={filterNoImage} onChange={(e) => setFilterNoImage(e.target.checked)}>Sin imagen</Checkbox>
            <Checkbox isChecked={filterNoStock} onChange={(e) => setFilterNoStock(e.target.checked)}>Sin stock</Checkbox>
          </HStack>
        </Flex>
        <Flex px={5} py={2} borderBottom="1px solid" borderColor={border} bg={soft}>
          <Text fontSize="sm" color={muted}>Mostrando <strong>{filtered.length}</strong> de {products.length}</Text>
        </Flex>
        <Box overflowX="auto">
          <Table size="sm">
            <Thead bg={soft}>
              <Tr>
                <Th>Producto</Th>
                <Th>Código</Th>
                <Th>Categoría</Th>
                <Th isNumeric>Precio</Th>
                <Th isNumeric>Stock</Th>
                <Th>Estado</Th>
                <Th textAlign="right">Acción</Th>
              </Tr>
            </Thead>
            <Tbody>
              {filtered.map((p) => (
                <Tr key={p.id} _hover={{ bg: soft }}>
                  <Td>
                    <Text fontWeight="600" color="brand.700" _dark={{ color: 'brand.200' }}>{p.name}</Text>
                    <Text fontSize="xs" color={muted}>{p.brand || 'Sin marca'}{p.is_promo ? ' · Promo' : ''}</Text>
                  </Td>
                  <Td>{p.barcode ? <Badge variant="outline" borderRadius="md" fontFamily="mono" fontSize="11px">{p.barcode}</Badge> : <Text color={muted}>—</Text>}</Td>
                  <Td color={muted}>{p.category_name || '—'}</Td>
                  <Td isNumeric fontWeight="600">{formatPrice(p.price)}</Td>
                  <Td isNumeric>
                    <Text fontWeight="700" color={Number(p.stock) === 0 ? 'red.500' : Number(p.stock) <= 5 ? 'orange.500' : 'inherit'}>
                      {p.stock}
                    </Text>
                  </Td>
                  <Td>
                    <HStack spacing={2}>
                      <Badge colorScheme={p.is_active ? 'green' : 'gray'} borderRadius="full">{p.is_active ? 'Activo' : 'Inactivo'}</Badge>
                      {p.is_promo && <Badge colorScheme="purple" borderRadius="full">Promo</Badge>}
                    </HStack>
                  </Td>
                  <Td>
                    <HStack justify="flex-end">
                      <IconButton size="sm" icon={<FiEdit />} onClick={() => openEdit(p)} aria-label="Editar" variant="ghost" />
                      <IconButton size="sm" icon={<FiTrash2 />} colorScheme="red" variant="ghost" onClick={() => remove(p.id)} aria-label="Eliminar" />
                    </HStack>
                  </Td>
                </Tr>
              ))}
              {filtered.length === 0 && (
                <Tr><Td colSpan={7}><Text color={muted} textAlign="center" py={10}>No hay productos para mostrar.</Text></Td></Tr>
              )}
            </Tbody>
          </Table>
        </Box>
      </Box>

      <Modal isOpen={isOpen} onClose={onClose} size="xl">
        <ModalOverlay />
        <ModalContent>
          <ModalHeader>{editId ? 'Editar producto' : 'Nuevo producto'}</ModalHeader>
          <ModalBody>
            <FormControl mb={3} isRequired><FormLabel>Nombre</FormLabel><Input value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></FormControl>
            <FormControl mb={3}>
              <FormLabel>Código de barras</FormLabel>
              <Input value={form.barcode} onChange={e => setForm({ ...form, barcode: e.target.value })} placeholder="Escanear o escribir el código" autoComplete="off" />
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
                <IconButton icon={<FiPlus />} aria-label="Agregar categoría" title="Agregar categoría" onClick={() => setShowNewCategory((v) => !v)} flexShrink={0} />
              </HStack>
              {showNewCategory && (
                <HStack mt={2}>
                  <Input size="sm" placeholder="Nombre de la categoría" value={newCategory} onChange={e => setNewCategory(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addCategory(); } }} />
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
                <IconButton icon={<FiPlus />} aria-label="Agregar marca" title="Agregar marca" onClick={() => setShowNewBrand((v) => !v)} flexShrink={0} />
              </HStack>
              {showNewBrand && (
                <HStack mt={2}>
                  <Input size="sm" placeholder="Nombre de la marca" value={newBrand} onChange={e => setNewBrand(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); addBrand(); } }} />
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
                <Button leftIcon={<FiUpload />} onClick={() => imgRef.current?.click()} isLoading={uploadingImg} loadingText="Subiendo" flexShrink={0}>Subir imagen</Button>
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
