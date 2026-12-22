import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box, Flex, Heading, Text, SimpleGrid, Table, Thead, Tbody, Tr, Th, Td,
  Spinner, Center, Badge, HStack, VStack, Input, Button, useToast, FormControl, FormLabel,
  Icon, useColorModeValue,
} from '@chakra-ui/react';
import { FiDownload, FiArrowRight, FiDollarSign, FiPackage, FiShoppingBag, FiUsers, FiMail, FiAlertCircle } from 'react-icons/fi';
import api from '../../api/client';

const formatPrice = (n) =>
  new Intl.NumberFormat('es-AR', { style: 'currency', currency: 'ARS', maximumFractionDigits: 0 }).format(n || 0);

function StatCard({ label, value, note, tone = 'brand', onClick }) {
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const labelColor = useColorModeValue('gray.600', 'gray.400');
  const noteColor = useColorModeValue('gray.500', 'gray.400');
  const toneMap = {
    brand: { bg: 'brand.50', color: 'brand.700', darkBg: 'whiteAlpha.100', darkColor: 'brand.200' },
    warn: { bg: 'orange.50', color: 'orange.700', darkBg: 'rgba(251,146,60,0.12)', darkColor: 'orange.200' },
    danger: { bg: 'red.50', color: 'red.700', darkBg: 'rgba(248,113,113,0.12)', darkColor: 'red.200' },
    ok: { bg: 'green.50', color: 'green.700', darkBg: 'rgba(74,222,128,0.12)', darkColor: 'green.200' },
  };
  const t = toneMap[tone] || toneMap.brand;
  return (
    <Box
      bg={bg} border="1px solid" borderColor={border} borderRadius="16px" p={5}
      boxShadow="0 8px 24px rgba(16,32,51,0.04)" cursor={onClick ? 'pointer' : 'default'}
      onClick={onClick}
      _hover={onClick ? { transform: 'translateY(-1px)', borderColor: 'brand.300' } : undefined}
      transition="all 0.15s"
      role={onClick ? 'button' : undefined}
      tabIndex={onClick ? 0 : undefined}
      onKeyDown={(e) => { if (onClick && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); onClick(); } }}
    >
      <Flex justify="space-between" align="flex-start" gap={3}>
        <Text fontSize="sm" color={labelColor} fontWeight="600">{label}</Text>
        {note && <Badge bg={t.bg} color={t.color} _dark={{ bg: t.darkBg, color: t.darkColor }} borderRadius="full" px={2.5} py={1} fontSize="11px" textTransform="none">{note}</Badge>}
      </Flex>
      <Text mt={2} fontSize="30px" fontWeight="800" letterSpacing="-0.03em" lineHeight="1.1">{value}</Text>
    </Box>
  );
}

