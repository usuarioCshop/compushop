import { useEffect, useMemo, useState } from 'react';
import {
  Box, Heading, Button, Table, Thead, Tbody, Tr, Th, Td, Badge, Spinner, Center, Text, IconButton, useToast, HStack,
  Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, ModalFooter, FormControl, FormLabel, Input, Select, VStack, useDisclosure,
  SimpleGrid, Flex, useColorModeValue,
} from '@chakra-ui/react';
import { FiTrash2, FiPlus } from 'react-icons/fi';
import api from '../../api/client';
import { useAuth } from '../../context/AuthContext';

const emptyUser = { name: '', email: '', password: '', role: 'customer', dni: '', phone: '', address: '' };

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

export default function AdminUsers() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState(emptyUser);
  const toast = useToast();
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const muted = useColorModeValue('gray.600', 'gray.400');
  const soft = useColorModeValue('gray.50', 'whiteAlpha.50');
  const { user } = useAuth();
  const isSuperAdmin = user?.role === 'superadmin';
  const { isOpen, onOpen, onClose } = useDisclosure();

  const load = () => {
    setLoading(true);
    api.get('/users').then(r => setUsers(r.data.users || [])).finally(() => setLoading(false));
  };
  useEffect(() => { load(); }, []);

  const stats = useMemo(() => ({
    total: users.length,
    admins: users.filter((u) => ['admin', 'superadmin'].includes(u.role)).length,
    tech: users.filter((u) => u.role === 'tecnico').length,
  }), [users]);

  const createUser = async () => {
    if (!form.name.trim() || !form.email.trim() || !form.password) {
      toast({ title: 'Completá nombre, email y contraseña', status: 'warning' });
      return;
    }
    setSaving(true);
    try {
      await api.post('/users', { ...form, name: form.name.trim(), email: form.email.trim() });
      toast({ title: 'Usuario creado', status: 'success' });
      setForm(emptyUser);
      onClose();
      load();
    } catch (err) {
      toast({ title: 'No se pudo crear', description: err.response?.data?.error || err.message, status: 'error' });
    } finally {
      setSaving(false);
    }
  };

  const remove = async (id) => {
    if (!confirm('¿Eliminar usuario?')) return;
    try {
      await api.delete(`/users/${id}`);
      toast({ title: 'Eliminado', status: 'info' });
      load();
    } catch (err) {
      toast({ title: 'Error', description: err.response?.data?.error, status: 'error' });
    }
  };

  const canRemove = (u) => {
    if (isSuperAdmin) return u.role !== 'superadmin' || u.id !== user?.id;
    return u.role !== 'admin' && u.role !== 'superadmin';
  };

  if (loading) return <Center py={16}><Spinner size="xl" color="brand.500" thickness="3px" /></Center>;

  return (
    <Box>
      <Flex justify="space-between" align={{ base: 'flex-start', md: 'center' }} gap={4} mb={6} wrap="wrap">
        <Box>
          <Heading size="lg" fontWeight="800" letterSpacing="-0.03em">Usuarios</Heading>
          <Text mt={1} color={muted} fontSize="sm">Cuentas registradas y roles de acceso.</Text>
        </Box>
        {isSuperAdmin && (
          <Button leftIcon={<FiPlus />} colorScheme="brand" onClick={onOpen}>Crear usuario</Button>
        )}
      </Flex>

      <SimpleGrid columns={{ base: 1, sm: 3 }} spacing={4} mb={5}>
        <StatCard label="Usuarios totales" value={stats.total} note="Base" tone="brand" />
        <StatCard label="Administradores" value={stats.admins} note="Acceso admin" tone="warn" />
        <StatCard label="Técnicos" value={stats.tech} note="Servicio técnico" tone="ok" />
      </SimpleGrid>

      <Box bg={bg} border="1px solid" borderColor={border} borderRadius="16px" boxShadow="0 8px 24px rgba(16,32,51,0.04)" overflow="hidden">
        <Flex px={5} py={4} borderBottom="1px solid" borderColor={border} justify="space-between" gap={4} wrap="wrap">
          <Box>
            <Heading size="sm" fontSize="16px">Listado de usuarios</Heading>
            <Text mt={1} fontSize="13px" color={muted}>Nombre, contacto y rol.</Text>
          </Box>
        </Flex>
        <Box overflowX="auto">
          <Table size="sm">
            <Thead bg={soft}><Tr><Th>Nombre</Th><Th>Email</Th><Th>DNI</Th><Th>Rol</Th><Th textAlign="right">Acción</Th></Tr></Thead>
            <Tbody>
              {users.map(u => (
                <Tr key={u.id} _hover={{ bg: soft }}>
                  <Td fontWeight="600">{u.name}</Td>
                  <Td color={muted}>{u.email}</Td>
                  <Td>{u.dni || '—'}</Td>
                  <Td>
                    <Badge
                      colorScheme={u.role === 'superadmin' ? 'purple' : u.role === 'admin' ? 'blue' : u.role === 'tecnico' ? 'teal' : 'gray'}
                      variant="subtle" borderRadius="full"
                    >
                      {u.role === 'tecnico' ? 'Técnico' : u.role}
                    </Badge>
                  </Td>
                  <Td textAlign="right">
                    {canRemove(u) && (
                      <IconButton size="sm" icon={<FiTrash2 />} colorScheme="red" variant="ghost" onClick={() => remove(u.id)} aria-label="Eliminar" />
                    )}
                  </Td>
                </Tr>
              ))}
              {users.length === 0 && (
                <Tr><Td colSpan={5}><Text color={muted} py={10} textAlign="center">No hay usuarios.</Text></Td></Tr>
              )}
            </Tbody>
          </Table>
        </Box>
      </Box>

      <Modal isOpen={isOpen} onClose={onClose} size="lg">
        <ModalOverlay />
        <ModalContent>
          <ModalHeader>Crear usuario</ModalHeader>
          <ModalBody>
            <VStack spacing={3} align="stretch">
              <FormControl isRequired><FormLabel>Nombre</FormLabel>
                <Input value={form.name} onChange={e => setForm({ ...form, name: e.target.value })} autoComplete="name" />
              </FormControl>
              <FormControl isRequired><FormLabel>Email</FormLabel>
                <Input type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} autoComplete="email" />
              </FormControl>
              <FormControl isRequired><FormLabel>Contraseña</FormLabel>
                <Input type="password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} autoComplete="new-password" />
              </FormControl>
              <FormControl><FormLabel>Rol</FormLabel>
                <Select value={form.role} onChange={e => setForm({ ...form, role: e.target.value })}>
                  <option value="customer">Cliente</option>
                  <option value="tecnico">Técnico</option>
                  <option value="admin">Admin</option>
                  <option value="superadmin">Superadmin</option>
                </Select>
              </FormControl>
              <FormControl><FormLabel>DNI / CUIT</FormLabel>
                <Input value={form.dni} onChange={e => setForm({ ...form, dni: e.target.value })} />
              </FormControl>
              <FormControl><FormLabel>Teléfono</FormLabel>
                <Input value={form.phone} onChange={e => setForm({ ...form, phone: e.target.value })} />
              </FormControl>
              <FormControl><FormLabel>Dirección</FormLabel>
                <Input value={form.address} onChange={e => setForm({ ...form, address: e.target.value })} />
              </FormControl>
            </VStack>
          </ModalBody>
          <ModalFooter>
            <Button variant="ghost" mr={3} onClick={onClose}>Cancelar</Button>
            <Button colorScheme="brand" onClick={createUser} isLoading={saving}>Crear</Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </Box>
  );
}
