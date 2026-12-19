import { useEffect, useMemo, useRef, useState } from 'react';
import {
  Box, Heading, Button, Table, Thead, Tbody, Tr, Th, Td, IconButton, useToast, useDisclosure,
  Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, ModalFooter, FormControl, FormLabel,
  Input, Textarea, NumberInput, NumberInputField, Switch, HStack, VStack, Spinner, Center, Image,
  SimpleGrid, Flex, Text, Badge, useColorModeValue,
} from '@chakra-ui/react';
import { FiPlus, FiEdit, FiTrash2, FiUpload } from 'react-icons/fi';
import api from '../../api/client';
import { resolveUploadUrl } from '../../api/uploads';

const formatPrice = (n) => new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS', maximumFractionDigits: 0 }).format(n);
const empty = { name: '', description: '', price: 0, duration: '', image: '', is_active: true };

function StatCard({ label, value, note, tone = 'brand' }) {
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const labelColor = useColorModeValue('gray.600', 'gray.400');
  const toneMap = {
    brand: { bg: 'brand.50', color: 'brand.700', darkBg: 'whiteAlpha.100', darkColor: 'brand.200' },
    ok: { bg: 'green.50', color: 'green.700', darkBg: 'rgba(74,222,128,0.12)', darkColor: 'green.200' },
    warn: { bg: 'orange.50', color: 'orange.700', darkBg: 'rgba(251,146,60,0.12)', darkColor: 'orange.200' },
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

export default function AdminServices() {
  const [list, setList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState(empty);
  const [editId, setEditId] = useState(null);
  const { isOpen, onOpen, onClose } = useDisclosure();
  const toast = useToast();
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const muted = useColorModeValue('gray.600', 'gray.400');
  const soft = useColorModeValue('gray.50', 'whiteAlpha.50');
  const imgRef = useRef(null);
  const [uploadingImg, setUploadingImg] = useState(false);

  const load = () => {
    setLoading(true);
    api.get('/services?active=all').then(r => setList(r.data.services || [])).finally(() => setLoading(false));
  };
  useEffect(() => { load(); }, []);

  const stats = useMemo(() => ({
    active: list.filter((s) => s.is_active).length,
    total: list.length,
    withPrice: list.filter((s) => Number(s.price) > 0).length,
  }), [list]);

  const openCreate = () => { setForm(empty); setEditId(null); onOpen(); };
  const openEdit = (s) => { setForm({ name: s.name, description: s.description || '', price: s.price, duration: s.duration || '', image: s.image || '', is_active: s.is_active }); setEditId(s.id); onOpen(); };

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

  const save = async () => {
    try {
      if (!form.name.trim()) return toast({ title: 'Nombre requerido', status: 'warning' });
      if (editId) await api.put(`/services/${editId}`, form);
      else await api.post('/services', form);
      toast({ title: editId ? 'Actualizado' : 'Creado', status: 'success' });
      onClose(); load();
    } catch (err) { toast({ title: 'Error', description: err.response?.data?.error, status: 'error' }); }
  };

  const remove = async (id) => {
    if (!window.confirm('¿Eliminar servicio?')) return;
    await api.delete(`/services/${id}`);
    toast({ title: 'Eliminado', status: 'info' }); load();
  };

  if (loading) return <Center py={16}><Spinner size="xl" color="brand.500" thickness="3px" /></Center>;

  return (
    <Box>
      <Flex justify="space-between" align={{ base: 'flex-start', md: 'center' }} gap={4} mb={6} wrap="wrap">
        <Box>
          <Heading size="lg" fontWeight="800" letterSpacing="-0.03em">Servicios</Heading>
          <Text mt={1} color={muted} fontSize="sm">Lo que ofrecés, con precio y estado visible.</Text>
        </Box>
        <Button leftIcon={<FiPlus />} colorScheme="brand" onClick={openCreate}>Nuevo servicio</Button>
      </Flex>

      <SimpleGrid columns={{ base: 1, sm: 3 }} spacing={4} mb={5}>
        <StatCard label="Servicios activos" value={stats.active} note="Publicados" tone="ok" />
        <StatCard label="Total cargados" value={stats.total} note="Catálogo" tone="brand" />
        <StatCard label="Con precio definido" value={stats.withPrice} note={stats.withPrice === stats.total ? 'Completo' : 'Revisar'} tone={stats.withPrice === stats.total ? 'ok' : 'warn'} />
      </SimpleGrid>

      <Box bg={bg} border="1px solid" borderColor={border} borderRadius="16px" boxShadow="0 8px 24px rgba(16,32,51,0.04)" overflow="hidden">
        <Flex px={5} py={4} borderBottom="1px solid" borderColor={border} justify="space-between" gap={4} wrap="wrap">
          <Box>
            <Heading size="sm" fontSize="16px">Listado de servicios</Heading>
            <Text mt={1} fontSize="13px" color={muted}>Editá nombre, precio, duración y estado.</Text>
          </Box>
        </Flex>
        <Box overflowX="auto">
          <Table size="sm">
            <Thead bg={soft}><Tr><Th>Nombre</Th><Th>Duración</Th><Th isNumeric>Precio</Th><Th>Estado</Th><Th textAlign="right">Acción</Th></Tr></Thead>
            <Tbody>
              {list.map(s => (
                <Tr key={s.id} _hover={{ bg: soft }}>
                  <Td>
                    <Text fontWeight="600" color="brand.700" _dark={{ color: 'brand.200' }}>{s.name}</Text>
                    <Text fontSize="xs" color={muted} noOfLines={1} maxW="420px">{s.description || 'Sin descripción'}</Text>
                  </Td>
                  <Td color={muted}>{s.duration || '—'}</Td>
                  <Td isNumeric fontWeight="600">{formatPrice(s.price)}</Td>
                  <Td><Badge colorScheme={s.is_active ? 'green' : 'gray'} borderRadius="full">{s.is_active ? 'Activo' : 'Inactivo'}</Badge></Td>
                  <Td>
                    <HStack justify="flex-end">
                      <IconButton size="sm" icon={<FiEdit />} onClick={() => openEdit(s)} aria-label="Editar" variant="ghost" />
                      <IconButton size="sm" icon={<FiTrash2 />} colorScheme="red" variant="ghost" onClick={() => remove(s.id)} aria-label="Eliminar" />
                    </HStack>
                  </Td>
                </Tr>
              ))}
              {list.length === 0 && <Tr><Td colSpan={5}><Text color={muted} textAlign="center" py={10}>No hay servicios cargados.</Text></Td></Tr>}
            </Tbody>
          </Table>
        </Box>
      </Box>

      <Modal isOpen={isOpen} onClose={onClose}>
        <ModalOverlay /><ModalContent>
          <ModalHeader>{editId ? 'Editar servicio' : 'Nuevo servicio'}</ModalHeader>
          <ModalBody>
            <FormControl mb={3} isRequired><FormLabel>Nombre</FormLabel><Input value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} /></FormControl>
            <FormControl mb={3}><FormLabel>Descripción</FormLabel><Textarea value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></FormControl>
            <HStack mb={3}>
              <FormControl><FormLabel>Precio</FormLabel><NumberInput value={form.price} onChange={v => setForm({ ...form, price: v })}><NumberInputField /></NumberInput></FormControl>
              <FormControl><FormLabel>Duración</FormLabel><Input value={form.duration} onChange={e => setForm({ ...form, duration: e.target.value })} placeholder="Ej: 1-2 horas" /></FormControl>
            </HStack>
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
            <FormControl display="flex" alignItems="center"><FormLabel mb={0}>Activo</FormLabel><Switch isChecked={form.is_active} onChange={e => setForm({ ...form, is_active: e.target.checked })} /></FormControl>
          </ModalBody>
          <ModalFooter>
            <Button variant="ghost" mr={3} onClick={onClose}>Cancelar</Button>
            <Button colorScheme="brand" onClick={save}>Guardar</Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </Box>
  );
}