function Panel({ title, subtitle, action, children, noBodyPad }) {
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const muted = useColorModeValue('gray.600', 'gray.400');
  return (
    <Box bg={bg} border="1px solid" borderColor={border} borderRadius="16px" boxShadow="0 8px 24px rgba(16,32,51,0.04)" overflow="hidden">
      <Flex px={5} py={4} borderBottom="1px solid" borderColor={border} justify="space-between" align="flex-start" gap={4} wrap="wrap">
        <Box>
          <Heading size="sm" fontSize="16px">{title}</Heading>
          {subtitle && <Text mt={1} fontSize="13px" color={muted}>{subtitle}</Text>}
        </Box>
        {action}
      </Flex>
      <Box p={noBodyPad ? 0 : 5}>{children}</Box>
    </Box>
  );
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [settings, setSettings] = useState({});
  const [usdRate, setUsdRate] = useState('');
  const [iibbPercent, setIibbPercent] = useState('');
  const [saving, setSaving] = useState(false);
  const [updating, setUpdating] = useState(false);
  const [backingUp, setBackingUp] = useState(false);
  const toast = useToast();
  const navigate = useNavigate();
  const muted = useColorModeValue('gray.600', 'gray.400');
  const hoverRow = useColorModeValue('blackAlpha.50', 'whiteAlpha.50');

  useEffect(() => {
    api.get('/dashboard/stats').then(r => {
      setData(r.data);
      const s = r.data.settings || {};
      setSettings(s);
      setUsdRate(s.usd_rate || '');
      setIibbPercent(s.iibb_percent || '');
    }).catch(console.error);
  }, []);

  const saveUsd = async () => {
    try {
      setSaving(true);
      const res = await api.put('/settings', { usd_rate: usdRate, iibb_percent: iibbPercent });
      setSettings(res.data.settings || {});
      toast({ title: 'Configuración actualizada', status: 'success' });
    } catch (err) {
      toast({ title: 'Error', description: err.response?.data?.error, status: 'error' });
    } finally {
      setSaving(false);
    }
  };

  const updatePrices = async () => {
    try {
      setUpdating(true);
      const res = await api.post('/products/update-prices');
      toast({ title: 'Precios actualizados', description: `${res.data.actualizados} productos`, status: 'success' });
    } catch (err) {
      toast({ title: 'Error', description: err.response?.data?.error, status: 'error' });
    } finally {
      setUpdating(false);
    }
  };

  const downloadBackup = async () => {
    try {
      setBackingUp(true);
      const response = await api.get('/dashboard/backup', { responseType: 'blob' });
      const blob = new Blob([response.data], { type: 'application/sql' });
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `compushop-backup-${new Date().toISOString().slice(0, 19).replace(/[T:]/g, '-')}.sql`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
      toast({ title: 'Backup generado', status: 'success', duration: 3000 });
    } catch (err) {
      let msg = err.message || 'Error al generar backup';
      const data = err.response?.data;
      if (data instanceof Blob) {
        try { const parsed = JSON.parse(await data.text()); msg = parsed.error || msg; } catch (_) {}
      } else if (data?.error) {
        msg = data.error;
      }
      toast({ title: 'Error al generar backup', description: msg, status: 'error' });
    } finally {
      setBackingUp(false);
    }
  };

  if (!data) return <Center py={20}><Spinner size="xl" color="brand.500" thickness="3px" /></Center>;

  const s = data.stats || {};
  return (
    <Box>
      <Flex justify="space-between" align={{ base: 'flex-start', md: 'center' }} gap={4} mb={6} wrap="wrap">
        <Box>
          <Heading size="lg" fontWeight="800" letterSpacing="-0.03em">Resumen</Heading>
          <Text mt={1} color={muted} fontSize="sm">Lo importante de hoy, en un vistazo.</Text>
        </Box>
        <HStack spacing={3} wrap="wrap">
          <Button leftIcon={<FiDownload />} variant="outline" onClick={downloadBackup} isLoading={backingUp} loadingText="Generando backup" bg={useColorModeValue('white', 'whiteAlpha.100')}>
            Backup BD
          </Button>
          <Button colorScheme="brand" rightIcon={<FiArrowRight />} onClick={() => navigate('/admin/pedidos')}>
            Ver pedidos
          </Button>
        </HStack>
      </Flex>

      <SimpleGrid columns={{ base: 1, sm: 2, xl: 4 }} spacing={4} mb={5}>
        <StatCard label="Pedidos pendientes" value={s.pendingOrders ?? 0} note={s.pendingOrders > 0 ? 'Requieren acción' : 'Al día'} tone={s.pendingOrders > 0 ? 'warn' : 'ok'} onClick={() => navigate('/admin/pedidos?status=pendiente,confirmado,preparando')} />
        <StatCard label="Ingresos" value={formatPrice(s.revenue)} note="Acumulado" tone="ok" onClick={() => navigate('/admin/pedidos')} />
        <StatCard label="Mensajes sin leer" value={s.unreadMessages ?? 0} note={s.unreadMessages > 0 ? 'Responder' : 'Al día'} tone={s.unreadMessages > 0 ? 'danger' : 'ok'} onClick={() => navigate('/admin/mensajes')} />
        <StatCard label="Productos" value={s.productsCount ?? 0} note="En catálogo" tone="brand" onClick={() => navigate('/admin/productos')} />
      </SimpleGrid>

      <SimpleGrid columns={{ base: 1, xl: 3 }} spacing={5} mb={5} alignItems="start">
        <Box gridColumn={{ xl: 'span 2' }}>
          <Panel
            title="Pedidos recientes"
            subtitle="Últimos movimientos de la tienda."
            action={<Button size="sm" variant="ghost" rightIcon={<FiArrowRight />} onClick={() => navigate('/admin/pedidos')}>Ver todos</Button>}
            noBodyPad
          >
            <Box overflowX="auto">
              <Table size="sm">
                <Thead bg={useColorModeValue('gray.50', 'whiteAlpha.50')}>
                  <Tr><Th>Nº</Th><Th>Cliente</Th><Th>Total</Th><Th>Estado</Th><Th>Fecha</Th></Tr>
                </Thead>
                <Tbody>
                  {(data.recentOrders || []).map(o => (
                    <Tr key={o.id} cursor="pointer" _hover={{ bg: hoverRow }} onClick={() => navigate('/admin/pedidos')}>
                      <Td fontWeight="600" color="brand.600" _dark={{ color: 'brand.300' }}>{o.order_number}</Td>
                      <Td>{o.customer_name}</Td>
                      <Td fontWeight="600">{formatPrice(o.total)}</Td>
                      <Td><Badge variant="subtle" colorScheme={o.status === 'pendiente' ? 'orange' : o.status === 'cancelado' ? 'red' : 'green'} borderRadius="full">{o.status}</Badge></Td>
                      <Td color={muted}>{new Date(o.created_at).toLocaleDateString('es-AR')}</Td>
                    </Tr>
                  ))}
                  {(!data.recentOrders || data.recentOrders.length === 0) && (
                    <Tr><Td colSpan={5}><Text color={muted} textAlign="center" py={8}>Sin pedidos aún</Text></Td></Tr>
                  )}
                </Tbody>
              </Table>
            </Box>
          </Panel>
        </Box>

        <Panel title="Cotización y márgenes" subtitle="Ajustes que impactan precios.">
          <VStack align="stretch" spacing={4}>
            <FormControl>
              <FormLabel fontSize="sm">Valor 1 USD (ARS)</FormLabel>
              <Input value={usdRate} onChange={(e) => setUsdRate(e.target.value)} placeholder="Ej: 1200" bg={useColorModeValue('gray.50', 'whiteAlpha.50')} />
            </FormControl>
            <FormControl>
              <FormLabel fontSize="sm">IIBB (%)</FormLabel>
              <Input value={iibbPercent} onChange={(e) => setIibbPercent(e.target.value)} placeholder="Ej: 3" bg={useColorModeValue('gray.50', 'whiteAlpha.50')} />
            </FormControl>
            <HStack spacing={3} wrap="wrap">
              <Button colorScheme="brand" onClick={saveUsd} isLoading={saving}>Guardar</Button>
              <Button variant="outline" colorScheme="green" onClick={updatePrices} isLoading={updating}>Actualizar precios USD</Button>
            </HStack>
            <Text fontSize="xs" color={muted}>Fórmula: (Compra USD × Dólar × (1+IVA) × (1+IIBB) × (1+Gasto Variable)) + Flete + Ganancia</Text>
          </VStack>
        </Panel>
      </SimpleGrid>

      <SimpleGrid columns={{ base: 1, xl: 2 }} spacing={5}>
        <Panel title="Accesos rápidos" subtitle="Entradas directas a las secciones más usadas.">
          <SimpleGrid columns={{ base: 1, sm: 2 }} spacing={3}>
            {[
              { label: 'Productos', sub: `${s.productsCount ?? 0} en catálogo`, icon: FiPackage, to: '/admin/productos' },
              { label: 'Pedidos', sub: `${s.ordersCount ?? 0} en total`, icon: FiShoppingBag, to: '/admin/pedidos' },
              { label: 'Caja', sub: 'Sesiones y movimientos', icon: FiDollarSign, to: '/admin/caja' },
              { label: 'Usuarios', sub: `${s.usersCount ?? 0} registrados`, icon: FiUsers, to: '/admin/usuarios' },
            ].map((q) => (
              <Button key={q.label} variant="outline" justifyContent="flex-start" h="auto" py={4} px={4} onClick={() => navigate(q.to)} bg={useColorModeValue('gray.50', 'whiteAlpha.50')}>
                <HStack spacing={3} align="flex-start">
                  <Flex w="36px" h="36px" borderRadius="10px" align="center" justify="center" bg={useColorModeValue('brand.50', 'whiteAlpha.100')} color={useColorModeValue('brand.600', 'brand.200')}>
                    <Icon as={q.icon} />
                  </Flex>
                  <Box textAlign="left">
                    <Text fontWeight="700" fontSize="sm">{q.label}</Text>
                    <Text fontSize="xs" color={muted} fontWeight="normal">{q.sub}</Text>
                  </Box>
                </HStack>
              </Button>
            ))}
          </SimpleGrid>
        </Panel>

        <Panel title="Stock bajo" subtitle="Productos que necesitan reposición." noBodyPad>
          {data.lowStock?.length > 0 ? (
            <Box overflowX="auto">
              <Table size="sm">
                <Thead bg={useColorModeValue('gray.50', 'whiteAlpha.50')}>
                  <Tr><Th>Producto</Th><Th>Stock</Th><Th>Precio</Th></Tr>
                </Thead>
                <Tbody>
                  {data.lowStock.map(p => (
                    <Tr key={p.id} cursor="pointer" _hover={{ bg: hoverRow }} onClick={() => navigate(`/admin/productos?edit=${p.id}`)}>
                      <Td fontWeight="500">{p.name}</Td>
                      <Td><Badge colorScheme={p.stock === 0 ? 'red' : 'orange'} borderRadius="full">{p.stock}</Badge></Td>
                      <Td fontWeight="600">{formatPrice(p.price)}</Td>
                    </Tr>
                  ))}
                </Tbody>
              </Table>
            </Box>
          ) : (
            <VStack py={10} spacing={2} color={muted}>
              <Icon as={FiAlertCircle} boxSize={6} />
              <Text fontSize="sm">No hay productos con stock bajo.</Text>
            </VStack>
          )}
        </Panel>
      </SimpleGrid>
    </Box>
  );
}
