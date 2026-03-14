import { Routes } from '@angular/router';

import { authGuard } from './core/guards/auth.guard';
import { guestGuard } from './core/guards/guest.guard';
import { permissionGuard } from './core/guards/permission.guard';
import { MainLayoutComponent } from './layout/main-layout/main-layout.component';
import { LoginPageComponent } from './features/auth/pages/login-page/login-page.component';
import { SignupPageComponent } from './features/auth/pages/signup-page/signup-page.component';
import { ForgotPasswordPageComponent } from './features/auth/pages/forgot-password-page/forgot-password-page.component';
import { ResetPasswordPageComponent } from './features/auth/pages/reset-password-page/reset-password-page.component';
import { DashboardPageComponent } from './features/dashboard/dashboard-page.component';
import { ProductsPageComponent } from './features/products/products-page.component';
import { ReceiptsPageComponent } from './features/operations/receipts/receipts-page.component';
import { DeliveriesPageComponent } from './features/operations/deliveries/deliveries-page.component';
import { TransfersPageComponent } from './features/operations/transfers/transfers-page.component';
import { AdjustmentsPageComponent } from './features/operations/adjustments/adjustments-page.component';
import { MoveHistoryPageComponent } from './features/operations/move-history/move-history-page.component';
import { ProfilePageComponent } from './features/profile/profile-page.component';
import { AdminUsersPageComponent } from './features/admin/users/admin-users-page.component';
import { AdminRolesPageComponent } from './features/admin/roles/admin-roles-page.component';
import { AdminPermissionsPageComponent } from './features/admin/permissions/admin-permissions-page.component';
import { AdminAuditLogsPageComponent } from './features/admin/audit-logs/admin-audit-logs-page.component';

export const routes: Routes = [
  {
    path: 'auth',
    canActivate: [guestGuard],
    children: [
      { path: 'login', component: LoginPageComponent, title: 'Login | InvicSuX' },
      { path: 'signup', component: SignupPageComponent, title: 'Signup | InvicSuX' },
      { path: 'forgot-password', component: ForgotPasswordPageComponent, title: 'Forgot Password | InvicSuX' },
      { path: 'reset-password', component: ResetPasswordPageComponent, title: 'Reset Password | InvicSuX' },
      { path: '', pathMatch: 'full', redirectTo: 'login' }
    ]
  },
  {
    path: '',
    component: MainLayoutComponent,
    canActivate: [authGuard],
    children: [
      { path: 'dashboard', component: DashboardPageComponent, title: 'Dashboard | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_DASHBOARD'] } },
      { path: 'products', component: ProductsPageComponent, title: 'Products | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_PRODUCTS'] } },
      { path: 'operations/receipts', component: ReceiptsPageComponent, title: 'Receipts | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_RECEIPTS'] } },
      { path: 'operations/deliveries', component: DeliveriesPageComponent, title: 'Delivery Orders | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_DELIVERIES'] } },
      { path: 'operations/transfers', component: TransfersPageComponent, title: 'Internal Transfers | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_TRANSFERS'] } },
      { path: 'operations/adjustments', component: AdjustmentsPageComponent, title: 'Adjustments | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_ADJUSTMENTS'] } },
      { path: 'operations/move-history', component: MoveHistoryPageComponent, title: 'Move History | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_STOCK_LEDGER'] } },
      { path: 'admin/users', component: AdminUsersPageComponent, title: 'Admin Users | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_USERS', 'MANAGE_USERS', 'MANAGE_ADMIN'] } },
      { path: 'admin/roles', component: AdminRolesPageComponent, title: 'Admin Roles | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_ROLES', 'MANAGE_ROLES', 'MANAGE_ADMIN'] } },
      { path: 'admin/permissions', component: AdminPermissionsPageComponent, title: 'Admin Permissions | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_PERMISSIONS', 'MANAGE_PERMISSIONS', 'MANAGE_ADMIN'] } },
      { path: 'admin/audit-logs', component: AdminAuditLogsPageComponent, title: 'Admin Audit Logs | InvicSuX', canActivate: [permissionGuard], data: { requiredPermissions: ['VIEW_AUDIT_LOGS', 'MANAGE_ADMIN'] } },
      { path: 'profile', component: ProfilePageComponent, title: 'My Profile | InvicSuX' },
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' }
    ]
  },
  { path: '**', redirectTo: '/dashboard' }
];
