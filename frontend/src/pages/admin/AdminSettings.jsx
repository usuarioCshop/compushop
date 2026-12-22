import { useEffect, useState } from 'react';
import {
  Box, Heading, VStack, FormControl, FormLabel, Input, Button, useToast, Text, SimpleGrid, Flex, useColorModeValue,
} from '@chakra-ui/react';
import api from '../../api/client';

function Panel({ title, subtitle, children }) {
  const bg = useColorModeValue('white', 'gray.800');
  const border = useColorModeValue('gray.200', 'whiteAlpha.200');
  const muted = useColorModeValue('gray.600', 'gray.400');
  return (
    <Box bg={bg} border="1px solid" borderColor={border} borderRadius="16px" boxShadow="0 8px 24px rgba(16,32,51,0.04)" overflow="hidden">
      <Box px={5} py={4} borderBottom="1px solid" borderColor={border}>
        <Heading size="sm" fontSize="16px">{title}</Heading>
        {subtitle && <Text mt={1} fontSize="13px" color={muted}>{subtitle}</Text>}
      </Box>
      <Box p={5}>{children}</Box>
    </Box>
  );
}

export default function AdminSettings() {
  const [settings, setSettings] = useState({});
  const [loading, setLoading] = useState(false);
  const toast = useToast();
  const muted = useColorModeValue('gray.600', 'gray.400');

  useEffect(() => {
    api.get('/settings').then(r => setSettings(r.data.settings || {})).catch(console.error);
  }, []);

  const save = async () => {
    setLoading(true);
    try {
      await api.put('/settings', settings);
      toast({ title: 'Configuración guardada', status: 'success' });
    } catch (err) {
      toast({ title: 'Error', status: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const set = (k, v) => setSettings(s => ({ ...s, [k]: v }));

  return (
    <Box>
      <Flex justify="space-between" align={{ base: 'flex-start', md: 'center' }} gap={4} mb={6} wrap="wrap">
        <Box>
          <Heading size="lg" fontWeight="800" letterSpacing="-0.03em">Configuración</Heading>
          <Text mt={1} color={muted} fontSize="sm">Datos de la tienda, facturación y correo.</Text>
        </Box>
        <Button colorScheme="brand" onClick={save} isLoading={loading}>Guardar configuración</Button>
      </Flex>

      <VStack align="stretch" spacing={5}>
        <Panel title="Datos de la tienda" subtitle="Información visible y de contacto.">
          <SimpleGrid columns={{ base: 1, md: 2 }} spacing={4}>
            <FormControl><FormLabel>Nombre de la tienda</FormLabel><Input value={settings.store_name || ''} onChange={e => set('store_name', e.target.value)} /></FormControl>
            <FormControl><FormLabel>WhatsApp</FormLabel><Input value={settings.store_whatsapp || ''} onChange={e => set('store_whatsapp', e.target.value)} /></FormControl>
            <FormControl><FormLabel>Email de contacto</FormLabel><Input value={settings.store_email || ''} onChange={e => set('store_email', e.target.value)} /></FormControl>
            <FormControl><FormLabel>Dirección</FormLabel><Input value={settings.store_address || ''} onChange={e => set('store_address', e.target.value)} /></FormControl>
            <FormControl><FormLabel>CUIT</FormLabel><Input value={settings.store_cuit || ''} onChange={e => set('store_cuit', e.target.value)} /></FormControl>
            <FormControl><FormLabel>Condición IVA</FormLabel><Input value={settings.store_condicion_iva || ''} onChange={e => set('store_condicion_iva', e.target.value)} /></FormControl>
            <FormControl><FormLabel>Inicio de actividades</FormLabel><Input value={settings.store_inicio_actividades || ''} onChange={e => set('store_inicio_actividades', e.target.value)} placeholder="dd/mm/aaaa" /></FormControl>
            <FormControl><FormLabel>Ingresos Brutos</FormLabel><Input value={settings.store_iibb || ''} onChange={e => set('store_iibb', e.target.value)} /></FormControl>
            <FormControl><FormLabel>Punto de venta por defecto</FormLabel><Input value={settings.store_punto_venta || ''} onChange={e => set('store_punto_venta', e.target.value)} placeholder="1" /></FormControl>
          </SimpleGrid>
        </Panel>

        <Panel title="Correo (SMTP)" subtitle="Usado para contacto y recuperación de clave. Si está vacío, se usan las variables de entorno.">
          <SimpleGrid columns={{ base: 1, md: 2 }} spacing={4}>
            <FormControl><FormLabel>SMTP Host</FormLabel><Input value={settings.smtp_host || ''} onChange={e => set('smtp_host', e.target.value)} placeholder="smtp.gmail.com" /></FormControl>
            <FormControl><FormLabel>SMTP Puerto</FormLabel><Input value={settings.smtp_port || ''} onChange={e => set('smtp_port', e.target.value)} placeholder="465" /></FormControl>
            <FormControl><FormLabel>SMTP Usuario</FormLabel><Input value={settings.smtp_user || ''} onChange={e => set('smtp_user', e.target.value)} /></FormControl>
            <FormControl><FormLabel>SMTP Contraseña</FormLabel><Input type="password" value={settings.smtp_pass || ''} onChange={e => set('smtp_pass', e.target.value)} placeholder="Dejar vacío para no cambiar" /></FormControl>
            <FormControl><FormLabel>Email remitente (From)</FormLabel><Input value={settings.smtp_from || ''} onChange={e => set('smtp_from', e.target.value)} placeholder="tienda@dominio.com" /></FormControl>
            <FormControl><FormLabel>Email que recibe contacto</FormLabel><Input value={settings.contact_to || ''} onChange={e => set('contact_to', e.target.value)} placeholder="por defecto: SMTP usuario" /></FormControl>
          </SimpleGrid>
          <Text fontSize="xs" color={muted} mt={4}>Para Gmail usá una “contraseña de aplicación” (no la contraseña normal). Puerto 465 = SSL, 587 = STARTTLS.</Text>
        </Panel>
      </VStack>
    </Box>
  );
}
