import { NavItem } from '../models/navigation.models';

export const NAV_ITEMS: NavItem[] = [
  { label: 'Dashboard', route: '/dashboard', icon: 'DB', permissions: ['VIEW_DASHBOARD'] },
  { label: 'Products', route: '/products', icon: 'PR', permissions: ['VIEW_PRODUCTS'] },
  {
    label: 'Operations',
    icon: 'OP',
    permissions: ['VIEW_RECEIPTS', 'VIEW_DELIVERIES', 'VIEW_TRANSFERS', 'VIEW_ADJUSTMENTS', 'VIEW_STOCK_LEDGER'],
    children: [
      { label: 'Receipts', route: '/operations/receipts', icon: 'RC', permissions: ['VIEW_RECEIPTS'] },
      { label: 'Delivery Orders', route: '/operations/deliveries', icon: 'DO', permissions: ['VIEW_DELIVERIES'] },
      { label: 'Internal Transfers', route: '/operations/transfers', icon: 'TR', permissions: ['VIEW_TRANSFERS'] },
      { label: 'Inventory Adjustments', route: '/operations/adjustments', icon: 'AD', permissions: ['VIEW_ADJUSTMENTS'] },
      { label: 'Move History', route: '/operations/move-history', icon: 'MH', permissions: ['VIEW_STOCK_LEDGER'] }
    ]
  },
  {
    label: 'Admin',
    icon: 'AD',
    permissions: ['VIEW_USERS', 'MANAGE_USERS', 'VIEW_ROLES', 'MANAGE_ROLES', 'VIEW_PERMISSIONS', 'MANAGE_PERMISSIONS', 'VIEW_AUDIT_LOGS', 'MANAGE_ADMIN'],
    children: [
      { label: 'Users', route: '/admin/users', icon: 'US', permissions: ['VIEW_USERS', 'MANAGE_USERS', 'MANAGE_ADMIN'] },
      { label: 'Roles', route: '/admin/roles', icon: 'RL', permissions: ['VIEW_ROLES', 'MANAGE_ROLES', 'MANAGE_ADMIN'] },
      { label: 'Permissions', route: '/admin/permissions', icon: 'PM', permissions: ['VIEW_PERMISSIONS', 'MANAGE_PERMISSIONS', 'MANAGE_ADMIN'] },
      { label: 'Audit Logs', route: '/admin/audit-logs', icon: 'AL', permissions: ['VIEW_AUDIT_LOGS', 'MANAGE_ADMIN'] }
    ]
  },
  { label: 'My Profile', route: '/profile', icon: 'ME' }
];
