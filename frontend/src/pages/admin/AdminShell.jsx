import { NavLink, useNavigate } from 'react-router-dom';
import {
  Box, Flex, HStack, VStack, Text, Icon, IconButton, Button, Drawer, DrawerBody,
  DrawerCloseButton, DrawerContent, DrawerHeader, DrawerOverlay, useDisclosure, useColorModeValue,
} from '@chakra-ui/react';
import {
  FiHome, FiPackage, FiTool, FiShoppingBag, FiUsers, FiMail, FiSettings, FiArrowLeft,
  FiDollarSign, FiFileText, FiBriefcase, FiMenu,
} from 'react-icons/fi';

const groups = [
  {
    label: 'Operación',
    items: [
      { to: '/admin', label: 'Resumen', icon: FiHome, end: true },
      { to: '/admin/pedidos', label: 'Pedidos', icon: FiShoppingBag },
      { to: '/admin/productos', label: 'Productos', icon: FiPackage },
      { to: '/admin/servicios', label: 'Servicios', icon: FiTool },
      { to: '/tecnico', label: 'Servicio técnico', icon: FiBriefcase },
    ],
  },
  {
    label: 'Gestión',
    items: [
      { to: '/admin/caja', label: 'Caja', icon: FiDollarSign },
      { to: '/facturacion', label: 'Facturación', icon: FiFileText },
      { to: '/admin/usuarios', label: 'Usuarios', icon: FiUsers },
      { to: '/admin/mensajes', label: 'Mensajes', icon: FiMail },
      { to: '/admin/configuracion', label: 'Configuración', icon: FiSettings },
    ],
  },
];

function NavItem({ to, label, icon, end, onNavigate, compact }) {
  const activeBg = useColorModeValue('brand.50', 'whiteAlpha.100');
  const activeColor = useColorModeValue('brand.700', 'brand.200');
  const hoverBg = useColorModeValue('blackAlpha.50', 'whiteAlpha.100');
  const muted = useColorModeValue('gray.600', 'gray.300');
  return (
    <Button
      as={NavLink}
      to={to}
      end={end}
      variant="ghost"
      justifyContent="flex-start"
      leftIcon={<Icon as={icon} boxSize={4} />}
      size="sm"
      h={compact ? '36px' : '40px'}
      px={3}
      w={compact ? 'auto' : 'full'}
      flexShrink={0}
      whiteSpace="nowrap"
      borderRadius="xl"
      fontWeight="500"
      fontSize="sm"
      color={muted}
      onClick={onNavigate}
      _hover={{ bg: hoverBg, color: activeColor }}
      _activeLink={{
        bg: activeBg,
        color: activeColor,
        fontWeight: '700',
        boxShadow: 'inset 0 0 0 1px var(--chakra-colors-brand-100)',
        _dark: { boxShadow: 'inset 0 0 0 1px var(--chakra-colors-whiteAlpha-200)' },
      }}
    >
      {label}
    </Button>
  );
}

function DrawerNavContent({ onNavigate }) {
  const border = useColorModeValue('border.subtle', 'border.subtle');
  const muted = useColorModeValue('fg.muted', 'fg.muted');
  const labelColor = useColorModeValue('gray.500', 'gray.400');
  return (
    <Flex direction="column" h="full" minH={0}>
      <VStack align="stretch" spacing={5} flex="1" overflowY="auto" pr={1}>
        {groups.map((g) => (
          <Box key={g.label}>
            <Text px={3} mb={2} fontSize="11px" fontWeight="700" color={labelColor} textTransform="uppercase" letterSpacing="0.08em">
              {g.label}
            </Text>
            <VStack align="stretch" spacing={1}>
              {g.items.map((item) => (
                <NavItem key={item.to} {...item} onNavigate={onNavigate} />
              ))}
            </VStack>
          </Box>
        ))}
      </VStack>

      <Box mt={6} pt={4} borderTop="1px solid" borderColor={border}>
        <Text fontSize="xs" color={muted} lineHeight="1.6">
          Revisá pedidos, caja y servicio técnico desde un mismo lugar.
        </Text>
      </Box>
    </Flex>
  );
}

