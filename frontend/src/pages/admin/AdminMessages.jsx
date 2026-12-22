import { useEffect, useMemo, useState } from 'react';
import {
  Box, Heading, VStack, Text, Badge, Button, Spinner, Center, HStack, Flex, useToast, useColorModeValue, SimpleGrid,
} from '@chakra-ui/react';
import { FiMail } from 'react-icons/fi';
import api from '../../api/client';
import EmptyState from '../../components/EmptyState';

function StatCard({ label, value, note, tone = 'brand' }) {
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const labelColor = useColorModeValue('gray.600', 'gray.400');
  const toneMap = {
    brand: { bg: 'brand.50', color: 'brand.700', darkBg: 'whiteAlpha.100', darkColor: 'brand.200' },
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

export default function AdminMessages() {
  const [messages, setMessages] = useState([]);
  const [loading, setLoading] = useState(true);
  const toast = useToast();
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const muted = useColorModeValue('gray.600', 'gray.400');
  const soft = useColorModeValue('gray.50', 'whiteAlpha.50');

  const load = () => {
    setLoading(true);
    api.get('/contact').then(r => setMessages(r.data.messages || [])).finally(() => setLoading(false));
  };
  useEffect(() => { load(); }, []);

  const markRead = async (id) => {
    await api.put(`/contact/${id}/read`);
    toast({ title: 'Marcado como leído', status: 'success', duration: 1500 });
    load();
  };

  const stats = useMemo(() => ({
    total: messages.length,
    unread: messages.filter((m) => !m.is_read).length,
    read: messages.filter((m) => m.is_read).length,
  }), [messages]);

  if (loading) return <Center py={16}><Spinner size="xl" color="brand.500" thickness="3px" /></Center>;

  return (
    <Box>
      <Flex justify="space-between" align={{ base: 'flex-start', md: 'center' }} gap={4} mb={6} wrap="wrap">
        <Box>
          <Heading size="lg" fontWeight="800" letterSpacing="-0.03em">Mensajes</Heading>
          <Text mt={1} color={muted} fontSize="sm">Consultas que llegan desde el formulario de contacto.</Text>
        </Box>
      </Flex>

      <SimpleGrid columns={{ base: 1, sm: 3 }} spacing={4} mb={5}>
        <StatCard label="Total mensajes" value={stats.total} note="Bandeja" tone="brand" />
        <StatCard label="Sin leer" value={stats.unread} note={stats.unread > 0 ? 'Responder' : 'Al día'} tone={stats.unread > 0 ? 'danger' : 'ok'} />
        <StatCard label="Leídos" value={stats.read} note="Resueltos" tone="ok" />
      </SimpleGrid>

      <Box bg={bg} border="1px solid" borderColor={border} borderRadius="16px" boxShadow="0 8px 24px rgba(16,32,51,0.04)" overflow="hidden">
        <Flex px={5} py={4} borderBottom="1px solid" borderColor={border}>
          <Box>
            <Heading size="sm" fontSize="16px">Bandeja de entrada</Heading>
            <Text mt={1} fontSize="13px" color={muted}>Marcá como leído cuando ya lo hayas respondido.</Text>
          </Box>
        </Flex>
        <VStack spacing={0} align="stretch">
          {messages.map(m => (
            <Box key={m.id} p={5} borderBottom="1px solid" borderColor={border} bg={!m.is_read ? useColorModeValue('blue.50', 'rgba(59,130,246,0.06)') : 'transparent'} _last={{ borderBottom: 'none' }}>
              <HStack justify="space-between" mb={2} align="flex-start" gap={3}>
                <HStack spacing={3} align="flex-start">
                  <Flex w="36px" h="36px" borderRadius="10px" align="center" justify="center" bg={soft} color={muted} flexShrink={0}>
                    <FiMail />
                  </Flex>
                  <Box>
                    <HStack spacing={2} wrap="wrap">
                      <Text fontWeight="700">{m.name}</Text>
                      <Text fontSize="sm" color={muted}>{m.email}</Text>
                      {!m.is_read && <Badge colorScheme="blue" borderRadius="full">Nuevo</Badge>}
                    </HStack>
                    {m.phone && <Text fontSize="sm" color={muted}>{m.phone}</Text>}
                  </Box>
                </HStack>
                <Text fontSize="xs" color={muted} flexShrink={0}>{new Date(m.created_at).toLocaleString('es-AR')}</Text>
              </HStack>
              <Text ml={{ base: 0, md: '48px' }} mb={2} whiteSpace="pre-wrap">{m.message}</Text>
              {!m.is_read && <Button ml={{ base: 0, md: '48px' }} size="sm" variant="outline" onClick={() => markRead(m.id)}>Marcar como leído</Button>}
            </Box>
          ))}
          {messages.length === 0 && <Box p={6}><EmptyState icon={FiMail} title="No hay mensajes" description="Cuando alguien escriba desde Contacto, lo vas a ver acá." /></Box>}
        </VStack>
      </Box>
    </Box>
  );
}
