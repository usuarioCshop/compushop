import { Outlet } from 'react-router-dom';
import AdminShell from './AdminShell';

export default function AdminLayout() {
  return (
    <AdminShell>
      <Outlet />
    </AdminShell>
  );
}