export default function AdminShell({ children }) {
  const { isOpen, onOpen, onClose } = useDisclosure();
  const navigate = useNavigate();
  const navBg = useColorModeValue('rgba(255,255,255,0.88)', 'rgba(0,0,0,0.92)');
  const navBorder = useColorModeValue('gray.200', 'whiteAlpha.200');
  const groupLabel = useColorModeValue('gray.500', 'gray.400');
  const mainBg = useColorModeValue(
    'radial-gradient(1200px 500px at 10% -10%, #e3edfb 0%, transparent 60%), linear-gradient(180deg, #f7faff 0%, #f3f6fb 100%)',
    '#000000'
  );

  return (
    <Flex direction="column" minH="calc(100vh - 64px)" bg={mainBg}>
      <Box
        as="nav"
        position="sticky"
        top="64px"
        zIndex={10}
        bg={navBg}
        backdropFilter="blur(8px)"
        borderBottom="1px solid"
        borderColor={navBorder}
        px={{ base: 4, md: 6 }}
      >
        <Flex align="center" gap={{ base: 2, lg: 5 }} minH="60px" py={1}>
          <HStack spacing={3} flexShrink={0}>
            <Flex
              w="34px" h="34px" borderRadius="10px" align="center" justify="center"
              bgGradient="linear(135deg, brand.500, blue.400)" color="white" fontWeight="800" fontSize="xs"
              boxShadow="0 6px 14px rgba(31, 111, 235, 0.28)"
            >
              CS
            </Flex>
            <Text fontWeight="800" fontSize="sm" letterSpacing="-0.02em" display={{ base: 'none', sm: 'block' }}>Admin</Text>
          </HStack>

          <VStack
            spacing={0}
            align="stretch"
            flex="1"
            minW={0}
            display={{ base: 'none', lg: 'flex' }}
          >
            {groups.map((g) => (
              <HStack key={g.label} spacing={1} flexWrap="wrap" rowGap={0} align="center">
                <Text
                  w="86px"
                  flexShrink={0}
                  fontSize="10px"
                  fontWeight="700"
                  color={groupLabel}
                  textTransform="uppercase"
                  letterSpacing="0.08em"
                >
                  {g.label}
                </Text>
                {g.items.map((item) => <NavItem key={item.to} {...item} compact />)}
              </HStack>
            ))}
          </VStack>

          <HStack spacing={2} flexShrink={0} ml="auto">
            <IconButton
              aria-label="Abrir menú admin"
              icon={<FiMenu />}
              variant="outline"
              size="sm"
              display={{ base: 'inline-flex', lg: 'none' }}
              onClick={onOpen}
            />
            <Text fontWeight="700" fontSize="sm" color="brand.600" _dark={{ color: 'brand.300' }} display={{ base: 'block', lg: 'none' }}>
              Admin
            </Text>
            <Button
              size="sm"
              variant="ghost"
              leftIcon={<FiArrowLeft />}
              onClick={() => navigate('/')}
              display={{ base: 'none', md: 'inline-flex' }}
            >
              Tienda
            </Button>
          </HStack>
        </Flex>
      </Box>

      <Box flex="1" minW={0}>
        <Box px={{ base: 4, md: 6, xl: 8 }} py={{ base: 4, md: 6 }} maxW="1680px" mx="auto">
          {children}
        </Box>
      </Box>

      <Drawer isOpen={isOpen} placement="left" onClose={onClose}>
        <DrawerOverlay />
        <DrawerContent bg={useColorModeValue('white', 'gray.900')}>
          <DrawerCloseButton />
          <DrawerHeader borderBottomWidth="1px">Admin</DrawerHeader>
          <DrawerBody py={4} display="flex" flexDirection="column">
            <DrawerNavContent onNavigate={onClose} />
            <Button mt={4} variant="outline" leftIcon={<FiArrowLeft />} onClick={() => { onClose(); navigate('/'); }}>
              Volver a la tienda
            </Button>
          </DrawerBody>
        </DrawerContent>
      </Drawer>
    </Flex>
  );
}
